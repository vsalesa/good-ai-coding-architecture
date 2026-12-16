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

For GAICA itself, extend the existing atlas generator rather than replacing it with a disconnected documentation site. This skill defines the reusable contract, not a claim that the generator already implements it.
