"""Deterministic decision ownership and explicit human-review ledger.

Delegation concerns design choices, never permission to execute commands.
The sealed workflow still requires independently recorded human approval.
"""
from collections import Counter
import hashlib
import json

MODES = ("automatic", "critical", "all")
HARD = {
    "execution_definition": "Exact executable commands/checks must be human-reviewed.",
    "external_install": "New provisioning or external skill installation needs human review.",
    "high_risk": "High-risk changes must be reviewed.",
    "migration": "Migration changes require explicit review.",
    "sensitive_impact": "Declared security, data, cost or other sensitive effects require review.",
    "unknown_impact": "Missing or uncertain impact classification requires review.",
    "security_candidate": "Selected security and oversight mechanisms must be reviewed.",
}
CRITICAL = {
    "architecture", "scaffold", "scope", "constraints", "unknowns", "contract",
    "medium_risk", "critical_candidate", "tool_selection", "persistence",
}
ROUTINE = {"candidate", "pattern", "skill_choice", "low_risk", "target", "research"}
CATEGORIES = set(HARD) | CRITICAL | ROUTINE
IMPACTS = {
    "security", "privacy", "credentials", "data_loss", "breaking_contract",
    "production", "external_publish", "cost", "compliance", "unknown",
}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def configuration(policy):
    """Missing config preserves the existing strict human-approval workflow."""
    if "autonomy" not in policy:
        return None
    raw = policy["autonomy"]
    if not isinstance(raw, dict) or set(raw) - {"mode", "overrides"}:
        raise ValueError("Invalid autonomy configuration; use mode and overrides")
    mode = raw.get("mode")
    overrides = raw.get("overrides", {})
    if mode not in MODES or not isinstance(overrides, dict):
        raise ValueError("Select autonomy mode automatic, critical or all")
    if set(overrides) - CATEGORIES or any(v not in ("ask", "delegate") for v in overrides.values()):
        raise ValueError("Unknown autonomy category or disposition")
    if any(overrides.get(k) == "delegate" for k in HARD):
        raise ValueError("Non-delegable autonomy categories cannot be delegated")
    effective = {k: ("ask" if k in HARD or mode == "all" or
                     (mode == "critical" and k in CRITICAL) else "delegate")
                 for k in sorted(CATEGORIES)}
    effective.update(overrides)
    return {"mode": mode, "overrides": overrides, "effective": effective,
            "non_delegable": HARD, "final_sealed_approval_required": True}


def change_category(step):
    impacts = step.get("impacts")
    if impacts is None:
        return "unknown_impact"
    if not isinstance(impacts, list) or any(not isinstance(x, str) or x not in IMPACTS for x in impacts):
        raise ValueError(f"{step['id']}: invalid impact tags; choose from {', '.join(sorted(IMPACTS))}")
    if len(set(impacts)) != len(impacts):
        raise ValueError(f"{step['id']}: duplicate impact tags")
    if step["method"] == "provision":
        return "external_install"
    if step["method"] == "migration":
        return "migration"
    if impacts:
        return "unknown_impact" if "unknown" in impacts else "sensitive_impact"
    return step["risk"] + "_risk"


def candidate_category(row):
    if row["decision"] not in {"APPLY", "EVALUATE"}:
        return "candidate"
    group = row["group"]
    if group == "agent/security":
        return "security_candidate"
    if group in {"architecture", "data_contracts", "agent/peer_protocols", "agent/tools_protocols"} or group.endswith("/scaffolds"):
        return "critical_candidate"
    if row["automation"]["decision"] == "PERSIST":
        return "persistence"
    return "candidate"


def build(plan, evaluations, policy):
    config = configuration(policy)
    if config is None:
        return None
    rows = []

    def add(identity, category, label, choice, evidence):
        owner = "HUMAN_REVIEW" if config["effective"][category] == "ask" else "AGENT_DELEGATED"
        rows.append({"id": identity, "category": category, "owner": owner, "label": label,
                     "choice": choice, "evidence": evidence})

    for row in evaluations:
        add("candidate:" + row["id"], candidate_category(row), row["candidate"],
            row["decision"], {"group": row["group"], "source": row["source"],
                              "reason": row["reason"], "argument": row["argument"],
                              "automation": row["automation"]["decision"]})
    for key, category in (("architecture", "architecture"), ("scaffold", "scaffold"),
                          ("goal", "scope"), ("constraints", "constraints"), ("unknowns", "unknowns")):
        add("plan:" + key, category, key.capitalize(), plan[key], {"source": "sealed structured plan"})
    for field, category in (("options", "architecture"), ("patterns", "pattern"),
                            ("tools", "tool_selection"), ("contracts", "contract"),
                            ("targets", "target"), ("agent_research", "research"), ("superpowers", "research")):
        for index, row in enumerate(plan.get(field, []), 1):
            add(f"{field}:{index}", category, row.get("name", row.get("id", row.get("skill", field))),
                row.get("decision", row.get("expected", row.get("target", row.get("status", "review")))), row)
    for index, row in enumerate(plan["skill_discovery"]["candidates"], 1):
        category = "external_install" if row["decision"] == "recommend install" else "skill_choice"
        add(f"skill:{index}", category, row["name"], row["decision"], row)
    for step in plan["changes"]:
        add("slice:" + step["id"], change_category(step), step["title"], step["method"],
            {"risk": step["risk"], "impacts": step.get("impacts", ["unknown"]),
             "paths": step["paths"], "reason": step["reason"], "rollback": step["rollback"]})
    for field in ("operations", "commands"):
        for row in policy.get(field, []):
            category = "external_install" if row.get("kind") in {"pip-install", "npm-install", "https-download"} else "execution_definition"
            add(f"{field}:{row['id']}", category, row["id"], row.get("kind", "command"), row)
    required = [row["id"] for row in rows if row["owner"] == "HUMAN_REVIEW"]
    return {"config": config, "decisions": rows, "required_ids": required,
            "counts": dict(Counter(row["owner"] for row in rows))}


def approval_fields(review):
    if review is None:
        return {}
    return {"decision_review_sha256": fingerprint(review),
            "reviewed_decision_ids": []}


def verify(review, plan, evaluations, policy, decision):
    expected = build(plan, evaluations, policy)
    if review != expected:
        raise ValueError("Decision ownership ledger changed; reseal the full workflow")
    if review is None:
        return
    if decision.get("approved_by") == "HUMAN REVIEWER":
        raise ValueError("Replace the reviewer placeholder with the actual independent reviewer")
    if decision.get("decision_review_sha256") != fingerprint(review):
        raise ValueError("Human decision review hash missing or stale")
    actual = decision.get("reviewed_decision_ids")
    if not isinstance(actual, list) or any(not isinstance(x, str) for x in actual):
        raise ValueError("Human acknowledgement of required decision IDs is missing")
    if len(actual) != len(set(actual)) or set(actual) != set(review["required_ids"]):
        raise ValueError("Exactly the required human decision IDs must be acknowledged")
