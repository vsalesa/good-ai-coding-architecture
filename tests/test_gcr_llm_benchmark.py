"""The all-Markdown baseline must be unfiltered and comparable."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from gcr_llm_contexts import build_inputs
from benchmark_gcr_llm import generate, summarize
from gcr_codex import generate_codex, parse_events
from unittest.mock import patch


class LLMContextTests(unittest.TestCase):
    def test_five_variants_keep_mandatory_rules_and_unfiltered_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            refs = root / ".claude/engineering/references"
            refs.mkdir(parents=True)
            (refs / "one.md").write_text("# Evidence\ncanonical fact\n", encoding="utf-8")
            (refs / "two.md").write_text("# Other\nunrelated reference\n", encoding="utf-8")
            (refs.parent / "routes.json").write_text(json.dumps({
                "schema_version": 1, "flows": {"audit": ["mandatory"]},
                "always_for_code": [], "domain_flows": {}, "triggers": {}
            }), encoding="utf-8")
            for name, body in (("mandatory", "Mandatory approval rule"), ("extra", "Unselected skill")):
                path = root / ".claude/skills" / name
                path.mkdir(parents=True)
                (path / "SKILL.md").write_text(body, encoding="utf-8")
            cases = [{"id": "test", "question": "What is canonical fact?", "flow": "audit", "terms": ["fact"]}]
            semantic = lambda query, limit: [{"file": "qmd://gaica-references/one.md"}]
            calls = []
            def direct(query, limit):
                calls.append("full")
                return semantic(query, limit)
            results = list(build_inputs(root, cases, semantic=semantic, direct_semantic=direct))
            self.assertEqual(calls, ["full"])
            self.assertEqual([x["variant"] for x in results],
                             ["all-markdown", "fts5-bm25", "qmd-direct", "gcr-lexical", "gcr-hybrid"])
            full = results[0]["context"]
            self.assertIn("Unselected skill", full)
            self.assertIn("unrelated reference", full)
            for item in results:
                self.assertEqual(item["status"], "ready")
                self.assertIn("Mandatory approval rule", item["context"])
                self.assertEqual(item["question"], cases[0]["question"])
            for item in results[1:]:
                self.assertNotIn("Unselected skill", item["context"])
            self.assertIn("canonical fact", results[2]["context"])

    def test_unavailable_semantic_variants_not_mislabeled(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            refs = root / ".claude/engineering/references"
            refs.mkdir(parents=True)
            (refs / "one.md").write_text("# Evidence\ncanonical fact\n", encoding="utf-8")
            (refs.parent / "routes.json").write_text(json.dumps({
                "schema_version": 1, "flows": {"audit": []},
                "always_for_code": [], "domain_flows": {}, "triggers": {}
            }), encoding="utf-8")
            (root / ".claude/skills").mkdir(parents=True)
            cases = [{"id": "test", "question": "What is canonical fact?", "flow": "audit", "terms": []}]
            results = {x["variant"]: x for x in build_inputs(root, cases)}
            self.assertEqual(results["qmd-direct"]["status"], "unavailable")
            self.assertEqual(results["gcr-hybrid"]["status"], "unavailable")
            self.assertEqual(results["gcr-lexical"]["status"], "ready")


    def test_codex_usage_and_no_tool_calls(self):
        item = {"context": "Canonical evidence.", "question": "Approval?", "terms": ["approval"]}
        events = [
            {"type": "thread.started", "thread_id": "test"},
            {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Human approval."}},
            {"type": "turn.completed", "usage": {"input_tokens": 19, "cached_input_tokens": 4,
                                               "output_tokens": 3}},
        ]
        output = "\n".join(map(json.dumps, events))
        with patch("gcr_codex.subprocess.run") as run:
            run.return_value.stdout = output
            result = generate_codex("same-model", item, system="Answer using evidence.")
            args = run.call_args.args[0]
            self.assertIn("same-model", args)
            self.assertIn("read-only", args)
            self.assertIn("--ephemeral", args)
            self.assertIn("Canonical evidence.", run.call_args.kwargs["input"])
            self.assertEqual(result["input_tokens"], 19)
            self.assertEqual(result["provider_usage"]["cached_input_tokens"], 4)
            self.assertEqual(result["rubric_terms_found"], ["approval"])
        events.insert(2, {"type": "item.started", "item": {"type": "command_execution"}})
        with self.assertRaises(ValueError):
            parse_events("\n".join(map(json.dumps, events)))
        with self.assertRaises(ValueError):
            parse_events(json.dumps({"type": "turn.failed"}))

    def test_explicit_model_request_and_provider_reported_usage(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                payload = json.dumps({"model": "same-model", "choices": [{"message": {
                    "content": "Human approval."}}], "usage": {"prompt_tokens": 19,
                    "completion_tokens": 3}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            def log_message(self, *args):
                pass
        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        item = {"context": "Canonical evidence.", "question": "Approval?", "terms": ["approval"],
                "variant": "all-markdown", "status": "ready", "context_bytes": 19, "retrieval_ms": 1}
        result = generate(f"http://127.0.0.1:{server.server_port}/v1/chat/completions", "same-model", item)
        self.assertEqual(requests[0]["model"], "same-model")
        self.assertIn("Canonical evidence.", requests[0]["messages"][1]["content"])
        self.assertEqual(result["input_tokens"], 19)
        self.assertEqual(result["output_tokens"], 3)
        self.assertEqual(result["rubric_terms_found"], ["approval"])
        aggregated = summarize([{**item, **result, "generation_status": "success"}])
        self.assertEqual(aggregated["all-markdown"]["mean_input_tokens"], 19)
        self.assertIsNone(aggregated["gcr-hybrid"]["mean_input_tokens"])


if __name__ == "__main__":
    unittest.main()
