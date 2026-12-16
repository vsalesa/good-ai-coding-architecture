# 12 · Quality gate, modularity and scorecards

The independent gate evaluates real project files and approved executable checks. Architectural judgement and behavior need more than starter rules.

[Architecture atlas](README.md) · [Interactive HTML](quality.html) · [Standalone SVG](diagrams/quality.svg) · [Graphviz DOT](diagrams/quality.dot)

![12 · Quality gate, modularity and scorecards block diagram](diagrams/quality.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Current project files](state.md) — tracked scope / text
- [Starter rule scanner](quality.md#rules) — inline / literals / boundaries
- [Approved executable checks](quality.md#contracts) — tests / lint / contracts
- [Workflow & approval](approval.md) — integrity / completion
- [Independent quality gate](quality.md#final) — PASS / blocked / fail
- [Before/after scorecard](quality.md#scorecards) — raw / effective findings
- [Independent CI](ci.md) — gate outside harness
- [Rework / intervention](recovery.md) — not a pass
- [Frontend design evidence](quality.md#frontend) — sealed contract / final receipts

<a id="rules"></a>
## Starter enforcement

quality.py scans supported text files for selected baseline violations such as inline HTML event handlers/styles, literal UI text and configured Python forbidden imports. File/function line thresholds are review signals rather than universal design limits. Blocking findings have fingerprints; baseline/legacy handling must be reviewed. Externalizing text, styles, assets and configuration supports maintenance but cannot be reduced to one universal regex.


<a id="contracts"></a>
## Behavior and architecture tests

Use native lint/format/check tools, unit/integration/contract tests, type checking and characterisation fixtures. Add dependency-boundary or architecture tests where appropriate (e.g. import restrictions or module boundaries). For an existing UI preserve visible behaviors, accessibility and navigation as contracts. For API migration test requests, schemas and errors. Store approved check IDs in each slice.


<a id="scorecards"></a>
## Before/after evidence

scorecard captures scanned file counts/lines, raw and effective blocking findings, review findings and largest files along with inventory and configuration. Compare compatible baseline and end snapshots; changes in rule/policy scope can invalidate comparisons. A smaller file count or fewer lines is not proof of maintainability, and a baseline scan does not execute behavior tests.


<a id="final"></a>
## Final gate

Strict check verifies human approval, sealed workflow, completion and inventory/receipts as applicable, applies starter checks and runs configured commands when appropriate. finish invokes independent assess without requiring COMPLETE yet, verifies stable inventory and approved dossier, then writes the final digest. CI should invoke the standalone check independently of the agent's claim. Validator exceptions/failures are not passes.


<a id="frontend"></a>
## Frontend design contract and visual evidence

Detected frontend profiles require evaluated design-system selection and a sealed design contract. The contract maps design tokens, accessibility, responsive layout, interaction and visual regression to approved executable checks.

The finish controller reruns mapped checks against the final inventory and validates successful receipts bound to its digest. These receipts do not prove semantic screenshot quality or real-device coverage.


<a id="metrics"></a>
## Quantitative verification and trust boundaries

The optional metric contract defines numeric acceptance thresholds before implementation. Approved collectors emit GAICA_METRICS records; the deterministic evaluator rejects malformed, missing, duplicate or out-of-range observations.

Final receipts bind inventory, approved command and sealed task context. Optional collector provenance pins a project-relative executable by SHA-256. These controls assume a trusted local runner; independent authenticated evidence and interpreter/dependency isolation remain future work. The engine is intended for reuse across domain profiles.

## Implementation and further reading

- [.claude/engineering/quality.py](../../.claude/engineering/quality.py)
- [.claude/engineering/scorecard.py](../../.claude/engineering/scorecard.py)
- [.claude/engineering/policy.json](../../.claude/engineering/policy.json)
- [.claude/skills/modular-development/SKILL.md](../../.claude/skills/modular-development/SKILL.md)
- [.claude/skills/resource-externalization/SKILL.md](../../.claude/skills/resource-externalization/SKILL.md)
- [.claude/skills/verification/SKILL.md](../../.claude/skills/verification/SKILL.md)
- [.claude/engineering/design_contract.py](../../.claude/engineering/design_contract.py)
- [.claude/engineering/visual_evidence.py](../../.claude/engineering/visual_evidence.py)
- [docs/guide/frontend-design.md](../../docs/guide/frontend-design.md)
- [.claude/engineering/verification_quality.py](../../.claude/engineering/verification_quality.py)
- [docs/verification-trust-model.md](../../docs/verification-trust-model.md)
