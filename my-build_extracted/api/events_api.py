from __future__ import annotations
import asyncio, json, time
from typing import Any, Set, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

router = APIRouter()

_connections: Set[WebSocket] = set()

# batching & heartbeat
_batch_queue: "asyncio.Queue[dict]" = asyncio.Queue()
_batch_interval = 0.08   # 80ms: coalesce bursts without adding latency
_ping_interval  = 20.0   # app-level ping, complements server ping/pong.  :contentReference[oaicite:3]{index=3}
_idle_timeout   = 60.0   # drop dead sockets

async def _batch_pump():
    """Collect events for a brief window and send batches to all clients."""
    while True:
        items: List[dict] = []
        # wait for at least one item
        item = await _batch_queue.get()
        items.append(item)
        # gather more for a short window
        started = time.time()
        while (time.time() - started) < _batch_interval:
            try:
                items.append(_batch_queue.get_nowait())
            except asyncio.QueueEmpty:
                break
        payload = json.dumps(items[0] if len(items) == 1 else {"event": "batch", "items": items})
        dead = []
        for ws in list(_connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            _connections.discard(ws)

asyncio.get_event_loop().create_task(_batch_pump())

async def broadcast(message: Any) -> None:
    """Public API used by other modules. Enqueue; batcher will deliver."""
    if isinstance(message, (dict, list)):
        await _batch_queue.put(message)  # dict or list ok
    else:
        await _batch_queue.put({"event": "log", "data": str(message)})

async def _keepalive(ws: WebSocket):
    last_seen = time.time()
    try:
        while ws.client_state == WebSocketState.CONNECTED:
            # send app-level ping (helps through proxies/load balancers) :contentReference[oaicite:4]{index=4}
            await asyncio.sleep(_ping_interval)
            try:
                await ws.send_text(json.dumps({"event": "ping", "ts": time.time()}))
            except Exception:
                break
            # idle check
            if time.time() - last_seen > _idle_timeout:
                break
    except asyncio.CancelledError:
        pass

@router.websocket("/ws/events")
async def events_ws(websocket: WebSocket):
    await websocket.accept()
    _connections.add(websocket)
    ka = asyncio.create_task(_keepalive(websocket))
    try:
        while True:
            # receive client pings/pongs; treat anything as "alive"
            try:
                msg = await websocket.receive_text()
                # accept client 'pong' or 'ping' without further action
            except WebSocketDisconnect:
                break
            except Exception:
                break
    finally:
        ka.cancel()
        _connections.discard(websocket)
