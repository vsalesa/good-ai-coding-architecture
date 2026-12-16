# 03 · Executable lifecycle

The strict controller is a persisted phase machine, not a suggestion that the agent may reorder.

[Architecture atlas](README.md) · [Interactive HTML](lifecycle.html) · [Standalone SVG](diagrams/lifecycle.svg) · [Graphviz DOT](diagrams/lifecycle.dot)

![03 · Executable lifecycle block diagram](diagrams/lifecycle.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [init](discovery.md) — baseline + mode
- [DISCOVERY](catalogue.md) — matrix complete?
- [PLANNING](planning.md) — structured plan
- [APPROVAL](approval.md) — sealed, not yet approved
- [EXECUTING](execution.md) — start / apply / verify
- [READY](execution.md#slices) — next ordered slice
- [VALIDATION](quality.md) — finish: quality gate
- [COMPLETE](state.md) — final inventory digest
- [Blocked / failed](recovery.md) — inspect and replan

<a id="phases"></a>
## Phase transitions

DISCOVERY: init stores initial inventory, governance, mode and required candidate queue. The harness completes the evaluation draft. plan accepts only a complete validated matrix and enters PLANNING. seal validates the structured scoped plan and generates the sealed bundle and dossier, entering APPROVAL.

APPROVAL: successful hash-bound human review permits start of the first slice. EXECUTING: apply approved operation IDs, then verify approved check IDs. A verified slice advances to READY when another slice remains or VALIDATION when all are complete. finish runs the independent final gate and enters COMPLETE.

run continues existing approved deterministic slices and pauses with MANUAL_REQUIRED if the next slice is manual. Explicit start, apply and verify also operate only on the next/active slice. A failure is not a successful transition; inspect state and receipts. Restart requires a new review.


<a id="interfaces"></a>
## CLI and inputs

The controller lives in .claude/engineering/workflow.py; run it from the installed target root. Example: python3 .claude/engineering/workflow.py init --profile Python. status reports task identity, phase, next and blocking state. tools previews recipes; configure-tools refreshes reviewed tool definitions before sealing. add-option records a discovered option. plan and seal are separate boundaries.

Phase is not an authorization token: approved_bundle checks current decision, task, bundle, report, governance and page manifest; boundary checks inventories and permitted scope. The controller uses atomic JSON replacements and a command lock to avoid concurrent CLI state mutations.


<a id="invariants"></a>
## Invariants

Candidate identities, required rows, evidence mode and initial project input remain fixed through planning. Changes cannot silently alter a sealed contract. Operations and checks are named in policy and must be approved and ordered. Verification records successful checks and exact inventory; no inventory mutations are allowed by verification. Final quality checks must pass before completion.


<a id="decision-policy"></a>
## Autonomy without skipping phases

The review command in PLANNING generates required human questions based on the configured policy. It is not a state transition or approval. Seal binds the ledger; the exact required acknowledgements must accompany the final human approval before EXECUTING.

## Implementation and further reading

- [.claude/engineering/workflow.py](../../.claude/engineering/workflow.py)
- [.claude/engineering/workflow_scope.py](../../.claude/engineering/workflow_scope.py)
- [docs/guide/06-executable-workflow.md](../../docs/guide/06-executable-workflow.md)
- [.claude/engineering/autonomy.py](../../.claude/engineering/autonomy.py)
