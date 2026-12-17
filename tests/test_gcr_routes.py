import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude" / "engineering"))
from gcr_routes import load_registry, resolve, read_required


class GCRRoutesTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry(ROOT / ".claude/engineering/routes.json")

    def test_all_write_flows_preserve_mandatory_routes(self):
        for flow, required in self.registry["flows"].items():
            with self.subTest(flow=flow):
                result = resolve(self.registry, flow=flow, write=True)
                ids = [item["skill"] for item in result]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(set(required + self.registry["always_for_code"]) <= set(ids))
                self.assertEqual(len(read_required(ROOT / ".claude/skills", result)), len(ids))

    def test_domain_and_trigger_additive(self):
        result = resolve(self.registry, flow="new", write=True,
                         domains=["frontend"], query="Interfaz responsive")
        ids = {item["skill"] for item in result}
        self.assertTrue(set(self.registry["domain_flows"]["frontend"]) <= ids)

    def test_invalid_flow_and_domain(self):
        for kwargs in ({"flow": None, "write": True},
                       {"flow": "invalid", "write": False},
                       {"flow": "audit", "write": False, "domains": ["invalid"]}):
            with self.assertRaises(ValueError):
                resolve(self.registry, **kwargs)

    def test_missing_skill_fails(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(FileNotFoundError):
                read_required(root, [{"skill": "missing", "reasons": []}])


if __name__ == "__main__":
    unittest.main()
