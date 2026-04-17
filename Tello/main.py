from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import threading
import time
import cv2
from djitellopy import tello
import asyncio
import sys 
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ai_engine.src.detector import AIDetector

# create FastAPI application instance
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- AI Engine Setup ---
ai_dev = None

def initialize_ai():
    """Initialize AI detector with proper error handling"""
    global ai_dev
    try:
        # Resolve model path
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "ai_engine", "src", "yolo11n.pt"
        )
        if not os.path.exists(model_path):
            print(f"Warning: Model file not found at {model_path}")
            return False
        
        ai_dev = AIDetector(model_path=model_path)
        print(f"AI Engine initialized successfully")
        return True
    except Exception as e:
        print(f"Failed to initialize AI Engine: {e}")
        ai_dev = None
        return False

# --- Tello Drone Setup ---
drone = tello.Tello()  # create Tello instance
drone_lock = threading.Lock()  # ensure only one thread talks to the drone at a time

# --- Threading Events ---
shutdown_event = threading.Event()  # Used for graceful shutdown

# --- Global State ---
battery_level = 0
damage_status = "OK"  # Placeholder
health_status = "Unknown"
emergency_status = "Clear"

# --- Connect and start video stream ---
def connect_drone():
    """
    Function to connect to the Tello drone and start video streaming.
    Attempts reconnection if not connected.
    """
    with drone_lock:
        for attempt in range(3):
            try:
                drone.connect()
                drone.streamon()
                time.sleep(2)
                print("Drone connected and stream started.")
                return True
            except Exception as e:
                print(f"Drone connection error (attempt {attempt+1}): {e}")
                time.sleep(2)
        return False

# --- Background polling for status ---
def poll_drone_status():
    """
    Function to poll the drone for battery and health status periodically.
    Stops when shutdown_event is set.
    """
    # allow modifying global variables
    global battery_level, damage_status, health_status
    while not shutdown_event.is_set():
        try:
            with drone_lock:
                battery_level = drone.get_battery()
                health_status = "Connected"
        except Exception as e:
            health_status = f"Error: {e}"
            # Try to reconnect if lost connection
            if connect_drone():
                health_status = "Reconnected"
            else:
                health_status = f"Reconnect failed: {e}"
        shutdown_event.wait(timeout=5)

status_thread = threading.Thread(target=poll_drone_status, daemon=True)
status_thread.start()

# --- REST Endpoints ---
@app.get("/status/battery")
def get_battery():
    with drone_lock:
        return {"battery": battery_level}

@app.get("/status/damage")
def get_damage():
    with drone_lock:
        return {"damage": damage_status}

@app.get("/status/health")
def get_health():
    with drone_lock:
        return {"health": health_status}

@app.websocket("/ws/status")
async def websocket_status(websocket: WebSocket):
    """
    WebSocket endpoint to send real-time drone status updates.
    Gracefully stops on shutdown_event.
    """
    await websocket.accept()
    try:
        while not shutdown_event.is_set():
            with drone_lock:
                data = {
                    "battery": battery_level,
                    "damage": damage_status,
                    "health": health_status,
                    "emergency": emergency_status,
                    "timestamp": time.time()
                }
            await websocket.send_json(data)
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass

# --- Video Streaming (MJPEG) ---
def gen_video_stream():
    global emergency_status
    with drone_lock:
        # cap = cv2.VideoCapture('udp://0.0.0.0:11111', cv2.CAP_FFMPEG)
        cap = cv2.VideoCapture(0)  # For testing with webcam
    try:
        while not shutdown_event.is_set():
            ret, frame = cap.read()
            if not ret:
                continue

            # Process frame with AI if available
            if ai_dev is not None:
                try:
                    processed_frame, count = ai_dev.process_frame(frame)
                    
                    # Validate processed frame
                    if processed_frame is None:
                        processed_frame = frame
                    
                    # Update status if you find someone
                    if count > 0:
                        emergency_status = f"EMERGENCY: {count} People Detected"
                    else:
                        emergency_status = "Clear"
                    
                    frame_to_stream = processed_frame
                except Exception as e:
                    print(f"AI processing error: {e}")
                    frame_to_stream = frame
            else:
                frame_to_stream = frame

            # Encode and stream the frame
            _, jpeg = cv2.imencode('.jpg', frame_to_stream)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
    finally:
        cap.release()

@app.get("/video/stream")
def video_stream():
    return StreamingResponse(gen_video_stream(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.on_event("startup")
def startup_event():
    initialize_ai()
    connect_drone()

@app.on_event("shutdown")
def shutdown_event_handler():
    print("Graceful shutdown initiated.")
    shutdown_event.set()
    with drone_lock:
        try:
            drone.streamoff()
            drone.end()
        except Exception as e:
            print(f"Error during drone shutdown: {e}")

if __name__ == "__main__":
    import uvicorn
    try:
        uvicorn.run("main:app", host="0.0.0.0", port=8500, reload=False)
    finally:
        shutdown_event.set()
