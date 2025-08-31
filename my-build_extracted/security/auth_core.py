from __future__ import annotations
import hashlib
from pathlib import Path
from typing import Tuple
from core import config
from utils import trace_log

config.ensure_dirs()
_TOKEN_FILE: Path = config.AUTH_TOKEN_FILE
_SALT: str = config.SYNTAR_SALT

def hash_token(raw: str) -> str:
    return hashlib.sha256((_SALT + raw).encode("utf-8") if _SALT else raw.encode("utf-8")).hexdigest()

def generate_token(raw: str = "syntar-default") -> Path:
    """Generate and persist a hashed token. Logs a TOKEN_RESET event."""
    _TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    digest = hash_token(raw)
    _TOKEN_FILE.write_text(digest + "\n", encoding="utf-8")
    trace_log.log_trace("TOKEN_RESET", f"Auth token reinitialized at {_TOKEN_FILE}")
    return _TOKEN_FILE

def validate_token(input_token: str) -> Tuple[bool, str]:
    if not _TOKEN_FILE.exists():
        return False, "Token file not initialized. Run: python -m security.init_token --token <VALUE>"
    stored = _TOKEN_FILE.read_text(encoding="utf-8").strip()
    attempt = hash_token(input_token)
    if attempt == stored:
        return True, "Access granted"
    return False, "Invalid token"
