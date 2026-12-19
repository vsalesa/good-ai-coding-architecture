#!/usr/bin/env python3
"""P4 metrics: discovery duration + candidate outcomes. Read-only; stdlib only.
Run from the test project root. Appends a short block to notas.md (included by gaica_export --include notas.md).
Usage: python3 p4_metrics.py [--no-write]"""
import json, subprocess, sys, glob
from collections import Counter
from datetime import datetime
from pathlib import Path

root = Path.cwd()
out = []

def status():
    try:
        r = subprocess.run([sys.executable, ".claude/engineering/workflow.py", "status"],
                           capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout)
    except Exception as e:
        out.append(f"status unavailable: {e}")
        return {}

st = status()
log = st.get("phase_log") or []
out.append("## GAICA P4 metrics (script-generated, not model-written)")
if log:
    t = [(datetime.fromisoformat(e["utc"]), e["action"], e["phase"]) for e in log]
    out.append("phase_log:")
    for (u, a, p), nxt in zip(t, t[1:] + [None]):
        d = f" (+{int((nxt[0]-u).total_seconds())}s)" if nxt else ""
        out.append(f"- {u.isoformat()} {a} -> {p}{d}")
    out.append(f"total_seconds_first_to_last: {int((t[-1][0]-t[0][0]).total_seconds())}")
else:
    out.append("phase_log: empty or unavailable")

paths = [Path(p) for p in glob.glob(".hms-state/**/evaluation*.json", recursive=True)]
rows = None
for p in sorted(paths):
    try:
        data = json.loads(p.read_text())
        if isinstance(data, list) and data and isinstance(data[0], dict):
            rows = data; src = p
    except Exception:
        pass
if rows is None:
    out.append("evaluation: no evaluation*.json found under .hms-state")
else:
    dec = Counter(r.get("decision", "?") for r in rows)
    auto = Counter((r.get("automation") or {}).get("status", "-") for r in rows)
    out.append(f"evaluation file: {src} rows={len(rows)}")
    out.append("decisions: " + ", ".join(f"{k}={v}" for k, v in sorted(dec.items())))
    out.append("automation.status: " + ", ".join(f"{k}={v}" for k, v in sorted(auto.items())))
    na = dec.get("NOT_APPLICABLE", 0)
    out.append(f"not_applicable_share: {na}/{len(rows)} = {100*na//max(1,len(rows))}%")
    out.append(f"evaluation_bytes: {src.stat().st_size}")

text = "\n".join(out)
print(text)
if "--no-write" not in sys.argv:
    with open("notas.md", "a") as f:
        f.write("\n\n" + text + "\n")
    print("\n-> appended to notas.md")
