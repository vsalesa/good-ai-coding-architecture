"""Per-stage DON'Ts, each with the thing that enforces it. A test fails when an enforcer does not exist in the source.

enforcer kinds: hook (hooks.py), controller (workflow*.py check), advisory (only said, not enforced: listed openly).
"""


def _d(rule, kind, where):
    return {"dont": rule, "enforced_by": kind, "where": where}


ALL = [
    _d("Approve your own plan or write decision.json", "hook", "approves_workflow"),
    _d("Pipe workflow.py output into python/jq/node to read state (use status --summary --text or query)", "hook", "pipes_output_into_code"),
    _d("Restart (init --restart) after the plan is sealed without the person", "hook", "restarts_sealed_workflow"),
    _d("Roll back, reopen or amend without the person's Yes click", "hook", "GATED"),
    _d("Edit policy.json, the controller or hooks by hand", "hook", "protected"),
    _d("Ask your own approval or confirmation question with technical words", "advisory", "SPEAKING in workflow_help.py"),
    _d("Read or change GAICA's own files with inline code (python -c, heredoc)", "hook", "reads_controller_state_with_code"),
    _d("Treat a test run by hand as evidence (only `verify` counts); the hook reminds", "hook", "runs_tests_by_hand"),
    _d("Write project files from the shell before the plan allows them (redirect, tee, sed -i, cp/mv, inline open())", "hook", "hook_shell_writes"),
    _d("Write controlled files through a route the hook cannot read (variables, globs, other programs): the boundary check catches it afterwards", "advisory", "boundary after the fact"),
]
BY_STAGE = {
    "DISCOVERY": [
        _d("Write source code before the plan is approved", "controller", "write_problem"),
        _d("Rewrite evaluation.json wholesale (use fill/repair)", "controller", "validate"),
        _d("Invent ids or values the controller did not issue", "controller", "validate"),
    ],
    "PLANNING": [
        _d("Write source code before the plan is approved", "controller", "write_problem"),
        _d("Seal a plan that runs a check before its tests exist", "controller", "validate_check_order"),
    ],
    "APPROVAL": [_d("Change files while the plan awaits approval", "controller", "runtime_problem")],
    "EXECUTION": [
        _d("Write outside the active step's paths", "controller", "write_problem"),
        _d("Start a step out of order", "controller", "next_step"),
        _d("Finish without verifying every step", "controller", "boundary"),
    ],
    "COMPLETE": [],
}
STAGE = {"READY": "EXECUTION", "EXECUTING": "EXECUTION", "VALIDATION": "EXECUTION"}


def dont(phase):
    return [*BY_STAGE.get(STAGE.get(phase, phase), []), *ALL]


def unenforced():
    return [r["dont"] for r in [*ALL, *(x for rows in BY_STAGE.values() for x in rows)] if r["enforced_by"] == "advisory"]
