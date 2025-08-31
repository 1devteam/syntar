from __future__ import annotations
from pathlib import Path
import json
from typing import Dict, Any, List, Optional

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
FORKS_FILE = DATA / "forks.json"
DATA.mkdir(parents=True, exist_ok=True)

def _load() -> List[Dict[str, Any]]:
    if not FORKS_FILE.exists():
        return []
    try:
        return json.loads(FORKS_FILE.read_text())
    except Exception:
        return []

def _save(forks: List[Dict[str, Any]]):
    FORKS_FILE.write_text(json.dumps(forks, indent=2))

def log_fork_spawn(fork: Dict[str, Any]):
    forks = _load()
    forks.append(fork)
    _save(forks)

def list_forks() -> List[Dict[str, Any]]:
    return _load()

def get_fork(fid: str) -> Optional[Dict[str, Any]]:
    for f in _load():
        if f.get("id") == fid:
            return f
    return None

def update_fork_status(fid: str, status: str) -> bool:
    forks = _load()
    changed = False
    for f in forks:
        if f.get("id") == fid:
            f["status"] = status
            changed = True
    if changed:
        _save(forks)
    return changed
