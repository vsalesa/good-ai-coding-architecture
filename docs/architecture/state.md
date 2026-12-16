# 14 · State, persistence and data lineage

The persisted record, not model memory, carries the task from discovery through completion and across harness sessions.

[Architecture atlas](README.md) · [Interactive HTML](state.html) · [Standalone SVG](diagrams/state.svg) · [Graphviz DOT](diagrams/state.dot)

![14 · State, persistence and data lineage block diagram](diagrams/state.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Initial inventory](discovery.md#inventory) — file fingerprints / scorecard
- [Evaluation JSON](catalogue.md) — local editable draft
- [Captured evidence](evidence.md#freeze) — normalized rows / digest
- [Plan + backlog](planning.md) — local proposal
- [Sealed task directory](approval.md#seal) — bundle + report pages
- [Human decision](approval.md#human) — exact hashes
- [state.json](state.md#paths) — phase / active / completed
- [Managed tool state](provisioning.md) — local provisioning
- [Final inventory digest](quality.md#final) — COMPLETE record
- [Resume / recovery](recovery.md) — inspect retained state

<a id="paths"></a>
## State locations in an installed project

Governance: .claude/engineering/policy.json, routes.json, toolbox.json, agent-research-tracks.json, engine and installed skills. Human decision: .claude/engineering/decision.json. Strict state: .claude/engineering/workflow/state.json and task directories with bundle.json and report.md/pages. Unsealed evaluation: .hms-state/workflow/evaluation.json. Draft artifacts: .hms-state/audit/plan.json, candidate-evidence.json and automation-backlog.json. Managed tools: .hms-state/tools/.


<a id="lineage"></a>
## Lifecycle of evidence

init captures original inventory and scorecard. Candidate rows reference this baseline and are normalized/hashes captured by plan. seal stores the initial inventory, normalized evaluation, plan, governance and report-page manifest in task bundle; decision binds exact hashes. Every successful slice stores its resulting inventory and command receipts in state. finish records final inventory digest.


<a id="durability"></a>
## Isolation and resumption

State writes use atomic replacement; workflow CLI commands use a lock directory. A crash may leave a stale lock: inspect process status and files before human removal. New sessions inspect status rather than initializing over an active task. .hms-state is intended for local ephemeral drafts/cache; preserve reviewed dossier and appropriate state/history in version control or controlled storage. Do not assume one lock coordinates arbitrary external processes.


<a id="privacy"></a>
## Governance and evidence handling

Review reports, anchors, command output and receipts before sharing or committing: they may expose data, file contents or secrets. Avoid including secrets in source/arguments. Project file inventory is based on policy and tracked/unignored scope, not every file on disk. A task record is evidence of controller activity, not an immutable external audit log.

## Implementation and further reading

- [.claude/engineering/workflow.py](../../.claude/engineering/workflow.py)
- [.claude/engineering/workflow_scope.py](../../.claude/engineering/workflow_scope.py)
- [.claude/engineering/workflow_evidence.py](../../.claude/engineering/workflow_evidence.py)
- [.claude/engineering/dossier_report.py](../../.claude/engineering/dossier_report.py)
- [docs/guide/06-executable-workflow.md](../../docs/guide/06-executable-workflow.md)
