# Human decision questions — part 6

Page 14 of 28 · [Contents](../report.md) · [Previous](012-decision-questions.md) · [Next](014-decision-questions.md)

## langgraph

- **Decision ID:** `tools:3`
- **Category:** tool_selection
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"id": "T3", "name": "langgraph", "version": "deferred", "source": "GREENFIELD_DESIGN", "operation": "not selected; deterministic DAG preferred; revisit if pipeline grows", "decision": "EVALUATE", "reason": "EVALUATE: reject unless pipeline grows to need branching/cycles"}

Review this exact choice; approve it or return the plan for revision.

## msgraph-sdk-python

- **Decision ID:** `tools:4`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T4", "name": "msgraph-sdk-python", "version": "&gt;=1.0.0", "source": "GREENFIELD_DESIGN", "operation": "Microsoft Graph API client for reading M365 Outlook emails", "decision": "APPLY", "reason": "APPLY: official SDK for M365 Graph API"}

Review this exact choice; approve it or return the plan for revision.

## apscheduler

- **Decision ID:** `tools:5`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T5", "name": "apscheduler", "version": "&gt;=3.10.0", "source": "GREENFIELD_DESIGN", "operation": "batch scheduler running extraction pipeline on configurable cron interval", "decision": "APPLY", "reason": "APPLY: simplest scheduler for decenas/día batch agent"}

Review this exact choice; approve it or return the plan for revision.

## msal-python

- **Decision ID:** `tools:6`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T6", "name": "msal-python", "version": "&gt;=1.28.0", "source": "GREENFIELD_DESIGN", "operation": "OAuth2 client_credentials flow for unattended M365 service principal auth", "decision": "APPLY", "reason": "APPLY: mandatory for autonomous M365 access"}

Review this exact choice; approve it or return the plan for revision.

## uv

- **Decision ID:** `tools:7`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T7", "name": "uv", "version": "&gt;=0.4.0", "source": "astral.sh/uv", "operation": "package manager and project scaffold (uv init --lib)", "decision": "APPLY", "reason": "APPLY: canonical Python 2024 package manager; faster than pip; uv init generates pyproject.toml + src layout"}

Review this exact choice; approve it or return the plan for revision.

## ruff

- **Decision ID:** `tools:8`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T8", "name": "ruff", "version": "&gt;=0.6.0", "source": "docs.astral.sh/ruff", "operation": "linter + formatter enforcing SOLID, DRY, KISS, complexity limits", "decision": "APPLY", "reason": "APPLY: replaces flake8+isort+black in one tool; ruff check + ruff format in CI"}

Review this exact choice; approve it or return the plan for revision.

## pytest

- **Decision ID:** `tools:9`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T9", "name": "pytest", "version": "&gt;=8.0", "source": "docs.pytest.org", "operation": "test runner for unit, integration and accuracy fixture tests", "decision": "APPLY", "reason": "APPLY: standard Python test runner; pytest fixtures enable DI mock injection"}

Review this exact choice; approve it or return the plan for revision.

## pydantic

- **Decision ID:** `tools:10`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T10", "name": "pydantic", "version": "&gt;=2.0", "source": "docs.pydantic.dev", "operation": "ExtractedEmail DTO schema validation and type coercion", "decision": "APPLY", "reason": "APPLY: validates Claude tool_use extraction output before DB write; mypy integration"}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](012-decision-questions.md) · [Next](014-decision-questions.md)
