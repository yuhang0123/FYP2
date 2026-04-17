import threading
import time
import cv2
from djitellopy import tello
from .Drone_Controller import DroneController
import queue

class TelloDrone(DroneController):
    SAMPLING_RATE = 10

    def __init__(self):
        super().__init__()
        self.drone = tello.Tello()
        self.frame_count = 0
        self.prev_gray = None
        self.motion_timeout = 0

        self.frame_queue = queue.Queue(maxsize=5)
        self.result_queue = queue.Queue(maxsize=5)

    def connect(self):
        """
        Function to connect to the Tello drone and start video streaming.
        Attempts reconnection if not connected.
        """
        with self.drone_lock:
            for attempt in range(3):
                try:
                    self.drone.connect()
                    self.drone.streamon()
                    time.sleep(2)
                    print("Drone connected and stream started.")
                    return True
                except Exception as e:
                    print(f"Drone connection error (attempt {attempt+1}): {e}")
                    time.sleep(2)
            return False
        
    def start_movement(self):

        with self.drone_lock:
            battery = self.drone.get_battery()
            print(f"Drone battery: {battery}%")
            if battery < 20:
                print("Battery too low for takeoff.")
                return
            
            time.sleep(5)
            self.drone.takeoff()

            # Raise up
            self.drone.move_up(50)  # Move up 50cm (adjust as needed)
            time.sleep(1)
            
            # Pitch forward to incline camera downwards
            self.drone.move_forward(20)  # Move forward a bit to pitch down
            time.sleep(1)
            
        thread = threading.Thread(
            target=self._movement_loop,
            daemon=True
        )

        thread.start()

    def _movement_loop(self):
        """
        Move drone left and right 5 times while adjusting yaw so the camera always faces the middle region.
        """
        cycles = 5
        steps = 10 # 10
        move_distance = 40 #20
        yaw_angle = 5 #5

        for _ in range(cycles):

            if self.shutdown_event.is_set():
                break

            # LEFT → RIGHT
            for _ in range(steps):

                with self.drone_lock:
                    self.drone.move_right(move_distance)
                    self.drone.rotate_counter_clockwise(yaw_angle)

                time.sleep(0.2)

            # RIGHT → LEFT
            for _ in range(steps):

                with self.drone_lock:
                    self.drone.move_left(move_distance)
                    self.drone.rotate_clockwise(yaw_angle)

                time.sleep(0.2)

    def gen_video_stream(self):

        frame_reader = self.drone.get_frame_read() # for drone camera

        try:
            while not self.shutdown_event.is_set():

                frame = frame_reader.frame

                if frame is None:
                    continue

                # self.frame_count += 1
                # ai_processing_required = False

                # Frame sampling
                # if self.frame_count % self.SAMPLING_RATE == 0:
                #     ai_processing_required = True

                # (optional) downscale frame for faster detection
                # small_frame = cv2.resize(frame, (320, 240))
                # gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
                # gray = cv2.GaussianBlur(gray, (21,21), 0)

                # if ai_processing_required:
                #     if self.prev_gray is not None:
                #         motion = self.detect_motion(self.prev_gray, gray)

                #         if motion:
                #             # TODO: Change to passing frame to AI model instead of just printing
                #             print("Motion detected → sending to AI model")

                #             # apply adaptive sampling for next 3 seconds
                #             self.motion_timeout = time.time() + 3
                #             self.SAMPLING_RATE = 3
                #         else:
                #             self.SAMPLING_RATE = 10

                #     self.prev_gray = gray

                # if time.time() > self.motion_timeout:
                #     self.SAMPLING_RATE = 10

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                _, jpeg = cv2.imencode('.jpg', rgb_frame)

                yield (
                    b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n'
                    + jpeg.tobytes()
                    + b'\r\n'
                )
        finally:
            pass

    def detect_motion(self, prev, curr):
        diff = cv2.absdiff(prev, curr)
        thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)[1]

        # Multi-Region Motion Detection
        # Using global detection might miss victims as victims normally stay at 2-5% of the frame
        # small region pixel changed might not exceed the global threshold thus miss 
        h, w = thresh.shape
        grid_h = h // 3
        grid_w = w // 3

        for i in range(3):
            for j in range(3):

                region = thresh[
                    i*grid_h:(i+1)*grid_h,
                    j*grid_w:(j+1)*grid_w
                ]

                motion_pixels = cv2.countNonZero(region)

                if motion_pixels > 500:
                    return True

        return False

