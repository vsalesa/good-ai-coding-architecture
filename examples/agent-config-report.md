<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->
# Illustrative configuration — internal knowledge assistant

**Status: PROPOSED — human approval required before implementation.**

Mode: rework | Architecture: Deterministic retrieval pipeline plus bounded model adapter | Scaffold: Retain Python package; investigate approved minimal tooling

Goal: Refactor a toy knowledge assistant toward evidence-grounded answers with bounded tool use.

## Current architecture (observed / evidence gaps)

```mermaid
flowchart LR
  n_lookup["lookup.py (lookup function)"]
  n_docs["In-memory toy documents"]
  n_lookup -->|"reads"| n_docs
```

| Component | Evidence / status |
| --- | --- |
| lookup.py (lookup function) | Synthetic fixture lookup.py |
| In-memory toy documents | Mapping passed to lookup function |

## Proposed architecture (not implemented)

```mermaid
flowchart LR
  n_api["Question adapter"]
  n_workflow["Bounded workflow"]
  n_retrieval["Typed retrieval port"]
  n_rules["Evidence / authorization checks"]
  n_model["Model adapter (optional)"]
  n_api -->|"question"| n_workflow
  n_workflow -->|"authorized lookup"| n_retrieval
  n_retrieval -->|"source IDs"| n_rules
  n_rules -->|"validated evidence"| n_model
```

| Component | Evidence / status |
| --- | --- |
| Question adapter | Proposed |
| Bounded workflow | Proposed |
| Typed retrieval port | Proposed |
| Evidence / authorization checks | Proposed |
| Model adapter (optional) | Proposed |

## Measured BEFORE inventory

Snapshot: `fc456014bd8d8e664c6d0ac2b9ff1ad2222853ba4b723ae7a34ef2492e700e65`

Scope: starter inventory; no lint/test/build or behavioural checks executed. This is not a behavior or acceptance result.

| Measure | Before |
| --- | --- |
| scanned_files | 2 |
| scanned_text_lines | 5 |
| raw_blocking_findings | 0 |
| effective_blocking_findings | 0 |

**Measured raw blocking findings by rule:** no occurrences in this scope.

| Largest scanned files | Lines |
| --- | --- |
| pyproject.toml | 3 |
| lookup.py | 2 |

## Skill discovery (performed before planning)

Status: UNAVAILABLE. Illustrative offline plan. All external searches and install recommendations require real host verification.

- Query: Python RAG hybrid retrieval eval skills
- Query: agent grounding citations and MCP/UTCP tool calling
- Query: LLM security context engineering and MAST

| Skill | Source | Revision | Selection | Reason | Evidence | Installation recommendation / approval |
| --- | --- | --- | --- | --- | --- | --- |
| Superpowers brainstorming | https://github.com/obra/superpowers | Verify at configuration | recommend install | Potentially helpful design comparison if host does not already offer it | Illustrative upstream candidate; not invoked | Review official marketplace/source, select version, request approval. |

## Superpowers / specialist evidence

| Skill | Status | Evidence |
| --- | --- | --- |
| brainstorming | not invoked | No host model in this fixture |

## Options and constraints

| Architecture / scaffold option | Evidence | Trade-off | Decision |
| --- | --- | --- | --- |
| Deterministic retrieve + bounded model | toy Python lookup function; no external agents | Simple and verifiable; may need escalation for ambiguous query | proposed |
| Multi-agent retrieval and answer team | No measured benefit in fixture | Higher orchestration, context and verification costs | defer |

- Constraint: Synthetic fixture; no real corpus or model calls
- Constraint: Preserve public lookup behavior; no external write tools

- Unknown: Actual model, corpus, security and performance have not been evaluated. No external skill search or install performed for this fixture.

## Selected architecture / design patterns

| Pattern | Source/evidence | Reason | Decision |
| --- | --- | --- | --- |
| Deterministic workflow and port/adapter | https://www.anthropic.com/engineering/building-effective-agents | The lookup is fixed; model use is optional and isolated. | proposed |

## Agent architecture research decisions

