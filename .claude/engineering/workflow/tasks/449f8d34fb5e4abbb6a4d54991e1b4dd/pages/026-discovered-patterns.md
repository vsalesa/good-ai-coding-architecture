# discovered / patterns — part 1/1

Page 27 of 28 · [Contents](../report.md) · [Previous](025-cross-stack-scaffolds.md) · [Next](027-discovered-tools.md)

**3 candidates · APPLY: 2, REJECT: 1**

## deterministic-dag — APPLY

**Candidate ID:** `61d98c3054af7e09` · **Catalogue:** https://docs.anthropic.com/en/docs/agents-and-tools/agents-overview

**Decision ownership:** HUMAN_REVIEW

**Source:** GREENFIELD_DESIGN

**Reason:** APPLY: start with deterministic DAG; avoids LLM overhead on control flow

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Deterministic DAG is the simplest viable orchestration for email extraction
- **Analysis:** Sequential pipeline: fetch_emails → extract_fields → validate_schema → persist; no dynamic planning needed
- **Tradeoff:** Cannot handle edge cases requiring multi-step reasoning; acceptable for structured extraction
- **Conclusion:** APPLY: start with deterministic DAG; avoids LLM overhead on control flow

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** WORKFLOW
- **Bounded task:** 4-step pipeline: fetch_emails() → extract_fields() → validate_schema() → persist()
- **Contract:** Each step takes typed input and returns typed output; steps are independently testable
- **Fixtures:** Integration test running full pipeline with mock Graph and in-memory SQLite
- **Promotion criteria:** Full pipeline integration test passes; extraction accuracy &gt;95% on fixtures
- **Human oversight:** Human approves pipeline step contracts before implementation

---

## react-loop — REJECT

**Candidate ID:** `1e2ac66b73fcf37a` · **Catalogue:** https://arxiv.org/abs/2210.03629

**Decision ownership:** AGENT_DELEGATED

**Source:** GREENFIELD_DESIGN

**Reason:** REJECT: KISS principle; deterministic DAG sufficient

**Next action:** skip

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** ReAct loop adds LLM calls on control flow decisions not needed here
- **Analysis:** Email extraction is a structured, predictable task; control flow is deterministic
- **Tradeoff:** ReAct adds LLM calls on control flow decisions that are deterministic in email extraction, increasing cost and latency
- **Conclusion:** REJECT: deterministic DAG handles extraction pipeline reliably; ReAct overhead not justified

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NOT_APPLICABLE
- **Disposition:** NOT_APPLICABLE
- **Existing tool:** None established
- **Reason:** greenfield: NOT_APPLICABLE/NOT_APPLICABLE

---

## claude-structured-output — APPLY

**Candidate ID:** `1484ccb3cbda4c1e` · **Catalogue:** https://docs.anthropic.com/en/docs/build-with-claude/tool-use

**Decision ownership:** HUMAN_REVIEW

**Source:** GREENFIELD_DESIGN

**Reason:** APPLY: structured output reduces extraction errors vs free-form prompt

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** Claude tool_use / structured output for field extraction
- **Analysis:** anthropic tool_use with Pydantic schema coerces LLM output to typed ExtractedEmail; reduces hallucination risk
- **Tradeoff:** Requires well-designed schema; tool_use more reliable than raw JSON parsing
- **Conclusion:** APPLY: structured output reduces extraction errors vs free-form prompt

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** PERSIST
- **Existing tool:** None established
- **Reason:** greenfield: NONE/PERSIST
- **Proposed artifact:** LIBRARY
- **Bounded task:** ExtractionToolUseStrategy using anthropic tool_use to return ExtractedEmail JSON
- **Contract:** Claude tool definition mirrors ExtractedEmail schema; validates response with Pydantic
- **Fixtures:** Unit tests with recorded anthropic API responses (cassette/mock)
- **Promotion criteria:** Extraction unit tests pass; Pydantic validation catches malformed responses
- **Human oversight:** Human reviews tool definition schema and fallback on validation error

---


[Contents](../report.md) · [Previous](025-cross-stack-scaffolds.md) · [Next](027-discovered-tools.md)
