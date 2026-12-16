# 04 · Configure and design agentic AI systems

> **GAICA v0.6:** for fresh installations, follow the [strict executable workflow](06-executable-workflow.md) for mandatory candidate decisions, sealed approvals and ordered slices. Standalone approval/report examples below describe the legacy approval-only gate; research and architecture guidance still applies.

[Field manual index](README.md) | [Previous: rework](03-apply-rework-enforce.md) | [Next: team operation](05-team-operation.md)

![Reference agent stack](diagrams/agent-stack.png)

This guide is the practical route through the detailed [agent architecture research catalogue](../../.claude/engineering/references/agent-architecture.md). It is designed to avoid implicit overengineering, unbounded model autonomy and technology lock-in, while making the resulting project maintainable by humans. The December 2026 research snapshot is a set of candidates; verify actual current versions, capabilities and project suitability during configure.

## 1. Detect/route

Run configure and confirm indicators, e.g. `langgraph.json`, Python dependencies referencing LangGraph, MCP, RAGAS, CrewAI or other agent frameworks, or a user goal to create agents even without existing manifests. Load ai-agent-architecture and the domain routes: runtime-patterns, tool-protocols, knowledge-context, evaluation-safety and agentic-ui when applicable. Discover specialist skills for the actual framework/domain and recommend needed installations with approval.

## 2. Assess all sixteen research families

Fill the [agent architecture decision template](../../.claude/engineering/templates/agent-architecture-decision.md) and [machine-readable tracks](../../.claude/engineering/agent-research-tracks.json). Choose APPLY, EVALUATE, REJECT, DEFER or NOT_APPLICABLE plus verified source/revision, candidates and rationale. "Evaluate" means a scoped planned spike/test, not automatic installation. Record uncertainties and expected experiments prior to plan. For an agent project copy all 16 decisions to plan JSON's `agent_research` so report generator includes the matrix.

| Track | What to ask | Example reasonable options |
|---|---|---|
| orchestration | Is dynamic reasoning actually necessary? | Deterministic workflow, ReAct, typed state graph, plan-execute |
| multi_agent | Is there measured value in multiple agents? | Single-agent baseline, supervisor, handoffs, MAST |
| tools_protocols | Do we have existing functions or API endpoints? | Native tool calling, CLI, MCP, UTCP |
| cli_code | Are too many tool schemas/results consuming context? | CLI-Anything, MCPorter, mcp2cli, Code Mode, CodeAct, programmatic calling |
| peer_protocols | Are agents separate services? Editor integrations? | A2A, ACP editor protocol, emerging CAP, events |
| agentic_ui | Does user need UI beyond chat? | Fixed widgets, AG-UI, A2UI, OpenUI Lang, MCP Apps |
| visualization | Are charts or graph flows part of interaction? | Typed chart spec, Vega-Lite, ECharts, graph renderers, data table |
| retrieval | What source/knowledge is needed? | SQL/FTS, hybrid RAG, rerank, graph/adaptive RAG |
| memory | What durable information really belongs in memory? | Checkpoint state, facts/episodic memory, evidence/version retention |
| efficiency | How reduce calls/tokens without quality loss? | Lazy tool discovery, stable caching, compression, routing and cost caps |
| grounding | How prove facts, output and effects? | Claim citations, schema + semantic checks, trusted tools, abstention |
| security | Who can do what? Where could data leak? | Allowlist, policy, approvals, sandbox, prompt injection defenses |
| evaluation | How compare reliability with evidence? | Golden datasets, exact assertions, RAGAS, MAST, AgentDojo, tracing |
| runtime | Which engine/SDK/serving meets real needs? | Native, ADK, LangGraph, Microsoft Agent Framework, Agents SDK, Temporal |
| optimization | Is learning from feedback beneficial and safe? | DSPy, GEPA, Agent Lightning with holdout tests/review |
| references | Which projects/skills can teach us? | Major vendor OSS repositories, coding harnesses, specific framework experts |