| Track ID | Candidates considered | Source/version | Decision | Reason / experiment |
| --- | --- | --- | --- | --- |
| orchestration | deterministic functions/DAG/FSM, routing, ReAct, plan-execute, ReWOO, LLMCompiler, parallel fan-out/fan-in, evaluator-optimizer, tree/graph search, CodeAct | GAICA catalogue references/agent-runtime-patterns.md; current project-specific source/version not verified | APPLY | Evaluate deterministic workflow plus bounded model; no dynamic tool loop by default. |
| multi_agent | single-agent baseline, agent-as-tool, handoff, supervisor, blackboard, debate, hierarchical and event-based agents, MAST | GAICA catalogue references/agent-architecture.md; current project-specific source/version not verified | DEFER | No measured reason for multiple agents. |
| tools_protocols | native tool_call, REST/OpenAPI, gRPC, GraphQL, MCP, UTCP, schema validation, MCP Inspector, mcp-lite, FastMCP | GAICA catalogue references/agent-tool-protocols.md; current project-specific source/version not verified | EVALUATE | Compare typed native functions with MCP or UTCP if interoperability is required. |
| cli_code | CLI-Anything, CLI Agent Spec, mcp2cli, MCPorter, mcpc, Cloudflare Code Mode, UTCP code-mode, Claude programmatic tool calling, CodeAct, CAP draft | GAICA catalogue references/agent-tool-protocols.md; current project-specific source/version not verified | DEFER | Few tools; evaluate if tool schemas grow. |
| peer_protocols | A2A, ACP Agent Client Protocol, legacy IBM ACP migration, CAP draft, CloudEvents, AsyncAPI, WebMCP draft, AP2 if commerce | GAICA catalogue references/agent-tool-protocols.md; current project-specific source/version not verified | NOT_APPLICABLE | Single in-process workflow; no remote peers/editor/commerce. |
| agentic_ui | fixed tool widgets, AG-UI, A2UI, OpenUI Lang, MCP Apps, json-render, CopilotKit, Vercel AI SDK, assistant-ui | GAICA catalogue references/agentic-ui.md; current project-specific source/version not verified | NOT_APPLICABLE | Toy interface has no generated UI requirement. |
| visualization | trusted semantic data layer, Vega-Lite, ECharts, Plotly, Mermaid, PlantUML, Graphviz, React Flow, Cytoscape, accessible table | GAICA catalogue references/agentic-ui.md; current project-specific source/version not verified | NOT_APPLICABLE | No chart needs identified in fixture. |
| retrieval | SQL/FTS/BM25, dense vector search, hybrid/RRF, reranking, document-aware chunking, query decomposition, HyDE, Self-RAG/CRAG, RAPTOR, GraphRAG, LightRAG | GAICA catalogue references/agent-knowledge-context.md; current project-specific source/version not verified | EVALUATE | Compare exact lookup with authorized hybrid search on real corpus when available. |
| memory | checkpoints, working/episodic/semantic/procedural memory, MemGPT/Letta, mem0, Graphiti, versioned artifacts | GAICA catalogue references/agent-knowledge-context.md; current project-specific source/version not verified | APPLY | Keep scoped typed task state only; no unrestricted memory. |
| efficiency | deterministic tools first, lazy skill and tool discovery, context compaction, prompt compression/LLMLingua, provider caching, FrugalGPT/RouteLLM, programmatic calls, bounded parallelism | GAICA catalogue references/agent-knowledge-context.md; current project-specific source/version not verified | EVALUATE | Measure native deterministic lookup plus bounded model and caching if supported. |
| grounding | source grounding, claim-level citation checks, structured outputs, domain semantic checks, PAL deterministic calculation, Chain-of-Verification, abstention, independent human/validator review | GAICA catalogue references/agent-evaluation-safety.md; current project-specific source/version not verified | APPLY | Validate source IDs, cite only known evidence, abstain if not found. |
| security | least privilege, prompt-injection mitigation, tool/skill supply chain, policy-as-code/OPA, NeMo Guardrails, AgentSpec, sandbox/VM, human confirmation, redacted traces, progressive autonomy | GAICA catalogue references/agent-evaluation-safety.md; current project-specific source/version not verified | APPLY | Policy checks and ACL tests before tool access. |
| evaluation | deterministic contract tests, real model repeated tasks, MAST labeling, RAGAS, Inspect AI, promptfoo, SWE-bench, BFCL, tau-bench, GAIA, AgentDojo, OpenTelemetry, Langfuse/Phoenix/MLflow | GAICA catalogue references/agent-evaluation-safety.md; current project-specific source/version not verified | APPLY | Exact outcome and negative ACL tests; model and retrieval evals when authorized. |
| runtime | native SDK, LangGraph, Google ADK, Microsoft Agent Framework, OpenAI Agents SDK, Strands, Pydantic AI, smolagents, Temporal, LiteLLM, vLLM/SGLang | GAICA catalogue references/agent-open-source-landscape.md; current project-specific source/version not verified | EVALUATE | Compare native Python with typed agent SDK only if actual need. |
| optimization | test-driven improvement, Reflexion, DSPy, GEPA, Agent Lightning, prompt/version experiments, holdout evaluation, human review and rollback | GAICA catalogue references/agent-runtime-patterns.md; current project-specific source/version not verified | DEFER | No evaluated holdout or learning need. |
| references | Google ADK, Microsoft Agent Framework, OpenAI Codex/Agents SDK, Gemini CLI, OpenHands, SWE-agent, goose, OpenCode, Aider, Anthropic skills/Superpowers, framework-native skills and scaffolds | GAICA catalogue references/agent-open-source-landscape.md; current project-specific source/version not verified | EVALUATE | Inspect source and verify version of relevant retrieval and agent SDK before selection. |

