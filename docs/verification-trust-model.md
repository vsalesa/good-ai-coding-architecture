# Verification trust model

GAICA distinguishes quantitative acceptance, receipt binding and collector authenticity. Passing a numeric threshold is not proof of an authentic measurement.

## Current implementation
Final visual receipts bind the inventory, approved command configuration, task UUID and sealed workflow bundle using SHA-256. The workflow checks these bindings at finish and completion. Duplicate mapped receipts are rejected. Governance sealing covers policy, engine modules, skills and CI workflow files.

Optional `collector_provenance` covers every metric collector with a canonical project-relative path and SHA-256. The runner verifies the file before and after final checks and at completion, rejects symlink components, and requires `argv[0]` to be exactly `./` followed by the declared path. This is a direct-execution profile, not a portable interpreter profile. It does not pin shebang interpreters or transitive dependencies, prevent races, or authenticate output.

## Trust boundary
The local runner and its state are trusted by the current design. A command may emit fabricated GAICA_METRICS values; a writer with access to receipt state may recompute hashes. Neither case is prevented by digest binding alone. Do not describe this as cryptographic attestation or adversarial tamper resistance.

## Next implementation requirements
Use reviewed collectors with pinned executable/script and dependency provenance, and isolate the collector and evidence writer from the agent's writable scope. For adversarial assurance, use an independently controlled runner or CI identity and authenticated attestations verified against an external trust anchor. Never store signing secrets in agent-writable project state. Test fabricated metrics, modified collectors and rewritten receipts.

## Migration
Existing completed workflows whose visual receipts lack command_sha256 or context_sha256 require a new approved verification workflow; do not backfill hashes onto old evidence. Direct validator calls without optional binding context retain legacy behavior.

## Status
Implementation under review on feature/verification-quality. CI at c2b886a passed Python 3.10/3.12 unit and integration jobs and documentation build/navigation/integrity jobs. Live Pages publication is not yet verified.

## Reusable verification engine
The metric protocol, threshold evaluator and evidence binding are intended as shared infrastructure across domain skills. Each domain supplies its own reviewed collectors, criteria and acceptance thresholds. UI/UX is the initial integration; security, data, backend and documentation profiles are prospective extensions, not implemented integrations.
