# Multi-harness installation

GAICA is an Agent Skills package plus a standalone Python gate. It does not depend on a model provider, SDK, API key, or hosted agent service. The existing `.claude/engineering/` location is retained for compatibility with v0.1; the directory contains portable runtime and policy files, not a dependency on Claude Code. Every installed harness uses this one policy, baseline, architecture approval and gate state. The installer projects the same source skill bodies into each chosen discovery location.

## Choose a profile

| Harness | Skill directory | Persistent instructions | Installed native lifecycle hooks |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills` | `CLAUDE.md` | Optional, `.claude/settings.json` |
| [Codex](https://developers.openai.com/codex/skills) | `.agents/skills` | `AGENTS.md` | Optional, `.codex/hooks.json`; Git and trusted project required |
| [GitHub Copilot](https://docs.github.com/en/copilot/reference/customization-cheat-sheet) | `.agents/skills` | `.github/copilot-instructions.md` | Not generated; independent gate/CI |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills` | `GEMINI.md` | Not generated; independent gate/CI |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills` | `AGENTS.md` | Not generated; independent gate/CI |
| [Cursor](https://cursor.com/docs) | `.agents/skills` | `AGENTS.md` | Not generated; explicitly load router if skills are not discovered |
| Generic / custom harness | `.agents/skills` (customizable) | `AGENTS.md` (customizable) | Portable callback bridge; host integration required |

Profile layouts are based on documented conventions where available. Discovery, supported events, permission scope and hooks differ by version and product surface. The shared skill format follows the [Agent Skills specification](https://agentskills.io/specification). Native model execution has not yet been verified for these profiles. Cursor and generic are explicit-load fallbacks, not a claim that every version discovers these directories automatically.

From the GAICA checkout, use:

```bash
python3 install.py --target /path/to/my-repo --harness codex --enable-hooks
python3 install.py --target /path/to/my-repo --harness claude --harness codex --enable-hooks
python3 install.py --target /path/to/my-repo --harness all --dry-run
python3 install.py --target /path/to/my-repo --harness all
python3 install.py --target /path/to/my-repo --harness generic --github-ci
```

Without a profile, the installer defaults to Claude for v0.1 compatibility. Add `--enable-hooks` only after review; only the Claude and Codex adapters are registered. For unknown agents, set the exact paths their harness expects:

```bash
python3 install.py --target /path/to/my-repo --harness generic \
  --skills-path .my-agent/skills --instructions-path MY_AGENT.md
```

If the harness has no automatic skill discovery or instruction file, explicitly direct it to read the installed router and the route registry before modifying code. In an API-driven agent, load those files into its task initialization and call the callback bridge at the actual lifecycle boundaries.

Existing human-owned policy/approval/baseline files are preserved. Other conflicting kit files cause a refusal rather than being overwritten. To upgrade v0.1, review and merge changed kit files; do not delete human-owned decisions or debt allowances. Several native skill search paths may expose the same skill when installing all profiles; install only the harnesses you use, or select the desired duplicate. Skill-manager-only installs that copy SKILL.md without the referenced engineering runtime are incomplete. Use the GAICA installer for the full system. For plugin, npx and skill-manager bootstrap commands, see [distribution.md](distribution.md).

## Enforcement layers

1. **Instructions and skills:** route discovery, scaffold selection, implementation, review and rework. They are model guidance, not a proof of compliance.
2. **Native hooks:** Claude and Codex profiles use the shared adapter with only supported event names. Claude uses its project-directory environment variable; Codex uses the Git root and compatible lifecycle JSON. Direct Write and known text Edit payloads can be denied; shell/patch-based modifications are audited afterward. The Codex adapter also rejects recognized apply_patch calls while approval is pending. Other write paths are not a security boundary. Codex needs a trusted project and explicit hook trust (inspect with /hooks).
3. **Portable callback bridge:** for custom agents, call the command below, map your real events and normalize the tool payloads. For products with other native hook schemas, implement a small adapter around this protocol rather than copying the Claude config.
4. **Independent acceptance:** configure actual stack commands and invoke the gate at handoff and CI. The same command works even when no AI is running.

```bash
python3 .claude/engineering/quality.py audit
python3 .claude/engineering/quality.py check
```

Run the check from the target repository root. CI can run it on a clean checkout and require success before merging. Use `--github-ci` to install the starter workflow at `.github/workflows/architecture-gate.yml` without overwriting an existing conflicting file. Review dependency setup and configure a required status check in the hosting platform; the installer does not change repository protection rules. A local Git hook may invoke the same command, but checking a working tree alone is not proof of what is staged; keep CI authoritative. A PASS only certifies the configured checks.

### Generic callback protocol (JSON on stdin/stdout)

Example from a repository root:

```bash
printf '%s\n' '{"event":"start","session_id":"job-123","harness":"custom"}' \
  | python3 .claude/engineering/harness_api.py
