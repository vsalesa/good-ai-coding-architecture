# Verification trust model

GAICA distinguishes quantitative acceptance, receipt binding and collector authenticity. Passing a numeric threshold is not proof of an authentic measurement.

## Current implementation
Final visual receipts bind the inventory, approved command configuration, task UUID and sealed workflow bundle using SHA-256. The workflow checks these bindings at finish and completion. Duplicate mapped receipts are rejected. Governance sealing covers policy, engine modules, skills and CI workflow files.

## Trust boundary
The local runner and its state are trusted by the current design. A command may emit fabricated GAICA_METRICS values; a writer with access to receipt state may recompute hashes. Neither case is prevented by digest binding alone. Do not describe this as cryptographic attestation or adversarial tamper resistance.

## Next implementation requirements
Use reviewed collectors with pinned executable/script and dependency provenance, and isolate the collector and evidence writer from the agent's writable scope. For adversarial assurance, use an independently controlled runner or CI identity and authenticated attestations verified against an external trust anchor. Never store signing secrets in agent-writable project state. Test fabricated metrics, modified collectors and rewritten receipts.

## Migration
Existing completed workflows whose visual receipts lack command_sha256 or context_sha256 require a new approved verification workflow; do not backfill hashes onto old evidence. Direct validator calls without optional binding context retain legacy behavior.

## Status
Implementation under review on feature/verification-quality. Test execution and live Pages publication are not yet verified.
