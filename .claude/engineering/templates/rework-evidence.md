# Discovery and audit — rework evidence contract

Complete the BEFORE sections before structural changes. Preserve original evidence; never overwrite it with an improved result. Use the same reviewed measurement scope, contract fixtures and scoring rubric on the AFTER side. This document complements, rather than replaces, the architecture ADR and quality gate.

## 1. Discovery: what is this project?

| Item | Observed evidence / unknown |
|---|---|
| Repository, branch/worktree, commit and dirty status | |
| Original source inventory / scorecard snapshot | |
| Language(s), framework, runtime, versions, dependency manifests | |
| Entry points, public API/CLI/UI, deployment and external integrations | |
| Data schemas, migrations, public configuration, locale/asset strategy | |
| Module ownership, dependencies and boundary diagram | |
| Run/build/test/lint commands and original outcomes | |
| Critical workflows, failure paths, accessibility/performance constraints | |
| Exclusions and evidence unavailable | |

For ZIP input, preserve the original archive, inspect entries and extract safely to a new directory. Never execute unreviewed archive scripts. Record the original input identity or checksum without capturing sensitive payloads.

## 2. Observable behaviour contract (must be verified)

Record the actual baseline on the original code. Characterization tests preserve existing behaviour; a bug regression test intentionally fails on the original. If the project did not already have tests, add reviewed characterization tests after report approval and before reworking application source and keep the original snapshot distinct from the measurement baseline that includes those tests.

| ID | Public behaviour / fixture | Expected result and tolerance | BEFORE evidence (command, output, outcome) | AFTER evidence | Status |
|---|---|---|---|---|---|
| B01 | Launch / smoke | | | | UNVERIFIED |
| B02 | Critical user/API flow | | | | UNVERIFIED |
| B03 | Error and edge cases | | | | UNVERIFIED |
| B04 | Data persistence / compatibility | | | | UNVERIFIED |
| B05 | UI / accessibility if applicable | | | | UNVERIFIED |
| B06 | Performance/security constraints if affected | | | | UNVERIFIED |

Statuses: PASS, FAIL, UNVERIFIED, or N/A with rationale. A deliberately approved behaviour change must have an explicit acceptance criterion, not be represented as preservation. Unavailable evidence is UNVERIFIED; don't invent a successful baseline. Keep raw logs/screenshots/test results securely with commit/snapshot and command provenance. Do not copy secrets or private user data into a report.

## 3. Quantified architecture inventory

Use the installed scorecard script to capture BEFORE and AFTER. Record each artifact path, snapshot and comparable scope. Include the same reviewed stack-native static analysis reports where available; do not estimate results for tools not executed.

| Measure | BEFORE | AFTER | Delta | Evidence / interpretation |
|---|---:|---:|---:|---|
| Raw blocking findings (by rule) | | | | |
| New/removed raw fingerprint occurrences | | | | |
| Effective blocking findings (same debt baseline only) | | | | |
| Scanned source/text files and lines (informational) | | | | |
| Dependency violations/cycles (stack-native) | | | | |
| Duplication / complexity (stack-native) | | | | |
| Characterization tests run/passed/failed/skipped | | | | |
| Coverage of critical behaviours (identified / tested) | | | | |
| Approved existing debt remaining | | | | |

Reduced line count or file length is not automatically progress; moving source under an exclusion is not improvement. Review moved/deleted files and new fingerprints even when the total falls. Do not compare numerical deltas if measurement scope changed. Keep human decisions on baseline changes separate from raw measurements.

## 4. Human maintainability scorecard

Score each applicable dimension on the same 0–5 scale, with a specific file, command, test, or reviewer observation in both columns. This is a review rubric, not a result emitted by the starter validator.

- 0: observed absent or broken.
- 1: exists, but fragile or heavily coupled; major remediation needed.
- 2: partial, inconsistent; significant gaps.
- 3: fit for the agreed scope, with documented limitations.
- 4: consistently implemented and demonstrated by relevant evidence.
- 5: independently reproducible, easy for a human to change, and supported by strong evidence.
- NE: not evaluated. N/A: genuinely not applicable, with rationale. Never equate NE with 0 or PASS.

| Dimension | Evidence criterion | BEFORE score/evidence | AFTER score/evidence | Gap / delta |
|---|---|---|---|---|
| Architecture and cohesion | Feature-to-module map; clear responsibilities | | | |
| Dependency boundaries | Actual import graph / architecture checks | | | |
| Externalization | UI resources, styles, assets and configuration | | | |
| Readability and duplication | Reviewed hotspots, complexity and DRY checks | | | |
| Behaviour and tests | Critical contracts and positive/negative tests | | | |
| Reproducibility | Setup, build, deployment, dependency lock | | | |
| Diagnostics and operations | Error paths, logs, configuration and rollback | | | |
| Human independence | Reviewer can locate and change a feature without the AI | | | |

Keep per-dimension changes visible. If an aggregate is desired, decide weights and applicable dimensions before work, only compute it when every applicable dimension has been evaluated both times, and disclose the calculation. An aggregate cannot override a failed behaviour contract or an unresolved required gate.

## 5. Risk-ranked migration backlog

| ID | Evidence / rule / location | Impact | Risk | Proposed slice | Preservation tests | Rollback point | Approval/status |
|---|---|---|---|---|---|---|---|
| R01 | | | | | B01 | | PROPOSED |

Risk ranking: prioritize regressions and critical workflows, then high-impact structural changes with characterization evidence, then lower-impact cleanup. Avoid wholesale rewrites when a controlled slice is viable.

## 6. Acceptance checklist

- [ ] Original snapshot and behavioural evidence preserved.
- [ ] Human approved architecture/retention, migration scope and any debt allowances.
- [ ] Same measurement scope used for comparable BEFORE and AFTER.
- [ ] All required changed/public behaviour contracts verified or explicitly approved changes recorded.
- [ ] No unresolved required lint/test/build/architecture gate failures.
- [ ] New/moved/removed findings and files reviewed; no hidden debt or relaxed test assertions.
- [ ] Remaining debt, limitations, reviewer evidence and next action recorded.
- [ ] Human handover and rollback instructions validated.

If a required item is unmet, report UNVERIFIED or BLOCKED, never ACCEPTED solely because the numeric score improved.
