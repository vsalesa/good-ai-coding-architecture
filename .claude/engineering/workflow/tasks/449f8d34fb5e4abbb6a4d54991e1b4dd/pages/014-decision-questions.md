# Human decision questions — part 7

Page 15 of 28 · [Contents](../report.md) · [Previous](013-decision-questions.md) · [Next](015-decision-questions.md)

## sqlalchemy

- **Decision ID:** `tools:11`
- **Category:** tool_selection
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"id": "T11", "name": "sqlalchemy", "version": "&gt;=2.0", "source": "docs.sqlalchemy.org", "operation": "SQLite schema definition and SQLiteEmailRepository ORM", "decision": "APPLY", "reason": "APPLY: Core API for schema; Repository pattern implementation; in-memory SQLite in tests"}

Review this exact choice; approve it or return the plan for revision.

## B0

- **Decision ID:** `contracts:1`
- **Category:** contract
- **Proposed choice:** "uv build produces wheel; uv run pytest tests/ discovers and passes on empty scaffold; mypy --strict src/ passes"
- **Evidence / rationale:** {"id": "B0", "expected": "uv build produces wheel; uv run pytest tests/ discovers and passes on empty scaffold; mypy --strict src/ passes", "baseline": "No baseline (greenfield); scaffold is accepted when build and test discovery succeed", "test": "uv build &amp;&amp; uv run pytest tests/ --collect-only &amp;&amp; uv run mypy --strict src/"}

Review this exact choice; approve it or return the plan for revision.

## B1

- **Decision ID:** `contracts:2`
- **Category:** contract
- **Proposed choice:** "ExtractedEmail Pydantic model: sender_email, sender_name, received_at, subject, body_summary, amounts[], references[], raw_email_id, extraction_confidence"
- **Evidence / rationale:** {"id": "B1", "expected": "ExtractedEmail Pydantic model: sender_email, sender_name, received_at, subject, body_summary, amounts[], references[], raw_email_id, extraction_confidence", "baseline": "No baseline (greenfield); fixture set of 10 sample emails defines acceptance", "test": "pytest tests/test_extraction.py::test_extracts_all_fields_from_fixture — validates all required fields populated and typed correctly"}

Review this exact choice; approve it or return the plan for revision.

## B2

- **Decision ID:** `contracts:3`
- **Category:** contract
- **Proposed choice:** "SQLite schema: table emails_extracted with columns matching ExtractedEmail fields; unique constraint on raw_email_id"
- **Evidence / rationale:** {"id": "B2", "expected": "SQLite schema: table emails_extracted with columns matching ExtractedEmail fields; unique constraint on raw_email_id", "baseline": "No baseline (greenfield); schema created via SQLAlchemy migration on first run", "test": "pytest tests/test_repository.py::test_duplicate_email_id_raises — validates deduplication constraint"}

Review this exact choice; approve it or return the plan for revision.

## B3

- **Decision ID:** `contracts:4`
- **Category:** contract
- **Proposed choice:** "Full pipeline processes 10 fixture emails and persists all to SQLite without real API calls"
- **Evidence / rationale:** {"id": "B3", "expected": "Full pipeline processes 10 fixture emails and persists all to SQLite without real API calls", "baseline": "No baseline (greenfield); fixture-based integration test", "test": "pytest tests/test_pipeline_integration.py::test_full_pipeline_with_mocks — mock GraphFacade and real in-memory SQLite"}

Review this exact choice; approve it or return the plan for revision.

## GraphEmailFacade and MSAL service principal auth adapter

- **Decision ID:** `slice:C3`
- **Category:** sensitive_impact
- **Proposed choice:** "manual"
- **Evidence / rationale:** {"risk": "medium", "impacts": ["credentials"], "paths": ["src/email_extraction_agent/graph_client.py", "src/email_extraction_agent/auth.py", "tests/test_graph_client.py"], "reason": "Email source adapter isolated behind Protocol; MSAL client_credentials for autonomous M365 access", "rollback": "revert graph_client.py and auth.py"}

Review this exact choice; approve it or return the plan for revision.

## ExtractionStrategy with Claude tool_use structured output

- **Decision ID:** `slice:C4`
- **Category:** sensitive_impact
- **Proposed choice:** "manual"
- **Evidence / rationale:** {"risk": "medium", "impacts": ["privacy"], "paths": ["src/email_extraction_agent/extraction.py", "tests/test_extraction.py"], "reason": "Core LLM extraction logic; tool_use structured output validated by Pydantic before returning ExtractedEmail", "rollback": "revert extraction.py"}

Review this exact choice; approve it or return the plan for revision.

## op_uv_init

- **Decision ID:** `operations:op_uv_init`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "op_uv_init", "argv": ["uv", "init", "--lib"], "timeout": 60}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](013-decision-questions.md) · [Next](015-decision-questions.md)
