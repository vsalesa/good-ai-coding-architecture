"""Recovery: restore points at milestones, one-step back, reopen a verified slice, and a plain-language doctor.

Restore points hold only the workflow's own control files (state, draft, plan, evidence, review, backlog and the
sealed task folder), never the person's project files and never decision.json: recovery changes what the controller
believes is done, not what the human approved. Each mutation is a human click (hook) and is recorded in the state.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

RESTORE = Path(".hms-state/restore")
MAX_POINTS = 30
MAX_RECOVERIES = 5


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _control_files(root, state, workflow):
    names = [workflow.STATE, workflow.DRAFT, workflow.PLAN, workflow.EVIDENCE, workflow.REVIEW, workflow.BACKLOG]
    task_dir = root / workflow.WORK / "tasks" / state["task"]
    found = [Path(n) for n in names if (root / n).is_file()]
    if task_dir.is_dir():
        found += sorted(p.relative_to(root) for p in task_dir.rglob("*") if p.is_file() and not p.is_symlink())
    return found


def _folder(root, task):
    return root / RESTORE / task


def points(root, state):
    folder = _folder(root, state["task"])
    result = []
    if folder.is_dir():
        for meta in sorted(folder.glob("*/meta.json")):
            try:
                result.append({**json.loads(meta.read_text(encoding="utf-8")), "dir": meta.parent.name})
            except (OSError, ValueError):
                continue
    return result


# The person's project files are kept as git commits under refs/gaica/<task>/..., built with a private index so the
# person's branch, staged changes and history are never touched. Control folders are handled by the copies above.
EXCLUDE = (".hms-state", ".claude")


def _git(root, *args, index=None, check=True):
    import subprocess
    env = {**os.environ, "GIT_AUTHOR_NAME": "GAICA", "GIT_AUTHOR_EMAIL": "gaica@localhost",
           "GIT_COMMITTER_NAME": "GAICA", "GIT_COMMITTER_EMAIL": "gaica@localhost"}
    if index:
        env["GIT_INDEX_FILE"] = str(index)
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=env)
    if check and done.returncode:
        raise ValueError("git: " + (done.stderr or done.stdout).strip()[:200])
    return done.stdout.strip()


def has_git(root):
    try:
        return _git(root, "rev-parse", "--is-inside-work-tree", check=False) == "true"
    except OSError:
        return False


def ensure_git(root):
    """Rollback of the person's files needs git: start a repository when there is none (history is never touched)."""
    if has_git(root):
        return "present"
    try:
        _git(root, "init", "-q")
        return "initialised"
    except (ValueError, OSError):
        return "unavailable"


def snapshot_tree(root):
    """Tree id of the project files as they are now (ignored files excluded), without touching the real index."""
    fd, index = tempfile.mkstemp(prefix="gaica-index-")
    os.close(fd)
    os.unlink(index)
    try:
        _git(root, "add", "-A", "--ignore-errors", index=index, check=False)
        _git(root, "rm", "-r", "--cached", "-q", "--ignore-unmatch", "--", *EXCLUDE, index=index)
        return _git(root, "write-tree", index=index)
    finally:
        if os.path.exists(index):
            os.unlink(index)


def snapshot_commit(root, task, name):
    tree = snapshot_tree(root)
    commit = _git(root, "commit-tree", tree, "-m", f"GAICA restore point {task} {name}")
    _git(root, "update-ref", f"refs/gaica/{task}/{name}", commit)
    return commit


def restore_files(root, commit):
    """Make the project files equal to the snapshot: rewrite changed ones and delete those created since."""
    wanted = set(_git(root, "ls-tree", "-r", "--name-only", commit).split("\n")) - {""}
    current = set(_git(root, "ls-tree", "-r", "--name-only", snapshot_tree(root)).split("\n")) - {""}
    for rel in sorted(current - wanted):
        try:
            (root / rel).unlink()
        except FileNotFoundError:
            pass
    fd, index = tempfile.mkstemp(prefix="gaica-index-")
    os.close(fd)
    os.unlink(index)
    try:
        _git(root, "read-tree", commit, index=index)
        _git(root, "checkout-index", "-a", "-f", index=index)
    finally:
        if os.path.exists(index):
            os.unlink(index)
    return sorted(current - wanted), len(wanted)


