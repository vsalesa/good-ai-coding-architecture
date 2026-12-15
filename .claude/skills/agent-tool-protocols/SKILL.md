---
name: agent-tool-protocols
description: Evaluate tool calling, MCP, UTCP, CLI-first interfaces, CLI-Anything, code mode, CodeAct, ACP, A2A, and interoperable tool and agent contracts.
---

# Select the smallest safe integration protocol

During configuration, inventory application-owned functions, existing APIs/SDKs, command-line tools, MCP servers, peer agents and user-facing clients. Read the [protocol and CLI research catalogue](../../engineering/references/agent-tool-protocols.md). Evaluate direct functions first, then CLI/native API, MCP/UTCP, programmatic tool calling and peer/UI protocols independently. Record use / evaluate / reject / defer with rationale and source; no protocol is mandatory.

Compare interoperability, discovery, schema, auth, context overhead, tool latency, streaming, lifecycle, tool namespace, permission checks, compatibility/version, deployment and operational cost. For existing CLI tools prefer tested structured output/help and stable exit codes before building wrappers. Investigate CLI-Anything only where an agent-native interface is missing; inspect generated source and run contract tests in isolation. For large tool inventories investigate lazy discovery, code mode and CLI adapters; compare actual total tokens/latency/quality. Code execution must be isolated, bounded and allowlisted; no raw arbitrary shell/code execution with production credentials.

For MCP/UTCP/OpenAPI or agent-to-agent calls, design explicit schema, trusted registry/allowlist, auth audience and user-scoped permissions, tool result and error envelope, idempotency, cancellation, version negotiation and trace IDs. Validate both arguments and results outside the model. Never rely on a tool description or Agent Card for authorization. Record version-specific feature support, compatibility tests, and whether a proposal is experimental. Use official SDKs, schema generators and deterministic protocol tests first.

When proposing missing tools or skills, recommend installation with provenance, pin, permissions and explicit human approval. Include the protocol selection and trust graph in the report before implementation.
