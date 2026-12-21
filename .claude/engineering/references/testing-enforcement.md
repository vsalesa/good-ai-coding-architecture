# Risk-based testing enforcement

**Principle:** every behavioral contract needs meaningful executable verification. Select the smallest sufficient native test stack, not a mandatory list of products. Reuse an existing suite, CI and fixtures; add a framework only for a demonstrated capability gap. DRY, KISS, YAGNI, SRP (business logic separately testable) and risk-based testing govern the choice. Never change assertions or exclude failures to obtain PASS.

## Planning and enforcement

1. Inspect actual manifests, existing tests, lockfiles, scripts and CI; confirm the runtime/framework/version with evidence. For greenfield without dependencies, prefer native tools. Ask for approval before provisioning an additional tool using existing GAICA policy operations.
2. Decompose each changed behavior into observable contracts. Use equivalence partitions (valid/invalid), boundaries and error paths; for transitions and rule combinations use state/decision tables. Record cases only when distinct expected behavior warrants them. Cover known defects with regression tests. Include existing behavior for rework, preferably with a failing characterization/regression test before changing code.
3. Choose the lowest suitable test level. Unit tests for pure logic, minimal integration tests for real boundaries, and a small set of end-to-end critical paths. Do not duplicate every unit case in E2E. Add specialist tests only for applicable risks below.
4. Map cases to selected framework/checks already approved in `policy.json`, and to slices that carry the behavior contract. The existing runner executes those checks for slices and the final gate. Review the real command arguments, actual discovered test count and outcomes; zero executed required tests, skips of required cases, missing reports and unjustified exclusions are not evidence of PASS.
5. The seal checks structural traceability; it cannot judge whether a case is meaningful, whether a framework name truthfully describes a command, or whether every listed case executed. At verification use native reporter/exit code and existing metric evidence where supported; record failures, skips, unavailable evidence, and exact runner outputs. Do not claim per-case execution purely from the plan or exit code.

No extra runner, universal framework installer, blanket coverage percentage, or exhaustive cross-product checklist. A high line percentage cannot replace strong assertions and access to important branches. For high-risk code consider coverage of decisions/branches, targeted mutation or property-based tests and review the residual risk.

## Framework shortlist — discover only applicable entries

