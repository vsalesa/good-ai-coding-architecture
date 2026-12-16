"""Validate frontend design decisions before sealing or executing a plan."""
from workflow_evidence import text

FIELDS = ("revision", "rationale", "token_source", "typography", "spacing",
          "color_roles", "components", "responsive_strategy", "interaction_patterns",
          "accessibility_target", "verification_strategy")

def validate(plan, evaluations):
    candidates = [row for row in evaluations
                  if row["group"] in {"frontend/design_systems", "discovered/design_systems"}]
    if not candidates:
        return
    contract = plan.get("design_contract")
    if not isinstance(contract, dict):
        raise ValueError("Frontend plan requires a design_contract")
    selected = contract.get("candidate_id")
    if not any(row["id"] == selected and row["decision"] == "APPLY" for row in candidates):
        raise ValueError("Design contract must select an evaluated APPLY design system")
    for field in FIELDS:
        text(contract.get(field), "design_contract." + field)
    exceptions = contract.get("exceptions")
    if not isinstance(exceptions, list):
        raise ValueError("Design contract exceptions must be an array")
    for exception in exceptions:
        text(exception, "design exception")
