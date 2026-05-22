import threading
import time
from codrone_edu.drone import Drone
from .Drone_Controller import DroneController


class CodroneEduDrone(DroneController):

    def __init__(self):
        super().__init__()
        self.drone = Drone()
        self.is_flying = False  # Track flight state
        self.case_running = False
        self.case_lock = threading.Lock()
        self.flight_lock = threading.RLock()  # Separate lock for flight state

    def connect(self):
        """
        Connect to CoDrone EDU.
        Attempts reconnection if connection fails.
        """
        print("CoDrone: connect() called")
        with self.drone_lock:
            for attempt in range(3):
                try:
                    print(f"CoDrone: Attempting to pair (attempt {attempt+1}/3)...")
                    self.drone.pair()
                    print("CoDrone EDU connected.")
                    return True

                except Exception as e:
                    print(f"Connection failed (attempt {attempt+1}): {e}")
                    time.sleep(2)

            print("CoDrone: All connection attempts failed")
            return False


    # def handle_detection_case(self, case_type: str):
    #     """
    #     Handle different detection cases from AI system.
    #     Ensures takeoff before action and landing after.
        
    #     Args:
    #         case_type: "lost", "waving", "violence", "falling"
    #     """
    #     print(f"CoDrone: Handling case: {case_type}")
        
    #     case_handlers = {
    #         "lost": self._case_lost,
    #         "waving": self._case_waving,
    #         "violence": self._case_violence,
    #         "falling": self._case_falling
    #     }
        
    #     handler = case_handlers.get(case_type)
    #     if handler:
    #         # Run handler in separate thread to not block API response
    #         thread = threading.Thread(
    #             target=self._execute_case_with_flight, 
    #             args=(handler,), 
    #             daemon=True
    #         )
    #         thread.start()
    #         return True
    #     else:
    #         print(f"CoDrone: Unknown case type: {case_type}")
    #         return False

    def handle_detection_case(self, case_type):

        with self.case_lock:
            if self.case_running:
                print("Case already running")
                return False

            self.case_running = True

        def wrapped():

            case_handlers = {
                "lost": self._case_lost,
                "waving": self._case_waving,
                "violence": self._case_violence,
                "falling": self._case_falling
            }
            handler = case_handlers.get(case_type)
            try:
                self._execute_case_with_flight(handler)
            finally:
                with self.case_lock:
                    self.case_running = False

        threading.Thread(target=wrapped, daemon=True).start()


    def _execute_case_with_flight(self, case_handler):
        """
        Wrapper that ensures drone takes off, executes case, then lands.
        """
        try:
            # Ensure drone is in the air
            if not self._ensure_airborne():
                print("CoDrone: Failed to get airborne, aborting case handler")
                return
            
            # Execute the specific case handler
            case_handler()
            
            # Land after completing the action
            self._safe_land()
            
        except Exception as e:
            print(f"CoDrone: Error in case execution: {e}")
            import traceback
            traceback.print_exc()
            # Emergency land
            try:
                self._safe_land()
            except:
                pass


    def _ensure_airborne(self):
        """
        Ensure drone is airborne. Takes off if not already flying.
        Returns True if successful, False otherwise.
        """
        with self.flight_lock:
            if self.is_flying:
                print("CoDrone: Already airborne")
                return True
            
            print("CoDrone: Taking off...")
            try:
                with self.drone_lock:
                    self.drone.takeoff()
                
                time.sleep(3)  # Wait for stability
                self.is_flying = True
                print("CoDrone: Takeoff complete")
                return True
                
            except Exception as e:
                print(f"CoDrone: Takeoff failed: {e}")
                import traceback
                traceback.print_exc()
                return False


    def _safe_land(self):
        """
        Safely land the drone.
        """
        with self.flight_lock:
            if not self.is_flying:
                print("CoDrone: Already on ground")
                return
            
            print("CoDrone: Landing...")
            try:
                with self.drone_lock:
                    self.drone.land()
                
                time.sleep(2)  # Wait for landing to complete
                self.is_flying = False
                print("CoDrone: Landed successfully")
                
            except Exception as e:
                print(f"CoDrone: Landing error: {e}")
                # Still mark as not flying to allow retry
                self.is_flying = False


    def _case_lost(self):
        """
        Case 1: Waving (Lost) - Flash Yellow light WHILE moving forward 500cm
        """
        print("CoDrone: Case 1 - Waving (Lost)")
        
        # Create stop event for LED flashing
        stop_flashing = threading.Event()
        
        # Start LED flashing in separate thread
        def flash_yellow():
            try:
                while not stop_flashing.is_set():
                    with self.drone_lock:
                        self.drone.set_drone_LED(255, 255, 0, 100)  # Yellow
                    time.sleep(0.3)
                    
                    with self.drone_lock:
                        self.drone.set_drone_LED(0, 0, 0, 100)  # Off
                    time.sleep(0.3)
            except Exception as e:
                print(f"CoDrone: LED flashing error: {e}")
        
        # Start flashing thread
        flash_thread = threading.Thread(target=flash_yellow, daemon=True)
        flash_thread.start()
        
        try:
            # Move forward 500cm while lights are flashing
            print("CoDrone: Moving forward 500cm...")
            
            with self.drone_lock:
                self.drone.set_pitch(30) # Move forward at 30% power

            self.drone.move(duration=5.0) # Adjust based on testing

            with self.drone_lock:
                self.drone.set_pitch(0) # Stop
            print("CoDrone: Movement complete")
            
        except Exception as e:
            print(f"CoDrone: Error in case 1: {e}")
        
        finally:
            # Stop LED flashing
            stop_flashing.set()
            flash_thread.join(timeout=1)
            
            # Turn off LED
            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass
            
            print("CoDrone: Case 1 complete")


    def _case_waving(self):
        """Case 2: Waving (Ask for help) - Flash green light"""
        print("CoDrone: Case 2 - Waving (Ask for help)")
        
        try:
            # Flash green light (5 times)
            for _ in range(5):
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 255, 0, 100)  # Green
                time.sleep(0.3)
                
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)  # Off
                time.sleep(0.3)
            
            print("CoDrone: Case 2 complete")
            
        except Exception as e:
            print(f"CoDrone: Error in case 2: {e}")


    def _case_violence(self):
        """Case 3: Violence - Flash red light (urgent pattern)"""
        print("CoDrone: Case 3 - Violence")
        
        try:
            # for freq in range(700):
            #     with self.drone_lock:
            #         self.drone.drone_buzzer(freq, 80)
            #         # self.drone.controller_buzzer(400,300)
            #     time.sleep(0.05)

            # for freq in range(1400, 700, -100):
            #     with self.drone_lock:
            #         self.drone.drone_buzzer(freq, 80)
            #         # self.drone.controller_buzzer(400,300)
            #     time.sleep(0.05)
            # self.drone.controller_buzzer(400,300)
            # Flash red light with urgent buzzer pattern (10 times)
            for i in range(10):
                with self.drone_lock:
                    # Red light ON
                    self.drone.set_drone_LED(255, 0, 0, 100)  # Red
                    
                    # Urgent buzzer sound (alternating high/low tones for alarm effect)
                    if i % 2 == 0:
                        self.drone.drone_buzzer(800, 150)
                    else:
                        self.drone.drone_buzzer(1200, 150)
                    
                time.sleep(0.2)
                
                with self.drone_lock:
                    # Red light OFF
                    self.drone.set_drone_LED(0, 0, 0, 100)  # Off
                time.sleep(0.2)
            
            print("CoDrone: Case 3 complete")
            
        except Exception as e:
            print(f"CoDrone: Error in case 3: {e}")


    def _case_falling(self):
        """Case 4: Falling - Flash green light"""
        print("CoDrone: Case 4 - Falling")
        
        try:
            # Flash green light (5 times)
            for _ in range(5):
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 255, 0, 100)  # Green
                time.sleep(0.3)
                
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)  # Off
                time.sleep(0.3)
            
            print("CoDrone: Case 4 complete")
            
        except Exception as e:
            print(f"CoDrone: Error in case 4: {e}")

    def get_status(self):
        """
        Get the current status of the CoDrone EDU.
        
        Returns:
            dict: Status information including flight state, case status, and battery
        """
        with self.flight_lock:
            flight_status = "airborne" if self.is_flying else "grounded"
        
        with self.case_lock:
            case_status = "running" if self.case_running else "idle"
        
        return {
            "drone_type": "CoDrone EDU",
            "connected": self.drone is not None,
            "battery": self.get_battery(),
            "flight_status": flight_status,
            "is_flying": self.is_flying,
            "case_status": case_status,
            "case_running": self.case_running,
            "timestamp": time.time()
        }