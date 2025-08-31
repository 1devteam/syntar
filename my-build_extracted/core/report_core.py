from __future__ import annotations
from typing import List, Dict, Any
from core.memory_core import list_forks

def load_all_forks() -> List[Dict[str, Any]]:
    """Return all forks as list of dicts."""
    return list_forks()
