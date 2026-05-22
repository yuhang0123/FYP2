import threading
import time

class DroneController:

    def __init__(self):
        self.drone_lock = threading.Lock()
        self.shutdown_event = threading.Event()

        self.battery_level = 0
        self.damage_status = "OK"
        self.health_status = "Unknown"

    def start_status_polling(self):
        thread = threading.Thread(
            target=self.poll_status,
            daemon=True
        )
        thread.start()

    def get_battery(self):
        raise NotImplementedError

    def poll_status(self):
        """
        Function to poll the drone for battery and health status periodically.
        Stops when shutdown_event is set.
        """
        while not self.shutdown_event.is_set():

            try:
                with self.drone_lock:
                    self.battery_level = self.get_battery()

                self.health_status = "Connected"

            except Exception as e:
                self.health_status = f"Error: {e}"

            self.shutdown_event.wait(timeout=5)

    def get_status(self):
        return {
            "drone_type": "Tello Drone",
            "connected": self.drone is not None,
            "battery": self.battery_level,
            "damage": self.damage_status,
            "health": self.health_status,
            "altitude": self.drone.get_height(),
            "timestamp": time.time()
        }