def checkpoint(root, state, label, workflow):
    folder = _folder(root, state["task"])
    number = max([int(p["dir"].split("-", 1)[0]) for p in points(root, state)] + [0]) + 1
    target = folder / f"{number:03d}-{label.replace(':', '_')}"
    files = {}
    for rel in _control_files(root, state, workflow):
        dst = target / "files" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, dst)
        files[rel.as_posix()] = _sha(dst)
    meta = {"label": label, "utc": datetime.now(timezone.utc).isoformat(), "phase": state["phase"],
            "completed": [r["id"] for r in state["completed"]], "bundle_sha256": state.get("bundle_sha256"),
            "files": files}
    if has_git(root):
        try:
            meta["git"] = snapshot_commit(root, state["task"], target.name)
        except (ValueError, OSError) as exc:
            meta["git"] = None  # no commit identity/permission: control files are still restorable
            meta["git_error"] = str(exc)
    (target / "meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
    for old in points(root, state)[:-MAX_POINTS]:
        shutil.rmtree(folder / old["dir"], ignore_errors=True)
    return meta


def listing(root, state):
    return [{k: p.get(k) for k in ("label", "utc", "phase", "completed", "bundle_sha256")} | {"project_files": bool(p.get("git"))}
            for p in points(root, state)]


def _atomic_copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dst.parent)
    os.close(fd)
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


def _record(state, kind, **details):
    state.setdefault("recoveries", []).append({"action": kind, "utc": datetime.now(timezone.utc).isoformat(), **details})


def _limit(state):
    if len(state.get("recoveries", [])) >= MAX_RECOVERIES:
        raise ValueError(f"Recovery limit ({MAX_RECOVERIES}) reached for this task; restart with the human's confirmation")


def previous_point(root, state):
    """The milestone a rollback returns to: the last one when work has moved on since it, else the one before it."""
    found = points(root, state)
    if state["phase"] == "COMPLETE":
        raise ValueError("The task is complete; start a new task instead")
    if not found:
        raise ValueError("No restore point exists yet; the only way back is to start over (init --restart, which the human confirms)")
    last = found[-1]
    unchanged = (last["phase"] == state["phase"] and last["completed"] == [r["id"] for r in state["completed"]]
                 and last.get("bundle_sha256") == state.get("bundle_sha256") and not state.get("active"))
    if not unchanged:
        return last
    if len(found) < 2:
        raise ValueError("This is the first milestone, so there is nothing older to go back to; "
                         "only a restart (init --restart, which the human confirms) goes further")
    return found[-2]


def back(root, state, workflow, current=None):
    _limit(state)
    target = previous_point(root, state)
    folder = _folder(root, state["task"])
    base = folder / target["dir"] / "files"
    for rel, digest in target["files"].items():
        if not (base / rel).is_file() or _sha(base / rel) != digest:
            raise ValueError(f"Restore point {target['label']} is damaged ({rel}); use reopen, amend or restart")
    previous = json.loads((base / workflow.STATE).read_text(encoding="utf-8"))
    for rel in target["files"]:
        _atomic_copy(base / rel, root / rel)
    for newer in points(root, state):
        if newer["dir"] > target["dir"]:
            shutil.rmtree(folder / newer["dir"], ignore_errors=True)
    state = {**previous, "recoveries": list(state.get("recoveries", []))}
    restored_files = None
    if target.get("git") and has_git(root):
        restored_files = restore_files(root, target["git"])  # project files go back too, exactly as they were
    elif current is not None and current != workflow.base_inventory(state):
        state["baseline"] = current  # files written since stay on disk; they are the new starting point
    _record(state, "back", to=target["label"])
    workflow.log_phase(state, "back")
    workflow.write(root / workflow.STATE, state)
    result = {"phase": state["phase"], "restored": target["label"], "completed": [r["id"] for r in state["completed"]],
              "project_files": "restored from the snapshot" if restored_files is not None else "left as they are (no git snapshot)"}
    if restored_files:
        result["removed_files"] = restored_files[0]
    return result