## Reproducible tooling selection

| ID | Tool | Version | Source | Operation | Decision | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | pytest | Verify installed version | https://docs.pytest.org/ | python3 -m pytest -q (after approved setup) | evaluate | Characterization before and after; no tests run in fixture |
| T2 | LibCST | Verify installed version | https://libcst.readthedocs.io/ | Review suitable codemod and preview | defer | A small domain layout change may not warrant AST transformation; confirm during plan review |

## Planned changes (not executed)

**Planned changes by qualitative risk**

```text
high                           ████████████████████████ 1
medium                         ████████████████████████ 1
```

| Category | Count |
| --- | --- |
| high | 1 |
| medium | 1 |

**Planned changes by execution method**

```text
manual                         ████████████████████████ 1
tool check                     ████████████████████████ 1
```

| Category | Count |
| --- | --- |
| manual | 1 |
| tool check | 1 |

| ID | Change | Paths | Risk | Depends on | Method / tool IDs | Reason / manual exception | Contracts | Verification | Rollback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Add characterization and evidence contracts | tests/ | medium | — | tool check: T1 | Use approved test tooling first. | B1, B2 | Execute tests against original and revised behavior | Revert approved test fixture changes only. |
| C2 | Extract typed retrieval interface and model adapter | lookup.py, src/ | high | C1 | manual: T2 | Custom domain contracts not covered by a verified codemod; keep transform scope small. | B1, B2 | Run characterization and ACL checks, inspect diff | Restore original lookup; do not activate unverified model. |

## Behavior preservation

| ID | Expected behavior | Baseline evidence | Required test |
| --- | --- | --- | --- |
| B1 | Existing exact-key lookup returns supplied document or None | Source inspection only; runtime NE | Add reviewed characterization tests before changing behavior. |
| B2 | No unauthorized documents or fabricated source IDs | NE; new feature contract | Negative ACL and unknown-source tests before adding model adapter. |

## Targets (proposed, unmeasured until after implementation)

| Metric | Target | Verification |
| --- | --- | --- |
| Exact lookup behavior | Preserved | Same characterization fixtures |
| Unauthorized document disclosure | Zero successful unauthorized disclosures in approved negative tests | ACL test suite |
| Cost per successful task | Set only after measured baseline | Trace controlled model fixture runs, including retries |

## Human review

- [ ] Review architecture, scope, tool methods, skill installations, risks and unknowns.
- [ ] Approve the exact report before source writes or executing generators.
- [ ] Preserve the BEFORE capture; verify contracts and AFTER metrics under identical measurement scope.

