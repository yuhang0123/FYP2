## Firmware Updates & 
Visit **DroneBlocks** Youtube Channel to learn more on this

## Coding Environment Setup
1. Download Python extension in VsCode
2. Download DJITelloPy library: `pip install djitellopy`
3. Make sure using Tello SDK 2.0

## Documentation 
[Tello Docs](https://github.com/damiafuentes/DJITelloPy/blob/master/djitellopy/tello.py)

## QnA/Errors
### <u>Error Not joystick</u><br>
In SDK mode, every command has a default timeout (~ 7 seconds). If a movement (eg rotate_clockwise(360)) taking more than 7 seconds, it might not be able to execute the command. We could split into multiple commands where each only rotates 90 degrees or use **joystick mode** which allow more complex actions.

<br>

### <u>SDK Mode vs Joystick Mode</u><br>

| SDK | Joystick |
| --- | --- |
| send specific action commands to drone | send continuous control signals to drone |
| sequentially finish every command sent | control 4 parameters (roll, pitch, yaw, throttle) simultaneously |
| easier | complex as requires continuous input |
| better for automated flights | better for smooth, flowing movements |

**roll:** left/right tilt<br>
**pitch:** forward/backward tilt<br>
**yaw:** rotation<br>
**throttle:** up/down<br>

<br>

### <u>Frame Retrieval Method</u>
| get_frame_read() | VideoCapture() |
| --- | --- |
| create a background thread that continuously read frames | require to read() manually every time needed a frame |
| require PyAV ibrary | require ffmpeg |
| not always compatible with Windows | reliable |



