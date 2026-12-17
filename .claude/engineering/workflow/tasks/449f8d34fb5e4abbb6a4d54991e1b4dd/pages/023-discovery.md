# discovery — part 1/1

Page 24 of 28 · [Contents](../report.md) · [Previous](022-quality.md) · [Next](024-cross-stack-tools.md)

**6 candidates · APPLY: 4, EVALUATE: 1, NOT_APPLICABLE: 1**

## Specialist skill search — APPLY

**Candidate ID:** `c1421a8326787c7b` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** APPLY: specialist skills consulted

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** ai-agent-architecture, agent-tool-protocols, langchain skills searched
- **Analysis:** Skills loaded: ai-agent-architecture, architecture-discovery, agent-runtime-patterns
- **Tradeoff:** Skills found and loaded
- **Conclusion:** APPLY: specialist skills consulted

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** GAICA skill system: ai-agent-architecture, architecture-discovery loaded
- **Reason:** greenfield: EXISTING/REUSE

---

## Superpowers availability — APPLY

**Candidate ID:** `a2e7408a7326324d` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** APPLY

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Superpowers skills available: ai-agent-architecture loaded
- **Analysis:** ai-agent-architecture skill active; langgraph, langchain skills available
- **Tradeoff:** Skills consulted before architecture selection
- **Conclusion:** APPLY

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** Claude Code Superpowers skills: ai-agent-architecture, langgraph-fundamentals available
- **Reason:** greenfield: EXISTING/REUSE

---

## Stack-native scaffolds/templates — APPLY

**Candidate ID:** `07ab1ff1e81a0ad0` · **Catalogue:** toolbox.json

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: use uv init as base scaffold

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Python uv scaffold with src layout is the native scaffold
- **Analysis:** uv init --lib creates pyproject.toml + src/ layout; standard Python 2024 practice
- **Tradeoff:** Minimal native scaffold preferred for greenfield
- **Conclusion:** APPLY: use uv init as base scaffold

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** GENERATOR
- **Bounded task:** uv init email-extraction-agent --lib generates pyproject.toml + src layout
- **Contract:** uv init output: pyproject.toml, src/email_extraction_agent/__init__.py, tests/
- **Fixtures:** Verify scaffold with uv build succeeds after init
- **Promotion criteria:** uv build produces wheel; uv run pytest tests/ passes on empty scaffold
- **Human oversight:** Human approves scaffold structure and pyproject.toml dependencies

---

## AST codemods and migrations — NOT_APPLICABLE

**Candidate ID:** `634b5d8a807a6180` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE

**Next action:** skip

### Structured argument

- **Basis:** CONSTRAINT
- **Premise:** No existing codebase to migrate
- **Analysis:** Greenfield project; no AST codemods needed
- **Tradeoff:** AST codemods require existing source code to transform; greenfield project has no code to migrate
- **Conclusion:** REJECT for now: greenfield has no existing code; revisit if codebase grows and refactoring is needed

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## Existing reference implementation — EVALUATE

**Candidate ID:** `8823f18b9363031e` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** EVALUATE: check official examples for mail access patterns

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** msgraph-sdk-python has official email extraction examples
- **Analysis:** Microsoft Graph Python SDK examples cover mail reading; check for extraction agent patterns
- **Tradeoff:** Review before finalizing Graph client approach
- **Conclusion:** EVALUATE: check official examples for mail access patterns

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** PARTIAL
- **Disposition:** REUSE
- **Existing tool:** msgraph-sdk-python samples at github.com/microsoftgraph/msgraph-sdk-python
- **Reason:** greenfield: PARTIAL/REUSE

---

## Testing and contract tools — APPLY

**Candidate ID:** `a1bdd1c5f20adab4` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** APPLY: pytest + pydantic validation mandatory

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** pytest + pydantic schema validation as testing contract
- **Analysis:** pytest for unit tests; Pydantic BaseModel validates extraction output schema; hypothesis for edge cases
- **Tradeoff:** Standard Python testing stack
- **Conclusion:** APPLY: pytest + pydantic validation mandatory

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** pytest&gt;=8.0, pydantic&gt;=2.0, hypothesis&gt;=6.0 (pip-installable)
- **Reason:** greenfield: EXISTING/REUSE

---


[Contents](../report.md) · [Previous](022-quality.md) · [Next](024-cross-stack-tools.md)
