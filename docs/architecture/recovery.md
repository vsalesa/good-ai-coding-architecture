# 17 · Failure modes, rework and resumption

Fail closed at defined controller boundaries, diagnose the actual failure, and preserve the ability to hand off a task without model memory.

[Architecture atlas](README.md) · [Interactive HTML](recovery.html) · [Standalone SVG](diagrams/recovery.svg) · [Graphviz DOT](diagrams/recovery.dot)

![17 · Failure modes, rework and resumption block diagram](diagrams/recovery.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Controller / gate failure](quality.md) — actual reason + receipts
- [status + Git diff](recovery.md#triage) — inspect persisted state
- [Missing / invalid evidence](recovery.md#research) — correct draft
- [Hash / scope mismatch](recovery.md#approval) — restore or new review
- [Command / check error](recovery.md#apply) — inspect side effects
- [Retry budget / escalation](recovery.md#apply) — human intervention
- [Resume permitted phase](recovery.md#resume) — same task if valid
- [Replan / new task](approval.md) — fresh independent approval
- [Verified handover](quality.md#final) — state + tests + risks

<a id="triage"></a>
## First inspection

Run workflow.py status in the target root. Identify active task/phase, next slice and recorded operation or check receipts. Inspect actual inventory and Git diff before changing anything. Do not restart a task, clear state, edit approved hashes or broaden path scopes simply to make a check pass.


<a id="research"></a>
## Discovery/planning failures

Missing candidate: complete that row, do not delete catalogue entries. Invalid evidence: re-open the actual initial file and supply a valid span or explain legitimate greenfield assumptions; if initial files changed restore baseline or restart and review. Missing automation disposition: choose and justify REUSE/PERSIST/HARNESS/DEFER/NOT_APPLICABLE. Invalid plan: correct scope, order or check IDs before seal.


<a id="approval"></a>
## Approval or integrity failure

Review reported hash mismatch, governance change or missing/changed dossier page. Restore exact approved files only if this is genuinely the intended plan, otherwise restart discovery/replan and obtain new independent approval. Never forge approval fields or overwrite a sealed report to match new code.


<a id="apply"></a>
## Operation/check failure

Examine receipt output and actual side effects. Run only a permitted retry after correction/restoration; if the bounded retry limit is reached, stop for human intervention/replan. Out-of-scope change, tool receipt mismatch or verification mutation blocks progression. Use the reviewed rollback strategy; the controller is not a transactional rollback engine.


<a id="resume"></a>
## Resume and handover

In a new session load the router/resume context, run status, inspect dossier and pending violations and continue the next permitted action. For MANUAL_REQUIRED, explicitly start the approved manual slice, edit scoped files, verify, then resume run. At COMPLETE, share actual changes, remaining risks, executed check results, startup instructions and open persistence proposals. If new work is needed start a new task.

## Implementation and further reading

- [.claude/engineering/workflow.py](../../.claude/engineering/workflow.py)
- [.claude/engineering/hooks.py](../../.claude/engineering/hooks.py)
- [.claude/skills/code-rework/SKILL.md](../../.claude/skills/code-rework/SKILL.md)
- [.claude/skills/human-handover/SKILL.md](../../.claude/skills/human-handover/SKILL.md)
- [docs/guide/06-executable-workflow.md](../../docs/guide/06-executable-workflow.md)
