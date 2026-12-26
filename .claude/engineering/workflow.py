"""Persistent architecture workflow; use an independent human-controlled approval."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import errno
import json
import os
from pathlib import Path
import re
from datetime import datetime, timezone
import subprocess
import sys
import tempfile
import uuid

import plan_derive
import plan_order
import plan_report
import design_contract
import visual_evidence
import autonomy
import dossier_report
import workflow_draft
import native_planning
import workflow_summary
import workflow_facets
import workflow_fill
import workflow_plan_lines, workflow_store, workflow_rows  # one line: the explorer contracts pin line numbers below
import workflow_approval
import workflow_messages
import workflow_query
import workflow_help
import workflow_recover
import workflow_hints
import workflow_reference
import workflow_rules
import workflow_complexity
import workflow_questions
from harness_capabilities import preference, reminder
import workflow_repair
from workflow_repair_journal import RepairJournal, bytes_digest, json_bytes, repair_key, patch_intent
from gdc_lock import exclusive_file_lock
import tool_operations
import verification_quality
import quality
import scorecard
from quality import CONFIG, read_json
from workflow_catalog import build, digest, validate, draft_row, extension, effective_catalogue, evaluation_contract, EvaluationValidationError
from automation_assessment import backlog
from workflow_evidence import project_mode
from workflow_scope import DRAFTS, changes, covers, inventory, valid_scope

WORK = Path(CONFIG) / "workflow"
STATE = WORK / "state.json"
DRAFT = Path(".hms-state/workflow/evaluation.json")
PLAN = Path(".hms-state/audit/plan.json")
EVIDENCE = Path(".hms-state/audit/candidate-evidence.json")
BACKLOG = Path(".hms-state/audit/automation-backlog.json")
REVIEW = Path(".hms-state/audit/autonomy-review.json")
PHASES = {"DISCOVERY", "PLANNING", "APPROVAL", "READY", "EXECUTING", "VALIDATION", "COMPLETE"}


def sync_directory(path):
    if os.name == "posix":
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            try:
                os.fsync(fd)
            except OSError as exc:
                if exc.errno not in (errno.EINVAL, errno.ENOTSUP):
                    raise  # some local filesystems do not support directory fsync
        finally:
            os.close(fd)


# State keys that, once sealed, live only in the sealed bundle (the contract); the state keeps their hash.
SEALED_KEYS = {"catalogue": "catalogue", "initial": "initial", "before": "before", "initial_governance": "governance"}


def _bundle_file(root, state):
    return root / WORK / "tasks" / state["task"] / "bundle.json"


def hydrate_state(root, state):
    """Put back the keys a sealed state refers to the bundle for (checked by hash), so callers see one full state."""
    refs = state.pop("sealed_refs", None)
    if not refs:
        return state
    try:
        bundle = json.loads(_bundle_file(root, state).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("Stored object bundle.json is missing or unreadable; use back, amend or restart") from None
    for key, expected in refs.items():
        value = bundle.get(SEALED_KEYS[key])
        if digest(value) != expected:
            raise ValueError(f"Stored object {key} is damaged (the sealed bundle no longer matches its hash); use back, amend or restart")
        state[key] = value
    return state


def slim_state(root, state):
    """The state as stored: sealed keys replaced by their hash when the bundle holds the identical value."""
    if state.get("layout") != workflow_store.LAYOUT or state.get("phase") in ("DISCOVERY", "PLANNING") or "task" not in state:
        return state
    try:
        bundle = json.loads(_bundle_file(root, state).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return state
    stored, refs = dict(state), {}
    for key, name in SEALED_KEYS.items():
        if key in stored and name in bundle and digest(stored[key]) == digest(bundle[name]):
            refs[key] = digest(stored.pop(key))
    if refs:
        stored["sealed_refs"] = refs
    return stored


def sealed_pointer(field, value):
    return {"in_sealed_bundle": field, "sha256": digest(value)}


def write(path, value):
    if path.as_posix().endswith(DRAFT.as_posix()) and isinstance(value, list):
        value = workflow_rows.compact(value)  # the evaluation file omits the implied automation block of ruled-out rows
    if path.name == "state.json" and isinstance(value, dict) and path.as_posix().endswith(STATE.as_posix()):
        value = slim_state(path.parents[len(STATE.parts) - 1], value)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(json_bytes(value))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def preserve_backup(path, original, *, reconcile=False):
    """Publish complete original bytes without replacing an existing backup."""
    fd, temporary = tempfile.mkstemp(prefix=".repair-backup-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(original)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            # Linking a complete fsynced file is atomic and never overwrites.
            os.link(temporary, path)
        except FileExistsError:
            if not reconcile or not path.is_file() or path.is_symlink() or path.read_bytes() != original:
                raise ValueError("Syntax recovery backup already exists; inspect before retrying")
        sync_directory(path.parent)
    finally:
        os.unlink(temporary)


def safe_workflow_path(root, path):
    if not path.resolve().is_relative_to(root) or any(
            p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)):
        raise ValueError("Symlinked workflow path")
    return path


@contextmanager
def locked(root, recovery_key=None):
    """Keep the legacy sentinel as a fail-closed guard for unjournaled mutations.

    Only matching repair intents can recover a sentinel from a crashed new
    process, and only while holding the stable OS lock. Never reap an unknown
    legacy lock or replay an arbitrary external operation.
    """
    lock = safe_workflow_path(root, root / WORK / "lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    os_lock = safe_workflow_path(root, lock.with_name("lock.os"))
    marker = lock / "repair.json"
    with exclusive_file_lock(os_lock):
        state_path = safe_workflow_path(root, root / STATE)
        if state_path.exists():
            existing_state = read_json(state_path)
            if not isinstance(existing_state, dict):
                raise ValueError("Invalid workflow state")
            prior = existing_state.get(RepairJournal.FIELD)
            if isinstance(prior, dict) and prior.get("stage") in RepairJournal.PENDING and prior.get("key") != recovery_key:
                raise ValueError("Pending repair must be reconciled with its original request")
        recovering = False
        try:
            lock.mkdir()
        except FileExistsError as exc:
            safe_workflow_path(root, marker)
            if (recovery_key is None or not marker.is_file() or marker.stat().st_size > 4096
                    or read_json(marker) != {"repair_key": recovery_key}):
                raise ValueError("Workflow lock requires inspection; only matching journaled repair can recover automatically.") from exc
            recovering = True
        else:
            if recovery_key is not None:
                write(marker, {"repair_key": recovery_key})
        preserve = True
        try:
            yield
        except Exception:
            # Handled failures retain a journal only when effects are uncertain.
            # Process termination bypasses this cleanup and retains the marker.
            if recovery_key is None:
                preserve = False
            else:
                if not (root / STATE).exists():
                    preserve = False  # no workflow state or reserved repair attempt
                else:
                    state = load(root)
                    record = state.get(RepairJournal.FIELD)
                    preserve = (isinstance(record, dict) and (
                        (record.get("key") == recovery_key and record.get("stage") in RepairJournal.PENDING)
                        or (recovering and record.get("key") != recovery_key)))
            raise
        else:
            preserve = False
        finally:
            if not preserve:
                if marker.exists():
                    marker.unlink()
                lock.rmdir()
                sync_directory(lock.parent)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def governance(root):
    core = root / CONFIG
    names = ("policy.json", "baseline.json", "routes.json", "toolbox.json", "agent-research-tracks.json", "native_capabilities.json")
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
    return hydrate_state(root, state)


def paths(root, state):
    base = WORK / "tasks" / state["task"]
    folder = root / base
    bundle, report = folder / "bundle.json", folder / "report.md"
    for path in (bundle, report, *folder.parents, folder):
        if path != root and path.is_relative_to(root) and path.is_symlink():
            raise ValueError("Symlinked workflow dossier path")
    return bundle, report


def commands(policy, key):
    rows = policy.get(key, [])
    result = {}
    for row in rows:
        identity = row["id"]
        if not isinstance(identity, str) or not identity or identity in result:
            raise ValueError(f"Invalid or duplicate {key} command")
        if key == "commands" and row.get("kind", "command") != "command":
            raise ValueError("Verification commands may not provision tools")
        tool_operations.validate(row)
        result[identity] = row
    return result


PHASE_LOG_LIMIT = 200


def log_phase(state, action, slice_id=None):
    """Append a UTC transition record for measurement only; it never gates or alters workflow decisions."""
    entry = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "task": state["task"][:8],
             "action": action, "phase": state["phase"]}
    if slice_id:
        entry["slice"] = slice_id
    state.setdefault("phase_log", []).append(entry)
    del state["phase_log"][:-PHASE_LOG_LIMIT]


def init(root, policy, selected, restart, requested_mode="auto", intent="unspecified", harness="generic"):
    if (root / STATE).exists() and load(root)["phase"] != "COMPLETE" and not restart:
        raise ValueError("Active task exists. Resume it; --restart invalidates its approval.")
    carried = {}
    if restart and (root / STATE).exists():
        # A restart that omits a declaration keeps the previous task's: omitting --profile once cost a
        # whole task (33 candidates instead of 45). Explicit flags always win; the mode is re-proposed.
        try:
            previous = load(root)
            old_profiles, old_intent = list(previous["catalogue"]["profiles"]), previous.get("intent", "unspecified")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            old_profiles, old_intent = [], "unspecified"
        if not selected and old_profiles:
            selected, carried["profile"] = list(old_profiles), list(old_profiles)
        if intent == "unspecified" and old_intent != "unspecified":
            intent, carried["intent"] = old_intent, old_intent
    config = autonomy.configuration(policy)  # facets are unknown at init: adaptive starts as critical
    native_planning.configuration(policy)
    if intent not in native_planning.INTENTS:
        raise ValueError("Unknown native planning intent")
    declared_none = NO_PROFILE in selected
    selected = [name for name in selected if name != NO_PROFILE]
    if declared_none and selected:
        raise ValueError(f"--profile {NO_PROFILE} cannot be combined with other profiles")
    git_state = workflow_recover.ensure_git(root)
    catalogue = build(root, selected, intent)
    initial = inventory(root, policy)
    mode = project_mode(initial, requested_mode)
    if mode == "greenfield" and not catalogue["profiles"] and not declared_none:
        # GAICA-001: the user named Python but init ran without it (profiles=[]).
        raise ValueError("Greenfield has no detectable stack: declare the intended technology with --profile "
                         f"({', '.join(available_profiles())}) or --profile {NO_PROFILE} if it is outside the catalogue")
    state = {"task": uuid.uuid4().hex, "phase": "DISCOVERY", "catalogue": catalogue, "mode": mode, "intent": intent,
             "initial": initial, "before": scorecard.capture(root),
             "initial_governance": governance(root), "initial_policy": policy,
             "extensions": [], "completed": [], "active": None, "mode_confirmation": None,
             "layout": workflow_store.LAYOUT}
    if (root / STATE).exists():
        try:
            state["phase_log"] = list(load(root).get("phase_log", []))  # a restart continues the same timeline
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    log_phase(state, "init")
    write(root / STATE, state)
    write(root / DRAFT, [draft_row(row) for row in catalogue["queue"]])
    write(root / EVIDENCE, {"task": state["task"], "mode": mode, "status": "PENDING"})
    write(root / BACKLOG, {"task": state["task"], "status": "PENDING", "proposals": []})
    keep_restore_point(root, state, "discovery")
    return {"task": state["task"], "phase": state["phase"], "candidates": len(catalogue["queue"]), "git": git_state,
            "profiles": catalogue["profiles"], "mode": mode, "autonomy": {"mode": (config or {}).get("mode", "legacy"), "details": "run: workflow.py autonomy"}, "evaluation": DRAFT.as_posix(), "plan": PLAN.as_posix(),
            "contract": {"by_reference": RUN_PREFIX + "contract", "note": "Field names and allowed values; read it only when you write JSON rows."},
            "native_planning": native_planning.decision(state, policy, harness),
            "evidence_rule": "initial file anchors + argument" if mode == "rework" else "structured design argument",
            "mode_confirmation": MODE_QUESTION | {"proposed": mode},
            "facet_questions": workflow_facets.QUESTION,
            "commands": workflow_help.lines("DISCOVERY"), "read_now": workflow_help.reading("DISCOVERY"), "speaking": workflow_help.SPEAKING,
            "excluded": catalogue.get("excluded", []),
            **({"carried_over": carried} if carried else {})}


RUN_PREFIX = "python3 .claude/engineering/workflow.py "

NO_PROFILE = "none"


def available_profiles():
    return [p["name"] for p in read_json(Path(__file__).resolve().parent / "toolbox.json")["profiles"]]


MODE_QUESTION = {
    "required": True,
    "native_question": {
        "question": "Is this a brand-new project, or do you want to change code that already exists here?",
        "header": "Project type", "multiSelect": False,
        "options": [
            {"label": "New project", "description": "The folder has nothing of yours yet; I start from scratch.", "mode": "greenfield"},
            {"label": "Existing project", "description": "There is code here that I must respect and change carefully.", "mode": "rework"}]},
    "how_to_ask": "Show native_question exactly as written; put the proposed mode's option first and mark it (Recommended). "
                  "Map the answer through each option's `mode` to confirm-mode.",
    "ask": "Ask the human with the native question tool (AskUserQuestion in Claude) whether this is a "
           "new project (greenfield) or changes an existing one (rework), showing the proposed mode and the "
           "technology profiles in use; never answer for them. A different stack also requires init --restart.",
    "record": "workflow.py confirm-mode greenfield|rework",
    "on_mismatch": "If the human picks the other mode, run init --restart --mode <their choice>."}


def confirm_mode(root, state, answer):
    """Record the human's native answer; the sealed approval binds the mode again later."""
    if state["phase"] != "DISCOVERY":
        raise ValueError("Mode can be confirmed only during DISCOVERY")
    if answer not in {"greenfield", "rework"}:
        raise ValueError("confirm-mode needs greenfield or rework")
    if answer != state["mode"]:
        project_mode(state["initial"], answer)  # refuses a choice the evidence cannot support
        raise ValueError(f"Human chose {answer} but the task was initialized as {state['mode']}; "
                         f"run init --restart --mode {answer}")
    state["mode_confirmation"] = {"mode": answer, "source": "native_human_question"}
    log_phase(state, "confirm-mode")
    write(root / STATE, state)
    return {"phase": state["phase"], "mode": answer, "mode_confirmation": state["mode_confirmation"]}


