"""Project facets: five yes/no answers from the human let the controller rule out options deterministically.

The model never writes these rows. A facet answered "no" is a stated REQUIREMENT of the project, recorded as
the human's own answer; "yes" and unanswered facets leave the option to the model's judgment.
"""
FACETS = {
    "ui": "a user interface",
    "persistence": "a database or other persistent storage",
    "network_api": "a network API or web service",
    "async_events": "asynchronous or event-driven processing",
    "multi_service": "several cooperating services",
}
# candidate -> facets that must ALL be answered "no" for the option to be ruled out
RULES = {
    "MVC": ("ui",), "MVVM": ("ui",),
    "REST": ("network_api",), "GraphQL": ("network_api",), "gRPC": ("network_api",),
    "Repository": ("persistence",), "CQRS": ("persistence",),
    "Event-driven architecture": ("async_events",), "Microservices": ("multi_service",),
    "Django startproject/startapp": ("ui", "network_api"), "Full Stack FastAPI Template": ("network_api",),
}
SOURCE = "Human answer to the project facet question"
AUTOMATION = {"status": "NOT_APPLICABLE", "existing_tool": "", "decision": "NOT_APPLICABLE",
              "reason": "Candidate not applicable; no automation assessment needed.", "proposal": {}}
QUESTION = {
    "optional": True,
    "ask": "Ask the human with the native question tool (AskUserQuestion in Claude), in as many calls as it allows, "
           "whether the project will have each of: " + "; ".join(f"{k} = {v}" for k, v in FACETS.items()) +
           ". Never answer for them. Record the answers; options they rule out are resolved by the controller.",
    "record": "workflow.py confirm-facets --facet ui=no --facet persistence=yes ... (yes|no per facet)",
}


def parse(answers):
    result = {}
    for item in answers or []:
        name, _, value = str(item).partition("=")
        if name not in FACETS or value not in ("yes", "no") or name in result:
            raise ValueError(f"Facet answers look like name=yes|no with name one of {', '.join(FACETS)}; got {item!r}")
        result[name] = value
    if not result:
        raise ValueError("confirm-facets needs at least one --facet name=yes|no")
    return result


def ruled_out(candidate, group, answers):
    """Return the phrase explaining why the option is ruled out, or None."""
    needs = RULES.get(candidate)
    if not needs or group.startswith("discovered/") or any(answers.get(f) != "no" for f in needs):
        return None
    return " and no ".join(FACETS[f] for f in needs)


def resolve(rows, answers):
    """Fill still-blank rows the answers rule out; return (resolved_count_matched, changed_rows)."""
    matched = changed = 0
    for row in rows:
        phrase = ruled_out(row.get("candidate"), str(row.get("group")), answers)
        if phrase is None:
            continue
        matched += 1
        if row.get("decision"):
            continue  # never overwrite a decision the model already made
        row.update(decision="NOT_APPLICABLE", source=SOURCE,
                   reason=f"{row['candidate']} does not apply: the human declared the project has no {phrase}.",
                   next_action="", argument={"basis": "REQUIREMENT"}, evidence=[], automation=dict(AUTOMATION))
        changed += 1
    return matched, changed
