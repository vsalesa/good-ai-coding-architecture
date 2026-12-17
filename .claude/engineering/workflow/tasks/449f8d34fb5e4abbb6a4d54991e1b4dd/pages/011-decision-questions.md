# Human decision questions — part 4

Page 12 of 28 · [Contents](../report.md) · [Previous](010-decision-questions.md) · [Next](012-decision-questions.md)

## Unknowns

- **Decision ID:** `plan:unknowns`
- **Category:** unknowns
- **Proposed choice:** ["Exact schema of target emails (field names and types) — requires sample emails from user before finalizing ExtractedEmail DTO", "Azure App Registration exists and has Mail.Read permission — requires confirmation from user", "Acceptable extraction accuracy threshold — requires user definition for promotion gate", "Whether extracted emails need deduplication across runs — watermark assumed via email ID cursor"]
- **Evidence / rationale:** {"source": "sealed structured plan"}

Review this exact choice; approve it or return the plan for revision.

## MVC

- **Decision ID:** `options:1`
- **Category:** architecture
- **Proposed choice:** "REJECT"
- **Evidence / rationale:** {"name": "MVC", "evidence": "greenfield design", "tradeoff": "Adopting MVC would force adding a presentation layer where none is needed, increasing complexity", "decision": "REJECT"}

Review this exact choice; approve it or return the plan for revision.

## MVVM

- **Decision ID:** `options:2`
- **Category:** architecture
- **Proposed choice:** "REJECT"
- **Evidence / rationale:** {"name": "MVVM", "evidence": "greenfield design", "tradeoff": "MVVM requires a reactive binding layer; no such layer exists in a batch Python pipeline", "decision": "REJECT"}

Review this exact choice; approve it or return the plan for revision.

## Layered / N-Tier

- **Decision ID:** `options:3`
- **Category:** architecture
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"name": "Layered / N-Tier", "evidence": "greenfield design", "tradeoff": "Slight rigidity between layers; acceptable for small project", "decision": "APPLY"}

Review this exact choice; approve it or return the plan for revision.

## Hexagonal / Clean Architecture

- **Decision ID:** `options:4`
- **Category:** architecture
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"name": "Hexagonal / Clean Architecture", "evidence": "greenfield design", "tradeoff": "Adds interface overhead for a small codebase", "decision": "EVALUATE"}

Review this exact choice; approve it or return the plan for revision.

## Vertical Slice Architecture

- **Decision ID:** `options:5`
- **Category:** architecture
- **Proposed choice:** "DEFER"
- **Evidence / rationale:** {"name": "Vertical Slice Architecture", "evidence": "greenfield design", "tradeoff": "Vertical slice benefits arise with multiple distinct features; single-domain agent has only one slice", "decision": "DEFER"}

Review this exact choice; approve it or return the plan for revision.

## Event-driven architecture

- **Decision ID:** `options:6`
- **Category:** architecture
- **Proposed choice:** "REJECT"
- **Evidence / rationale:** {"name": "Event-driven architecture", "evidence": "greenfield design", "tradeoff": "Event-driven adds broker (Kafka/RabbitMQ) infrastructure with no throughput benefit at decenas/día", "decision": "REJECT"}

Review this exact choice; approve it or return the plan for revision.

## Modular monolith

- **Decision ID:** `options:7`
- **Category:** architecture
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"name": "Modular monolith", "evidence": "greenfield design", "tradeoff": "Harder to scale independently (not needed at this volume)", "decision": "APPLY"}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](010-decision-questions.md) · [Next](012-decision-questions.md)
