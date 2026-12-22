# PR #30 test-gap review (read-only; probes in scratchpad probe1-6.py, run against temp dirs)
Guidance applied: testing-enforcement.md / verification SKILL (risk-based, negative+boundary, contract tests for CLI/hook output).
Legend: [DEFECT] reproduced behaviour that is wrong; [UNTESTED] behaviour OK when probed but no test pins it.

## Ranked gaps (security / fail-closed first)
1. [DEFECT, med] P1.7 fold hides contradictory decisions in mode `all`. autonomy.fold() compares owner only, not selectedness.
   Repro (probe4): mode=all, candidate "Layered" decision REJECT|NOT_APPLICABLE|DEFER, plan.architecture="Layered: ... (chosen)"
   -> plan:architecture is folded into candidate:lay (covers=[plan:architecture]); the human's single question shows REJECT
   while the sealed plan asserts Layered. question_groups() also omits evidence, so plan_architecture text is not shown.
   Existing test only covers critical mode (owner mismatch masks it). Add: fold requires matches[0].choice in {APPLY,EVALUATE} for plan fields; test in mode all.
2. [DEFECT, low-med] P1.6 anchor_required: unhashable `argument.basis` (list/dict) -> TypeError "unhashable type" (probe1/2).
   `plan` returns {"phase":"BLOCKED","reason":"unhashable type: 'list'"} (fail-closed but not a schema/evidence error).
   Also non-dict row -> AttributeError. Test: basis in [[], {}, None, 5, "requirement"], decision "not_applicable" (lower) must give the normal
   "evidence anchored"/invalid-basis error (lowercase/None/str currently correctly require an anchor = fail-closed).
3. [DEFECT, low] P2.9 milestone_verdict diagnostics: when bundle is tampered / decision.json missing / approval for another task,
   slice milestones become "Unknown GAICA milestone C1; use the milestones listed by status" (misleading; should say approval/bundle invalid).
   Also DISCOVERY/PLANNING close with exit 0 while the bundle is tampered (phase-only). Test: tampered bundle, decision missing, wrong workflow_task_id -> assert reason text.
4. [UNTESTED, low-med] P2.9 hook: after verify, an out-of-scope stray file does not block `GAICA C1:` closing (probe5: exit 0); only receipts are checked.
   Final gate still catches it, but pin the intended contract (either test "milestone ignores drift; FINAL catches" or add inventory check).
   Also untested: state missing (falls to old gate -> OK, probe), corrupt state (hook error exit 2, OK), subject None/int/lowercase/fullwidth/leading space
   (all fall to full gate, OK), multi-line subject (first line only), non-strict policy, lowercase/dotted slice IDs ("GAICA c1:" silently uses full gate).
   Tampered receipts (exit_code=1, checks emptied, forged completed entry): all refused with "Missing or failed execution receipt" - OK but untested; only happy path + unknown C9 tested.
5. [DEFECT, low] P0.2/P1.6 derived prefix is exact-case, root-only: "Graphify-out/x" and "sub/graphify-out/x" count as project software
   (project_mode -> rework) and are citeable evidence (probe1). "./", "../", "graphify-out//" are already rejected by valid_scope/inventory (OK).
   Matters on case-insensitive FS and monorepos. Test variants; decide policy (lowercase compare, any path segment).
   Bare file named `graphify-out` is classified as software (no trailing slash) - arguably fine; untested.
6. [DEFECT, low/design] P0.1 per-case record cap = MAX_METRIC_BYTES 64 KiB: ~2000 passed IDs max (probe1: 3000 IDs -> "Case record exceeds size limit").
   The runner must list ALL passed tests, not only planned ones, so large suites cannot satisfy the gate. Boundary tests missing (record at exactly 65536 bytes / +1).
   Existing test_case_record_protocol covers: missing, 2 records, dup IDs, "", non-list, extra key, non-str, bad JSON. Missing: oversize, duplicate JSON key (works: "Duplicate JSON key"),
   NaN, U+2028/U+0085 splitting (splitlines splits on them: a test-name containing "\u2028GAICA_CASES {...}" yields a record, probe1 - same trust boundary as forged print), leading-whitespace line (ignored, ok), CRLF (ok),
   whitespace-padded IDs (" a " accepted, then cannot match -> fail-closed), empty `passed: []` with required cases (fails correctly).
   Inherent trust gap (document, not fixable here): any stdout line can forge GAICA_CASES; only passed<=tests_run is cross-checked. Test: passed count == tests_run boundary, forged IDs for a run with tests_run=1.
   validate_case_evidence: receipt without "metrics" -> KeyError (caught only in final gate), `passed` non-list string passes silently when required is a subset of chars (unreachable via parse_cases; add type guard + test).
   Also untested: capture_cases only when require_test_counts; check with capture_metrics only + planned case -> expect fail-closed "Missing per-case"; flags rejected on provisioning ops is tested? (not in test_workflow; add contract test).