def reopen(root, state, slice_id, workflow):
    done = [r["id"] for r in state["completed"]]
    if slice_id not in done:
        raise ValueError(f"{slice_id} has not been verified (verified: {', '.join(done) or 'none'}), so there is nothing to reopen")
    if state["phase"] == "COMPLETE":
        raise ValueError("The task is complete; start a new task instead")
    _limit(state)
    keep = state["completed"][:done.index(slice_id)]
    dropped = done[done.index(slice_id):]
    # The slice becomes the active one again: its files may be corrected inside its approved paths and its
    # operation receipts stay (they were checked when first applied), so nothing is run twice.
    first = state["completed"][len(keep)]
    state.update(completed=keep, active={"id": slice_id, "attempts": 0, "operations": first["operations"]}, phase="EXECUTING")
    for stale in ("final", "visual_receipts"):
        state.pop(stale, None)
    _record(state, "reopen", slice=slice_id, dropped=dropped)
    workflow.log_phase(state, "reopen", slice_id)
    workflow.write(root / workflow.STATE, state)
    return {"phase": state["phase"], "completed": [r["id"] for r in keep], "reopened": dropped,
            "next": f"Fix the files inside the approved scope of {slice_id}, then verify {slice_id} and the later steps again in order."}


def _amendable(state):
    if state["phase"] not in {"APPROVAL", "READY", "EXECUTING"}:
        raise ValueError("The plan can only be amended after it was sealed and before the task is complete")
    if state["completed"]:
        raise ValueError("Some steps are already verified: use reopen for the step to fix, not amend")
    _limit(state)


def amend(root, state, workflow, current):
    """Back from a sealed plan with nothing verified to editing the plan; the old approval no longer applies."""
    _amendable(state)
    bundle_path, _ = workflow.paths(root, state)
    bundle = workflow.read_json(bundle_path)
    plan_path = root / workflow.PLAN
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(bundle["plan"], indent=2, sort_keys=True), encoding="utf-8")
    state["baseline"] = current
    for stale in ("bundle_sha256", "final", "visual_receipts", "filled_by_gaica", "steps_reordered", "check_order_fixed"):
        state.pop(stale, None)
    state.update(phase="PLANNING", active=None)
    _record(state, "amend")
    workflow.log_phase(state, "amend")
    workflow.write(root / workflow.STATE, state)
    return {"phase": "PLANNING", "plan_file": str(workflow.PLAN),
            "next": "Edit the plan file (it holds the previous plan), run seal again, and ask the human to approve it again."}


def gate_text(root, state, action, step, workflow):
    """Validate a mutating recovery and return the plain-language prompt for the human (raises when impossible)."""
    if action == "amend":
        _amendable(state)
        return ("Change the plan? The plan you approved is cancelled and its steps are rewritten, then you will be asked to approve "
                "the new plan. Files already written stay as they are. Press Yes only if you want that.")
    if action == "reopen":
        done = [r["id"] for r in state["completed"]]
        if step not in done:
            raise ValueError(f"{step} has not been verified (verified: {', '.join(done) or 'none'}), so there is nothing to reopen")
        dropped = ", ".join(done[done.index(step):])
        return (f"Reopen step {step}? The verified result of {dropped} is forgotten and they must be verified again in order. "
                "The approved plan and your approval stay as they are, and no project file is touched. Press Yes only if you want that.")
    target = previous_point(root, state)
    return (f"Go back one step to the milestone '{target['label']}'? Newer progress is forgotten and the work continues from there. "
            "The approved plan stays." + (" Your project files return to how they were then; files created since are removed."
            if target.get("git") else " Your project files stay as they are.") + " Press Yes only if you want that.")


# Every persistent way the controller can refuse to go on, by the wording of its reason. tests/test_workflow.py reads the
# source of approved_bundle/next_step/boundary/runtime_problem and fails when a reason there is not classified here.
BLOCKS = (
    ("unapproved", r"require human approval|Approval does not match|Complete discovery and seal"),
    ("governance", r"policy/engine/catalog changed|Governance changed|governance changed|Catalog/profile detection changed|Configure human-reviewed|Non-policy governance changed|Tool definitions cannot change|Only operations/checks"),
    ("sealed-mismatch", r"mode mismatch|Evidence mode missing|Sealed bundle changed|Sealed evidence"),
    ("sequence", r"Invalid execution sequence|Active step does not match|Missing or failed execution receipt|Receipt contains"),
    ("uncertain-operation", r"Uncertain operation outcome"),
    ("unverified-effects", r"Restore unverified side effects"),
    ("out-of-scope", r"Out-of-scope or unapproved changes"),
    ("discovery-drift", r"Files or governance changed during discovery|Files changed before approval|Project files changed"),
)


