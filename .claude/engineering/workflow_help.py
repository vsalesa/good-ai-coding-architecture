"""Phase-aware command cheat sheet delivered by the controller, so the agent never has to guess or program.

One source of truth: tests assert that every workflow action is taught for at least one phase.
"""
PHASES = ("DISCOVERY", "PLANNING", "APPROVAL", "EXECUTION", "COMPLETE")


def _c(action, example, why):
    return {"action": action, "example": example, "why": why}


ALWAYS = [
    _c("status", "status --summary --text", "Plain-language progress for the person; plain `status` is the full diagnostic."),
    _c("help", "help COMMAND", "Arguments, one example and typical errors of any command, on demand."),
    _c("doctor", "doctor", "When blocked: plain-language diagnosis and at least one safe way forward."),
    _c("restore-points", "restore-points", "List the milestones recovery can return to."),
    _c("reopen", "reopen C1", "After the human's Yes: forget a verified step and later ones so they can be verified again."),
    _c("amend", "amend", "After the human's Yes: nothing verified yet and the sealed plan is wrong; edit it and seal again."),
    _c("back", "back", "After the human's Yes: return to the previous milestone."),
    _c("query", "query remaining | next [--name N] | row --name X | files --name PATTERN | paths | get --name a.b",
       "Look things up read-only instead of writing code or exploring."),
]
BY_PHASE = {
    "DISCOVERY": [
        _c("confirm-mode", "confirm-mode greenfield|rework", "Record the human's native answer: new or existing project."),
        _c("confirm-facets", "confirm-facets --facet ui=no --facet persistence=no ...",
           "Record the human's yes/no project facets; the controller fills the options they rule out."),
        _c("fill", "fill --lines -   (stdin: ref|DECISION|BASIS|source|reason ...; the long and evidence forms are in the contract)",
           "Decide every row with one line each (tools, scaffolds and project files included); never rewrite evaluation.json."),
        _c("metrics", "metrics", "Show measured process counts (calls, blocked calls, retries, seconds per phase); read-only."),
        _c("repair", "repair --patch FILE | --syntax SHA", "Fix only diagnosed fields of the draft."),
        _c("add-option", "add-option --group tools --name X --reference R", "Register a newly discovered option."),
        _c("add-test-check", "add-test-check --name unit", "Register the shipped test adapter; never hand-edit policy.json."),
        _c("configure-tools", "configure-tools", "Refresh human-reviewed commands before sealing."),
        _c("contract", "contract", "Show the controller-owned evaluation contract."),
        _c("plan", "plan", "Validate coverage and move to PLANNING."),
        _c("init", "init --profile NAME [--restart]", "Start (or, with the human's confirmation, restart) a task."),
        _c("autonomy", "autonomy", "Show who decides what."),
    ],
    "PLANNING": [
        _c("add-test-check", "add-test-check --name unit", "Register the shipped test adapter; never hand-edit policy.json."),
        _c("configure-tools", "configure-tools", "Refresh human-reviewed commands before sealing."),
        _c("review", "review", "Preview which choices the human must review."),
        _c("seal", "seal", "Freeze the plan for the human's approval."),
        _c("tools", "tools", "Preview approved operations."),
        _c("init", "init --restart", "Only with the human's confirmation: discards the plan."),
        _c("autonomy", "autonomy", "Show who decides what."),
        _c("contract", "contract", "Show the controller-owned evaluation contract."),
    ],
    "APPROVAL": [
        _c("approve", "approve", "Run it directly: the system itself shows the human the plain Yes prompt. Do NOT ask your own approval question and never write decision.json."),
        _c("tools", "tools", "Preview approved operations."),
    ],
    "EXECUTION": [
        _c("start", "start SLICE", "Begin the next approved slice."),
        _c("apply", "apply SLICE", "Run the slice's approved operations."),
        _c("verify", "verify SLICE", "Run the slice's required checks."),
        _c("run", "run", "Run approved commands."),
        _c("finish", "finish", "Final validation when every slice is verified."),
        _c("tools", "tools", "Preview approved operations."),
    ],
    "COMPLETE": [
        _c("init", "init --profile NAME", "Start a new task."),
    ],
}
STAGE = {"READY": "EXECUTION", "EXECUTING": "EXECUTION", "VALIDATION": "EXECUTION"}


def for_phase(phase):
    return [*BY_PHASE.get(STAGE.get(phase, phase), []), *ALWAYS]


def lines(phase):
    return [f"{c['example']}: {c['why']}" for c in for_phase(phase)]


# Phase -> the reference sections worth reading now. Curated, not retrieved: the phase is known, so the controller
# can name the guidance without a search (GCR remains available for open questions). A test checks every pointer.
GUIDANCE = {
    "DISCOVERY": [("references/candidate-evidence.md", "Write the generated matrix"),
                  ("references/decision-autonomy.md", "Choose the policy before initialization")],
    "PLANNING": [("references/testing-enforcement.md", "Planning and enforcement"),
                 ("references/testing-enforcement.md", "Per-case evidence"),
                 ("references/executable-workflow.md", "Executable workflow (strict policy)")],
    "APPROVAL": [("references/decision-autonomy.md", "Planning and interaction")],
    "EXECUTION": [("references/testing-enforcement.md", "Per-case evidence"),
                  ("references/deterministic-apply.md", "Deterministic apply and progressive persistence")],
    "COMPLETE": [],
}


ALWAYS_READ = [("references/executable-workflow.md", "Asking the controller for information")]


def reading(phase):
    """Short pointers (file and section) for the phase; the agent reads only these, not the whole references."""
    pointers = [*GUIDANCE.get(STAGE.get(phase, phase), []), *ALWAYS_READ]
    return [f".claude/engineering/{path} -> {heading}" for path, heading in pointers]


# How to talk to the person. The controller already wrote the plain texts; the agent must reuse them, not rephrase.
SPEAKING = [
    "Speak to the person in plain language, as to someone who has never heard of GAICA: say what is happening, what you need, and the recommended option.",
    "Never show them phase names, hashes, ids, file or command names, or words like greenfield, rework, slice, candidate, sealed. Keep that in your own notes.",
    "Ask questions with the native question tool using the exact texts the controller supplies (mode_confirmation.question, facet_questions, plain_questions); do not reword them.",
    "For progress use `status --summary --text` and relay it as is. Do not ask for approval yourself: run `approve` and let the system prompt the person.",
]
