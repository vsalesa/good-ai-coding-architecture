import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
from gcr_context import assemble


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


if __name__ == "__main__":
    unittest.main()
