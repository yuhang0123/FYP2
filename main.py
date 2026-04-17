from contextlib import asynccontextmanager
from drones.Tello import TelloDrone

import signal
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import time

tello_drone = TelloDrone()

def _handle_sigint(_sig, _frame):
    tello_drone.shutdown_event.set()

signal.signal(signal.SIGINT, _handle_sigint)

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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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