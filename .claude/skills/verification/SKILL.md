---
name: verification
description: Use when writing tests, changing behavior, refactoring, checking a bug fix, completing a task, or preparing a release.
---

# Verify behavior and evidence

Before changes establish expected behavior; for new features/bugs use a failing meaningful test before implementation. For existing behavior use characterization tests and verify them on original code. Cover error cases and meaningful public contracts rather than implementation details or mock-only assertions.

Apply [risk-based testing enforcement](../../engineering/references/testing-enforcement.md): reuse the native or existing runner; identify concrete nominal, negative and boundary cases (or justify omissions per contract), plus only the specialist tests needed by observed risks. Map each required case to an approved executable check and review actual test discovery/results; a structurally valid plan or clean exit alone is not proof of case execution.

Run targeted checks for tight feedback, then repository full relevant suite, type check, lint, architecture gate and build. Test UI manually or via browser where applicable. Compare security, accessibility, performance and externally visible contract when affected. Distinguish tests run, passed, failed, skipped and not executable; include exact commands/outcomes.

Do not infer success from clean diff or plausible code. Missing test/build command is not PASS. A configured gate command can fail or time out; preserve output and route code-rework. If environment prevents required verification, mark UNVERIFIED/BLOCKED.

Record acceptance evidence tied to repository fingerprint/commit, policy version, affected files and test results. A change to source, tests, config or policy invalidates relevant evidence. Retest. Never weaken assertions to pass.


For architectural rework, require comparable before/after captures, the completed [behaviour contract and maintainability rubric](../../engineering/templates/rework-evidence.md), and a review of added/removed files and raw finding fingerprints. The comparison tool does not run tests, infer semantic equivalence or accept a task. Review the same stack-native evidence on both sides. A lower total with newly introduced violations is not automatic improvement; policy changes invalidate comparison. Unassessed dimensions remain NE, never fabricate a composite score.

## Independent evidence

For adversarial or unattended acceptance, distinguish local COMPLETE from externally authenticated acceptance. Use an independently controlled measurement runner and trusted verifier; never sign agent-supplied measurements merely because their local hashes match. The [independent evidence protocol](../../engineering/references/independent-evidence.md) defines the detached Ed25519 verification contract and its current integration limits. Trust anchors, expected criteria, challenge state, signing identity and verifier runtime must remain outside the agent's writable scope. Do not remove human supervision until the external gate and isolation have been validated.
