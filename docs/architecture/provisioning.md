# 11 · Tool provisioning and deterministic transformations

Use declared and reviewed recipes to obtain tools and execute known commands. The controller does not need to ask the model to write a package-install script for each tool.

[Architecture atlas](README.md) · [Interactive HTML](provisioning.html) · [Standalone SVG](diagrams/provisioning.svg) · [Graphviz DOT](diagrams/provisioning.dot)

![11 · Tool provisioning and deterministic transformations block diagram](diagrams/provisioning.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Tool research](discovery.md#research) — source / version / risk
- [Policy operations](provisioning.md#policy) — reviewed structured recipe
- [tools / configure-tools](provisioning.md#preview) — preview + preseal update
- [Sealed approval](approval.md) — exact policy hash
- [pip-install](provisioning.md#managed) — managed venv
- [npm-install](provisioning.md#managed) — managed prefix
- [https-download](provisioning.md#managed) — expected SHA-256
- [Managed tool state](state.md) — receipts + references
- [Command argv](execution.md) — native scaffold / codemod
- [Verification](quality.md) — scope / behavior

<a id="policy"></a>
## Recipe registration

policy.json separates commands (verification) from operations (application). A command declares argv, timeout where appropriate and an ID. Provisioning kinds are pip-install, npm-install and https-download. Recipes have fixed package/version and explicit HTTPS registry/index, or an exact URL, safe filename and expected lowercase SHA-256 for downloaded files. Custom recipe argv is disallowed.


<a id="preview"></a>
## Before sealing

Run workflow.py tools to preview exact generated operation intent without execution. Review provenance, package trust, version, registry, artifact hash, transitive dependencies and license. configure-tools accepts reviewed command/operation definitions before sealing. A provisioning slice has no application path scope and cannot also be a normal application modification slice; follow-on commands refer to the managed tool using its recipe ID.


<a id="managed"></a>
## Managed execution

pip creates a managed Python environment, npm installs into a managed project-local prefix, HTTPS downloads enforce size/hash constraints; tool state lives under .hms-state/tools. Commands use argv arrays with shell=False, resolving @gaica-python:<id> and @gaica-tool:<id>/<path> against recipes. Receipts and tool presence/hash are checked as implemented. Exact top-level package pins alone do not guarantee transitive dependency reproducibility.


<a id="security"></a>
## Limits and alternatives

The engine does not grant network access, bypass a corporate proxy or sandbox a program. Use a trusted package mirror, isolated runner and least privilege; verify package install side effects and credentials. Tool commands may execute untrusted code under their actual OS permissions. If a desired tool lacks a recipe, use an existing reviewed command if suitable, propose a reusable artifact, or retain an explicit manual exception.

## Implementation and further reading

- [.claude/engineering/tool_operations.py](../../.claude/engineering/tool_operations.py)
- [.claude/engineering/workflow.py](../../.claude/engineering/workflow.py)
- [.claude/engineering/policy.json](../../.claude/engineering/policy.json)
- [docs/guide/08-deterministic-apply-and-persistence.md](../../docs/guide/08-deterministic-apply-and-persistence.md)
