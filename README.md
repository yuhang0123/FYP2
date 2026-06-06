# Drone Search & Rescue Backend

A FastAPI backend that coordinates a **DJI Tello** (video/surveillance drone) and a **CoDrone EDU** (response drone) for AI-triggered search and rescue scenarios. An external AI system detects events and posts alerts to this server, which then orchestrates the appropriate drone response.

## Architecture

```
AI Detection System  →  POST /api/alert  →  FastAPI Backend
                                                 ├── TelloDrone   (video stream, sweeping movement)
                                                 └── CodroneEduDrone  (response actions: LED signals, flight maneuvers)
```

## Drone Roles

| Drone | Role |
|---|---|
| DJI Tello | Live video feed (`/video`), autonomous left-right sweep pattern |
| CoDrone EDU | Response drone — reacts to AI detections with flight maneuvers and LED signals |

## Detection Cases

| Case | Trigger | CoDrone Behavior |
|---|---|---|
| `lost` | Person appears lost | Flash yellow LED, fly forward + turn 180°, hover, land |
| `waving` | Person waving for help | Flash green LED, land |
| `falling` | Person falling | Flash green LED, land |

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/video` | MJPEG video stream from Tello |
| `GET` | `/tello/status` | Tello battery, health, altitude |
| `GET` | `/codrone/status` | CoDrone battery, health, altitude, flight state |
| `POST` | `/api/alert` | Trigger a drone response (see payload below) |

### Alert Payload

```json
{
  "case": "lost"
}
```

`case` is required; `confidence` and `timestamp` are optional.

## Running

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Both drones must be powered on and paired/connected before starting the server. On startup the server connects to both drones, starts status polling, and the Tello begins its sweep pattern automatically.

## Prerequisites

- Python 3.10+
- DJI Tello connected via Wi-Fi
- CoDrone EDU paired via Bluetooth

Key packages: `fastapi`, `uvicorn`, `djitellopy`, `codrone-edu`, `opencv-python`, `pydantic`

## Troubleshooting

**Port in use (UDP 11111 — Tello):**

```powershell
netstat -ano | findstr 11111
taskkill /PID <pid> /F
```

**Tello video stream unavailable:** Confirm `streamon()` succeeded and no firewall blocks UDP 11111.

**CoDrone not pairing:** Ensure Bluetooth is enabled and the drone is powered on before the server starts.
