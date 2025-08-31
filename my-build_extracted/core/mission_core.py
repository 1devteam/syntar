from __future__ import annotations
from pathlib import Path
from typing import List, Dict
import json
from core import config

# Store missions alongside fork_memory.json
MISSIONS_FILE: Path = config.MEMORY_DIR / "missions.json"

def _load() -> Dict[str, List[str]]:
    if not MISSIONS_FILE.exists():
        return {}
    try:
        return json.loads(MISSIONS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def _save(data: Dict[str, List[str]]) -> None:
    MISSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    MISSIONS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def add_mission(fork_id: str, mission: str) -> None:
    data = _load()
    data.setdefault(fork_id, []).append(mission)
    _save(data)

def list_missions_for_fork(fork_id: str) -> List[str]:
    return _load().get(fork_id, [])

def clear_missions(fork_id: str | None = None) -> None:
    if not MISSIONS_FILE.exists():
        return
    if fork_id is None:
        # wipe all
        MISSIONS_FILE.unlink(missing_ok=True)
        return
    data = _load()
    if fork_id in data:
        data[fork_id] = []
        _save(data)
