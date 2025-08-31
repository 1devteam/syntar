from __future__ import annotations
import asyncio, json, time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Optional

InvokeFn = Callable[[dict], Awaitable[dict]]

@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    invoke: InvokeFn
    enabled: bool = True
    timeout_sec: float = 10.0
    rate_per_min: int = 60  # simple local throttle token bucket
    _tokens: float = field(default=60.0, repr=False)
    _last_refill: float = field(default_factory=time.time, repr=False)

    async def call(self, args: dict) -> dict:
        if not self.enabled:
            return {"ok": False, "error": f"tool '{self.name}' disabled"}
        # token bucket (local best-effort)
        now = time.time()
        elapsed = now - self._last_refill
        refill = (self.rate_per_min / 60.0) * elapsed
        self._tokens = min(self.rate_per_min, self._tokens + refill)
        self._last_refill = now
        if self._tokens < 1.0:
            return {"ok": False, "error": "rate_limited"}
        self._tokens -= 1.0

        # timeout guard
        try:
            return await asyncio.wait_for(self.invoke(args), timeout=self.timeout_sec)
        except asyncio.TimeoutError:
            return {"ok": False, "error": "timeout"}
        except Exception as e:
            return {"ok": False, "error": f"{type(e).__name__}: {e}"}

_REGISTRY: Dict[str, Tool] = {}

def register(tool: Tool) -> None:
    _REGISTRY[tool.name] = tool

def get(name: str) -> Optional[Tool]:
    return _REGISTRY.get(name)

def list_tools() -> list[dict]:
    return [{
        "name": t.name,
        "description": t.description,
        "schema": t.schema,
        "enabled": t.enabled,
        "timeout_sec": t.timeout_sec,
        "rate_per_min": t.rate_per_min,
    } for t in _REGISTRY.values()]

def set_enabled(name: str, enabled: bool) -> bool:
    t = _REGISTRY.get(name)
    if not t: return False
    t.enabled = enabled
    return True
