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
        self.battery = self.drone.get_battery()
        self.altitude = self.drone.get_height()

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
        Case 1: Lost Rescue Mode

        Behavior:
        1. Flash yellow continuously
        2. Gradually move forward
        3. Gradually increase altitude
        4. Hover and stabilize
        5. Land safely
        """

        print("CoDrone: Case 1 - Lost Rescue Mode")

        stop_flashing = threading.Event()

        # =========================================================
        # YELLOW FLASHING THREAD
        # =========================================================
        def flash_yellow():

            try:

                while not stop_flashing.is_set():

                    with self.drone_lock:
                        self.drone.set_drone_LED(255, 255, 0, 100)

                    time.sleep(0.6)

                    with self.drone_lock:
                        self.drone.set_drone_LED(0, 0, 0, 100)

                    time.sleep(0.6)

            except Exception as e:
                print("LED Flash Error:", e)

        # Start flashing thread
        flash_thread = threading.Thread(
            target=flash_yellow,
            daemon=True
        )

        flash_thread.start()

        try:

            # =====================================================
            # STEP 1: FORWARD + ASCENDING MOVEMENT
            # =====================================================
            print("CoDrone: Flying forward while ascending...")

            # Small movement bursts improve stability
            for step in range(20):

                print(f"Movement Step {step + 1}/20")

                with self.drone_lock:

                    if step < 6:
                        self.drone.set_throttle(5)
                        self.drone.move(duration=0.2)

                        self.drone.set_throttle(0)
                    
                    else:
                        # Move forward
                        self.drone.set_pitch(50)

                        # Slowly increase altitude
                        # self.drone.set_throttle(25)

                        # Small movement duration
                        self.drone.move(duration=0.2)

                        # Stop movement briefly
                        self.drone.set_pitch(0)
                        # self.drone.set_throttle(0)

                # Small pause improves BLE stability
                time.sleep(0.2)

            print("CoDrone: Forward ascent complete")

            # =====================================================
            # STEP 2: HOVER / STABILIZE
            # =====================================================
            print("CoDrone: Stabilizing before landing...")

            with self.drone_lock:
                self.drone.hover()

            time.sleep(3)

            # =====================================================
            # STEP 3: STOP LED FLASHING
            # =====================================================
            stop_flashing.set()
            flash_thread.join(timeout=1)

            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass

            # =====================================================
            # STEP 4: LAND
            # =====================================================
            print("CoDrone: Landing...")

            self._safe_land()

            print("CoDrone: Case 1 complete")

        except Exception as e:

            print(f"CoDrone: Error in case 1: {e}")

            # Stop LED thread
            stop_flashing.set()

            try:
                flash_thread.join(timeout=1)
            except:
                pass

            # Turn off LEDs
            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass

            # Emergency landing
            try:
                self._safe_land()
            except:
                pass


    def _case_waving(self):
        """Case 2: Waving (Ask for help) - Flash green light"""
        print("CoDrone: Case 2 - Waving (Ask for help)")
        
        stop_flashing = threading.Event()

        # =========================================================
        # GREEN FLASHING THREAD
        # =========================================================
        def flash_green():

            try:

                while not stop_flashing.is_set():

                    with self.drone_lock:
                        self.drone.set_drone_LED(0, 255, 0, 100) # Green

                    time.sleep(0.6)

                    with self.drone_lock:
                        self.drone.set_drone_LED(0, 0, 0, 100) # Off

                    time.sleep(0.6)

            except Exception as e:
                print("LED Flash Error:", e)

        # Start flashing thread
        flash_thread = threading.Thread(
            target=flash_green,
            daemon=True
        )

        flash_thread.start()

        try:

            # =====================================================
            # STEP 1: FORWARD + ASCENDING MOVEMENT
            # =====================================================
            # print("CoDrone: Flying forward while ascending...")

            # # Small movement bursts improve stability
            # for step in range(25):

            #     print(f"Movement Step {step + 1}/25")

            #     with self.drone_lock:

            #         if step < 10:
            #             # Move forward
            #             self.drone.set_pitch(35)

            #             # Small movement duration
            #             self.drone.move(duration=0.2)

            #             # Stop movement briefly
            #             self.drone.set_pitch(0)
            #             self.drone.set_throttle(0)
            #         elif step < 15: 
            #             print("Turning")
            #             # Turn drone with 180 degree within 10 to 15 steps
            #             self.drone.set_yaw(80)
            #             self.drone.move(duration=0.2)

            #             # Stop movement briefly
            #             self.drone.set_yaw(0)
            #             self.drone.set_throttle(0)
            #         else:
            #             # Move forward
            #             self.drone.set_pitch(35)

            #             # Small movement duration
            #             self.drone.move(duration=0.2)

            #             # Stop movement briefly
            #             self.drone.set_pitch(0)
            #             self.drone.set_throttle(0)

            #     # Small pause improves BLE stability
            #     time.sleep(0.2)

            # print("CoDrone: Forward ascent complete")

            # # =====================================================
            # # STEP 2: HOVER / STABILIZE
            # # =====================================================
            # print("CoDrone: Stabilizing before landing...")

            # with self.drone_lock:
            #     self.drone.hover()

            # time.sleep(3)

            # =====================================================
            # STEP 3: STOP LED FLASHING
            # =====================================================
            stop_flashing.set()
            flash_thread.join(timeout=1)

            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass

            # =====================================================
            # STEP 4: LAND
            # =====================================================
            print("CoDrone: Landing...")

            self._safe_land()

            print("CoDrone: Case 1 complete")

        except Exception as e:

            print(f"CoDrone: Error in case 1: {e}")

            # Stop LED thread
            stop_flashing.set()

            try:
                flash_thread.join(timeout=1)
            except:
                pass

            # Turn off LEDs
            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass

            # Emergency landing
            try:
                self._safe_land()
            except:
                pass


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
        
        stop_flashing = threading.Event()

        # =========================================================
        # GREEN FLASHING THREAD
        # =========================================================
        def flash_green():

            try:

                while not stop_flashing.is_set():

                    with self.drone_lock:
                        self.drone.set_drone_LED(0, 255, 0, 100) # Green

                    time.sleep(0.6)

                    with self.drone_lock:
                        self.drone.set_drone_LED(0, 0, 0, 100) # Off

                    time.sleep(0.6)

            except Exception as e:
                print("LED Flash Error:", e)

        # Start flashing thread
        flash_thread = threading.Thread(
            target=flash_green,
            daemon=True
        )

        flash_thread.start()

        try:

            # =====================================================
            # STEP 1: FORWARD + ASCENDING MOVEMENT
            # =====================================================
            # print("CoDrone: Flying forward while ascending...")

            # Small movement bursts improve stability
            # for step in range(10):

            #     print(f"Movement Step {step + 1}/10")

            #     with self.drone_lock:

            #         if step < 10:
            #             # Move forward
            #             self.drone.set_pitch(35)

            #             # Small movement duration
            #             self.drone.move(duration=0.2)

            #             # Stop movement briefly
            #             self.drone.set_pitch(0)
            #             self.drone.set_throttle(0)
            #         elif step < 15: 
            #             # Turn drone with 180 degree within 10 to 15 steps
            #             self.drone.set_yaw(80)
            #             self.drone.move(duration=0.2)

            #             # Stop movement briefly
            #             self.drone.set_yaw(0)
            #             self.drone.set_throttle(0)
            #         else:
            #             # Move forward
            #             self.drone.set_pitch(35)

            #             # Small movement duration
            #             self.drone.move(duration=0.2)

            #             # Stop movement briefly
            #             self.drone.set_pitch(0)
            #             self.drone.set_throttle(0)

            #     # Small pause improves BLE stability
            #     time.sleep(0.2)

            # print("CoDrone: Forward ascent complete")

            # # =====================================================
            # # STEP 2: HOVER / STABILIZE
            # # =====================================================
            # print("CoDrone: Stabilizing before landing...")

            # with self.drone_lock:
            #     self.drone.hover()

            # time.sleep(3)

            # =====================================================
            # STEP 3: STOP LED FLASHING
            # =====================================================
            stop_flashing.set()
            flash_thread.join(timeout=1)

            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass

            # =====================================================
            # STEP 4: LAND
            # =====================================================
            print("CoDrone: Landing...")

            self._safe_land()

            print("CoDrone: Case 1 complete")

        except Exception as e:

            print(f"CoDrone: Error in case 1: {e}")

            # Stop LED thread
            stop_flashing.set()

            try:
                flash_thread.join(timeout=1)
            except:
                pass

            # Turn off LEDs
            try:
                with self.drone_lock:
                    self.drone.set_drone_LED(0, 0, 0, 100)
            except:
                pass

            # Emergency landing
            try:
                self._safe_land()
            except:
                pass

    def get_status(self):

        try:

            # =====================================================
            # IF MISSION RUNNING
            # DO NOT ACCESS DRONE TELEMETRY
            # =====================================================
            if self.case_running:

                return {
                    "drone_type": "CoDrone EDU",
                    "connected": True,
                    "battery": self.battery,
                    "health": "Connected",
                    "altitude": self.altitude + 100,
                    "is_flying": self.is_flying,
                    "timestamp": time.time()
                }

            # =====================================================
            # NORMAL STATUS ACCESS
            # =====================================================
            with self.drone_lock:

                self.battery = self.drone.get_battery()
                self.altitude = self.drone.get_height()

            return {
                "drone_type": "CoDrone EDU",
                "connected": True,
                "battery": self.battery,
                "health": "Connected",
                "altitude": self.altitude + 100,
                "is_flying": self.is_flying,
                "timestamp": time.time()
            }

        except Exception as e:

            print("Status Error:", e)

            return {
                "drone_type": "CoDrone EDU",
                "connected": False,
                "battery": -1,
                "health": str(e),
                "altitude": -1,
                "is_flying": self.is_flying,
                "timestamp": time.time()
            }