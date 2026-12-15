# Preimplementation approval and visual report

For a new project or meaningful structural rework, the agent must first discover the installed stack, audit actual behavior, search relevant skills, recommend installations, compare scaffolds and evaluate deterministic tools. Use the Superpowers integration where approved/available. Only then draft the plan. An unavailable search is a disclosed gap, not a fabricated search result.

From the target root (Python 3.10+):
```bash
mkdir -p .hms-state/audit docs
python3 .claude/engineering/scorecard.py capture > .hms-state/audit/before.json
cp .claude/engineering/templates/preimplementation-plan.json .hms-state/audit/plan.json
# Fill the structured JSON with actual project evidence and the proposed changes.
python3 .claude/engineering/plan_report.py .hms-state/audit/plan.json .hms-state/audit/before.json > docs/gaica-preimplementation.md
```
Check the exit code and rendered report before presenting it. The generator produces current/proposed Mermaid dependency maps with evidence tables, measured-hotspot bars, planned risk/method bars, skill/installation and tooling ledgers, change dependencies, rollback and behavior contract. It does not infer a complete dependency graph or determine whether the agent's evidence is true. Use approved stack-native analyzers to collect additional metrics; distinguish measured BEFORE from qualitative/planned estimates.

The human reviews the exact Markdown and records its relative path and SHA-256 in `decision.json` together with the architecture/scaffold and reviewer. Compute the digest with a local SHA-256 tool (e.g. `sha256sum docs/gaica-preimplementation.md`, or Python's hashlib). The default new-install policy requires a report with the GAICA marker and an exact matching digest. A changed/deleted report or invalid path blocks direct source write hooks and the final gate until human review. Human approval is a local governance record, not a signature, and the gate cannot prove that the report is accurate, a tool was invoked, or a particular task is covered by an earlier approval. For every new structural task, explicitly start a new review; a human should reset the decision to pending. Shell/API writes can bypass pre-tool interception; use independent CI and branch protection.

For existing installations, the installer preserves policy and requires manual review of conflicting engine/skill files; merge the update and explicitly add `"require_preimplementation_report": true` to opt in to the new gate. Keep reviewed historical reports and BEFORE captures; use a different file for each new plan. Never overwrite approved evidence silently.

After implementation: capture AFTER to `.hms-state/audit/after.json`, run `python3 .claude/engineering/scorecard.py compare .hms-state/audit/before.json .hms-state/audit/after.json --reject-new-findings`. Inspect raw added/removed findings, scope changes, native checks and behavior parity. The scorecard's starter checks do not replace test/build or code review.

For agent/LLM projects, copy all track IDs from `agent-research-tracks.json` into `agent_research` in the plan with `id`, `candidates`, `source`, `decision` and `reason` as strings. Decisions: APPLY, EVALUATE, REJECT, DEFER or NOT_APPLICABLE. The renderer rejects incomplete populated matrices. A non-agent project leaves the list empty. The router and human review establish applicability; the report validator cannot infer all software purposes or prove research happened.