def fill_lines(root, state, source):
    """Expand the model's one-line decisions into full draft rows (DISCOVERY) or plan records (PLANNING)."""
    if state["phase"] == "PLANNING":
        return fill_plan_lines(root, state, source)
    if state["phase"] != "DISCOVERY":
        raise ValueError("Lines can be filled only during DISCOVERY (rows) or PLANNING (plan records)")
    transaction = state.get(RepairJournal.FIELD)
    if isinstance(transaction, dict) and transaction.get("stage") in RepairJournal.PENDING:
        raise ValueError("A repair is pending; finish it before filling rows")
    rows = read_evaluation(root / DRAFT)
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("The draft is not a list of candidate objects; repair it first")
    filled = workflow_fill.apply(rows, source, state["mode"], state.get("initial") if isinstance(state.get("initial"), dict) else None)
    write(root / DRAFT, rows)
    log_phase(state, "fill")
    write(root / STATE, state)
    return {"phase": state["phase"], "filled": filled,
            "next": "Run: python3 .claude/engineering/workflow.py query remaining (what is left). Decide rows with fill (APPLY/EVALUATE/DEFER take the long line; selected tools add three automation fields; rework rows end with file evidence); edit the JSON draft only for a proposed reusable artifact (PERSIST); then run: python3 .claude/engineering/workflow.py plan"}


def fill_plan_lines(root, state, source):
    plan = read_evaluation(root / PLAN)
    count = workflow_plan_lines.apply(plan, source)
    write(root / PLAN, plan)
    log_phase(state, "fill-plan")
    write(root / STATE, state)
    return {"phase": "PLANNING", "filled": count,
            "next": "Run: python3 .claude/engineering/workflow.py review (GAICA fills what it can derive and says what is still blank), then seal"}


def query(root, state, what, name):
    """Read-only lookups so the agent never has to write code to find its way around."""
    if what == "paths":
        bundle, report = paths(root, state)
        located = {"state": STATE, "draft": DRAFT, "plan": PLAN, "evidence": EVIDENCE, "review": REVIEW,
                   "plan_bundle": bundle.relative_to(root), "plan_report": report.relative_to(root),
                   "decision": Path(CONFIG) / "decision.json", "policy": Path(CONFIG) / "policy.json"}
        return {"paths": {key: {"path": Path(value).as_posix(), "exists": (root / value).exists()}
                          for key, value in located.items()}}
    if what == "remaining":
        return workflow_query.remaining(read_evaluation(root / DRAFT))
    if what == "next":
        return workflow_query.next_rows(read_evaluation(root / DRAFT), name)
    if what == "row":
        return {"row": workflow_query.row(read_evaluation(root / DRAFT), name)}
    if what == "files":
        return workflow_query.files(inventory(root, read_json(root / CONFIG / "policy.json")), name)
    if what == "get":
        if not name:
            raise ValueError("query get needs --name with a dotted path, e.g. catalogue.profiles")
        return {"value": workflow_query.get(state, name)}
    raise ValueError("query needs one of: paths, remaining, next, row, files, get")


def facet_answers(state):
    return (state.get("facets") or {}).get("answers")


def complexity(state):
    return workflow_complexity.assess(state.get("intent"), facet_answers(state))


def confirm_facets(root, state, answers):
    """Record the human's native facet answers and let the controller rule out the options they exclude."""
    if state["phase"] != "DISCOVERY":
        raise ValueError("Facets can be confirmed only during DISCOVERY")
    transaction = state.get(RepairJournal.FIELD)
    if isinstance(transaction, dict) and transaction.get("stage") in RepairJournal.PENDING:
        raise ValueError("A repair is pending; finish it before confirming facets")
    parsed = {**(state.get("facets") or {}).get("answers", {}), **workflow_facets.parse(answers)}
    rows = read_evaluation(root / DRAFT)
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("The draft is not a list of candidate objects; repair it first")
    matched, changed = workflow_facets.resolve(rows, parsed)
    tier = workflow_complexity.assess(state.get("intent"), parsed)["tier"]
    by_size = workflow_facets.resolve_light(rows, tier, state.get("mode"))
    changed += by_size
    if changed:
        write(root / DRAFT, rows)
    state["facets"] = {"answers": parsed, "source": "native_human_question"}
    log_phase(state, "confirm-facets")
    write(root / STATE, state)
    return {"phase": state["phase"], "facets": parsed, "complexity": complexity(state), "resolved": matched, "written_now": changed, "resolved_by_task_size": by_size,
            "unanswered": [f for f in workflow_facets.FACETS if f not in parsed],
            "next": "Decide the remaining candidates (the ruled-out ones are already filled): run python3 .claude/engineering/workflow.py query next, then run: python3 .claude/engineering/workflow.py plan"}


