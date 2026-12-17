# Human decision questions — part 3

Page 11 of 28 · [Contents](../report.md) · [Previous](009-decision-questions.md) · [Next](011-decision-questions.md)

## Copier

- **Decision ID:** `candidate:1dfc15071d26cef3`
- **Category:** critical_candidate
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"group": "cross_stack/scaffolds", "source": "greenfield design", "reason": "EVALUATE: use if org template available", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Copier as alternative scaffold tool", "analysis": "Copier supports updatable templates; useful if organization has a standard Python template", "tradeoff": "Prefer uv native if no org template exists", "conclusion": "EVALUATE: use if org template available"}, "automation": "DEFER"}

Review this exact choice; approve it or return the plan for revision.

## GitHub template repositories

- **Decision ID:** `candidate:09eb9ccd2398ef42`
- **Category:** critical_candidate
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"group": "cross_stack/scaffolds", "source": "greenfield design", "reason": "EVALUATE: check before manual scaffold", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "GitHub template repositories for Python agents", "analysis": "Check anthropic-quickstarts and msgraph-sdk-python samples for agent starter templates", "tradeoff": "Only adopt if template matches shape closely", "conclusion": "EVALUATE: check before manual scaffold"}, "automation": "DEFER"}

Review this exact choice; approve it or return the plan for revision.

## deterministic-dag

- **Decision ID:** `candidate:61d98c3054af7e09`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "discovered/patterns", "source": "GREENFIELD_DESIGN", "reason": "APPLY: start with deterministic DAG; avoids LLM overhead on control flow", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Deterministic DAG is the simplest viable orchestration for email extraction", "analysis": "Sequential pipeline: fetch_emails → extract_fields → validate_schema → persist; no dynamic planning needed", "tradeoff": "Cannot handle edge cases requiring multi-step reasoning; acceptable for structured extraction", "conclusion": "APPLY: start with deterministic DAG; avoids LLM overhead on control flow"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## claude-structured-output

- **Decision ID:** `candidate:1484ccb3cbda4c1e`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "discovered/patterns", "source": "GREENFIELD_DESIGN", "reason": "APPLY: structured output reduces extraction errors vs free-form prompt", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Claude tool_use / structured output for field extraction", "analysis": "anthropic tool_use with Pydantic schema coerces LLM output to typed ExtractedEmail; reduces hallucination risk", "tradeoff": "Requires well-designed schema; tool_use more reliable than raw JSON parsing", "conclusion": "APPLY: structured output reduces extraction errors vs free-form prompt"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Architecture

- **Decision ID:** `plan:architecture`
- **Category:** architecture
- **Proposed choice:** "Layered / N-Tier modular monolith: scheduler layer (APScheduler) → email_source layer (GraphEmailFacade + MSAL auth) → extraction layer (ExtractionStrategy + Claude tool_use) → validation layer (Pydantic ExtractedEmail DTO) → storage layer (EmailRepository + SQLiteEmailRepository). All external dependencies isolated behind typed Protocol adapters for testability."
- **Evidence / rationale:** {"source": "sealed structured plan"}

Review this exact choice; approve it or return the plan for revision.

## Scaffold

- **Decision ID:** `plan:scaffold`
- **Category:** scaffold
- **Proposed choice:** "uv init email-extraction-agent --lib; creates pyproject.toml, src/email_extraction_agent/, tests/"
- **Evidence / rationale:** {"source": "sealed structured plan"}

Review this exact choice; approve it or return the plan for revision.

## Goal

- **Decision ID:** `plan:goal`
- **Category:** scope
- **Proposed choice:** "Autonomous Python agent that reads unread emails from a Microsoft 365 Outlook mailbox via MS Graph API, extracts structured fields (sender, date, subject, body summary, amounts, references) using Claude tool_use, validates the extraction with Pydantic, persists results to a local SQLite database, and marks emails as processed. Runs on a configurable batch schedule (APScheduler). No human review step."
- **Evidence / rationale:** {"source": "sealed structured plan"}

Review this exact choice; approve it or return the plan for revision.

## Constraints

- **Decision ID:** `plan:constraints`
- **Category:** constraints
- **Proposed choice:** ["Email source: Microsoft 365 (MS Graph API) — no Gmail or IMAP support required", "Database: SQLite — no network database required at current volume (decenas/día)", "Authentication: service principal (client_credentials) for unattended autonomous operation", "Volume: decenas/día — batch scheduling sufficient; no streaming or event broker required", "Operation mode: fully autonomous — no human review step before persisting extracted data", "Runtime: Python 3.11+ with uv package manager", "No UI: headless batch agent; no web or CLI interaction required beyond manual trigger"]
- **Evidence / rationale:** {"source": "sealed structured plan"}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](009-decision-questions.md) · [Next](011-decision-questions.md)
