from __future__ import annotations
import os
from typing import Dict, Any, List
from agents.fork_core import SyntarFork
from utils.trace_log import trace_spawn
from core.memory_core import log_fork_spawn

DEV_MODE = os.environ.get("SYNTAR_DEV", "0").lower() in ("1","true","yes","on")

def spawn_agent(name: str, base_traits: List[str] | None = None) -> Dict[str, Any]:
    fork = SyntarFork(name, base_traits or [])
    sig = fork.validate_signal()
    frm = fork.validate_form()

    if DEV_MODE:
        # dev gate: pass anything that's not an explicit REJECT
        ok = "REJECTED" not in (sig, frm)
    else:
        # strict gate: both must be VALIDATED or WEAK, and no REJECT anywhere
        ok = (sig in ("VALIDATED", "WEAK")) and (frm in ("VALIDATED", "WEAK"))

    state = fork.get_state()

    if ok:
        state["status"] = "ACTIVE"
        trace_spawn(state["name"], state["id"])
        log_fork_spawn(state)
        return {
            "ok": True,
            "fork": state,
            "checks": {"signal": sig, "form": frm},
            "message": "Spawn successful (DEV MODE)" if DEV_MODE else "Spawn successful",
        }

    state["status"] = "FAILED_SPAWN"
    return {
        "ok": False,
        "fork": state,
        "checks": {"signal": sig, "form": frm},
        "error": "Spawn rejected by validation gates",
    }