def classify(blocked):
    import re
    for name, pattern in BLOCKS:
        if re.search(pattern, blocked or ""):
            return name
    return "other"  # still covered: amend/back/restart below are offered for every block


def doctor(root, state, blocked, workflow, messages):
    """Plain-language diagnosis plus at least one safe way forward for any blocked state, whatever the cause."""
    found = points(root, state)
    done = [r["id"] for r in state["completed"]]
    kind = classify(blocked) if blocked else None
    actions = []
    files = []
    if kind == "out-of-scope":
        files = [n.strip() for n in blocked.split(":", 1)[1].split(",") if n.strip()]
    bundle = None
    try:
        bundle_path, _ = workflow.paths(root, state)
        bundle = workflow.read_json(bundle_path) if bundle_path.is_file() else None
    except (OSError, ValueError, KeyError, TypeError):
        bundle = None
    if kind == "unapproved" and state["phase"] == "APPROVAL":
        actions.append({"action": "approve", "command": "workflow.py approve",
                        "label": "Ask the person to approve the sealed plan (one Yes click)", "recommended": False})
    if files and bundle:
        for change in bundle["plan"]["changes"]:
            if change["id"] in done and any(workflow.covers(name, change.get("paths", [])) for name in files):
                actions.append({"action": "reopen", "slice": change["id"], "command": f"workflow.py reopen {change['id']}",
                                "label": f"Reopen step {change['id']} so its corrected files can be verified again",
                                "recommended": False})
                break
    if files:
        actions.append({"action": "manual", "command": "undo the listed changes yourself, then run workflow.py status",
                        "label": "Undo the changes in " + ", ".join(files), "recommended": False})
    if kind == "uncertain-operation":
        actions.append({"action": "manual", "command": "inspect the external effects, then run workflow.py status",
                        "label": "Check by hand whether the interrupted operation took effect", "recommended": False})
    if kind == "unverified-effects":
        actions.append({"action": "manual", "command": "undo the files changed before the operation, then run workflow.py status",
                        "label": "Undo the unverified file changes so the approved operation can run", "recommended": False})
    if kind in {"governance", "discovery-drift"}:
        actions.append({"action": "manual", "command": "put the changed policy/catalog/project files back, then run workflow.py status",
                        "label": "Put back the files that changed behind the controller's back", "recommended": False})
    try:
        _amendable(state)
        actions.append({"action": "amend", "command": "workflow.py amend",
                        "label": "Correct the plan (nothing is verified yet; the old approval is cancelled)", "recommended": False})
    except ValueError:
        pass
    try:
        target = previous_point(root, state)
        actions.append({"action": "back", "command": "workflow.py back", "label": f"Go back to '{target['label']}'", "recommended": False})
    except ValueError:
        pass
    actions.append({"action": "restart", "command": "workflow.py init --restart (the human must confirm)",
                    "label": "Start the task again (the approved plan and progress are discarded)", "recommended": False})
    failing = bool((state.get("active") or {}).get("attempts"))
    if blocked or failing:  # a healthy task gets the list but no push to change anything
        actions[0]["recommended"] = True
    text = messages.render(full={}, stage="EXECUTION", status="BLOCKED" if blocked else "IN_PROGRESS", blocker=blocked,
                           counts={}, active=None, awaiting_approval=False, total_slices=None)
    asked = [a for a in actions if a["action"] != "manual"] or actions
    question = {"title": "GAICA is stuck" if blocked else "Go back?",
                "question": ("GAICA cannot continue as things are. Which way forward do you want?" if blocked else
                             "Nothing is blocked. These are the ways to go back if you want one."),
                "options": [{"label": a["label"], "command": a["command"], "recommended": a["recommended"]} for a in asked],
                "how_to_ask": "Show this to the person with the native question tool exactly as written, then run the command of the "
                              "option they pick (rollback and amend ask for their Yes themselves). Never pick for them."}
    return {"blocked": bool(blocked), "kind": kind, "message": text, "question": question, "actions": actions, "restore_points": len(found),
            "recoveries_used": len(state.get("recoveries", []))}
