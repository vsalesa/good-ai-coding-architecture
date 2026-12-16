# 02 · Configure and select architecture before planning

> **GAICA v0.6:** for fresh installations, follow the [strict executable workflow](06-executable-workflow.md) for mandatory candidate decisions, sealed approvals and ordered slices. Standalone approval/report examples below describe the legacy approval-only gate; research and architecture guidance still applies.

[Field manual index](README.md) | [Previous: installation](01-install-and-use.md) | [Next: apply and rework](03-apply-rework-enforce.md)

![Configuration dossier](diagrams/configure.png)

## 1. The make-config analogy

GAICA's `configure` is a read-only inventory, **not an automatic installer or architecture recommender**. The agent turns its output into a reviewed configuration dossier. Think of it as a kernel-style configuration process: discover features and dependencies, evaluate options, resolve conflicts, choose what is enabled, then create the implementation plan. Do not select architecture just because an agent is familiar with a framework.

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica configure --root .
# Installed Python equivalent
python3 .claude/engineering/configure.py --root .
```

Expected fields:
- `profiles`: filename and bounded manifest indicators, not verified framework versions;
- `local_skill_paths`: discovered project-local skills, not all host/global/plugin skills;
- `path_tools`: presence on PATH only, not verified versions or trust;
- `search_queries`: research seeds based on detected stack plus cross-stack categories;
- `agent_research_tracks`: 16 families if AI-agent indicators are found; evaluate if the user's goal requires it even if detection is incomplete;
- `status: LOCAL_INVENTORY_ONLY`: no code execution or external lookup performed by the script.

The agent must confirm language, framework, deployment and versions from manifests, actual docs and safe inspection. It can use approved host tools to search; if offline, record the gap and ask only consequential questions. Avoid sending company code, credentials or sensitive paths to public search.

## 2. Discovery and audit are different

**Greenfield**: clarify actors, tasks, constraints, deployment, runtime, integration contracts, accessibility, localization, team experience and expected operation. Compare native scaffold vs framework starter vs template/organization artifact; choose least complexity.

**Existing repository**: inspect Git status, existing uncommitted changes, layout, manifests, entry points, dependency graph, configuration, docs and tests. Map feature → file/module → API/data dependency. Inspect whether inline presentation, embedded content, hardcodes, hidden global state, duplicated APIs, cross-layer imports, large monoliths or inaccessible diagnostics harm maintainability. Verify real existing behavior. Prefer retaining the framework over unnecessary rewrite; record uncertainty and existing failures. Do not reset user changes.

**ZIP**: preserve original archive; inspect contents before safe extraction into new workspace; reject traversal/outside destinations and suspicious links, cap extraction, do not automatically execute archive scripts or dependencies. Keep a checksum for original. Inspect extracted copy as a repository, not as permission to rewrite it from scratch.

### Capture BEFORE

From target root:

```bash
mkdir -p .hms-state/audit docs
python3 .claude/engineering/scorecard.py capture > .hms-state/audit/before.json
python3 .claude/engineering/quality.py audit
```

The scorecard records SHA-256 inventory, scanned file/line counts, raw blocking fingerprints by rule, effective count, largest files, current snapshot and measurement configuration. It does not run tests, parse all languages or calculate semantic architecture. Complement it with language-native dependency analysis, complexity checks, lint, test coverage and human inspection (same scope before/after). Use NE for not evaluated; do not make up a numeric score. Preserve original evidence; if adding characterization tests after approval, distinguish original capture from measurement baseline including those tests.

## 3. Discover and choose related skills

Use skill-discovery before selecting architecture. Search installed host skills, approved internal registries and external resources such as [skills.sh](https://skills.sh/) and official project repositories. Verify actual source and revision, maintenance, license, permissions, scripts, conflicts and applicability; if the trusted compatible CLI is already approved, its documented search can provide leads. Do not execute arbitrary unreviewed external skills.

| Project | Example queries | Evidence to collect |
|---|---|---|
| Python API | FastAPI architecture, pytest characterization, packaging, pydantic contracts | Framework/version, proposed layering, possible scaffold, testing |
| React UI | React feature modules, accessibility, design tokens, i18n, codemods | Component conventions, state/localization, strict UI rules |
| Java | Spring clean architecture, Maven archetypes, JPA, OpenRewrite | Template artifacts, module ownership, actual migration rules |
| .NET | ASP.NET Core DI, vertical slices, EF migrations, Roslyn | Runtime, native template, test and analyzer tooling |
| AI agent | RAG eval, LangGraph/ADK patterns, MAST, tool protocol, agentic UI, context engineering | 16-track research decisions, provider and data constraints |

Selection options: use installed, recommend install, reject, defer. For recommended installation show source, exact skill/package/revision, host-specific installation command when verified, required permissions, why it is necessary, tradeoffs and fallback. Wait for user authorization before install, then verify availability and record actual invocation. User declining optional skill is not a failure; document fallback. A missing required evidence source may instead block implementation.

## 4. Select architecture patterns, scaffold, and tools

The [patterns reference](../../.claude/engineering/references/patterns.md) contains MVC, MVVM, layered, hexagonal/Clean Architecture, vertical slices, EDA, modular monolith/microservices, GoF design patterns, repository, DTO/CQRS, REST/GraphQL/gRPC, SOLID/DRY/KISS/DI. Choose per responsibility and need, not checklist cargo cult.

| Situation | Option A | Option B | How to decide |
|---|---|---|---|
| Small Python CLI | uv-native package | Cookiecutter/Copier richer template | Existing deployment, layout, tests and maintainability |
| Business CRUD | Layered | Vertical slices/modular monolith | Feature ownership, query/transaction complexity |
| Complex domain | Ports/adapters | Existing framework modules | Domain independence vs overhead |
| Simple web tool | Retain modular browser JS/CSS/resources | Vite/framework scaffold | Current behavior, UI complexity, dependency burden |
| Event integrations | Existing synchronous API | Event-driven workflow | Durability, latency, idempotency, actual asynchronous needs |

Compare at least two viable options when feasible; if not, justify the sole viable option. Verify template provenance, immutable version/tag, generator hooks, licensing, runtime, output structure, test/CI, dependency update path and rollback. Use the existing [scaffolding catalogue](../../.claude/engineering/references/scaffolding.md) and [skill/tool catalogue](../../.claude/engineering/references/skill-tool-catalogue.md).

**Tool-first**: look for native commands/generators and AST-aware transforms before manual coding. Example: existing Vite generator, Maven archetype, Django startapp, .NET template, LibCST or OpenRewrite, jscodeshift, type/schema-to-client generation, formatter, ORM migration tool. Do not use any command just because it is listed; confirm official help, version, input/output paths and effects. Preview in isolated workspace after permission, review diff, run tests. Manual work is fine when tool cannot express domain behavior safely; record exception with evaluated alternatives. Don't pretend a script ran.

## 5. Build the visual report

```bash
cp .claude/engineering/templates/preimplementation-plan.json .hms-state/audit/plan.json
# Agent fills every required field with actual evidence and planned values.
python3 .claude/engineering/plan_report.py .hms-state/audit/plan.json .hms-state/audit/before.json > docs/gaica-preimplementation.md
```

Check exit status before reviewing report. It includes:
1. Current architecture graph with evidence paths; proposed graph clearly unimplemented.
2. Measured baseline files, lines, raw/effective violations and largest files; planned risk/method bar charts with exact counts; targets not claimed attained.
3. Skill searches, outcomes/selection, installation suggestions, and Superpowers actual availability/use.
4. Architecture/scaffold alternatives, pattern decisions, constraints and uncertainties.
5. Tool versions, commands/operations, source, permission, method and manual exceptions.
6. Dependency-ordered change IDs, affected paths, risk, verification and rollback.
7. Observable behavior contracts and evidence, measurable targets, human review prompts.
8. For AI/agent projects, an evaluated 16-family research matrix.

Inspect the [real rendered example from a synthetic HTML fixture](../../examples/preimplementation-report.md). The measured baseline of five starter findings is factual for that fixture; the proposed architecture and runtime behavior are not tested in the example. Neither the generator nor digest proves that a model's report statements are true.

## 6. Human approval

Review diagram ownership, behavior contract, actual sources, scope, tool method, risk, target metrics and rollback. Ask the agent to revise material gaps. After agreement store the report in the project; compute its SHA-256, e.g.:

```bash
python3 -c "from hashlib import sha256; from pathlib import Path; print(sha256(Path('docs/gaica-preimplementation.md').read_bytes()).hexdigest())"
```

Edit human-owned `.claude/engineering/decision.json` with actual `status: approved`, `architecture`, `scaffold`, `approved_by`, `approval_reference`, `report_path` and `report_sha256`. Set actual policy commands and baseline with review. Do not approve on behalf of the user. If report changes, recalculate and reapprove. For a new structural task set the decision pending and make a new report instead of silently recycling old approval. Keep separate file names/history.

**Successful handoff at Level 2:** selected configuration dossier and reviewed architecture, permitted tools, report content hash, reproducible scope/behavior baseline. Only now may implementation start.
