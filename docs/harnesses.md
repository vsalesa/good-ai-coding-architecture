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
