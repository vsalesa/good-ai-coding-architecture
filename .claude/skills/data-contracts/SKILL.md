---
name: data-contracts
description: Use when creating or changing database access, API contracts, DTOs, asynchronous events, service integration, or command/query models.
---

# Data and API boundaries

Read [data/API references](../../engineering/references/patterns.md). Define explicit contracts first.

- Repository only where it provides owned domain/persistence boundary; do not wrap an ORM with indistinguishable pass-through methods. Keep transaction ownership and effects clear.
- DTOs validate input/output at trust boundaries; avoid exposing persistence entities, secrets, or internal fields. Version changes and test backward compatibility.
- Select REST when resource/HTTP semantics fit, GraphQL for justified client query flexibility, gRPC for strongly typed RPC/streaming. Document errors, validation, authorization, retries and timeouts.
- Apply CQRS only when independently evolving read/write requirements justify distinct models; separate stores/event sourcing are optional and add complexity.
- Events require versioned schemas, idempotency, ordering assumptions, failure handling and observability.
- Use project-native contract generation: OpenAPI, GraphQL schema/codegen, protobuf tooling; distinguish contract source from generated artifacts.

Implement contract, integration and failure-mode tests. For migration, inventory consumers, compatibility, rollback and data handling before changes. Route architecture-selection for consequential contract/topology redesign.
