from __future__ import annotations
from fastapi import APIRouter
from core.mission_engine import engine

router = APIRouter()

@router.get("/health")
async def health():
    return {
        "ok": True,
        "engine_running": engine.is_running(),
    }
