"""Plain-language message for the person, derived only from controller facts (templates, no model wording).

Written for someone who has never heard of GAICA: what is happening, what to do, the recommended option
first. Phase names, hashes and command names stay in ``detail`` for the agent and for debugging.
"""


def _option(label, recommended=False):
    return {"label": label, "recommended": recommended}


def render(*, full, stage, status, blocker, counts, active, awaiting_approval, total_slices):
    def message(title, text, options=(), detail=""):
        return {"title": title, "text": text, "options": list(options), "detail": detail}

    if status == "COMPLETE":
        done = counts["slices"]["completed"] if counts.get("slices") else 0
        return message("All done", f"The work is finished: {done} steps completed and checked. Nothing is waiting for you.")
    if status == "BLOCKED" and blocker:
        text = str(blocker)
        if text.startswith("Out-of-scope or unapproved changes:"):
            files = text.split(":", 1)[1].strip()
            return message("I stopped: some files were not in the plan",
                           f"I stopped because {files} changed but were not part of the approved plan. "
                           "This happens when something new is created or edited that you did not approve.",
                           [_option("Add them to the plan (recommended if they are yours)", True),
                            _option("Remove the changes"), _option("Go back to the last good point")], text)
        if "GAICA_METRICS" in text or "metric" in text.lower():
            return message("The tests ran, but I can't prove what they covered",
                           "The tests ran but did not report which cases passed, so I can't prove the plan was followed.",
                           [_option("Use the standard test runner (recommended)", True), _option("Show me the problem")], text)
        return message("I stopped because something needs fixing",
                       "I hit a problem I can't solve on my own. Nothing was changed beyond what you approved. "
                       "The technical details are saved for the assistant to work through.",
                       [_option("Let the assistant try to fix it", True), _option("Show me the details")], text)
    if status == "AWAITING_APPROVAL" or awaiting_approval:
        steps = f"{total_slices} steps" if total_slices else "the steps"
        return message("The plan is ready for your approval",
                       f"I will not change anything until you approve. In short: {steps}, each checked by tests "
                       "before the next one starts. If anything differs from what you approved, I stop and ask you again.",
                       [_option("Approve", True), _option("Change something"), _option("Cancel")],
                       "run workflow.py approve; the native Yes prompt shows the plan")
    if stage == "DISCOVERY":
        confirmation = full.get("mode_confirmation")
        if confirmation:
            proposed = confirmation.get("proposed", "greenfield")
            options = [_option("Existing project", proposed == "rework"), _option("New project", proposed != "rework")]
            options.sort(key=lambda o: not o["recommended"])
            suggestion = "an existing project" if proposed == "rework" else "a new project"
            return message("One quick question",
                           f"Is this a brand-new project, or do you want to change code that already exists here? I suggest: {suggestion}.",
                           options, "workflow.py confirm-mode greenfield|rework")
        if not full.get("facets_answered"):
            return message("A few quick questions",
                           "So I don't waste time on things you don't need, tell me if the project will have: a user interface, "
                           "a database, a web or network API, background or event processing, or several separate services. "
                           "A simple 'no' to each is fine for a small project.",
                           [_option("Answer the questions (recommended)", True), _option("Skip, decide for me")],
                           "workflow.py confirm-facets --facet ui=yes|no ...")
        candidates = counts.get("candidates") or {}
        done = candidates.get("completed")
        total = candidates.get("total")
        progress = f" So far {done} of {total} are reviewed." if done is not None and total is not None else ""
        return message("Getting your project ready",
                       "I'm checking which design ideas and tools could help your project." + progress +
                       " You don't need to do anything right now.")
    if stage == "PLANNING":
        return message("Writing the plan", "I'm turning the review into a step-by-step plan. You don't need to do anything yet; I'll ask you to approve it when it's ready.")
    slices = counts.get("slices") or {}
    done, total = slices.get("completed"), slices.get("total")
    where = f" ({done} of {total} steps done)" if done is not None and total is not None else ""
    if active:
        return message("Working on your project", f"I'm building the next step{where}. Each step is checked by tests before I move on.")
    return message("Ready to build", f"The plan is approved{where}. I'll start with the first step.")


def as_text(message):
    """Plain text for any harness: title, sentence, numbered options with the recommended one marked."""
    lines = [message["title"], "", message["text"]]
    for number, option in enumerate(message["options"], 1):
        lines.append(f"{number}. {option['label']}" + (" (recommended)" if option["recommended"] else ""))
    return "\n".join(lines)
