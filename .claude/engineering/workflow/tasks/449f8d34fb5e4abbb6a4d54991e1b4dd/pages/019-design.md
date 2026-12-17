# design — part 1/2

Page 20 of 28 · [Contents](../report.md) · [Previous](018-architecture.md) · [Next](020-design.md)

**8 candidates · APPLY: 3, EVALUATE: 2, REJECT: 3**

## Factory Method — EVALUATE

**Candidate ID:** `f2dd96dda030065f` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** EVALUATE: add if extraction schema varies by email type

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Factory for extractor variants if schema differs by email type
- **Analysis:** If emails have multiple schemas (invoice vs notification), factory creates right extractor
- **Tradeoff:** Add only if 2+ extractor variants needed
- **Conclusion:** EVALUATE: add if extraction schema varies by email type

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## Builder — REJECT

**Candidate ID:** `34ed4a0f9380e281` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: not applicable for flat extraction DTOs

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Builder pattern not needed for simple data extraction pipeline
- **Analysis:** No complex object construction required; DTOs are flat records
- **Tradeoff:** Builder adds verbosity for constructing simple flat DTOs that Pydantic handles natively
- **Conclusion:** REJECT: Pydantic BaseModel handles DTO construction; Builder adds boilerplate without benefit

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## Singleton — REJECT

**Candidate ID:** `a1593297e0a056de` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: use dependency injection instead

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Singleton is an anti-pattern; use DI for shared resources
- **Analysis:** Database connection and Graph client should be injected, not global singletons
- **Tradeoff:** Singleton creates global mutable state, breaking test isolation and preventing parallel execution
- **Conclusion:** REJECT: use constructor injection instead; Singleton is an anti-pattern in testable code

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## Adapter — APPLY

**Candidate ID:** `cd3222f455ce56a0` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: isolates M365 and DB as swappable adapters

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Adapter pattern for Graph API and SQLite isolates external dependencies
- **Analysis:** GraphAdapter wraps msgraph-sdk; SQLiteAdapter wraps DB operations; both swappable in tests
- **Tradeoff:** Slight indirection cost; justified by testability
- **Conclusion:** APPLY: isolates M365 and DB as swappable adapters

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** GraphEmailAdapter and SQLiteStorageAdapter wrapping external dependencies
- **Contract:** Adapters implement typed Protocol interfaces; interchangeable in tests
- **Fixtures:** Unit tests with MockGraphAdapter and MockStorageAdapter
- **Promotion criteria:** All adapter unit tests pass; mypy finds no type errors
- **Human oversight:** Human reviews adapter interfaces before implementation

---

## Decorator — EVALUATE

**Candidate ID:** `38cf83b31ba24d62` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** EVALUATE: use tenacity library instead if retry is needed

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Decorator for retry and logging wrapping of Graph API calls
- **Analysis:** @retry and @log decorators on Graph calls add resilience without cluttering core logic
- **Tradeoff:** Only needed if retry logic is reused across multiple tools
- **Conclusion:** EVALUATE: use tenacity library instead if retry is needed

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## Facade — APPLY

**Candidate ID:** `c1ffa776d90fcc48` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: Graph API is complex; facade reduces coupling

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Facade simplifies MS Graph API surface to email extraction operations
- **Analysis:** GraphEmailFacade exposes only get_unread_emails() and mark_processed(); hides Graph complexity
- **Tradeoff:** Adds one layer; worth it for Graph API complexity
- **Conclusion:** APPLY: Graph API is complex; facade reduces coupling

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** GraphEmailFacade exposing get_unread_emails(), mark_processed() over MS Graph SDK
- **Contract:** Facade returns typed EmailMessage objects; hides Graph pagination and auth
- **Fixtures:** Unit tests mocking msgraph-sdk responses
- **Promotion criteria:** Facade unit tests pass; no Graph SDK calls outside facade
- **Human oversight:** Human reviews facade API surface before implementation

---

## Strategy — APPLY

**Candidate ID:** `4d6aabfe12e37d4f` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: enables extraction strategy evolution without rewrite

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Strategy for extraction: structured output vs few-shot prompt fallback
- **Analysis:** ExtractionStrategy allows swapping between tool-use extraction and prompt-based extraction
- **Tradeoff:** Small overhead; enables A/B testing extraction quality
- **Conclusion:** APPLY: enables extraction strategy evolution without rewrite

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** ExtractionStrategy Protocol with ToolUseStrategy as default implementation
- **Contract:** Strategy.extract(email: EmailMessage) -&gt; ExtractedEmail; swappable at runtime
- **Fixtures:** Unit test for each strategy with sample email fixtures
- **Promotion criteria:** Strategy tests pass; extraction accuracy &gt;95% on fixture set
- **Human oversight:** Human approves strategy interface and fixture set

---

## Observer — REJECT

**Candidate ID:** `d1dc99bd5e7018c0` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: synchronous pipeline has no use for observer

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Observer not needed for synchronous batch pipeline
- **Analysis:** No async event notification required; pipeline is sequential read→extract→save
- **Tradeoff:** Observer pattern adds async notification overhead for a synchronous sequential pipeline
- **Conclusion:** REJECT: synchronous pipeline has no use for observer; adds complexity without benefit

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---


[Contents](../report.md) · [Previous](018-architecture.md) · [Next](020-design.md)
