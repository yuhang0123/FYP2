# 1. Import the tello module from djitellopy library
from djitellopy import tello
import time

# 2. Create instance of Tello object
drone = tello.Tello()

# 3. Connect to the drone
# connect() allows us to enter sdk mode and establish communication
drone.connect()

# 4. Send the takeoff command to the drone : Allow it to raise off the ground
# sometimes might take too long time to takeoff and throw an error
drone.takeoff()

# Wait for drone to stabilize after takeoff
time.sleep(3)

# Rotate 360 degrees in smaller increments (4 x 90 degrees)
for i in range(4):
    drone.rotate_clockwise(90)
    time.sleep(1)  # Brief pause between rotations

# 5. Send the land command to the drone : Allow it to descend and land
drone.land()

# 6. End the script
# drone.reboot() # Optonal (for testing purposes)
drone.end()