# Verification trust model

GAICA distinguishes quantitative acceptance, receipt binding and collector authenticity. Passing a numeric threshold is not proof of an authentic measurement.

## Current implementation
Final visual receipts bind the inventory, approved command configuration, task UUID and sealed workflow bundle using SHA-256. The workflow checks these bindings at finish and completion. Duplicate mapped receipts are rejected. Governance sealing covers policy, engine modules, skills and CI workflow files.

Optional `collector_provenance` covers every metric collector with a canonical project-relative path and SHA-256. The runner verifies the file before and after final checks and at completion, rejects symlink components, and requires `argv[0]` to be exactly `./` followed by the declared path. The legacy direct-execution profile remains supported. An optional interpreter entry now supports an explicit `python-isolated` profile: pin the canonical absolute interpreter path and SHA-256, with argv beginning exactly `[interpreter, "-I", "-S", "./collector.py"]` (substitute the reviewed script path). No PATH lookup or unreviewed interpreter flags. The contract is host-specific and must be approved again when the runtime path or binary changes. Python isolation flags reduce ambient import configuration, not OS permissions. Neither profile pins transitive dependencies, prevents races, or authenticates output.

## Trust boundary
The local runner and its state are trusted by the current design. A command may emit fabricated GAICA_METRICS values; a writer with access to receipt state may recompute hashes. Neither case is prevented by digest binding alone. Do not describe this as cryptographic attestation or adversarial tamper resistance.

## Independent evidence verifier
The initial [independent Ed25519 verifier](independent-evidence.md) authenticates an exact signed measurement payload against operator-owned context, key fingerprint, approved collector and command hashes, and metric criteria. It is a standalone CLI, with a separate issue/accept ledger CLI; neither is yet a mandatory workflow gate or an isolated collector runner. The SQLite challenge ledger issues time-limited, random challenges, binds them to the expectation and consumes each successful acceptance in a write transaction. Challenge custody and database rollback protection must remain outside the agent's mutable scope. CI for this increment is pending.

## Next implementation requirements
Use reviewed collectors with pinned executable/script and dependency provenance, and isolate the collector and evidence writer from the agent's writable scope. For adversarial assurance, use an independently controlled runner or CI identity and authenticated attestations verified against an external trust anchor. Never store signing secrets in agent-writable project state. Test fabricated metrics, modified collectors and rewritten receipts.

## Migration
Existing completed workflows whose visual receipts lack command_sha256 or context_sha256 require a new approved verification workflow; do not backfill hashes onto old evidence. Direct validator calls without optional binding context retain legacy behavior.

## Status
The initial verification engine was integrated in main at 8a6329a; post-merge tests and Pages publication workflows succeeded. The interpreter profile was integrated with PR #5 and its Linux, Windows and macOS matrix passed.

## Reusable verification engine
The metric protocol, threshold evaluator and evidence binding are intended as shared infrastructure across domain skills. Each domain supplies its own reviewed collectors, criteria and acceptance thresholds. UI/UX is the initial integration; security, data, backend and documentation profiles are prospective extensions, not implemented integrations.
