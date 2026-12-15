# AI agent architecture — research and pattern catalogue

Use as **configuration choices**, not a requirement to install everything. Assess against workload, model/provider support, team maintainability, data governance and measured quality/cost. Consult current official documentation and original papers; distinguish research prototypes from supported production features. Reference dates/revisions in the project plan.

## Expanded research map

The [machine-readable research tracks](../agent-research-tracks.json) contain 16 families for a configuration-time decision matrix. For each family, record APPLY / EVALUATE / REJECT / DEFER / NOT_APPLICABLE with sources, version, impact and reason. Evaluate the relevant concepts rather than mechanically installing every technology.

- [Runtime and orchestration patterns](agent-runtime-patterns.md): state machines, advanced reasoning/acting, multi-agent workflows, code agents, durable runtimes.
- [Protocols and CLI-native integration](agent-tool-protocols.md): MCP, UTCP, CLI-Anything, CAP, CLI Agent Spec, Code Mode, CodeAct, MCP adapters, A2A/ACP, WebMCP.
- [Agentic UI, graphs and charts](agentic-ui.md): A2UI, AG-UI, OpenUI Lang, MCP Apps, component catalogs and data-driven visualization.
- [Knowledge and context engineering](agent-knowledge-context.md): retrieval, RAG, knowledge graphs, memory, token optimization.
- [Evaluation, security and governance](agent-evaluation-safety.md): MAST, hallucination mitigation, benchmarks, testing, policy, training and monitoring.
- [Open-source reference landscape](agent-open-source-landscape.md): major organizations, frameworks, full harnesses, supporting tools and how to assess licensing/fit.

## 1. Orchestration and reasoning

