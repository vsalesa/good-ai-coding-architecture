# 04 · Discovery, audit and configuration

Separate observation from interpretation. For an existing codebase, preserve the pre-change baseline before proposing any architecture migration.

[Architecture atlas](README.md) · [Interactive HTML](discovery.html) · [Standalone SVG](diagrams/discovery.svg) · [Graphviz DOT](diagrams/discovery.dot)

![04 · Discovery, audit and configuration block diagram](diagrams/discovery.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Existing project / ZIP](discovery.md#audit) — or new brief
- [configure.py](discovery.md#inventory) — local signals
- [Read-only audit](discovery.md#audit) — components / behavior
- [Inventory + scorecard](state.md) — baseline / fingerprints
- [Skill / tool research](routing.md#specialists) — external evidence
- [Candidate queue](catalogue.md) — detected + selected
- [Evidence obligations](evidence.md) — rework / greenfield

<a id="inventory"></a>
## Local inventory

configure.py collects profile indicators from manifests and files, dependency/tool indicators, local skill paths and stack-specific research queries. It is read-only and does not run application code, install tools, verify installed versions or crawl the Internet. The strict init takes the inventory used for scope/evidence and captures the initial scorecard and governance fingerprints.

For an extracted ZIP, work in a separate reviewed directory; verify archive contents, initialize a repository where the harness requires it, and select the target root. Avoid accidentally including unrelated personal files or credentials. Directories covered by ignore and policy exclusions are not proof that all filesystem content is monitored.


<a id="audit"></a>
## Architecture and behavior audit

Map existing components and dependencies, entry points, UI/text/config coupling, data contracts, security and behaviors to preserve. Use AST tools, compiler diagnostics, lint and tests where suitable rather than relying solely on model inspection. Characterization tests establish behavior; a static scorecard alone cannot prove equivalence.

In greenfield mode document requirements, assumptions and constraints. Auto mode derives from substantive inventory; explicit greenfield cannot bypass existing implementation artifacts. Do not invent a legacy architecture for an empty project.


<a id="research"></a>
## External research

Identify native framework starters, migrations, codemods, official patterns, tool versions and related skills. For a Python web service, compare uv init/PyPA layout, relevant framework starter, Cookiecutter or Copier; for Java consider Maven Archetypes, Spring Initializr and Gradle Build Init. Select relevant options with citations, source review, tests and trade-offs, not popularity.


<a id="outputs"></a>
## Expected outputs

Stable project inventory, baseline scorecard, detected/selected profiles, evidence mode, architecture map, behavior contracts, unknowns, candidate queue and research obligations. Discovery must precede application changes; configuration is not authorization to install packages or transform files.

## Implementation and further reading

- [.claude/engineering/configure.py](../../.claude/engineering/configure.py)
- [.claude/engineering/workflow_scope.py](../../.claude/engineering/workflow_scope.py)
- [.claude/engineering/scorecard.py](../../.claude/engineering/scorecard.py)
- [.claude/skills/architecture-audit/SKILL.md](../../.claude/skills/architecture-audit/SKILL.md)
- [docs/guide/02-configure-and-plan.md](../../docs/guide/02-configure-and-plan.md)
