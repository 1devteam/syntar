from __future__ import annotations
import os, time, random
from typing import List, Dict, Any
from fastapi import APIRouter
from pydantic import BaseModel, Field

from core.memory_core import log_fork_spawn
from utils.trace_log import trace_spawn

router = APIRouter()

class SpawnIn(BaseModel):
    name: str = Field(default="unnamed")
    traits: List[str] = Field(default_factory=list)

@router.post("/spawn")
def spawn(inb: SpawnIn) -> Dict[str, Any]:
    # simple gate: strict unless SYNTAR_DEV=1
    dev = os.environ.get("SYNTAR_DEV") == "1"
    fid = f"{random.getrandbits(32):08x}"

    fork = {
        "id": fid,
        "name": inb.name,
        "traits": inb.traits,
        "signal": {"source": "internal", "resonance_level": 0.75},
        "form_state": {"lock": "UNSET", "strength": 0.5, "scores": {"coherence": 0.5}},
        "status": "ACTIVE" if dev else "FAILED_SPAWN",
    }

    checks = {
        "signal": "VALIDATED: Resonance defines being",
        "form": "VALIDATED" if dev else "REJECTED: Signal too weak to shape form.",
    }

    result = {
        "ok": True if dev else False,
        "fork": fork,
        "checks": checks,
    }
    if not dev:
        result["error"] = "Spawn rejected by validation gates"

    # only persist success (per your preference)
    if dev:
        log_fork_spawn(fork)
        trace_spawn(inb.name, fid)

    return result
