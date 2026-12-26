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
# Ready-to-show native questions (AskUserQuestion allows 4 options and several questions per call, so 5 facets = 2 questions).
# An option that is not ticked means "no" for that facet; the "None" option ticks nothing.
NATIVE_QUESTIONS = [
    {"question": "Which of these will the project need?", "header": "Project needs", "multiSelect": True,
     "options": [
         {"label": "None of these (Recommended)", "description": "No screen, no database, no web service: for example a small script.", "facets": []},
         {"label": "A screen or user interface", "description": "People will click or tap things.", "facets": ["ui"]},
         {"label": "A database or saved data", "description": "It must keep information between runs.", "facets": ["persistence"]},
         {"label": "A web or network service", "description": "It offers or calls an online service.", "facets": ["network_api"]}]},
    {"question": "And will it need either of these?", "header": "More needs", "multiSelect": True,
     "options": [
         {"label": "Neither (Recommended)", "description": "Everything runs in one place, one step after another.", "facets": []},
         {"label": "Background or event processing", "description": "Work that happens later or reacts to events.", "facets": ["async_events"]},
         {"label": "Several separate services", "description": "Parts that run apart and talk to each other.", "facets": ["multi_service"]}]},
]
QUESTION = {
    "optional": True,
    "ask": "Ask the human with the native question tool (AskUserQuestion in Claude), in as many calls as it allows, "
           "whether the project will have each of: " + "; ".join(f"{k} = {v}" for k, v in FACETS.items()) +
           ". Never answer for them. Record the answers; options they rule out are resolved by the controller.",
    "native_questions": NATIVE_QUESTIONS,
    "how_to_ask": "Show native_questions exactly as written in ONE native question call (each option's `facets` list says which "
                  "facet it answers yes to). Facets whose option was not ticked are \"no\"; record all five with confirm-facets.",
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


# Light, greenfield tasks only: classic structure patterns and template tools that a change this small does not need.
# Visible (source/reason say so) and never overwriting a decision the model already made.
SIZE_SOURCE = "Task size: light task (decided by the controller)"
LIGHT_NOT_NEEDED = ("Factory Method", "Builder", "Singleton", "Adapter", "Decorator", "Facade", "Strategy", "Observer", "Command",
                    "Cookiecutter", "Copier", "GitHub template repositories",
                    # heavier structures, extra tooling and migration/reference work that a light greenfield task does not use
                    "Hexagonal / Clean Architecture", "Hexagonal if domain complexity warrants", "Vertical Slice Architecture",
                    "Modular monolith", "DTO", "Dependency injection", "ast-grep", "semgrep",
                    "AST codemods and migrations", "Existing reference implementation", "Reviewed reference template")
_LIGHT = {name.lower() for name in LIGHT_NOT_NEEDED}


def resolve_light(rows, tier, mode):
    """Fill still-blank pattern/template rows for a light greenfield task; return how many were written."""
    if tier != "light" or mode != "greenfield":
        return 0
    changed = 0
    for row in rows:
        if row.get("decision") or str(row.get("candidate", "")).lower() not in _LIGHT or str(row.get("group", "")).startswith("discovered/"):
            continue
        row.update(decision="NOT_APPLICABLE", source=SIZE_SOURCE,
                   reason=f"{row['candidate']} is not needed: this is a light task and it adds structure a change this small does not use.",
                   next_action="", argument={"basis": "DESIGN_ASSUMPTION"}, evidence=[], automation=dict(AUTOMATION))
        changed += 1
    return changed
