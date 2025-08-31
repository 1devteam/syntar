from __future__ import annotations
import asyncio
import json
from typing import AsyncIterator
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse, StreamingResponse
from utils.trace_log import tail as tail_logs, export_all, clear as clear_logs
from core import config

router = APIRouter()

@router.get("/logs")
async def get_logs(n: int = Query(200, ge=1, le=5000)):
    return JSONResponse(tail_logs(n))

@router.get("/logs/export")
async def export_logs():
    return JSONResponse(export_all())

@router.delete("/logs/clear")
async def clear_logs_api():
    clear_logs()
    return {"ok": True}

@router.get("/logs/stream")
async def stream_logs(n: int = Query(100, ge=1, le=5000)):
    """
    Very light Server-Sent Events (SSE) stream of appended log lines.
    Clients: new EventSource('/api/logs/stream?n=200')
    """
    from pathlib import Path
    log_path: Path = config.TRACE_LOG

    async def gen() -> AsyncIterator[bytes]:
        # send initial snapshot
        snapshot = tail_logs(n)
        yield f"data: {json.dumps(snapshot, ensure_ascii=False)}\n\n".encode("utf-8")

        # naive tail: poll for file growth
        last_size = log_path.stat().st_size if log_path.exists() else 0
        while True:
            await asyncio.sleep(1.0)
            if not log_path.exists():
                continue
            size = log_path.stat().st_size
            if size > last_size:
                # send only the new tail window to keep it simple
                data = tail_logs(n)
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")
                last_size = size

    return StreamingResponse(gen(), media_type="text/event-stream")
