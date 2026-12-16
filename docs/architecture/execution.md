# 10 · Ordered apply and verification

Execute the reviewed plan, not an improvised sequence of edits. Scope and inventory are checked at each controller boundary.

[Architecture atlas](README.md) · [Interactive HTML](execution.html) · [Standalone SVG](diagrams/execution.svg) · [Graphviz DOT](diagrams/execution.dot)

![10 · Ordered apply and verification block diagram](diagrams/execution.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Approved bundle](approval.md) — rechecked every action
- [start next slice](execution.md#slices) — check scope / order
- [Slice method](execution.md#manual) — deterministic or manual
- [apply](execution.md#automatic) — approved operation IDs
- [Manual intervention](execution.md#manual) — only approved scope
- [verify](quality.md) — checks + inventory
- [Completed slice](state.md) — operations / checks / hash
- [READY / VALIDATION](lifecycle.md) — next or finish
- [Failure / bounded rework](recovery.md) — restore or replan

<a id="slices"></a>
## Slice structure and order

A change slice has stable ID, dependency relationships, exact file paths or directories ending /, method, operation IDs, check IDs, contracts and rollback. start opens only the next planned slice. The controller compares current inventory against the initial or last verified snapshot and allows changed paths only in active approved scope. Governance and dossier are separately checked.


<a id="automatic"></a>
## Automatic deterministic work

run loops through approved slices. For a deterministic slice, start then apply approved operations by ID, record exit/output and validate receipts, then verify approved checks. Once checks pass and did not mutate the inventoried project, commit the completed slice record with inventory and receipts. Continue to the next slice or VALIDATION; finish runs the independent quality gate.


<a id="manual"></a>
## Manual work or exception

run returns MANUAL_REQUIRED rather than inventing code for a manual slice. A harness/human starts the named slice, changes only the permitted scope and runs verify. If the slice has approved operations they must be applied before verification. Manual does not mean untested, unlimited or outside governance.


<a id="failure"></a>
## Failures and retry

Inspect last_attempt and exact command output; failed commands do not mark a slice verified. The policy max_rework limits unsuccessful operation/verification attempts (default 3); successful apply resets the counter for verification. A failed operation may have side effects: inspect actual state and recover explicitly, do not assume transactional rollback. Changes outside permitted scope block progress and may require restoration or a newly approved plan.

## Implementation and further reading

- [.claude/engineering/workflow.py](../../.claude/engineering/workflow.py)
- [.claude/engineering/workflow_scope.py](../../.claude/engineering/workflow_scope.py)
- [.claude/engineering/tool_operations.py](../../.claude/engineering/tool_operations.py)
- [docs/guide/06-executable-workflow.md](../../docs/guide/06-executable-workflow.md)