def validate_plan(plan, policy):
    plan_report.validate(plan)
    tests, operations = commands(policy, "commands"), commands(policy, "operations")
    provisioned = set()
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
        recipes = [operations[i].get("kind", "command") for i in step.get("operation_ids", [])]
        if step["method"] == "provision":
            if step["paths"] or not recipes or any(k not in tool_operations.KINDS for k in recipes):
                raise ValueError("Provision slices must have no application paths and use only approved provisioning recipes")
        elif any(k in tool_operations.KINDS for k in recipes):
            raise ValueError("Tool provisioning requires its own approved provision slice")
        for identity in step.get("operation_ids", []):
            row = operations[identity]
            if row.get("kind") in tool_operations.KINDS:
                provisioned.add(identity)
            elif not tool_operations.references(row["argv"], operations) <= provisioned:
                raise ValueError("Managed tool must be provisioned in an earlier approved slice")
        for identity in step["check_ids"]:
            if not tool_operations.references(tests[identity]["argv"], operations) <= provisioned:
                raise ValueError("Managed tool check must follow a provision slice")
    for row in tests.values():
        if not tool_operations.references(row["argv"], operations) <= provisioned:
            raise ValueError("Final managed-tool checks require approved provisioning")
    plan_report.validate_testing(plan, tests, policy.get("require_test_design", False))




def base_inventory(state):
    """Files as they were when planning (re)started: the original inventory, or the one noted by amend."""
    return state.get("baseline", state["initial"])


def discovery_catalogue(root, state, policy):
    if inventory(root, policy) != base_inventory(state):
        raise ValueError("Files changed before approval; restore or restart discovery")
    if governance(root) != state["initial_governance"]:
        raise ValueError("Configure human-reviewed operations/checks before init; governance changed")
    catalogue = state["catalogue"]
    if "baseline" not in state:  # after amend the written files legitimately change what detection would find
        if build(root, catalogue["profiles"], state.get("intent", "unspecified")) != catalogue:
            raise ValueError("Catalog/profile detection changed; restart discovery")
    mode = state.get("mode")
    if project_mode(state["initial"], mode) != mode:
        raise ValueError("Evidence mode missing or changed; restart discovery")
    return effective_catalogue(catalogue, state.get("extensions", []))


def checked_discovery(root, state, policy):
    catalogue = discovery_catalogue(root, state, policy)
    return catalogue, validate(catalogue["queue"], read_evaluation(root / DRAFT),
                               mode=state["mode"], initial=state["initial"], root=root)


def configure_tools(root, state, policy):
    """Refresh only human-reviewed operations/checks before sealing without losing research."""
    if state["phase"] not in {"DISCOVERY", "PLANNING"}:
        raise ValueError("Tool definitions cannot change after sealing; restart and obtain approval")
    baseline = state.get("initial_policy")
    stable = lambda value: {k: v for k, v in value.items() if k not in {"operations", "commands"}}
    if not isinstance(baseline, dict) or stable(baseline) != stable(policy):
        raise ValueError("Only operations/checks may be refreshed; other policy changes require restart")
    if inventory(root, policy) != base_inventory(state):
        raise ValueError("Project files changed; restart or restore original inventory")
    updated = governance(root)
    policy_name = f"{CONFIG}/policy.json"
    if {k: v for k, v in updated.items() if k != policy_name} != {
            k: v for k, v in state["initial_governance"].items() if k != policy_name}:
        raise ValueError("Non-policy governance changed; restart required")
    commands(policy, "commands")
    definitions = commands(policy, "operations")
    state.update(initial_policy=policy, initial_governance=updated, before=scorecard.capture(root))
    write(root / STATE, state)
    return {"phase": state["phase"], "operations": {identity: tool_operations.preview(row)
                                                    for identity, row in definitions.items()},
            "notice": "No tools installed; exact definitions still require human approval of sealed dossier."}


TEST_ADAPTER = ".claude/engineering/templates/python_unittest_adapter.py"


def add_test_check(root, state, policy, name):
    """Register the shipped unittest adapter as a required check; the sealed dossier still shows the exact command."""
    if state["phase"] not in {"DISCOVERY", "PLANNING"}:
        raise ValueError("Tool definitions cannot change after sealing; restart and obtain approval")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name):
        raise ValueError("Check name must be 1-32 letters, digits, - or _ (use --name)")
    if not (root / TEST_ADAPTER).is_file():
        raise ValueError("The shipped test adapter is missing; reinstall GAICA")
    existing = [c for c in policy.get("commands", []) if isinstance(c, dict)]
    if any(c.get("id") == name for c in existing):
        raise ValueError(f"A check named {name!r} already exists")
    updated = {**policy, "commands": [*policy.get("commands", []),
               {"id": name, "argv": ["python3", TEST_ADAPTER], "capture_metrics": True, "require_test_counts": True}]}
    write(root / CONFIG / "policy.json", updated)
    result = configure_tools(root, state, updated)
    return {**result, "checks": sorted(c["id"] for c in updated["commands"]), "added": name,
            "next": f"Use check id {name!r} in the plan's testing cases (check_id) and slices (check_ids)."}


def add_option(root, state, group, name, reference):
    if state["phase"] != "DISCOVERY":
        raise ValueError("Newly found options must be registered before planning")
    candidate = extension(group, name, reference)
    extras = state.setdefault("extensions", [])
    effective_catalogue(state["catalogue"], [*extras, candidate])
    draft = read_evaluation(root / DRAFT)
    draft.append(draft_row(candidate))
    write(root / DRAFT, draft)
    extras.append(candidate)
    write(root / STATE, state)
    return {"phase": "DISCOVERY", "registered": candidate, "evaluation": DRAFT.as_posix()}


def read_evaluation(path):
    return parse_evaluation(path.read_bytes().decode("utf-8"))


def parse_evaluation(source):
    """Report syntax failures without guessing missing semantic content."""
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise EvaluationValidationError([{"path": "", "code": "duplicate_key",
                                                  "message": "Duplicate JSON key: " + key}])
            result[key] = value
        return result

    def reject_constant(value):
        raise EvaluationValidationError([{"path": "", "code": "invalid_constant",
                                          "message": "Nonstandard JSON constant: " + value}])
    try:
        return workflow_rows.expand(json.loads(source, object_pairs_hook=unique_pairs, parse_constant=reject_constant))
    except json.JSONDecodeError as exc:
        raise EvaluationValidationError([{"path": "", "code": "invalid_json",
                                          "message": exc.msg, "line": exc.lineno,
                                          "column": exc.colno, "offset": exc.pos}]) from exc


def consume_repair_attempt(root, state):
    attempts = state.get("evaluation_repair_attempts", 0)
    if type(attempts) is not int or not 0 <= attempts < 3:
        raise ValueError("Evaluation repair budget exhausted; inspect diagnostics before restarting discovery")
    state["evaluation_repair_attempts"] = attempts + 1
    write(root / STATE, state)


def repair_request(root, patch_file, syntax_sha):
    """Snapshot the explicit GDC repair intent before locking (no second file read)."""
    if (patch_file is None) == (syntax_sha is None):
        raise ValueError("Repair requires exactly one of --patch or --syntax")
    if syntax_sha is not None:
        if len(syntax_sha) != 64 or any(c not in "0123456789abcdef" for c in syntax_sha):
            raise ValueError("Invalid syntax SHA")
        return {"draft_sha256": syntax_sha, "kind": "syntax"}
    path = safe_workflow_path(root, root / patch_file)
    if not path.is_file() or path.stat().st_size > 1_000_000:
        raise ValueError("Missing or oversized repair patch")
    return patch_intent(read_evaluation(path))


