import threading
import time
from codrone_edu.drone import Drone
from .Drone_Controller import DroneController


class CodroneEduDrone(DroneController):

    def __init__(self):
        super().__init__()
        self.drone = Drone()

    def connect(self):
        """
        Connect to CoDrone EDU.
        Attempts reconnection if connection fails.
        """
        with self.drone_lock:
            for attempt in range(3):
                try:
                    self.drone.pair()
                    print("CoDrone EDU connected.")
                    return True

                except Exception as e:
                    print(f"Connection failed (attempt {attempt+1}): {e}")
                    time.sleep(2)

            return False


    def start_movement(self):
        """
        Start autonomous left-right scanning movement.
        """
        thread = threading.Thread(
            target=self._movement_loop,
            daemon=True
        )

        thread.start()


    def _movement_loop(self):
        """
        Move drone left and right 5 times.
        """

        cycles = 5
        steps = 20
        move_distance = 20
        yaw_angle = 3

        for _ in range(cycles):

            # LEFT → RIGHT
            for _ in range(steps):

                with self.drone_lock:
                    self.drone.move_right(move_distance)
                    self.drone.turn_left(yaw_angle)

                time.sleep(0.5)

            # RIGHT → LEFT
            for _ in range(steps):

                with self.drone_lock:
                    self.drone.move_left(move_distance)
                    self.drone.turn_right(yaw_angle)

                time.sleep(0.5)