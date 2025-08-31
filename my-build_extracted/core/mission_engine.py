from __future__ import annotations
import asyncio, time
from typing import Dict, Any, List, Optional, Tuple
from contextlib import suppress

from core.memory_core import _load_memory, _atomic_write
from core.metrics_core import incr, record_duration
from core import mission_steps
from utils.trace_log import log_trace

def _pick_next_pending(missions: List[Dict[str, Any]]) -> Optional[int]:
    # choose by highest priority (default 0), then oldest created_ts
    candidates: List[Tuple[int, float, int]] = []
    for i, m in enumerate(missions):
        if m.get("status") == "pending":
            pr = int(m.get("priority", 0))
            ts = float(m.get("created_ts", 0.0))
            candidates.append((pr, ts, i))
    if not candidates:
        return None
    # sort: priority desc, timestamp asc
    candidates.sort(key=lambda x: (-x[0], x[1]))
    return candidates[0][2]

class MissionEngine:
    def __init__(self):
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._fork_workers: Dict[str, asyncio.Task] = {}
        self._paused_forks: set[str] = set()
        self._cancel_map: set[Tuple[str, int]] = set()
        self._nudge_evt = asyncio.Event()

    def is_running(self) -> bool:
        return self._running

    async def start(self) -> None:
        if self._running:
            return
        await self._recover_active_missions()
        self._running = True
        self._task = asyncio.create_task(self._run_loop(), name="mission-engine-loop")
        incr("engine_startups", 1)
        log_trace("ENGINE", "MissionEngine started")

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
        for t in list(self._fork_workers.values()):
            t.cancel()
        self._fork_workers.clear()
        log_trace("ENGINE", "MissionEngine stopped")

    def pause_fork(self, fork_id: str) -> None:
        self._paused_forks.add(fork_id)

    def resume_fork(self, fork_id: str) -> None:
        self._paused_forks.discard(fork_id)

    async def nudge(self) -> None:
        self._nudge_evt.set()

    def cancel_mission(self, fork_id: str, index: int) -> None:
        self._cancel_map.add((str(fork_id), int(index)))

    async def _recover_active_missions(self) -> None:
        from api.events_api import broadcast
        mem = _load_memory()
        forks: List[Dict[str, Any]] = list(mem.get("forks", []))
        touched = 0
        for f in forks:
            missions: List[Dict[str, Any]] = f.get("missions", [])
            for i, m in enumerate(missions):
                if m.get("status") == "active":
                    m["status"] = "pending"
                    m["progress"] = 0
                    m.pop("_started_ts", None)
                    touched += 1
                    try:
                        await broadcast({
                            "event": "mission_status_update",
                            "fork_id": str(f.get("id")),
                            "index": i,
                            "status": "pending",
                            "recovered": True
                        })
                    except Exception:
                        pass
        if touched:
            _atomic_write(mem)
            log_trace("ENGINE_RECOVER", f"reset {touched} missions to pending")

    async def _run_loop(self) -> None:
        from api.events_api import broadcast
        while self._running:
            try:
                mem = _load_memory()
                forks: List[Dict[str, Any]] = list(mem.get("forks", []))

                for f in forks:
                    fid = str(f.get("id") or "")
                    status = str(f.get("status", "UNKNOWN"))
                    if not fid or fid in self._paused_forks or status in {"STOPPED", "DELETED"}:
                        continue

                    worker = self._fork_workers.get(fid)
                    if worker is None or worker.done():
                        missions: List[Dict[str, Any]] = f.get("missions", [])
                        next_idx = _pick_next_pending(missions)
                        if next_idx is not None:
                            self._fork_workers[fid] = asyncio.create_task(
                                self._execute_mission(fid, next_idx),
                                name=f"mission-worker-{fid}"
                            )

                try:
                    await asyncio.wait_for(self._nudge_evt.wait(), timeout=1.0)
                except asyncio.TimeoutError:
                    pass
                self._nudge_evt.clear()
            except Exception as e:
                log_trace("ENGINE_ERR", f"{type(e).__name__}: {e}")
                await asyncio.sleep(1.0)

    async def _execute_mission(self, fork_id: str, index: int) -> None:
        from api.events_api import broadcast

        mem = _load_memory()
        fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
        if not fork:
            return
        missions: List[Dict[str, Any]] = fork.setdefault("missions", [])
        if not (0 <= index < len(missions)):
            return

        mission = missions[index]
        mission["status"] = "active"
        mission.setdefault("progress", 0)
        mission.setdefault("results", [])
        mission["_started_ts"] = time.time()
        _atomic_write(mem)
        incr("missions_started", 1)
        await broadcast({"event": "mission_status_update", "fork_id": fork_id, "index": index, "status": "active"})
        log_trace("ENGINE_RUN", f"start fork={fork_id} idx={index} desc={mission.get('description','')}")

        steps = mission.get("steps") or [{"type": "wait", "seconds": 1}] * 5
        total_steps = len(steps)

        for step_num, step in enumerate(steps, start=1):
            # cancel / pause / stop checks
            if (fork_id, index) in self._cancel_map:
                self._cancel_map.discard((fork_id, index))
                await self._mark_canceled(fork_id, index)
                return

            mem = _load_memory()
            fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
            if not fork:
                return
            if fork_id in self._paused_forks or fork.get("status") in {"STOPPED", "DELETED"}:
                await self._interrupt_to_pending(fork_id, index)
                return

            # retries logic
            retries = int(step.get("retries", 0))
            retry_delay = float(step.get("retry_delay", 0.5))
            attempt = 0
            result: Dict[str, Any] = {"ok": False, "error": "not executed"}

            while True:
                attempt += 1
                result = await mission_steps.run_step(step)
                if result.get("ok") or attempt > retries + 1:
                    break
                await asyncio.sleep(retry_delay)

            mission["results"].append(result)
            _atomic_write(mem)

            if not result.get("ok") and not step.get("continue_on_error", False):
                # hard fail
                await self._mark_failed(fork_id, index, result)
                return

            # progress update
            mem = _load_memory()
            fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
            if not fork:
                return
            missions = fork.setdefault("missions", [])
            if not (0 <= index < len(missions)):
                return
            missions[index]["progress"] = int(step_num / total_steps * 100)
            _atomic_write(mem)
            await broadcast({
                "event": "mission_progress",
                "fork_id": fork_id,
                "index": index,
                "progress": missions[index]["progress"],
                "step": step_num,
                "total_steps": total_steps,
            })

        # success
        mem = _load_memory()
        fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
        if not fork:
            return
        missions = fork.setdefault("missions", [])
        if 0 <= index < len(missions)):
            started = float(missions[index].get("_started_ts") or time.time())
            dur = max(0.0, time.time() - started)
            missions[index]["status"] = "done"
            missions[index]["progress"] = 100
            missions[index].pop("_started_ts", None)
            _atomic_write(mem)
            incr("missions_completed", 1)
            record_duration(dur)
            await broadcast({"event": "mission_status_update", "fork_id": fork_id, "index": index, "status": "done"})
            await broadcast({"event": "mission_done", "fork_id": fork_id, "index": index, "duration_sec": dur})
            log_trace("ENGINE_RUN", f"done fork={fork_id} idx={index} dur={dur:.2f}s")

    async def _interrupt_to_pending(self, fork_id: str, index: int) -> None:
        from api.events_api import broadcast
        mem = _load_memory()
        fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
        if not fork:
            return
        missions = fork.setdefault("missions", [])
        if 0 <= index < len(missions)):
            missions[index]["status"] = "pending"
            missions[index]["progress"] = 0
            missions[index].pop("_started_ts", None)
            _atomic_write(mem)
            incr("missions_interrupted", 1)
            await broadcast({
                "event": "mission_status_update",
                "fork_id": fork_id,
                "index": index,
                "status": "pending",
                "interrupted": True
            })
            log_trace("ENGINE_RUN", f"interrupt -> pending fork={fork_id} idx={index}")

    async def _mark_failed(self, fork_id: str, index: int, result: Dict[str, Any]) -> None:
        from api.events_api import broadcast
        mem = _load_memory()
        fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
        if not fork:
            return
        missions = fork.setdefault("missions", [])
        if 0 <= index < len(missions)):
            missions[index]["status"] = "failed"
            missions[index]["progress"] = max(0, int(missions[index].get("progress") or 0))
            _atomic_write(mem)
            incr("missions_failed", 1)
            await broadcast({
                "event": "mission_failed",
                "fork_id": fork_id,
                "index": index,
                "result": result
            })
            log_trace("ENGINE_RUN", f"failed fork={fork_id} idx={index} reason={result}")

    async def _mark_canceled(self, fork_id: str, index: int) -> None:
        from api.events_api import broadcast
        mem = _load_memory()
        fork = next((x for x in mem.get("forks", []) if str(x.get("id")) == fork_id), None)
        if not fork:
            return
        missions = fork.setdefault("missions", [])
        if 0 <= index < len(missions)):
            missions[index]["status"] = "canceled"
            missions[index]["progress"] = 0
            missions[index].pop("_started_ts", None)
            _atomic_write(mem)
            incr("missions_interrupted", 1)
            await broadcast({"event": "mission_canceled", "fork_id": fork_id, "index": index})
            log_trace("ENGINE_RUN", f"canceled fork={fork_id} idx={index}")

# Singleton
engine = MissionEngine()
