# architecture — part 1/1

Page 19 of 28 · [Contents](../report.md) · [Previous](017-candidate-directory.md) · [Next](019-design.md)

**8 candidates · APPLY: 2, EVALUATE: 1, REJECT: 4, DEFER: 1**

## MVC — REJECT

**Candidate ID:** `1ac347a7b2d5e3de` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: wrong abstraction for headless automation

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** No UI or controller layer; headless batch agent
- **Analysis:** MVC assumes view+controller; email extraction agent has no presentation layer
- **Tradeoff:** Adopting MVC would force adding a presentation layer where none is needed, increasing complexity
- **Conclusion:** REJECT: MVC assumes a user-facing view; headless batch agent has no presentation concern

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## MVVM — REJECT

**Candidate ID:** `70281eaa18255fb5` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: not applicable without UI

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** No UI; MVVM is for data-binding UIs
- **Analysis:** MVVM requires a view to bind; autonomous agent produces no UI output
- **Tradeoff:** MVVM requires a reactive binding layer; no such layer exists in a batch Python pipeline
- **Conclusion:** REJECT: MVVM is for data-binding UIs; autonomous batch agent produces no UI output

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## Layered / N-Tier — APPLY

**Candidate ID:** `a87e50649db7e40d` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: clean separation, testable, right fit for pipeline

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Clear layer separation fits pipeline: source → extract → validate → persist
- **Analysis:** Layered/N-Tier maps naturally to email_source, extractor, validator, storage modules
- **Tradeoff:** Slight rigidity between layers; acceptable for small project
- **Conclusion:** APPLY: clean separation, testable, right fit for pipeline

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** Define src/email_extraction_agent/ layer structure: sources, extraction, storage, scheduler
- **Contract:** Each layer exposes typed interfaces; no cross-layer direct imports except through interfaces
- **Fixtures:** Layer boundary unit tests with mocked adapters
- **Promotion criteria:** All layer tests pass; no circular imports detected by ruff
- **Human oversight:** Human reviews module boundaries before scaffold is accepted

---

## Hexagonal / Clean Architecture — EVALUATE

**Candidate ID:** `860ec9deb36e3837` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** EVALUATE: consider if testability is high priority

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Ports/adapters would isolate email source and DB for testing
- **Analysis:** Hexagonal lets us swap MS Graph mock easily; benefits outweigh complexity for testable extraction
- **Tradeoff:** Adds interface overhead for a small codebase
- **Conclusion:** EVALUATE: consider if testability is high priority

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## Vertical Slice Architecture — DEFER

**Candidate ID:** `fc4b67c68c6c4c3b` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** DEFER: revisit if agent grows to multiple domains

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Vertical slice groups by feature; single feature agent doesn't benefit
- **Analysis:** Only one domain slice (email extraction); no cross-slice isolation benefit
- **Tradeoff:** Vertical slice benefits arise with multiple distinct features; single-domain agent has only one slice
- **Conclusion:** DEFER: revisit if agent grows to handle multiple email processing domains

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## Event-driven architecture — REJECT

**Candidate ID:** `2d6adf5e33b69849` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: batch cron sufficient for stated volume

**Next action:** skip

### Structured argument

- **Basis:** CONSTRAINT
- **Premise:** Event-driven adds broker overhead not justified at decenas/día batch
- **Analysis:** Async event queue useful at high volume; batch cron is simpler and reliable at low volume
- **Tradeoff:** Event-driven adds broker (Kafka/RabbitMQ) infrastructure with no throughput benefit at decenas/día
- **Conclusion:** REJECT: batch cron sufficient; event broker adds ops overhead without measurable benefit at this volume

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## Modular monolith — APPLY

**Candidate ID:** `143e923c77cfb1dd` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: right size for autonomous batch agent

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Single deployable with clear modules: scheduler, graph_client, extractor, storage
- **Analysis:** Modular monolith fits: easy to understand, deploy, and extend without microservice complexity
- **Tradeoff:** Harder to scale independently (not needed at this volume)
- **Conclusion:** APPLY: right size for autonomous batch agent

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** Single deployable Python package with explicit internal module boundaries
- **Contract:** pyproject.toml defines package; modules import only through public __init__.py
- **Fixtures:** Integration test verifying full pipeline end-to-end with mocked Graph and SQLite
- **Promotion criteria:** uv build succeeds; full pipeline integration test passes
- **Human oversight:** Human approves package structure before implementation begins

---

## Microservices — REJECT

**Candidate ID:** `fde0023f2dd1e8aa` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: overkill for this scale and team size

**Next action:** skip

### Structured argument

- **Basis:** CONSTRAINT
- **Premise:** Microservices require infrastructure overhead not justified at decenas/día
- **Analysis:** Distributed deployment, service mesh, inter-service comms for a single-domain agent is excessive
- **Tradeoff:** Microservices require service mesh, distributed tracing, inter-service auth; unjustified for single-domain agent
- **Conclusion:** REJECT: ops complexity vastly exceeds benefit at decenas/día single-domain workload

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---


[Contents](../report.md) · [Previous](017-candidate-directory.md) · [Next](019-design.md)
