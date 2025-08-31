from __future__ import annotations
import sqlite3, os
from typing import Dict, List
from core.tools import Tool, register
from core import config

DB = os.path.join(config.SYNTAR_HOME, "memory", "corpus.db")

def _ensure():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with sqlite3.connect(DB) as con:
        con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(id, text, tokenize = 'porter');")

async def _invoke(args: Dict):
    _ensure()
    op = args.get("op")
    if op == "index":
        docs: List[Dict] = args.get("docs", [])
        with sqlite3.connect(DB) as con:
            for d in docs:
                con.execute("INSERT INTO docs (id, text) VALUES (?,?)", (d.get("id"), d.get("text","")))
            con.commit()
        return {"ok": True, "count": len(docs)}
    elif op == "search":
        q = args.get("query","")
        k = int(args.get("top_k", 5))
        with sqlite3.connect(DB) as con:
            rows = con.execute("SELECT id, snippet(docs, 1, '<b>', '</b>', '…', 8) FROM docs WHERE docs MATCH ? LIMIT ?;", (q, k)).fetchall()
        return {"ok": True, "hits": [{"id": r[0], "snippet": r[1]} for r in rows]}
    else:
        return {"ok": False, "error": "op must be 'index' or 'search'"}

tool = Tool(
    name="vector.search",
    description="Cheap FTS5 text search (index/search).",
    schema={"type":"object","properties":{
        "op":{"type":"string","enum":["index","search"]},
        "docs":{"type":"array"},
        "query":{"type":"string"},
        "top_k":{"type":"integer"}
    }},
    invoke=_invoke,
    timeout_sec=5.0,
    rate_per_min=120
)
register(tool)
