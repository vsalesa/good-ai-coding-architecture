# Behavior contracts, verification and human review

Page 7 of 28 · [Contents](../report.md) · [Previous](005-execution.md) · [Next](007-decision-policy.md)

## Behavior preservation


| ID | Expected behavior | Baseline evidence | Required test |
| --- | --- | --- | --- |
| B0 | uv build produces wheel; uv run pytest tests/ discovers and passes on empty scaffold; mypy --strict src/ passes | No baseline (greenfield); scaffold is accepted when build and test discovery succeed | uv build &amp;&amp; uv run pytest tests/ --collect-only &amp;&amp; uv run mypy --strict src/ |
| B1 | ExtractedEmail Pydantic model: sender_email, sender_name, received_at, subject, body_summary, amounts[], references[], raw_email_id, extraction_confidence | No baseline (greenfield); fixture set of 10 sample emails defines acceptance | pytest tests/test_extraction.py::test_extracts_all_fields_from_fixture — validates all required fields populated and typed correctly |
| B2 | SQLite schema: table emails_extracted with columns matching ExtractedEmail fields; unique constraint on raw_email_id | No baseline (greenfield); schema created via SQLAlchemy migration on first run | pytest tests/test_repository.py::test_duplicate_email_id_raises — validates deduplication constraint |
| B3 | Full pipeline processes 10 fixture emails and persists all to SQLite without real API calls | No baseline (greenfield); fixture-based integration test | pytest tests/test_pipeline_integration.py::test_full_pipeline_with_mocks — mock GraphFacade and real in-memory SQLite |

## Targets (proposed, unmeasured until after implementation)


| Metric | Target | Verification |
| --- | --- | --- |
| Extraction accuracy | &gt;95% of fields correctly extracted on 10-email fixture set | pytest tests/test_extraction.py with accuracy assertion |
| Zero duplicates | Re-running pipeline on same emails does not create duplicate DB rows | pytest tests/test_repository.py::test_duplicate_email_id_raises |
| Full pipeline test | 10-fixture integration test passes without real API calls | pytest tests/test_pipeline_integration.py with mocked Graph and real SQLite |
| Type safety | mypy --strict passes on entire src/ directory | mypy --strict src/ in CI |
| Lint | ruff check passes with zero violations | ruff check src/ tests/ in CI |

## Human review


- [ ] Review architecture, scope, tool methods, skill installations, risks and unknowns.
- [ ] Approve the exact report before source writes or executing generators.
- [ ] Preserve the BEFORE capture; verify contracts and AFTER metrics under identical measurement scope.

[Contents](../report.md) · [Previous](005-execution.md) · [Next](007-decision-policy.md)
