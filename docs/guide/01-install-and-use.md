# 01 · Install, invoke and understand GAICA

[Field manual index](README.md) | [Next: configure and plan](02-configure-and-plan.md)

## 1. What is the problem?

An agent can make a program work but leave all markup, styling, text, business logic and data in one file; bypass known framework idioms; invent a new scaffold; or forget decisions after compaction. GAICA's purpose is **human ownership**. It combines routed instructions (skills), a persistent configuration and task record, a read-only discovery/audit phase, a structured plan with visual evidence, reproducible transformations, and independent verification. It avoids both giant prompts and superficial “split every file” rules.

GAICA cannot guarantee a model follows every instruction. Its Python gate checks a starter-scope set of enforceable rules and any stack-native commands you configure. It does not semantically prove architecture, safety, behavior or correct use of external tools. Native hooks are opt-in, not a sandbox or privilege boundary. That's why the workflow combines human decisions, deterministic evidence, project-specific tests and independent CI.

## 2. Choose your installation path

Requirements: Python 3.10+; Git recommended; Node/npm only for npx/skills manager. Work inside the target project, or use explicit target path. Inspect the package/commit before executing, especially in corporate environments. Don't disable TLS or approval controls to overcome network issues.

| Need | Method | Caveat |
|---|---|---|
| Claude Code plugin explorer | Marketplace + gaica-setup | Plugin discovery alone does not install project governance |
| Multiple harnesses | npx package wrapper | Same Python installer underneath, not another engine |
| Offline/proxy-restricted target | Reviewed Git clone/ZIP | Local installer requires no npm; external discovery may be limited |
| General Agent Skills manager | Bootstrap only | Installing a single skill without shared engine is incomplete |
| Custom harness | Generic profile + bridge | Host owns event mapping, control and tool enforcement |

### Claude Code

```bash
claude plugin marketplace add vsalesa/good-ai-coding-architecture
claude plugin install good-ai-coding-architecture@gaica
claude plugin list
```

Open your target directory and invoke:

```text
/good-ai-coding-architecture:gaica-setup
```

Review the install dry-run, profile, optional hooks and CI. If the plugin is absent, use manual installation. Use a trusted/pinned release or commit for production. The Claude plugin makes namespaced skills discoverable; project installation configures `.claude/engineering/`, skills and optional project hooks. Avoid duplicate discovery by selecting only your active profiles.

### npx, Git or ZIP

From the target root:

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness codex --dry-run
# After review:
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness codex --enable-hooks --github-ci
```

Or clone the kit in a different directory and run:

```bash
python3 /path/to/gaica/install.py --target /path/to/project --harness claude --dry-run
python3 /path/to/gaica/install.py --target /path/to/project --harness claude --enable-hooks
```

Use `--github-ci` only if you intend to add the independent workflow. Use profile `copilot`, `gemini`, `opencode`, `cursor`, `generic` or repeat `--harness` for several. See the [complete harness guide](../harnesses.md). For generic Agent Skills managers, install `gaica-setup` using [skills CLI](https://github.com/vercel-labs/skills); still run the project installer.

## 3. What to inspect after installation

| File / directory | Human-owned or engine? | Purpose |
|---|---|---|
| `.claude/engineering/policy.json` | Human-owned | Scope, review thresholds, commands, maximum retries, required report |
| `.claude/engineering/decision.json` | Human-owned | Approved architecture, scaffold, reviewer and reviewed report SHA-256 |
| `.claude/engineering/baseline.json` | Human-owned | Reviewed fingerprint-count allowances for existing debt |
| `.claude/engineering/routes.json` | Engine/router | Route to skill set by task and domain |
| `.claude/engineering/configure.py` | Engine | Local inventory, manifest-based hints and search seeds |
| `.claude/engineering/quality.py` | Engine | Independent checks and verified command statuses |
| `.claude/engineering/plan_report.py` | Engine | Validate/render structured plan and measured BEFORE inventory |
| `.claude/engineering/scorecard.py` | Engine | Same-scope inventories and before/after comparisons |
| `.hms-state/` | Local transient evidence | Session state, audit JSON and draft plan; ignored by Git by design |
| `docs/` | Reviewed project documentation | ADR, report, handover, reviewed design and acceptance |
| Harness skill directory | Shared canonical skills copied by installer | Routing, not a substitute for policy and tests |

Run the audit (does not execute project tests):

```bash
python3 .claude/engineering/quality.py audit
python3 .claude/engineering/quality.py check
```

For a fresh install expect `AUDIT` and `BLOCKED`, respectively. The initial pending decision is intentional. Check native hook settings in the host, not just file presence. Use a disposable repo for the [native smoke procedure](../native-smoke-test.md).

## 4. First request to the agent

> Use Good AI Coding Architecture. Load the router and every applicable skill. Before changing application code, run configure, inspect the repository or ZIP safely, discover relevant specialist skills, suggest needed installations, compare scaffolds and architecture patterns, identify deterministic development/refactoring tools, and present a visual preimplementation report. Wait for my approval. Apply deterministic tools wherever suitable, preserve behavior, run independent tests and the gate, and leave maintainable code and a reproducible handover.

A shorter prompt works once project instructions and skills are installed, but explicitly request a new plan for meaningful new architecture. Don't assume an already approved task authorizes a different one.

## 5. Optional Superpowers

Check the installed skill list first. If Superpowers is needed, the agent should recommend its supported installation and ask for approval. Claude Code official/upstream instructions document:

```text
/plugin install superpowers@claude-plugins-official
```

Check the actual [upstream README](https://github.com/obra/superpowers) and your marketplace before installing. Superpowers is used as a methodology layer: brainstorming and debugging during discovery, writing-plans after provisional design, execution/TDD after final report approval, code review and verification during validation. No automatic third-party installation, no assumed invocation. GAICA can continue with documented gaps/fallbacks if unavailable.

## 6. Expected result at this level

The agent should be able to explain why it is not writing application code yet, what evidence it needs, what routing it loaded, what's already installed, what options will be evaluated and when you will be consulted. If it starts generating source, stop it and request the pending report and current decision. A successful demo or installed plugin is not proof of native lifecycle enforcement.