```

| Event | When to call |
|---|---|
| `start` | Initialize a new session or resume with a stable session ID |
| `prompt` | Before the model receives the user request; include optional `prompt` |
| `pre_tool` | Before a tool is called |
| `post_tool` | After a tool that may change the filesystem |
| `compact` | Before context compaction; reload context via start/prompt afterward |
| `stop` | Before accepting the end of the coding turn |
| `task_complete` | Before marking a coding task completed |

Requests must have `event` and `session_id`; use a consistent, unique session ID and harness name. For tool events supply `tool_name` and `tool_input`: normalized Write (`file_path`, `content`), Edit (`file_path`, `old_string`, `new_string`, optional `replace_all`), or the actual other tool name. All paths refer to the target repository. Unsupported edit schemas and shell operations require post-tool audit.

Responses have `decision` (continue, deny, rework, blocked), `message`, and normally `hook_exit_code`. Inject nonempty messages into the model context. Deny must prevent a pending tool; rework must continue validation with feedback; blocked must leave the task unresolved and inform the human. Continue means the callback did not request intervention, not that every engineering requirement passed. The bridge emits JSON even on invalid input; inspect the decision, not just process exit status. Missing callbacks/tools must not be treated as compliance.

Native schemas: [Claude Code hooks](https://code.claude.com/docs/en/hooks), [Codex hooks](https://developers.openai.com/codex/hooks), [Gemini CLI hooks](https://geminicli.com/docs/hooks/), [Copilot hooks](https://docs.github.com/en/copilot/reference/customization-cheat-sheet), [OpenCode plugins](https://opencode.ai/docs/plugins/). Gemini, Copilot, OpenCode, Cursor and custom hosts need separate native adapter implementation/validation if automatic lifecycle interception is required.

## Native smoke test

Use the disposable fixture described in [native-smoke-test.md](native-smoke-test.md); automated tests use real Python hook subprocesses with simulated host payloads, not an actual model session.

## Native tool selection and progress

The installation profile describes storage/discovery; the **active host surface** describes available tools. One `copilot` installation covers Copilot CLI, VS Code and SDK; select the appropriate tool at runtime instead of duplicating the project governance. See the installed `.claude/engineering/native_capabilities.json` for the curated inventory with documentation URLs.

| Active surface | Human choice | Native progress | Additional capabilities |
|---|---|---|---|
| Claude Code | `AskUserQuestion` | `TaskCreate`, `TaskUpdate`, `TaskList`, `TaskGet` (legacy `TodoWrite` if enabled) | `Agent`, `Skill`, `LSP`, plan/worktree tools, `Monitor`, `ReportFindings`, `ToolSearch` |
| Codex | `request_user_input` (mode-dependent) | `update_plan` (not in Plan mode) | Use actual advertised capabilities |
| Copilot CLI | `ask_user` (unless disabled/headless) | Use actual advertised capabilities | `task`, optional `run_program`, file/search/shell tools |
| Copilot VS Code | `vscode/askQuestions` | `todos` | `agent/runSubagent` (VS Code references, not presumed wire identifiers) |
| Copilot SDK | `ask_user` with host user-input handler | Host-dependent | Host-dependent |
| Gemini CLI | `ask_user` | `write_todos` | `activate_skill`, experimental task tracker |
| OpenCode | `question` | Version-dependent | `skill`, `subagent`, `execute` (current documentation) |
| Cursor | Ask-question tool (`AskQuestion`, model-dependent) | Native plans when offered | Use actual advertised capabilities |
| Generic | Advertised host question tool | Host-dependent | Host-dependent |

Inspect the mapping (no LLM/API calls):

```bash
python3 .claude/engineering/harness_capabilities.py
python3 .claude/engineering/harness_capabilities.py --harness copilot-cli
```

Instructions and router require the advertised native selector for genuine human choices where permitted. Claude/Codex hooks repeat the current surface's preference at session/prompt/compaction events; portable clients can pass `harness: "copilot-cli"`, `"copilot-vscode"`, `"gemini"` or another registered surface to the callback bridge. Other host integrations use installed instructions, not automatically installed hooks. Native progress mirrors task progress in the UI when possible; the GAICA workflow ledger remains the source of truth.

Example: if review identifies three related HUMAN_REVIEW decisions, present them together within the native selector's input limits, with a recommendation and consequences. Do not ask delegated choices. If the selection tool is unavailable, state that fact, ask directly in text and wait; a headless client must stop dependent work if a human choice is mandatory. Codex Default mode has separate restrictions: use its question tool only for permitted optional material questions, and ask required blockers directly. Never use a selection tool to escalate permissions. Do not change host settings or modes to force a tool. Regardless of UI, seal and exact human approval remain independent and mandatory.

This is conditional tool preference and model guidance, not proof that a tool exists in every model or that a model called it. The registry does not grant permissions or invoke host tools; live interaction needs verification in each real client. Programmatic tool calling, subagents and native plan modes do not bypass the existing gate.

## Optional native planning (selective)

GAICA remains the authoritative persistent planner. On initialization, classify scope with `--intent` and pass the actual host surface; no extra interview is needed. The default `native_planning: "selective"` recommends native planning for explicitly substantial design work (`architecture`, `migration`, `complex_refactor`, `complex_feature`) or unspecified greenfield work, not small features, local fixes, reviews or unspecified rework. Set `"native_planning": "off"` in the project policy to suppress the recommendation. This choice never changes required GAICA reviews.

```bash
python3 .claude/engineering/workflow.py init --intent migration --harness claude
# Complete GAICA discovery using the returned contract.
python3 .claude/engineering/workflow.py plan --harness claude
```

Only the successful DISCOVERY → PLANNING transition emits `native_planning.trigger: true` when selected. The result names the documented mechanism (Claude/Gemini entry/exit tools; Codex/Copilot/Cursor/OpenCode client planning modes; others unknown). It is an instruction to the active agent, not a Python invocation of a tool. An advertised, permitted entry tool can be used to explore the design; if planning mode is already active reuse it. Client-only modes are optional: do not simulate slash commands, force a mode or prompt solely to switch. Where the host forbids draft writes in its native mode, follow host controls to leave it before persisting the plan. Reuse the validated discovery and do not produce independent competing plans. Native approval is not GAICA's final seal approval.

`status` and resumed sessions only report advice, never trigger re-entry. No additional gate is introduced if native planning is unavailable. Runtime mode availability is not inferred just from the registry.

### Claude selection diagnostics

For a real decision checkpoint, `workflow.py review --harness claude` returns the native selection reminder. Opt-in Claude hooks also capture content-free observations of AskUserQuestion attempts, returns and execution failures. Use `python3 .claude/engineering/selection_probe.py --report` to inspect counts. See [native smoke procedure](native-smoke-test.md#isolating-claude-askuserquestion). These observations are diagnostic only; not tool availability detection or human approval.

## Balanced deterministic dispatch (GDC, first increment)

GAICA preserves creative and exploratory work while requiring the existing deterministic controller for exact, unambiguous registered operations. In strict workflow mode, project policy `"deterministic_dispatch": "enforce"` (default when absent) redirects a recognized simple shell command that exactly matches a reviewed `operations[].argv` at the project root. `"observe"` reports matching routes without redirecting; `"off"` disables this routing. The policy does not grant tool permissions or modify the command. The controller's approved `workflow.py apply` path remains mandatory for deterministic operation receipts. Registered checks remain usable for debugging, but only controller verification creates acceptance evidence.

Inspect a decision without executing anything:

```bash
printf '%s\n' '{"tool_name":"Bash","cwd":"/absolute/project/root","tool_input":{"command":"ruff format ."}}' \
 | python3 .claude/engineering/gdc.py
