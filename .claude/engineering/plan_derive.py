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
    if evaluations is not None:
        rows = [r for r in evaluations]
        if not plan.get("patterns") and not any(r["decision"] in ("APPLY", "EVALUATE") and (
                r["group"] in {"design", "data_contracts", "quality"} or r["group"].endswith("/patterns")) for r in rows):
            put("patterns", plan, "patterns", [{"name": "no pattern chosen", "source": "discovery",
                                                "reason": "every pattern candidate was ruled out in discovery",
                                                "decision": "NOT_APPLICABLE"}],
                "no pattern row was chosen (a chosen one is copied from its row)")
        if not plan.get("tools") and not any(r["decision"] in ("APPLY", "EVALUATE") and r["group"].endswith("/tools") for r in rows):
            put("tools", plan, "tools", [{"id": "T1", "name": "no tool chosen", "version": "n/a", "source": "discovery",
                                          "operation": "n/a", "decision": "REJECT",
                                          "reason": "every tool candidate was ruled out in discovery"}],
                "no tool row was chosen, so manual work is the recorded choice")
        design = plan.get("design_contract")
        if isinstance(design, dict) and not design.get("candidate_id"):
            systems = [r["id"] for r in rows if r["group"] in {"frontend/design_systems", "discovered/design_systems"}
                       and r["decision"] == "APPLY"]
            if len(systems) == 1:
                put("design contract system", design, "candidate_id", systems[0], "the only APPLY design system")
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
    design = plan.get("design_contract")
    if isinstance(design, dict) and only:
        scheduled = {c for step in plan.get("changes", []) for c in step.get("check_ids", [])}
        mapping = design.get("verification_checks")
        if only in scheduled and isinstance(mapping, dict) and mapping and not any(mapping.values()):
            put("design contract checks", design, "verification_checks", {k: [only] for k in mapping},
                "the only approved check is scheduled; every visual category uses it (you may split them)")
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
