---
name: visual-quality-audit
description: Audit frontend design contract compliance, accessibility, responsive behavior and visual regressions.
---

# Verify visual quality with evidence

Compare implementation with the approved design contract and representative user journeys. Check token usage, component reuse, typography, spacing, contrast, keyboard navigation, accessible names, focus, touch targets, overflow and state coverage.

Use deterministic lint, accessibility and browser tests where available. Capture screenshots at contract-defined viewports and compare against approved baselines. Separate measurable failures from subjective visual judgments. Record commands, versions, artifacts and actual results; mark unavailable checks as unverified, never passed.

Route code-rework for failures and repeat affected checks. Follow existing quality gates and autonomy policy; do not claim a visual audit is enforced merely because this skill exists.
