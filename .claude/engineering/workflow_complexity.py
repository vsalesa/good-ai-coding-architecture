"""Complexity meter: one deterministic size tier per task, from facts the human or the task already declared.

light     small declared intent (or none) and the human answered every project facet "no".
standard  something is still unknown (unanswered facet) or one facet is "yes".
large     a complex declared intent (architecture, migration, ...) or two or more facets "yes".
The tier never reads files or asks a model. It drives how much review the controller asks of the human
(see autonomy.py); it never removes the sealed final approval or the hard-gated categories.
"""
from native_planning import COMPLEX
from workflow_facets import FACETS

TIERS = ("light", "standard", "large")


def assess(intent, facets):
    answers = facets if isinstance(facets, dict) else {}
    yes = [f for f in FACETS if answers.get(f) == "yes"]
    unknown = [f for f in FACETS if answers.get(f) not in ("yes", "no")]
    if intent in COMPLEX:
        tier, why = "large", [f"declared task type is {intent.replace('_', ' ')}"]
    elif len(yes) >= 2:
        tier, why = "large", [f"the project has {FACETS[f]}" for f in yes]
    elif yes or unknown:
        tier = "standard"
        why = [f"the project has {FACETS[f]}" for f in yes] + [f"not yet answered: {FACETS[f]}" for f in unknown]
    else:
        tier, why = "light", ["small declared task and none of the five project facets applies"]
    return {"tier": tier, "reasons": why}
