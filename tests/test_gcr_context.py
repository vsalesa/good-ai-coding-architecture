import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
from gcr_context import assemble
from gcr_index import sections


class ContextTests(unittest.TestCase):
    def test_context_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = ".claude/engineering/references/example.md"
            path = root / relative
            path.parent.mkdir(parents=True)
            body = "# Example\nCanonical content\n"
            path.write_bytes(body.encode())
            candidate = {"path": relative, "heading": "# Example", "body": body,
                         "sha256": hashlib.sha256(body.encode()).hexdigest()}
            required = [{"skill": "mandatory", "content": "full"}]
            result = assemble(root, required, [candidate, candidate,
                              {**candidate, "sha256": "stale"},
                              {**candidate, "body": "forged"}], 1000)
            self.assertEqual(result["required"], required)
            self.assertEqual(len(result["optional"]), 1)
            self.assertEqual([x["reason"] for x in result["ledger"]],
                             ["included", "duplicate", "stale_index", "invalid_reference"])
            result = assemble(root, required, [candidate], 0)
            self.assertEqual(result["required"], required)
            self.assertEqual(result["optional"], [])
            self.assertEqual(result["ledger"][0]["reason"], "optional_budget")


    def test_long_section_includes_canonical_passage_within_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = ".claude/engineering/references/example.md"
            path = root / relative
            path.parent.mkdir(parents=True)
            body = "# Example\n\n" + "A" * 200 + "\n\nRelevant canonical paragraph.\n"
            path.write_bytes(body.encode())
            candidate = {"path": relative, "heading": "# Example", "body": body,
                         "sha256": hashlib.sha256(body.encode()).hexdigest()}
            result = assemble(root, [], [candidate], 40)
            self.assertEqual(len(result["optional"]), 1)
            passage = result["optional"][0]
            self.assertEqual(passage["body"], "Relevant canonical paragraph.\n")
            self.assertEqual(passage["section_start_byte"], 213)
            self.assertEqual(passage["section_end_byte"], 243)
            self.assertEqual(passage["sha256"], candidate["sha256"])
            self.assertEqual(result["ledger"][0]["reason"], "included_partial")
            self.assertLessEqual(result["optional_estimated_tokens"], 40)



    def test_budget_reserves_space_for_other_ranked_candidates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            refs = root / ".claude/engineering/references"
            refs.mkdir(parents=True)
            bodies = ("# First\n\n" + "A" * 25 + "\n\n" + "B" * 30 + "\n",
                      "# Second\n\n" + "C" * 25 + "\n")
            candidates = []
            for name, heading, body in zip(("first", "second"), ("# First", "# Second"), bodies):
                path = refs / (name + ".md")
                path.write_bytes(body.encode())
                candidates.append({"path": path.relative_to(root).as_posix(), "heading": heading,
                                   "body": body, "sha256": hashlib.sha256(body.encode()).hexdigest()})
            result = assemble(root, [], candidates, 80)
            self.assertEqual([x["heading"] for x in result["optional"]], ["# First", "# Second"])
            self.assertLessEqual(result["optional_estimated_tokens"], 80)

    def test_no_truncated_fence_or_utf8_passage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = ".claude/engineering/references/example.md"
            path = root / relative
            path.parent.mkdir(parents=True)
            body = "# Example\n\n```python\n" + "A" * 100 + "\n\nprint('x')\n```\n\nInformación útil.\n"
            path.write_bytes(body.encode())
            candidate = {"path": relative, "heading": "# Example", "body": body,
                         "sha256": hashlib.sha256(body.encode()).hexdigest()}
            result = assemble(root, [], [candidate], 25)
            item = result["optional"][0]
            self.assertEqual(item["body"], "Información útil.\n")
            self.assertEqual(body.encode()[item["section_start_byte"]:item["section_end_byte"]], item["body"].encode())


    def test_partial_passage_prefers_match_to_query(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = ".claude/engineering/references/example.md"
            path = root / relative
            path.parent.mkdir(parents=True)
            body = "# Example\n\nGeneral introduction.\n\n" + "A" * 100 + "\n\nBM25 ranking uses term frequencies.\n"
            path.write_bytes(body.encode())
            candidate = {"path": relative, "heading": "# Example", "body": body,
                         "sha256": hashlib.sha256(body.encode()).hexdigest()}
            result = assemble(root, [], [candidate], 40, query="BM25 ranking")
            self.assertEqual(result["optional"][0]["body"], "BM25 ranking uses term frequencies.\n")

    def test_invalid_nonstring_body_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = ".claude/engineering/references/example.md"
            path = root / relative
            path.parent.mkdir(parents=True)
            body = "# Example\nCanonical content\n"
            path.write_bytes(body.encode())
            candidate = {"path": relative, "heading": "# Example", "body": None,
                         "sha256": hashlib.sha256(body.encode()).hexdigest()}
            result = assemble(root, [], [candidate], 1000)
            self.assertEqual(result["optional"], [])
            self.assertEqual(result["ledger"][0]["reason"], "invalid_reference")


    def test_markdown_heading_inside_fence_is_not_a_section(self):
        body = "# Example\n\n```python\n# a code comment\nprint('x')\n```\n\n## Second\ncontent\n"
        parts = list(sections(body))
        self.assertEqual([heading for heading, _ in parts], ["# Example", "## Second"])
        self.assertIn("# a code comment", parts[0][1])


if __name__ == "__main__":
    unittest.main()
