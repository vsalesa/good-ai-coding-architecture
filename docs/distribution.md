# Distribution and installer integration

GAICA provides multiple ways to discover/install the same source package. None automatically authorizes project architecture, runs third-party project templates, or enables global lifecycle hooks.

## 1. Claude Code plugin marketplace

Run in a terminal:

```bash
claude plugin marketplace add vsalesa/good-ai-coding-architecture
claude plugin install good-ai-coding-architecture@gaica
claude plugin list
```

The marketplace name is `gaica`. A successful install exposes the namespaced skills, including `/good-ai-coding-architecture:gaica-setup`. Open the target project and invoke that setup skill explicitly. It can propose the bundled Python installer, require a dry-run, and ask before adding project-level hooks/CI.

The host normally records a marketplace registration and plugin installation in its settings. The plugin itself has no global hook manifest: this is deliberate. The project-specific gate must read the local approved policy and avoid running in unrelated repositories. The setup step puts the complete package in the target directory and uses the existing conflict-safe installer.

To inspect a checkout before installation:

```bash
claude plugin validate .claude-plugin/plugin.json
claude plugin validate .claude-plugin/marketplace.json
```

See the official [plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference) and [marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference). Review host installation and trust prompts. Check current host options for project versus user scope and plugin updates/removal. Native model hook testing remains separate; see [native-smoke-test.md](native-smoke-test.md).

## 2. npx / npm exec

From your target repository root:

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness claude --dry-run
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target . --harness claude --enable-hooks --github-ci
```

For reproducibility, replace the package source with a reviewed commit (replace COMMIT_SHA):

```bash
npx --package=github:vsalesa/good-ai-coding-architecture#COMMIT_SHA -- gaica install --target . --harness codex --dry-run
```

The repository's package has one executable, `gaica`, using Node only to select Python 3.10+ and forward arguments. The wrapper has no npm runtime dependencies or install lifecycle scripts. It does not publish to the npm registry; `private: true` prevents accidental publication. The GitHub package spec downloads from GitHub using npm's package resolution. A bare `npx good-ai-coding-architecture` is not a supported registry command. If the GitHub package fetch fails due to a proxy or certificate issue, use a properly trusted network or the reviewed GitHub ZIP and Python installer. Do not disable TLS validation.

`gaica demo` runs the disposable example, and `gaica install --help` lists profile flags. The executable's exit code mirrors the Python command. Node/npm is optional if installing from the source with Python directly.

See [npm exec documentation](https://docs.npmjs.com/cli/v11/commands/npm-exec/) and [Git package specifications](https://docs.npmjs.com/cli/v10/using-npm/package-spec/).

### Launch Claude Code with the installed GAICA profile

Install the existing executable from a reviewed GitHub revision (replace `COMMIT_SHA`), then prepare each repository once:

```bash
npm install -g github:vsalesa/good-ai-coding-architecture#COMMIT_SHA
cd /path/to/your/project
gaica install --target . --harness claude --enable-hooks --dry-run
gaica install --target . --harness claude --enable-hooks
gaica claude --check
gaica claude
```

The launcher requires an existing Claude Code installation and Python 3 on PATH for the installed hooks. Run it from the project root. It checks files, the installation marker and GAICA's native hook configuration, then starts the regular interactive CLI in the same directory with a small appended bootstrap instruction. A directory installed this way is the project root even when it contains only GAICA infrastructure. No additional gaica-setup skill is needed. The launcher passes this context even for existing installations; updating the global launcher does not rewrite project instructions or sealed workflow files. It does not reinstall/update GAICA, rebuild an index on every launch, change authentication, enable blanket permissions, or bypass approvals. GCR uses its existing freshness mechanism. The normal Claude trust prompts and effective policy still apply; a successful check is not proof of actual hook execution. User and managed configuration remains intact (this is not an isolated Claude profile). Do not use bare/safe mode, which can suppress GAICA customizations. For project changes or upgrades, continue to use the reviewable installer.

## 3. Agent Skills installers

Install the single self-contained setup skill with the [open skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add vsalesa/good-ai-coding-architecture --skill gaica-setup
```

Select your target agent when prompted (or consult the CLI's agent selector). Explicitly invoke the setup skill in your target project. The setup skill is also a normal directory containing `SKILL.md`, so a compatible skill manager may copy just that directory. It tells the agent to use the project installer after user review.

Do not use a copy-only skills manager as if it were the full governance installer. The 23 engineering skills refer to a shared project-local engine, routes, references and approved policy. Copying individual skills cannot install the gate or integrate the host's lifecycle. If the manager does not discover the standalone bootstrap skill, use the direct npx or manual Python install.

## 4. Any other harness

Use the Python or npx installer with `--harness generic`, `--skills-path` and `--instructions-path` customized to your host. For agents without native skill discovery, explicitly load the router and instruction file. For custom lifecycle integration, map its actual tool events to the portable JSON bridge as described in [harnesses.md](harnesses.md). No assertion is made that every harness has a native plugin store or hook format.

The independent quality gate can run locally or in the CI system of your choice. Native hooks are currently generated only for Claude and Codex, with the qualifications described in [evaluation.md](evaluation.md).


