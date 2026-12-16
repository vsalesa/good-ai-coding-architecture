# 05 · Exhaustive candidate catalogue

A deterministic queue makes omission visible; a model still has to evaluate applicability and gather trustworthy evidence.

[Architecture atlas](README.md) · [Interactive HTML](catalogue.html) · [Standalone SVG](diagrams/catalogue.svg) · [Graphviz DOT](diagrams/catalogue.dot)

![05 · Exhaustive candidate catalogue block diagram](diagrams/catalogue.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [General standards](catalogue.md#options) — architecture / GoF / data
- [Toolbox + profiles](discovery.md) — language / native tools
- [Agent tracks](agent-systems.md) — AI agents / RAG
- [Catalogue builder](catalogue.md#sources) — stable IDs + hash
- [Discovered options](catalogue.md#extension) — append-only obligations
- [Evaluation draft](evidence.md) — one row per candidate
- [Exact coverage validator](catalogue.md#gate) — missing / duplicate / invalid
- [Automation disposition](automation.md) — every option
- [Planning draft](planning.md) — validated decisions

<a id="sources"></a>
## Catalogue generation

workflow_catalog.build combines general architecture, design, data contracts, quality and discovery rows, cross-stack tools and scaffolds, and tools/patterns/scaffolds for detected plus explicitly chosen profiles. The AI agents / RAG profile appends the research track candidates. Stable IDs are derived from group and name; the catalogue fingerprint binds the configured source set.


<a id="options"></a>
## What is considered

Architecture alternatives include MVC, MVVM, layered, hexagonal/clean, vertical slices, EDA, modular monolith and microservices. Design patterns include Factory, Builder, Singleton, Adapter, Decorator, Facade, Strategy, Observer and Command. Data/API topics include Repository, DTO, CQRS, REST, GraphQL and gRPC. Quality includes SOLID, DRY, KISS and DI. Each is evaluated in context; no pattern is mandatory simply because it appears.


<a id="extension"></a>
## Discovery and decisions

The harness can use add-option for new tools, skills, scaffolds, patterns and protocols during discovery. Existing required obligations cannot be removed or renamed. Every row must have exactly one of APPLY, EVALUATE, REJECT, DEFER or NOT_APPLICABLE plus source, reason, structured argument, evidence and automation assessment; APPLY and EVALUATE also need a next action.


<a id="gate"></a>
## Validation

The validator rejects missing, duplicate or unknown IDs, changes to group/name/reference, invalid dispositions, missing fields and copied argument signatures. Queue order is deterministic. A rejected or irrelevant option still needs an explanation. This proves structural completeness against the configured catalogue, not exhaustive knowledge of the entire world or semantic correctness of each claim.

## Implementation and further reading

- [.claude/engineering/workflow_catalog.py](../../.claude/engineering/workflow_catalog.py)
- [.claude/engineering/toolbox.json](../../.claude/engineering/toolbox.json)
- [.claude/engineering/agent-research-tracks.json](../../.claude/engineering/agent-research-tracks.json)
- [.claude/engineering/references/patterns.md](../../.claude/engineering/references/patterns.md)
- [.claude/engineering/references/scaffolding.md](../../.claude/engineering/references/scaffolding.md)
