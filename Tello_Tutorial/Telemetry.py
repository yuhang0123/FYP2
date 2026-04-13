import cv2
from djitellopy import tello

def get_orientation_data(drone):
    """
    Main orientation data needed for operation
    """
    pitch = 'Pitch: ' + str(drone.get_pitch()) + '°'
    roll = 'Roll: ' + str(drone.get_roll()) + '°'
    yaw = 'Yaw: ' + str(drone.get_yaw()) + '°'
    vgx = 'Speed X: ' + str(drone.get_speed_x()) + 'm/s'
    vgy = 'Speed Y: ' + str(drone.get_speed_y()) + 'm/s'
    vgz = 'Speed Z: ' + str(drone.get_speed_z()) + 'm/s'
    agx = 'Acceleration X: ' + str(drone.get_acceleration_x()) + 'cm/s²'
    agy = 'Acceleration Y: ' + str(drone.get_acceleration_y()) + 'cm/s²'
    agz = 'Acceleration Z: ' + str(drone.get_acceleration_z()) + 'cm/s²'

    print(
        pitch + "\n" +
        roll + "\n" +
        yaw + "\n" +
        vgx + "\n" +
        vgy + "\n" +
        vgz + "\n" +
        agx + "\n" +
        agy + "\n" +
        agz)
    
def get_status_data(drone):
    """
    Main status data for operation
    """
    activeMotorTime = drone.get_flight_time()
    battery = drone.get_battery()
    height = drone.get_height()
    tof = drone.get_distance_tof() # cm
    templ = drone.get_lowest_temperature()
    temph = drone.get_highest_temperature()
    avgTemp = drone.get_temperature()
    barometer = drone.get_barometer()
    return activeMotorTime, battery, height, tof, templ, temph, avgTemp, barometer

def process_tello_video(drone):
    """
    Process video stream from Tello drone
    """
    # create video capture object
    cap = cv2.VideoCapture('udp://0.0.0.0:11111', cv2.CAP_FFMPEG)

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to receive frame")
            break

        # get status data
        activeMotorTime, battery, height, tof, templ, temph, avgTemp, barometer = get_status_data(drone)
        # display orientation data
        get_orientation_data(drone)

        # if we want to display status data on video stream
        cv2.putText(frame,
                    'Active Motor Time: ' + str(activeMotorTime) + 's', # display text
                    (10, 20), # origin point
                    cv2.FONT_HERSHEY_SIMPLEX, # font
                    0.5, # font scale
                    (255, 255, 255), # color
                    1 # thickness
        )

        cv2.imshow("Tello Stream with Sensor Data", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    drone.end()

drone = tello.Tello()
drone.connect()
drone.streamon() # start the drones camera stream
# time.sleep(3)    # wait longer for stream to initialize
process_tello_video(drone)