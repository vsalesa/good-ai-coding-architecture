"""Deterministic decision ownership and explicit human-review ledger.

Delegation concerns design choices, never permission to execute commands.
The sealed workflow still requires independently recorded human approval.
"""
from collections import Counter
import hashlib
import json

MODES = ("automatic", "critical", "all")
ADAPTIVE = "adaptive"  # automatic for a project the human declared small, critical otherwise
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


def configuration(policy, facets=None, intent=None):
    """Missing config preserves the existing strict human-approval workflow.

    ``adaptive`` resolves to ``automatic`` only when the human answered every project facet "no"
    (see workflow_complexity: small intent, no facet applies); anything else, including no answers, stays ``critical``.
    """
    if "autonomy" not in policy:
        return None
    raw = policy["autonomy"]
    if not isinstance(raw, dict) or set(raw) - {"mode", "overrides"}:
        raise ValueError("Invalid autonomy configuration; use mode and overrides")
    mode = configured = raw.get("mode")
    overrides = raw.get("overrides", {})
    if (mode not in MODES and mode != ADAPTIVE) or not isinstance(overrides, dict):
        raise ValueError("Select autonomy mode automatic, critical, all or adaptive")
    if mode == ADAPTIVE:
        import workflow_complexity
        mode = "automatic" if workflow_complexity.assess(intent, facets)["tier"] == "light" and facets else "critical"
    if set(overrides) - CATEGORIES or any(v not in ("ask", "delegate") for v in overrides.values()):
        raise ValueError("Unknown autonomy category or disposition")
    if any(overrides.get(k) == "delegate" for k in HARD):
        raise ValueError("Non-delegable autonomy categories cannot be delegated")
    effective = {k: ("ask" if k in HARD or mode == "all" or
                     (mode == "critical" and k in CRITICAL) else "delegate")
                 for k in sorted(CATEGORIES)}
    effective.update(overrides)
    return {"mode": mode, "overrides": overrides, "effective": effective,
            "non_delegable": HARD, "final_sealed_approval_required": True,
            **({"configured_mode": ADAPTIVE} if configured == ADAPTIVE else {})}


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


NOT_SELECTED = {"REJECT", "NOT_APPLICABLE", "DEFER"}


def option_category(option):
    """A rejected, N/A or deferred alternative changes nothing sealed; free text stays reviewed."""
    return "candidate" if option.get("decision") in NOT_SELECTED else "architecture"


def build(plan, evaluations, policy, facets=None, intent=None):
    config = configuration(policy, facets, intent)
    if config is None:
        return None
    rows = []

    def add(identity, category, label, choice, evidence):
        owner = "HUMAN_REVIEW" if config["effective"][category] == "ask" else "AGENT_DELEGATED"
        rows.append({"id": identity, "category": category, "owner": owner, "label": label,
                     "choice": choice, "evidence": evidence})

    def owner(category):
        return "HUMAN_REVIEW" if config["effective"][category] == "ask" else "AGENT_DELEGATED"

    by_label = {}
    for row in evaluations:
        add("candidate:" + row["id"], candidate_category(row), row["candidate"],
            row["decision"], {"group": row["group"], "source": row["source"],
                              "reason": row["reason"], "argument": row["argument"],
                              "automation": row["automation"]["decision"]})
        by_label.setdefault(row["candidate"], []).append(rows[-1])

    def fold(identity, category, label, choice=None, selected=False):
        """Reuse the candidate's stable identity for an exact duplicate of the same choice.

        Only a unique label match with the same decision and the same review owner
        is folded, so the set of human-reviewed choices never shrinks.
        """
        matches = by_label.get(label, [])
        if (len(matches) != 1 or (choice is not None and matches[0]["choice"] != choice)
                or (selected and matches[0]["choice"] in NOT_SELECTED)
                or matches[0]["owner"] != owner(category)):
            return None
        matches[0].setdefault("covers", []).append(identity)
        return matches[0]

    for key, category in (("architecture", "architecture"), ("scaffold", "scaffold"),
                          ("goal", "scope"), ("constraints", "constraints"), ("unknowns", "unknowns")):
        label = plan[key].split(":", 1)[0].strip() if key in ("architecture", "scaffold") and ":" in plan[key] else None
        # A plan field states what is chosen; it cannot hide behind a REJECT/N/A/DEFER candidate.
        target = label and fold("plan:" + key, category, label, selected=True)
        if target:
            target["evidence"]["plan_" + key] = plan[key]
        else:
            add("plan:" + key, category, key.capitalize(), plan[key], {"source": "sealed structured plan"})
    for index, row in enumerate(plan.get("options", []), 1):
        category = option_category(row)
        if not fold(f"options:{index}", category, row["name"], row["decision"]):
            add(f"options:{index}", category, row["name"], row["decision"], row)
    for field, category in (("patterns", "pattern"),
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


QUESTION_ORDER = ("scope", "constraints", "unknowns", "architecture", "critical_candidate",
                  "security_candidate", "scaffold", "persistence", "contract", "tool_selection",
                  "execution_definition", "external_install", "migration", "high_risk", "medium_risk",
                  "sensitive_impact", "unknown_impact")


def question_groups(review):
    """Presentation only: required choices grouped in a fixed category order.

    One native question per group; acceptance still compares exact IDs.
    """
    rank = {category: index for index, category in enumerate(QUESTION_ORDER)}
    groups = {}
    for row in review["decisions"]:
        if row["owner"] == "HUMAN_REVIEW":
            groups.setdefault(row["category"], []).append(
                {"id": row["id"], "label": row["label"], "choice": row["choice"], "covers": row.get("covers", [])})
    return [{"category": category, "ids": [c["id"] for c in choices], "choices": choices}
            for category, choices in sorted(groups.items(), key=lambda item: (rank.get(item[0], len(rank)), item[0]))]


def approval_fields(review):
    if review is None:
        return {}
    return {"decision_review_sha256": fingerprint(review),
            "reviewed_decision_ids": []}


def verify(review, plan, evaluations, policy, decision, facets=None, intent=None):
    expected = build(plan, evaluations, policy, facets, intent)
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
