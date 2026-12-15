---
name: quality-enforcement
description: Use before source writes, after changes, when configuring validators, when an architecture quality gate fails, or when reviewing exceptions and baselines.
---

# Independent quality gate

Read [enforcement guide](../../engineering/references/enforcement.md). Run python3 .claude/engineering/quality.py audit for inventory or python3 .claude/engineering/quality.py check for acceptance checks.

Starter checks HTML embedding, inline styles/events, selected literal UI text/attributes, Python syntax, optional Python absolute-import restrictions and size review signals. For full policy, configure approved stack-specific commands in policy.json: AST-aware linting, i18n, design-token rules, dependencies, duplication, types, test and build. Missing configured executables/errors/timeouts fail the gate. Empty commands never prove overall project quality.

- Before source writes, require approved architecture/scaffolding for new projects and approved migration plan for architecture rework.
- Review baseline fingerprints and counts with a human, capture them once. Ratchet by lowering allowances only after fixes and human review. Syntax/tool failures must not be baselined as acceptable.
- Treat size as review, hard failures as rework. Author narrowly scoped reviewed exceptions; do not add ignores or change baseline to hide defects.
- Match actual file state and run gate again after changes. Check final diff, including untracked files. Run tests/build explicitly even if hook checks already ran.
- Wire CI with independently controlled workflow and required checks; local hooks are not a security sandbox.

Failed gate routes code-rework. If cannot resolve, persist BLOCKED and explain. Never self-certify based on a remembered passing report.
