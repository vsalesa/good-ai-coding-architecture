# 13 · Hooks, portable bridge and enforcement

Connect lifecycle events to the same project-local validator, while distinguishing guidance, preventive checks and detective checks.

[Architecture atlas](README.md) · [Interactive HTML](integration.html) · [Standalone SVG](diagrams/integration.svg) · [Graphviz DOT](diagrams/integration.dot)

![13 · Hooks, portable bridge and enforcement block diagram](diagrams/integration.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Harness lifecycle](integration.md#events) — native events
- [Custom harness](integration.md#bridge) — portable event JSON
- [harness_api.py](integration.md#bridge) — normalize event / response
- [hooks.py](integration.md#events) — route / pre / post / stop
- [Workflow controller](lifecycle.md) — scope / approval
- [Quality validator](quality.md) — prospective / current scan
- [Persistent violations](state.md) — resume / compact
- [Host decision](integration.md#coverage) — deny / blocked / rework
- [Independent gate](ci.md) — not dependent on hooks

<a id="events"></a>
## Lifecycle events

hooks.py handles session start, prompt submit, pre-tool, post-tool, compaction, stop and task completion events as supported by each host. Prompt routing provides skill context; start/resume restores unresolved governance state. Direct recognized write operations can be denied before mutation when approval/scope is missing or prospective content violates the rules. Post-tool and stop checks detect violations and require rework.

Installed harness instructions require GCR context before optional reference reads. Native hooks remind the agent after classification; they do not call a model or confer approval. An unavailable index must not remove mandatory skill requirements.


<a id="bridge"></a>
## Generic integration

harness_api.py maps a portable JSON event (event, stable session_id, tool_name, tool_input, prompt and harness) into the same hook engine. Responses include continue, deny, blocked or rework, message and hook exit code. The adapter does not invent a separate policy. The integrating host must actually enforce the result, map write tools correctly and handle failures.


<a id="coverage"></a>
## Coverage and limits

Native Claude/Codex hooks are optional and depend on trust, version and supported hooks. Cursor, Gemini, Copilot, OpenCode or custom environments may use instructions, manual CLI or a bridge where supported. Terminal commands, external programs and unsupported tools cannot be assumed to receive preventative interception. Post-tool checks may detect rather than prevent changes; direct filesystem access is not sandboxed by GAICA.


<a id="resume"></a>
## Durable enforcement

The session state preserves unresolved violations across prompts and compaction; strict workflow state has its own persisted task identity and receipts. If a hook reports rework or blocked, do not merely regenerate a success message. Inspect status and follow the recovery path. CI provides an independent gate even when hooks are unavailable or misconfigured.

## Implementation and further reading

- [.claude/engineering/hooks.py](../../.claude/engineering/hooks.py)
- [.claude/engineering/harness_api.py](../../.claude/engineering/harness_api.py)
- [.claude/engineering/routes.json](../../.claude/engineering/routes.json)
- [docs/harnesses.md](../../docs/harnesses.md)
- [.claude/skills/persistent-enforcement/SKILL.md](../../.claude/skills/persistent-enforcement/SKILL.md)
- [proposals/GCR-QUICKSTART.md](../../proposals/GCR-QUICKSTART.md)
