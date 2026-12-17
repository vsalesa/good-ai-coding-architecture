# discovered / tools — part 1/1

Page 28 of 28 · [Contents](../report.md) · [Previous](026-discovered-patterns.md)

**5 candidates · APPLY: 4, EVALUATE: 1**

## native-anthropic-sdk — APPLY

**Candidate ID:** `a881126e295f3de4` · **Catalogue:** https://docs.anthropic.com/en/api/getting-started

**Decision ownership:** AGENT_DELEGATED

**Source:** GREENFIELD_DESIGN

**Reason:** APPLY: primary LLM client for extraction

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** Official Anthropic Python SDK for Claude structured output
- **Analysis:** anthropic&gt;=0.40 supports tool_use and structured output; direct dependency without framework overhead
- **Tradeoff:** Single vendor dependency; straightforward to use
- **Conclusion:** APPLY: primary LLM client for extraction

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** anthropic&gt;=0.40.0 Python SDK (PyPI)
- **Reason:** greenfield: EXISTING/REUSE

---

## langgraph — EVALUATE

**Candidate ID:** `e87737f67d20f45c` · **Catalogue:** https://langchain-ai.github.io/langgraph/

**Decision ownership:** AGENT_DELEGATED

**Source:** GREENFIELD_DESIGN

**Reason:** EVALUATE: reject unless pipeline grows to need branching/cycles

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** LangGraph adds state machine overhead not justified for linear pipeline
- **Analysis:** LangGraph excels at complex multi-step agent graphs; this is a linear 4-step pipeline
- **Tradeoff:** Adds langgraph+langchain dependency tree; overkill for deterministic DAG
- **Conclusion:** EVALUATE: reject unless pipeline grows to need branching/cycles

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** NONE
- **Disposition:** DEFER
- **Existing tool:** None established
- **Reason:** greenfield: NONE/DEFER

---

## msgraph-sdk-python — APPLY

**Candidate ID:** `4e284869eb471b51` · **Catalogue:** https://github.com/microsoftgraph/msgraph-sdk-python

**Decision ownership:** AGENT_DELEGATED

**Source:** GREENFIELD_DESIGN

**Reason:** APPLY: official SDK for M365 Graph API

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** Official Microsoft Graph Python SDK for M365 email access
- **Analysis:** msgraph-sdk-python is the official supported SDK; covers mail reading, filtering, delta queries
- **Tradeoff:** Heavier than raw requests; justified by OAuth2 handling and type safety
- **Conclusion:** APPLY: official SDK for M365 Graph API

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** msgraph-sdk-python 1.x (PyPI, official Microsoft SDK)
- **Reason:** greenfield: EXISTING/REUSE

---

## apscheduler — APPLY

**Candidate ID:** `3a0da758a6f2a457` · **Catalogue:** https://apscheduler.readthedocs.io/en/stable/

**Decision ownership:** AGENT_DELEGATED

**Source:** GREENFIELD_DESIGN

**Reason:** APPLY: simplest scheduler for decenas/día batch agent

**Next action:** research

### Structured argument

- **Basis:** DESIGN_ASSUMPTION
- **Premise:** APScheduler for cron-like batch scheduling within Python process
- **Analysis:** APScheduler 3.x BlockingScheduler runs email extraction on configurable interval; no external scheduler needed
- **Tradeoff:** Ties scheduler to process lifetime; acceptable for autonomous agent
- **Conclusion:** APPLY: simplest scheduler for decenas/día batch agent

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** APScheduler 3.x (PyPI, apscheduler package)
- **Reason:** greenfield: EXISTING/REUSE

---

## msal-python — APPLY

**Candidate ID:** `2a7bdb9e85bd494e` · **Catalogue:** https://learn.microsoft.com/en-us/entra/msal/python/

**Decision ownership:** AGENT_DELEGATED

**Source:** GREENFIELD_DESIGN

**Reason:** APPLY: mandatory for autonomous M365 access

**Next action:** research

### Structured argument

- **Basis:** REQUIREMENT
- **Premise:** MSAL Python for OAuth2 service principal authentication to M365
- **Analysis:** msal-python handles client_credentials flow for unattended autonomous access; no user interaction needed
- **Tradeoff:** Requires Azure App Registration with Mail.Read permission
- **Conclusion:** APPLY: mandatory for autonomous M365 access

### Verified initial evidence

No original file anchor required for this greenfield decision. Review the argument above.


### Automation / progressive persistence

- **Status:** EXISTING
- **Disposition:** REUSE
- **Existing tool:** msal&gt;=1.28 Python library (PyPI, official Microsoft MSAL)
- **Reason:** greenfield: EXISTING/REUSE

---


[Contents](../report.md) · [Previous](026-discovered-patterns.md)
