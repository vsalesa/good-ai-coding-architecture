"""Deterministic metric acceptance, independent of evidence collection."""
import math
import json

OPERATORS = {"min": lambda value, limit: value >= limit,
             "max": lambda value, limit: value <= limit}


def number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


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


PREFIX = "GAICA_METRICS "
MAX_METRIC_BYTES = 65536


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def parse_stdout(stdout):
    """Read exactly one explicit metric record from command stdout."""
    records = [line[len(PREFIX):] for line in stdout.splitlines()
               if line.startswith(PREFIX)]
    if len(records) != 1:
        raise ValueError("Expected exactly one GAICA_METRICS record")
    if len(records[0].encode("utf-8")) > MAX_METRIC_BYTES:
        raise ValueError("Metric record exceeds size limit")
    values = json.loads(records[0], object_pairs_hook=unique_object)
    if not isinstance(values, dict) or not values:
        raise ValueError("Metrics must be a nonempty JSON object")
    if any(not key.strip() or not number(value) for key, value in values.items()):
        raise ValueError("Metrics must have nonempty IDs and finite numeric values")
    return values


def validate_test_counts(observations):
    """Validate fresh native-runner counts for a required behavioral check.

    Aggregate counts do not establish individual planned-case coverage.
    """
    if not isinstance(observations, dict):
        raise ValueError("Missing test execution metrics")
    for key in ("tests_run", "tests_failed", "tests_skipped"):
        value = observations.get(key)
        if type(value) is not int or value < 0:
            raise ValueError("Missing or invalid test count: " + key)
    if observations["tests_run"] == 0:
        raise ValueError("Required behavioral check executed zero tests")
    if observations["tests_failed"] or observations["tests_skipped"]:
        raise ValueError("Required behavioral check contains failures or skips")


CASES_PREFIX = "GAICA_CASES "


def parse_cases(stdout):
    """Read exactly one per-case record: {"passed": [native test IDs]}.

    The IDs must come from the runner's result object or report for this
    invocation; the controller only checks them against the sealed plan.
    """
    records = [line[len(CASES_PREFIX):] for line in stdout.splitlines()
               if line.startswith(CASES_PREFIX)]
    if len(records) != 1:
        raise ValueError("Expected exactly one GAICA_CASES record")
    if len(records[0].encode("utf-8")) > MAX_METRIC_BYTES:
        raise ValueError("Case record exceeds size limit")
    values = json.loads(records[0], object_pairs_hook=unique_object)
    if not isinstance(values, dict) or set(values) != {"passed"}:
        raise ValueError('Case record must be {"passed": [...]}')
    passed = values["passed"]
    if (not isinstance(passed, list) or not all(isinstance(i, str) and i.strip() for i in passed)
            or len(passed) != len(set(passed))):
        raise ValueError("Passed cases must be unique nonempty test IDs")
    return values


def _unittest_alias(ref):
    """The shipped adapter can include or omit the single tests package root."""
    bare = ref.removeprefix("tests.")
    parts = bare.split(".")
    if len(parts) < 3 or parts[0] == "tests" or not all(part.isidentifier() for part in parts):
        return None
    return bare if ref != bare else "tests." + bare


def validate_case_evidence(required, receipt):
    """Every planned test reference must appear among this run's passed cases."""
    cases = receipt.get("cases")
    if not isinstance(cases, dict):
        raise ValueError("Missing per-case test evidence for " + str(receipt.get("id")))
    passed = cases["passed"]
    if len(passed) > receipt["metrics"]["tests_run"]:
        raise ValueError("More passed cases than tests run for " + str(receipt.get("id")))
    # Reserve exact matches before considering aliases. An unrelated extra pass
    # must never let two different planned selectors claim the same native ID.
    planned = set(required)
    native = set(passed)
    available = native - planned
    missing = []
    for ref in sorted(planned - native):
        alias = _unittest_alias(ref)
        if alias in available:
            available.remove(alias)
        else:
            missing.append(ref)
    if missing:
        raise ValueError(f"Planned test cases without passing evidence in {receipt.get('id')}: "
                         + ", ".join(missing[:10]))
