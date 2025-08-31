from __future__ import annotations
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Body

from core.mission_core import add_mission, list_missions_for_fork
from utils.trace_log import log_trace

router = APIRouter()

@router.get("/forks/{fork_id}/missions")
def missions_list(fork_id: str) -> Dict[str, Any]:
    return {"ok": True, "missions": list_missions_for_fork(fork_id)}

@router.post("/forks/{fork_id}/missions")
def missions_add(fork_id: str, title: str = Body(..., embed=True)) -> Dict[str, Any]:
    mid = add_mission(fork_id=fork_id, title=title)
    if not mid:
        raise HTTPException(status_code=400, detail="unable to add mission")
    log_trace("MISSION_ADD", f"{fork_id}:{title}")
    return {"ok": True, "mission_id": mid}
