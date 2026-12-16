"""Persistent architecture workflow; use an independent human-controlled approval."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

import plan_report
import quality
import scorecard
from quality import CONFIG, read_json
from workflow_catalog import build, digest, validate
from workflow_evidence import ARGUMENT_FIELDS, project_mode, report_rows
from workflow_scope import DRAFTS, changes, covers, inventory, valid_scope

WORK = Path(CONFIG) / "workflow"
STATE = WORK / "state.json"
DRAFT = Path(".hms-state/workflow/evaluation.json")
PLAN = Path(".hms-state/audit/plan.json")
EVIDENCE = Path(".hms-state/audit/candidate-evidence.json")
PHASES = {"DISCOVERY", "PLANNING", "APPROVAL", "READY", "EXECUTING", "VALIDATION", "COMPLETE"}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


@contextmanager
def locked(root):
    lock = root / WORK / "lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError("A workflow command is running; inspect stale lock before human removal.") from exc
    try:
        yield
    finally:
        lock.rmdir()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def governance(root):
    core = root / CONFIG
    names = ("policy.json", "baseline.json", "routes.json", "toolbox.json", "agent-research-tracks.json")
    paths = [core / name for name in names] + sorted(core.glob("*.py"))
    dirs = (core / "references", core / "templates", root / ".claude/skills",
            root / ".agents/skills", root / ".opencode/skills", root / ".gemini/skills",
            root / ".cursor/rules", root / ".github/workflows")
    for folder in dirs:
        paths.extend(p for p in folder.rglob("*") if p.is_file() and not p.is_symlink())
    for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md", ".github/copilot-instructions.md",
                 ".claude/settings.json", ".codex/hooks.json"):
        if (root / name).is_file():
            paths.append(root / name)
    return {p.relative_to(root).as_posix(): sha(p) for p in paths}


def load(root):
    state = read_json(root / STATE, {})
    if not state:
        raise ValueError("No workflow. Run workflow.py init first.")
    if state.get("phase") not in PHASES or uuid.UUID(state["task"]).hex != state["task"]:
        raise ValueError("Invalid workflow state")
    return state


def paths(root, state):
    base = WORK / "tasks" / state["task"]
    return root / base / "bundle.json", root / base / "report.md"


def commands(policy, key):
    rows = policy.get(key, [])
    result = {}
    for row in rows:
        identity, argv = row["id"], row["argv"]
        if (not isinstance(identity, str) or not identity or identity in result
                or not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a for a in argv)):
            raise ValueError(f"Invalid or duplicate {key} command")
        result[identity] = row
    return result


def init(root, policy, selected, restart, requested_mode="auto"):
    if (root / STATE).exists() and load(root)["phase"] != "COMPLETE" and not restart:
        raise ValueError("Active task exists. Resume it; --restart invalidates its approval.")
    catalogue = build(root, selected)
    initial = inventory(root, policy)
    mode = project_mode(initial, requested_mode)
    state = {"task": uuid.uuid4().hex, "phase": "DISCOVERY", "catalogue": catalogue, "mode": mode,
             "initial": initial, "before": scorecard.capture(root),
             "initial_governance": governance(root),
             "completed": [], "active": None}
    write(root / STATE, state)
    write(root / DRAFT, [{**row, "decision": "", "source": "", "reason": "", "next_action": "",
                         "argument": {"basis": "", **dict.fromkeys(ARGUMENT_FIELDS, "")}, "evidence": []}
                         for row in catalogue["queue"]])
    write(root / EVIDENCE, {"task": state["task"], "mode": mode, "status": "PENDING"})
    return {"task": state["task"], "phase": state["phase"], "candidates": len(catalogue["queue"]),
            "profiles": catalogue["profiles"], "mode": mode, "evaluation": DRAFT.as_posix(), "plan": PLAN.as_posix(),
            "evidence_rule": "initial file anchors + argument" if mode == "rework" else "structured design argument"}


def validate_plan(plan, policy):
    plan_report.validate(plan)
    tests, operations = commands(policy, "commands"), commands(policy, "operations")
    for step in plan["changes"]:
        if not all(valid_scope(path) for path in step["paths"]):
            raise ValueError(f"Invalid relative path scope for {step['id']}; use exact paths or directories ending /")
        for field, pool in (("check_ids", tests), ("operation_ids", operations)):
            ids = step.get(field, [])
            if not isinstance(ids, list) or len(ids) != len(set(ids)) or not set(ids) <= pool.keys():
                raise ValueError(f"Unknown/duplicate {field} in {step['id']}")
            if field == "check_ids" and not ids:
                raise ValueError(f"{step['id']} needs at least one approved executable check")
        if step["method"] != "manual" and not step.get("operation_ids"):
            raise ValueError(f"{step['id']} needs approved executable operation_ids")


def checked_discovery(root, state, policy):
    if inventory(root, policy) != state["initial"]:
        raise ValueError("Files changed before approval; restore or restart discovery")
    if governance(root) != state["initial_governance"]:
        raise ValueError("Configure human-reviewed operations/checks before init; governance changed")
    catalogue = build(root, state["catalogue"]["profiles"])
    if catalogue != state["catalogue"]:
        raise ValueError("Catalog/profile detection changed; restart discovery")
    mode = state.get("mode")
    if project_mode(state["initial"], mode) != mode:
        raise ValueError("Evidence mode missing or changed; restart discovery")
    return catalogue, validate(catalogue["queue"], read_json(root / DRAFT),
                               mode=mode, initial=state["initial"], root=root)


def plan_phase(root, state, policy):
    if state["phase"] != "DISCOVERY":
        raise ValueError("Only DISCOVERY can enter PLANNING")
    catalogue, evaluations = checked_discovery(root, state, policy)
    write(root / EVIDENCE, {"task": state["task"], "mode": state["mode"], "status": "CAPTURED",
                            "evaluation_sha256": digest(evaluations), "evaluation": evaluations})
    state.update(phase="PLANNING", evaluation_sha256=digest(evaluations))
    write(root / STATE, state)
    return {"phase": "PLANNING", "evaluated": len(evaluations), "mode": state["mode"],
            "evidence": EVIDENCE.as_posix(), "anchors": sum(len(r["evidence"]) for r in evaluations),
            "plan": PLAN.as_posix()}


def seal(root, state, policy, source):
    if state["phase"] != "PLANNING":
        raise ValueError("Run workflow.py plan after evaluating every candidate")
    catalogue, evaluations = checked_discovery(root, state, policy)
    if state["evaluation_sha256"] != digest(evaluations):
        raise ValueError("Candidate decisions changed after discovery; restart for review")
    plan = read_json(source)
    validate_plan(plan, policy)
    if plan["mode"] != state["mode"]:
        raise ValueError("Structured plan mode must match the initial evidence mode")
    bundle = {"task": state["task"], "catalogue": catalogue, "evaluation": evaluations, "mode": state["mode"],
              "plan": plan, "before": state["before"], "initial": state["initial"],
              "governance": governance(root)}
    bundle_path, report = paths(root, state)
    write(bundle_path, bundle)
    report.write_text(plan_report.render(plan, bundle["before"]) + "\n## Mandatory candidate decisions\n\n"
        + "\n".join(plan_report.table(["Group", "Candidate", "Decision", "Source", "Reason", "Next action"],
            [[r[k] for k in ("group", "candidate", "decision", "source", "reason", "next_action")] for r in evaluations]))
        + f"\n## Evidence mode: {state['mode']}\n\n"
        + f"Structured arguments: {len(evaluations)}/{len(catalogue['queue'])}; "
          f"options with file anchors: {sum(bool(r['evidence']) for r in evaluations)}/{len(evaluations)}.\n\n"
        + "\n".join(plan_report.table(["Candidate", "Basis", "Premise", "Analysis", "Trade-off", "Conclusion"],
            [[r["candidate"], r["argument"]["basis"], *[r["argument"][k] for k in ARGUMENT_FIELDS]] for r in evaluations]))
        + "\n## Verified initial file citations\n\n"
        + "SHA-256 receipts are generated from the inventoried bytes, not supplied by the agent. "
          "Observations and interpretations remain human-reviewable claims.\n\n"
        + "\n".join(plan_report.table(["Candidate", "File / lines", "Observation", "Original file SHA-256", "Span SHA-256 / limitation"],
            list(report_rows(evaluations))))
        + "\n## Executable sequence\n\n"
        + "\n".join(plan_report.table(["Step", "Operations", "Checks"],
            [[s["id"], ", ".join(s.get("operation_ids", [])), ", ".join(s["check_ids"])] for s in plan["changes"]]))
        + "\n## Approved executable command definitions\n\n"
        + "\n".join(plan_report.table(["Role", "ID", "argv", "Timeout (s)"],
            [[role, c["id"], json.dumps(c["argv"]), c.get("timeout", 120)]
             for role in ("operations", "commands") for c in policy.get(role, [])]))
        + "\n", encoding="utf-8")
    state["phase"] = "APPROVAL"
    state["bundle_sha256"] = sha(bundle_path)
    write(root / STATE, state)
    return {"phase": "APPROVAL", "human_decision_fields": {
        "status": "approved", "mode": plan["mode"], "architecture": plan["architecture"],
        "scaffold": plan["scaffold"], "approved_by": "HUMAN REVIEWER",
        "workflow_task_id": state["task"], "workflow_sha256": sha(bundle_path),
        "report_path": report.relative_to(root).as_posix(), "report_sha256": sha(report)}}


def approved_bundle(root, state, decision):
    if state["phase"] in {"DISCOVERY", "PLANNING"}:
        raise ValueError("Complete discovery and seal the plan first")
    bundle_path, report = paths(root, state)
    actual = sha(bundle_path)
    if (not quality.approved(decision) or decision.get("workflow_task_id") != state["task"]
            or decision.get("workflow_sha256") != actual or state.get("bundle_sha256") != actual
            or decision.get("report_path") != report.relative_to(root).as_posix()
            or decision.get("report_sha256") != sha(report)):
        raise ValueError("Exact sealed workflow and report require human approval")
    bundle = read_json(bundle_path)
    if bundle["task"] != state["task"] or bundle["governance"] != governance(root):
        raise ValueError("Workflow policy/engine/catalog changed after sealing; restart and obtain approval")
    if any(decision.get(k) != bundle["plan"][k] for k in ("mode", "architecture", "scaffold")):
        raise ValueError("Approval does not match the sealed architecture/scaffold/mode")
    if bundle.get("mode") != state.get("mode") or bundle["plan"]["mode"] != bundle.get("mode"):
        raise ValueError("Sealed evidence mode mismatch; restart using current controller")
    validate(bundle["catalogue"]["queue"], bundle["evaluation"],
             mode=bundle["mode"], initial=bundle["initial"])
    validate_plan(bundle["plan"], read_json(root / CONFIG / "policy.json"))
    return bundle


def approval_problem(root, decision):
    try:
        approved_bundle(root, load(root), decision)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def next_step(state, bundle):
    steps = bundle["plan"]["changes"]
    done = state["completed"]
    if [r["id"] for r in done] != [s["id"] for s in steps[:len(done)]]:
        raise ValueError("Invalid execution sequence")
    initial = bundle["initial"]
    for row, step in zip(done, steps):
        if any(not covers(path, step["paths"]) for path in changes(initial, row["inventory"])):
            raise ValueError("Receipt contains out-of-scope changes")
        if ([r["id"] for r in row["checks"]] != step["check_ids"]
                or any(r.get("exit_code") != 0 for r in row["checks"])
                or [r["id"] for r in row["operations"]] != step.get("operation_ids", [])
                or any(r.get("exit_code") != 0 for r in row["operations"])):
            raise ValueError("Missing or failed execution receipt")
        initial = row["inventory"]
    return (steps[len(done)] if len(done) < len(steps) else None), initial


def boundary(root, state, bundle, policy, *, allow_operation=False):
    step, baseline = next_step(state, bundle)
    current = inventory(root, policy)
    if state["phase"] == "EXECUTING":
        if not step or state["active"]["id"] != step["id"]:
            raise ValueError("Active step does not match the required sequence")
        modified = changes(baseline, current)
        if step.get("operation_ids") and not state["active"]["operations"] and not allow_operation and modified:
            raise ValueError("Restore unverified side effects before running the approved operation.")
        outside = [p for p in modified if not covers(p, step["paths"])]
    else:
        outside = changes(baseline, current)
    if outside:
        raise ValueError("Out-of-scope or unapproved changes: " + ", ".join(outside[:10]))
    return step, current


def write_problem(root, policy, decision, relative):
    try:
        state = load(root)
        if relative.startswith(".hms-state/audit/") and relative != PLAN.as_posix():
            return None  # auxiliary local audit evidence, never authority
        if relative in DRAFTS:
            expected = "DISCOVERY" if relative == DRAFT.as_posix() else "PLANNING"
            return None if state["phase"] == expected else f"Draft is writable only in {expected}"
        bundle = approved_bundle(root, state, decision)
        step, _ = boundary(root, state, bundle, policy)
        if state["phase"] != "EXECUTING" or not step or not covers(relative, step["paths"]):
            return "Start the required workflow step; write only to its approved paths."
        if step.get("operation_ids") and not state["active"].get("operations"):
            return "Run workflow.py apply for the approved deterministic operation first."
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def runtime_problem(root, policy, decision):
    """Check current side effects independently of the tool that wrote them."""
    if not (root / STATE).exists():
        return None
    try:
        state = load(root)
        if state["phase"] in {"DISCOVERY", "PLANNING"}:
            if inventory(root, policy) != state["initial"] or governance(root) != state["initial_governance"]:
                return "Files or governance changed during discovery; restore or restart before sealing."
            return None
        if state["phase"] == "APPROVAL" and inventory(root, policy) == state["initial"]:
            return None  # human review may legitimately be pending
        bundle = approved_bundle(root, state, decision)
        boundary(root, state, bundle, policy)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def completion_problem(root, policy, decision):
    try:
        state = load(root)
        bundle = approved_bundle(root, state, decision)
        step, current = boundary(root, state, bundle, policy)
        if state["phase"] != "COMPLETE" or step is not None or state.get("final") != digest(current):
            return "Workflow incomplete; run status, execute remaining slices and finish."
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def run_commands(root, pool, ids):
    results = []
    for identity in ids:
        cmd = pool[identity]
        try:
            proc = subprocess.run(cmd["argv"], cwd=root, shell=False, capture_output=True,
                                  text=True, timeout=cmd.get("timeout", 120), errors="replace")
            row = {"id": identity, "exit_code": proc.returncode, "output": (proc.stdout + proc.stderr)[-3000:]}
        except (OSError, subprocess.TimeoutExpired) as exc:
            row = {"id": identity, "error": str(exc)}
        results.append(row)
        if row.get("exit_code") != 0:
            break
    return results


def execute(root, state, policy, decision, action, step_id):
    bundle = approved_bundle(root, state, decision)
    step, current = boundary(root, state, bundle, policy)
    if action == "start":
        if state["phase"] not in {"APPROVAL", "READY"} or not step or step["id"] != step_id:
            raise ValueError("Start only the next planned step")
        state.update(phase="EXECUTING", active={"id": step_id, "attempts": 0, "operations": []})
    elif action in {"apply", "verify"}:
        if state["phase"] != "EXECUTING" or not step or step["id"] != step_id:
            raise ValueError("Only the active step may execute or verify")
        active = state["active"]
        if active["attempts"] >= max(1, int(policy.get("max_rework", 3))):
            raise ValueError("Rework limit reached; human intervention/replan required")
        if action == "apply":
            ids = step.get("operation_ids", [])
            if not ids or active["operations"]:
                raise ValueError("No unapplied deterministic operations")
            receipts = run_commands(root, commands(policy, "operations"), ids)
        else:
            if [r["id"] for r in active["operations"]] != step.get("operation_ids", []):
                raise ValueError("Run approved operations before verification")
            receipts = run_commands(root, commands(policy, "commands"), step["check_ids"])
        active["last_attempt"] = receipts
        active["attempts"] += 1
        write(root / STATE, state)
        _, after = boundary(root, state, bundle, policy, allow_operation=(action == "apply"))
        if any(r.get("exit_code") != 0 for r in receipts):
            raise ValueError("Command failed; inspect last_attempt, rework and retry within budget")
        if action == "apply":
            active["operations"] = receipts
            active["attempts"] = 0
        else:
            if after != current:
                raise ValueError("Verification mutated inventoried files; restore before retry")
            state["completed"].append({"id": step_id, "inventory": after, "checks": receipts,
                                       "operations": active["operations"]})
            state.update(active=None, phase="VALIDATION" if len(state["completed"]) == len(bundle["plan"]["changes"]) else "READY")
    elif action == "finish":
        if state["phase"] != "VALIDATION" or step:
            raise ValueError("All ordered steps must be verified before finish")
        result = quality.assess(root, "check", workflow_final=False)
        if result["status"] != "PASS" or inventory(root, policy) != current:
            raise ValueError("Independent final quality gate failed or files changed: " + result["status"])
        state.update(phase="COMPLETE", final=digest(current))
    write(root / STATE, state)
    return {"phase": state["phase"], "task": state["task"], "completed": [x["id"] for x in state["completed"]]}


def status(root, state, policy, decision):
    result = {"task": state["task"], "phase": state["phase"], "profiles": state["catalogue"]["profiles"],
              "completed": [r["id"] for r in state["completed"]], "active": state["active"],
              "mode": state.get("mode")}
    if state["phase"] == "DISCOVERY":
        rows = read_json(root / DRAFT, [])
        # Check each row's full evidence, not merely whether a decision was entered.
        by_id = {}
        for row in rows:
            if isinstance(row, dict):
                by_id.setdefault(row.get("id"), []).append(row)
        decided = set()
        errors = {}
        cache = {}
        for candidate in state["catalogue"]["queue"]:
            identity = candidate["id"]
            try:
                validate([candidate], by_id.get(identity, []), mode=state.get("mode"),
                         initial=state["initial"], root=root, evidence_cache=cache)
                decided.add(identity)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                errors[identity] = str(exc)
        result["evidence_errors"] = errors
        result["remaining"] = [r for r in state["catalogue"]["queue"] if r["id"] not in decided]
        result["next"] = "Complete candidate decisions, then run plan to validate the matrix."
        try:
            validate(state["catalogue"]["queue"], rows, mode=state.get("mode"),
                     initial=state["initial"], root=root)
        except (ValueError, KeyError, TypeError) as exc:
            result["validation_error"] = str(exc)
    elif state["phase"] == "PLANNING":
        result["next"] = "Write the structured plan and run seal for human approval."
    else:
        try:
            bundle = approved_bundle(root, state, decision)
            step, _ = boundary(root, state, bundle, policy)
            if state["phase"] == "EXECUTING" and step:
                result["next"] = ("apply " if step.get("operation_ids") and not state["active"]["operations"] else "verify ") + step["id"]
            else:
                result["next"] = "start " + step["id"] if step else "finish" if state["phase"] != "COMPLETE" else "complete"
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result["blocked"] = str(exc)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("action", choices=("init", "status", "plan", "seal", "start", "apply", "verify", "finish"))
    parser.add_argument("step", nargs="?")
    parser.add_argument("--profile", action="append", default=[])
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--mode", choices=("auto", "greenfield", "rework"), default="auto",
                        help="Initial evidence mode; existing project artifacts cannot opt into greenfield")
    parser.add_argument("--plan", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        policy = read_json(root / CONFIG / "policy.json")
        decision = read_json(root / CONFIG / "decision.json", {})
        if args.action == "status":
            result = status(root, load(root), policy, decision)
        else:
            with locked(root):
                if args.action == "init":
                    result = init(root, policy, args.profile, args.restart, args.mode)
                else:
                    state = load(root)
                    result = (plan_phase(root, state, policy) if args.action == "plan"
                              else seal(root, state, policy, args.plan or root / PLAN) if args.action == "seal"
                              else execute(root, state, policy, decision, args.action, args.step))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"phase": "BLOCKED", "reason": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
