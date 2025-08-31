from __future__ import annotations
import time
import threading
from typing import Dict, Any, Callable
from core import memory_core
from utils import trace_log

# Simple registry of mission handlers
MISSION_HANDLERS: Dict[str, Callable[[Dict[str, Any]], str]] = {}

def register_mission(name: str):
    """Decorator to register a mission handler."""
    def decorator(func: Callable[[Dict[str, Any]], str]):
        MISSION_HANDLERS[name] = func
        return func
    return decorator

def run_mission(fork_id: str, mission: Dict[str, Any]) -> None:
    """Run a mission in a background thread."""
    def worker():
        mission_type = mission.get("type", "unknown")
        handler = MISSION_HANDLERS.get(mission_type)
        trace_log.log_trace("MISSION_START", f"{fork_id}:{mission_type}")
        if handler:
            try:
                result = handler(mission)
                trace_log.log_trace("MISSION_DONE", f"{fork_id}:{mission_type} -> {result}")
            except Exception as e:
                trace_log.log_trace("MISSION_FAIL", f"{fork_id}:{mission_type} error {e}")
        else:
            trace_log.log_trace("MISSION_FAIL", f"{fork_id}:{mission_type} has no handler")

        # update fork status in memory
        memory_core.update_fork_status(fork_id, "IDLE")

    threading.Thread(target=worker, daemon=True).start()


# --- Example builtin missions ---

@register_mission("echo")
def mission_echo(mission: Dict[str, Any]) -> str:
    """Echo mission simply repeats the payload."""
    return mission.get("payload", "no payload")

@register_mission("sleep")
def mission_sleep(mission: Dict[str, Any]) -> str:
    """Sleep mission waits for N seconds."""
    seconds = int(mission.get("seconds", 1))
    time.sleep(seconds)
    return f"Slept {seconds}s"
