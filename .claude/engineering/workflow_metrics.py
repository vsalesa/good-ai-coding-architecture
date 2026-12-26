"""Process measurement (#33, #34, #41): calls, blocked attempts and time per phase, from facts the controller saw.

Every controller command appends one line to a side file (never to the workflow state, never read by any gate).
`metrics` then reports what was MEASURED: controller calls, blocked calls per command (the agent's "vueltas"),
retries (a blocked command repeated), and seconds between phase records. It cannot see model turns, tokens
or the person's clicks; the report says so.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

LOG = Path(".hms-state/audit/attempts.jsonl")
READ_ONLY = {"status", "query", "help", "contract", "doctor", "restore-points", "tools", "autonomy", "metrics"}
LIMIT = 2000


def record(root, action, ok, reason=""):
    """Best effort: a measurement failure must never change a command's result."""
    try:
        path = Path(root) / LOG
        path.parent.mkdir(parents=True, exist_ok=True)
        line = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "action": action, "ok": bool(ok)}
        if not ok:
            line["reason"] = str(reason)[:160]
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(line) + "\n")
    except OSError:
        pass


def _read(root):
    path = Path(root) / LOG
    if not path.is_file():
        return []
    rows = []
    for text in path.read_text(encoding="utf-8", errors="replace").splitlines()[-LIMIT:]:
        try:
            rows.append(json.loads(text))
        except ValueError:
            continue
    return rows


def report(root, state):
    calls = _read(root)
    active = [c for c in calls if c["action"] not in READ_ONLY]
    blocked = Counter(c["action"] for c in calls if not c["ok"])
    retries = sum(1 for a, b in zip(calls, calls[1:]) if not a["ok"] and b["action"] == a["action"])
    log = state.get("phase_log") or []
    seconds = {}
    stamps = [(datetime.fromisoformat(e["utc"]), e["phase"], e["action"]) for e in log if "utc" in e]
    for (start, phase, _), (end, _, _) in zip(stamps, stamps[1:]):
        seconds[phase] = seconds.get(phase, 0) + int((end - start).total_seconds())
    return {
        "measured": {
            "controller_calls": len(calls), "state_changing_calls": len(active),
            "blocked_calls": sum(blocked.values()), "blocked_by_command": dict(blocked.most_common()),
            "retries_after_a_block": retries,
            "seconds_per_phase": seconds,
            "seconds_first_to_last": int((stamps[-1][0] - stamps[0][0]).total_seconds()) if len(stamps) > 1 else 0,
        },
        "not_measured": ["model turns", "tokens", "the person's clicks and waiting time", "work redone outside GAICA commands"],
        "note": "Counts come from this project's own controller calls only; compare two runs of the same task, not absolute values.",
    }
