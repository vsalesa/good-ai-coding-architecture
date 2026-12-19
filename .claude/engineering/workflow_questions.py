"""Plain-language review questions, written by the controller so the agent shows them instead of rephrasing.

One question per category of required human choices. No category names, ids or file names of the controller in the
text the person reads; the exact ids stay in `ids` for the agent. The agent must not reword or add jargon.
"""
YES = "Yes, that is fine"
CHANGE = "No, I want to change something"

# category -> (title, question). {items} is a plain bullet list built from the controller's own facts.
TEXT = {
    "execution_definition": ("Run these checks?", "To test your code I need to run the following. Is that OK?\n{items}"),
    "external_install": ("Install something new?", "This needs something new installed or downloaded. Is that OK?\n{items}"),
    "architecture": ("How the project is organised", "I plan to organise the project like this. Does that suit you?\n{items}"),
    "scaffold": ("Starting files", "I plan to create the starting files like this. Is that OK?\n{items}"),
    "scope": ("What I will build", "This is what I understood you want built. Is it right?\n{items}"),
    "constraints": ("Limits I will respect", "I will respect these limits. Is that right?\n{items}"),
    "unknowns": ("Things still unclear", "These points are still unclear. Are you fine with how I will handle them?\n{items}"),
    "contract": ("What must keep working", "These behaviours must keep working. Is that right?\n{items}"),
    "tool_selection": ("Tools I will use", "I plan to use these tools. Is that OK?\n{items}"),
    "persistence": ("Where data is kept", "Data will be kept like this. Is that OK?\n{items}"),
    "migration": ("Moving existing things", "This changes how existing things are organised. Is that OK?\n{items}"),
    "high_risk": ("A risky change", "This change carries more risk than usual. Is that OK?\n{items}"),
    "medium_risk": ("A change with some risk", "This change carries some risk. Is that OK?\n{items}"),
    "sensitive_impact": ("A change that touches something sensitive", "This touches something sensitive (security, data or cost). Is that OK?\n{items}"),
    "unknown_impact": ("A change with unclear effects", "I could not tell what this change affects. Is that OK?\n{items}"),
    "security_candidate": ("Safety measures", "These safety measures will be used. Is that OK?\n{items}"),
    "critical_candidate": ("An important design choice", "These important choices will be used. Is that OK?\n{items}"),
}
DEFAULT = ("A choice for you", "Please review this. Is it OK?\n{items}")


def _command(evidence):
    argv = evidence.get("argv") if isinstance(evidence, dict) else None
    if not (isinstance(argv, list) and all(isinstance(a, str) for a in argv)):
        return None
    text = " ".join(argv)
    return text if len(text) <= 110 else text[:107] + "..."  # a long inline script is not readable by a person


def _item(row):
    command = _command(row.get("evidence"))
    if command:
        return f"- {row['label']}: {command}"
    choice = row.get("choice")
    return f"- {row['label']}" + (f": {choice}" if isinstance(choice, str) and choice and len(choice) <= 120 else "")


def plain_questions(review, groups):
    """One plain question per group of `autonomy.question_groups`; `ids` tell the agent what the answer covers."""
    rows = {row["id"]: row for row in review["decisions"]}
    questions = []
    for group in groups:
        title, template = TEXT.get(group["category"], DEFAULT)
        items = "\n".join(_item(rows[i]) for i in group["ids"] if i in rows)
        questions.append({"title": title, "question": template.format(items=items),
                          "options": [{"label": YES, "recommended": True}, {"label": CHANGE, "recommended": False}],
                          "ids": group["ids"]})
    return questions
