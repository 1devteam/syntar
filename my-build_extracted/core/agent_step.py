from __future__ import annotations
import os, json, subprocess, shlex, textwrap
from typing import Dict, Any, List, Optional
from core.tools import list_tools, get as get_tool

# Backend flags
USE_OPENAI   = os.environ.get("USE_OPENAI","0") in {"1","true","True","yes"}
USE_GEM_API  = os.environ.get("USE_GEMINI_API","0") in {"1","true","True","yes"}
USE_GEM_CLI  = os.environ.get("USE_GEMINI_CLI","0") in {"1","true","True","yes"}

OPENAI_MODEL = os.environ.get("OPENAI_MODEL","gpt-4.1-mini")
GEM_MODEL    = os.environ.get("GEMINI_MODEL","gemini-2.5-flash")

def _tool_catalogue() -> str:
    # Provide minimal tool spec to the model
    tools = list_tools()
    # keep small: only name + brief schema
    short = [{"name": t["name"], "schema": t["schema"]} for t in tools if t.get("enabled", True)]
    return json.dumps(short, ensure_ascii=False)

SYSTEM_INSTRUCT = """\
You are an agent that can either call a tool or reply with final text.
- Available tools are given as JSON array: name + JSON schema.
- If a tool is appropriate, respond with a SINGLE LINE of compact JSON:
  {"tool":"<name>","args":{...}}
- Otherwise respond with:
  {"final":"<concise text>"}
No extra commentary. Always valid JSON on ONE line.
"""

def _prompt_for(user_text: str) -> str:
    return textwrap.dedent(f"""
    {SYSTEM_INSTRUCT}

    TOOLS:
    {_tool_catalogue()}

    USER:
    {user_text}
    """).strip()

# --- Backends ---

def _openai_route(prompt: str) -> str:
    # OpenAI Responses API (Python SDK) – single text output.  :contentReference[oaicite:7]{index=7}
    from openai import OpenAI
    client = OpenAI()
    resp = client.responses.create(model=OPENAI_MODEL, input=prompt)
    # responses API returns content parts; pick first text
    for item in getattr(resp, "output", []) or []:
        if getattr(item, "type", None) == "output_text":
            return item.text
    # fallback for older SDKs/variants
    if hasattr(resp, "output_text") and resp.output_text:
        return resp.output_text
    return ""

def _gemini_api_route(prompt: str) -> str:
    # Google Gemini API (google-genai).  :contentReference[oaicite:8]{index=8}
    from google import genai
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    r = client.models.generate_content(model=GEM_MODEL, contents=prompt)
    # SDK returns .text for simple generations per docs
    return getattr(r, "text", "") or ""

def _gemini_cli_route(messages: List[Dict[str,str]]) -> str:
    # Gemini CLI free preview (60 rpm, 1000/day).  :contentReference[oaicite:9]{index=9}
    try:
        cmd = f'gemini chat --model {shlex.quote(GEM_MODEL)} --json'
        proc = subprocess.run(
            cmd,
            input=json.dumps({"messages": messages}).encode("utf-8"),
            shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30
        )
        if proc.returncode != 0:
            return ""
        return proc.stdout.decode("utf-8","ignore")
    except Exception:
        return ""

def _choose_backend(user_text: str) -> str:
    prompt = _prompt_for(user_text)
    # Priority: explicit flags; OpenAI > Gemini API > Gemini CLI > offline rule
    if USE_OPENAI:
        return _openai_route(prompt)
    if USE_GEM_API:
        return _gemini_api_route(prompt)
    if USE_GEM_CLI:
        # CLI expects role-based messages
        raw = _gemini_cli_route([{"role":"user","content": prompt}])
        # the CLI returns JSON+text; try pull "text" if present else raw
        try:
            j = json.loads(raw)
            # flexible; some versions return {"candidates":[{"content":[{"text":...}]}]}
            text = j.get("text") or j.get("output") or raw
            return text if isinstance(text, str) else raw
        except Exception:
            return raw
    return ""  # will fall back to rule router

async def _offline_rule_router(user_text: str) -> dict:
    # Simple free/offline rules as last resort (no model call).
    s = user_text.lower().strip()
    if s.startswith("http ") or s.startswith("fetch "):
        t = get_tool("http.fetch")
        if not t: return {"ok": False, "error": "tool unavailable"}
        return await t.call({"url": s.split()[-1]})
    if s.startswith("write "):
        try:
            _, rest = s.split(" ", 1)
            path, text = rest.split(":", 1)
            t = get_tool("files")
            return await t.call({"op":"write","path":path.strip(),"text":text.strip()})
        except Exception:
            return {"ok": False, "error": "usage: write <path>:<text>"}
    if s.startswith("search "):
        t = get_tool("vector.search")
        return await t.call({"op":"search","query": s[7:], "top_k": 5})
    t = get_tool("shell.exec")
    if t and (s.startswith("ls ") or s.startswith("cat ") or s.startswith("echo ")):
        return await t.call({"cmd": user_text})
    return {"ok": False, "error": "no rule matched and no model backend enabled"}

async def agent_step(user_text: str) -> Dict[str, Any]:
    """
    Decide via model (OpenAI/Gemini API/Gemini CLI). Expect one-line JSON.
    If model not enabled or answer invalid, use offline rule router.
    """
    model_text = _choose_backend(user_text)
    if not model_text:
        return await _offline_rule_router(user_text)

    # Try parse one-line JSON
    line = model_text.strip().splitlines()[0].strip()
    try:
        obj = json.loads(line)
    except Exception:
        # Model replied with normal text
        return {"ok": True, "final": model_text}

    if "final" in obj:
        return {"ok": True, "final": str(obj["final"])}

    name = obj.get("tool"); args = obj.get("args", {})
    if not name:
        return {"ok": True, "final": model_text}

    t = get_tool(name)
    if not t:
        return {"ok": False, "error": f"unknown tool {name}"}
    result = await t.call(args if isinstance(args, dict) else {})
    return {"ok": True, "tool": name, "result": result}
