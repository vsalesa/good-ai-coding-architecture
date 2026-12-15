---
name: agentic-ui
description: Design agent-user interaction, A2UI, AG-UI, OpenUI Lang, MCP Apps, generative UI, agentic charts, dashboards, graph visualization and human approval interfaces.
---

# Separate agent interaction, data, and rendering

Read the [agentic UI and visualization catalogue](../../engineering/references/agentic-ui.md). Choose whether text, a fixed tool widget, catalog-based generated layout, embedded MCP app, progressive workflow UI, or a full custom UI meets the need. Evaluate AG-UI, A2UI, OpenUI Lang, MCP Apps and component libraries as distinct layers; use only the protocols required by the host and use case.

Render trusted native components from typed specifications, validated data and explicit allowed actions. Keep UI catalogs, schemas, style tokens, localization, application state, data queries and business rules in distinct modules. Do not generate unrestricted HTML/JS when existing components or chart schemas suffice. Server-side action authorization and validation remain mandatory; never trust a form, UI event or generated chart spec as proof of approval.

For visualizations, retrieve/compute values using authorized deterministic queries/tools; attach dataset/version, filters, units, aggregation, provenance and uncertainty. Let the model select an approved chart or graph type, not invent values, arbitrary layout code or misleading axis scales. Validate chart spec and exact data separately, render with vetted Vega-Lite/ECharts/etc. and provide accessible summaries/table equivalents. Distinguish architecture graphs, current execution traces, RAG knowledge graphs and quantitative charts. Use Mermaid/PlantUML/Graphviz or native graph components from typed graph edges; do not infer graph state from narrative.

Test schema handling, streaming/partial state, reconnection, cancel/approve/deny paths, accessibility, responsive layouts, visual regression, malicious props, xss/egress and cross-tenant state. Record relevant UI choices, previews and fallback behavior in the plan report. Recommend relevant approved skills/tooling; no unreviewed install.
