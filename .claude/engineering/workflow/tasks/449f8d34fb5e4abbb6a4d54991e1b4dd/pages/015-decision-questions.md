# Human decision questions — part 8

Page 16 of 28 · [Contents](../report.md) · [Previous](014-decision-questions.md) · [Next](016-automation-backlog.md)

## op_uv_add_runtime

- **Decision ID:** `operations:op_uv_add_runtime`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "op_uv_add_runtime", "argv": ["uv", "add", "msgraph-sdk-python", "msal", "anthropic", "apscheduler", "sqlalchemy", "pydantic"], "timeout": 180}

Review this exact choice; approve it or return the plan for revision.

## op_uv_add_dev

- **Decision ID:** `operations:op_uv_add_dev`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "op_uv_add_dev", "argv": ["uv", "add", "--dev", "pytest", "mypy", "ruff"], "timeout": 120}

Review this exact choice; approve it or return the plan for revision.

## chk_uv_tree

- **Decision ID:** `commands:chk_uv_tree`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "chk_uv_tree", "argv": ["uv", "tree"], "timeout": 60}

Review this exact choice; approve it or return the plan for revision.

## chk_ruff

- **Decision ID:** `commands:chk_ruff`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "chk_ruff", "argv": ["uv", "run", "ruff", "check", "."], "timeout": 60}

Review this exact choice; approve it or return the plan for revision.

## chk_pytest

- **Decision ID:** `commands:chk_pytest`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "chk_pytest", "argv": ["uv", "run", "pytest", "tests/", "-x", "--tb=short"], "timeout": 120}

Review this exact choice; approve it or return the plan for revision.

## chk_mypy

- **Decision ID:** `commands:chk_mypy`
- **Category:** execution_definition
- **Proposed choice:** "command"
- **Evidence / rationale:** {"id": "chk_mypy", "argv": ["uv", "run", "mypy", "src/"], "timeout": 90}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](014-decision-questions.md) · [Next](016-automation-backlog.md)
