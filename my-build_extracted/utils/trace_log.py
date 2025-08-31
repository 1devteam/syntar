from __future__ import annotations
from datetime import datetime
from pathlib import Path
from typing import List
from core import config

# Ensure log dir exists
config.ensure_dirs()
_LOG_PATH: Path = config.TRACE_LOG

def _stamp() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")

def log_trace(label: str, content: str | dict) -> None:
    """Append a single structured line to the trace log."""
    _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{_stamp()}] {label}: {content}\n"
    with _LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(line)

# Convenience wrappers used elsewhere
def trace_spawn(agent_name: str, agent_id: str) -> None:
    log_trace("SPAWN", f"{agent_name}:{agent_id}")

def trace_evolution(agent_name: str, trait: str) -> None:
    log_trace("EVOLVE", f"{agent_name} +{trait}")

# ----- functions expected by logs_api -----

def tail(path: Path, limit: int = 200) -> List[str]:
    """Return the last N lines from a file (safe if file is missing)."""
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        return lines[-limit:]
    except Exception:
        return []

def tail_logs(limit: int = 200, as_text: bool = False):
    """Return last N lines of the global trace log."""
    lines = tail(_LOG_PATH, limit)
    if as_text:
        return "\n".join(lines)
    return lines

def export_all() -> str:
    """Return the entire trace log as text (empty if none)."""
    if not _LOG_PATH.exists():
        return ""
    return _LOG_PATH.read_text(encoding="utf-8", errors="ignore")

def clear() -> None:
    """Truncate the trace log."""
    _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _LOG_PATH.write_text("", encoding="utf-8")
