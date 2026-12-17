# GAICA architecture atlas

How Good AI Coding Architecture v0.8 turns an AI coding request into a documented, human-approved, independently verifiable engineering workflow. Select any block to inspect its responsibilities, interfaces, failure modes and source code.

[Architecture atlas](README.md) · [Interactive HTML](index.html) · [Standalone SVG](diagrams/index.svg) · [Graphviz DOT](diagrams/index.dot)

![GAICA architecture atlas block diagram](diagrams/index.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Human reviewer](approval.md) — decisions / oversight
- [AI harness](routing.md) — skills + research
- [Install & adapt](installation.md) — local shared engine
- [Workflow controller](lifecycle.md) — persistent phase machine
- [Discovery & audit](discovery.md) — read-only inventory
- [Candidate catalogue](catalogue.md) — complete obligations
- [Evidence capture](evidence.md) — file anchors / arguments
- [Automation assessment](automation.md) — reuse / persistence
- [Plan & dossier](planning.md) — ordered scoped slices
- [Seal & approval](approval.md) — hash-bound human gate
- [Apply controller](execution.md) — approved operations
- [Tool provisioning](provisioning.md) — pinned recipe executor
- [Independent quality](quality.md) — checks + scorecard
- [Harness adapters](integration.md) — hooks / bridge
- [Durable project state](state.md) — inventory / receipts
- [Agent-system research](agent-systems.md) — 16 research families
- [CI & acceptance](ci.md) — deterministic / opt-in model
- [Failure & recovery](recovery.md) — bounded rework
- [Decision ownership](approval.md#autonomy) — automatic / critical / all
- [UI/UX and design systems](ui-ux.md) — selection / mobile / visual checks

<a id="reading"></a>
## Read the architecture in layers

Start with the context and deployment views. The lifecycle view is the control-flow spine; discovery, catalogue, evidence, automation and planning describe the preimplementation pipeline. Approval is the trust boundary. Execution, provisioning, quality and integration describe the apply pipeline. The state and recovery views explain what survives interruption.

This atlas documents the repository at v0.8.0. It distinguishes implemented mechanisms from harness responsibilities and recommended deployment practices. A project may use the older standalone quality gate, but new installations default to the strict workflow.

GCR Lite is the installed context retrieval layer: full mandatory skills plus bounded canonical reference passages. FTS5/BM25 is the default, with optional QMD vector retrieval and RRF; the workflow and approvals are unchanged. See the GCR walkthrough.


<a id="contract"></a>
## The engineering contract

The harness researches alternatives, interprets requirements, selects design trade-offs and handles approved manual work. Local Python code fixes candidate obligations, validates the matrix, captures evidence, generates report pages, enforces ordered slices and checks final results. The human selects the autonomy policy and owns final authorization; architecture choices may be delegated under that policy. Independent CI helps detect violations; it does not turn the harness into a security sandbox.


<a id="navigation"></a>
## How to use this atlas

Every rectangle in the interactive SVG is a link to the corresponding component or subsection. The numbered navigation is the same architecture library in reading order. Individual SVG and DOT files are available below each diagram. GitHub Markdown readers can use the equivalent text links; open the HTML pages in a browser to activate the SVG links.

On phones and tablets, the atlas presents separate Blocks, Flow and Read screens, with an Atlas home tab and a hamburger menu opening a full-height chapter drawer. Swipe left or right to move to the next or previous chapter while retaining your current view; vertical scrolling and diagram panning remain native. The Flow screen contains an interactive diagram viewer. On compatible Android and iOS browsers, use Add to Home Screen to launch the atlas as a standalone web app; offline support is not provided. The desktop and mobile representations come from the same declared nodes and edges.


<a id="quickstart"></a>
## Start a real task

Install into a disposable project first. Run workflow.py init with the intended profile, inspect status, research every required row, run plan, complete the generated plan, review tools, seal, obtain independent human approval and run. Do not copy sample decisions as evidence. Verify against the actual target checkout and its installed policy.

## Implementation and further reading

- [README.md](../../README.md)
- [docs/guide/06-executable-workflow.md](../../docs/guide/06-executable-workflow.md)
- [docs/guide/08-deterministic-apply-and-persistence.md](../../docs/guide/08-deterministic-apply-and-persistence.md)
- [proposals/GCR-QUICKSTART.md](../../proposals/GCR-QUICKSTART.md)

## Getting started

[Guided Explorer — beginner guide (ES)](gex/index.html) · [GCR Lite — context retrieval (ES)](gcr/index.html)

## All component guides

- [01 · Installation and deployment](installation.md)
- [02 · Skill routing and harness responsibilities](routing.md)
- [03 · Executable lifecycle](lifecycle.md)
- [04 · Discovery, audit and configuration](discovery.md)
- [05 · Exhaustive candidate catalogue](catalogue.md)
- [06 · Candidate evidence and provenance](evidence.md)
- [07 · Deterministic-first and progressive persistence](automation.md)
- [08 · Structured plan and preimplementation dossier](planning.md)
- [09 · Sealing, manifest and human approval](approval.md)
- [10 · Ordered apply and verification](execution.md)
- [11 · Tool provisioning and deterministic transformations](provisioning.md)
- [12 · Quality gate, modularity and scorecards](quality.md)
- [13 · Hooks, portable bridge and enforcement](integration.md)
- [14 · State, persistence and data lineage](state.md)
- [15 · Designing AI agent systems](agent-systems.md)
- [16 · Continuous integration and acceptance](ci.md)
- [17 · Failure modes, rework and resumption](recovery.md)
- [18 · UI/UX and design systems](ui-ux.md)

## Open the interactive portal

Download or clone the repository, then open `docs/architecture/index.html` in a browser. Alternatively serve the docs folder locally:

```bash
python3 -m http.server 8000 --directory docs
```

Then open [http://localhost:8000/architecture/](http://localhost:8000/architecture/). The portal is also ready for static hosting (for GitHub Pages, select main /docs as the publishing source if available). The diagrams require no JavaScript or backend; the optional local mobile app controller provides tabbed views, drawer navigation and chapter swipes. For maintenance, edit `source/atlas.json` and run `python3 tools/build_architecture_docs.py` from the repository root. Graphviz dot is required to regenerate the SVGs, not to read them. Run the same command with `--check` to verify outputs with the same Graphviz version.
