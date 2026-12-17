# data contracts — part 1/1

Page 22 of 28 · [Contents](../report.md) · [Previous](020-design.md) · [Next](022-quality.md)

**6 candidates · APPLY: 2, REJECT: 1, NOT_APPLICABLE: 3**

## Repository — APPLY

**Candidate ID:** `4c66b72b26dbab07` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: standard pattern for data access; enables mocking

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Repository pattern isolates SQLite persistence from extraction logic
- **Analysis:** EmailRepository interface with SQLiteEmailRepository implementation; mockable in tests
- **Tradeoff:** Thin layer of abstraction worth testability benefit
- **Conclusion:** APPLY: standard pattern for data access; enables mocking

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** EmailRepository Protocol with SQLiteEmailRepository implementation
- **Contract:** repository.save(email: ExtractedEmail) -&gt; None; repository.exists(email_id) -&gt; bool
- **Fixtures:** Unit tests with in-memory SQLite; integration test with real file DB
- **Promotion criteria:** All repository tests pass; schema migration idempotent
- **Human oversight:** Human reviews DB schema before implementation

---

## DTO — APPLY

**Candidate ID:** `ba19e5379a11fe58` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: typed contract prevents bad data reaching DB

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** DTOs define extracted fields contract between extractor and storage
- **Analysis:** ExtractedEmail dataclass with typed fields; validates extraction output before DB write
- **Tradeoff:** Minimal overhead; Pydantic BaseModel recommended
- **Conclusion:** APPLY: typed contract prevents bad data reaching DB

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** ExtractedEmail Pydantic BaseModel with all extracted fields typed and validated
- **Contract:** Pydantic model validates on construction; .model_dump() produces DB-ready dict
- **Fixtures:** Validation unit tests with valid and invalid extraction samples
- **Promotion criteria:** All validation tests pass; mypy --strict passes on models
- **Human oversight:** Human approves field schema before implementation

---

## CQRS — REJECT

**Candidate ID:** `5e9ec0b31eb5b023` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: simple CRUD sufficient

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** CQRS overkill for simple append-only extraction pipeline
- **Analysis:** Separating read/write models adds complexity; no complex query requirements
- **Tradeoff:** CQRS separates read/write models adding dual-schema complexity without benefit for simple append pipeline
- **Conclusion:** REJECT: simple append-only persistence; CQRS complexity unjustified at this scale

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## REST — NOT_APPLICABLE

**Candidate ID:** `8299a2acb3663e30` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE: no service API needed

**Next action:** skip

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** No REST API exposed; internal autonomous agent
- **Analysis:** Agent runs as batch job; no external HTTP interface required
- **Tradeoff:** Adding a REST layer would expose extraction internals and require auth/versioning for no current consumer
- **Conclusion:** REJECT: no external HTTP consumer exists; internal autonomous agent requires no REST interface

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## GraphQL — NOT_APPLICABLE

**Candidate ID:** `8816ecb1214eb6d6` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE

**Next action:** skip

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** No query API needed
- **Analysis:** GraphQL requires a schema and resolver layer; not applicable for batch agent
- **Tradeoff:** GraphQL schema + resolver layer adds development overhead with no current query consumer
- **Conclusion:** REJECT: no query API requirement; GraphQL overkill for internal batch agent

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## gRPC — NOT_APPLICABLE

**Candidate ID:** `e5dd8b3bb74814c5` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE

**Next action:** skip

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** No inter-service communication
- **Analysis:** gRPC requires service-to-service comms; this is a standalone agent
- **Tradeoff:** gRPC requires protobuf definitions and service-to-service infrastructure for a standalone agent
- **Conclusion:** REJECT: no inter-service communication required; standalone agent needs no RPC layer

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---


[Contents](../report.md) · [Previous](020-design.md) · [Next](022-quality.md)
