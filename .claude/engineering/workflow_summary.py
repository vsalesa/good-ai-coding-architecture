"""Compact, presentation-ready projection of the canonical workflow status.

Pure function over the existing ``workflow.status()`` result and controller
state. It owns no state, runs no validation and never estimates progress: every
value is copied or counted from canonical data, and unknown values stay null.
"""

import workflow_messages

VERSION = 1
PHASE_ORDER = ("DISCOVERY", "PLANNING", "APPROVAL", "EXECUTION", "VALIDATION", "COMPLETE")
PHASE_LABELS = {"DISCOVERY": "Discovery", "PLANNING": "Planning", "APPROVAL": "Human approval",
                "EXECUTION": "Execution", "VALIDATION": "Final validation", "COMPLETE": "Complete"}
# READY and EXECUTING are both the execution stage of the ordered slices.
STAGE = {"READY": "EXECUTION", "EXECUTING": "EXECUTION"}


def _count(done, total):
    return {"completed": done, "total": total,
            "display": f"{done}/{total}" if total is not None else f"{done}/?"}


def summarize(full, state, *, total_slices=None, awaiting_approval=False, installed=None):
    """Derive the compact summary; ``full`` is the unmodified status() output."""
    phase = full["phase"]
    stage = STAGE.get(phase, phase)
    current = PHASE_ORDER.index(stage)
    phases = [{"id": name, "label": PHASE_LABELS[name],
               "state": ("done" if index < current or stage == "COMPLETE"
                         else "current" if index == current else "pending")}
              for index, name in enumerate(PHASE_ORDER)]

    counts = {"candidates": None, "slices": None}
    blocker = full.get("blocked")
    if phase == "DISCOVERY":
        progress = full.get("progress")
        if progress is None:  # the draft could not be parsed at all
            blocker = full.get("validation_error")
        else:
            counts["candidates"] = _count(progress["validated_individually"], progress["total"])
            counts["candidates"]["with_errors"] = len(full.get("evidence_errors", {}))
    elif stage in {"EXECUTION", "VALIDATION", "COMPLETE"} or total_slices is not None:
        counts["slices"] = _count(len(state["completed"]), total_slices)

    status = ("COMPLETE" if phase == "COMPLETE"
              else "AWAITING_APPROVAL" if awaiting_approval
              else "BLOCKED" if blocker else "IN_PROGRESS")
    next_action = full.get("next")
    if status == "AWAITING_APPROVAL":
        blocker, next_action = None, "Waiting for the human: run workflow.py approve; the native Yes prompt shows the plan and approves it with one click."

    active = (state.get("active") or {}).get("id")
    rows = [{"id": "phase", "label": "Phase", "value": PHASE_LABELS[stage]},
            {"id": "status", "label": "Status", "value": status}]
    for key, label in (("candidates", "Candidates validated"), ("slices", "Slices verified")):
        if counts[key] is not None:
            rows.append({"id": key, "label": label, "value": counts[key]["display"]})
    if active:
        rows.append({"id": "active", "label": "Active slice", "value": active})
    if blocker:
        rows.append({"id": "blocker", "label": "Blocker", "value": blocker})
    if next_action:
        rows.append({"id": "next", "label": "Next", "value": next_action})

    installed = installed or {"version": None, "commit": None}
    if installed["version"]:
        rows.append({"id": "installed", "label": "GAICA", "value": installed["version"]
                     + (f" ({installed['commit'][:7]})" if installed["commit"] else " (commit unknown)")})
    message = workflow_messages.render(full=full, stage=stage, status=status, blocker=blocker, counts=counts,
                                       active=active, awaiting_approval=awaiting_approval, total_slices=total_slices)
    size = full.get("complexity")
    if size:
        rows.append({"id": "size", "label": "Task size", "value": size["tier"]})
    return {"summary_version": VERSION, "installed": installed, "complexity": size, "message": message, "task": full["task"], "phase": phase, "stage": stage,
            "status": status, "phases": phases, "counts": counts, "active_slice": active,
            "completed_slices": list(full.get("completed", [])), "blocker": blocker,
            "next": next_action, "rows": rows}
