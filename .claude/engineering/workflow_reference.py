"""On-demand usage reference: `workflow.py help <command>` returns arguments, one example and typical errors.

One entry per command. Tests assert every command has an entry and that every example parses with the real parser.
"""
RUN = "python3 .claude/engineering/workflow.py "


def _r(what, example, args="", errors=()):
    return {"what": what, "arguments": args or "none", "example": RUN + example,
            "typical_errors": [{"error": e, "fix": f} for e, f in errors]}


REFERENCE = {
    "init": _r("Start a task: detect the project, create the discovery draft and the first restore point.", "init --profile Python",
               "--profile NAME (repeatable, or 'none'); --intent KIND; --mode auto|greenfield|rework; --restart (human confirms)",
               [("Unknown native planning intent", "use one of the --intent values shown by `help init`'s --help"),
                ("Provide --profile", "name the stack, e.g. --profile Python, or --profile none")]),
    "status": _r("Show the full state; with --summary --text a plain-language progress for the person.", "status --summary --text",
                 "--summary; --text (needs --summary)"),
    "query": _r("Read one fact without writing code.", "query remaining",
                "remaining | next | row --name ID | files --name PATTERN | paths | get --name a.b"),
    "contract": _r("Print the controller-owned contract for the draft and the plan (field names, allowed values).", "contract"),
    "confirm-mode": _r("Record the person's answer: new or existing project.", "confirm-mode greenfield",
                       "greenfield | rework", [("evidence cannot support", "the files on disk decide: answer `rework` for an existing project")]),
    "confirm-facets": _r("Record the person's yes/no project facets.", "confirm-facets --facet ui=no --facet persistence=no",
                         "--facet NAME=yes|no (repeatable)"),
    "fill": _r("DISCOVERY: decide rows, one line each (ref|DECISION|BASIS|source|reason). PLANNING: fill plan records, one line each (change|C1|title|paths|...; see `contract` plan_lines).",
               "fill --lines -", "--lines FILE or - for stdin",
               [("Missing/non-text field", "every line needs all five parts separated by |")]),
    "repair": _r("Fix only the diagnosed fields of the draft.", "repair --patch FIX.json", "--patch FILE | --syntax SHA256"),
    "add-option": _r("Register a newly found option in a group.", "add-option --group tools --name X --reference R",
                     "--group G --name N --reference R"),
    "add-test-check": _r("Register the shipped test adapter as an approved check (never edit policy.json by hand).",
                         "add-test-check --name unit", "--name CHECK_ID"),
    "configure-tools": _r("Refresh human-reviewed operations and checks before sealing.", "configure-tools"),
    "plan": _r("Validate that every candidate is decided and create the plan draft with blank rows.", "plan"),
    "review": _r("Preview what the person must review; reads the plan draft.", "review", "",
                 [("Missing/non-text field", "fill the blank rows of the plan; `contract` lists the allowed values")]),
    "seal": _r("Freeze the plan for the person's approval (reads .hms-state/audit/plan.json unless --plan).", "seal",
               "--plan FILE (optional)",
               [("Missing/non-text field", "fill that field; `contract` lists the allowed values"),
                ("runs check", "the controller adds the tests' path to the earlier step on its own; if it cannot, create the tests earlier")]),
    "approve": _r("Ask the person for the one Yes click on the sealed plan; never write decision.json yourself.", "approve"),
    "start": _r("Begin the next approved step (the id is positional).", "start C1", "STEP_ID",
                [("Active step does not match", "steps run in order; `status` says which one is next")]),
    "apply": _r("Run the step's approved operations.", "apply C2", "STEP_ID"),
    "verify": _r("Run the step's required checks and record the receipt.", "verify C1", "STEP_ID",
                 [("Planned test cases without passing evidence", "test_ref must be the exact id the runner prints; fix with `doctor`")]),
    "finish": _r("Final validation when every step is verified.", "finish"),
    "run": _r("Run approved commands.", "run"),
    "tools": _r("Preview approved operations.", "tools"),
    "autonomy": _r("Show who decides what.", "autonomy"),
    "doctor": _r("Plain diagnosis and every safe way forward; changes nothing.", "doctor"),
    "metrics": _r("Show measured process counts: controller calls, blocked calls, retries, seconds per phase.", "metrics"),
    "restore-points": _r("List the milestones a rollback can return to.", "restore-points"),
    "back": _r("Rollback to the previous milestone, project files included (the person's Yes click).", "back"),
    "reopen": _r("Forget a verified step and the later ones so they can be verified again (the person's Yes click).", "reopen C1", "STEP_ID"),
    "amend": _r("Edit a sealed plan while nothing is verified; the old approval is cancelled (the person's Yes click).", "amend"),
    "help": _r("Usage reference for one command.", "help seal", "COMMAND"),
}


def lookup(name):
    if name not in REFERENCE:
        raise ValueError("Unknown command '" + str(name) + "'. Commands: " + ", ".join(sorted(REFERENCE)))
    return {"command": name, **REFERENCE[name]}