```

The example requires a matching reviewed operation in policy and the actual absolute project root. Results distinguish exact registered operations/checks, ambiguous matches and unclassified calls. Unclassified does not mean safe, read-only or authorized. Complex shell strings, alternate working directories, environment/shell overrides, quotes, pipelines and expansion are intentionally not interpreted. Existing phase, path, approval and post-tool gates remain in force. No automatic command substitution or rerun is performed. Existing native Bash hooks and portable adapters can consume the decision; exact live host coverage is still to be tested. Session state stores only classification/action counts, not raw commands. Inspect them with `python3 .claude/engineering/gdc.py --report`, which reports observed attempts, not completed executions. A governance-only edit now invalidates the strict snapshot as well.

This is not a sandbox, and does not guarantee interception for every invocation or host. Unknown creative/exploratory work stays possible under the approved scope, independent tests and final gate. Future capability adapters must prove semantic equivalence, validate outputs and preserve critical evidence before expanding hard redirects.

### Versioned capability calls (GDC)

| Capability | Deterministic boundary |
| --- | --- |
| `json.validate` | Strict JSON syntax only |
| `json.normalize` | Remove a single Markdown fence or unambiguous trailing commas; strictly parse again; no writes |
| `workflow.repair` | Existing locked DISCOVERY controller; exact diagnosed fields, draft hash, attempt budget and full validation |
| `gcr.context` | Mandatory skills and canonical optional provenance/budget verification |

Example normalization request: `{"schema_version":1,"capability_id":"json.normalize","parameters":{"document":"[1,]"}}`. For workflow repair, pass either `{"patch_file":"relative/patch.json"}` (existing patch envelope with draft SHA) or `{"syntax_sha":"<current draft SHA256>"}` as parameters, never both. A successful repair does not advance the phase or grant approval. On timeout or invalid receipt, inspect workflow status before any retry.

Use the installed `gdc.py --describe` to see the registered parameter JSON schemas and `gdc.py --invoke` with a JSON request on stdin. The first explicit adapters are `json.validate` (syntax/duplicate keys/nonfinite numbers only, no schema acceptance or patch) and `gcr.context` (existing GCR engine, mandatory skill content checked against the route registry, optional passages rechecked against canonical bytes and budget). Example for Claude, from project root:

```json
{"schema_version":1,"capability_id":"gcr.context","parameters":{"flow":"audit","query":"architecture audit","write":false,"domains":[],"skills_root":".claude/skills","budget":2500}}
```

Choose the actual flow, query, domains and write intent. Use `.agents/skills` or `.opencode/skills` for those installed profiles. There is no arbitrary command, path, database override, or QMD-enablement field. GCR may update its existing local derived index and usage state; this is not source-write approval. The result envelope reports DETERMINISTIC (selection/validation succeeded, not a guarantee of identical retrieval or timing), BLOCKED (contract failure), UNAVAILABLE (adapter failure/timeout with explicit canonical fallback), or NOT_SUPPORTED (unknown adapter). Non-success returns exit 2. A result SHA-256 identifies the returned output, not proof of model consumption or acceptance. The GDC dispatcher does not automatically retry, switch to an LLM, or grant host permissions. The existing GCR direct CLI is retained for compatibility; using the structured route is instructed, not universally intercepted. RTK is outside scope. `json.normalize` and `workflow.repair` are registered adapters; arbitrary JSON Patch is not supported. Direct canonical GCR context calls may be counted as DIRECT_GCR_CONTEXT observations, not proof of bypass or completed execution.
