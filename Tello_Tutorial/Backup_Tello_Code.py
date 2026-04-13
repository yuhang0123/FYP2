import threading # For concurrent operations
from djitellopy import tello
import cv2
import websocket
import json
import time

# Declare a threading Event to signal readiness of video streaming
# video steaming is the daemon thread
# flight listen to this event to start flying
stream_ready = threading.Event()

stop_stream = threading.Event() # Stop Signal
stop_battery_monitor = threading.Event()  # Stop signal for battery monitoring

# TODO: Change WebSocket URL as needed
# ws_url = "ws://localhost:5000/ws/battery"

def send_battery_status(drone, ws_url, interval=5):
    """
    Send battery status via WebSocket.
    """
    try:
        ws = websocket.create_connection(ws_url)
        print("WebSocket connected...")
        
        while not stop_battery_monitor.is_set():
            try:
                battery_level = drone.get_battery()
                
                data = {
                    "battery": battery_level,
                    "timestamp": time.time()
                }
                
                ws.send(json.dumps(data))
                print(f"Battery status sent via WebSocket: {battery_level}%")
            except Exception as e:
                print(f"Error getting/sending battery: {e}")
            
            stop_battery_monitor.wait(timeout=interval)
            
        ws.close()
        print("WebSocket connection closed")
    except Exception as e:
        print(f"WebSocket connection error: {e}")

def flight(drone):
    """
    Function to control the flight of the Tello drone.
    """
    print("Waiting for event to signal video streaming readiness...")

    # Add timeout to prevent infinite waiting
    if not stream_ready.wait(timeout=15):
        print("ERROR: Video stream failed to initialize in time")
        return False

    print("Event received! Starting flight operations...")

    # TODO: Change the flight behavior as needed
    try:
        print("Taking off...\n")
        drone.takeoff()
        print("Moving forward...\n")
        drone.move_forward(20)
        print("Moving up...\n")
        drone.move_up(20)
        print("Moving back...\n")
        drone.move_back(20)
        print("Moving down...\n")
        drone.move_down(20)
        print("Rotating clockwise...\n")
        drone.rotate_clockwise(180)
        print("Rotating counter-clockwise...\n")
        drone.rotate_counter_clockwise(180)
        print("Landing...\n")
        drone.land()
        return True
    except Exception as e:
        print(f"ERROR during flight: {e}")
        try:
            drone.land()
        except:
            pass
        return False

def video_stream(cap: cv2.VideoCapture):
    """
    Function to handle video streaming from the Tello drone.
    """
    frame_count = 0 
    try:
        while not stop_stream.is_set():  # Check stop signal
            ret, frame = cap.read()

            if not ret:
                print("Failed to receive frame")
                time.sleep(0.1)
                continue

            cv2.imshow("Tello Stream - Press 'q' key to quit.", frame)

            # Check if streaming readiness hasn't been signaled yet
            # If true, wait for at least 5 frames before setting the event
            # Ensuring stable stream
            if not stream_ready.is_set():
                frame_count += 1
                if frame_count >= 5:
                    stream_ready.set()
                    print("Event Signal Set: Stream is live.")

            if cv2.waitKey(1) & 0xFF == ord('q'):
                stop_stream.set()
                break
    except Exception as e:
        print(f"Error in stream_video: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("Video stream stopped")

def main():
    drone = tello.Tello()

    try:
        print("Connecting to drone...")
        drone.connect()
        print(f"Battery: {drone.get_battery()}%")
        
        print("Starting video stream...")
        drone.streamon()
        time.sleep(2)  # Give stream time to initialize
        
        cap = cv2.VideoCapture('udp://0.0.0.0:11111', cv2.CAP_FFMPEG)
        
        if not cap.isOpened():
            print("ERROR: Could not open video stream")
            drone.streamoff()
            drone.end()
            return

        # Create and start the streaming thread
        stream_thread = threading.Thread(target=video_stream, args=(cap,))
        stream_thread.daemon = True
        stream_thread.start()

        # Create and start battery monitoring thread - FIXED: Added ws_url
        # battery_thread = threading.Thread(target=send_battery_status, args=(drone, ws_url, 5))
        # battery_thread.daemon = True
        # battery_thread.start()

        # Execute flight operations in the main thread
        flight_success = flight(drone)

        # Signal stream to stop and wait for cleanup
        print("\nStopping video stream and battery monitoring...")
        stop_stream.set()
        stop_battery_monitor.set()
        stream_thread.join(timeout=5)
        # battery_thread.join(timeout=3)

        if flight_success:
            print("Flight completed successfully!")
        else:
            print("Flight encountered errors.")
            
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        stop_stream.set()
        stop_battery_monitor.set()
        try:
            drone.land()
        except:
            pass
    except Exception as e:
        print(f"ERROR in main: {e}")
    finally:
        print("Cleaning up...")
        try:
            drone.streamoff()
            drone.end()
        except:
            pass
        print("Done.")

if __name__ == "__main__":
    main()