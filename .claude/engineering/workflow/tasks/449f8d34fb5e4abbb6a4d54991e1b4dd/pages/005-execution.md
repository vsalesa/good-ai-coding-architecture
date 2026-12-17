# Tooling and implementation sequence

Page 6 of 28 · [Contents](../report.md) · [Previous](004-selection.md) · [Next](006-validation.md)

## Reproducible tooling selection


| ID | Tool | Version | Source | Operation | Decision | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | git | 2.x | greenfield design | version control for all source files | APPLY | APPLY |
| T2 | native-anthropic-sdk | &gt;=0.40.0 | GREENFIELD_DESIGN | Claude tool_use API for structured email field extraction | APPLY | APPLY: primary LLM client for extraction |
| T3 | langgraph | deferred | GREENFIELD_DESIGN | not selected; deterministic DAG preferred; revisit if pipeline grows | EVALUATE | EVALUATE: reject unless pipeline grows to need branching/cycles |
| T4 | msgraph-sdk-python | &gt;=1.0.0 | GREENFIELD_DESIGN | Microsoft Graph API client for reading M365 Outlook emails | APPLY | APPLY: official SDK for M365 Graph API |
| T5 | apscheduler | &gt;=3.10.0 | GREENFIELD_DESIGN | batch scheduler running extraction pipeline on configurable cron interval | APPLY | APPLY: simplest scheduler for decenas/día batch agent |
| T6 | msal-python | &gt;=1.28.0 | GREENFIELD_DESIGN | OAuth2 client_credentials flow for unattended M365 service principal auth | APPLY | APPLY: mandatory for autonomous M365 access |
| T7 | uv | &gt;=0.4.0 | astral.sh/uv | package manager and project scaffold (uv init --lib) | APPLY | APPLY: canonical Python 2024 package manager; faster than pip; uv init generates pyproject.toml + src layout |
| T8 | ruff | &gt;=0.6.0 | docs.astral.sh/ruff | linter + formatter enforcing SOLID, DRY, KISS, complexity limits | APPLY | APPLY: replaces flake8+isort+black in one tool; ruff check + ruff format in CI |
| T9 | pytest | &gt;=8.0 | docs.pytest.org | test runner for unit, integration and accuracy fixture tests | APPLY | APPLY: standard Python test runner; pytest fixtures enable DI mock injection |
| T10 | pydantic | &gt;=2.0 | docs.pydantic.dev | ExtractedEmail DTO schema validation and type coercion | APPLY | APPLY: validates Claude tool_use extraction output before DB write; mypy integration |
| T11 | sqlalchemy | &gt;=2.0 | docs.sqlalchemy.org | SQLite schema definition and SQLiteEmailRepository ORM | APPLY | APPLY: Core API for schema; Repository pattern implementation; in-memory SQLite in tests |

## Planned changes (not executed)


**Planned changes by qualitative risk**

```text
low                            ████████████████████████ 4
medium                         ████████████ 2
```

| Category | Count |
| --- | --- |
| low | 4 |
| medium | 2 |

**Planned changes by execution method**

```text
generator                      █████ 1
manual                         ████████████████████████ 5
```

| Category | Count |
| --- | --- |
| generator | 1 |
| manual | 5 |

