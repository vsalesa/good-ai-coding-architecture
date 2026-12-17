"""Conservative evaluation repair; never mutate the original draft."""
from copy import deepcopy
import re

_ALLOWED = re.compile(
    r"/(0|[1-9][0-9]*)/(?:decision|source|reason|next_action|"
    r"argument/(?:basis|premise|analysis|tradeoff|conclusion)|"
    r"automation/(?:status|decision|reason|existing_tool|proposal/(?:artifact_type|bounded_task|contract|fixtures|promotion_criteria|human_oversight)))"
)


def repair(rows, diagnostics, patches, *, validate, max_patches=64):
    """Apply only exact diagnosed leaf replacements and revalidate atomically.

    Caller supplies the authoritative full evaluation validator.
    Identity, evidence receipts, arrays and whole objects cannot be replaced.
    """
    if not isinstance(rows, list) or not isinstance(patches, list):
        raise ValueError("Repair requires arrays")
    if not 1 <= len(patches) <= max_patches:
        raise ValueError("Repair patch budget exceeded")
    allowed = {item["path"] for item in diagnostics}
    result = deepcopy(rows)
    seen = set()
    for patch in patches:
        if not isinstance(patch, dict) or set(patch) != {"op", "path", "value"}:
            raise ValueError("Invalid repair patch shape")
        path = patch["path"]
        if (patch["op"] != "replace" or not isinstance(path, str)
                or path not in allowed or not _ALLOWED.fullmatch(path)
                or path in seen or not isinstance(patch["value"], str)):
            raise ValueError("Repair must replace an exact diagnosed mutable string field")
        seen.add(path)
        parts = path.split("/")[1:]
        index = int(parts.pop(0))
        if index >= len(result):
            raise ValueError("Repair index out of bounds")
        target = result[index]
        for part in parts[:-1]:
            if not isinstance(target, dict) or part not in target:
                raise ValueError("Repair parent missing")
            target = target[part]
        if not isinstance(target, dict):
            raise ValueError("Repair target must be an object")
        target[parts[-1]] = patch["value"]
    validate(result)
    return result
