from __future__ import annotations
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Body

from core.memory_core import list_forks, update_fork_status, get_fork
from core.report_core import load_all_forks
from utils.trace_log import log_trace

router = APIRouter()

@router.get("/forks")
def forks_list() -> Dict[str, Any]:
    return {"ok": True, "forks": load_all_forks()}

@router.get("/forks/{fork_id}")
def forks_get(fork_id: str) -> Dict[str, Any]:
    f = get_fork(fork_id)
    if not f:
        raise HTTPException(status_code=404, detail="fork not found")
    return {"ok": True, "fork": f}

@router.patch("/forks/{fork_id}")
def forks_action(fork_id: str, action: str = Body(embed=True)) -> Dict[str, Any]:
    if action not in {"STOP", "RESUME", "DELETE"}:
        raise HTTPException(status_code=400, detail="invalid action")
    new_status = {
        "STOP": "STOPPED",
        "RESUME": "ACTIVE",
        "DELETE": "DELETED",
    }[action]
    changed = update_fork_status(fork_id, new_status)
    if not changed:
        raise HTTPException(status_code=404, detail="fork not found")
    log_trace("FORK_ACTION", f"{fork_id}:{new_status}")
    return {"ok": True, "status": new_status}
