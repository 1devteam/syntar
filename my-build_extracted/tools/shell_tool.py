import subprocess
from core.tooling import Tool, register

ALLOWED_PREFIXES = ("echo ", "ls", "cat ", "pwd", "uname")

def _invoke(payload: dict) -> dict:
    cmd = (payload or {}).get("cmd", "")
    if not cmd:
        return {"ok": False, "error": "Missing cmd"}
    if not cmd.startswith(ALLOWED_PREFIXES):
        return {"ok": False, "error": "Command not allowed"}
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        return {"ok": True, "stdout": r.stdout.strip(), "stderr": r.stderr.strip(), "returncode": r.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Command timed out"}
    except Exception as e:
        return {"ok": False, "error": str(e)}

tool = Tool(
    name="shell.exec",
    description="Run small allowlisted shell commands.",
    schema={"type":"object","properties":{"cmd":{"type":"string"}},"required":["cmd"]},
    invoke=_invoke,
    timeout_sec=6.0,
    rate_per_min=60
)

register(tool)
