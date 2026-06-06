import threading
import time
import logging
import cv2
from djitellopy import tello
from .Drone_Controller import DroneController
import queue
import msvcrt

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
        self.frame_reader = None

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
            if battery < 10:
                print("Battery too low for takeoff.")
                return

            time.sleep(5)
            self.drone.takeoff()
            time.sleep(2)
            self.start_keyboard_control(50)   # enable W/S for +/-50 cm

            time.sleep(1)

        thread = threading.Thread(target=self._movement_loop, daemon=True)
        thread.start()

    def _movement_loop(self):
        """
        Move drone left and right 5 times while adjusting yaw so the camera always faces the middle region.
        """
        cycles = 30
        steps = 5
        move_distance = 15

        for _ in range(cycles):

            if self.shutdown_event.is_set():
                break

            # LEFT → RIGHT
            for _ in range(steps):
                if self.shutdown_event.is_set():
                    return
                try:
                    with self.drone_lock:
                        self.drone.move_left(move_distance)
                except Exception:
                    return
                time.sleep(0.2)

            # RIGHT → LEFT
            for _ in range(steps):
                if self.shutdown_event.is_set():
                    return
                try:
                    with self.drone_lock:
                        self.drone.move_right(move_distance)
                except Exception:
                    return
                time.sleep(0.2)

    def start_keyboard_control(self, step: int = 30):
        thread = threading.Thread(target=self._keyboard_loop, args=(step,), daemon=True)
        thread.start()

    def _keyboard_loop(self, step: int):
        print("Keyboard control: press 'W' to go up, 'S' to go down, 'Q' to stop keyboard control.")
        while not self.shutdown_event.is_set():
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                print(f"DEBUG: Key pressed = '{ch}' (ord={ord(ch)}), lower = '{ch.lower()}'")
                
                if ch.lower() == 'w':
                    try:
                        with self.drone_lock:
                            self.drone.move_up(step)
                            print(f"Moved up {step} cm")
                    except Exception as e:
                        print("Error moving up:", e)
                elif ch.lower() == 's':
                    try:
                        with self.drone_lock:
                            self.drone.move_down(step)
                            print(f"Moved down {step} cm")
                    except Exception as e:
                        print("Error moving down:", e)
                elif ch.lower() == 'q':
                    print("Stopping keyboard control.")
                    break
            else:
                time.sleep(0.05)

    def gen_video_stream(self):
        # Use a cached frame_reader if prepared, otherwise attempt to prepare one now.
        if self.frame_reader is None:
            try:
                self.frame_reader = self.drone.get_frame_read()
            except Exception as e:
                logging.exception("Failed to open video frame reader")
                return

        frame_reader = self.frame_reader

        try:
            while not self.shutdown_event.is_set():
                t0 = time.time()
                frame = frame_reader.frame

                if frame is None:
                    continue

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                _, jpeg = cv2.imencode('.jpg', rgb_frame)

                yield (
                    b'--frame\r\n'
                    + f'X-Timestamp: {t0}\r\n'.encode()
                    + b'Content-Type: image/jpeg\r\n\r\n'
                    + jpeg.tobytes()
                    + b'\r\n'
                )
        finally:
            # Do not crash on generator close; keep frame_reader for reuse.
            pass

    def prepare_frame_reader(self) -> bool:
        """
        Attempt to open the underlying frame reader and cache it.
        Returns True on success, False on failure (and logs the exception).
        """
        if self.frame_reader is not None:
            return True

        try:
            self.frame_reader = self.drone.get_frame_read()
            return True
        except Exception:
            logging.exception("Failed to prepare Tello frame reader")
            self.frame_reader = None
            return False
