"""Fill the plan fields the controller can derive, only where the model left them blank (never overwriting its choices).

Every derivation is returned so the plan card shows what GAICA filled in and why; nothing is silently decided.
"""
import re

BLANK_FRAMEWORK = {"name": "", "reason": "", "evidence": "", "check_ids": []}
BLANK_TARGET = {"metric": "", "target": "", "verification": ""}
SENSITIVE_PATH = re.compile(r"(^|/)(migrations?|\.github|secrets?|\.env|credentials?|infra|deploy)", re.I)


def derive(plan, check_ids, facet_answers, evaluations=None):
    """Mutate ``plan``; return [{'where', 'value', 'why'}]. ``check_ids`` are the approved executable checks."""
    done = []

    def put(where, container, key, value, why):
        container[key] = value
        done.append({"where": where, "value": value, "why": why})

    if evaluations is not None and not str(plan.get("scaffold", "")).strip() and not any(
            r["group"].endswith("/scaffolds") and r["decision"] in ("APPLY", "EVALUATE") for r in evaluations):
        put("scaffold", plan, "scaffold", "None: every scaffold candidate was ruled out in discovery",
            "no scaffold row was chosen (a chosen one must be described by you)")
    only = check_ids[0] if len(check_ids) == 1 else None
    all_no = bool(facet_answers) and all(v is False or v == "no" for v in facet_answers.values())
    for step in plan.get("changes", []):
        name = f"step {step['id']}"
        if not step.get("check_ids") and only:
            put(f"{name} checks", step, "check_ids", [only], "the only approved check")
        if not step.get("verification") and step.get("check_ids"):
            put(f"{name} verification", step, "verification", "Approved check(s) pass: " + ", ".join(step["check_ids"]),
                "taken from the step's checks")
        if not step.get("rollback"):
            put(f"{name} rollback", step, "rollback",
                "Go back to the restore point taken before this step (GAICA restores the files)", "GAICA keeps a restore point")
        if not step.get("risk") and step.get("paths"):
            risky = len(step["paths"]) > 5 or any(SENSITIVE_PATH.search(p) for p in step["paths"])
            put(f"{name} risk", step, "risk", "medium" if risky else "low",
                "more than 5 paths or a sensitive path" if risky else "few paths, none sensitive (you may raise it)")
        if step.get("impacts") == ["unknown"] and step.get("paths") and all_no \
                and not any(SENSITIVE_PATH.search(p) for p in step["paths"]):
            put(f"{name} effects", step, "impacts", [], "every project facet was answered no and no sensitive path is touched")
    testing = plan.get("testing") or {}
    for case in testing.get("cases", []):
        if not case.get("check_id") and only:
            put(f"test case {case.get('id') or '?'} check", case, "check_id", only, "the only approved check")
    if testing.get("frameworks") == [BLANK_FRAMEWORK] and only:
        testing["frameworks"] = [{"name": f"approved check {only}", "reason": "reuse the approved executable check",
                                  "evidence": "policy commands", "check_ids": [only]}]
        done.append({"where": "testing framework", "value": f"approved check {only}", "why": "the only approved check"})
    if plan.get("targets") == [BLANK_TARGET] and only:
        plan["targets"] = [{"metric": "approved checks", "target": "all pass", "verification": f"check {only}"}]
        done.append({"where": "targets", "value": "approved checks all pass", "why": "derived from the approved check"})
    return done
