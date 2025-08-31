from __future__ import annotations
from fastapi import APIRouter
from typing import Any, Dict

from core.memory_core import _load_memory
from core.metrics_core import snapshot_metrics
from core.mission_engine import engine

router = APIRouter()

@router.get("/fleet/summary")
async def fleet_summary() -> Dict[str, Any]:
    mem = _load_memory()
    return {
        "engine": {"running": engine.is_running()},
        "metrics": snapshot_metrics(),
        "forks": mem.get("forks", []),
    }
