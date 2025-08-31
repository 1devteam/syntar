from fastapi import APIRouter
from fastapi import BackgroundTasks
from core.mission_engine import engine

router = APIRouter()

@router.get("/engine/status")
async def engine_status():
    return {"running": engine.is_running()}

@router.post("/engine/start")
async def engine_start():
    await engine.start()
    return {"ok": True}

@router.post("/engine/stop")
async def engine_stop():
    await engine.stop()
    return {"ok": True}

@router.post("/engine/pause/{fork_id}")
async def engine_pause_fork(fork_id: str):
    engine.pause_fork(fork_id)
    return {"ok": True, "fork_id": fork_id, "paused": True}

@router.post("/engine/resume/{fork_id}")
async def engine_resume_fork(fork_id: str):
    engine.resume_fork(fork_id)
    return {"ok": True, "fork_id": fork_id, "paused": False}

def tidy_backups():
    # keep last 10 memory backups
    from core.memory_core import _BACKUP_DIR
    try:
        files = sorted([p for p in _BACKUP_DIR.glob("fork_memory.*.json")], key=lambda p: p.stat().st_mtime, reverse=True)
        for p in files[10:]:
            p.unlink(missing_ok=True)
    except Exception:
        pass

@router.post("/engine/maintenance/tidy")
async def engine_tidy(background: BackgroundTasks):
    background.add_task(tidy_backups)
    return {"ok": True, "message": "tidy scheduled"}
