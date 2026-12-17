# cross stack / tools — part 1/1

Page 25 of 28 · [Contents](../report.md) · [Previous](023-discovery.md) · [Next](025-cross-stack-scaffolds.md)

**3 candidates · APPLY: 1, NOT_APPLICABLE: 2**

## git — APPLY

**Candidate ID:** `88a67290387b5e5e` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** APPLY

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** git for version control
- **Analysis:** Standard version control for all source files
- **Tradeoff:** Mandatory
- **Conclusion:** APPLY

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** git 2.x (Homebrew, available on PATH)
- **Reason:** greenfield: EXISTING/REUSE

---

## ast-grep — NOT_APPLICABLE

**Candidate ID:** `471627a2f9be67b5` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE

**Next action:** skip

### Structured argument

- **Basis:** CONSTRAINT
- **Premise:** No existing codebase for AST-grep analysis
- **Analysis:** Greenfield; ast-grep not needed without existing code to analyze
- **Tradeoff:** ast-grep requires existing codebase with established patterns to analyze; irrelevant for greenfield
- **Conclusion:** REJECT for greenfield phase: add to CI pipeline after implementation completes

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## semgrep — NOT_APPLICABLE

**Candidate ID:** `39b054fe377e1b13` · **Catalogue:** toolbox.json

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** NOT_APPLICABLE: add post-implementation

**Next action:** skip

### Structured argument

- **Basis:** CONSTRAINT
- **Premise:** semgrep not needed at greenfield stage
- **Analysis:** No existing code to scan; add to CI pipeline at verification stage
- **Tradeoff:** semgrep security scanning is valuable but requires code to scan; add to CI post-implementation
- **Conclusion:** DEFER to CI setup: add semgrep after initial implementation is complete

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---


[Contents](../report.md) · [Previous](023-discovery.md) · [Next](025-cross-stack-scaffolds.md)
