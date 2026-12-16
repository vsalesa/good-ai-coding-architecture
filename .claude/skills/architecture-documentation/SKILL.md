---
name: architecture-documentation
description: Use when creating, updating or auditing project architecture documentation, interactive diagrams, architecture atlases or technical handover maps.
---

# Interactive top-down architecture documentation

Create a navigable architectural atlas for any software project, independent of its language, framework or hosting provider. Inspect the real repository, configuration, interfaces, runtime and lifecycle before modeling it. Distinguish implemented, in-progress and planned capabilities; never invent implementation evidence.

## Mandatory dual-view contract

Every architecture section and meaningful subsystem has two complementary views from the same canonical model:
- Structure: aligned rectangular bricks, organized into named responsibility layers. Peer components share a row; common concerns are explicitly transverse. A layer is not a timeline.
- Flow: directed execution or data/control transitions, with labeled decisions, branches, failures and dependencies. Derive edges from real behavior, not by flattening structural layers into a fake sequence.

Both views use the exact same reusable ArchitectureCard visual component: identical type colors, typography, borders, spacing, title, concise visible functional description, type label and navigation affordance. Only layout and connectors differ. Gates remain rectangular cards with labeled outcomes. Preserve alignment and equal card heights within a structural row; keep readable text on mobile rather than shrinking an entire desktop diagram.

## Top-down drill-down

- The overview leads to subsystem diagrams, then meaningful component diagrams, then terminal technical details and source references.
- All cards in both views and meaningful group headers link to a valid detail or subdiagram; the same component always resolves to the same canonical destination.
- Each subsystem view offers Structure / Flow switching while preserving the selected component, breadcrumbs, parent and home navigation. Support deep links, browser history, keyboard activation, visible focus, touch and responsive layouts.
- Terminal components lead to actual contracts, files and implementation evidence. Do not invent further layers merely to make every branch equally deep.

## Canonical data and visual system

Keep a single versioned model (JSON/YAML or equivalent) and a reusable renderer; externalize styles/tokens and content. Do not hand-maintain competing copies of SVG, HTML and Markdown. Generate link-capable SVG or accessible HTML cards (inline SVG or appropriate embedding; static img embedding is not interactive). Use consistent project design tokens if they exist; retain semantic type mapping across both views.

Required component fields: stable id, unique meaningful name, short functional description, primary element type, implementation status, canonical destination and evidence/source references. Named layers and groups have distinct identities and meaningful titles. No placeholders (Group 1, Component X, TBD), duplicate names or parent/child name repetition. Shared elements are references to one canonical definition, not new definitions. See [model and acceptance contract](references/model-contract.md).

## Publication and quality gates

Generate outputs deterministically, validate the canonical model before rendering, audit navigation and source references, test both views and drill-down in desktop/mobile layouts, and verify published revision after deployment. Include a plain text/Markdown fallback. Record actual test evidence and limitations. Use the existing design system and native stack tools; avoid unnecessary framework dependencies. Keep docs synchronized with architectural changes.

For GAICA itself, extend the existing atlas generator rather than replacing it with a disconnected documentation site. The standalone generator is implemented; GAICA atlas migration and full browser acceptance remain separate tasks.

## Deterministic tool interface

Inspired by [A2UI](https://a2ui.org/), use a versioned semantic JSON payload, not generated HTML, SVG, CSS or JavaScript. The renderer owns the visual catalog. This is a GAICA-specific contract, not an A2UI wire-protocol implementation.

From the project root:

```bash
python .claude/skills/architecture-documentation/tools/generate.py architecture.json --output docs/architecture-generated
python .claude/skills/architecture-documentation/tools/generate.py architecture.json --output docs/architecture-generated --check
```

See [minimal JSON example](examples/minimal.json). Each nonterminal component declares named layers and explicit directed flow rows/edges. Destinations derive from stable component IDs; arbitrary URLs, style fields and executable markup are not part of the contract. The CLI emits JSON success/error and a content hash manifest. Use an owned output directory; do not overwrite unrelated documentation. The renderer currently produces HTML cards with an SVG connector overlay and a Markdown fallback. Runtime layout depends on viewport and fonts. Integrate with project CI and publish the generated files only after review.

## Documentation parity and replacement rule

A visual atlas must not replace substantive technical explanation with card summaries. Preserve all relevant existing sections and paragraphs, chapter navigation, reader, source references and desktop/mobile access. The canonical model accepts structured plain-text sections; render them with a table of contents and stable deep links. For migration, compare every original section against generated output and review usability in real browsers. Keep the existing documentation route live until parity and acceptance are established. Preserve the original directed arrow semantics and visible transition labels; a numbered edge list is only an accessible supplement, not a substitute for an intelligible flow diagram.

GAICA's GDE migration is staged at /architecture/gde/ until the maintainer accepts replacement of /architecture/.


## Concrete examples

Provide an illustrative practical example for every canonical component and every substantive documentation section in a complete atlas. Keep examples in the semantic JSON `example` field, not in diagram markup. Describe a realistic input, decision or operation and its expected result. Tie each case to the specific component: name actual tools or commands when applicable, identify involved files or artifacts, and state what would happen on success or failure. If no tool is needed, describe the human/browser decision or action instead. Clearly label simulations as hypothetical and distinguish future capabilities from currently implemented behavior; do not imply that illustrative cases were executed. Reuse shared component identities instead of duplicating their pages. Keep the card summaries concise; place examples in the linked component detail and reading view, including the Markdown fallback. In GAICA the projection enforces complete example coverage against the canonical component and section identities, so adding a new component requires adding its example before the atlas can be built.

## Standalone diagram export

The generated Structure and Flow screens expose SVG download actions. Export uses the currently rendered viewport geometry and shared semantic card styles, preserves directed paths, labels, and component links, and emits native SVG without scripts or foreignObject. If dense flows use numbered label fallbacks, include their transition legend. Links resolve back to the original hosted atlas; offline diagrams remain readable but navigation requires access to that origin. The exported SVG geometry is viewport/font dependent, unlike the byte-reproducible canonical HTML generation. Verify both exported modes in Chromium and WebKit; do not claim server-side SVG generation or pixel-identical rendering across fonts.

## Dense-flow acceptance

The trusted renderer may increase inter-row spacing in bounded steps to fit full semantic transition labels. Audit every chapter flow in desktop Chromium/WebKit and the corresponding mobile devices. Canonical migration acceptance requires every directed transition to display its original label rather than a numbered fallback. Generic payloads retain the accessible numbered fallback only when bounded placement cannot fit; this fails canonical migration acceptance. Do not equate label count with visual clarity: inspect complex edge crossings and actual screenshots before cutover.
