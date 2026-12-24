"""Local bounded GCR usage receipts, with no query or retrieved content."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

RELATIVE = Path(".hms-state/gcr/usage.sqlite")
MAX_EVENTS = 1000


def location(root):
    path = root / RELATIVE
    if any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)):
        raise ValueError("Symlinked GCR usage store")
    return path


def record(root, result, elapsed_ms):
    path = location(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    reasons = Counter(row["reason"] for row in result["ledger"])
    selected = reasons["included"] + reasons["included_partial"]
    with sqlite3.connect(path, timeout=1) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS usage (
            id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, engine TEXT NOT NULL,
            retrieval_status TEXT NOT NULL, index_status TEXT NOT NULL,
            required INTEGER NOT NULL, selected INTEGER NOT NULL, omitted INTEGER NOT NULL,
            elapsed_ms INTEGER NOT NULL)""")
        db.execute("INSERT INTO usage (timestamp,engine,retrieval_status,index_status,required,selected,omitted,elapsed_ms) VALUES (?,?,?,?,?,?,?,?)",
                   (datetime.now(timezone.utc).isoformat(), result["retrieval_source"], result["retrieval_status"],
                    result["index_status"], len(result["required"]), selected,
                    len(result["ledger"]) - selected, elapsed_ms))
        db.execute("DELETE FROM usage WHERE id NOT IN (SELECT id FROM usage ORDER BY id DESC LIMIT ?)", (MAX_EVENTS,))
    return {"status": "recorded", "required": len(result["required"]), "selected": selected,
            "omitted": len(result["ledger"]) - selected, "elapsed_ms": elapsed_ms}


def stats(root):
    path = location(root)
    if not path.is_file():
        return {"status": "not_observed", "recorded_context_calls": 0}
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1) as db:
        db.row_factory = sqlite3.Row
        events = [dict(row) for row in db.execute("SELECT timestamp,engine,retrieval_status,index_status,required,selected,omitted,elapsed_ms FROM usage ORDER BY id DESC LIMIT ?", (MAX_EVENTS,))]
    return {"status": "observed" if events else "not_observed", "recorded_context_calls": len(events),
            "retention_limit": MAX_EVENTS, "evidence": "Local CLI results, not proof the agent consumed them",
            "engines": dict(Counter(e["engine"] for e in events)),
            "retrieval_statuses": dict(Counter(e["retrieval_status"] for e in events)),
            "selected": sum(e["selected"] for e in events), "omitted": sum(e["omitted"] for e in events),
            "mean_elapsed_ms": round(sum(e["elapsed_ms"] for e in events) / len(events), 2) if events else None,
            "latest": events[0] if events else None}
