from contextlib import asynccontextmanager
from pydantic import BaseModel
import asyncio
import signal
import threading

class DetectionAlert(BaseModel):
    case: str  # "waving_lost", "waving_help", "violence", "falling"
    confidence: float = 0.0  # Optional: AI confidence score
    timestamp: float = None  # Optional: detection timestamp

# SAVE original asyncio.sleep BEFORE importing CoDrone
_original_asyncio_sleep = asyncio.sleep

from drones.Tello import TelloDrone
from drones.CoDrone import CodroneEduDrone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse

# RESTORE the original asyncio.sleep after importing
asyncio.sleep = _original_asyncio_sleep

tello_drone = TelloDrone()
# codrone = CodroneEduDrone()

def _handle_sigint(_sig, _frame):
    tello_drone.shutdown_event.set()
    # codrone.shutdown_event.set()
    signal.raise_signal(signal.SIGTERM)

signal.signal(signal.SIGINT, _handle_sigint)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect both drones
    tello_connected = tello_drone.connect()
    # codrone_connected = codrone.connect()
    
    if not tello_connected:
        print("Tello connection failed")
    # if not codrone_connected:
    #     print("CoDrone connection failed")

    tello_drone.start_status_polling()
    # codrone.start_status_polling()

    tello_thread = threading.Thread(target=tello_drone.start_movement, daemon=True)

    tello_thread.start()

    yield

    tello_drone.shutdown_event.set()
    # codrone.shutdown_event.set()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    # allow_origins=["http://10.192.90.220:5173", "http://10.192.90.220:8000"],
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/video")
def video_feed():
    # Ensure the drone video stream can be opened before returning a streaming response.
    if not tello_drone.prepare_frame_reader():
        return JSONResponse(
            {"status": "error", "message": "Unable to open Tello video stream. Check connection, streamon() and firewall."},
            status_code=503,
        )

    return StreamingResponse(
        tello_drone.gen_video_stream(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/tello/status")
def tello_status():
    return tello_drone.get_status()

# CoDrone endpoints
# @app.get("/codrone/status")
# def codrone_status():
#     return codrone.get_status()

# @app.post("/api/alert")
# async def receive_detection(alert: DetectionAlert):
#     """
#     Receive detection case from AI system and trigger appropriate drone response.
    
#     Expected JSON:
#     {
#         "case": "lost",
#     }
#     """
#     print(f"Received detection: {alert.case}")
    
#     # Validate case type
#     valid_cases = ["lost", "waving", "violence", "falling"]
#     if alert.case not in valid_cases:
#         return {
#             "status": "error",
#             "message": f"Invalid case type. Must be one of: {valid_cases}"
#         }
    
#     # Trigger drone response
#     success = codrone.handle_detection_case(alert.case)
    
#     if success:
#         return {
#             "status": "success",
#             "message": f"Processing {alert.case}",
#             "drone_status": codrone.get_status()
#         }
#     else:
#         return {
#             "status": "error",
#             "message": "Failed to process detection"
#         }