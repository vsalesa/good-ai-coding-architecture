# 01 · Installation and deployment

Distribute one engine across different coding harnesses instead of maintaining separate implementations.

[Architecture atlas](README.md) · [Interactive HTML](installation.html) · [Standalone SVG](diagrams/installation.svg) · [Graphviz DOT](diagrams/installation.dot)

![01 · Installation and deployment block diagram](diagrams/installation.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Claude marketplace](installation.md#distribution) — setup skill
- [npx / CLI](installation.md#distribution) — Node wrapper
- [Git / ZIP](installation.md#distribution) — Python installer
- [install.py](installation.md#projection) — dry-run / projection
- [Skills + instructions](routing.md) — harness paths
- [Shared engine](lifecycle.md) — policy / controller
- [Optional adapter](integration.md) — native / generic
- [Optional CI](ci.md) — standalone gate

<a id="distribution"></a>
## Distribution paths

Claude plugin registration makes skills discoverable; project-local governance still requires the setup skill or installer. The npx entry point delegates to the Python installer. Git clone or an extracted ZIP invokes install.py directly. The skills manager imports the bootstrap skill only.

Use a reviewed commit and dry-run the installer against the target. Install only the profiles in use. Review collisions and changes to existing instructions before enabling hooks.


<a id="projection"></a>
## Project projection

The installer projects canonical skills, shared engineering files, harness instructions and optional adapters into the target project. The common engine lives under .claude/engineering even for other harnesses. Harness-specific paths are described by harnesses.json. Python 3.10+ is the engine requirement; Node is required for npx.

Native hook installation is opt-in for supported Claude and Codex profiles. Other profiles receive guidance or a generic JSON event bridge; the host must map and enforce its events. Optional GitHub CI is independent of the model.

The installer automatically builds the project-local GCR SQLite FTS5 index in .hms-state/gcr/index.sqlite. Reindex with python3 .claude/engineering/gcr.py --root . reindex; opt in to a managed QMD index with --enable-qmd. Review conflicting files on upgrades.


<a id="limits"></a>
## Deployment boundary

Installing a plugin is not equivalent to turning on project enforcement. Verify the files and require_workflow policy before beginning; review trust prompts from the host. Existing policies are preserved on upgrade. Isolate provisioning and review credentials, permissions and external code.

## Implementation and further reading

- [install.py](../../install.py)
- [harnesses.json](../../harnesses.json)
- [cli/gaica.cjs](../../cli/gaica.cjs)
- [docs/distribution.md](../../docs/distribution.md)
- [docs/harnesses.md](../../docs/harnesses.md)
- [proposals/GCR-QUICKSTART.md](../../proposals/GCR-QUICKSTART.md)
