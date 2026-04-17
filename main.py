from contextlib import asynccontextmanager
from drones.Tello import TelloDrone

import asyncio
import signal
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

tello_drone = TelloDrone()

def _handle_sigint(_sig, _frame):
    tello_drone.shutdown_event.set()
    signal.raise_signal(signal.SIGTERM)

signal.signal(signal.SIGINT, _handle_sigint)

@asynccontextmanager
async def lifespan(app: FastAPI):
    tello_drone.connect()
    await asyncio.sleep(5)

    tello_drone.start_status_polling()

    movement_thread = threading.Thread(target=tello_drone.start_movement, daemon=True)
    movement_thread.start()

    yield

    tello_drone.shutdown_event.set()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/video")
def video_feed():
    return StreamingResponse(
        tello_drone.gen_video_stream(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/status")
def drone_status():
    return tello_drone.get_status()
