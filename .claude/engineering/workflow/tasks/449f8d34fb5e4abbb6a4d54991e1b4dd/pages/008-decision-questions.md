# Human decision questions — part 1

Page 9 of 28 · [Contents](../report.md) · [Previous](007-decision-policy.md) · [Next](009-decision-questions.md)

## Layered / N-Tier

- **Decision ID:** `candidate:a87e50649db7e40d`
- **Category:** critical_candidate
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "architecture", "source": "greenfield design", "reason": "APPLY: clean separation, testable, right fit for pipeline", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Clear layer separation fits pipeline: source → extract → validate → persist", "analysis": "Layered/N-Tier maps naturally to email_source, extractor, validator, storage modules", "tradeoff": "Slight rigidity between layers; acceptable for small project", "conclusion": "APPLY: clean separation, testable, right fit for pipeline"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Hexagonal / Clean Architecture

- **Decision ID:** `candidate:860ec9deb36e3837`
- **Category:** critical_candidate
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"group": "architecture", "source": "greenfield design", "reason": "EVALUATE: consider if testability is high priority", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Ports/adapters would isolate email source and DB for testing", "analysis": "Hexagonal lets us swap MS Graph mock easily; benefits outweigh complexity for testable extraction", "tradeoff": "Adds interface overhead for a small codebase", "conclusion": "EVALUATE: consider if testability is high priority"}, "automation": "DEFER"}

Review this exact choice; approve it or return the plan for revision.

## Modular monolith

- **Decision ID:** `candidate:143e923c77cfb1dd`
- **Category:** critical_candidate
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "architecture", "source": "greenfield design", "reason": "APPLY: right size for autonomous batch agent", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Single deployable with clear modules: scheduler, graph_client, extractor, storage", "analysis": "Modular monolith fits: easy to understand, deploy, and extend without microservice complexity", "tradeoff": "Harder to scale independently (not needed at this volume)", "conclusion": "APPLY: right size for autonomous batch agent"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Adapter

- **Decision ID:** `candidate:cd3222f455ce56a0`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "design", "source": "greenfield design", "reason": "APPLY: isolates M365 and DB as swappable adapters", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Adapter pattern for Graph API and SQLite isolates external dependencies", "analysis": "GraphAdapter wraps msgraph-sdk; SQLiteAdapter wraps DB operations; both swappable in tests", "tradeoff": "Slight indirection cost; justified by testability", "conclusion": "APPLY: isolates M365 and DB as swappable adapters"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Facade

- **Decision ID:** `candidate:c1ffa776d90fcc48`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "design", "source": "greenfield design", "reason": "APPLY: Graph API is complex; facade reduces coupling", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Facade simplifies MS Graph API surface to email extraction operations", "analysis": "GraphEmailFacade exposes only get_unread_emails() and mark_processed(); hides Graph complexity", "tradeoff": "Adds one layer; worth it for Graph API complexity", "conclusion": "APPLY: Graph API is complex; facade reduces coupling"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Strategy

- **Decision ID:** `candidate:4d6aabfe12e37d4f`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "design", "source": "greenfield design", "reason": "APPLY: enables extraction strategy evolution without rewrite", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Strategy for extraction: structured output vs few-shot prompt fallback", "analysis": "ExtractionStrategy allows swapping between tool-use extraction and prompt-based extraction", "tradeoff": "Small overhead; enables A/B testing extraction quality", "conclusion": "APPLY: enables extraction strategy evolution without rewrite"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Repository

- **Decision ID:** `candidate:4c66b72b26dbab07`
- **Category:** critical_candidate
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "data_contracts", "source": "greenfield design", "reason": "APPLY: standard pattern for data access; enables mocking", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Repository pattern isolates SQLite persistence from extraction logic", "analysis": "EmailRepository interface with SQLiteEmailRepository implementation; mockable in tests", "tradeoff": "Thin layer of abstraction worth testability benefit", "conclusion": "APPLY: standard pattern for data access; enables mocking"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## DTO

- **Decision ID:** `candidate:ba19e5379a11fe58`
- **Category:** critical_candidate
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "data_contracts", "source": "greenfield design", "reason": "APPLY: typed contract prevents bad data reaching DB", "argument": {"basis": "REQUIREMENT", "premise": "DTOs define extracted fields contract between extractor and storage", "analysis": "ExtractedEmail dataclass with typed fields; validates extraction output before DB write", "tradeoff": "Minimal overhead; Pydantic BaseModel recommended", "conclusion": "APPLY: typed contract prevents bad data reaching DB"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](007-decision-policy.md) · [Next](009-decision-questions.md)
