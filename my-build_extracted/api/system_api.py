from fastapi import APIRouter
import psutil, time

router = APIRouter()

@router.get("/system/health")
def system_health():
    return {
        "uptime": time.time(),
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_percent": psutil.virtual_memory().percent,
        "status": "OK"
    }
