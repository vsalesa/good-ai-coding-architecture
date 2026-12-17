# Human decision questions — part 2

Page 10 of 28 · [Contents](../report.md) · [Previous](008-decision-questions.md) · [Next](010-decision-questions.md)

## SOLID

- **Decision ID:** `candidate:d413ba2fb0003a0d`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "quality", "source": "greenfield design", "reason": "APPLY: mandatory quality baseline", "argument": {"basis": "REQUIREMENT", "premise": "SOLID principles applied throughout", "analysis": "Single responsibility per module; open/closed for extraction strategies; interface segregation for adapters", "tradeoff": "Always applicable; enforced by quality gate", "conclusion": "APPLY: mandatory quality baseline"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## DRY

- **Decision ID:** `candidate:a692a852926ac032`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "quality", "source": "greenfield design", "reason": "APPLY: mandatory quality baseline", "argument": {"basis": "REQUIREMENT", "premise": "DRY prevents duplicate extraction logic", "analysis": "Shared prompt templates and schema validators; no copy-paste extraction code", "tradeoff": "Always applicable", "conclusion": "APPLY: mandatory quality baseline"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## KISS

- **Decision ID:** `candidate:5fe6c99a3f2ee1ba`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "quality", "source": "greenfield design", "reason": "APPLY: guard against over-engineering", "argument": {"basis": "REQUIREMENT", "premise": "KISS: start with simplest viable extraction", "analysis": "Deterministic DAG before ReAct; structured output before chain-of-thought; SQLite before Postgres", "tradeoff": "Critical for maintainability", "conclusion": "APPLY: guard against over-engineering"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Dependency injection

- **Decision ID:** `candidate:626059350bd63986`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "quality", "source": "greenfield design", "reason": "APPLY: testability requirement", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "DI enables testing email source and DB without real credentials", "analysis": "Constructor injection for GraphAdapter and EmailRepository; pytest fixtures mock both", "tradeoff": "Essential for unit testing", "conclusion": "APPLY: testability requirement"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Stack-native scaffolds/templates

- **Decision ID:** `candidate:07ab1ff1e81a0ad0`
- **Category:** persistence
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "discovery", "source": "greenfield design", "reason": "APPLY: use uv init as base scaffold", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Python uv scaffold with src layout is the native scaffold", "analysis": "uv init --lib creates pyproject.toml + src/ layout; standard Python 2024 practice", "tradeoff": "Minimal native scaffold preferred for greenfield", "conclusion": "APPLY: use uv init as base scaffold"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Minimal native scaffold

- **Decision ID:** `candidate:1ddf8e9c9b8deef8`
- **Category:** critical_candidate
- **Proposed choice:** "APPLY"
- **Evidence / rationale:** {"group": "cross_stack/scaffolds", "source": "greenfield design", "reason": "APPLY: preferred greenfield scaffold", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "uv init --lib minimal native scaffold is preferred", "analysis": "uv creates pyproject.toml + src/email_extraction_agent/ + tests/; minimal and idiomatic", "tradeoff": "Minimal dependency footprint; aligns with Python 2024 standards", "conclusion": "APPLY: preferred greenfield scaffold"}, "automation": "PERSIST"}

Review this exact choice; approve it or return the plan for revision.

## Reviewed reference template

- **Decision ID:** `candidate:7388b31807df5334`
- **Category:** critical_candidate
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"group": "cross_stack/scaffolds", "source": "greenfield design", "reason": "EVALUATE: check anthropic-quickstarts first", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Check for reviewed Python agent reference templates", "analysis": "Look for anthropic-quickstarts Python agent template before manual scaffold", "tradeoff": "Only use if template matches project shape", "conclusion": "EVALUATE: check anthropic-quickstarts first"}, "automation": "DEFER"}

Review this exact choice; approve it or return the plan for revision.

## Cookiecutter

- **Decision ID:** `candidate:05d21abac6a05c0b`
- **Category:** critical_candidate
- **Proposed choice:** "EVALUATE"
- **Evidence / rationale:** {"group": "cross_stack/scaffolds", "source": "greenfield design", "reason": "EVALUATE: lower priority than uv native scaffold", "argument": {"basis": "DESIGN_ASSUMPTION", "premise": "Cookiecutter python agent template if available", "analysis": "cookiecutter gh:audreyfeldroy/cookiecutter-pypackage or agent-specific template", "tradeoff": "Only if template closely matches needs", "conclusion": "EVALUATE: lower priority than uv native scaffold"}, "automation": "DEFER"}

Review this exact choice; approve it or return the plan for revision.


[Contents](../report.md) · [Previous](008-decision-questions.md) · [Next](010-decision-questions.md)
