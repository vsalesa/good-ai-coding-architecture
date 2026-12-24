"""Claude Code command-hook adapter; inspect locally before enabling."""
from __future__ import annotations
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from harness_capabilities import reminder
import gdc
from quality import CONFIG, SOURCE, approval_problem, assess, read_json, snapshot, scan_text

HARNESS = os.environ.get("GAICA_HARNESS", "claude")
DEFAULT_ROOT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get("GAICA_PROJECT_DIR") or
            (os.environ.get("CLAUDE_PROJECT_DIR") if HARNESS == "claude" else None) or DEFAULT_ROOT).resolve()
STATE = ROOT / ".hms-state"

def emit(event, message, notice=None):
    """``notice`` is shown to the person by the harness itself (systemMessage), without the model."""
    if event in {"SessionStart", "UserPromptSubmit", "SubagentStart", "PostToolUse", "PreToolUse"}:
        print(json.dumps({**({"systemMessage": notice} if notice else {}),
                          "hookSpecificOutput":{"hookEventName":event,"additionalContext":message}}))
    elif os.environ.get("GAICA_HARNESS") == "codex":
        print(json.dumps({"systemMessage": message}))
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
    return "Read the installed good-ai-coding-architecture/SKILL.md and .claude/engineering/routes.json. Candidate routes: " + ", ".join(matches or ["classify task first"]) + "." + " Use GDC gdc.py --describe and --invoke with gcr.context after classifying the actual task (see project instructions); optional results do not authorize writes."

STUCK = " If you are stuck: python3 .claude/engineering/workflow.py doctor lists the safe ways forward (it never changes anything)."


def message(report):
    violations = [f'{v["rule"]}: {v["path"]}:{v["line"]} {v["message"]}' for v in report.get("blocking", [])][:12]
    failures = [str(c.get("id")) for c in report.get("commands", []) if c.get("exit_code",0) or "error" in c]
    return "Architecture gate: " + report["status"] + ". " + report.get("reason","") + "\n" + "\n".join(violations) + "\nFailed commands: " + ", ".join(failures) + "\nUse code-rework; do not weaken rules, tests or baseline." + (STUCK if report.get("reason") else "")

def prospective_text(tool, payload, old):
    """Simulate only known, unambiguous text-edit schemas."""
    if tool == "Write":
        return payload.get("content") if isinstance(payload.get("content"), str) else None
    if tool != "Edit":
        return None
    before, after = payload.get("old_string"), payload.get("new_string")
    if not isinstance(before, str) or not before or not isinstance(after, str):
        return None
    count = old.count(before)
    if count == 0 or (count != 1 and not payload.get("replace_all", False)):
        return None
    return old.replace(before, after, -1 if payload.get("replace_all", False) else 1)

def workflow_commands(payload):
    """Words after workflow.py for every shell segment that runs it."""
    import shlex
    command = payload.get("command", payload.get("cmd")) if isinstance(payload, dict) else None
    if not isinstance(command, str):
        return []
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        words = list(lexer)
    except ValueError:
        return []
    segment, segments = [], []
    for word in words:
        if word and set(word) <= set(";&|()<>"):
            segments.append(segment)
            segment = []
        else:
            segment.append(word)
    segments.append(segment)
    found = []
    for part in segments:
        scripts = [i for i, w in enumerate(part) if Path(w).name == "workflow.py"]
        if scripts:
            found.append(part[scripts[0] + 1:])
    return found


GATED = ("approve", "reopen", "back", "amend")


def gated_action(payload):
    """(action, step) of the first human-gated workflow command in the shell command, or None."""
    for rest in workflow_commands(payload):
        for index, word in enumerate(rest):
            if word in GATED:
                step = rest[index + 1] if index + 1 < len(rest) and not rest[index + 1].startswith("-") else None
                return word, step
    return None


def pipes_output_into_code(payload):
    """True when a workflow.py command's output is piped into an interpreter: the agent is programming to read state."""
    import re
    command = payload.get("command", payload.get("cmd")) if isinstance(payload, dict) else None
    return (isinstance(command, str) and bool(workflow_commands(payload))
            and re.search(r"workflow\.py[^|;\n]*\|\s*(?:python[0-9.]*|jq|node|ruby|perl)\b", command) is not None)


CODE_RUN = r"(?:python[0-9.]*|node|ruby|perl)\s+(?:-[ce]\b|-\s*<<|<<)"
CONTROLLED = r"(?:\.hms-state|\.claude/engineering|workflow/state|policy\.json|decision\.json)"
TEST_RUN = r"(?:\bpytest\b|-m\s+unittest|\bnpm\s+(?:run\s+)?test\b|\bgo\s+test\b|\bcargo\s+test\b|\bjest\b|\bvitest\b)"


