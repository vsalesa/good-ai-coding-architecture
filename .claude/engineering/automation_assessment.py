"""Model-independent check for progressively externalizing repeatable agent work."""
from __future__ import annotations

from workflow_evidence import text

STATUSES = {"EXISTING", "PARTIAL", "NONE", "NOT_APPLICABLE"}
DECISIONS = {"REUSE", "PERSIST", "HARNESS", "DEFER", "NOT_APPLICABLE"}
ARTIFACTS = {"CLI", "LIBRARY", "CODEMOD", "GENERATOR", "VALIDATOR", "WORKFLOW",
             "RULESET", "TEST_FIXTURE", "RETRIEVAL_INDEX", "REUSABLE_SKILL"}
FIELDS = ("bounded_task", "contract", "fixtures", "promotion_criteria", "human_oversight")


def blank():
    return {"status": "", "existing_tool": "", "decision": "", "reason": "", "proposal": {}}


def assess(row):
    """Require a disposition, never claim a proposed extraction is already reliable."""
    value = row.get("automation")
    if not isinstance(value, dict):
        raise ValueError("Missing automation/persistence assessment")
    status, decision = value.get("status"), value.get("decision")
    if status not in STATUSES or decision not in DECISIONS:
        raise ValueError("Choose automation status and persistence disposition")
    reason = text(value.get("reason"), "automation.reason")
    existing = value.get("existing_tool", "")
    if status in {"EXISTING", "PARTIAL"}:
        existing = text(existing, "automation.existing_tool")
    elif existing:
        raise ValueError("Do not claim an existing deterministic tool for NONE/NOT_APPLICABLE")
    if (status == "NOT_APPLICABLE") != (decision == "NOT_APPLICABLE"):
        raise ValueError("Automation status and disposition disagree")
    if (status == "NOT_APPLICABLE" and row["decision"] in {"APPLY", "EVALUATE"}
            and row["group"].endswith(("/tools", "/scaffolds"))):
        raise ValueError("Selected tool/scaffold requires assessment of deterministic capability")
    if decision == "REUSE" and status not in {"EXISTING", "PARTIAL"}:
        raise ValueError("Cannot reuse a nonexistent deterministic tool")
    if status == "NONE" and decision not in {"PERSIST", "HARNESS", "DEFER"}:
        raise ValueError("Assess progressive persistence for nondeterministic work")
    proposal = value.get("proposal", {})
    if decision == "PERSIST":
        if not isinstance(proposal, dict) or proposal.get("artifact_type") not in ARTIFACTS:
            raise ValueError("Persistence requires a proposed reusable artifact type")
        proposal = {"artifact_type": proposal["artifact_type"],
                    **{field: text(proposal.get(field), f"automation.proposal.{field}") for field in FIELDS}}
    elif proposal:
        raise ValueError("Persistence proposal is allowed only with PERSIST")
    return {"status": status, "existing_tool": existing, "decision": decision,
            "reason": reason, "proposal": proposal}


def backlog(evaluations):
    return [{"id": row["id"], "candidate": row["candidate"], "group": row["group"],
             "status": "PROPOSED_NOT_IMPLEMENTED", **row["automation"]["proposal"]}
            for row in evaluations if row["automation"]["decision"] == "PERSIST"]