See the six expanded references: [runtime](../../.claude/engineering/references/agent-runtime-patterns.md), [protocols](../../.claude/engineering/references/agent-tool-protocols.md), [UI](../../.claude/engineering/references/agentic-ui.md), [knowledge](../../.claude/engineering/references/agent-knowledge-context.md), [evaluation](../../.claude/engineering/references/agent-evaluation-safety.md), [open-source projects](../../.claude/engineering/references/agent-open-source-landscape.md).

## 3. Example configuration: grounded internal support agent

See the [generated 16-track example report](../../examples/agent-config-report.md) and [input plan JSON](../../examples/agent-config-plan.json). Actual starter inventory comes from a two-file synthetic fixture; the agent choices are illustrative, not verified implementations or external research performed by a live agent.

**Illustrative, not measured**. Goal: answer employee help questions from authorized internal documents, with links and no invented facts. Risk: private data, stale content, prompt injection. Workload known, so avoid unnecessary multi-agent orchestration.

| Track choice | Example rationale |
|---|---|
| Orchestration APPLY | Deterministic retrieval and validation pipeline + bounded model call; tool loop only if user intends query clarification |
| Multi-agent DEFER | No evidence another agent improves results; use single-agent baseline and evaluate MAST only if agents later introduced |
| Tools APPLY | Existing authenticated search API via typed adapter; MCP/UTCP evaluated if multiple supported hosts need access |
| CLI/code DEFER | CLI-Anything/code mode irrelevant for a few direct tools; reassess if tool count grows |
| Retrieval APPLY | Hybrid search + source IDs and reranking experiment; GraphRAG evaluate only for relationship-heavy questions |
| Memory APPLY limited | Durable session state and source pointers, no automatic promotion of user text into procedure |
| Grounding APPLY | Cite validated docs; no-answer or clarify; independent semantic checks on critical policy claims |
| Security APPLY | ACL-aware search before context, no write tools, tenant isolation, source ingestion checks |
| Evaluation APPLY | Holdout support questions/no-answer cases, recall@k, grounded claim rate, cost per success and p95 |
| UI / visualization EVALUATE | Fixed citations by default; A2UI/OpenUI/MCP Apps only if interactive comparisons or forms warranted |

Choose actual pattern per family and populate all 16 in structured plan, including runtime/peer/optimization/efficiency/reference choices and source/revision. The agent should not claim it searched or benchmarked anything unless it did. Before implementation capture current eval baseline or NE and set human-approved targets.

## 4. Example configuration: multi-tool coding agent

Goal: help maintain a repository, check quality and generate refactors. Default to existing CLI, language native tools and typed filesystem operations in bounded worktree. Compare framework-native agent vs explicit planner/executor, ReAct loop, and a multi-agent supervisor if isolated reviews are beneficial. Compare risk:
- Native tool_call / CLI: smallest tool surface, stable output; test candidate edits and exit code.
- MCP: interoperable tool registry when multiple hosts require it; validate actual version and auth.
- UTCP: direct endpoint descriptor if an existing tool/API works without wrapper; not MCP-compatible wire protocol.
- CLI-Anything: generate agent-friendly CLI when application lacks one; inspect generated source, CLI Agent Spec contracts.
- Code Mode / CodeAct: useful if many schemas and intermediate payloads saturate context; evaluate typed sandbox, cost and security before adding.
- CAP: experimental whole-CLI-agent interoperability, not a dependency just because using Claude and Codex. Prefer native host interfaces when possible.

Use model to select design/next action, deterministic scripts and existing AST tools for actual rewrites. Protect config and approval. Do not grant the agent ambient shell with credentials or ability to change gates. Capture actual diffs, contract tests, tool traces and budget. Study Codex CLI, Gemini CLI, OpenHands, SWE-agent, Aider and other OSS harnesses rather than blindly copying.

## 5. Example configuration: agentic analytics UI

