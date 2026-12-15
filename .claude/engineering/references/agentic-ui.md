# Agentic interfaces, generative UI and agent-generated charts

Research snapshot: 2026-12-15. **UI transport, UI composition, tool-embedded UI and visualization are different layers.** Compare actual host support, accessibility, security, latency and maintainability. No framework/protocol required by default.

## Interaction protocol selection

| Candidate | Purpose | Use when | Reference / check |
|---|---|---|---|
| Fixed tool UI / chat | Prebuilt cards/results and approval forms | Known workflows, stable UI, low complexity | Native React/Vue/etc. and typed tool results; deterministic default |
| AG-UI | Bidirectional agent/frontend event and state protocol, streaming run/tool/message/state events | Own frontend with agent backend, shared state and interactivity | [Specification repo](https://github.com/ag-ui-protocol/ag-ui), [CopilotKit integration](https://docs.copilotkit.ai/teams/agentic-protocols/ag-ui) |
| A2UI | Declarative streaming component tree and data bindings rendered by native component catalog | Cross-platform generated forms, dashboards, menus, approval interface | [A2UI](https://a2ui.org/), [catalogs](https://a2ui.org/concepts/components/), [repo](https://github.com/a2ui-project/a2ui); spec v1.0 at research. Validate catalog compatibility and RPC action permissions. |
| OpenUI Lang | Compact language parsed into typed element tree using developer-defined component library | Token-aware compositional generative UI, charts and rich content | [OpenUI](https://www.openui.com/docs/openui-lang/overview), [thesysdev/openui](https://github.com/thesysdev/openui); compare streaming failure/fallback and measured token overhead. |
| MCP Apps | Tool-attached interactive app resources in compatible MCP host | Display app UI in ChatGPT/Codex or other supported MCP client while keeping tools usable without UI | [Official MCP Apps announcement](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/), [spec & SDK](https://github.com/modelcontextprotocol/ext-apps), [OpenAI plugin UI docs](https://developers.openai.com/plugins/build/chatgpt-ui). Enforce iframe and message bridge boundary. |
| json-render | Catalog-constrained JSON spec renderer for generated UI | Custom runtime, controlled actions/props, multi-renderer choices | [Vercel json-render](https://github.com/vercel-labs/json-render). It renders specs, not agent orchestration. |
| Vercel AI SDK | Model/streaming/UI hooks with prebuilt tool-driven UI | TypeScript frontend/backend streaming tool results | [Generative UI docs](https://ai-sdk.dev/docs/ai-sdk-ui/generative-user-interfaces) |
| CopilotKit | Agent-aware front end components, state/actions, AG-UI integrations | In-app copilots with interactive state and human review | [CopilotKit](https://github.com/CopilotKit/CopilotKit) |
| assistant-ui | Chat UI primitives and backend adapters | Custom chat experience with composable components | [assistant-ui](https://www.assistant-ui.com/oss), [repo](https://github.com/assistant-ui/assistant-ui) |
| W&B OpenUI | UI prototyping/code-generation project | Exploring generated interface prototypes, not a UI protocol | [wandb/openui](https://github.com/wandb/openui); distinct project from OpenUI Lang, do not confuse names. |

AG-UI can carry run/state events while A2UI or OpenUI Lang describes the desired component layout; they can be composable when integrations support them. MCP Apps can expose a controlled tool UI inside an external host. Do not force one transport for all apps. Choose one supported path per boundary and test fallback to plain text/structured tool data.

## Agentic visualizations: data → semantic spec → renderer

```mermaid
flowchart LR
    Q[Question] --> P[Plan query or analysis]
    P --> V[Authorize and validate query]
    V --> D[Deterministic data retrieval and analysis]
    D --> S[Typed results with units and provenance]
    S --> C[Agent proposes chart or graph spec]
    C --> G[Validate schema fields and visual semantics]
    G --> R[Vetted renderer and accessible table]
    R --> H[Human actions via typed approval and state]
    H --> V
```

- **Semantic layer:** use approved measures/dimensions, filters and time zones; read-only queries by default and cap rows; aggregate before returning data. Consider [dbt](https://docs.getdbt.com/), [Cube](https://cube.dev/) or existing metrics/SQL service. A model-proposed query must pass parameter, authorization, schema and cost rules. The query tool creates the numeric results; the model cannot invent points.
- **Chart spec:** whitelist supported chart types and measure/dimension bindings; reject arbitrary URL loading, code snippets and unsafe expressions. Validate field references, number/units, chart axis semantics, sorted times, zero baseline where required, missing/zero data, denominator and uncertainty. Show actual values and source. Model may choose presentation, not fabricate evidence.
- **Deterministic visualization libraries:** [Vega-Lite](https://vega.github.io/vega-lite/docs/) (declarative grammar with [JSON schema](https://vega.github.io/vega-lite/docs/spec.html)), [Apache ECharts](https://echarts.apache.org/), [Plotly](https://plotly.com/javascript/), [D3](https://d3js.org/), [Observable Plot](https://observablehq.com/plot/) and framework-native chart components. Prefer known chart schema, renderer or template instead of model-generated HTML/JS.
- **Graph and diagram types:** [Mermaid](https://mermaid.js.org/) or [PlantUML](https://plantuml.com/) for static architecture/sequence/state diagrams; [Graphviz](https://graphviz.org/) for deterministic layout from typed nodes/edges; [React Flow](https://reactflow.dev/) or [Cytoscape.js](https://js.cytoscape.org/) for interactive graph editing, execution graph or knowledge visualization. A knowledge graph, proposed state graph and observed trace DAG are separate datasets. Don't present planned transitions as observed execution.
- **Export and accessibility:** render reproducible SVG/PNG/PDF as appropriate; retain editable spec/source and original dataset. Provide labels, units, readable contrast, keyboard interactions, screen-reader descriptions and accessible data table. See [W3C complex images accessibility](https://www.w3.org/WAI/tutorials/images/complex/). Use responsive rendering and test visual regressions with approved tools.

## UI reliability checklist

1. Keep style tokens, content/i18n and component catalog in versioned files; model gets scoped definitions only.
2. Stream schema-validated state deltas and events with IDs; handle partial/incomplete output, ordering, reconnect, cancellation and renderer error. Never allow partial payload to authorize action.
3. Allowlist actions; user interactions produce typed requests; server validates tenant/access/confirmation regardless of UI. Preserve exact human confirmation for consequential writes. Avoid arbitrary generated code, HTML injection, unexpected navigation, external fetch or credentials inside iframe.
4. Test data-to-mark accuracy, visual accessibility, small screens and keyboard, state consistency after reload, undo/retry and no-network/error states. Render actual values using deterministic charting. Use mock/replay tests for stream, screenshot diff and end-to-end tests for action semantics.
5. Before implementation record candidate protocol and renderer, supported host/version, data contracts, action permissions, provenance, source/export and fallback. Include design diagrams and mockups as proposals; no fake measured metrics.
