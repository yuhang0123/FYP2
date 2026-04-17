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

    def get_battery(self):
        return self.drone.get_battery()

    def connect(self):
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

            # self.drone.move_up(50)
            time.sleep(1)

            # self.drone.move_forward(20)
            time.sleep(1)

        thread = threading.Thread(target=self._movement_loop, daemon=True)
        thread.start()

    def _movement_loop(self):
        """
        Move drone left and right 5 times while adjusting yaw so the camera always faces the middle region.
        """
        cycles = 5
        steps = 10
        move_distance = 30
        # yaw_angle = 5

        for _ in range(cycles):

            if self.shutdown_event.is_set():
                break

            # LEFT → RIGHT
            for _ in range(steps):
                if self.shutdown_event.is_set():
                    return
                try:
                    with self.drone_lock:
                        self.drone.move_right(move_distance)
                        # self.drone.rotate_counter_clockwise(yaw_angle)
                except Exception:
                    return
                time.sleep(0.2)

            # RIGHT → LEFT
            for _ in range(steps):
                if self.shutdown_event.is_set():
                    return
                try:
                    with self.drone_lock:
                        self.drone.move_left(move_distance)
                        # self.drone.rotate_clockwise(yaw_angle)
                except Exception:
                    return
                time.sleep(0.2)

    def gen_video_stream(self):
        frame_reader = self.drone.get_frame_read()

        try:
            while not self.shutdown_event.is_set():
                frame = frame_reader.frame

                if frame is None:
                    continue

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

        h, w = thresh.shape
        grid_h = h // 3
        grid_w = w // 3

        for i in range(3):
            for j in range(3):
                region = thresh[
                    i*grid_h:(i+1)*grid_h,
                    j*grid_w:(j+1)*grid_w
                ]
                if cv2.countNonZero(region) > 500:
                    return True

        return False