![Agentic chart workflow](diagrams/visualization.png)

Goal: user asks business questions and receives interactive graphs. Data values come from authorized queries and validated metric definitions, not the LLM. Use type-safe chart spec from allowed components, render with vetted Vega-Lite/ECharts/etc., and provide table/provenance.

Choose protocol layers based on host:
- Own frontend and backend state → AG-UI or native event stream.
- Multi-platform generated component layouts → evaluate A2UI and catalog, or OpenUI Lang for compact generated layout.
- Embedded tool UI in compatible user client → MCP Apps; tool remains useful without UI.
- Known stable chart/card → fixed component and typed tool results simplest.
- Architecture/state/trace graph → Mermaid, PlantUML, Graphviz or React Flow from typed labels/edges; do not depict a proposed graph as actual runtime.

Security: validate query and authorization, never trust UI event to approve side effects, avoid arbitrary generated JavaScript, constrain rendering schema and egress, provide accessible summaries and source/units. Test query results equal chart values, axes semantics, error/partial-stream handling, keyboard/contrast, replay and negative permissions.

## 6. Quality contract for an agent system

Define independent tests at multiple levels:
1. Unit: deterministic state transitions, data parsers, permissions, budget rules, schemas, retrieval filters.
2. Contract: provider adapter, tool/CLI calls, error/cancel semantics, typed UI events, actual result checks.
3. Replay: recorded safe traces and exact fixture actions; verify recovery from restart, duplicate events, partial tool outputs.
4. Model integration: controlled repeated runs on representative held-out tasks; pin model/prompt/index/tool versions; record run count and stochastic variability.
5. RAG: retrieval relevance and groundedness separately, no-answer and conflicting-source cases.
6. Security: controlled injection, tool poisoning, denied privileged operations, egress and tenant boundaries.
7. Multi-agent: compare single vs agents on same tasks, label MAST failures, test state and handoffs plus coordinator termination.
8. Performance: tokens by class, cached vs uncached, p50/p95, retry/call count, total cost per successful task, budget/cancel outcome.
9. Human acceptance: critical behaviors exact; review and limit autonomy where risk warrants.

Probabilistic agent output does not replace deterministic gates. A schema-valid citation may be false. A tool request may be denied or fail. A model judge may be biased. Repeat tests, human-calibrate where appropriate and preserve evidence. Establish acceptable thresholds before changes and don't claim unmeasured improvement.

## 7. Recommended maintainable folder responsibilities

Illustrative, choose idiomatic layout for chosen language/framework rather than blindly copying:

```text
src/
  application/       workflows/state transitions and orchestration
  domain/            pure domain rules and contracts
  agents/            scoped behavior/configuration per role
  adapters/          provider, CLI, MCP, UTCP, A2A, persistence
  knowledge/         ingestion, retrieval, ranking, provenance
  tools/             typed deterministic operations and registry
  policy/            action authorization and budget checks
  ui/                approved component catalog, state/events, visual specs
  resources/         prompts, localized text, styles, configuration templates
tests/
  unit/
  contracts/
  scenarios/
  evals/
docs/
  adr/
  gaica-preimplementation.md
  runbooks/
```

Keep exact operations deterministic; separate the model orchestration from business logic; provider-specific behavior stays in adapters. If framework-native conventions already solve this with fewer layers, choose those. Use existing scaffold and tool generators and document manual exceptions. Never hardcode production credentials, unversioned prompts or models inside application logic.

## 8. Acceptance and deployment

Before approval the report contains current/proposed graph and permissions, decision matrix, source versions, contract tests, expected metrics/cost, risk and rollback. Apply in small slices, test deterministic layers first, run approved model evals, record AFTER metrics, update doc/handover. Deploy canary/feature flag with rollback and telemetry; revoke permissions on decommission; re-evaluate when changing model, tool, skill, index, policy or protocol. Reduce human intervention only after repeated comparable evidence and keep mandatory human authorization for consequential actions.