def repair_evaluation(root, state, policy, patch_file, syntax_sha=None, *, intent=None, key=None):
    if state["phase"] != "DISCOVERY":
        raise ValueError("Repair is only available during DISCOVERY")
    if (patch_file is None) == (syntax_sha is None):
        raise ValueError("Repair requires exactly one of --patch or --syntax SHA256")
    draft = safe_workflow_path(root, root / DRAFT)
    original = draft.read_bytes()
    original_sha = bytes_digest(original)
    queue = discovery_catalogue(root, state, policy)["queue"]
    def check(value):
        return validate(queue, value, mode=state["mode"], initial=state["initial"], root=root)
    transaction = (RepairJournal(state, key, lambda value: write(root / STATE, value))
                   if intent is not None else None)
    previous = state.get(RepairJournal.FIELD)
    if transaction is None and previous is not None and (
            not isinstance(previous, dict) or previous.get("stage") in RepairJournal.PENDING):
        raise ValueError("Use the original GDC repair request to reconcile pending work")
    before_sha = intent["draft_sha256"] if intent is not None else original_sha
    backup = (root / DRAFT.parent / ("evaluation-original-" + before_sha + ".json")
              if syntax_sha is not None else None)
    def receipt(after):
        extra = ({"backup": str(backup.relative_to(root))} if backup is not None
                 else {"patches": len(intent["patches"] if intent is not None else request["patches"])})
        identity = ({"repair_key": key, "task": state["task"], "attempt": transaction.record["attempts"],
                     "before_sha256": before_sha, "governance_sha256": transaction.governance}
                    if transaction is not None else {})
        return {"phase": "DISCOVERY", "status": "REPAIRED_SYNTAX" if backup is not None else "REPAIRED",
                **extra, **identity, "draft_sha256": after, "next": "Run: python3 .claude/engineering/workflow.py plan"}
    if transaction is not None and transaction.record is not None:
        record = transaction.record
        if record["before_sha256"] != before_sha:
            raise ValueError("Repair identity differs from persisted journal")
        if record["stage"] in ("PREPARED", "COMPLETE"):
            expected = record["receipt"]
            if not isinstance(expected, dict) or expected != receipt(expected.get("draft_sha256")):
                raise ValueError("Invalid prepared repair receipt")
            if original_sha == expected["draft_sha256"]:
                check(parse_evaluation(original.decode("utf-8")))
                if backup is not None:
                    safe_workflow_path(root, backup)
                    if not backup.is_file() or sha(backup) != before_sha:
                        raise ValueError("Missing or changed repair backup")
                return transaction.complete(original_sha)
            if record["stage"] == "COMPLETE" or original_sha != before_sha:
                raise ValueError("Draft changed after repair; inspect before retrying")
    if intent is not None and original_sha != before_sha:
        raise ValueError("Stale repair request; refresh diagnostics")
    if syntax_sha is not None:
        if syntax_sha != original_sha:
            raise ValueError("Stale repair request; refresh diagnostics")
        source = original.decode("utf-8")
        try:
            parse_evaluation(source)
        except EvaluationValidationError as exc:
            if exc.diagnostics[0]["code"] != "invalid_json":
                raise
        else:
            raise ValueError("JSON syntax already valid")
        if transaction is not None:
            transaction.start(original_sha)
        else:
            consume_repair_attempt(root, state)
        try:
            rows = parse_evaluation(workflow_repair.normalize_syntax(source))
            check(rows)
        except (ValueError, KeyError, TypeError):
            if transaction is not None:
                transaction.reject()
            raise
    else:
        rows = parse_evaluation(original.decode("utf-8"))
        try:
            check(rows)
        except EvaluationValidationError as exc:
            diagnostics = exc.diagnostics
        else:
            raise ValueError("Evaluation already valid; no repair required")
        request = ({"draft_sha256": intent["draft_sha256"], "patches": intent["patches"]}
                   if intent is not None else read_evaluation(patch_file))
        if not isinstance(request, dict) or set(request) != {"draft_sha256", "patches"}:
            raise ValueError("Repair requires draft_sha256 and patches")
        if request["draft_sha256"] != original_sha:
            raise ValueError("Stale repair request; refresh diagnostics")
        if transaction is not None:
            transaction.start(original_sha)
        else:
            consume_repair_attempt(root, state)
        try:
            rows = workflow_repair.repair(rows, diagnostics, request["patches"], validate=check)
        except (ValueError, KeyError, TypeError):
            if transaction is not None:
                transaction.reject()
            raise
    if sha(draft) != original_sha:
        raise ValueError("Evaluation changed during repair")
    discovery_catalogue(root, state, policy)
    result = receipt(bytes_digest(json_bytes(workflow_rows.compact(rows))))
    if transaction is not None:
        transaction.prepare(result)
    if backup is not None:
        safe_workflow_path(root, backup)
        preserve_backup(backup, original, reconcile=transaction is not None)
    if sha(draft) != original_sha:
        raise ValueError("Evaluation changed before commit")
    write(draft, rows)
    actual = sha(draft)
    if actual != result["draft_sha256"]:
        raise ValueError("Repair receipt does not match saved draft")
    return transaction.complete(actual) if transaction is not None else result


def keep_restore_point(root, state, label):
    """Best effort: a failed restore point must never block the work itself."""
    try:
        workflow_recover.checkpoint(root, state, label, sys.modules[__name__])
        return None
    except (OSError, ValueError, KeyError) as exc:
        return f"Restore point '{label}' was not saved: {exc}"


def plan_phase(root, state, policy, harness="generic"):
    if state["phase"] != "DISCOVERY":
        raise ValueError("Only DISCOVERY can enter PLANNING")
    if (state.get("mode_confirmation") or {}).get("mode") != state["mode"]:
        raise ValueError("Confirm the project mode with the human first: ask natively, then run confirm-mode")
    catalogue, evaluations = checked_discovery(root, state, policy)
    native = native_planning.decision({**state, "phase": "PLANNING"}, policy, harness, transition=True)
    captured = {"task": state["task"], "mode": state["mode"], "status": "CAPTURED", "evaluation_sha256": digest(evaluations)}
    if state.get("layout") == workflow_store.LAYOUT:  # one copy of the rows: the evaluation file (sealed copy: the bundle)
        captured.update(evaluation_ref=DRAFT.as_posix(), rows=len(evaluations),
                        receipts=[{"id": r["id"], "evidence": r["evidence"]} for r in evaluations if r["evidence"]])
    else:
        captured["evaluation"] = evaluations
    write(root / EVIDENCE, captured)
    draft = workflow_draft.generate(state["mode"], evaluations, by_reference=state.get("layout") == workflow_store.LAYOUT)
    if policy.get("require_test_design", False):
        # Blank rows with the exact field names: fill them in or delete what you do not need (never change the shapes).
        draft["testing"] = {"frameworks": [{"name": "", "reason": "", "evidence": "", "check_ids": []}],
                            "cases": [dict.fromkeys(("id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id"), "")],
                            "not_applicable": {"B1": {}}}
    write(root / PLAN, draft)
    write(root / BACKLOG, {"task": state["task"], "status": "PROPOSED", "proposals": backlog(evaluations)})
    state.update(phase="PLANNING", evaluation_sha256=digest(evaluations))
    log_phase(state, "plan")
    write(root / STATE, state)
    keep_restore_point(root, state, "plan")
    return {"phase": "PLANNING", "evaluated": len(evaluations), "mode": state["mode"],
            "plan_contract": planning_contract(state, policy), "native_planning": native,
            "evidence": EVIDENCE.as_posix(), "anchors": sum(len(r["evidence"]) for r in evaluations),
            "plan": PLAN.as_posix(), "automation_backlog": BACKLOG.as_posix(),
            "persistence_proposals": len(backlog(evaluations))}


def planning_contract(state, policy):
    return {"mode": state["mode"], "draft": PLAN.as_posix(),
            "example": "Use the installed templates/preimplementation-plan.json for structure only.",
            "skill_discovery_status": sorted(plan_report.DISCOVERY_STATUSES),
            "skill_decision": sorted(plan_report.SKILL_DECISIONS),
            "risk": sorted(plan_report.RISKS), "method": sorted(plan_report.METHODS),
            "impacts": sorted(autonomy.IMPACTS),
            "check_ids": sorted(commands(policy, "commands")),
            "operation_ids": sorted(commands(policy, "operations")),
            "testing": {
                "required": policy.get("require_test_design", False),
                "core_kinds": sorted(plan_report.CORE_TEST_KINDS),
                "allowed_kinds": sorted(plan_report.TEST_KINDS),
                "framework_fields": ["name", "reason", "evidence", "check_ids"],
                "case_fields": ["id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id"],
                "not_applicable": "Object keyed by contract ID (B1, B2...), each value an object {technique: specific reason}, e.g. {\"B1\": {\"property\": \"no generated inputs here\"}}. Techniques are the kinds in allowed_kinds; never use technique names as top-level keys.",
                "skill_candidate_fields": ["name", "source", "revision", "decision", "reason", "evidence", "installation"],
                "guidance": "Reuse existing or native frameworks; only add specialist tools for evidenced risks. "
                            "Every contract needs concrete cases and a case or justified omission for each core kind. "
                            "Add risk-specific cases only when applicable; map them to approved checks in the relevant slices. "
                            "Use references/testing-enforcement.md; do not evaluate the whole framework catalogue."
            },
            "plan_lines": {"how": "Use python3 .claude/engineering/workflow.py fill --lines - (stdin). Separate list items with ';'. Omit depends_on to keep dependencies (new steps default to none). An empty final column clears them.",
                           "formats": {k: "|".join((k,) + f) for k, f in workflow_plan_lines.SPEC.items()}},
            "instructions": ["Fill generated plan fields, including title, unique record IDs and actual evidence.",
                             "Every change requires at least one approved check ID; nonmanual changes require approved operation IDs.",
                             "Do not invent checks or impact tags; use unknown for uncertain impacts.",
                             "A step's checks run when the step is verified: put the tests in the same step as the code they test (or in an earlier one). A check scheduled before its tests exist can never pass, and seal rejects it.",
                             "Review before seal; independent human approval remains mandatory."]}


