---
name: agent-knowledge-context
description: Design and audit RAG, knowledge graphs, memory, context engineering, token efficiency, caching, retrieval and model routing for AI agents.
---

# Ground knowledge and bound context

Read [knowledge, retrieval and context research](../../engineering/references/agent-knowledge-context.md). Determine real corpus, access controls, updates, source quality, knowledge tasks and context/cost limits. Evaluate exact search, lexical FTS/BM25, dense retrieval and hybrid baselines before complex graph, adaptive or advanced retrieval. Investigate document conversion, chunking, indexes, rerankers, query rewriting, retrieval correction and temporal knowledge where relevant.

Keep source-of-truth data, index, retrieval, generation and memory separate. Attach provenance and version, ACL-aware filtering, freshness/deletion and conflict handling; evaluate retrieval quality and claim support separately. A summary or generated hypothesis is not evidence. Memory should be scoped, versioned and reviewable; do not promote untrusted content into system instructions. Never store secrets or raw private reasoning in memory or traces.

Use deterministic parsers, search queries, indexing, schema validators and token counters; benchmark routing, prompt caching, lazy skill/tool discovery, context compaction, output compression, selective retrieval, programmatic tools and model cascades. Use budget guards per run/step; measure cache hits, all model/tool/eval tokens, cost per success and p95 latency. Don't compress critical evidence or blindly adopt cost claims. Compare quality at the same dataset and task difficulty.

Recommend relevant specialist skills/tools from verified sources and ask for approval. Record chosen/rejected approaches, memory/retrieval diagram, baseline/target metrics and failure cases in the visual plan before implementing.
