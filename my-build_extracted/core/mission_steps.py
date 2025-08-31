from __future__ import annotations
import asyncio, aiohttp, os, shlex, json
from typing import Dict, Any

# Allow-list for shell commands (expand carefully)
ALLOW_CMDS = {"echo", "ls", "pwd", "cat"}

async def run_step(step: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a single mission step.
    Supported types:
      - log:     {"type":"log","message":"..."}
      - wait:    {"type":"wait","seconds":1.5}
      - http:    {"type":"http","url":"https://...","method":"GET|POST","data":{...}}
      - file:    {"type":"file","path":"/tmp/x.txt","content":"...","mode":"w"}
      - shell:   {"type":"shell","cmd":"echo hello","timeout":5}
      - transform:
                 {"type":"transform","op":"upper|lower|title|json_extract",
                  "input":"...","path":"a.b[0]"}  # for json_extract
    Returns: {"ok":bool, "type":..., ...}
    """
    t = step.get("type")

    if t == "log":
        msg = str(step.get("message", ""))
        return {"ok": True, "type": "log", "message": msg}

    elif t == "wait":
        secs = float(step.get("seconds", 1))
        await asyncio.sleep(max(0.0, secs))
        return {"ok": True, "type": "wait", "seconds": secs}

    elif t == "http":
        url = step.get("url")
        if not url:
            return {"ok": False, "type": "http", "error": "missing url"}
        method = step.get("method", "GET").upper()
        data = step.get("data")
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as sess:
            try:
                async with sess.request(method, url, json=data) as r:
                    text = await r.text()
                    return {
                        "ok": r.status < 400,
                        "type": "http",
                        "url": url,
                        "status": r.status,
                        "body": text[:500],
                    }
            except Exception as e:
                return {"ok": False, "type": "http", "url": url, "error": str(e)}

    elif t == "file":
        path = step.get("path")
        content = step.get("content", "")
        mode = step.get("mode", "w")
        if not path:
            return {"ok": False, "type": "file", "error": "missing path"}
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, mode, encoding="utf-8") as fh:
                fh.write(content)
            return {"ok": True, "type": "file", "path": path, "bytes": len(content)}
        except Exception as e:
            return {"ok": False, "type": "file", "path": path, "error": str(e)}

    elif t == "shell":
        cmd = step.get("cmd")
        if not cmd:
            return {"ok": False, "type": "shell", "error": "missing cmd"}
        parts = shlex.split(cmd)
        if not parts or parts[0] not in ALLOW_CMDS:
            return {"ok": False, "type": "shell", "error": f"cmd not allowed: {parts[0] if parts else ''}"}
        timeout = float(step.get("timeout", 5))
        try:
            proc = await asyncio.create_subprocess_exec(
                *parts, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            try:
                outs, errs = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                with suppress_exc():
                    proc.kill()
                return {"ok": False, "type": "shell", "error": "timeout"}
            out_s = (outs or b"").decode("utf-8", "ignore")
            err_s = (errs or b"").decode("utf-8", "ignore")
            return {"ok": proc.returncode == 0, "type": "shell", "code": proc.returncode, "stdout": out_s[-500:], "stderr": err_s[-500:]}
        except Exception as e:
            return {"ok": False, "type": "shell", "error": str(e)}

    elif t == "transform":
        op = step.get("op")
        if op in {"upper", "lower", "title"}:
            s = str(step.get("input", ""))
            if op == "upper": s = s.upper()
            elif op == "lower": s = s.lower()
            else: s = s.title()
            return {"ok": True, "type": "transform", "op": op, "output": s}
        elif op == "json_extract":
            raw = step.get("input")
            path = str(step.get("path", ""))
            try:
                data = raw if isinstance(raw, (dict, list)) else json.loads(str(raw))
                val = _json_extract(data, path)
                return {"ok": True, "type": "transform", "op": op, "path": path, "value": val}
            except Exception as e:
                return {"ok": False, "type": "transform", "op": op, "error": str(e)}
        else:
            return {"ok": False, "type": "transform", "error": f"unknown op {op}"}

    else:
        return {"ok": False, "error": f"unknown step type {t}"}

def _json_extract(data: Any, path: str) -> Any:
    """
    Super light dot/idx navigator: "a.b[0].c"
    """
    cur = data
    tokens = []
    buf = ""
    i = 0
    while i < len(path):
        ch = path[i]
        if ch == ".":
            if buf: tokens.append(buf); buf = ""
        elif ch == "[":
            if buf: tokens.append(buf); buf = ""
            j = path.find("]", i)
            idx = int(path[i+1:j])
            tokens.append(idx); i = j
        else:
            buf += ch
        i += 1
    if buf: tokens.append(buf)

    for tk in tokens:
        if isinstance(tk, int) and isinstance(cur, list):
            cur = cur[tk]
        elif isinstance(tk, str) and isinstance(cur, dict):
            cur = cur[tk]
        else:
            raise KeyError(f"bad path at {tk}")
    return cur

class suppress_exc:
    def __enter__(self): return self
    def __exit__(self, *a): return True
