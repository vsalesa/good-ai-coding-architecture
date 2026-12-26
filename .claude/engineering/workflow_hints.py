"""What a blocked command must tell the agent: the expected value or format, and the exact command that gets out."""
import re

import automation_assessment
import workflow_recover

RUN = "python3 .claude/engineering/workflow.py "
DOCTOR = RUN + "doctor"
CONTRACT = RUN + "contract"

# (pattern, expected, fix_command); {1} is the first regex group of the reason.
SPECIFIC = (
    (r"Missing/non-text field: (\w+)", "a non-empty text for field '{1}'; the allowed values of every field are in the plan contract", CONTRACT),
    (r"Planned test cases without passing evidence",
     "every test_ref must be the exact id the test runner prints for that case (unittest: module.Class.method, "
     "pytest: path.py::name) and the verified step must run that test", DOCTOR),
    (r"Missing per-case test evidence", "the approved check must print GAICA_CASES with the passed case ids", DOCTOR),
    (r"Automation status and disposition disagree",
     "status NOT_APPLICABLE only together with decision NOT_APPLICABLE and the reverse; status NONE needs decision PERSIST, HARNESS or DEFER", CONTRACT),
    (r"Choose automation status and persistence disposition",
     "status one of " + ", ".join(sorted(automation_assessment.STATUSES)) + " and a decision from the contract", CONTRACT),
    (r"Do not claim an existing deterministic tool", "leave existing_tool empty when status is NONE or NOT_APPLICABLE", CONTRACT),
    (r"Existing inventoried project artifacts require rework mode",
     "--mode rework when the listed files belong to the project; otherwise move them out of the project and run init again",
     RUN + "init --mode rework --profile NAME"),
    (r"needs at least one approved executable check", "check_ids with at least one id of an approved check (see the contract)", CONTRACT),
)
BY_KIND = {
    "unapproved": ("the sealed plan approved by the person with one Yes click", RUN + "approve"),
    "out-of-scope": ("only files inside the active step's paths; undo or reopen the step", DOCTOR),
}
FALLBACK = (None, DOCTOR)  # nothing useful to add: only the command that lists every safe way forward


def hint(reason):
    """{'fix_command': ..., plus 'expected' only when there is a real value or format to state}."""
    for pattern, expected, command in SPECIFIC:
        found = re.search(pattern, reason or "")
        if found:
            return {"expected": expected.replace("{1}", found.group(1) if found.groups() else ""), "fix_command": command}
    expected, command = BY_KIND.get(workflow_recover.classify(reason), FALLBACK)
    return {"expected": expected, "fix_command": command} if expected else {"fix_command": command}
