# cross stack / scaffolds — part 1/1

Page 26 of 28 · [Contents](../report.md) · [Previous](024-cross-stack-tools.md) · [Next](026-discovered-patterns.md)

**6 candidates · APPLY: 1, EVALUATE: 4, NOT_APPLICABLE: 1**

## Retain existing layout — NOT_APPLICABLE

**Candidate ID:** `8ecabbcc401d2188` · **Catalogue:** references/scaffolding.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE

**Next action:** skip

### Structured argument

- **Basis:** CONSTRAINT
- **Premise:** No existing layout to retain
- **Analysis:** Greenfield project
- **Tradeoff:** Retaining existing layout only applies to rework; there is no layout to retain in a greenfield project
- **Conclusion:** REJECT: greenfield project; this scaffold option only applies to existing repositories

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## Minimal native scaffold — APPLY

**Candidate ID:** `1ddf8e9c9b8deef8` · **Catalogue:** references/scaffolding.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** APPLY: preferred greenfield scaffold

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** uv init --lib minimal native scaffold is preferred
- **Analysis:** uv creates pyproject.toml + src/email_extraction_agent/ + tests/; minimal and idiomatic
- **Tradeoff:** Minimal dependency footprint; aligns with Python 2024 standards
- **Conclusion:** APPLY: preferred greenfield scaffold

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** GENERATOR
- **Bounded task:** uv init --lib as the selected scaffold command
- **Contract:** Same as stack scaffold above; uv is the canonical Python 2024 tool
- **Fixtures:** uv build + uv run pytest after init
- **Promotion criteria:** Clean scaffold builds and runs tests
- **Human oversight:** Human approves before scaffold is executed

---

## Reviewed reference template — EVALUATE

**Candidate ID:** `7388b31807df5334` · **Catalogue:** references/scaffolding.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** EVALUATE: check anthropic-quickstarts first

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Check for reviewed Python agent reference templates
- **Analysis:** Look for anthropic-quickstarts Python agent template before manual scaffold
- **Tradeoff:** Only use if template matches project shape
- **Conclusion:** EVALUATE: check anthropic-quickstarts first

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## Cookiecutter — EVALUATE

**Candidate ID:** `05d21abac6a05c0b` · **Catalogue:** references/scaffolding.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** EVALUATE: lower priority than uv native scaffold

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Cookiecutter python agent template if available
- **Analysis:** cookiecutter gh:audreyfeldroy/cookiecutter-pypackage or agent-specific template
- **Tradeoff:** Only if template closely matches needs
- **Conclusion:** EVALUATE: lower priority than uv native scaffold

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## Copier — EVALUATE

**Candidate ID:** `1dfc15071d26cef3` · **Catalogue:** references/scaffolding.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** EVALUATE: use if org template available

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Copier as alternative scaffold tool
- **Analysis:** Copier supports updatable templates; useful if organization has a standard Python template
- **Tradeoff:** Prefer uv native if no org template exists
- **Conclusion:** EVALUATE: use if org template available

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## GitHub template repositories — EVALUATE

**Candidate ID:** `09eb9ccd2398ef42` · **Catalogue:** references/scaffolding.md

**Decision ownership:** HUMAN_REVIEW

**Source:** greenfield design

**Reason:** EVALUATE: check before manual scaffold

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** GitHub template repositories for Python agents
- **Analysis:** Check anthropic-quickstarts and msgraph-sdk-python samples for agent starter templates
- **Tradeoff:** Only adopt if template matches shape closely
- **Conclusion:** EVALUATE: check before manual scaffold

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---


[Contents](../report.md) · [Previous](024-cross-stack-tools.md) · [Next](026-discovered-patterns.md)