def reads_controller_state_with_code(payload):
    """True when inline code (python -c, heredoc, node -e ...) touches the controller's own files: use `query` instead."""
    import re
    command = payload.get("command", payload.get("cmd")) if isinstance(payload, dict) else None
    return (isinstance(command, str) and not workflow_commands(payload)
            and re.search(CODE_RUN, command) is not None and re.search(CONTROLLED, command) is not None)


def runs_tests_by_hand(payload):
    """True for a direct test-runner command: the sealed check run by `workflow.py verify` is what counts as evidence."""
    import re
    command = payload.get("command", payload.get("cmd")) if isinstance(payload, dict) else None
    return isinstance(command, str) and not workflow_commands(payload) and re.search(TEST_RUN, command) is not None


def approves_workflow(payload):
    return gated_action(payload) is not None


def restarts_sealed_workflow(payload):
    """True for an agent-run `workflow.py ... init ... --restart` while a plan is sealed or executing."""
    for rest in workflow_commands(payload):
        if "init" in rest and "--restart" in rest:
            try:
                import workflow
                return workflow.load(ROOT)["phase"] not in {"DISCOVERY", "COMPLETE"}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return False
    return False

def unresolved_sessions(statefile):
    for candidate in sorted(STATE.glob("*.json")):
        if candidate != statefile:
            previous = read_json(candidate, {})
            if previous.get("status") in {"REWORK_REQUIRED", "BLOCKED"}:
                yield candidate, previous