def planning_inputs(root, state, policy, source):
    if state["phase"] != "PLANNING":
        raise ValueError("Run workflow.py plan after evaluating every candidate")
    catalogue, evaluations = checked_discovery(root, state, policy)
    if state["evaluation_sha256"] != digest(evaluations):
        raise ValueError("Candidate decisions changed after discovery; restart for review")
    plan = read_evaluation(source)
    reordered = plan_order.order_steps(plan)  # the controller, not the model, decides the order
    derived = plan_derive.derive(plan, sorted(commands(policy, "commands")), facet_answers(state), evaluations)
    moved = plan_report.normalise_check_order(plan)
    if moved or reordered or derived:
        write(source, plan)  # the file the person approves is the corrected one
        # Remember what was changed: review and seal both pass here, and the second pass finds nothing left to do.
        for key, items in (("check_order_fixed", moved), ("steps_reordered", reordered), ("filled_by_gaica", derived)):
            known = state.get(key, [])
            state[key] = known + [i for i in items if i not in known]
        write(root / STATE, state)
    plan = workflow_draft.expand(plan, evaluations)  # references are read back here; the sealed bundle stores this full plan
    validate_plan(plan, policy)
    design_contract.validate(plan, evaluations)
    design_contract.validate_checks(plan, policy)
    if plan["mode"] != state["mode"]:
        raise ValueError("Structured plan mode must match the initial evidence mode")
    return catalogue, evaluations, plan


def slim_review(state, review):
    """The review file keeps what the human decides on; the per-candidate rows are rebuilt from the evaluation on demand."""
    if state.get("layout") != workflow_store.LAYOUT:
        return review
    rows = [d for d in review["decisions"] if d["category"] == "candidate"]
    return {"config": review["config"], "counts": review["counts"], "required_ids": review["required_ids"],
            "review_sha256": autonomy.fingerprint(review),
            "decisions": [d for d in review["decisions"] if d["category"] != "candidate"],
            "candidate_decisions": {"rows_from": DRAFT.as_posix(), "count": len(rows),
                                    "how": "rebuilt by the controller from the plan and the evaluation; checked against review_sha256"}}


def expand_review(root, state, policy, source):
    """The full review a slim review file stands for; refuses when it no longer matches its plan and evaluation."""
    stored = read_json(root / REVIEW)
    if state["phase"] == "PLANNING":
        _, evaluations, plan = planning_inputs(root, state, policy, source)
    else:  # sealed: the contract itself is the source
        sealed = read_json(paths(root, state)[0])
        evaluations, plan = sealed["evaluation"], sealed["plan"]
    review = autonomy.build(plan, evaluations, policy, facet_answers(state), state.get("intent"))
    if review is None or stored.get("review_sha256") != autonomy.fingerprint(review):
        raise ValueError("Review file does not match the plan and evaluation it refers to; run review again")
    return review


def reference_problems(root, state, found=None):
    """Plain texts for every reference that no longer resolves (missing/damaged stored object, stale review file)."""
    problems = []
    for point in (found if found is not None else workflow_recover.points(root, state)):
        if point.get("store"):
            problems += [f"Restore point {point['label']}: {t}" for t in workflow_store.check(root, point["files"].values())]
    if state["phase"] not in ("DISCOVERY", "PLANNING") and state.get("layout") == workflow_store.LAYOUT:
        try:
            bundle = read_json(paths(root, state)[0])
        except (OSError, ValueError):
            return problems + ["Stored object bundle.json is missing or unreadable"]
        for path, field in ((DRAFT, "evaluation"), (PLAN, "plan")):
            pointer = read_json(root / path, {})
            if isinstance(pointer, dict) and "in_sealed_bundle" in pointer and digest(bundle.get(field)) != pointer.get("sha256"):
                problems.append(f"Stored object {path.name} no longer matches the sealed {field}")
    return problems


def review_preview(root, state, policy, source, harness="generic"):
    _, evaluations, plan = planning_inputs(root, state, policy, source)
    review = autonomy.build(plan, evaluations, policy, facet_answers(state), state.get("intent"))
    if review is None:
        return {"mode": "legacy", "notice": "No autonomy configuration; full sealed human approval remains mandatory."}
    write(root / REVIEW, slim_review(state, review))
    return {"mode": review["config"]["mode"], "counts": review["counts"],
            "review_path": REVIEW.as_posix(), "review_sha256": autonomy.fingerprint(review),
            "required_ids": review["required_ids"],
            "native_selection": {"required_choice_count": len(review["required_ids"]),
                                 "groups": autonomy.question_groups(review),
                                 "plain_questions": workflow_questions.plain_questions(review, autonomy.question_groups(review)),
                                 "how_to_ask": "Show each plain_questions entry to the human exactly as written (title, question, "
                                               "options) with the native question tool; never reword it or add technical terms. "
                                               "Then acknowledge the ids it covers.",
                                 "tools": preference(harness)["selection"], "guidance": reminder(harness)},
            "notice": "Present required choices to the human; no approval or execution occurs."}


def seal(root, state, policy, source):
    catalogue, evaluations, plan = planning_inputs(root, state, policy, source)
    review = autonomy.build(plan, evaluations, policy, facet_answers(state), state.get("intent"))
    bundle = {"task": state["task"], "catalogue": catalogue, "evaluation": evaluations, "mode": state["mode"],
              "plan": plan, "before": state["before"], "initial": state["initial"],
              "governance": governance(root)}
    bundle_path, report = paths(root, state)
    if "baseline" in state:
        bundle["baseline"] = state["baseline"]
    if review is not None:
        bundle["decision_review"] = review
    bundle["dossier"] = dossier_report.write_dossier(report, plan, bundle["before"], evaluations, policy, review,
                                                       catalogue.get("excluded", ()))
    write(bundle_path, bundle)
    notes = {key: state.pop(key, []) for key in ("filled_by_gaica", "steps_reordered", "check_order_fixed")}
    state["phase"] = "APPROVAL"
    state["bundle_sha256"] = sha(bundle_path)
    if state.get("layout") == workflow_store.LAYOUT:  # the bundle is the one full copy; the working files point at it
        write(root / DRAFT, sealed_pointer("evaluation", evaluations))
        write(root / PLAN, sealed_pointer("plan", plan))
        captured = read_json(root / EVIDENCE, {})
        if captured.get("receipts"):
            captured["receipts"] = sealed_pointer("evaluation", evaluations)
            write(root / EVIDENCE, captured)
    log_phase(state, "seal")
    write(root / STATE, state)
    keep_restore_point(root, state, "seal")
    filled = notes["filled_by_gaica"]
    return {"phase": "APPROVAL", "plan_card": plan_order.card(plan, filled),
            "show_card": "Show plan_card to the person exactly as written, then run approve (never your own summary).",
            **({"steps_reordered": notes["steps_reordered"]} if notes["steps_reordered"] else {}),
            **({"check_order_fixed": notes["check_order_fixed"]} if notes["check_order_fixed"] else {}),
            "report_pages": 1 + len(bundle["dossier"]["pages"]),
            "candidate_pages": sum(p["kind"] == "candidates" for p in bundle["dossier"]["pages"]),
            "decision_review_counts": review["counts"] if review is not None else {},
            "required_decision_ids": review["required_ids"] if review is not None else [],
            "notice": "Human reviewer must inspect required choices and approve exact decision IDs; never self-approve.",
            "human_decision_fields": human_fields(root, state, plan, review, bundle_path, report)}


def ensure_report(root, state, *, force=False):
    """The report and its pages are a rendering of the contract: rebuild them when missing (or always with force).

    The contract holds the hash of every report byte (bundle["dossier"]), so a rebuilt file is accepted only when it
    renders to exactly those hashes; otherwise the block says so. A report that exists but differs is never overwritten
    here: that stays a tamper block.
    """
    if state.get("layout") != workflow_store.LAYOUT or state.get("phase") in ("DISCOVERY", "PLANNING"):
        return False
    bundle_path, report = paths(root, state)
    if not bundle_path.is_file():
        return False
    bundle = read_json(bundle_path)
    manifest = bundle.get("dossier") or {}
    expected = [report] + [report.parent / page["path"] for page in manifest.get("pages", [])]
    if not force and all(path.is_file() for path in expected):
        return False
    policy = read_json(root / CONFIG / "policy.json")
    args = (bundle["plan"], bundle["before"], bundle["evaluation"], policy, bundle.get("decision_review"),
            bundle["catalogue"].get("excluded", ()))
    if dossier_report.render(*args)[1] != manifest:
        raise ValueError("Stored object report cannot be rebuilt: the sealed contract no longer renders to its recorded hashes; "
                         "use back, amend or restart")
    dossier_report.write_dossier(report, *args)
    return True


def restore_missing_report(root):
    """For the quality gate: rebuild a missing report before it is read (never raises)."""
    try:
        ensure_report(root, load(root))
    except (OSError, ValueError, KeyError, TypeError):
        pass


def human_fields(root, state, plan, review, bundle_path, report, approved_by="HUMAN REVIEWER"):
    return {"status": "approved", "mode": plan["mode"], "architecture": plan["architecture"],
            "scaffold": plan["scaffold"], "approved_by": approved_by,
            "workflow_task_id": state["task"], "workflow_sha256": sha(bundle_path),
            "report_path": report.relative_to(root).as_posix(), "report_sha256": sha(report),
            **autonomy.approval_fields(review)}


