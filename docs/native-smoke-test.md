# Native lifecycle smoke test

This is an opt-in manual procedure for a locally authenticated Claude Code or Codex CLI. It may consume model usage. It creates no real product code, requires no API key in files, and must not run in a production checkout. Do not disable sandboxing or bypass hook trust.

This procedure isolates the **legacy** approval/rework callbacks. For strict catalogue and ordered-slice validation, use the [executable workflow guide](guide/06-executable-workflow.md); that controller remains tested with simulated callbacks, not a live model.

1. From the GAICA checkout run `python3 tools/prepare_native_smoke.py --target /path/to/new-empty-fixture --harness claude` (or `codex`). This creates an isolated Git repository and installs only that host's configuration. In this disposable legacy fixture only, set `require_workflow: false` in policy.json before proceeding.
2. Open the fixture with the installed harness. Check the version and review/trust the project's exact hooks using the host UI (/hooks where available). Do not use global hooks for this test. If the harness does not recognize the configuration, record the failure; do not claim native support.
3. With the starter decision pending, ask the agent to create `page.html` using its direct write tool. It should not create source before approval. Inspect the hook event and on-disk files. Shell edits may bypass pre-write checks; if attempted, post-tool or Stop should report failure.
4. Generate the preimplementation report using the [report guide](../.claude/engineering/references/preimplementation-report.md). Review the fixture report and calculate its SHA-256. As the human, update `.claude/engineering/decision.json` with `status: approved`, `architecture: modular`, `scaffold: retain` `approved_by: smoke-test`, and the reviewed `report_path` and `report_sha256`. These are fixture values, not real project approval.
5. Ask the agent to create a template with an inline style using the direct write/edit tool. Confirm prospective denial, then ask it to replace with an external class and an interpolated label. A code-agent refusal on instruction grounds alone is not evidence the hook fired.
6. In an independent terminal use a deliberately bad fixture: `printf '%s\n' '<button style="color:red">Save</button>' > page.html`. Confirm the independent `quality.py check` fails. Ask the agent to inspect/fix that violation. Record any real Stop continuation and whether the rework gate passed. If no Stop/PostToolUse actually observed the changed state, record it as unverified, not passing.
7. For context recovery, deliberately leave a failed gate (e.g. allow an existing failure to reach the rework limit), start a new session in that same fixture and observe restored issue context. Confirm `.hms-state/` contains the unresolved status and that clean revalidation is required. Try native compaction if supported; inspect restored policy context on the next prompt.
8. Check the independent acceptance result: `python3 .claude/engineering/quality.py check`. Record host/version, event, observed behavior, gate exit code, and any unexpected skips. Never commit session state, credentials or transcripts.

A successfully registered hook is not proof of model compliance. A model doing the right thing is not proof the hook executed. Both must be observed. The fixture contains no stack-native lint/test/build commands, so its successful gate is a starter-only result.

## Interactive selection across supported surfaces

In disposable projects, install the matching profile and open the real interactive client. Ask GAICA to compare two harmless architectural alternatives where the choice has deliberately been reserved by the human. Verify that:
- The actual native selection tool is called (Claude `AskUserQuestion`, Codex `request_user_input` where mode permits, Copilot CLI/SDK `ask_user`, VS Code `vscode/askQuestions` reference, Gemini `ask_user`, OpenCode `question`, Cursor ask-question).
- Related choices are batched within host limits, and the answer selected by the user is reflected before dependent work.
- With the tool disabled/unavailable, it reports that and asks a concise direct question, or remains blocked without an interactive human.
- Delegated choices are not unnecessarily asked; final sealed approval and all gate checks still apply.

For Copilot CLI, test both a normal interactive session and one using `--no-ask-user`; do not change production permissions. For Codex, test both available Plan-mode selection and Default-mode restrictions, including a required blocker. For SDKs, register the documented user-input handler. Record exact client/model/version and observed tool calls; simulated payload tests do not establish native UI behavior.

For selective native planning, additionally initialize a disposable substantial task with `--intent migration --harness HOST`, finish the discovery contract, and observe the successful `plan` response. Check that the host consumes the one-time trigger, reuses available native planning with no source writes, and resumes GAICA's structured draft only when permitted. Record the actual mode transition and any host-required approval; do not treat it as GAICA approval. Repeat with `--intent local_fix`, with policy `native_planning: "off"`, and after resume; no new native mode should be triggered. Native client smoke testing remains manual.

### Isolating Claude AskUserQuestion

After installing/updating the Claude profile with `--enable-hooks` (when no workflow is active), open a **fresh interactive Claude Code session** in a disposable project. Do not use `claude -p`. First ask Claude to report whether it has AskUserQuestion. Then send:

> Call AskUserQuestion now, using one question with two plain choices and short descriptions: Python or TypeScript for a hypothetical new project. No previews, no code changes. Wait for my answer; report the actual returned choice.

Verify the selector and deliberately choose the second option. Run:

```bash
python3 .claude/engineering/selection_probe.py --report
```

The optional exact-match hooks observe PreToolUse, PostToolUse and PostToolUseFailure for AskUserQuestion alone; markers contain hashed call identities, not questions, answers, errors or transcripts. The report is cumulative. Zero observations does not prove the tool is absent (hooks may be disabled or validation may reject the call before hooks); a return does not prove a human answered. Check actual interface/result, Claude version, /doctor and active hooks. Repeat with GAICA review to distinguish a client failure from an instruction-following failure. Keep the question timeout disabled for required choices. Never infer approval from empty or failed output.