| Stack / risk | Native or existing first | Specialist if justified |
|---|---|---|
| Python | [unittest](https://docs.python.org/3/library/unittest.html), existing [pytest](https://docs.pytest.org/en/stable/) | [Hypothesis](https://hypothesis.readthedocs.io/) for invariants, generated inputs; coverage.py if measurable branch coverage required |
| JavaScript / TypeScript | [node:test](https://nodejs.org/api/test.html), existing Jest or Vitest | Browser tests for real UI; property testing for complex inputs |
| Java / Kotlin | [JUnit](https://docs.junit.org/current/user-guide/), existing build runner | Testcontainers for actual service dependencies |
| .NET | [MSTest, NUnit or xUnit](https://learn.microsoft.com/en-us/dotnet/core/testing/); dotnet test | ASP.NET Core integration testing when hosting an API |
| Go | [testing](https://pkg.go.dev/testing), go test | Built-in fuzzing or race detector for input/concurrency hazards |
| Rust | cargo test, native test harness | proptest for invariants |
| Browser UI | existing UI framework tests | [Playwright](https://playwright.dev/docs/best-practices) or Cypress for critical browser behavior; accessibility checks where relevant |
| Service / database boundary | existing integration tests with realistic isolated fixtures | Testcontainers for real database/broker semantics; [Pact](https://docs.pact.io/) for independently evolving consumer/provider contracts |
| Performance/SLO | existing repeatable measurement | [k6](https://grafana.com/docs/k6/latest/using-k6/thresholds/) for measurable workload thresholds |
| Security-sensitive boundary | existing security test suite, positive and negative authorization checks | [OWASP WSTG](https://owasp.org/www-project-web-security-testing-guide/) for risk-specific guidance |
| Assertion quality | existing branch reports and meaningful assertions | [Stryker](https://stryker-mutator.io/docs/) or stack equivalent mutation testing for selected critical logic |
| Agent / LLM | deterministic tool/schema/routing/permission assertions; fixed adversarial fixtures | stochastic eval datasets and measured pass thresholds only where non-deterministic behavior matters |

Names are examples, not evidence that a package is installed or suitable. Confirm actual versions and capabilities using upstream documentation and the project environment. If existing tests cover the risk, do not add another framework.

## Cases selected by actual risk

| Kind | Trigger / representative examples |
|---|---|
| nominal | ordinary valid path, expected result and observable side effects |
| negative | malformed/empty input, missing/extra/duplicate fields, invalid values, errors; expected rejection, exit code, no partial write |
| boundary | adjacent min/max thresholds, zero, empty/single/multiple items, precision and ordering |
| regression | defect reproduction; same behavior before/after rework where applicable |
| property / fuzz | invariants, permutation, conservation, round trip, difficult input space |
| integration / contract | filesystem/DB/API/serialization, unavailable dependency, compatibility with callers and schemas |
| state / recovery / concurrency | transitions, repeat/idempotency, interruption, resume, timeout, lock/contention, applicable race conditions |
| security | permission boundaries, secret redaction, path traversal/injections, untrusted input according to threat model |
| performance | realistic workload and explicit latency/resource thresholds |
| accessibility / e2e / compatibility | critical user journey, keyboard and accessibility needs, supported runtimes/platforms |
| mutation | evaluate strength of assertions for critical behavior when justified |

Use the [ISTQB CTFL syllabus](https://www.istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/) for partition, boundary, decision-table and state techniques. Use isolated deterministic fixtures, fixed or recorded seeds/clocks where necessary, independent expected results, meaningful assertions and test names. Avoid sleeps, network calls in unit tests, uncontrolled randomness and mocks of the behavior under test. Document intentional skips; a flaky failure must not be hidden with unconditional retries.

## Contract

New strict installs use `require_test_design: true`. Existing project policy is preserved on upgrade: enable this flag explicitly before a new workflow, not during an active sealed task. If the optional block is present, it is validated even for legacy policies. The planning command supplies an empty object and field guidance when required.

Illustrative CLI case using the standard library, no external dependencies. Here B1 is a contract for parsing a CSV with required headers; check ID `unit` must exist in the approved policy and be used by a change that references B1. Test references are planned selectors, not receipts.

```json
{
  "testing": {
    "frameworks": [
      {
        "name": "unittest",
        "reason": "Reuse Python standard library for this small CLI",
        "evidence": "Python runtime confirmed; approved unit command",
        "check_ids": ["unit"]
      }
    ],
    "cases": [
      {"id":"TC1","contract_id":"B1","kind":"nominal","scenario":"Valid header and one row","expected":"Parsed expense record","test_ref":"test_csv.CsvTests.test_valid","check_id":"unit"},
      {"id":"TC2","contract_id":"B1","kind":"negative","scenario":"Missing, duplicate or unexpected header (subtests)","expected":"Reject with a validation error","test_ref":"test_csv.CsvTests.test_bad_headers","check_id":"unit"},
      {"id":"TC3","contract_id":"B1","kind":"boundary","scenario":"Header only, zero data rows","expected":"Empty result if allowed by the contract","test_ref":"test_csv.CsvTests.test_header_only","check_id":"unit"}
    ],
    "not_applicable": {}
  }
}
```

Every contract needs at least one case. Nominal, negative and boundary each need a case or a specific per-contract exclusion in `not_applicable` (e.g. `{"B1":{"boundary":"Fixed constant comparison; no variable-size or ordered inputs"}}`). Other kinds are selected only from the actual risk. Every selected framework/check must be linked to a case; checks for formatting, lint or unrelated quality dimensions need not masquerade as behavioral tests. The sealed dossier shows cases and justifications on its existing validation page. No extra candidate discovery rows or human questions are generated.

## Runtime count evidence

Strict testing designs require every mapped behavioral command to set both `capture_metrics: true` and `require_test_counts: true` in the approved policy before seal. Use a native runner or a small project-owned adapter that derives counts from its actual result object or machine-readable report from the current invocation. Never print invented counts or reuse a previous report. The command must preserve the native failure exit status.

The existing stdout protocol accepts exactly one record, for example:

```text
GAICA_METRICS {"tests_run":3,"tests_failed":0,"tests_skipped":0}
````

Counts must be nonnegative integers; tests_run must be positive and failures/skips must be zero for this required command. Keep optional skipped tests outside the required selection, with reviewed exclusions.

### Per-case evidence

Aggregate counts do not prove that each planned selector executed. The same required command must also print exactly one per-case record listing the native IDs of the tests that passed in this invocation:

```text
GAICA_CASES {"passed":["test_csv.CsvTests.test_valid","test_csv.CsvTests.test_bad_headers"]}
```

Use the runner's native IDs as `test_ref`. At `verify`, each distinct reference for the step's contracts and check needs a separate passing ID in that invocation. The final gate applies the same rule to every reference for the check. Exact matches take priority. For a full dotted unittest ID (`module.Class.method`), a single leading `tests.` may differ because the adapter includes that root only when `tests/__init__.py` exists. All other package segments must match. A passing ID can be used once per check, even when other unrelated tests passed.

Missing evidence leaves the step in EXECUTING. The number of passed IDs cannot exceed `tests_run`. Review the assertions as well as the IDs when approving a plan.

Ready-made unittest adapter (standard library only, derives both records from the actual result object): copy `.claude/engineering/templates/python_unittest_adapter.py` into the project (for example `run_tests.py`) and register it as the check command. For a Python unittest project you need not copy anything: run `workflow.py add-test-check --name NAME` (DISCOVERY or PLANNING) and the controller registers the shipped adapter as a required check, with the exact command shown in the sealed dossier for human approval; no hand editing of `policy.json`. Do not write your own adapter or edit the copy: agent-written adapters have broken on newer Python versions. Other runners must print the same two records.

Nonbehavioral checks do not require these flags. Existing legacy policies remain compatible unless they opt into the stricter command contract.

**Limits of the per-case record.** The `GAICA_CASES` record is capped at 64 KiB (about 2000 test IDs) because receipts are stored in workflow state; a runner must list every passing test, so larger suites should be verified through narrower registered checks (one per module or marker). Any stdout line can forge the record: only `passed` ≤ `tests_run` is cross-checked, so this proves traceability to the runner's own report, not assertion quality.