def approval_request(root, state):
    """Plain-language prompt text and token arming for the hook; None when nothing awaits approval."""
    if state["phase"] != "APPROVAL":
        return None
    bundle_path, _ = paths(root, state)
    bundle = read_json(bundle_path)
    review = bundle.get("decision_review")
    workflow_approval.arm(root, state["task"], sha(bundle_path))
    return workflow_approval.summary(bundle, review["counts"] if review else {})


def approve(root, state):
    """Write the decision only after the human's native confirmation armed a fresh token."""
    if state["phase"] != "APPROVAL":
        raise ValueError("Nothing awaits approval: the plan must be sealed first (phase APPROVAL)")
    bundle_path, report = paths(root, state)
    if not workflow_approval.consume(root, state["task"], sha(bundle_path)):
        raise ValueError("A human confirmation is required: the native Yes prompt has not been answered "
                         "for this exact plan (or it expired). Run the command again and wait for the human.")
    bundle = read_json(bundle_path)
    fields = human_fields(root, state, bundle["plan"], bundle.get("decision_review"), bundle_path, report,
                          approved_by="Human (native confirmation prompt)")
    if bundle.get("decision_review"):  # the prompt listed the choices; the click acknowledges exactly the required ones
        fields["reviewed_decision_ids"] = list(bundle["decision_review"]["required_ids"])
    fields["approval_reference"] = "native-confirmation " + workflow_approval.now().isoformat()
    write(root / CONFIG / "decision.json", fields)
    log_phase(state, "approve")
    write(root / STATE, state)
    keep_restore_point(root, state, "approved")
    return {"phase": state["phase"], "approved": True, "approved_by": fields["approved_by"],
            "next": "Run: python3 .claude/engineering/workflow.py start " + bundle["plan"]["changes"][0]["id"]
                    + " (the step id is a positional argument, not --name)."}


def recovery_request(root, state, action, step):
    """Validate a mutating recovery, arm its action-bound token and return the plain prompt for the hook."""
    text = workflow_recover.gate_text(root, state, action, step, sys.modules[__name__])
    bundle_path, _ = paths(root, state)
    workflow_approval.arm(root, state["task"], sha(bundle_path), action + (":" + step if step else ""))
    return text


def recover(root, state, action, step, policy=None):
    """reopen/back: validate first, then require the human's click for exactly this action."""
    workflow_recover.gate_text(root, state, action, step, sys.modules[__name__])
    bundle_path, _ = paths(root, state)
    if not workflow_approval.consume(root, state["task"], sha(bundle_path), action + (":" + step if step else "")):
        raise ValueError("A human confirmation is required: the native Yes prompt has not been answered "
                         "for this recovery (or it expired). Run the command again and wait for the human.")
    module = sys.modules[__name__]
    if action == "amend":
        return workflow_recover.amend(root, state, module, inventory(root, policy))
    return (workflow_recover.reopen(root, state, step, module) if action == "reopen"
            else workflow_recover.back(root, state, module, inventory(root, policy)))


def approved_bundle(root, state, decision):
    if state["phase"] in {"DISCOVERY", "PLANNING"}:
        raise ValueError("Complete discovery and seal the plan first")
    bundle_path, report = paths(root, state)
    ensure_report(root, state)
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
    dossier_report.verify(report, bundle.get("dossier"), bundle["evaluation"])
    validate(bundle["catalogue"]["queue"], bundle["evaluation"],
             mode=bundle["mode"], initial=bundle["initial"])
    policy = read_json(root / CONFIG / "policy.json")
    validate_plan(bundle["plan"], policy)
    design_contract.validate(bundle["plan"], bundle["evaluation"])
    design_contract.validate_checks(bundle["plan"], policy)
    autonomy.verify(bundle.get("decision_review"), bundle["plan"], bundle["evaluation"], policy, decision,
                    facet_answers(state), state.get("intent"))
    return bundle


def dossier_snapshot(root):
    """Include actual sealed artifacts in the independent quality snapshot."""
    try:
        state = load(root)
        if state["phase"] in {"DISCOVERY", "PLANNING"}:
            return "NO_SEALED_DOSSIER"
        bundle, report = paths(root, state)
        return digest({"bundle": sha(bundle), "files": dossier_report.actual_hashes(report)})
    except (OSError, ValueError, KeyError, TypeError):
        return "MISSING_OR_INVALID_DOSSIER"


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
    initial = bundle.get("baseline", bundle["initial"])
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
        # Local inventory cannot prove whether an external operation ran.
        # A reserved, uncommitted attempt must never be replayed automatically.
        if (not allow_operation and "operation_intent" in state["active"]
                and not state["active"]["operations"]):
            raise ValueError("Uncertain operation outcome; inspect last_attempt and external effects before replanning")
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
        if state["phase"] in {"DISCOVERY", "PLANNING"}:
            return ("Project files cannot be written until the plan is approved. To decide rows use `workflow.py fill --lines -` "
                    "(send the lines on stdin, no file needed); for a scratch file use a path outside the project, such as /tmp. "
                    "Only the evaluation draft and the plan draft can be edited now.")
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
            if inventory(root, policy) != base_inventory(state) or governance(root) != state["initial_governance"]:
                return "Files or governance changed during discovery; restore or restart before sealing."
            return None
        if state["phase"] == "APPROVAL" and inventory(root, policy) == base_inventory(state):
            bundle_file, report = paths(root, state)
            if sha(bundle_file) != state.get("bundle_sha256"):
                raise ValueError("Sealed bundle changed before approval")
            bundle = read_json(bundle_file)
            if governance(root) != bundle["governance"]:
                raise ValueError("Governance changed while awaiting approval; restart before approval")
            ensure_report(root, state)
            dossier_report.verify(report, bundle.get("dossier"), bundle["evaluation"])
            return None  # human review may legitimately be pending
        bundle = approved_bundle(root, state, decision)
        boundary(root, state, bundle, policy)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def receipt_context(state):
    return {"task": state["task"], "bundle_sha256": state["bundle_sha256"]}


MILESTONE = re.compile(r"GAICA ([A-Z][A-Z0-9_-]*):")


def milestones(state, bundle):
    """GAICA-owned native task milestones derived from canonical state; native task IDs are never stored."""
    phase = state["phase"]
    rows = [{"id": "DISCOVERY", "verified": phase != "DISCOVERY"},
            {"id": "PLANNING", "verified": phase not in {"DISCOVERY", "PLANNING"}},
            {"id": "APPROVAL", "verified": bundle is not None}]
    done = {r["id"] for r in state["completed"]}
    if bundle is not None:
        rows += [{"id": s["id"], "verified": s["id"] in done} for s in bundle["plan"]["changes"]]
    rows.append({"id": "FINAL", "verified": phase == "COMPLETE"})
    return [r | {"subject_prefix": f"GAICA {r['id']}:"} for r in rows]


def milestone_verdict(root, policy, decision, subject):
    """Read-only verdict for closing a native task named "GAICA <milestone>: ...".

    None means the subject is FINAL or not GAICA-owned: the full independent gate applies.
    """
    match = MILESTONE.match(subject) if isinstance(subject, str) else None
    if not match or match.group(1) == "FINAL":
        return None
    ident = match.group(1)
    state = load(root)
    bundle = None
    try:
        bundle = approved_bundle(root, state, decision)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if ident not in {"DISCOVERY", "PLANNING"} and state["phase"] not in {"DISCOVERY", "PLANNING"}:
            return False, f"GAICA {ident} cannot close: sealed approval is not valid ({exc})"
    if bundle is not None:
        try:
            next_step(state, bundle)  # receipt sequence, scope and exit codes
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return False, f"GAICA {ident} cannot close: {exc}"
    verified = {r["id"]: r["verified"] for r in milestones(state, bundle)}
    if ident not in verified:
        return False, f"Unknown GAICA milestone {ident}; use the milestones listed by workflow.py status."
    if not verified[ident]:
        return False, f"GAICA {ident} is not verified yet; keep the task open and run workflow.py status."
    return True, f"GAICA {ident} verified"


def completion_problem(root, policy, decision):
    try:
        state = load(root)
        bundle = approved_bundle(root, state, decision)
        step, current = boundary(root, state, bundle, policy)
        if state["phase"] != "COMPLETE" or step is not None or state.get("final") != digest(current):
            return "Workflow incomplete; run status, execute remaining slices and finish."
        design_contract.verify_collector_files(root, bundle["plan"], policy)
        visual_evidence.validate_receipts(bundle["plan"], state.get("visual_receipts"), current,
                                          commands(policy, "commands"), receipt_context(state))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def run_commands(root, pool, ids, recipes=None):
    results = []
    for identity in ids:
        cmd = pool[identity]
        try:
            row = {"id": identity, **tool_operations.execute(root, cmd, recipes)}
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            row = {"id": identity, "error": str(exc)}
        results.append(row)
        if row.get("exit_code") != 0:
            break
    return results



def verify_planned_cases(plan, step, receipts):
    """Bind sealed testing cases to this slice's fresh per-case runner evidence."""
    cases = plan.get("testing", {}).get("cases", [])
    for receipt in receipts:
        required = {case["test_ref"] for case in cases
                    if case["check_id"] == receipt["id"] and case["contract_id"] in step["contracts"]}
        if required:
            verification_quality.validate_case_evidence(required, receipt)


