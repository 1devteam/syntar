from __future__ import annotations
import json, os, time
from pathlib import Path
from typing import Any, Dict
from core import config

_METRICS_PATH: Path = config.path_in("memory", "engine_metrics.json")

_DEFAULT = {
    "engine_startups": 0,
    "missions_started": 0,
    "missions_completed": 0,
    "missions_interrupted": 0,
    "missions_failed": 0,
    "avg_duration_sec": 0.0,  # rolling mean
    "last_completed_ts": None,
}

def _load() -> Dict[str, Any]:
    if not _METRICS_PATH.exists():
        return dict(_DEFAULT)
    try:
        return json.loads(_METRICS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return dict(_DEFAULT)

def _save(d: Dict[str, Any]) -> None:
    _METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = _METRICS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2), encoding="utf-8")
    tmp.replace(_METRICS_PATH)

def incr(key: str, by: int = 1) -> None:
    m = _load()
    m[key] = int(m.get(key, 0)) + by
    _save(m)

def record_duration(seconds: float) -> None:
    m = _load()
    n_done = int(m.get("missions_completed", 0))
    prev = float(m.get("avg_duration_sec", 0.0))
    # online mean update using n_done as count before adding current
    new_avg = prev + (seconds - prev) / max(1, n_done + 1)
    m["avg_duration_sec"] = new_avg
    m["last_completed_ts"] = int(time.time())
    _save(m)

def read() -> Dict[str, Any]:
    return _load()