| ID | Change | Paths | Risk | Depends on | Method / tool IDs | Reason / manual exception | Contracts | Verification | Rollback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Scaffold project with uv init and pyproject.toml dependencies | pyproject.toml, src/email_extraction_agent/__init__.py, tests/conftest.py | low | — | generator: T7 | Establish project structure and dependency manifest; uv init --lib creates src layout | B0 | uv build succeeds; uv run pytest tests/ --collect-only passes | delete directory and re-run uv init |
| C2 | ExtractedEmail Pydantic DTO and type contract | src/email_extraction_agent/models.py, tests/test_models.py | low | C1 | manual: T10, T8, T9 | Define typed data contract before building extraction or storage; Pydantic validates extraction output | B1 | uv run pytest tests/test_models.py; uv run mypy --strict src/ | revert models.py and test_models.py |
| C3 | GraphEmailFacade and MSAL service principal auth adapter | src/email_extraction_agent/graph_client.py, src/email_extraction_agent/auth.py, tests/test_graph_client.py | medium | C1 | manual: T4, T6, T9 | Email source adapter isolated behind Protocol; MSAL client_credentials for autonomous M365 access | B3 | uv run pytest tests/test_graph_client.py with MockGraphAdapter; manual smoke test with real M365 creds | revert graph_client.py and auth.py |
| C4 | ExtractionStrategy with Claude tool_use structured output | src/email_extraction_agent/extraction.py, tests/test_extraction.py | medium | C2 | manual: T2, T10, T9 | Core LLM extraction logic; tool_use structured output validated by Pydantic before returning ExtractedEmail | B1 | uv run pytest tests/test_extraction.py; extraction accuracy &gt;95% on 10-email fixture set | revert extraction.py |
| C5 | SQLiteEmailRepository and watermark cursor | src/email_extraction_agent/repository.py, src/email_extraction_agent/db.py, tests/test_repository.py | low | C2 | manual: T11, T9 | Persistence layer behind Repository Protocol; unique constraint on email ID prevents duplicates | B2 | uv run pytest tests/test_repository.py; schema created correctly on first run with real file | revert repository.py and db.py; delete SQLite file |
| C6 | Pipeline orchestration and APScheduler batch trigger | src/email_extraction_agent/pipeline.py, src/email_extraction_agent/scheduler.py, src/email_extraction_agent/__main__.py, tests/test_pipeline_integration.py | low | C3, C4, C5 | manual: T5, T9 | Assembles all layers into runnable deterministic DAG; APScheduler batch trigger on configurable interval | B3 | uv run pytest tests/test_pipeline_integration.py; python -m email_extraction_agent runs one batch cycle | revert pipeline.py and scheduler.py |

## Executable sequence

| Step | Operations | Checks |
| --- | --- | --- |
| C1 | op_uv_init, op_uv_add_runtime, op_uv_add_dev | chk_uv_tree |
| C2 |  | chk_ruff, chk_pytest |
| C3 |  | chk_ruff, chk_pytest |
| C4 |  | chk_ruff, chk_pytest |
| C5 |  | chk_ruff, chk_pytest |
| C6 |  | chk_ruff, chk_pytest |

## Approved executable command definitions

| Role | ID | Command / declarative recipe | Timeout (s) |
| --- | --- | --- | --- |
| operations | op_uv_init | {"kind": "command", "argv": ["uv", "init", "--lib"], "timeout": 60, "capture_metrics": false} | 60 |
| operations | op_uv_add_runtime | {"kind": "command", "argv": ["uv", "add", "msgraph-sdk-python", "msal", "anthropic", "apscheduler", "sqlalchemy", "pydantic"], "timeout": 180, "capture_metrics": false} | 180 |
| operations | op_uv_add_dev | {"kind": "command", "argv": ["uv", "add", "--dev", "pytest", "mypy", "ruff"], "timeout": 120, "capture_metrics": false} | 120 |
| commands | chk_uv_tree | {"kind": "command", "argv": ["uv", "tree"], "timeout": 60, "capture_metrics": false} | 60 |
| commands | chk_ruff | {"kind": "command", "argv": ["uv", "run", "ruff", "check", "."], "timeout": 60, "capture_metrics": false} | 60 |
| commands | chk_pytest | {"kind": "command", "argv": ["uv", "run", "pytest", "tests/", "-x", "--tb=short"], "timeout": 120, "capture_metrics": false} | 120 |
| commands | chk_mypy | {"kind": "command", "argv": ["uv", "run", "mypy", "src/"], "timeout": 90, "capture_metrics": false} | 90 |


[Contents](../report.md) · [Previous](004-selection.md) · [Next](006-validation.md)