def final_case_problem(root, decision, results):
    """Final gate: fresh command results must evidence every sealed planned case."""
    try:
        bundle = approved_bundle(root, load(root), decision)
    except (OSError, ValueError, KeyError, TypeError):
        return None  # approval/completion problems are reported by their own gates
    cases = bundle["plan"].get("testing", {}).get("cases", [])
    try:
        for result in results:
            required = {case["test_ref"] for case in cases if case["check_id"] == result["id"]}
            if required and result.get("exit_code") == 0:
                verification_quality.validate_case_evidence(required, result)
    except (ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def check_provisioned(root, state, policy):
    pool = commands(policy, "operations")
    receipts = [r for step in state["completed"] for r in step["operations"]]
    if state.get("active"):
        receipts.extend(state["active"]["operations"])
    for row in receipts:
        tool_operations.check_receipt(root, pool[row["id"]], row)

def execute(root, state, policy, decision, action, step_id):
    bundle = approved_bundle(root, state, decision)
    check_provisioned(root, state, policy)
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
            # Reserve the approved batch durably before any command runs.
            # The existing lock and sealed task own this state; no new
            # orchestration or general external transaction is required.
            active["operation_intent"] = {"ids": ids, "inventory_sha256": digest(current)}
            write(root / STATE, state)
            receipts = run_commands(root, commands(policy, "operations"), ids, commands(policy, "operations"))
        else:
            if [r["id"] for r in active["operations"]] != step.get("operation_ids", []):
                raise ValueError("Run approved operations before verification")
            receipts = run_commands(root, commands(policy, "commands"), step["check_ids"], commands(policy, "operations"))
        active["last_attempt"] = receipts
        active["attempts"] += 1
        write(root / STATE, state)
        approved_bundle(root, state, decision)  # commands must not change sealed pages or governance
        _, after = boundary(root, state, bundle, policy, allow_operation=(action == "apply"))
        if any(r.get("exit_code") != 0 for r in receipts):
            if action == "apply":
                raise ValueError("Uncertain operation outcome; inspect last_attempt and external effects before replanning")
            failed = next(r for r in receipts if r.get("exit_code") != 0)
            tail = str(failed.get("output", failed.get("error", "")))[-600:].strip()
            raise ValueError(f"Command failed: check {failed['id']} exit {failed.get('exit_code')}. Last output:\n{tail}\n"
                             "Rework the files inside this step's paths and verify again within budget")
        if action == "apply":
            for receipt in receipts:
                tool_operations.check_receipt(root, commands(policy, "operations")[receipt["id"]], receipt)
            active["operations"] = receipts
            active["attempts"] = 0
            del active["operation_intent"]
        else:
            if after != current:
                raise ValueError("Verification mutated inventoried files; restore before retry")
            verify_planned_cases(bundle["plan"], step, receipts)
            state["completed"].append({"id": step_id, "inventory": after, "checks": receipts,
                                       "operations": active["operations"]})
            state.update(active=None, phase="VALIDATION" if len(state["completed"]) == len(bundle["plan"]["changes"]) else "READY")
    elif action == "finish":
        if state["phase"] != "VALIDATION" or step:
            raise ValueError("All ordered steps must be verified before finish")
        contract = bundle["plan"].get("design_contract")
        if contract:
            ids = list(dict.fromkeys(identity
                for category in design_contract.CHECK_CATEGORIES
                for identity in contract["verification_checks"][category]))
            design_contract.verify_collector_files(root, bundle["plan"], policy)
            receipts = run_commands(root, commands(policy, "commands"), ids,
                                    commands(policy, "operations"))
            if inventory(root, policy) != current:
                raise ValueError("Final visual checks mutated inventoried files")
            design_contract.verify_collector_files(root, bundle["plan"], policy)
            pool = commands(policy, "commands")
            receipts = [{**row, "inventory_sha256": digest(current),
                         "command_sha256": digest(pool[row["id"]]),
                         "context_sha256": digest(receipt_context(state))} for row in receipts]
            visual_evidence.validate_receipts(bundle["plan"], receipts, current, pool, receipt_context(state))
            state["visual_receipts"] = receipts
        result = quality.assess(root, "check", workflow_final=False)
        if result["status"] != "PASS" or inventory(root, policy) != current:
            raise ValueError("Independent final quality gate failed or files changed: " + result["status"])
        approved_bundle(root, state, decision)
        state.update(phase="COMPLETE", final=digest(current))
    log_phase(state, action, None if action == "finish" else step_id)
    write(root / STATE, state)
    if action == "verify" and state["active"] is None:
        keep_restore_point(root, state, "verified:" + step_id)
    return {"phase": state["phase"], "task": state["task"], "completed": [x["id"] for x in state["completed"]]}


def run_approved(root, policy, decision):
    """Execute the existing approved operations and checks; never generate product code."""
    while True:
        state = load(root)
        bundle = approved_bundle(root, state, decision)
        step, _ = boundary(root, state, bundle, policy)
        if state["phase"] == "COMPLETE":
            return {"phase": "COMPLETE", "completed": [r["id"] for r in state["completed"]]}
        if state["phase"] == "VALIDATION":
            return execute(root, state, policy, decision, "finish", None)
        if not step:
            raise ValueError("No ordered step available")
        if step["method"] == "manual":
            return {"phase": state["phase"], "status": "MANUAL_REQUIRED", "step": step["id"],
                    "next": "Run: python3 .claude/engineering/workflow.py start " + step["id"] + ", implement inside its approved paths, run: python3 .claude/engineering/workflow.py verify " + step["id"] + ", then run: python3 .claude/engineering/workflow.py run"}
        if state["phase"] in {"APPROVAL", "READY"}:
            execute(root, state, policy, decision, "start", step["id"])
            state = load(root)
        if not state["active"]["operations"]:
            execute(root, state, policy, decision, "apply", step["id"])
            state = load(root)
        execute(root, state, policy, decision, "verify", step["id"])


def status(root, state, policy, decision, harness="generic"):
    return _status(root, state, policy, decision, harness)[0]


def status_summary(root, state, policy, decision, harness="generic"):
    """Compact presentation projection derived only from canonical status()."""
    full, bundle = _status(root, state, policy, decision, harness)
    awaiting = state["phase"] == "APPROVAL" and (
        not quality.approved(decision) or decision.get("workflow_task_id") != state["task"])
    total = len(bundle["plan"]["changes"]) if bundle else None
    return workflow_summary.summarize(full, state, total_slices=total, awaiting_approval=awaiting,
                                      installed=_installed(root))


def _installed(root):
    """Version and source commit recorded by the installer; None when unknown (never guessed)."""
    try:
        manifest = json.loads((root / ".hms-state/installer/manifest.json").read_text(encoding="utf-8"))
        version, commit = manifest.get("version"), manifest.get("source_commit")
    except (OSError, ValueError, AttributeError):
        return {"version": None, "commit": None}
    return {"version": version if isinstance(version, str) else None,
            "commit": commit if isinstance(commit, str) and commit != "unknown" else None}


def next_command(nxt, state):
    """The exact shell command for a short `next` such as "start C1" (None when `next` is already a full sentence)."""
    if not isinstance(nxt, str):
        return None
    word = nxt.split(" ", 1)[0]
    if word in {"start", "apply", "verify", "finish"} and len(nxt.split()) <= 2:
        return "python3 .claude/engineering/workflow.py " + nxt
    return None


def _status(root, state, policy, decision, harness):
    bundle = None
    result = {"facets_answered": bool(facet_answers(state)), "complexity": complexity(state), "task": state["task"], "phase": state["phase"], "profiles": state["catalogue"]["profiles"],
              "completed": [r["id"] for r in state["completed"]], "active": state["active"],
              "mode": state.get("mode"), "native_planning": native_planning.decision(state, policy, harness),
              "phase_log": state.get("phase_log", []), "commands": workflow_help.lines(state["phase"]), "read_now": workflow_help.reading(state["phase"]), "speaking": workflow_help.SPEAKING}
    if state["phase"] == "DISCOVERY":
        result["repair_attempts_remaining"] = max(0, 3 - state.get("evaluation_repair_attempts", 0))
        transaction = state.get(RepairJournal.FIELD)
        if isinstance(transaction, dict):
            result["repair_transaction"] = {name: transaction.get(name) for name in
                                            ("key", "stage", "before_sha256", "attempts")}
        snapshot = (root / DRAFT).read_bytes()
        result["draft_sha256"] = hashlib.sha256(snapshot).hexdigest()
        try:
            rows = parse_evaluation(snapshot.decode("utf-8"))
        except EvaluationValidationError as exc:
            result.update(diagnostics=exc.diagnostics, validation_error=str(exc),
                          next="For fenced JSON or a trailing comma, run repair --syntax with the draft SHA; otherwise correct only the reported syntax.")
            if isinstance(transaction, dict) and transaction.get("stage") in RepairJournal.PENDING:
                result["next"] = "Reinvoke the exact original GDC repair request to reconcile pending work; do not start a new repair."
            result["milestones"] = milestones(state, bundle)
            return result, bundle
        # Check each row's full evidence, not merely whether a decision was entered.
        by_id = {}
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and isinstance(row.get("id"), str):
                by_id.setdefault(row["id"], []).append(row)
        decided = set()
        errors = {}
        cache = {}
        queue = effective_catalogue(state["catalogue"], state.get("extensions", []))["queue"]
        for candidate in queue:
            identity = candidate["id"]
            try:
                validate([candidate], by_id.get(identity, []), mode=state.get("mode"),
                         initial=state["initial"], root=root, evidence_cache=cache)
                decided.add(identity)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                errors[identity] = str(exc)
        result["evidence_errors"] = errors
        result["remaining"] = [r for r in queue if r["id"] not in decided]
        result["progress"] = {"total": len(queue), "validated_individually": len(decided), "remaining": len(result["remaining"])}
        result["next"] = ("Reinvoke the exact original GDC repair request to reconcile pending work; do not start a new repair."
                          if isinstance(transaction, dict) and transaction.get("stage") in RepairJournal.PENDING
                          else "Complete candidate decisions, then run plan to validate the matrix.")
        if (state.get("mode_confirmation") or {}).get("mode") != state["mode"]:
            result["mode_confirmation"] = MODE_QUESTION | {"proposed": state["mode"]}
            result["next"] = "Ask the human mode_confirmation.native_question with the native question tool, then run: python3 .claude/engineering/workflow.py confirm-mode greenfield|rework"
        try:
            validate(queue, rows, mode=state.get("mode"),
                     initial=state["initial"], root=root)
        except (ValueError, KeyError, TypeError) as exc:
            result["validation_error"] = str(exc)
            if isinstance(exc, EvaluationValidationError):
                result["diagnostics"] = exc.diagnostics
    elif state["phase"] == "PLANNING":
        result["next"] = "Run: python3 .claude/engineering/workflow.py contract; fill the blank rows of the plan draft (path: query paths); run: python3 .claude/engineering/workflow.py review; then run: python3 .claude/engineering/workflow.py seal"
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
            result["blocked_help"] = workflow_hints.hint(result["blocked"])
            try:
                result["recovery"] = workflow_recover.doctor(root, state, result["blocked"], sys.modules[__name__], workflow_messages)["question"]
            except (OSError, ValueError, KeyError, TypeError):
                pass
    result["milestones"] = milestones(state, bundle)
    if state["phase"] == "APPROVAL":
        try:
            result["plan_card"] = plan_order.card((bundle or read_json(paths(root, state)[0]))["plan"])
            result["show_card"] = "Show plan_card to the person exactly as written before they answer the approval prompt."
        except (OSError, ValueError, KeyError, TypeError):
            pass
    result["dont"] = [r["dont"] for r in workflow_rules.dont(state["phase"])]
    result["next_command"] = next_command(result.get("next"), state)
    return result, bundle


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("action", choices=("init", "status", "plan", "seal", "start", "apply", "verify", "finish", "run", "tools", "add-option", "configure-tools", "autonomy", "review", "contract", "repair", "confirm-mode", "confirm-facets", "fill", "add-test-check", "approve", "query", "restore-points", "metrics", "doctor", "reopen", "back", "amend", "help"))
    parser.add_argument("step", nargs="?")
    parser.add_argument("--profile", action="append", default=[])
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--mode", choices=("auto", "greenfield", "rework"), default="auto",
                        help="Initial evidence mode; existing project artifacts cannot opt into greenfield")
    parser.add_argument("--intent", choices=native_planning.INTENTS, default="unspecified",
                        help="Declared task scope at init, for optional host planning only")
    parser.add_argument("--harness", default=os.environ.get("GAICA_HARNESS", "generic"),
                        help="Actual host surface for native capability hints")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--patch", type=Path)
    parser.add_argument("--idempotent-repair", action="store_true", help="Journal the exact GDC repair intent; never replay uncertain effects")
    parser.add_argument("--repair-key", help="Canonical repair intent digest supplied by GDC")
    parser.add_argument("--syntax", metavar="SHA256", help="Recover unambiguous JSON syntax against this draft hash")
    parser.add_argument("--summary", action="store_true",
                        help="With status: compact presentation-ready JSON derived from the full status")
    parser.add_argument("--facet", action="append", default=[], metavar="NAME=yes|no",
                        help="With confirm-facets: the human's answer for one project facet")
    parser.add_argument("--lines", type=Path, help="With fill: file, or - for stdin (preferred: no file inside the project), one decision per line: ref|DECISION|BASIS|source|reason")
    parser.add_argument("--text", action="store_true",
                        help="With status --summary: print the plain-language message as text, for any harness")
    parser.add_argument("--group", default="tools")
    parser.add_argument("--name")
    parser.add_argument("--reference")
    return parser


