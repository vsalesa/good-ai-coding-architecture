# 05 · Team operation and advanced adoption

> **GAICA v0.6:** for fresh installations, follow the [strict executable workflow](06-executable-workflow.md) for mandatory candidate decisions, sealed approvals and ordered slices. Standalone approval/report examples below describe the legacy approval-only gate; research and architecture guidance still applies.

[Field manual index](README.md) | [Previous: agentic systems](04-agentic-systems.md)

## 1. Maturity ladder

| Level | Capability | Evidence and promotion gate |
|---|---|---|
| 0 — Orientation | Read router, skill metadata and project docs | Understand purpose/scope, no source changes |
| 1 — Advisory | Discover/audit and recommend options | Source-based evidence, limitations and human decision |
| 2 — Configuration | Inventory, skill/tool/pattern selection and visual plan | Reviewed options, report path/hash and behavior criteria |
| 3 — Bounded implementation | Apply approved deterministic slices and tests | Diff, tool versions, actual test/build/quality outcomes |
| 4 — Persistent rework | Hooks/bridge, CI, before-after and session recovery | Prove relevant native events and independent rejection of violations; documented debt |
| 5 — Domain-specialized agents | Route AI-agent/RAG/UI/protocol research and evals | 16-track matrix, measured baseline and controls, real model evals |
| 6 — Governed team operation | Versioned standards, approval, CI/monitoring, controlled autonomy | Independent review, reproducible results, rollback, incident handling |

These are adoption levels, not automatic privileges. Human oversight depends on risk and permissions. Do not remove required confirmations simply because a project reached a higher level. For agent systems, use measurable task-specific criteria for gradually broadening low-risk scope; shrink scope when model, context, security, tool or quality drift occurs.

## 2. Team policy selection

Maintain human-owned policy and templates in a reviewed repository. Pin toolkit version, generator versions and external skills. Set up branch protection and required checks; keep GitHub Actions credentials least privilege. Review licenses before bringing in third-party code or redistributing it. Maintain separate team-specific patterns, examples, exception mechanisms and architecture owners. Consider AAD/OAuth/managed identities and private egress for corporate deployments; do not assume everyone has PATs or external npm access. Use a trusted package mirror or reviewed local ZIP for constrained networks.

Keep `policy.json`, `decision.json`, `baseline.json`, tests and CI under human review. Review source/test changes with diffs and transparent metrics. Train developers to spot bypass by exclusion or threshold changes. For installing a new profile, installer preserves existing policy/approval/baseline; for v0.4+ report verification opt-in on older projects explicitly set the policy flag after reviewing new code. Conflicting kit files are deliberately refused; merge and review manually, no silent overwrite.

## 3. New task / interrupted task

- New meaningful architecture change: reset decision pending through human action, select new task ID and report path; capture original behavior and baseline.
- Continue same scope: read project evidence, report hash, approved decision, task-state and latest unresolved gate. Re-establish source consistency and redo affected validations. Never trust a conversation summary instead of persisted evidence.
- Material plan change: stop, amend report, review new permissions and paths, obtain updated approval. Avoid silently moving a high-impact task into a small-fix route.
- Gate failure: code-rework → diagnose and prove root cause → bounded corrective action → independent verification. Do not disable tests/rewrite baseline. On exhausted retries report BLOCKED and exact recovery evidence.
- Human abort: stop immediately, preserve changes and unresolved state; provide rollback options without erasing uncommitted work.

## 4. Example operating runbook

1. Developer: create disposable fixture; install reviewed toolkit with hook/CI choice; verify docs and config.
2. Agent: run configure inventory; perform read-only discovery/audit; use specialist search with actual sources, suggest installation where appropriate, compare architecture + tool patterns.
3. Developer: approve specific installation if needed; select design intent.
4. Agent: generate report from plan JSON + BEFORE capture, present architecture diagrams and metrics, verify measured/planned claims distinct.
5. Developer: review report, set decision report path/hash and policy checks; confirm scope.
6. Agent: apply smallest reviewed slice using approved tool, preserve behavior, run tests and gate, capture diff, log evidence.
7. Agent: on fail correct within budget; hand over full evidence if blocked.
8. Developer/CI: independently confirm final gate and behavior evidence; review change, approve merge.
9. Team: monitor deployed functionality and, for agents, token cost, groundedness, policy failures, drift and MAST if applicable. Roll back or narrow scope if thresholds breached.

## 5. Troubleshooting

| Problem | What to do |
|---|---|
| Agent ignores router | Check project instructions, installed paths and host read/skill capabilities; explicitly load router; verify native hooks; use independent CI |
| Agent starts coding before plan | Stop, inspect pending report/decision and hook config; request config stage then human approval |
| Plan JSON rejected | Required fields, graph ID uniqueness/edge validity, earlier dependencies, contracts, tools and manual exception, agent research matrix completeness; don't bypass validator |
| Report changed after review | Digest differs: revisit change, approve exact updated report, document decision |
| Gate reports PASS while app broken | Starter rules alone insufficient; add behavior/build/lint/architecture commands and failure-case tests |
| Rework reduces size but worsens quality | Inspect raw fingerprint additions and actual behavior, changed scopes and new risks; reject aggregate-only success |
| Superpowers not installed | Recommend official installation if needed/approved, verify availability; fallback and disclose |
| External skills or templates blocked by network | Prefer existing reviewed local tools, record unavailable external search, propose approved offline material; do not fabricate results or disable TLS |
| Report contains sensitive content | Regenerate sanitized evidence IDs/paths, restrict raw traces/log access; reapprove; don't publish secrets |
| Model/provider version changes | Re-evaluate compatibility, context/cache behavior, safety and success baseline against holdout cases |

## 6. Evidence to archive

For each accepted task/archive preserve: reviewed ADR, report and exact digest, source commit, original/after scorecards with measurement scope, actual tool commands/version and status, behavior contract and tests, relevant eval runs, explicit baseline approvals, unresolved debt, review and rollback. Keep transient JSON local or store securely if needed; do not commit secrets, private data or unredacted logs. Use the [handover template](../../.claude/engineering/templates/handover.md).

## 7. What has been tested here

See [evaluation status](../evaluation.md) and [test results](../test-results.txt). Automated tests run on disposable Python fixtures and simulated hook events. They verify reported behavior of the starter tooling and rendering; they do not prove a live Claude/Codex turn, third-party skill invocation, tool discipline, every protocol integration or agent benchmark. Validate those in your own environment using the selected stack and real acceptance criteria. 
