"""Validate visual verification receipts against the final project inventory."""
from workflow_catalog import digest
from design_contract import CHECK_CATEGORIES


def validate_receipts(plan, receipts, inventory):
    """Require successful receipts for every mapped check on the final inventory.

    Receipts must originate from the trusted workflow runner, not agent input.
    This validates execution metadata, not the semantic quality of screenshots.
    """
    contract = plan.get("design_contract")
    if not contract:
        return
    mapping = contract["verification_checks"]
    expected = digest(inventory)
    if not isinstance(receipts, list):
        raise ValueError("Visual verification receipts must be a list")
    for category in CHECK_CATEGORIES:
        for identity in mapping[category]:
            if not any(
                isinstance(row, dict)
                and row.get("id") == identity
                and type(row.get("exit_code")) is int
                and row["exit_code"] == 0
                and row.get("inventory_sha256") == expected
                for row in receipts
            ):
                raise ValueError(
                    f"Missing current successful visual receipt: {category}/{identity}"
                )


    criteria = contract.get("metric_criteria")
    if criteria is not None:
        from verification_quality import evaluate
        for category, checks in criteria.items():
            for identity, rules in checks.items():
                matching = [row for row in receipts
                            if isinstance(row, dict) and row.get("id") == identity]
                if len(matching) != 1:
                    raise ValueError("Expected unique metric receipt: " + identity)
                row = matching[0]
                results = evaluate(rules, row.get("metrics"))
                failed = [key for key, passed in results.items() if not passed]
                if failed:
                    raise ValueError(f"Metric acceptance failed: {category}/{identity}: {', '.join(failed)}")
