# Human decision questions — part 5

Page 13 of 28 · [Contents](../report.md) · [Previous](011-decision-questions.md) · [Next](013-decision-questions.md)

## Microservices

- **Decision ID:** `options:8`
- **Category:** architecture
- **Proposed choice:** "REJECT"
- **Evidence / rationale:** {"name": "Microservices", "evidence": "greenfield design", "tradeoff": "Microservices require service mesh, distributed tracing, inter-service auth; unjustified for single-domain agent", "decision": "REJECT"}

Review this exact choice; approve it or return the plan for revision.

## Minimal native scaffold

- **Decision ID:** `options:9`
- **Category:** architecture
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"name": "Minimal native scaffold", "evidence": "greenfield design", "tradeoff": "Minimal dependency footprint; aligns with Python 2024 standards", "decision": "APPLY"}

Review this exact choice; approve it or return the plan for revision.

## Reviewed reference template

- **Decision ID:** `options:10`
- **Category:** architecture
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"name": "Reviewed reference template", "evidence": "greenfield design", "tradeoff": "Only use if template matches project shape", "decision": "EVALUATE"}

Review this exact choice; approve it or return the plan for revision.

## Cookiecutter

- **Decision ID:** `options:11`
- **Category:** architecture
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"name": "Cookiecutter", "evidence": "greenfield design", "tradeoff": "Only if template closely matches needs", "decision": "EVALUATE"}

Review this exact choice; approve it or return the plan for revision.

## Copier

- **Decision ID:** `options:12`
- **Category:** architecture
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"name": "Copier", "evidence": "greenfield design", "tradeoff": "Prefer uv native if no org template exists", "decision": "EVALUATE"}

Review this exact choice; approve it or return the plan for revision.

## GitHub template repositories

- **Decision ID:** `options:13`
- **Category:** architecture
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"name": "GitHub template repositories", "evidence": "greenfield design", "tradeoff": "Only adopt if template matches shape closely", "decision": "EVALUATE"}

Review this exact choice; approve it or return the plan for revision.

## git

- **Decision ID:** `tools:1`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T1", "name": "git", "version": "2.x", "source": "greenfield design", "operation": "version control for all source files", "decision": "APPLY", "reason": "APPLY"}

Review this exact choice; approve it or return the plan for revision.

## native-anthropic-sdk

- **Decision ID:** `tools:2`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T2", "name": "native-anthropic-sdk", "version": "&gt;=0.40.0", "source": "GREENFIELD_DESIGN", "operation": "Claude tool_use API for structured email field extraction", "decision": "APPLY", "reason": "APPLY: primary LLM client for extraction"}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](011-decision-questions.md) · [Next](013-decision-questions.md)
