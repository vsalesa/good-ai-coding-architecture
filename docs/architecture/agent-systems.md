# 15 · Designing AI agent systems

Activate the AI agents / RAG profile to extend the research matrix. The following diagram is a target-system decision map, not a claim that GAICA implements every agent runtime or protocol.

[Architecture atlas](README.md) · [Interactive HTML](agent-systems.html) · [Standalone SVG](diagrams/agent-systems.svg) · [Graphviz DOT](diagrams/agent-systems.dot)

![15 · Designing AI agent systems block diagram](diagrams/agent-systems.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [GAICA research matrix](catalogue.md) — profile + candidate evidence
- [Human / application UI](agent-systems.md#ui) — requirements + approvals
- [Agentic UI / charts](agent-systems.md#ui) — AG-UI / A2UI / OpenUI
- [Agent runtime](agent-systems.md#runtime) — ReAct / orchestration / MAST
- [Knowledge and context](agent-systems.md#knowledge) — RAG / state / token budget
- [Tools / CLI / protocols](agent-systems.md#protocols) — MCP / UTCP / tool_call
- [Peer services / agents](agent-systems.md#protocols) — A2A / ACP / events
- [Security & evaluation](agent-systems.md#evaluation) — grounding / tests / traces
- [Reusable capability](automation.md) — progressive automation

<a id="runtime"></a>
## Runtime and coordination

Compare deterministic workflows, single-agent baselines, ReAct, planning/execution, agents as tools, handoffs, supervisors and other multi-agent designs. Use MAST failure taxonomy to examine coordination and specification failures. Select complexity only when supported by task metrics. Compare framework-native examples and reference implementations such as LangGraph, Google ADK, OpenAI Agents SDK, Microsoft Agent Framework, Strands, Pydantic AI and OpenHands in their current versions.


<a id="knowledge"></a>
## Knowledge, token budget and grounding

Evaluate SQL/FTS/BM25 before dense retrieval; compare hybrid/RRF, rerankers, document-aware chunking, query decomposition, HyDE, Self-RAG/CRAG, RAPTOR, GraphRAG and LightRAG when useful. Consider checkpoints and explicit memory types, context compaction, lazy tool loading, prompt caching/compression, model routing and bounded parallelism. Track task success, cost, latency, retrieved source coverage and claim-level verification. Ground claims, validate structured output, use deterministic domain checks and abstain when evidence is inadequate.


<a id="protocols"></a>
## Tool and peer interfaces

Assess native tool_call, REST/OpenAPI, GraphQL, gRPC, MCP and UTCP where appropriate. Compare lightweight MCP-related tools, CLI-Anything, CLI Agent Spec, mcp2cli, MCPorter, mcpc, Code Mode, programmatic tool calling and CodeAct. Review A2A, ACP, CloudEvents, AsyncAPI, CAP/WebMCP drafts and other relevant protocols for the actual compatibility requirement. Catalogue inclusion is a research obligation, not a statement of standard status or maturity; confirm current authoritative sources.


<a id="ui"></a>
## Agentic UI and graphs

Compare fixed typed widgets, AG-UI, A2UI, OpenUI Lang, MCP Apps, json-render, CopilotKit and Vercel AI SDK. Use a trusted semantic data layer with Vega-Lite, ECharts or Plotly, or Mermaid/PlantUML/Graphviz for architecture traces and accessible tables. Render validated schemas and do not trust arbitrary model-generated scripts. Preserve data provenance, human confirmation and visual accessibility.


<a id="evaluation"></a>
## Security, evaluation and adaptation

Consider least privilege, prompt injection, supply-chain and tool authorization, guardrails, sandboxing and redacted traces. Test deterministic contracts and repeated real-model tasks; choose RAGAS, Inspect AI, promptfoo, SWE-bench, BFCL, tau-bench, AgentDojo or other benchmarks only for the relevant capability. Record OpenTelemetry/Langfuse/Phoenix/MLflow traces where appropriate. Test-driven improvement, Reflexion, DSPy/GEPA and Agent Lightning require holdout evaluation and promotion review. GAICA evaluates these choices; the selected application implements them.

## Implementation and further reading

- [.claude/engineering/agent-research-tracks.json](../../.claude/engineering/agent-research-tracks.json)
- [.claude/skills/ai-agent-architecture/SKILL.md](../../.claude/skills/ai-agent-architecture/SKILL.md)
- [.claude/engineering/references/agent-architecture.md](../../.claude/engineering/references/agent-architecture.md)
- [.claude/engineering/references/agent-open-source-landscape.md](../../.claude/engineering/references/agent-open-source-landscape.md)
- [docs/guide/04-agentic-systems.md](../../docs/guide/04-agentic-systems.md)
