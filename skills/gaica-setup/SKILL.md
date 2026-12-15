---
name: gaica-setup
description: Set up Good AI Coding Architecture in a specific project on explicit user request, including routed skills, policy, validators and optional hooks. Do not install or activate anything automatically.
---

# Set up Good AI Coding Architecture

This is a portable installation entry point, not the architecture engine itself. Use it when the human asks to install GAICA in a particular repository. Do not change global settings, approve architecture, or execute remote package code without the human's explicit choice.

1. Identify the target repository and harness. Ask if unclear. Available profiles are claude, codex, copilot, gemini, opencode, cursor, generic, and all.
2. Explain that project-level enforcement requires the complete package: copying individual skills cannot install the shared engine, policy, approval record, or hook configuration.
3. Propose a dry-run, then wait for the user to approve execution. Prefer a reviewed local checkout or the bundled installer if this skill is loaded from an actual Claude Code plugin. If the plugin root is available and the following path resolves to the installed plugin, use:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/install.py" --target /path/to/project --harness claude --dry-run
   ```

   If the variable remains unresolved (for example when a generic skill manager copied only this directory), use the GitHub package from the [official project repository](https://github.com/vsalesa/good-ai-coding-architecture):

   ```bash
   npx --package=github:vsalesa/good-ai-coding-architecture -- gaica install --target /path/to/project --harness generic --dry-run
   ```

   Replace the target and harness with the human-approved values. A pinned Git commit can be specified in the package source. Python 3.10+ is required; npx also requires Node/npm.
4. Review the dry-run output and source. If the human agrees, repeat without `--dry-run`. Only add `--enable-hooks` if explicitly selected for Claude or Codex; only add `--github-ci` if the user wants GitHub Actions. Never use global installation or bypass host hook trust. Existing policy and decisions must not be overwritten.
5. The project is now ready for read-only discovery, not automatic implementation. Open the installed router and route registry; the human must select the architecture and scaffold before writing source.
6. Verify integration with the installed harness, run the independent gate, and distinguish starter validation from application-level tests. See [the full how-to](https://github.com/vsalesa/good-ai-coding-architecture/blob/main/README.md).

If installation is not possible, explain the missing requirement. Never claim hooks or CI are enabled just because this setup skill exists.
