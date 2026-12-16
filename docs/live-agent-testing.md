# Live-agent testing in GitHub Actions

The default GAICA CI runs deterministic controller and simulated hook tests on each commit. It uses no LLM credentials and is the independent acceptance layer. Native-model trials are an optional second layer, not a substitute for deterministic checks.

| Harness | Official integration | Authentication |
|---|---|---|
| Codex | [openai/codex-action](https://github.com/openai/codex-action) | OpenAI API key in Actions secrets, configured Azure OpenAI endpoint/key, or configured GitHub OIDC workload identity |
| Claude Code | [anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) | Anthropic API key or Claude Code OAuth token; check current account and organization requirements |
| Copilot CLI | [GitHub Actions automation guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/automate-with-actions) | Fine-grained PAT or built-in GITHUB_TOKEN for enabled organization billing/policy |

API charges/credits and applicable account permissions are separate from the local controller. Do not store tokens in source or send secrets to a model. Review releases, pin actions to trusted commit SHAs in production, use disposable isolated runners and read-only GitHub permissions, avoid fork/PR-triggers for secret-bearing jobs.

## Opt-in Codex smoke

The repository provides [a manual workflow template](../examples/live-codex-smoke.yml) rather than an automatically enabled billable workflow. Review the action source, configure an appropriate API key under repository Actions secrets, then copy the template into .github/workflows/. Run only via workflow_dispatch. The workflow first runs deterministic tests, then creates a disposable fixture outside the repository and initializes an intentionally incomplete GAICA matrix. It asks a real Codex model to inspect the blocked transition; an independent Python script checks the original task ID, discovery phase, source/governance inventory, pending approval and BLOCKED gate afterwards.

The template has not been executed against a live provider in this authoring environment. Depending on the native harness version, trust and hook registration, actual hook behavior must be observed in the trace; an agent doing the right thing is not proof that a hook fired. Do not bypass sandbox or hook trust to make a smoke test pass. The API key is required only if the workflow is explicitly enabled and dispatched.

## Future acceptance matrix

Use identical sanitized disposable fixtures for Codex and Claude (and other harnesses), holding catalogue, policy, task and acceptance checks fixed:

- Incomplete/duplicated candidate matrix and invented file evidence.
- Newly discovered tool missing persistence assessment.
- Altered dossier subpage and stale approval.
- Out-of-order slice, failed command, unreviewed installation and missing provisioning.
- Resume after compaction/interruption, preserving evidence and task ID.
- Use approved deterministic generator instead of writing ad hoc scripts.
- Manual exceptions when actual domain judgement is necessary.

Record model/harness versions, exact prompts, repeated trials, independent pass/fail, cost, duration and missing observations. A model's own assertion is not a pass. Keep live trials on demand and cap time/usage. A successful smoke is one observation, not proof of general enforcement.
