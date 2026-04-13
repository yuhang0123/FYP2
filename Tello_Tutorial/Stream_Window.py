import cv2
from djitellopy import tello
import time

def process_tello_video_opencv(drone):
    cap = cv2.VideoCapture('udp://0.0.0.0:11111', cv2.CAP_FFMPEG)
    
    if not cap.isOpened():
        print("Error: Could not open video stream")
        return
    
    while True:
        # ret: success status
        ret, frame = cap.read()
        
        if not ret:
            print("Failed to receive frame")
            break
            
        # prepare the frame for window named "Tello Stream"
        cv2.imshow("Tello Stream", frame)

        # break the loop if 'q' key is pressed
        # waitKey(1):
        #   wait for 1 ms to check for key press
        #   update the imshow window
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    drone.end()

def process_tello_video_dji(drone):
    while True:
        frame = drone.get_frame_read().frame
        cv2.imshow("Tello Stream (DJI)", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cv2.destroyAllWindows()
    drone.end()

def run_bottom_video_stream(drone):
    cap = cv2.VideoCapture('udp://0.0.0.0:11111', cv2.CAP_FFMPEG)
    
    if not cap.isOpened():
        print("Error: Could not open video stream")
        return
    
    while True:
        # ret: success status
        ret, frame = cap.read()
        
        if not ret:
            print("Failed to receive frame")
            break

        crop_image = frame[0:240, 0:320]  # Crop the frame to only show non-noise part

        # show the cropped frame
        cv2.imshow("Tello Bottom Stream", crop_image)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    drone.end()
        


drone = tello.Tello()
drone.connect()
drone.streamon() # start the drones camera stream
process_tello_video_opencv(drone)