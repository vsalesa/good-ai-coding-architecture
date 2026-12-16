# 06 · Candidate evidence and provenance

A row is not complete because an agent says it checked an option. GAICA captures verifiable local references and freezes the argument before planning.

[Architecture atlas](README.md) · [Interactive HTML](evidence.html) · [Standalone SVG](diagrams/evidence.svg) · [Graphviz DOT](diagrams/evidence.dot)

![06 · Candidate evidence and provenance block diagram](diagrams/evidence.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Candidate row](catalogue.md) — source + decision
- [Task evidence mode](discovery.md#inventory) — locked at init
- [Rework file span](evidence.md#rework) — path / exact lines
- [Greenfield argument](evidence.md#greenfield) — requirement / assumption
- [Capture & verify](evidence.md#rework) — actual bytes / initial hash
- [Structured argument](evidence.md#greenfield) — premise / analysis / tradeoff
- [Row validator](catalogue.md#gate) — both input obligations
- [Candidate evidence JSON](evidence.md#freeze) — digest and receipts
- [Seal / report](approval.md) — freeze reviewed evidence

<a id="rework"></a>
## Rework: anchor to existing artifacts

Each candidate requires at least one substantive inventoried, non-symlink project file. For text, supply a precise range of initial lines (maximum 100 lines per span); the controller reads file bytes, compares SHA-256 to the initial inventory and generates the receipt. Binary/oversized artifacts can use whole-file evidence with an explicit limitation, rather than pretending they have text lines.

Paths must be safe and inside the target. Missing files, invented lines, bootstrap-only metadata, symlinks or changes to original bytes invalidate capture. File hashes show what was read, not that the interpretation or relevance is correct.


<a id="greenfield"></a>
## Greenfield: argument from requirements

Each candidate must include a basis from REQUIREMENT, DESIGN_ASSUMPTION or CONSTRAINT and distinct premise, analysis, tradeoff and conclusion. Rework may also use OBSERVED_PROJECT. Greenfield mode cannot be used to dodge evidence in an existing implementation; a requirements-only repository may explicitly declare greenfield.


<a id="examples"></a>
## Illustrative candidate decisions

For a Python CLI rework, a REJECT decision on MVC could cite an actual command entry point that shows no web/UI request lifecycle, explain the maintenance trade-off and conclude that MVC adds coupling. A greenfield web service could APPLY layered architecture on the stated CRUD requirement while rejecting a separate microservice because the deployment constraint favors one process. These are examples of reasoning, not valid copied evidence; the real file/line or real brief must be supplied.


<a id="freeze"></a>
## Capture and verification

plan writes candidate-evidence.json with normalized evaluation and its digest, plus the planning draft and automation backlog. seal rechecks discovery and rejects changed candidate decisions; the bundle carries the normalized evaluation and initial inventory. Later verified approvals bind the bundle and the report pages. Remote research URLs are not automatically fetched or semantically verified.

## Implementation and further reading

- [.claude/engineering/workflow_evidence.py](../../.claude/engineering/workflow_evidence.py)
- [.claude/engineering/workflow_catalog.py](../../.claude/engineering/workflow_catalog.py)
- [docs/guide/07-candidate-evidence.md](../../docs/guide/07-candidate-evidence.md)
