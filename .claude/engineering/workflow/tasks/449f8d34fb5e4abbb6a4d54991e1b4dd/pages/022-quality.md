# quality — part 1/1

Page 23 of 28 · [Contents](../report.md) · [Previous](021-data-contracts.md) · [Next](023-discovery.md)

**4 candidates · APPLY: 4**

## SOLID — APPLY

**Candidate ID:** `d413ba2fb0003a0d` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: mandatory quality baseline

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** SOLID principles applied throughout
- **Analysis:** Single responsibility per module; open/closed for extraction strategies; interface segregation for adapters
- **Tradeoff:** Always applicable; enforced by quality gate
- **Conclusion:** APPLY: mandatory quality baseline

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** RULESET
- **Bounded task:** ruff + mypy configuration enforcing SOLID principles via linting rules
- **Contract:** pyproject.toml ruff rules cover SRP, OCP via linting; mypy strict mode
- **Fixtures:** CI lint gate fails on SOLID violations
- **Promotion criteria:** ruff check passes with zero violations; mypy --strict passes
- **Human oversight:** Human reviews ruff rule selection

---

## DRY — APPLY

**Candidate ID:** `a692a852926ac032` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: mandatory quality baseline

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** DRY prevents duplicate extraction logic
- **Analysis:** Shared prompt templates and schema validators; no copy-paste extraction code
- **Tradeoff:** Always applicable
- **Conclusion:** APPLY: mandatory quality baseline

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** RULESET
- **Bounded task:** ruff duplicate detection and shared prompt template module
- **Contract:** No copy-pasted extraction prompts; shared constants in config module
- **Fixtures:** ruff --select=F811 catches duplicate definitions
- **Promotion criteria:** ruff check passes; no duplicate prompt strings in codebase
- **Human oversight:** Human reviews shared config module structure

---

## KISS — APPLY

**Candidate ID:** `5fe6c99a3f2ee1ba` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: guard against over-engineering

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** KISS: start with simplest viable extraction
- **Analysis:** Deterministic DAG before ReAct; structured output before chain-of-thought; SQLite before Postgres
- **Tradeoff:** Critical for maintainability
- **Conclusion:** APPLY: guard against over-engineering

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** RULESET
- **Bounded task:** Complexity limits via ruff McCabe complexity rule (C901) max-complexity=10
- **Contract:** No function exceeds complexity 10; no premature abstractions
- **Fixtures:** ruff --select=C901 CI gate
- **Promotion criteria:** ruff check passes; architecture review confirms no premature abstraction
- **Human oversight:** Human reviews complexity threshold before CI enforcement

---

## Dependency injection — APPLY

**Candidate ID:** `626059350bd63986` · **Catalogue:** references/patterns.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: testability requirement

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** DI enables testing email source and DB without real credentials
- **Analysis:** Constructor injection for GraphAdapter and EmailRepository; pytest fixtures mock both
- **Tradeoff:** Essential for unit testing
- **Conclusion:** APPLY: testability requirement

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** Constructor injection for GraphAdapter and EmailRepository throughout pipeline
- **Contract:** No direct instantiation of external dependencies in core logic; injected via __init__
- **Fixtures:** pytest fixtures providing mock dependencies; no real API calls in unit tests
- **Promotion criteria:** Unit tests run without network; all DI points verified by mypy
- **Human oversight:** Human reviews injection points before implementation

---


[Contents](../report.md) · [Previous](021-data-contracts.md) · [Next](023-discovery.md)
