from __future__ import annotations
import sqlite3
from pathlib import Path
from core import config

DB_PATH = config.SYNTAR_HOME / "syntar.db"

def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # forks table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS forks (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        traits TEXT,
        status TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # missions table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS missions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fork_id TEXT NOT NULL,
        title TEXT NOT NULL,
        priority TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(fork_id) REFERENCES forks(id) ON DELETE CASCADE
    )
    """)

    # logs table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()