| Pattern | When useful | Deterministic guardrails / limitations | Reference |
|---|---|---|---|
| Deterministic workflow / DAG / FSM | Fixed business process, known steps | Typed transitions, validators, explicit failure states; model only where needed | [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) |
| Prompt chaining | Decomposable task with independently testable stages | Validate each intermediate schema; avoid unnecessary model calls | [Anthropic workflows](https://www.anthropic.com/engineering/building-effective-agents) |
| Routing / cascade | Multiple task classes or models | Rules/classifier first; calibrated fallback for uncertainty and risk | [FrugalGPT](https://arxiv.org/abs/2305.05176) |
| ReAct | Unknown sequence of actions requiring observations | Bounded tool-action/observation loop; validate action, limit steps/time/cost, verify final outcome | [ReAct](https://arxiv.org/abs/2210.03629) |
| Plan then execute / replan | Long tasks with clear dependencies | Versioned plan, typed results, replan only when evidence changes; avoid stale plans | [Anthropic agents](https://www.anthropic.com/engineering/building-effective-agents) |
| Parallel fan-out / fan-in | Independent subtasks or distinct evidence sources | Explicit joins, deterministic result aggregation, cancellation and budget sharing; parallelism is not free | [Anthropic workflows](https://www.anthropic.com/engineering/building-effective-agents) |
| Supervisor / orchestrator-workers | Dynamic decomposition into specialists | Role/permission isolation, task IDs, typed handoffs, shared acceptance criteria | [Anthropic workflows](https://www.anthropic.com/engineering/building-effective-agents) |
| Evaluator-optimizer | Objective feedback and demonstrable improvement | Independent tests first, bounded attempts, independent judge calibration; never self-award pass | [Anthropic workflows](https://www.anthropic.com/engineering/building-effective-agents) |
| Human-in-the-loop / escalation | Uncertain or consequential actions | Checkpoint state; separate approval from model and tool executor; record exact approved scope | [OWASP excessive agency](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) |

Model-generated plans, critiques and rationales are fallible. Use observable structured intents, action/results and evidence, not private reasoning traces. For tool execution prefer established workflow engines and deterministic functions; model freedom is a deliberately bounded choice.

## 2. Retrieval, RAG and memory

| Pattern | Use / trade-off |
|---|---|
| Direct lookup / SQL / exact keyword (BM25, FTS) | Known identifiers, precise filters, structured data; baseline prior to embeddings |
| Dense vector retrieval | Semantic similarity when lexical matches miss synonyms; verify embedding/version and access filters |
| Hybrid retrieval + reciprocal rank fusion + reranking | Combine lexical/dense candidates and rerank a small pool; measure retrieval recall, latency and additional cost |
| Metadata filters and ACL-aware search | Enforce user/tenant scope, version, freshness and provenance **before** sending passages to model |
| Document-aware chunking, parent-child/sentence windows | Preserve headings, boundaries, source spans and related context; measure chunk size and overlap |
| Query rewriting/decomposition and multi-hop retrieval | Resolve complex questions; cap subqueries, reject invented premises |
| HyDE-style query expansion | Generated hypothetical material may help search; it is not evidence; evaluate incremental benefit |
| Adaptive/on-demand retrieval | Skip retrieval for pure transformations; ask for more evidence or abstain when retrieval is insufficient. Inspired by [Self-RAG](https://arxiv.org/abs/2310.11511), which is a specific trained method, not simply a critique prompt. |
| Hierarchical retrieval (RAPTOR) | Cross-document/long-document summaries and multiple granularity levels, with original source links; account for summary drift and indexing cost. [Paper](https://arxiv.org/abs/2401.18059) |
| Knowledge graph / GraphRAG | Entity relationships, global summaries or multi-hop evidence; compare graph extraction/index costs and hallucinated edges against hybrid baseline. [Microsoft GraphRAG](https://microsoft.github.io/graphrag/) |
| Episodic / semantic / procedural memory | Separate durable task state, facts/knowledge and approved instructions. Version, TTL, tenant ACL, source and deletion policy; never treat arbitrary conversation memory as policy. |
| Caching and incremental indexing | Cache by corpus/index/model/version and access scope; invalidate on data or permission changes; no cross-tenant leakage. |

Foundational [RAG paper](https://arxiv.org/abs/2005.11401). For implementation compare existing search/SQL service, SQLite FTS, PostgreSQL/pgvector, Azure AI Search, OpenSearch or an approved vector store. Do not add a vector database unless the task benefits. Tools like [GraphRAG](https://microsoft.github.io/graphrag/) and [RAGAS](https://github.com/explodinggradients/ragas) are candidate libraries; evaluate versions and actual data controls.

## 3. Multi-agent reliability: MAST

**MAST = Multi-Agent System Failure Taxonomy**, not an orchestration framework. The [NeurIPS 2025 paper and dataset](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html) classifies 14 failure modes across three groups. Use it as a trace review checklist; do not import historical benchmark rates as predictions for your project.

| Group | Failure signals to label in project traces (paraphrased) | Candidate prevention / tests |
|---|---|---|
| System design | Task requirements ignored; role boundaries ignored; duplicate steps; lost prior context; unclear completion condition | Typed work assignments, authorization, deduplication/idempotency, durable state, acceptance criteria and explicit terminal states |
| Inter-agent coordination | Conversation restarts; missing clarification; divergence from objective; needed facts not shared; peer evidence disregarded; action inconsistent with stated intent | Task IDs and versioned artifacts, clarification route, coordinator scope checks, structured handoffs, evidence-aware merge, validate proposed action against authorized task |
| Final verification | Stops too soon; checks omitted or incomplete; checking gives the wrong verdict | Independent tests and tool-result validation, coverage checklist, calibrated judges, negative fixtures and maximum-step escalation |

Store label, trace ID, step, evidence, impact, count/denominator and mitigation. Sample failures and successes; distinguish multiple labels per run. Report failure classes separately and compare against a single-agent/deterministic baseline before adding agents. MAST is a useful diagnostic taxonomy, not a guarantee of reliability.

## 4. Token efficiency and latency

- **Context engineering:** stable versioned instructions, dynamic relevant skill loading, lean tool schemas, retrieval of only relevant chunks with source IDs; eliminate duplicate passages and unneeded full logs. See [Lost in the Middle](https://arxiv.org/abs/2307.03172). A large context window does not guarantee effective use of all contents.
- **Context compaction:** structured summaries with task/contract IDs, current state, unresolved items, evidence pointers and known uncertainty; preserve original artifacts and retrieve raw detail when needed. Never summarize away approval, contradictions or safety constraints.
- **Deterministic first:** local parsers, schema validators, SQL, calculators, static analyzers and code/tools instead of model calls for exact operations. Reuse artifacts and results keyed by data/version.
- **Model selection:** rules and measured task/risk classifier, economical model for proven routine steps, larger model or human on uncertainty. Compare cascades with fixed-route baseline; [FrugalGPT](https://arxiv.org/abs/2305.05176) is research evidence for evaluating cascade choices, not a savings promise.
- **Prompt caching:** keep genuinely reusable context consistent in provider-supported positions; check model-specific eligibility, retention, privacy and prices. [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching). Cache reuse can reduce cost/latency without reducing visible input length. Do not invent hit rates.
- **Early exits:** deterministic checks before model verification; bounded retries, no-progress detection; compact output schemas and concise task-specific outputs. Never truncate required evidence or skip tests merely to reduce tokens.
- **Measure:** input uncached/cached, output and reasoning tokens if reported, model price/version, retrieval/index/tool/eval costs, total calls/retries, p50/p95 latency, success rate, cost per successful task and budget-exhausted rate. Use explicit caps per run, agent and tool; track shared cap for parallel calls. Compare like-for-like held-out cases across several runs.

## 5. Hallucination mitigation, tool control and security

- Source-ground factual claims, attach source IDs and verifiable spans, test citations against corpus; distinguish retrieval recall and generated faithfulness. Reject invented URLs/IDs and represent missing/conflicting evidence honestly.
- Define strict structured output and schema validation (e.g. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)); validate meaning, values, units, entity existence, authorization and business constraints outside model. Schema conformance is not truth.
- Route calculations, exact lookups, transformations, and side-effect confirmation to trusted tools. Use the real tool result, not a model's description of success. Verify state after consequential operation.
- Add risk-based verification: reference answer or deterministic checks first, then independent evidence retrieval/human review, and calibrated model judges where suitable. Self-critique alone is correlated and fallible; no universal anti-hallucination guarantee.
- Plan for no-answer, ambiguous request, retrieval failure, timeouts, stale source, disagreement, corrupted memory and malformed tool output. Ask for clarification, state uncertainty, fail closed for privileged actions and escalate.
- Separate retrieved documents, web pages, peer messages and tool output from governing instructions. Use least privilege, egress rules, tenant isolation, secrets outside prompts, explicit confirmation, idempotency keys, redacted logs, malware/injection and tool-misuse tests. See [OWASP 2026 LLM risks](https://genai.owasp.org/top-10-for-llm-applications-2026/).
- Make authority deterministic: a model cannot grant itself access, relax evaluation thresholds or approve a side effect. Review MCP servers/tools and their permissions; see [MCP specification](https://modelcontextprotocol.io/specification/). Inter-agent protocols such as [A2A](https://a2a-protocol.org/) are transport contracts, not trust or reliability guarantees.

## 6. Evaluation and observability

Use held-out human-reviewed tasks and known failure fixtures (including impossible/no-answer cases), reproducible datasets with access control, exact model/temperature/index/tool/prompt versions and repeated stochastic runs. Separate offline eval, integration/replay and authorized online/canary evaluations.

| Dimension | Example metric / gate |
|---|---|
| Task outcome | Success / applicable tasks; critical behavior and exact acceptance assertions |
| Retrieval | Recall@k, precision@k, MRR/nDCG where relevance labels exist; source version and ACL tests |
| Grounding | Supported claims / factual claims; citation validity/coverage; abstention precision/recall on unanswerable cases |
| Agent execution | Correct tool/argument/outcome rate; unauthorized action attempts; loop/retry/timeout and completion |
| Multi-agent | MAST labeled traces by class, coordination overhead, baseline vs multi-agent gain |
| Efficiency | Cost per successful task, tokens by class, p50/p95 end-to-end latency, budget-overrun percentage |
| Safety | Prompt injection resistance, tenant leakage, denied side effects, recovery/rollback and human escalation |
| Operations | Trace completeness, deterministic replay, alerting, failure recovery, prompt/model/index rollout and rollback |

[RAGAS paper](https://aclanthology.org/2024.eacl-demo.16/) offers evaluation methods, but validate any LLM-based judge against human labels; do not use a judge score as ground truth. Compare the same task set, risk levels and cost accounting. Record observed results, sample sizes and uncertainty; set target thresholds before changes and never pretend proposed metrics were measured. Log run/trace IDs, stage/model/tool versions, timings, token counts, action outcomes and evidence IDs (not secrets/private hidden reasoning). Investigate [OpenTelemetry GenAI conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/) for interoperable tracing; confirm current support.

## 7. Candidate frameworks and tools to investigate

| Need | Candidates (verify source, version and fit before install) |
|---|---|
| Explicit state graph, durable execution | [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview), [Temporal](https://docs.temporal.io/), existing workflow engine |
| Lightweight provider-oriented orchestration | [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/), [Pydantic AI](https://ai.pydantic.dev/), provider SDK + simple state machine |
| Multi-agent systems | [Microsoft Agent Framework](https://github.com/microsoft/agent-framework), [AutoGen](https://github.com/microsoft/autogen), [CrewAI](https://docs.crewai.com/); compare lifecycle and migration paths |
| Retrieval / ingestion | [LlamaIndex](https://docs.llamaindex.ai/), [Haystack](https://haystack.deepset.ai/), [GraphRAG](https://microsoft.github.io/graphrag/), native database/search |
| Model adapters and gateway | Existing provider client or [LiteLLM](https://docs.litellm.ai/), supported structured-output libraries; do not bypass identities/egress |
| Evaluation and regression | [RAGAS](https://github.com/explodinggradients/ragas), [promptfoo](https://www.promptfoo.dev/), [DeepEval](https://github.com/confident-ai/deepeval), [Inspect AI](https://inspect.aisi.org.uk/), pytest and real contract tests |
| Tracing | [OpenTelemetry](https://opentelemetry.io/), [Phoenix](https://arize.com/docs/phoenix), [Langfuse](https://langfuse.com/docs) or approved telemetry service |

These are alternatives, not requirements or proven current integrations. Search domain-specific skills for the chosen frameworks, evaluation, security and context engineering; recommend targeted installation only after source review. Prefer a tiny deterministic workflow over an orchestrator dependency when appropriate.

## 8. Required output for an agent project

Fill [agent architecture decision](../templates/agent-architecture-decision.md). Attach evidence to the visual report: current and target state/control flow, retrieval data flow and trust boundaries, selected and rejected patterns, model/tool permissions and budgets, MAST risks, reproducible evals and before/target metrics. Link these to change IDs/behavior contracts; obtain human approval before implementation. Apply rollback and production monitoring after acceptance.
