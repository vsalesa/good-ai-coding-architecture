"""Deterministic metric acceptance, independent of evidence collection."""
import math

OPERATORS = {"min": lambda value, limit: value >= limit,
             "max": lambda value, limit: value <= limit}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def evaluate(criteria, observations):
    """Reject missing, duplicate, unexpected or out-of-range observations.

    This evaluates reported measurements; it does not authenticate collectors.
    """
    if not isinstance(criteria, list) or not criteria or not isinstance(observations, dict):
        raise ValueError("Nonempty criteria and observation mapping required")
    results = {}
    for criterion in criteria:
        if not isinstance(criterion, dict):
            raise ValueError("Invalid metric criterion")
        identity = criterion.get("id")
        operator = criterion.get("operator")
        limit = criterion.get("threshold")
        if not isinstance(identity, str) or not identity.strip() or identity in results:
            raise ValueError("Invalid or duplicate metric identity")
        if operator not in ("min", "max") or not number(limit):
            raise ValueError("Invalid metric threshold")
        value = observations.get(identity)
        if not number(value):
            raise ValueError("Missing or invalid metric: " + identity)
        results[identity] = OPERATORS[operator](value, limit)
    if set(observations) != set(results):
        raise ValueError("Unexpected observations")
    return results
