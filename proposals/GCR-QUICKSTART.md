# GCR Lite — quickstart

GCR is part of GAICA main since PR #22 (23c809f5de2c55dea7455f9587281c09f58ff4ef). See the [interactive usage guide](../docs/architecture/gcr/index.html) and [PR evidence](https://github.com/vsalesa/good-ai-coding-architecture/pull/22).

## Install and index

With Python 3.10+ and SQLite FTS5, install GAICA in a new project (run the following from the GAICA checkout). Review the dry-run first:

```bash
python3 install.py --target /path/to/project --harness codex --dry-run
python3 install.py --target /path/to/project --harness codex
```

The installer builds `.hms-state/gcr/index.sqlite` automatically. Existing installations with conflicting files need a reviewed manual merge; the installer does not overwrite existing policy or instructions. QMD 2.9.0 is a verified optional backend; install its CLI through the reviewed package registry, then opt in when installing GAICA or reindexing.

## Use from your project root

For the Codex profile:

```bash
python3 .claude/engineering/gcr.py --root . --skills-root .agents/skills context --flow audit --query "How should I audit architecture?"
python3 .claude/engineering/gcr.py --root . reindex
```

For Claude use `.claude/skills`; for OpenCode use `.opencode/skills`; other profiles use their installed skill directory. For writes add `--write`, and repeat `--domain` for relevant domains, as classified against `routes.json` and active workflow state. Do not copy the audit flow into unrelated tasks. The installed instructions tell the harness to call GCR before loading optional references. Native hooks provide an advisory reminder when enabled.

## Optional semantic retrieval

```bash
python3 .claude/engineering/gcr.py --root . reindex --enable-qmd
```

This creates an isolated project QMD index, updates documents and generates embeddings. The first run can download models. After enabling it, a normal reindex refreshes both backends. Verified exact matches short-circuit; otherwise BM25 and QMD vector search (`vsearch`) feed reciprocal-rank fusion (RRF). If QMD is missing, stale or fails, lexical retrieval remains available. A separately managed collection can be specified by `--qmd-collection COLLECTION`; canonical paths are still verified.

## Read the JSON

- `required`: complete mandatory skills, not bounded by the optional budget.
- `optional`: canonical reference passages and provenance (path/hash).
- `ledger`: inclusion/omission reasons.
- `retrieval_source`, `retrieval_status`, `index_status`: how retrieval ran and whether fallback occurred.

If GCR fails, load mandatory skills and relevant references directly. Retrieval never grants authorization. The controller and independent validation still apply.

## Evidence and limits

Real QMD CI indexed 74 sections; five canonical candidates were returned and 10 semantic calls completed without a fallback error. In 13 curated cases, BM25 hit@5 was 13/13 versus 11/13 for the hybrid cascade; MRR was 0.763 versus 0.808. Expected optional evidence reached context in 11/13 versus 9/13. QMD remains opt-in: no universal quality improvement is established.

The five-way LLM benchmark in `tools/benchmark_gcr_llm.py` is separate. Its dry-run compared 47 runtime Markdown files with the lexical selection (199,165 vs 23,930 mean UTF-8 bytes, approximately 88% reduction, not measured LLM tokens). Actual answer quality and token savings remain unmeasured.

```bash
python3 tools/benchmark_gcr_llm.py --output /tmp/gcr-dry-run.json
python3 tools/benchmark_gcr_llm.py --qmd --backend codex --execute --model MODEL --output /tmp/gcr-llm.json
```

Run the benchmark from the indexed GAICA checkout and substitute a model available to your Codex CLI. The explicit execute option sends runtime Markdown to the chosen LLM; review the corpus and provider policy first. The Codex backend needs a working, authenticated local CLI. It includes agent overhead and does not enforce temperature or an output token cap. No actual model execution was confirmed in release CI.

## Local retrieval evidence

Run `python3 .claude/engineering/gcr.py --root . stats`. `not_observed` means this installation has no recorded context results; it is not evidence that an agent never used another retrieval path. Each successful `context` command records engine, fallback status, index freshness, mandatory/selected/omitted counts and runtime, without storing the query, file contents or full context. The separate project-local `.hms-state/gcr/usage.sqlite` retains up to 1000 results across reindexing. A failed receipt write is reported as unavailable without dropping mandatory context. This measures CLI activity, not model consumption or token savings.
