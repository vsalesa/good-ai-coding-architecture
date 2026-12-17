# design — part 2/2

Page 21 of 28 · [Contents](../report.md) · [Previous](019-design.md) · [Next](021-data-contracts.md)

**1 candidates · REJECT: 1**

## Command — REJECT

**Candidate ID:** `ee0fe2619dc985fa` · **Catalogue:** references/patterns.md

**Decision ownership:** AGENT_DELEGATED

**Source:** greenfield design

**Reason:** REJECT: not applicable for append-only pipeline

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Command pattern overkill for simple pipeline
- **Analysis:** Undo/redo/queue semantics not needed for one-way extract-and-save pipeline
- **Tradeoff:** Command pattern adds undo/redo/queue semantics for an append-only extract-and-save pipeline
- **Conclusion:** REJECT: no undo requirement in autonomous extraction pipeline; unnecessary abstraction

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---


[Contents](../report.md) · [Previous](019-design.md) · [Next](021-data-contracts.md)
