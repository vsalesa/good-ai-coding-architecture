---
name: architecture-selection
description: Use when choosing architecture styles, module boundaries, deployment topology or changing approved architectural decisions.
---

# Architecture selection and human approval

Separate independent axes rather than treating patterns as mutually exclusive.
- UI separation: MVC, MVVM (Django uses MVT terminology; React hooks alone are not MVVM).
- Organization: layered, hexagonal/clean, vertical slice.
- Deployment: conventional monolith, modular monolith, microservices.
- Interaction: synchronous request/response, events, batch.
- Data/API: repository/DTO where justified, CQRS only for significant read/write asymmetry, REST/GraphQL/gRPC as appropriate.

Read [Architecture and design catalogue](../../engineering/references/patterns.md). Evaluate domain complexity, runtime, scalability, data consistency, operational burden, tests and human navigability. Prefer the least complex structure that satisfies constraints; not every project needs microservices or multiple layers.

Provide 2–3 grounded alternatives with concrete file trees, dependencies and implications. Document rejected alternatives. Ask the human to choose architecture AND generator/template, including an explicit no-scaffold/retain option. Wait. After explicit approval, ask the human to record/verify the selected decision in .claude/engineering/decision.json and an ADR. The starter gate checks presence of the record, not identity; protect it in review/CI.

Turn approved design into module ownership, public interfaces, allowed dependency directions, naming, configuration and test policies. Route scaffolding and quality-enforcement. Reopen approval for consequential migrations, not routine choices.
