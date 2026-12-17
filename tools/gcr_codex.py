"""Codex CLI transport for the explicit, evidence-only GCR answer benchmark."""
import json
import subprocess
import tempfile
import time


def parse_events(output):
    answer, usage = None, None
    for line in output.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        kind = event["type"]
        if kind in {"error", "turn.failed"}:
            raise ValueError("Codex turn failed")
        if kind.startswith("item."):
            item = event["item"]
            if item["type"] not in {"reasoning", "agent_message"}:
                raise ValueError("Codex used a tool or unsupported item; benchmark invalid")
            if kind == "item.completed" and item["type"] == "agent_message":
                answer = item["text"]
        elif kind == "turn.completed":
            if usage is not None:
                raise ValueError("Multiple Codex turns")
            usage = event.get("usage")
    if not isinstance(answer, str) or not answer.strip() or not isinstance(usage, dict):
        raise ValueError("Missing complete Codex answer or usage")
    for key in ("input_tokens", "output_tokens"):
        if type(usage.get(key)) is not int or usage[key] < 0:
            raise ValueError("Missing valid Codex token usage")
    return answer, usage


def generate_codex(model, item, *, system, timeout=300):
    prompt = (system + "\nDo not use tools, search, read local files or execute commands. "
              "Use only the supplied evidence; keep the answer concise.\n\n"
              + item["context"] + "\n\nQUESTION:\n" + item["question"])
    start = time.perf_counter()
    # Do not expose the repository as a workspace or load user agent config.
    # A fresh ephemeral turn and fixed model are used for each variant.
    with tempfile.TemporaryDirectory(prefix="gaica-eval-") as directory:
        try:
            result = subprocess.run(
                ["codex", "exec", "--json", "--ephemeral", "--ignore-user-config",
                 "--skip-git-repo-check", "--sandbox", "read-only", "--cd", directory,
                 "-c", 'approval_policy="never"', "--model", model, "-"],
                cwd=directory, input=prompt, text=True, encoding="utf-8",
                capture_output=True, timeout=timeout, check=True)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise ValueError("Codex CLI failed or timed out") from exc
    answer, usage = parse_events(result.stdout)
    return {"answer": answer, "reported_model": None,
            "input_tokens": usage["input_tokens"], "output_tokens": usage["output_tokens"],
            "provider_usage": usage,
            "generation_ms": round((time.perf_counter() - start) * 1000, 3),
            "rubric_terms_found": [term for term in item["terms"] if term.casefold() in answer.casefold()],
            "rubric_terms_total": len(item["terms"])}