def handle(data):
    event = data["hook_event_name"]
    session = hashlib.sha256((HARNESS + ":" + str(data.get("session_id","unknown"))).encode()).hexdigest()[:16]
    statefile = STATE / f"{session}.json"
    policy = read_json(ROOT / CONFIG / "policy.json")
    decision = read_json(ROOT / CONFIG / "decision.json", {})
    problem = approval_problem(ROOT, policy, decision)
    state = read_json(statefile,{})
    strict = policy.get("require_workflow", False)
    if strict:
        import workflow
        from workflow_scope import DRAFTS, protected
    current = snapshot(ROOT, policy)
    if not state:
        state = {"start_snapshot": current, "attempts": 0, "status": "OPEN"}
        # A fresh model session must not silently forget an unresolved gate.
        pending = list(unresolved_sessions(statefile))
        if pending:
            state.update(status="REWORK_REQUIRED", report=pending[-1][1].get("report", {}))
        save(statefile,state)
    if event in {"SessionStart","UserPromptSubmit","SubagentStart","PreCompact"}:
        unresolved = state.get("status","OPEN")
        other = [path.name for path, _ in unresolved_sessions(statefile)]
        summary = route(data.get("prompt","")) + " Approved decision: " + ("approved" if not problem else "pending/incomplete") + ". Session gate state: " + unresolved + ". Prior unresolved local sessions: " + ", ".join(other[:5]) + ". Inspect relevant evidence; do not assume completion."
        summary += reminder(HARNESS)
        if state.get("report", {}).get("status") and unresolved in {"REWORK_REQUIRED", "BLOCKED"}:
            summary += "\n" + message(state["report"])
        notice = None
        if strict and event in {"SessionStart", "UserPromptSubmit"}:
            try:
                import workflow_messages
                notice = workflow_messages.as_text(workflow.status_summary(
                    ROOT, workflow.load(ROOT), policy, decision, HARNESS)["message"])
            except (OSError, ValueError, KeyError, TypeError):
                notice = None  # no active workflow: the model-facing context below still explains how to start
        if strict:
            try:
                progress = workflow.status(ROOT, workflow.load(ROOT), policy, decision, HARNESS)
                summary += f" Workflow phase: {progress['phase']}. Next: {progress.get('next', progress.get('blocked', 'inspect status'))}."
                import workflow_help
                summary += " Commands for this phase: " + " | ".join(workflow_help.lines(progress["phase"])) + "."
                summary += " How to talk to the person: " + " ".join(workflow_help.SPEAKING)
                reads = workflow_help.reading(progress["phase"])
                if reads:
                    summary += " Read now (only these sections): " + "; ".join(reads) + "."
                summary += " Native planning status: " + progress["native_planning"]["action"] + ". Do not re-trigger on status."
            except (OSError, ValueError, KeyError, TypeError):
                summary += " Start with python3 .claude/engineering/workflow.py init (select intended profiles for greenfield)."
        emit(event, summary, notice)
        return 0
    if event == "ConfigChange":
        print(json.dumps({"systemMessage":"Review engineering policy and settings changes with a human. ConfigChange is an advisory hook."}))
        return 0
    if event == "PreToolUse":
        tool = data.get("tool_name","")
        payload = data.get("tool_input",{})
        if strict and tool in gdc.SHELL_TOOLS and pipes_output_into_code(payload):
            print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "deny",
                "permissionDecisionReason": "Do not process GAICA output with code. Use `workflow.py status --summary --text` for "
                "progress, or `workflow.py query remaining|next|row --name X|get --name a.b|files|paths` for one fact. How to ask: "
                ".claude/engineering/references/executable-workflow.md, section 'Asking the controller for information'."}}))
            return 0
        if strict and tool in gdc.SHELL_TOOLS and reads_controller_state_with_code(payload):
            print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "deny",
                "permissionDecisionReason": "Do not read or change GAICA's own files with inline code. Use `workflow.py status --summary "
                "--text` for progress, `workflow.py query get --name a.b` for one fact, `workflow.py doctor` when stuck. How to ask: "
                ".claude/engineering/references/executable-workflow.md, section 'Asking the controller for information'."}}))
            return 0
        if strict and tool in gdc.SHELL_TOOLS and runs_tests_by_hand(payload):
            try:
                executing = workflow.load(ROOT)["phase"] in {"READY", "EXECUTING"}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                executing = False
            if executing:
                emit(event, "Reminder: the evidence GAICA accepts comes from `workflow.py verify <step>` running the approved check, "
                            "not from a test run by hand. Run `workflow.py verify <step>` when the step is ready.")
                return 0
        if strict and tool in gdc.SHELL_TOOLS and approves_workflow(payload):
            # One-click approval: only a native prompt in a mode that really asks a person may arm it.
            def reply(decision, why):
                print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": decision,
                                                         "permissionDecisionReason": why}}))
                return 0
            import workflow_approval
            if data.get("permission_mode", "default") not in workflow_approval.PROMPTING_MODES:
                return reply("deny", "Approval needs a person to answer the prompt. Switch Claude Code to the normal "
                                     "(ask) permission mode and run the command again.")
            action, step = gated_action(payload)
            try:
                if action == "approve":
                    text = workflow.approval_request(ROOT, workflow.load(ROOT))
                else:
                    text = workflow.recovery_request(ROOT, workflow.load(ROOT), action, step)
            except ValueError as exc:
                return reply("deny", str(exc) if action != "approve" else "Nothing awaits approval: the plan must be sealed first.")
            except (OSError, KeyError, TypeError):
                text = None
            if text is None:
                return reply("deny", "Nothing awaits approval: the plan must be sealed first.")
            return reply("ask", text)
        if strict and tool in gdc.SHELL_TOOLS and not workflow_commands(payload):
            # A shell command that writes a project file the plan does not allow is refused now, with the way out (P5 F6).
            import hook_shell_writes
            command = payload.get("command", payload.get("cmd")) if isinstance(payload, dict) else None
            for rel in hook_shell_writes.project_paths(command, ROOT, data.get("cwd")):
                refusal = "Protected governance: GAICA's own files cannot be changed from the shell." if protected(rel) else workflow.write_problem(ROOT, policy, decision, rel)
                if refusal:
                    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "deny",
                        "permissionDecisionReason": f"This command would write {rel}. " + refusal + STUCK}}))
                    return 0
        if strict and tool in gdc.SHELL_TOOLS and restarts_sealed_workflow(payload):
            # A restart discards the sealed approval and all progress: only the human may decide it.
            print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "ask",
                "permissionDecisionReason": "workflow.py init --restart would discard the current sealed plan, "
                                            "its approval and any verified slices. Confirm only if you want to start over."}}))
            return 0
        if strict and tool in gdc.SHELL_TOOLS:
            dispatch = gdc.resolve(ROOT, policy, data)
            counters = state.setdefault("deterministic_dispatch", {})
            key = dispatch["classification"] + ":" + dispatch["action"]
            counters[key] = counters.get(key, 0) + 1
            save(statefile, state)
            if dispatch["action"] == "REDIRECT":
                print(dispatch["reason"], file=sys.stderr)
                return 2
        raw = payload.get("file_path")
        if strict and tool == "apply_patch":
            # Codex's native apply_patch envelope uses command; keep legacy
            # bridge aliases, but never accept contradictory patch content.
            patches = [payload[key] for key in ("command", "patch", "input") if key in payload]
            if not patches or not all(isinstance(value, str) and value == patches[0] for value in patches):
                print("Missing or conflicting patch payload; use one unambiguous patch.", file=sys.stderr)
                return 2
            patch = patches[0]
            prefixes = ("*** Add File: ", "*** Update File: ", "*** Delete File: ", "*** Move to: ")
            names = [line[len(prefix):] for line in patch.splitlines() for prefix in prefixes
                     if line.startswith(prefix)] if isinstance(patch, str) else []
            if not names or not patch.startswith("*** Begin Patch"):
                print("Unrecognized patch schema; supply explicit paths or use approved operations.", file=sys.stderr)
                return 2
            for name in names:
                dest = (ROOT / name).resolve()
                if not dest.is_relative_to(ROOT):
                    print("Patch escapes project", file=sys.stderr)
                    return 2
                rel = dest.relative_to(ROOT).as_posix()
                refusal = "Protected governance" if protected(rel) else workflow.write_problem(ROOT, policy, decision, rel)
                if refusal:
                    print(refusal + STUCK, file=sys.stderr)
                    return 2
            # Prospective content checks for arbitrary patches are not implemented;
            # independent post-tool and final validators inspect persisted state.
            return 0
        if strict and tool in {"Write", "Edit", "MultiEdit"} and not raw:
            print("Strict workflow needs a path-aware edit; use approved operations or path-aware tools.", file=sys.stderr)
            return 2
        if (tool == "apply_patch" or (tool in {"Write", "Edit", "MultiEdit"} and not raw)) and problem:
            print(problem + " Approve before applying patches." + STUCK, file=sys.stderr)
            return 2
        if tool in {"Write","Edit","MultiEdit"} and raw:
            candidate = Path(raw)
            path = (candidate if candidate.is_absolute() else ROOT / candidate).resolve()
            if strict and not path.is_relative_to(ROOT):
                print("Write escapes project", file=sys.stderr)
                return 2
            if path.is_relative_to(ROOT):
                rel = path.relative_to(ROOT).as_posix()
                if rel.startswith((".claude/engineering/", ".claude/skills/", ".agents/skills/", ".opencode/skills/", ".github/workflows/", ".cursor/rules/")) or rel in {".claude/settings.json", ".codex/hooks.json", "CLAUDE.md", "AGENTS.md", "GEMINI.md", ".github/copilot-instructions.md"}:
                    print("Governance changes require human review/edit. Request approval outside this tool.",file=sys.stderr)
                    return 2
                if strict:
                    if protected(rel):
                        print("Governance changes require human review/edit.", file=sys.stderr)
                        return 2
                    refusal = workflow.write_problem(ROOT, policy, decision, rel)
                    if refusal:
                        print(refusal + STUCK, file=sys.stderr)
                        return 2
                if path.suffix.lower() in SOURCE and problem and rel != ".hms-state/audit/plan.json" and not (strict and (rel in DRAFTS or rel.startswith(".hms-state/audit/"))):
                    print(problem + " Run discovery and obtain human approval before source writes.",file=sys.stderr)
                    return 2
                if path.suffix.lower() in SOURCE:
                    original = path.read_text(encoding="utf-8") if path.is_file() else ""
                    proposed = prospective_text(tool, payload, original)
                    if proposed is not None:
                        old = Counter(v["fingerprint"] for v in scan_text(rel, original, policy) if v["blocking"])
                        items = scan_text(rel, proposed, policy)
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
        violation = workflow.runtime_problem(ROOT, policy, decision) if strict else None
        if report["blocking"] or problem or violation:
            state["status"] = "REWORK_REQUIRED"
            state["report"] = report
            if problem or violation:
                report["reason"] = violation or problem
            emit(event,message(report))
        save(statefile,state)
        return 0
    if event == "TaskCompleted" and strict and (ROOT / workflow.STATE).exists():
        # Intermediate GAICA milestones close on verified controller state alone (read-only, no rework count).
        verdict = workflow.milestone_verdict(ROOT, policy, decision, data.get("task_subject"))
        if verdict is not None:
            if not verdict[0]:
                print(verdict[1], file=sys.stderr)
            return 0 if verdict[0] else 2
    if event in {"Stop","SubagentStop","TaskCompleted"}:
        if current == state["start_snapshot"] and state["status"] not in {"REWORK_REQUIRED","BLOCKED"} and not any(unresolved_sessions(statefile)) and not (strict and event == "TaskCompleted" and (ROOT / workflow.STATE).exists()):
            return 0
        report = assess(ROOT,"check")
        state["report"] = report
        if report["status"] == "PASS":
            state.update(status="GATE_PASS",start_snapshot=current,attempts=0)
            save(statefile,state)
            # A fresh full gate reconciles prior local gate failures, not their task acceptance.
            for path, previous in unresolved_sessions(statefile):
                previous.update(status="REVALIDATED", revalidated_snapshot=current)
                save(path, previous)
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
        if event == "TaskCompleted":
            print("BLOCKED: " + message(report), file=sys.stderr)
            return 2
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
