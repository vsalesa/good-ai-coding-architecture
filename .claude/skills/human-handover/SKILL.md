---
name: human-handover
description: Use when completing an implementation, producing maintenance documentation, preparing human takeover, or assessing repository readiness.
---

# Human takeover readiness

A competent engineer unfamiliar with AI history should be able to work entirely from repository artifacts.

Provide or update actual docs: README/CONTRIBUTING, architecture maps, ADRs, install/run/build/test/debug/deploy/rollback, config examples/schema, localization/design-system entry points, data/contract diagrams, troubleshooting. Document why key decisions were taken, not just what files contain.

Verify practical tasks where applicable: clone/install, configure, start, locate feature, change a label/theme/service endpoint, add feature, debug failing integration, run relevant tests/build/release/rollback. Give commands and paths; report constraints and unverified steps. Avoid aspirational docs or fabricated scores.

For architecture maps and technical documentation, load [architecture-documentation](../architecture-documentation/SKILL.md). Use its canonical top-down dual-view contract and navigable subsystem diagrams.

Use the [handover scorecard](../../engineering/templates/handover.md) to record evidence. Mandatory blockers (cannot start/build, failing tests without accepted disposition, missing key config, unknown operating procedure) override a weighted score. Do not assign arbitrary scores to a project never evaluated.

Report changes, tests, outstanding debt, decisions and limits. Human owns final acceptance.
