# Architecture choices and constraints

Page 5 of 28 · [Contents](../report.md) · [Previous](003-discovery.md) · [Next](005-execution.md)

## Options and constraints


| Architecture / scaffold option | Evidence | Trade-off | Decision |
| --- | --- | --- | --- |
| MVC | greenfield design | Adopting MVC would force adding a presentation layer where none is needed, increasing complexity | REJECT |
| MVVM | greenfield design | MVVM requires a reactive binding layer; no such layer exists in a batch Python pipeline | REJECT |
| Layered / N-Tier | greenfield design | Slight rigidity between layers; acceptable for small project | APPLY |
| Hexagonal / Clean Architecture | greenfield design | Adds interface overhead for a small codebase | EVALUATE |
| Vertical Slice Architecture | greenfield design | Vertical slice benefits arise with multiple distinct features; single-domain agent has only one slice | DEFER |
| Event-driven architecture | greenfield design | Event-driven adds broker (Kafka/RabbitMQ) infrastructure with no throughput benefit at decenas/día | REJECT |
| Modular monolith | greenfield design | Harder to scale independently (not needed at this volume) | APPLY |
| Microservices | greenfield design | Microservices require service mesh, distributed tracing, inter-service auth; unjustified for single-domain agent | REJECT |
| Minimal native scaffold | greenfield design | Minimal dependency footprint; aligns with Python 2024 standards | APPLY |
| Reviewed reference template | greenfield design | Only use if template matches project shape | EVALUATE |
| Cookiecutter | greenfield design | Only if template closely matches needs | EVALUATE |
| Copier | greenfield design | Prefer uv native if no org template exists | EVALUATE |
| GitHub template repositories | greenfield design | Only adopt if template matches shape closely | EVALUATE |

- Constraint: Email source: Microsoft 365 (MS Graph API) — no Gmail or IMAP support required
- Constraint: Database: SQLite — no network database required at current volume (decenas/día)
- Constraint: Authentication: service principal (client_credentials) for unattended autonomous operation
- Constraint: Volume: decenas/día — batch scheduling sufficient; no streaming or event broker required
- Constraint: Operation mode: fully autonomous — no human review step before persisting extracted data
- Constraint: Runtime: Python 3.11+ with uv package manager
- Constraint: No UI: headless batch agent; no web or CLI interaction required beyond manual trigger

- Unknown: Exact schema of target emails (field names and types) — requires sample emails from user before finalizing ExtractedEmail DTO
- Unknown: Azure App Registration exists and has Mail.Read permission — requires confirmation from user
- Unknown: Acceptable extraction accuracy threshold — requires user definition for promotion gate
- Unknown: Whether extracted emails need deduplication across runs — watermark assumed via email ID cursor

## Selected architecture / design patterns


| Pattern | Source/evidence | Reason | Decision |
| --- | --- | --- | --- |
| Factory Method | greenfield design | EVALUATE: add if extraction schema varies by email type | EVALUATE |
| Adapter | greenfield design | APPLY: isolates M365 and DB as swappable adapters | APPLY |
| Decorator | greenfield design | EVALUATE: use tenacity library instead if retry is needed | EVALUATE |
| Facade | greenfield design | APPLY: Graph API is complex; facade reduces coupling | APPLY |
| Strategy | greenfield design | APPLY: enables extraction strategy evolution without rewrite | APPLY |
| Repository | greenfield design | APPLY: standard pattern for data access; enables mocking | APPLY |
| DTO | greenfield design | APPLY: typed contract prevents bad data reaching DB | APPLY |
| SOLID | greenfield design | APPLY: mandatory quality baseline | APPLY |
| DRY | greenfield design | APPLY: mandatory quality baseline | APPLY |
| KISS | greenfield design | APPLY: guard against over-engineering | APPLY |
| Dependency injection | greenfield design | APPLY: testability requirement | APPLY |
| deterministic-dag | GREENFIELD_DESIGN | APPLY: start with deterministic DAG; avoids LLM overhead on control flow | APPLY |
| claude-structured-output | GREENFIELD_DESIGN | APPLY: structured output reduces extraction errors vs free-form prompt | APPLY |

## Agent architecture research decisions


