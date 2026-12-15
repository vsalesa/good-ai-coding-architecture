---
name: architecture-audit
description: Use when inspecting an existing repository, detecting AI technical debt, evaluating maintainability, or planning a refactor.
---

# Read-only architecture audit

1. Inspect Git status and diff, entry points, dependency manifests, README, test/build commands, feature flows, deployment and owners. Preserve all user edits; do not reset or stash them without permission.
2. Run python3 .claude/engineering/quality.py audit and inspect stack-native checks. Capture the read-only BEFORE inventory using python3 .claude/engineering/scorecard.py capture; save it outside scanned source (e.g. .hms-state/audit/before.json). Preserve the original snapshot. Inventory is not acceptance. Map tracked/untracked source, actual dependency graph, common failure paths and existing tests.
3. Identify monoliths, circular/cross-layer imports, embedded CSS/JS, inline handlers, hardcoded UI/errors/config, duplicate implementations, high complexity, dead code, mock leakage, missing docs and inaccessible diagnostic paths. Mark confidence; size alone does not establish a defect.
4. Record existing violations, current observable behavior, failing tests and environmental blockers. Propose fingerprint/count baseline for human review; never rewrite baseline implicitly.
5. Route skill-discovery before drafting the rework plan, then deterministic-tooling and preimplementation-planning. Create a preliminary risk-ranked migration backlog: rule, evidence path/symbol, impact, target structure, expected preservation tests, dependency order, rollback point.

Complete the BEFORE sections of the [rework evidence contract](../../engineering/templates/rework-evidence.md): project discovery, public behaviour/characterization evidence, raw inventory, human maintainability rubric, baseline proposal, risk-ranked backlog with rollback points. Mark unknown evidence as UNVERIFIED/NE; do not invent quality scores, measured coverage or behavioural parity. The deterministic scorecard is a starter inventory; use appropriate language-native tools for actual dependency, complexity, duplication and coverage measures. For ZIP input preserve the original and inspect entries before extracting into a new workspace.

Output: module map, hotspots, BEFORE capture, behaviour contract and evidence, scorecard, baseline proposal, and a small first slice. Route code-rework for actual changes. Do not run installers or modify application code in the audit.
