# 02 · Skill routing and harness responsibilities

Skills express engineering disciplines and research behaviours; routing is not itself a hard security boundary.

[Architecture atlas](README.md) · [Interactive HTML](routing.html) · [Standalone SVG](diagrams/routing.svg) · [Graphviz DOT](diagrams/routing.dot)

![02 · Skill routing and harness responsibilities block diagram](diagrams/routing.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [User request](routing.md#router) — new / rework / audit
- [Primary router](routing.md#router) — routes.json
- [Discovery skills](discovery.md) — stack + external skills
- [Superpowers](routing.md#superpowers) — if installed / approved
- [Agent specialist](agent-systems.md) — if domain matches
- [Core engineering skills](quality.md) — modularity / resources
- [Planning / evidence](planning.md) — controller obligations
- [Verification / handover](quality.md) — repeatable human operation

<a id="router"></a>
## Route by intent

The primary good-ai-coding-architecture skill is the entry point. routes.json defines always-for-code skills, named flows for new, rework, audit, resume and gate-failure, and trigger terms. New work routes to discovery, selection, scaffolding and planning; rework adds architecture audit and code rework. Both require modularity, verification and human handover.

After classifying the task, the harness calls GCR context with explicit flow, write applicability, domains and query. Required skills remain complete; exact canonical lookup precedes BM25 and opt-in QMD vsearch plus RRF. Optional evidence is budgeted and attributed; failure falls back to direct canonical reads.


<a id="specialists"></a>
## Discover specialists before planning

The harness inspects local skills, toolkit support, available providers and trusted registries. It searches for stack-specific architectural, testing, migration, domain and security skills, records why each is useful and requests approval before installing external capabilities. Skill discovery is not an implicit permission to execute a downloaded tool.


<a id="superpowers"></a>
## Superpowers collaboration

If installed and approved, use brainstorming for requirements and design alternatives; systematic debugging to establish root cause; planning for implementation slices; test-driven development and verification where relevant. Check availability and record actual evidence. GAICA does not bundle, install or guarantee that Superpowers was invoked.

The agent must not invent a successful brainstorming session. GAICA's deterministic controller and dossier are separate from the external skill's conversational process.


<a id="handover"></a>
## Human-maintainable output

Keep components small, separate presentation, logic, configuration, localization and assets, use contracts at boundaries and avoid unnecessary duplication. Document setup, decisions, contracts and how to operate the application without a model. Avoid enforcing a pattern that creates more complexity than it removes.

## Implementation and further reading

- [.claude/engineering/routes.json](../../.claude/engineering/routes.json)
- [.claude/skills/good-ai-coding-architecture/SKILL.md](../../.claude/skills/good-ai-coding-architecture/SKILL.md)
- [.claude/skills/skill-discovery/SKILL.md](../../.claude/skills/skill-discovery/SKILL.md)
- [.claude/engineering/references/superpowers.md](../../.claude/engineering/references/superpowers.md)
- [proposals/GCR-QUICKSTART.md](../../proposals/GCR-QUICKSTART.md)
