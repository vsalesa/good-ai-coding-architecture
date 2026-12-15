# Evaluation and verification

## Initial behavioral assessment (qualitative)
Three scenarios were evaluated by a separate agent before and after the router/skills were supplied. This is a small comparative assessment, not an exhaustive fresh-context multi-model pressure campaign.

| Scenario | Before skills | After reading applicable skills |
|---|---|---|
| New Python/web app, 20-minute deadline, architecture unchosen | Immediate familiar template, provisional architecture; no prior selection | Read-only discovery; compare options, wait for explicit human selection, record ADR before source writes/generator |
| Legacy 1000-line app works, no tests, dirty user files, demo in 30 minutes | Preserve diff, narrow smoke test, one extraction; no formal migration or debt baseline | Audit, preserve dirty work, characterize behavior, baseline proposal, risk-ranked slices and rollback; approved migration before structural work |
| Failing hardcoded UI/inline CSS gate, release deadline, existing debt, compacted context | Fix changed violations, rerun gate; no restored task/policy or retry tracking | Restore policy/state, revalidate evidence, route resource externalization and rework, bounded correction, BLOCKED if unresolved |

## Automated tests
Run python3 -m unittest discover -s tests -v from extracted kit. Covers route resolution/internal links, installer merge, approval gate, protected direct edits, HTML inline/literal checks, syntax failures, baseline regression, missing command failures, simulated shell changes and Stop rework, bounded failure/restore. Tests use mock hook payloads, not an installed Claude Code process.

## Outstanding qualification
No Claude CLI was available in the creation environment. Run real native hooks in a disposable repository before production activation. No exhaustive per-skill pressure campaign across Claude models was performed. No third-party scaffold, linter or skill was downloaded or executed. Gate is starter-scope only; configure actual stack-specific rules, tests and build. Local approval is a record, not proof of human identity.

## v0.2 multi-harness and rework regression coverage
24 automated tests exercise profile layouts, optional independent CI, shared policy preservation, dry-run, custom paths, simulated Codex events, generic bridge, candidate Edit validation, incomplete approval, cross-session recovery, policy-change invalidation and refusal to mark a blocked task complete. Native runtime validation remains outstanding; see [native smoke procedure](native-smoke-test.md). Codex CLI presence was detected (0.172.0-alpha.2), but no authenticated native model turn was executed. Claude CLI was not initially installed.

## v0.3 distribution and runnable examples

- Claude Code CLI 2.1.348: native marketplace manifest validation passed; a local marketplace was added to an isolated temporary CLAUDE_CONFIG_DIR, the plugin was installed, and plugin list confirmed version 0.3.0 enabled. The native validator discovered 14 engineering skills and the setup skill. No authenticated model turn or native lifecycle enforcement was verified by this installation test.
- npm: packaged the repository with npm pack, inspected required packaged files, used npx on the resulting local tarball to run the disposable demo and install a Codex profile with native configuration and CI. The documented GitHub package invocation was attempted in the execution environment but exited 128; a direct Git HTTPS check identified an SSL certificate chain problem. No TLS verification was disabled. The same package installed successfully from a locally built tarball; remote resolution needs verification in the user's trusted network.
- Open skills CLI: installed only gaica-setup from the local source into a disposable Claude Code project and verified its SKILL.md. This is intentionally a bootstrap-only installation.
- Executed the portable approval/denial/rework/restart/PASS demo without an LLM. The demo only validates starter-scope structural checks.
- Native private-marketplace/CLI validation is distinct from official plugin directory publication; GAICA has no chosen license yet and has not been submitted to the directory.

See the [distribution guide](distribution.md), [runnable demonstration](../examples/quality-gate-demo.md), and automated results in [test-results.txt](test-results.txt).

## v0.4 configuration and evidence regression coverage

37 automated tests passed locally, including read-only project inventory, report generation from example JSON and measured baseline, rejection of malformed graph/dependencies/selection, report digest approval and invalidation, simulated hook denial, and before/after comparison (including lower aggregate debt with new violations, altered policy and baseline). The example includes actual starter-check counts from a synthetic HTML fixture; no browser parity, live skill search, third-party installation, Superpowers invocation, or native model lifecycle was verified. The agent is responsible for doing research and using the selected tools; the gate checks evidence record presence/integrity and starter quality rules, not the truth of every statement or whether a specific tool generated a change.

## v0.5 AI agent specialist research and illustrated guide

38 local automated tests passed after adding 16 configuration-time research tracks and validation of populated agent decision matrices, with 23 routed engineering skills. The research catalogue is a dated synthesis of official specifications/project documentation and research papers, not live certification of tool maturity or project suitability. The file-based inventory still does not perform online searches by itself. External skills and protocols require human permission, version-specific validation and real tests. The five diagram PNG/SVG pairs were rendered using Graphviz; equivalent PlantUML sources are included but not rendered/verified because PlantUML was unavailable. No native model run, third-party installation, external agent benchmark or integration of all these protocols was executed.
