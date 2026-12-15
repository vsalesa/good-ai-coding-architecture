"""Claude Code command-hook adapter; inspect locally before enabling."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from quality import CONFIG, SOURCE, assess, read_json, snapshot, scan_text

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2])).resolve()
STATE = ROOT / ".hms-state"

def emit(event, message):
    if event in {"SessionStart", "UserPromptSubmit", "SubagentStart", "PostToolUse", "PreToolUse"}:
        print(json.dumps({"hookSpecificOutput":{"hookEventName":event,"additionalContext":message}}))
    else:
        print(message)

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(value, file, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def route(prompt):
    registry = read_json(ROOT / CONFIG / "routes.json")
    matches = [name for name, terms in registry["triggers"].items() if any(term in prompt.lower() for term in terms)]
    return "Read .claude/skills/good-ai-coding-architecture/SKILL.md and routes.json. Candidate routes: " + ", ".join(matches or ["classify task first"]) + "."

def message(report):
    violations = [f'{v["rule"]}: {v["path"]}:{v["line"]} {v["message"]}' for v in report.get("blocking", [])][:12]
    failures = [str(c.get("id")) for c in report.get("commands", []) if c.get("exit_code",0) or "error" in c]
    return "Architecture gate: " + report["status"] + ". " + report.get("reason","") + "\n" + "\n".join(violations) + "\nFailed commands: " + ", ".join(failures) + "\nUse code-rework; do not weaken rules, tests or baseline."

def handle(data):
    event = data["hook_event_name"]
    session = hashlib.sha256(str(data.get("session_id","unknown")).encode()).hexdigest()[:16]
    statefile = STATE / f"{session}.json"
    policy = read_json(ROOT / CONFIG / "policy.json")
    decision = read_json(ROOT / CONFIG / "decision.json", {})
    state = read_json(statefile,{})
    current = snapshot(ROOT, policy)
    if not state:
        state = {"start_snapshot": current, "attempts": 0, "status": "OPEN"}
        save(statefile,state)
    if event in {"SessionStart","UserPromptSubmit","SubagentStart","PreCompact"}:
        unresolved = state.get("status","OPEN")
        other = []
        if STATE.exists():
            for candidate in STATE.glob("*.json"):
                if candidate != statefile:
                    previous = read_json(candidate,{})
                    if previous.get("status") in {"REWORK_REQUIRED","BLOCKED"}:
                        other.append(candidate.name)
        summary = route(data.get("prompt","")) + " Approved decision: " + str(decision.get("status","pending")) + ". Session gate state: " + unresolved + ". Prior unresolved local sessions: " + ", ".join(other[:5]) + ". Inspect relevant evidence; do not assume completion."
        emit(event,summary)
        return 0
    if event == "ConfigChange":
        print(json.dumps({"systemMessage":"Review engineering policy and settings changes with a human. ConfigChange is an advisory hook."}))
        return 0
    if event == "PreToolUse":
        tool = data.get("tool_name","")
        payload = data.get("tool_input",{})
        raw = payload.get("file_path")
        if tool in {"Write","Edit","MultiEdit"} and raw:
            candidate = Path(raw)
            path = (candidate if candidate.is_absolute() else ROOT / candidate).resolve()
            if path.is_relative_to(ROOT):
                rel = path.relative_to(ROOT).as_posix()
                if rel.startswith(".claude/engineering/") or rel in {".claude/settings.json","CLAUDE.md","AGENTS.md"} or rel.startswith(".github/workflows/"):
                    print("Governance changes require human review/edit. Request approval outside this tool.",file=sys.stderr)
                    return 2
                if path.suffix.lower() in SOURCE and decision.get("status") != "approved":
                    print("Architecture/scaffold decision pending. Run discovery and obtain human approval before source writes.",file=sys.stderr)
                    return 2
                if tool == "Write" and isinstance(payload.get("content"),str):
                    items = scan_text(rel,payload["content"],policy)
                    # Compare candidate against current file to allow existing technical debt.
                    from collections import Counter
                    old = Counter(v["fingerprint"] for v in scan_text(rel,path.read_text(encoding="utf-8"),policy) if v["blocking"]) if path.is_file() else Counter()
                    new = Counter(v["fingerprint"] for v in items if v["blocking"])
                    if any(n > old[k] for k,n in new.items()):
                        print("Proposed file introduces architecture violation: " + "; ".join(v["rule"] for v in items if v["blocking"]),file=sys.stderr)
                        return 2
        emit(event,"Before source changes apply router and approved policies; shell/other writes will be checked against repository state.")
        return 0
    if event == "PostToolUse":
        if current == state.get("last_seen",state["start_snapshot"]):
            return 0
        state["last_seen"] = current
        # Audit is cheap and read-only; full configured commands run at Stop.
        report = assess(ROOT,"audit")
        if report["blocking"] or decision.get("status") != "approved":
            state["status"] = "REWORK_REQUIRED"
            state["report"] = report
            if decision.get("status") != "approved":
                report["reason"] = "Architecture approval missing."
            emit(event,message(report))
        save(statefile,state)
        return 0
    if event in {"Stop","SubagentStop","TaskCompleted"}:
        if current == state["start_snapshot"] and state["status"] not in {"REWORK_REQUIRED","BLOCKED"}:
            return 0
        report = assess(ROOT,"check")
        state["report"] = report
        if report["status"] == "PASS":
            state.update(status="GATE_PASS",start_snapshot=current,attempts=0)
            save(statefile,state)
            return 0
        # Bound failed cycles even if Claude calls a tool between stops.
        state["attempts"] += 1
        limit = max(1,int(policy.get("max_rework",3)))
        if state["attempts"] <= limit and report["status"] != "BLOCKED":
            state["status"] = "REWORK_REQUIRED"
            save(statefile,state)
            if event == "TaskCompleted":
                print(message(report),file=sys.stderr)
                return 2
            print(json.dumps({"decision":"block","reason":message(report)}))
            return 0
        state["status"] = "BLOCKED"
        save(statefile,state)
        print(json.dumps({"systemMessage":"BLOCKED: " + message(report) + " Report unresolved issue; do not claim completion."}))
        return 0
    return 0

def main():
    try:
        return handle(json.load(sys.stdin))
    except Exception as exc:
        # Supported blocking events use exit 2. Final independent CI is mandatory.
        print("Engineering hook error; validation not complete: "+str(exc),file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
