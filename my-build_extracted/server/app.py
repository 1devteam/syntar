from __future__ import annotations
import os
from typing import Any, Dict
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.spawn_handler import spawn_agent
from core.report_core import load_all_forks
from core.memory_core import get_fork
from server.events import bus

app = FastAPI(title="Syntar Control API", version="0.1.0")

# CORS for local dev UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("API_CORS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SpawnBody(BaseModel):
    name: str
    traits: list[str] = []

@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"ok": "true"}

@app.get("/api/forks")
def list_forks() -> list[dict[str, Any]]:
    return load_all_forks()

@app.get("/api/forks/{fork_id}")
def fetch_fork(fork_id: str) -> dict[str, Any] | None:
    return get_fork(fork_id)

@app.post("/api/spawn")
async def api_spawn(body: SpawnBody) -> dict[str, Any]:
    result = spawn_agent(body.name, body.traits)
    # broadcast event (even on failure so the UI can show toast)
    await bus.publish("spawn_result", result)
    return result

# Live events over WebSocket
@app.websocket("/ws/events")
async def ws_events(ws: WebSocket):
    await ws.accept()
    queue = await bus.subscribe()
    try:
        while True:
            msg = await queue.get()
            await ws.send_text(msg)
    except WebSocketDisconnect:
        pass
    finally:
        await bus.unsubscribe(queue)
