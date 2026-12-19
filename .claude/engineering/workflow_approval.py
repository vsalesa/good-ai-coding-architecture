"""One-click human approval: the hook asks the native prompt, then `approve` writes the decision.

The click is evidence only if the hook armed a single-use, short-lived token bound to the task and the
exact sealed bundle. The agent cannot create the token (it lives under .hms-state/, written by the hook
process) and `approve` refuses without it. Limit: the hook cannot tell an agent from a person typing in
the same shell tool, and it does not see commands hidden inside scripts; hook gating is not cryptographic.
"""
from datetime import datetime, timedelta, timezone
import json
import secrets

TOKEN = ".hms-state/workflow/approval-token.json"
TTL = timedelta(minutes=5)  # long enough to read the plan; short to limit a denied-then-reused click
PROMPTING_MODES = {"default", "plan", "acceptEdits"}  # modes in which an "ask" really reaches a person


def now():
    return datetime.now(timezone.utc)


def arm(root, task, bundle_sha, action="approve"):
    path = root / TOKEN
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"task": task, "action": action, "workflow_sha256": bundle_sha, "nonce": secrets.token_hex(8),
                                "expires_utc": (now() + TTL).isoformat()}), encoding="utf-8")


def consume(root, task, bundle_sha, action="approve"):
    """Return True once for a fresh token bound to this task and bundle; always removes the token."""
    path = root / TOKEN
    try:
        token = json.loads(path.read_text(encoding="utf-8"))
        path.unlink()
        return (token["task"] == task and token.get("action", "approve") == action and token["workflow_sha256"] == bundle_sha
                and now() < datetime.fromisoformat(token["expires_utc"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def summary(bundle, review_counts):
    plan = bundle["plan"]
    changes = plan.get("changes", [])
    files = sorted({p for c in changes for p in c.get("paths", [])})
    cases = len(plan.get("testing", {}).get("cases", []))
    lines = [f"Approve the sealed plan? {plan['architecture']}",
             f"Steps: {len(changes)}. Files it may touch: {', '.join(files[:8])}{' ...' if len(files) > 8 else ''}.",
             f"Test cases planned: {cases}."]
    if review_counts:
        mine, yours = review_counts.get("AGENT_DELEGATED", 0), review_counts.get("HUMAN_REVIEW", 0)
        lines.append(f"Of the choices in this plan, you already reviewed {yours} and the assistant made {mine} low-risk ones on its own.")
    lines.append("Press Yes only if you reviewed the plan. If anything differs, work stops and you are asked again.")
    return " ".join(lines)