7. [DEFECT, low] P2.10 status --summary on malformed state: `active` as string -> uncaught AttributeError traceback, exit 1 (not JSON, not exit 2) (probe2);
   missing `completed` -> reason "'completed'" (bare KeyError text). Corrupt JSON/empty/bogus phase -> clean BLOCKED exit 2 (OK, untested). `plan --summary` rejected (OK, untested).
   Tests: corrupt state x summary parity with full status; summary never writes state (exists), blocked DISCOVERY with draft missing/unparseable (progress None path only partially covered).
8. [DEFECT, low/design] P3.11 phase_log: `init --restart` replaces state, so prior attempt's log is lost (probe2: only one "init" entry after restart); restart timing is exactly what GAICA-001 measured.
   Verified OK (untested): failed verify/start raises before log_phase so no entry; read-only status adds none (tested); old states lacking phase_log work via .get/setdefault.
   Tests: failed verify adds no entry; restart policy; log growth bound for many apply/verify retries; `run` path logs per step.
9. [UNTESTED, low] P3.13 gcr_observability: corrupt `omission_reasons` JSON -> stats() raises JSONDecodeError (probe3), non-dict/list JSON gives {1:1} keys; missing "reason" key -> KeyError in record
   (gcr.py catches only sqlite3.Error/OSError/ValueError, ledger always has reason so unreachable). Concurrent first-run ALTER race (two recorders) is swallowed by gcr.py as "unavailable" - untested.
   Reasons are a closed set (gcr_context.py) so no path/heading leakage; test asserts SECRET heading absent (good). Add: unknown reason value, empty ledger (works), 1000-row retention with mixed old/new rows.
10. [UNTESTED, low] P3.12 gdc.gcr_context_action (observation-only classification; probe1):
   accepted: "--root ." "--root ./" repeated --root, "--skills-root ''" (empty), "a/./b", "x//y/", "~/x", "a\..\b" (backslash not split on POSIX), symlinked dir.
   rejected (correct): absolute, "..", "-x", "C:x", "--root=." / "./." / "././", flags after options, "Context", missing "context", `--skills-root context`.
   Existing test has 3 negatives only. Add table test for the above incl. truncated argv ["--root"], repeated options, and "-- context".
11. [UNTESTED, low] P0.3 confirm-mode: tested = bad arg, mismatch needs restart, unsupported mode, only-in-DISCOVERY (after plan), plan blocked until confirmed.
   Probed OK but unpinned: no-arg, "Rework" (case-sensitive -> rejected), repeat confirm (idempotent, no re-log? it logs "confirm-mode" each time), confirmation reset by --restart (tested).
   Missing: confirm-mode in APPROVAL/EXECUTING/COMPLETE phases, and legacy in-flight state without `mode_confirmation` key (plan blocked: intended? upgrade note).
12. [UNTESTED, low] P0.4 profile: probed OK: "NONE"/"python"/"Bogus" rejected; duplicate profile and "none none" accepted; "none"+Python rejected (tested). No test for case/dup/unknown, nor rework + `--profile none`.
13. [UNTESTED, low] P1.5 intent catalogue: only `small_feature` verified for exclusion; `local_fix` and `review` (in CONDITIONAL) not asserted, unknown intent is rejected earlier (tested elsewhere?).
   catalog_sha256 now includes CONDITIONAL, so any DISCOVERY task created before upgrade fails plan with "Catalog/profile detection changed; restart discovery" (probe6) - add upgrade/compat note or test.
   Dossier excluded_section: cell() escaping of pipes/newlines in reason not tested; seal with no exclusions emits no section (not asserted).
14. [UNTESTED, low] P1.8 question_groups: unknown category sorts last, alpha tie-break (probe4 OK), ids across groups == required_ids (OK, 13==13) - only a weak assertion in tests; add exact-ID-set equality and empty-review test.
   P1.7 other fold limits (all OK, unpinned): duplicate labels not folded (tested), different decision not folded (tested), scaffold fold works, malformed option rows raise KeyError/TypeError (validated earlier by validate_plan?).
15. [UNTESTED] P1.6 N/A exception: schema if/else (workflow_catalog.evaluation_schema) vs Python anchor_required are two implementations; no parity test (basis x decision x mode matrix).
   Tested: REQUIREMENT+NOT_APPLICABLE ok, REJECT+REQUIREMENT refused, N/A+OBSERVED_PROJECT refused. Missing: DESIGN_ASSUMPTION/CONSTRAINT bases, greenfield unaffected, evidence given but invalid for N/A row still validated.

## Test-quality notes
- Most new tests are real-boundary (subprocess CLI/hook, real sqlite, real install) - good, no mock-only assertions.
- P0.1 has no end-to-end test of `run_approved`/final gate with a forged/duplicated GAICA_CASES in actual subprocess stdout (only unit parse + one verify fixture).
- Hook contract: assert exit code AND stderr text for milestone refusals (done for C2/not verified); add stdout-silent assertion for approvals.

## Counts
Real defects: 7 (#1 med, #2 low-med, #3, #5, #7, #8 low, #6 design limit). Untested-only: 8 groups (#4, #9-#15) plus sub-cases listed above.
