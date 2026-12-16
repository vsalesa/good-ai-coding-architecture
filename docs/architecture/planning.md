# 08 · Structured plan and preimplementation dossier

The preimplementation report is a reviewable artifact generated from structured inputs; the harness must complete substantive architecture and behavior decisions before sealing.

[Architecture atlas](README.md) · [Interactive HTML](planning.html) · [Standalone SVG](diagrams/planning.svg) · [Graphviz DOT](diagrams/planning.dot)

![08 · Structured plan and preimplementation dossier block diagram](diagrams/planning.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Validated evaluation](evidence.md) — catalogue + evidence
- [Automation backlog](automation.md) — reuse / proposals
- [workflow_draft](planning.md#draft) — structured template
- [Harness completes plan](planning.md#slices) — design + behavioral contracts
- [Reviewed tool policy](provisioning.md) — operations / checks
- [Plan validator](planning.md#slices) — ordered scopes / checks
- [Dossier renderer](planning.md#dossier) — index + bounded pages
- [Human review](approval.md) — seal + decision
- [Decision review](approval.md#autonomy) — required questions / ledger

<a id="draft"></a>
## Deterministic draft

workflow_draft.generate copies selected candidate and architecture decisions into the plan template, including tool choices, patterns and alternatives. It creates placeholders for goal, target/current graph, constraints, contracts, change slices, tests, rollback and skill research. The harness fills these using research, not a second custom report generator. Greenfield current-state text is generated from mode.


<a id="slices"></a>
## Plan structure

Describe current and target architecture nodes/edges and their evidence; state goals, non-goals, constraints, unknowns, design choices and alternatives; record specialist skills and Superpowers observations. Define behavior contracts with baseline/test, a dependency-ordered change list with exact paths or directory scopes, method, operation IDs, check IDs, risk, verification and rollback. Every strict slice needs at least one executable check; deterministic slices also require approved operation IDs.


<a id="dossier"></a>
## Readable multi-page report

The renderer produces a linked index and thematic pages for architecture, plan, execution, evidence and persistence, with candidate pages capped at eight rows per page. Current and target diagrams, scorecard measures and planned risk/method distributions communicate design and expected work; they are not measured post-change results. Report content comes from one structured plan and normalized candidate rows.


<a id="review"></a>
## Review sequence

Inspect the index first, then architecture and major changes, then each candidate evidence page and automation backlog. Check planned commands and risks, check behavioral tests and rollback. Ask questions and revise before seal; after seal, changed assumptions or scope require a new review, not editing an approved report page.


<a id="decision-review"></a>
## Review questions and delegated choices

Inspect workflow.py autonomy before discovery. Complete the plan with risk and impact tags; run workflow.py review to produce and inspect the full decision ledger before sealing. Present the human-required choices in batches; delegated decisions remain available for review. The sealed dossier and exact acknowledgement gate make the consultation policy enforceable at execution.

## Implementation and further reading

- [.claude/engineering/workflow_draft.py](../../.claude/engineering/workflow_draft.py)
- [.claude/engineering/plan_report.py](../../.claude/engineering/plan_report.py)
- [.claude/engineering/dossier_report.py](../../.claude/engineering/dossier_report.py)
- [.claude/engineering/templates/preimplementation-plan.json](../../.claude/engineering/templates/preimplementation-plan.json)
- [examples/preimplementation-report.md](../../examples/preimplementation-report.md)
- [.claude/engineering/autonomy.py](../../.claude/engineering/autonomy.py)
