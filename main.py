from contextlib import asynccontextmanager
from drones.Tello import TelloDrone

import threading
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import time

tello_drone = TelloDrone()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # connect drone
    tello_drone.connect()
    time.sleep(5)

    # start movement thread
    movement_thread = threading.Thread(
        target=tello_drone.start_movement,
        daemon=True
    )
    movement_thread.start()
    yield

    # This runs on shutdown (e.g., Ctrl+C)
    tello_drone.shutdown_event.set()

app = FastAPI(lifespan=lifespan)


# @app.on_event("startup")
# def startup():
#     # connect drone
#     tello_drone.connect()

#     # start movement thread
#     movement_thread = threading.Thread(
#         target=tello_drone.start_movement,
#         daemon=True
#     )
#     movement_thread.start()


@app.get("/video")
def video_feed():
    return StreamingResponse(
        tello_drone.gen_video_stream(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/status")
def drone_status():
    return tello_drone.get_status()