| Track ID | Candidates considered | Source/version | Decision | Reason / experiment |
| --- | --- | --- | --- | --- |
| orchestration | deterministic-dag (SELECTED), ReAct loop (REJECTED), plan-execute (REJECTED) | ai-agent-architecture skill track evaluation | APPLY | Sequential extraction pipeline is deterministic; deterministic-dag selected; ReAct adds LLM overhead on control flow with no benefit for structured extraction |
| multi_agent | single-agent baseline (SELECTED), agent-as-tool (NOT_APPLICABLE), supervisor (NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | NOT_APPLICABLE | Single-domain extraction pipeline; no coordination or multiple agents required; single-agent sufficient |
| tools_protocols | native tool_call (SELECTED), MCP (REJECTED), UTCP (REJECTED), REST/OpenAPI (NOT_APPLICABLE) | ai-agent-architecture skill + agent-tool-protocols skill | APPLY | Direct anthropic tool_use API sufficient; MCP adds broker complexity without benefit for internal single-agent |
| cli_code | __main__.py entry point (SELECTED), CLI-Anything (DEFERRED), mcp2cli (NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | EVALUATE | Simple __main__.py for manual trigger; full CLI-Anything framework deferred unless needed for integration |
| peer_protocols | none (all patterns NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | NOT_APPLICABLE | No agent-to-agent communication required; standalone autonomous batch agent |
| agentic_ui | none (all patterns NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | NOT_APPLICABLE | Headless autonomous agent; no user interface required; batch extraction produces structured data only |
| visualization | none (all patterns NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | NOT_APPLICABLE | Batch extraction pipeline produces structured data to SQLite DB; no charts or diagrams required |
| retrieval | direct Graph API read (SELECTED), vector search (NOT_APPLICABLE), GraphRAG (NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | NOT_APPLICABLE | Email reading is direct API access via MS Graph; no semantic retrieval required for structured field extraction |
| memory | ProcessedEmailCursor SQLite watermark (SELECTED), MemGPT (REJECTED), mem0 (REJECTED) | ai-agent-architecture skill track evaluation | APPLY | Simple ID-based cursor prevents email reprocessing; SQLite cursor table reuses existing DB; no semantic memory required |
| efficiency | structured output + deterministic tools first (SELECTED), LLMLingua (DEFERRED), FrugalGPT (DEFERRED) | ai-agent-architecture skill track evaluation | APPLY | tool_use structured output minimizes token usage; deterministic DAG avoids unnecessary LLM calls on control flow; overkill optimizations deferred |
| grounding | Pydantic schema validation + tool_use (SELECTED), Chain-of-Verification (REJECTED), PAL (NOT_APPLICABLE) | ai-agent-architecture skill + agent-evaluation-safety skill | APPLY | tool_use + Pydantic catches extraction schema errors; abstention on validation failure prevents bad data reaching DB; sufficient for field extraction use case |
| security | MSAL service principal + least privilege Mail.Read (SELECTED), NeMo Guardrails (DEFERRED), sandbox/VM (NOT_APPLICABLE) | ai-agent-architecture skill + agent-evaluation-safety skill | APPLY | Service principal with minimal M365 scope; credentials via environment variables or Azure Key Vault; no hardcoded secrets |
| evaluation | pytest fixtures + accuracy threshold (SELECTED), RAGAS (DEFERRED), MAST labeling (DEFERRED), Langfuse (DEFERRED) | ai-agent-architecture skill + agent-evaluation-safety skill | APPLY | 10-email fixture set with field accuracy assertion is sufficient quality gate for MVP; MAST/RAGAS deferred unless complexity grows |
| runtime | native anthropic SDK + APScheduler (SELECTED), LangGraph (REJECTED), Google ADK (REJECTED), OpenAI Agents SDK (NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | APPLY | KISS: native SDK + APScheduler handles all requirements without framework overhead; LangGraph overkill for linear 4-step DAG |
| optimization | test-driven improvement (DEFERRED), DSPy (DEFERRED), GEPA (DEFERRED), Reflexion (DEFERRED) | ai-agent-architecture skill track evaluation | DEFER | Optimize extraction prompts based on observed errors after initial deployment; DSPy/Reflexion deferred as premature for MVP |
| references | msgraph-sdk-python official samples (EVALUATE), anthropic-quickstarts Python examples (EVALUATE), OpenHands (NOT_APPLICABLE) | ai-agent-architecture skill track evaluation | EVALUATE | Check official MS Graph mail reading examples before implementing GraphEmailFacade; anthropic tool_use quickstarts for extraction pattern |


[Contents](../report.md) · [Previous](003-discovery.md) · [Next](005-execution.md)
