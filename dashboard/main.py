
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
import httpx
import asyncio
import os

app = FastAPI()

# --- REST Endpoints: Proxy to Tello Service ---
# Use host.docker.internal for Docker-to-host communication on Windows/MacOS
TELLO_SERVICE_URL = os.getenv("TELLO_SERVICE_URL", "http://host.docker.internal:8500")

@app.get("/status/battery")
async def get_battery():
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{TELLO_SERVICE_URL}/status/battery")
        return resp.json()

@app.get("/status/damage")
async def get_damage():
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{TELLO_SERVICE_URL}/status/damage")
        return resp.json()

@app.get("/status/health")
async def get_health():
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{TELLO_SERVICE_URL}/status/health")
        return resp.json()

# --- WebSocket for real-time status: Proxy ---
@app.websocket("/ws/status")
async def websocket_status(websocket: WebSocket):
    await websocket.accept()
    async with httpx.AsyncClient() as client:
        async with client.stream("GET", f"{TELLO_SERVICE_URL}/ws/status") as ws_resp:
            async for chunk in ws_resp.aiter_bytes():
                await websocket.send_bytes(chunk)

# --- Video Streaming: Proxy ---
@app.get("/video/stream")
async def video_stream():
    async with httpx.AsyncClient() as client:
        async with client.stream("GET", f"{TELLO_SERVICE_URL}/video/stream") as resp:
            return StreamingResponse(resp.aiter_bytes(), media_type="multipart/x-mixed-replace; boundary=frame")

# --- Main for local run ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
