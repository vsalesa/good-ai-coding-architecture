# 07 · Deterministic-first and progressive persistence

Prefer existing, repeatable machine-executable mechanisms over ad hoc generation; do not pretend exploratory reasoning is deterministic.

[Architecture atlas](README.md) · [Interactive HTML](automation.html) · [Standalone SVG](diagrams/automation.svg) · [Graphviz DOT](diagrams/automation.dot)

![07 · Deterministic-first and progressive persistence block diagram](diagrams/automation.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Every candidate](catalogue.md) — automation status
- [Existing / partial](automation.md#assessment) — identify exact capability
- [No existing tool](automation.md#persistence) — bounded-task assessment
- [REUSE](provisioning.md) — reviewed recipe / command
- [PERSIST](automation.md#persistence) — contract + fixtures
- [HARNESS / DEFER](execution.md#manual) — document reason
- [Persistence backlog](automation.md#promotion) — proposed, not built
- [Human-led promotion](automation.md#promotion) — separate test / approval
- [Scoped plan](planning.md) — explicit decision

<a id="assessment"></a>
## Assess every option

Automation status is EXISTING, PARTIAL, NONE or NOT_APPLICABLE. Disposition is REUSE, PERSIST, HARNESS, DEFER or NOT_APPLICABLE. EXISTING/PARTIAL require a named existing tool; NONE cannot claim an existing tool. REUSE is valid only when existing capability is present. A selected tool/scaffold cannot evade deterministic capability assessment by marking it not applicable.


<a id="persistence"></a>
## When no deterministic mechanism exists

Evaluate whether a bounded repeated activity can be externalized into a CLI, library, codemod, generator, validator, workflow, ruleset, test fixture, retrieval index or reusable skill. PERSIST requires artifact type, bounded task, contract, fixtures, promotion criteria and human oversight. The controller generates a backlog with PROPOSED_NOT_IMPLEMENTED, not executable commands or claims of reliability.


<a id="promotion"></a>
## Progressive decoupling model

A recommended future team practice is to observe repeated model work, define typed inputs/outputs, implement a reusable artifact in a separately approved slice, test it with representative and holdout cases, measure regressions, and promote only with human review. Keep fallback/review for uncertainty. This is the progressive removal of human/model scaffolding; GAICA records the opportunity but does not automatically implement or promote it.


<a id="apply"></a>
## Apply consequence

For repeatable work choose a reviewed native generator or codemod rather than generate bespoke scripts. Register pinned operations and checks, inspect dry-run/preview, and request approval. Manual work is appropriate when no suitable artifact exists; explain scope, rollback and test. A reusable skill is not necessarily a deterministic executable.

## Implementation and further reading

- [.claude/engineering/automation_assessment.py](../../.claude/engineering/automation_assessment.py)
- [.claude/engineering/workflow_draft.py](../../.claude/engineering/workflow_draft.py)
- [.claude/skills/deterministic-tooling/SKILL.md](../../.claude/skills/deterministic-tooling/SKILL.md)
- [docs/guide/08-deterministic-apply-and-persistence.md](../../docs/guide/08-deterministic-apply-and-persistence.md)
