---
name: code-rework
description: Use when refactoring an existing project, reducing legacy debt, fixing a quality-gate violation, migrating an architecture, or recovering from incomplete work.
---

# Mandatory bounded rework

For legacy code start with architecture-audit. For a new gate failure capture actual failing report and select subskills from routes.json. No wholesale rewrite; never delete existing user edits. Obtain approval for architectural migrations before touching source.

1. Capture current behavior and Git status/diff. Create characterization tests for observable contracts, CLI/API, UI interactions, data formats, performance where relevant. Characterization tests pass on original code; a bug regression test should fail before fix. Record baseline failures honestly.
2. Define target module map and dependency edges, risk-ordered slices, baseline findings, acceptance criteria, affected consumers and rollback strategy. Ask for approval for significant behavior/architecture changes.
3. Pick smallest coherent slice. Isolate behavior, extract resources, move domain logic, use adapters for controlled migration if needed. Keep interfaces and outputs stable unless approved otherwise.
4. Run targeted tests, gate, type checks, integration and applicable build. Compare behavior; review changed files and remove dead paths only when proven unused.
5. Record violation ID, source evidence, rule, cause, correction, result, retries and next action. Re-evaluate remaining findings; lower technical-debt allowance only through approved baseline review.

If new violations appear, remain REWORK_REQUIRED. Repeated unchanged failures or exhausted retry/time budget become BLOCKED; deliver diagnostic evidence, not fake success. Never disable checks, change tests to mask behavior, use ignore directives, enlarge thresholds, move code under exclusions, or overwrite baseline merely to complete. Do not claim behavior parity beyond evidence. Route verification and human-handover after validated slices.
