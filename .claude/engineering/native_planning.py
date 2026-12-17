"""Deterministic policy for optional host planning; never changes host mode."""
from harness_capabilities import preference, profile_name

INTENTS = (
    "unspecified", "architecture", "migration", "complex_refactor",
    "complex_feature", "small_feature", "local_fix", "review",
)
COMPLEX = {"architecture", "migration", "complex_refactor", "complex_feature"}


def configuration(policy):
    mode = policy.get("native_planning", "selective")
    if mode not in ("selective", "off"):
        raise ValueError("native_planning must be selective or off")
    return mode


def decision(state, policy, harness="generic", *, transition=False):
    """Emit a one-shot advisory on entry; statuses are informational only."""
    mode = configuration(policy)
    intent = state.get("intent", "unspecified")
    if intent not in INTENTS:
        raise ValueError("Unknown native planning intent")
    phase = state["phase"]
    selected = mode == "selective" and (
        intent in COMPLEX or (state.get("mode") == "greenfield" and intent == "unspecified")
    )
    if mode == "off":
        reason = "Disabled by project policy."
    elif intent in COMPLEX:
        reason = f"Declared substantial task: {intent}."
    elif selected:
        reason = "Greenfield design requires architectural planning."
    else:
        reason = "No declared substantial design work; avoid redundant host planning."
    action = "continue_gaica"
    if selected and phase == "PLANNING":
        if transition:
            action = "prefer_native_plan"
        else:
            action = "resume_gaica_plan"
    elif selected and phase == "DISCOVERY":
        action = "pending_planning_transition"
    result = {
        "policy": mode, "intent": intent, "harness": profile_name(harness),
        "action": action, "reason": reason, "host": preference(harness)["planning"],
        "trigger": action == "prefer_native_plan",
        "changes_host_mode": False, "final_sealed_approval_required": True,
    }
    if result["trigger"]:
        result["guidance"] = (
            "If already in native planning mode, reuse it; otherwise use an advertised and permitted "
            "native entry tool for the read-only design step. Client-only modes are optional: do not "
            "simulate slash commands or interrupt the user merely to switch modes. Reuse the validated "
            "discovery evidence and avoid a second independent plan. Leave native mode through host "
            "controls before GAICA draft writes if those writes are prohibited. If unavailable, "
            "continue with GAICA planning. Native approval never authorizes GAICA execution."
        )
    else:
        result["guidance"] = (
            "Do not enter or re-enter native planning based on status alone. Respect the active host "
            "mode; do not write while it prohibits writes. Follow GAICA's structured plan and sealed approval."
        )
    return result
