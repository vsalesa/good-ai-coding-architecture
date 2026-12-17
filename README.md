# Good AI Coding Architecture (GAICA) — v0.8

**Build software that a human can understand, maintain, test and extend after the AI has gone.**

GAICA is a multi-harness engineering kit: 26 routed Agent Skills, a referenced scaffolding and architecture catalogue, durable approvals, a standalone quality gate, optional lifecycle hooks and a bounded rework workflow and an executable state machine for exhaustive candidate review. It is not another giant prompt; its shared rules and evidence live in your project.

## New to GAICA? Guided Explorer

[Start the Guided Explorer (Spanish)](https://vsalesa.github.io/good-ai-coding-architecture/architecture/gex/) — install and use GAICA skills, choose from 20 beginner use cases, try illustrative decisions and recommendations, and inspect progressively more technical details. These examples do not execute commands or grant authorization.

## Context retrieval (GCR Lite)

GCR is included in GAICA main. Installation automatically builds a project-local SQLite FTS5/BM25 index; optional QMD vector retrieval combines with BM25 using RRF. Mandatory skills remain complete and approval gates unchanged. Use the [GCR quickstart](proposals/GCR-QUICKSTART.md) or [GCR illustrated walkthrough](https://vsalesa.github.io/good-ai-coding-architecture/architecture/gcr/). QMD is opt-in; verified hybrid retrieval does not establish better answers or measured LLM token savings.

## Interactive architecture atlas

[Open the interactive atlas online](https://vsalesa.github.io/good-ai-coding-architecture/architecture/) · [Architecture source and Markdown guides](docs/architecture/README.md) — **18 detailed component views and 18 linked SVG block diagrams**, from the overall architecture to installation, skill routing, discovery, candidate evidence, approval, ordered execution, managed tooling, quality, hooks, persistence, agent systems, CI and recovery.

![GAICA architecture component map](docs/architecture/diagrams/index.svg)

Open `docs/architecture/index.html` in a browser after cloning or downloading the repository to make every diagram block clickable. The online atlas automatically adapts to phones and tablets with separate Blocks, Flow and Read screens, a fixed bottom navigation bar, a hamburger chapter drawer and horizontal chapter swipes that preserve the selected view. The complete interactive diagram is available in the Flow screen. On compatible Android and iOS browsers, add the atlas to your home screen to open it in a standalone window. The atlas is a web app, not a native APK or IPA, and does not provide offline support. Its GitHub-readable Markdown pages provide equivalent text links. SVG and editable Graphviz DOT sources are checked in, with a reproducible builder. The [illustrated field manual](docs/guide/README.md) remains the step-by-step how-to.

## Declarative architecture atlas (GDE)

The new [top-down architecture atlas](https://vsalesa.github.io/good-ai-coding-architecture/architecture/gde/) uses a reusable JSON-driven documentation tool, with clickable structural and flow views built from the same card renderer. The original atlas remains available during the migration. Build locally with `python tools/build_gde_atlas.py` and open `docs/architecture/gde/index.html`. See the [architecture-documentation skill](.claude/skills/architecture-documentation/SKILL.md) for arbitrary projects. The published GDE view becomes available after this increment passes CI and Pages deployment.

## Documentation definition of done

GitHub Pages is the published form of GAICA's official documentation, not a separate deliverable. Every development increment must synchronize relevant guides, skills, routing, contracts, architecture diagrams, atlas and changelog with the implementation. Prefer reproducible generation from canonical sources over manual duplication.

Before declaring an increment complete, validate tests and documentation, publish the reviewed documentation through the configured Pages deployment, and verify the live site reflects the intended revision, including desktop and mobile navigation. Distinguish implemented, tested and pending capabilities. Record the deployed revision and verification evidence. A successful code CI alone does not establish documentation completion.

This is a mandatory maintainer rule; automated enforcement and deployment verification are pending. Do not bypass branch review or publish unvalidated claims to satisfy this rule.

## Frontend design and native mobile

GAICA requires evaluated design-system selection and a sealed design contract for detected frontend profiles. The contract maps design tokens, accessibility, responsive layout, interaction and visual regression to approved executable checks. See the [frontend engineering guide](docs/guide/frontend-design.md) for scope and verification boundaries.

## Try it first

Run a real, disposable demonstration of the legacy approval/rework gate. For the strict v0.6 controller, run the integration fixtures described in the executable workflow guide. No model, API key, account or existing project is required (Python 3.10+ and Node/npm for the npx option).

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica demo
```

Or clone the repository and run `python3 tools/demo_quality_gate.py`. Expected output includes:

```text
Gate: BLOCKED — Human architecture/scaffolding approval missing.
Callback pre_tool: deny
Demo-only human approval recorded.
Callback pre_tool: deny
Callback post_tool: rework
Gate: FAIL — WEB-INLINE-EVENT, WEB-INLINE-STYLE, WEB-LITERAL-UI
Callback stop: rework
New session restored the unresolved violation.
Callback stop: continue
Gate: PASS
```

The demo uses real Python validators and simulated lifecycle events. It removes its temporary project afterward; it does not prove that a live model or native hook integration is compliant. The full output and interpretation are in the [quality gate walkthrough](examples/quality-gate-demo.md).

For opt-in tests with a real agent, see [live-agent testing in GitHub Actions](docs/live-agent-testing.md) and the [manual Codex smoke template](examples/live-codex-smoke.yml). No API credentials or billable live trial are enabled by default.

## Install in your project

Choose **one** of these distribution methods. All methods use the same project-local engine and policy.

### Option A — Claude Code plugin

Register the marketplace and install the plugin in Claude Code:

```bash
claude plugin marketplace add vsalesa/good-ai-coding-architecture
claude plugin install good-ai-coding-architecture@gaica
claude plugin list
```

Then open your target project in Claude Code and explicitly invoke:

```text
/good-ai-coding-architecture:gaica-setup
```

The setup skill asks you to review a project installation, dry-run and select optional hooks. Installing the plugin makes the skills discoverable; it **does not** install project governance or enable global hooks. The project installer is still required. Plugin skill names are namespaced; once the project is installed, you can invoke its local router or the namespaced plugin equivalent.

### Option B — npx (any supported harness)

From your target project root:

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness codex --dry-run
```

Review the source and planned changes; then repeat without `--dry-run`. Replace `codex` with your profile. Add `--enable-hooks` for reviewed Claude/Codex hooks and/or `--github-ci` for an independent GitHub Actions gate. Python 3.10+ is still required; npx runs the same Python installer, not a second implementation.

### Option C — Git clone / ZIP (no Node required)

```bash
git clone https://github.com/vsalesa/good-ai-coding-architecture.git
cd good-ai-coding-architecture
python3 install.py --target /path/to/your/project --harness claude --dry-run
python3 install.py --target /path/to/your/project --harness claude --enable-hooks --github-ci
```

Prefer a reviewed commit instead of an unpinned moving branch for shared environments. Download an archive from [GitHub](https://github.com/vsalesa/good-ai-coding-architecture/archive/refs/heads/main.zip) if Git is unavailable, extract it outside the target, and run the same installer. Hook commands require a compatible shell; Codex needs a Git repository.

### Option D — Agent Skills manager (bootstrap only)

With the [open skills CLI](https://github.com/vercel-labs/skills), install the self-contained setup skill for your selected agent:

```bash
npx skills add vsalesa/good-ai-coding-architecture --skill gaica-setup
```

This imports the setup guidance for existing skill managers. Ask your agent to run the setup skill; copy-only installation of individual governance skills is not a full GAICA installation. Use Option B or C to install the shared engine, references, policy and any supported hooks.

| Harness | Profile | Project instructions | Native hooks installed on opt-in |
|---|---|---|---|
| Claude Code | `claude` | `CLAUDE.md` | Yes |
| Codex | `codex` | `AGENTS.md` | Yes |
| GitHub Copilot | `copilot` | `.github/copilot-instructions.md` | No |
| Gemini CLI | `gemini` | `GEMINI.md` | No |
| OpenCode | `opencode` | `AGENTS.md` | No |
| Cursor | `cursor` | `AGENTS.md` (explicit skill load if needed) | No |
| Other/custom | `generic` | Custom paths supported | JSON bridge integration |

For multiple profiles, repeat `--harness` or use `--harness all`. Install only what you use to avoid duplicate skill discovery. See the [complete installation and compatibility guide](docs/harnesses.md), including custom paths and callbacks.

### Updating an existing project installation (0.8.1+)

Run the installer from the reviewed new version against the same project directory. It detects the installed manifest (or older marker-based installation), preserves existing profiles when no `--harness` is provided, and recognizes known historical GAICA file hashes. It prints the old and new version; for legacy installs without a manifest, the exact old version may be unknown.

```bash
python3 install.py --target /path/to/your/project --dry-run
python3 install.py --target /path/to/your/project
```

Only known unmodified managed files are replaced automatically; unknown or locally edited files block the upgrade for manual review. Policy, decisions, baseline, application code, workflow evidence and user instructions outside the managed block are retained. The installer stores its manifest and backups under `.hms-state/installer/`, rolls back written configuration files on handled installation failures and rejects downgrades and active workflows. Close the agent and complete or deliberately archive an unfinished workflow before upgrading. Existing sealed approvals remain historical; changed governance requires fresh review. Reindexing refreshes GCR; optional QMD and hook permissions are not automatically expanded. Recovery is not a full database or crash-transaction guarantee.

Claude Code: when the user actually needs to select alternatives, the installed router and native hook reminder require `AskUserQuestion`, with related choices grouped and delegated decisions omitted. Other hosts retain their native interaction mechanisms. If the tool is unavailable, the agent reports it and falls back to concise text; the final independent approval gate is unchanged. Prompt/hook guidance cannot prove that every natural-language selection used the tool.

## Enforced workflow (v0.8)

New installations enable the strict workflow by default. The harness independently researches relevant options; the controller generates the required catalogue and refuses to progress if any individual candidate is missing or unjustified. It does **not** substitute a deterministic algorithm for technical judgement.

```bash
python3 .claude/engineering/workflow.py init --profile "Python"
python3 .claude/engineering/workflow.py status
# Research and populate .hms-state/workflow/evaluation.json
python3 .claude/engineering/workflow.py plan
# Draft scoped plan; run seal; wait for human approval of exact hashes.
python3 .claude/engineering/workflow.py seal
# After human approval: execute approved deterministic slices until manual work or completion
python3 .claude/engineering/workflow.py run
```

### Configurable decision autonomy

Choose `automatic` (delegate routine and configurable choices), `critical` (default; ask significant choices) or `all` (ask every recorded decision). The human owns the `autonomy` object in the project policy and may override configurable categories with `ask`/ `delegate`.

```bash
python3 .claude/engineering/workflow.py autonomy
# After completing the validated plan draft:
python3 .claude/engineering/workflow.py review
```

Security-sensitive/uncertain or high-risk changes, migrations, tool provisioning and exact executable definitions remain non-delegable. Every mode still requires final exact human approval; the approval must acknowledge the required decision IDs and ledger digest. Delegated decisions also remain inspectable in the sealed bundle. See [decision autonomy guide](docs/guide/09-decision-autonomy.md).

### Mandatory evidence for every option

The controller fixes `rework` or `greenfield` mode at initialization from the initial inventory (a new project containing only brief/metadata files can explicitly declare `--mode greenfield`). Every decision, including NOT_APPLICABLE, requires a structured, candidate-specific argument. For rework, every candidate also requires at least one real, inventoried project-file anchor: exact line range for text, whole-file fingerprint with an explicit limitation for non-text/oversized artifacts. GAICA generates SHA-256 receipts from original file bytes, rejects missing/imaginary/out-of-range anchors and freezes the evidence before planning. It does not merely accept the harness's claimed hash or prove the interpretation is correct.

See [the evidence examples and gate](docs/guide/07-candidate-evidence.md).

### Deterministic apply and progressive persistence

Register newly discovered tools without dropping required catalogue entries. Every candidate must assess existing deterministic capabilities or whether a repeatable operation can be externalized into a reusable, testable artifact. The controller generates the draft plan, candidate evidence, persistence backlog, and a linked dossier with at most eight options per research page. Its manifest verifies **every** page at approval and execution.

Approved provisioning recipes install pinned Python/npm packages into managed project-local environments or download HTTPS artifacts with SHA-256 verification. Use `workflow.py tools` for a nonexecuting preview and `workflow.py configure-tools` to refresh human-reviewed definitions before sealing. `workflow.py run` then executes and verifies approved deterministic slices, pausing at manual work. No bespoke tool-install scripts or report code are required from the harness.

See [the deterministic apply, dossier and progressive persistence guide](docs/guide/08-deterministic-apply-and-persistence.md).

![Strict executable architecture workflow](docs/guide/diagrams/executable-workflow.svg)

See [the full executable workflow how-to](docs/guide/06-executable-workflow.md) for the matrix, policy commands, paths, approval, ordered execution, tests, recovery, upgrade and limits. Older projects retain their existing policy; enable `require_workflow` after reviewing the upgrade.

## Configure before you code (like make config)

Start with a deterministic, read-only local inventory:

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica configure --root .
# Or, after installation:
python3 .claude/engineering/configure.py --root .
```

This reports detected stack indicators, local skill paths, manifest dependency indicators, tool presence on PATH and stack-specific research queries. It does not execute application code, install dependencies, confirm tool versions or search external registries by itself. The agent must verify the inventory, discover related skills from its host and trusted registries, propose any useful installations, research architecture patterns and scaffolds, and prefer reproducible tools over ad hoc generation. See the [skill and tool catalogue](.claude/engineering/references/skill-tool-catalogue.md).

Ask your agent:

> Use GAICA. Configure this project before planning: audit the existing code and behavior, find the relevant skills, recommend any needed installations, use approved Superpowers skills to investigate alternatives, and select architecture patterns and deterministic scaffolding/refactoring tools. Present a visual preimplementation report for my review. Do not write application code or execute transformations until I approve it.

The **configuration → plan → apply** sequence works for a new repository, existing repository or ZIP. The structured plan records the selected configuration and rejected alternatives; the generated Markdown includes the current/proposed architecture diagrams, measured baseline bars, planned risk/method charts, targeted changes, dependencies, tests, rollback and manual exceptions. See the [rendered example](examples/preimplementation-report.md) and [report/approval guide](.claude/engineering/references/preimplementation-report.md).

If [Superpowers](https://github.com/obra/superpowers) is installed and approved, GAICA routes to its brainstorming, systematic debugging, planning, TDD and verification capabilities where appropriate. If absent and useful, the agent recommends installation and requests permission. See the [integration guide](.claude/engineering/references/superpowers.md). GAICA does not install or bundle external skills automatically.

## AI agent projects

For projects using LLMs, RAG, MCP or multi-agent orchestration, the router loads `ai-agent-architecture` during configuration. Compare a deterministic workflow with single-agent and multi-agent alternatives, choose retrieval/context/reliability patterns, and record eval budgets and failure criteria before planning. The configure phase produces **16 research tracks** asking what makes sense for the project, including CLI-native and lightweight alternatives (UTCP, CLI-Anything, Code Mode), A2A/ACP, AG-UI/A2UI/OpenUI and MCP Apps, agentic charts, RAG, memory, efficiency, evaluation, security and reference projects. Use the [agent decision template](.claude/engineering/templates/agent-architecture-decision.md) and [research catalogue](.claude/engineering/references/agent-architecture.md). See the [complete generated 16-track example report](examples/agent-config-report.md).

## How to use it

Open your target repository in your agent, after the installer has completed. Review the installed configuration and, when applicable, confirm hook registration/trust in the host. For a first request, use:

> Use Good AI Coding Architecture. Load the installed router and the applicable skills. First inspect my project, ask me to choose architecture and scaffolding options, and wait for approval before implementation. Apply the independent quality gate and rework workflow throughout.

For a new project, the agent should research scaffolds and architectures read-only, present options with sources and trade-offs, generate a visual report, and wait. You select an option; record the approval in the project decision and an ADR. Configure stack-native checks in the project policy before coding. For a legacy project, audit the original behaviour, approve retention or migration, and refactor in independently verified slices.

```mermaid
flowchart TD
    A[Read-only discovery or audit] --> X[Configure: find skills, patterns and tools]
    X --> B[Compare architecture and scaffolds]
    B --> R[Generate visual preimplementation report]
    R --> C{Human approval recorded?}
    C -->|No| B
    C -->|Yes| D[Approved implementation slice]
    D --> E[Independent tests and gate]
    E -->|Fail| F[Bounded rework]
    F --> E
    F -->|Cannot resolve| G[Report BLOCKED]
    E -->|Pass| H[Human handover with evidence]
```

When integrated with lifecycle hooks, the starter gate can deny recognized direct writes before approval; its independent validator can detect selected inline styles/events/scripts and literal UI text, and require rework on new blocking findings. Architecture selection, naming, meaningful modularity and behavioural correctness also require the applicable skills, stack tooling, tests and human review.

## What to expect: three practical examples

| Ask the agent | Expected behaviour | Example |
|---|---|---|
| “Build a small Python web app with a REST API and a browser UI.” | Discovery first: compare native and template scaffolds, show module structure, ask for a decision, then implement the selected option. | [Greenfield walkthrough](examples/greenfield-example.md) |
| “Here is a ZIP of my working application. Remove inlines and hardcoded UI text; keep the behaviour.” | Safely inspect/extract outside the original, characterize behaviour, audit debt, propose small refactors, preserve contracts and test before/after. | [Legacy rework walkthrough](examples/rework-example.md) |
| “Fix this violation, and continue where the previous session left off.” | Restore the saved gate report, route to rework, fix the root cause without weakening policies, validate or stop as BLOCKED. | [Runnable gate and context recovery demo](examples/quality-gate-demo.md) |

These are expected workflows, not verbatim recordings of native agent sessions. Use the [native smoke procedure](docs/native-smoke-test.md) to verify how your installed model and host actually behave.

## Your independent quality gate

Run from the target project's root (not the GAICA checkout):

```bash
python3 .claude/engineering/quality.py audit
python3 .claude/engineering/quality.py check
```

| Result | Meaning |
|---|---|
| AUDIT | Read-only inventory, not acceptance. |
| BLOCKED | Independent check: no valid human architecture/scaffold decision or required report digest. Hook rework can also report a blocked state requiring intervention. |
| FAIL | New blocking findings or a configured command failed. |
| VALIDATOR_ERROR | A validator could not run; not a successful check. |
| PASS | The configured checks passed for the observed snapshot. Not proof of full product correctness. |

The new-install policy requires the approved report path and SHA-256; a report edit invalidates approval. Existing installations preserve policy and require a reviewed upgrade. The initial decision is pending by design, so an initial check should be BLOCKED. The human approves the real option, reviews the baseline, and configures actual lint, architecture, test and build commands. [Step-by-step how-to](docs/how-to.md) explains exactly how. In CI, a nonzero exit must prevent acceptance; configure required status checks in the hosting platform.

## Documentation

- [Illustrated field manual: install through advanced team operation](docs/guide/README.md) — eight detailed guides with editable DOT/PlantUML sources and SVG/PNG diagrams.

- [How-to: from installation to human handover](docs/how-to.md)
- [Distribution: Claude plugin, npx, skills CLI and manual setup](docs/distribution.md)
- [Harness compatibility and generic API](docs/harnesses.md)
- [Configure-stage specialist and deterministic tool catalogue](.claude/engineering/references/skill-tool-catalogue.md)
- [Visual preimplementation report and approval](.claude/engineering/references/preimplementation-report.md)
- [Superpowers integration](.claude/engineering/references/superpowers.md)
- [Agent protocol and CLI landscape](.claude/engineering/references/agent-tool-protocols.md)
- [Agentic UI and visualization](.claude/engineering/references/agentic-ui.md)
- [Open-source agent reference projects](.claude/engineering/references/agent-open-source-landscape.md)
- [AI agent architecture research catalogue](.claude/engineering/references/agent-architecture.md) — ReAct, MAST, RAG variants, token efficiency, grounding, multi-agent verification and tooling.
- [Scaffolding catalogue](.claude/engineering/references/scaffolding.md) — Cookiecutter, Copier, Maven Archetype, Spring Initializr, Vite, framework CLIs and more.
- [Architecture and design patterns](.claude/engineering/references/patterns.md) — MVC, layers, hexagonal, vertical slices, EDA, GoF, data patterns, SOLID and more.
- [Enforcement catalogue](.claude/engineering/references/enforcement.md) — stack-native AST linters, architecture tests, CI and hooks.
- [Native host smoke test](docs/native-smoke-test.md) and [automated verification](docs/evaluation.md).

## Repository layout

```text
.claude-plugin/          Claude Code plugin and marketplace manifests
skills/gaica-setup/      Portable bootstrap skill (for plugin/skills managers)
.claude/skills/          23 routed engineering skills (the canonical source)
.claude/engineering/     Router, policy, approvals, baseline, templates,
                        references, validators and portable hook bridge
cli/gaica.cjs           npx entry point (delegates to Python)
install.py              Conflict-safe project installer
harnesses.json          Profile catalogue
docs/                   Usage, distribution and verification guides
examples/               Greenfield, legacy rework, quality gate examples
tools/                  Disposable demos and native smoke fixture
tests/                  Automated regression suite
```

The engine retains the `.claude/engineering/` location for compatibility; it is model- and harness-independent. Existing human-owned decisions, policy and baseline are preserved. Other conflicting kit files are refused; review and merge manually when upgrading. Local hooks are guardrails, not security boundaries. Protect policies, test configuration and CI separately; run independent checks before acceptance. The bundled validator is deliberately starter-scope: JSX/Vue, semantic architecture, i18n resource validity, circular dependencies and complexity require stack-native tooling. File-length findings are review signals, not mechanical splitting mandates.

Native model execution is not proven by simulated events. Review all scripts, pin reviewed versions and verify hooks against your host before relying on them. See [evaluation and limitations](docs/evaluation.md).

### UI/UX architecture

The [UI/UX and design systems chapter](docs/architecture/ui-ux.md) covers design-system discovery, sealed contracts, specialist skills, platform-aware interaction and visual verification. The [published atlas chapter](https://vsalesa.github.io/good-ai-coding-architecture/architecture/ui-ux.html) becomes available after deployment.

### Public documentation acceptance

The Pages pipeline checks atlas HTML links before deployment, then verifies the public revision, manifest membership and published file hashes against the checkout. The final job reuses desktop and mobile Playwright scenarios against the public URL and retains screenshots. A successful deployment alone is not acceptance: the verification job must also pass. Internal atlas navigation is audited; external references and real-device behavior are outside this automated coverage.
