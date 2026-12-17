"""Five-way answer benchmark. Dry-run by default; model calls require explicit opt-in."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
from urllib import error, request
from urllib.parse import urlsplit

from gcr_llm_contexts import ROOT, VARIANTS, build_inputs
from gcr_qmd_project import QMDProject
from gcr_codex import generate_codex

SYSTEM = ("Answer the question using the supplied GAICA Markdown evidence. "
          "Cite relevant source paths, distinguish claims from verification, "
          "and explicitly state insufficient evidence. Do not execute actions.")


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def generate(endpoint, model, item, *, key=None, max_tokens=384, timeout=120):
    url = urlsplit(endpoint)
    if not url.hostname or url.username or url.password or (url.scheme != "https" and
            not (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1"))):
        raise ValueError("Use HTTPS or a local HTTP model endpoint without embedded credentials")
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": item["context"] + "\n\nQUESTION:\n" + item["question"]}]
    payload = json.dumps({"model": model, "messages": messages, "temperature": 0,
                          "max_tokens": max_tokens}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = request.Request(endpoint, data=payload, headers=headers, method="POST")
    start = time.perf_counter()
    with request.build_opener(NoRedirect()).open(req, timeout=timeout) as response:
        data = json.loads(response.read(4 * 1024 * 1024))
    answer = data["choices"][0]["message"]["content"]
    if not isinstance(answer, str):
        raise ValueError("Model did not return a textual answer")
    usage = data.get("usage") or {}
    tokens_in = usage.get("prompt_tokens")
    tokens_out = usage.get("completion_tokens")
    if type(tokens_in) is not int or tokens_in < 0:
        tokens_in = None
    if type(tokens_out) is not int or tokens_out < 0:
        tokens_out = None
    terms = item["terms"]
    matches = [term for term in terms if term.casefold() in answer.casefold()]
    return {"answer": answer, "reported_model": data.get("model"), "input_tokens": tokens_in,
            "output_tokens": tokens_out, "provider_usage": usage,
            "generation_ms": round((time.perf_counter() - start) * 1000, 3),
            "rubric_terms_found": matches, "rubric_terms_total": len(terms)}


def summarize(records):
    summary = {}
    for variant in VARIANTS:
        rows = [r for r in records if r["variant"] == variant]
        successes = [r for r in rows if r.get("generation_status") == "success"]
        measured = [r for r in successes if r["input_tokens"] is not None and r["output_tokens"] is not None]
        selected = [r for r in rows if r["status"] == "ready"]
        summary[variant] = {"cases": len(rows), "ready": len(selected), "generated": len(successes),
                            "with_reported_token_usage": len(measured),
                            "mean_context_bytes": sum(r["context_bytes"] for r in selected) / len(selected) if selected else None,
                            "mean_input_tokens": sum(r["input_tokens"] for r in measured) / len(measured) if measured else None,
                            "mean_output_tokens": sum(r["output_tokens"] for r in measured) / len(measured) if measured else None,
                            "mean_total_latency_ms": sum(r["retrieval_ms"] + r["generation_ms"] for r in successes) / len(successes) if successes else None,
                            "rubric_term_coverage": (sum(len(r["rubric_terms_found"]) for r in successes) /
                                sum(r["rubric_terms_total"] for r in successes))
                                if sum(r["rubric_terms_total"] for r in successes) else None}
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--skills-root", type=Path, default=Path(".claude/skills"))
    parser.add_argument("--cases", type=Path, default=Path(__file__).with_name("gcr-llm-cases.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--qmd", action="store_true", help="Use already-indexed managed QMD")
    parser.add_argument("--execute", action="store_true", help="Send GAICA Markdown contexts to the explicitly selected model backend")
    parser.add_argument("--backend", choices=("http", "codex"), default="http")
    parser.add_argument("--endpoint", help="Full OpenAI-compatible chat completions URL")
    parser.add_argument("--model")
    parser.add_argument("--api-key-env", default="GAICA_EVAL_API_KEY")
    parser.add_argument("--max-output-tokens", type=int, default=384)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--budget", type=int, default=2500)
    parser.add_argument("--export-contexts", action="store_true", help="Include full source contexts in local JSON output")
    args = parser.parse_args()
    if args.execute and (not args.model or (args.backend == "http" and not args.endpoint)):
        parser.error("--execute requires --model and, for HTTP, --endpoint")
    if args.backend == "codex" and args.endpoint:
        parser.error("Codex uses its CLI authentication, not an HTTP endpoint")
    if not 1 <= args.limit <= 100 or args.budget < 0 or args.max_output_tokens <= 0:
        parser.error("Invalid benchmark limits")
    if args.qmd and not QMDProject(args.root).enabled:
        parser.error("QMD requires an opt-in reindex first")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    semantic = QMDProject(args.root) if args.qmd else None
    records = []
    for item in build_inputs(args.root, cases, semantic=semantic,
                             direct_semantic=semantic.direct_query if semantic else None, limit=args.limit,
                             budget=args.budget, skills_root=args.skills_root):
        row = {k: v for k, v in item.items() if k != "context" or args.export_contexts}
        row["context_sha256"] = hashlib.sha256(item["context"].encode()).hexdigest()
        row["generation_status"] = "not_requested"
        if args.execute and item["status"] == "ready":
            try:
                if args.backend == "codex":
                    row.update(generate_codex(args.model, item, system=SYSTEM))
                else:
                    row.update(generate(args.endpoint, args.model, item,
                                        key=os.environ.get(args.api_key_env), max_tokens=args.max_output_tokens))
                row["generation_status"] = "success"
            except (OSError, ValueError, KeyError, IndexError, error.HTTPError) as exc:
                row["generation_status"] = "failed"
                row["generation_error"] = type(exc).__name__
                if isinstance(exc, error.HTTPError):
                    row["http_status"] = exc.code
        records.append(row)
    report = {"executed": args.execute, "backend": args.backend,
              "requested_model": args.model, "system_prompt": SYSTEM,
              "max_output_tokens": args.max_output_tokens if args.backend == "http" else None,
              "temperature": 0 if args.backend == "http" else None,
              "backend_note": ("Codex CLI usage includes agent overhead; output token limit and temperature "
                               "are not controlled by this CLI transport." if args.backend == "codex" else None),
              "optional_budget_bytes": args.budget, "sections_limit": args.limit,
              "quality_note": "Rubric term matches are a lexical proxy, not proof of factual correctness; review answers against evidence.",
              "summary": summarize(records), "records": records}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
