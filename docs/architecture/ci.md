# 16 · Continuous integration and acceptance

Test the deterministic controller separately from optional tests with a real agent. A model's statement that it obeyed a hook is not proof.

[Architecture atlas](README.md) · [Interactive HTML](ci.html) · [Standalone SVG](diagrams/ci.svg) · [Graphviz DOT](diagrams/ci.dot)

![16 · Continuous integration and acceptance block diagram](diagrams/ci.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Change / pull request](ci.md#ci) — reviewed repository
- [Deterministic tests](ci.md#ci) — no model / no API key
- [Disposable task fixture](ci.md#native) — incomplete candidate matrix
- [Optional real harness](ci.md#native) — manual dispatch + secret
- [Independent checker](ci.md#matrix) — inspect actual state
- [Acceptance evidence](ci.md#matrix) — pass/fail / gaps
- [Human reviewer](approval.md) — release decision

<a id="ci"></a>
## Default repository CI

The repository's GAICA tests workflow runs unittest discovery on supported Python versions. Tests exercise distribution, harness adapters, preimplementation, quality, workflow and provisioning. These tests run without API keys or paid model calls. For an installed project, opt in to an independent GitHub CI gate; review job permissions and protect required checks.


<a id="native"></a>
## Opt-in native agent smoke

The manual Codex smoke template prepares an isolated disposable project with an incomplete candidate matrix, calls a real agent with a configured API credential and independently inspects preserved task identity, DISCOVERY state, inventory, pending approval and BLOCKED gate. The supplied template is not activated automatically and has not been run against a live provider in this authoring environment.


<a id="matrix"></a>
## What to test

Include missing and duplicate options, invalid or changed evidence, tampered dossier subpages, stale approvals, out-of-order slices, failed commands, unapproved tooling, resume/compaction, manual exceptions and deterministic generator use. Compare identical sanitized fixtures across harnesses with recorded model/version, exact prompts, costs, durations, independent outcomes and repeated trials.


<a id="limits"></a>
## Production controls

Use least-privilege runner permissions, pinned reviewed actions, secret-bearing jobs only on trusted/manual triggers and bounded usage. Require an independent result, not a screenshot or self-reported pass. Native hook firing must be observed in the host trace. One smoke is an observation—not proof of general enforcement.


<a id="public-verification"></a>
## Public documentation acceptance

The Pages workflow audits internal atlas HTML links before deployment. After deployment, a separate verification job compares the public revision, manifest membership and published bytes with the checkout, then runs the existing Chromium and WebKit desktop and mobile scenarios against the public URL. Screenshots are retained as evidence.

A successful deployment is not acceptance until verification passes. External references, exhaustive browser navigation and physical device behavior remain outside automated coverage.

## Implementation and further reading

- [.github/workflows/ci.yml](../../.github/workflows/ci.yml)
- [docs/live-agent-testing.md](../../docs/live-agent-testing.md)
- [docs/native-smoke-test.md](../../docs/native-smoke-test.md)
- [examples/live-codex-smoke.yml](../../examples/live-codex-smoke.yml)
- [tools/prepare_native_smoke.py](../../tools/prepare_native_smoke.py)
- [tools/check_native_smoke.py](../../tools/check_native_smoke.py)
- [tools/verify_published_docs.py](../../tools/verify_published_docs.py)
- [tools/check_atlas_links.py](../../tools/check_atlas_links.py)
- [tools/test_mobile_atlas.py](../../tools/test_mobile_atlas.py)
- [.github/workflows/pages.yml](../../.github/workflows/pages.yml)
