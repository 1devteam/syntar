from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List, Dict, Any
import asyncio, json

router = APIRouter()
clients: List[WebSocket] = []

async def broadcast(event: Dict[str, Any]):
    dead = []
    for ws in clients:
        try:
            await ws.send_text(json.dumps(event))
        except Exception:
            dead.append(ws)
    for d in dead:
        if d in clients:
            clients.remove(d)

@router.websocket("/ws/events")
async def events_ws(ws: WebSocket):
    await ws.accept()
    clients.append(ws)
    try:
        while True:
            await asyncio.sleep(60)
    except WebSocketDisconnect:
        if ws in clients:
            clients.remove(ws)