def main():
    import workflow_metrics  # local: keeps the line numbers the explorer contracts pin
    args = build_parser().parse_args()
    if args.action in {"start", "apply", "verify"} and args.step is None and args.name:
        args.step = args.name  # agents often write `start --name C1`; both spellings mean the same step
    root = args.root.resolve()
    try:
        if args.text and not (args.summary and args.action == "status"):
            raise ValueError("--text applies only to status --summary")
        if args.summary and args.action != "status":
            raise ValueError("--summary applies only to status")
        if args.idempotent_repair != (args.repair_key is not None) or (args.idempotent_repair and args.action != "repair"):
            raise ValueError("Idempotent repair requires its canonical key and repair action")
        if args.action == "help":
            print(json.dumps(workflow_reference.lookup(args.step), indent=2, ensure_ascii=True))
            return 0
        policy = read_json(root / CONFIG / "policy.json")
        decision = read_json(root / CONFIG / "decision.json", {})
        if args.action == "contract":
            state = load(root)
            contract = planning_contract(state, policy) if state["phase"] == "PLANNING" else evaluation_contract(state["mode"])
            result = {"contract": contract, "sha256": digest(contract)}
        elif args.action == "query":
            result = query(root, load(root), args.step, args.name)
        elif args.action == "metrics":
            result = workflow_metrics.report(root, load(root))
        elif args.action == "autonomy":
            result = autonomy.configuration(policy) or {"mode": "legacy", "final_sealed_approval_required": True}
        elif args.action == "restore-points":
            result = {"points": workflow_recover.listing(root, load(root))}
        elif args.action == "doctor":
            state = load(root)
            result = workflow_recover.doctor(root, state, status(root, state, policy, decision, args.harness).get("blocked"), sys.modules[__name__], workflow_messages)
        elif args.action == "tools":
            result = {"operations": {identity: tool_operations.preview(row)
                                     for identity, row in commands(policy, "operations").items()}}
        elif args.action == "status":
            result = (status_summary if args.summary else status)(root, load(root), policy, decision, args.harness)
        else:
            intent = repair_request(root, args.patch, args.syntax) if args.idempotent_repair else None
            key = repair_key(intent) if intent is not None else None
            if key != args.repair_key:
                raise ValueError("Repair intent changed before dispatch; refresh request")
            with locked(root, recovery_key=key):
                if args.action == "init":
                    result = init(root, policy, args.profile, args.restart, args.mode, args.intent, args.harness)
                elif args.action == "run":
                    result = run_approved(root, policy, decision)
                elif args.action == "repair":
                    result = repair_evaluation(root, load(root), policy, args.patch, args.syntax, intent=intent, key=key)
                elif args.action == "review":
                    result = review_preview(root, load(root), policy, args.plan or root / PLAN, args.harness)
                elif args.action == "confirm-mode":
                    result = confirm_mode(root, load(root), args.step)
                elif args.action == "fill":
                    if args.lines is None:
                        raise ValueError("fill needs --lines FILE")
                    source = sys.stdin.read() if str(args.lines) == "-" else args.lines.read_text(encoding="utf-8")
                    result = fill_lines(root, load(root), source)
                elif args.action == "confirm-facets":
                    result = confirm_facets(root, load(root), args.facet)
                elif args.action == "approve":
                    result = approve(root, load(root))
                elif args.action in {"reopen", "back", "amend"}:
                    result = recover(root, load(root), args.action, args.step, policy)
                elif args.action == "add-test-check":
                    result = add_test_check(root, load(root), policy, args.name)
                elif args.action == "configure-tools":
                    result = configure_tools(root, load(root), policy)
                elif args.action == "add-option":
                    result = add_option(root, load(root), args.group, args.name, args.reference)
                else:
                    state = load(root)
                    result = (plan_phase(root, state, policy, args.harness) if args.action == "plan"
                              else seal(root, state, policy, args.plan or root / PLAN) if args.action == "seal"
                              else execute(root, state, policy, decision, args.action, args.step))
        workflow_metrics.record(root, args.action, True)
        if args.text:
            print(workflow_messages.as_text(result["message"]))
        else:
            print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        # A bare KeyError/AttributeError means malformed state, not a user-facing validation message.
        reason = (f"Corrupt workflow state or unexpected structure ({type(exc).__name__}: {exc}); "
                  "inspect .hms-state/workflow/state.json or restart") if isinstance(exc, (KeyError, AttributeError)) else str(exc)
        error = {"phase": "BLOCKED", "reason": reason, **workflow_hints.hint(reason)}
        workflow_metrics.record(root, getattr(args, "action", "?"), False, reason)
        if isinstance(exc, EvaluationValidationError):
            error["diagnostics"] = exc.diagnostics
        print(json.dumps(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
