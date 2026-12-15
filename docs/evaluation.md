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
