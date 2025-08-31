from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()

# -----------------------------
# Syntar version
# -----------------------------
SYNTAR_VERSION = "0.1.0"

# -----------------------------
# Base directories
# -----------------------------
SYNTAR_HOME: Path = Path(
    os.environ.get("SYNTAR_HOME", os.path.expanduser("~/.syntar"))
).expanduser()

LOGS_DIR: Path = SYNTAR_HOME / "logs"
MEMORY_DIR: Path = SYNTAR_HOME / "memory"
AUTH_DIR: Path = SYNTAR_HOME  # keep token at top-level

# -----------------------------
# Files
# -----------------------------
TRACE_LOG: Path = LOGS_DIR / "syntar_trace.log"
FORK_MEMORY_JSON: Path = MEMORY_DIR / "fork_memory.json"
FORKS_JSON: Path = MEMORY_DIR / "forks.json"  # legacy alias
AUTH_TOKEN_FILE: Path = AUTH_DIR / ".auth_token"

# Optional salt for hashing
SYNTAR_SALT: str = os.environ.get("SYNTAR_SALT", "")


def ensure_dirs() -> None:
    """Ensure required directories exist."""
    for d in (SYNTAR_HOME, LOGS_DIR, MEMORY_DIR, AUTH_DIR):
        d.mkdir(parents=True, exist_ok=True)


def path_in(*parts: str) -> Path:
    """Helper to build a path under SYNTAR_HOME."""
    return SYNTAR_HOME.joinpath(*parts)


# Initialize dirs at import time
ensure_dirs()
