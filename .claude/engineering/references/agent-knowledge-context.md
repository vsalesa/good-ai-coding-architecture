# Knowledge, memory, RAG and context engineering

Research snapshot: 2026-12-15. Choose according to evidence needs, corpus structure, privacy and actual evaluation. No memory/RAG technique removes the need to verify claims.

## Retrieval pipeline: independent components and measurements

| Stage | Candidates and alternatives | Deterministic checks |
|---|---|---|
| Ingestion | Existing structured data connectors, [Docling](https://github.com/docling-project/docling), [Unstructured](https://github.com/Unstructured-IO/unstructured), OCR/table parsers | Validate source, version, MIME/size, access, table extraction and source spans; isolate malicious documents |
| Chunking | Semantic/document-aware boundaries, parent/child, overlapping text, sentence window, source offsets | Measure retrieval recall vs chunk/token cost; preserve headings, tables, page IDs |
| Exact/lexical | SQL, SQLite FTS5, BM25, OpenSearch/Elasticsearch, native search; no retrieval if exact known context | Test exact IDs/names and filters, access control |
| Dense | Embedding API or local model; HNSW/IVF indexes using [pgvector](https://github.com/pgvector/pgvector), [Qdrant](https://github.com/qdrant/qdrant), [Milvus](https://github.com/milvus-io/milvus), [FAISS](https://github.com/facebookresearch/faiss) | Pin embedding model/dimension and index settings; evaluate recall, consistency, cost and ACL filtering |
| Hybrid / rerank | Lexical + vector, rank fusion, cross-encoder, [ColBERT](https://github.com/stanford-futuredata/ColBERT) late interaction | Measure ranked relevance (Recall@k, nDCG/MRR), cost, latency; avoid double counting |
| Query understanding | Deterministic filters and query classification; multi-query, multi-hop, decomposition, [HyDE](https://arxiv.org/abs/2212.10496) | Query intent, permissions, source scope, caps; generated hypothetical text is NOT evidence |
| Adaptive/corrective | Retrieval only when needed; insufficient relevance triggers reformulation or abstention. [Self-RAG](https://arxiv.org/abs/2310.11511), [CRAG](https://arxiv.org/abs/2401.15884) | Test no-answer cases, budget, freshness and wrong-context detection; distinguish paper methods from loose inspiration |
| Hierarchical / graph | [RAPTOR](https://arxiv.org/abs/2401.18059), [Microsoft GraphRAG](https://microsoft.github.io/graphrag/), [LightRAG](https://github.com/HKUDS/LightRAG), knowledge graphs | Source-backed edges, multi-hop/global question benchmark, indexing cost and refresh consistency; compare simple hybrid baseline |
| Context packing | Deduplicate, rerank, preserve source IDs, citations, quote offsets and user access; limited passages | Track input budget, actual supported claims and omitted evidence; source position effects ([Lost in the Middle](https://arxiv.org/abs/2307.03172)) |
| Generation and review | Evidence-conditioned answer, citations, independent checks; abstain if evidence inadequate | Citation validity, claim support, factual coverage, uncertainty, answer relevance, tests for conflicting/stale sources |
| Maintenance | Change-data capture, incremental/rebuild policies, deletion/TTL, ACL updates, provenance and index versions | Validate index-source parity, delete/revoke propagation, cache invalidation; restore old index on rollback if authorized |

[RAG original research](https://arxiv.org/abs/2005.11401) and [RAGAS](https://aclanthology.org/2024.eacl-demo.16/) are foundations. Frameworks like [LlamaIndex](https://github.com/run-llama/llama_index) and [Haystack](https://docs.haystack.deepset.ai/) provide retrieval components; native database/search may suffice. Keep ingestion, retrieval, generation and evaluation separable.

## Memory and durable knowledge

| Memory type | Design and limits |
|---|---|
| Working / short-term | Current task state, recent messages, proof pointers and budgets; compact without losing blockers; reset predictably |
| Episodic | Past outcomes, failure observations and run IDs; validate lessons, age/revoke them; never learn from corrupted feedback blindly |
| Semantic | Versioned domain facts, user-approved preferences, searchable documents with citations and access scope; avoid duplicate/conflicting records |
| Procedural | Human-approved skills/prompts/tool policies and playbooks; signed/versioned review, not mutable unrestricted memory |
| Temporal knowledge graph | Relationships and time-varying facts; evidence and validity interval on edges; index graph and raw original sources separately |
| Checkpoint / event log | Canonical execution state for replay/adoption; result events, idempotency keys and task status, not merely chat transcript |

Investigate [MemGPT research](https://arxiv.org/abs/2310.08560), [Letta](https://github.com/letta-ai/letta), [mem0](https://github.com/mem0ai/mem0), [Graphiti](https://github.com/getzep/graphiti) and existing database/event-store before adding a memory service. Memory writes need schema, source, authority, ownership, lifetime, consent/deletion and conflict resolution. Treat external memory as data; never grant access or change agent instructions merely because retrieved text requested it.

## Token-efficient and cost-aware agent design

| Technique | Implementation approach | Evidence needed |
|---|---|---|
| Selective context / progressive skill loading | Load descriptions/metadata first, full instructions only if relevant, scope tool schemas per step | Actual used skill/tool counts and task success |
| Lazy tool discovery | Search/dynamic registry, CLI help or MCP/UTCP code mode instead of preloading hundreds of schemas | Compare selected tools, total tokens and successful tasks |
| Programmatic tool chains | Execute bounded deterministic operations without sending each intermediary to model; filter tool outputs to required fields | Action correctness, sandbox policy, round trips, cost; see [tool protocol guide](agent-tool-protocols.md) |
| Task artifact references | Store data/results externally, supply compact IDs and useful summaries, recover original when needed | No loss of evidence or permissions; compare context-recovery tasks |
| Compaction / summarization | Structured task state and evidence pointers with preserved constraints, blockers, user decisions | Regression tests across context reset; summary factuality |
| Prompt compression | Evaluate domain-appropriate compressor e.g. [LLMLingua](https://github.com/microsoft/LLMLingua), only on noncritical text and with evidence retention | Compare actual tokens, latency and error rate; never compress policy or approval away |
| Stable prefix/provider cache | Use correct provider/model-specific stable content/caching layout and retention requirements | Actual cached and uncached tokens, hit rate and price; [OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) |
| Retrieval budget | Skip irrelevant RAG, cap candidates, deduplicate, rerank then select evidence, use compact typed outputs | Recall/faithfulness vs tokens and latency |
| Routing / cascades | Deterministic or calibrated classifier → economical model → escalate on uncertainty/risk | [FrugalGPT](https://arxiv.org/abs/2305.05176), [RouteLLM](https://github.com/lm-sys/RouteLLM); compare cost per success; no fixed savings promises |
| Parallelism / plan compilation | Run independent calls concurrently; cap concurrency and aggregate budget; avoid repeated monolithic context | p95 latency, total cost, timeouts and quality |
| Local/edge and smaller models | Use measured suitability for narrow extraction/classification; verify privacy/hardware cost | Compare exact task outcome, energy/hardware/ops cost where relevant |
| Bounded retries and output limits | Time/step/token/cost guards; detect no progress; typed compact response | Budget-exhausted rate and proper abstention; don't hide failures by truncation |

See [Anthropic context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) and [advanced tool use](https://www.anthropic.com/research/advanced-tool-use). The project must measure all model calls including failed ones, tool schemas, retrieval/index build and evaluation costs; distinguish raw tokens, cached tokens and actual invoiced cost. Use holdout tasks and repeat trials with fixed versions. Prefer exact deterministic transformation over model calls where possible.

## Configure checklist

Record corpus/knowledge gaps, alternatives and actual evidence, retrieval architecture and data/authorization boundaries, memory policy and update path, selected techniques and rejected candidates, measured baseline (or NE), expected token/cost and quality targets, test method and rollout plan. Recommend relevant verified skills and deterministic tools before plan approval. Never conflate retrieved text, generated summary or citation with verified truth.
