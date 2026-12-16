"""Exercise trusted acceptance contract export, including fail-closed cases."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
from acceptance_contract import build_template, POLICY_PATH
from design_contract import CHECK_CATEGORIES
from evidence_attestation import sha256
from workflow_catalog import digest


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


class AcceptanceContractTests(unittest.TestCase):
    def setUp(self):
        self.rules = [{"id": "violations", "operator": "max", "threshold": 0}]
        self.policy = {"commands": [{"id": "collector", "argv": ["./collector"],
                                     "capture_metrics": True}]}
        self.bundle = {"task": "reviewed-task", "governance": {},
                       "plan": {"changes": [{"check_ids": ["collector"]}],
                                "design_contract": {
                                    "verification_checks": {k: ["collector"] for k in CHECK_CATEGORIES},
                                    "metric_criteria": {k: {"collector": deepcopy(self.rules)} for k in CHECK_CATEGORIES},
                                    "collector_provenance": {"collector": {"path": "collector", "sha256": "1"*64}},
                                }}}
        self.inventory = {"app.py": "0:" + "2"*64}
        self.review = {"task": "reviewed-task", "runner": "protected-ci",
                       "public_key_sha256": "3"*64}
        self.pin()

    def pin(self):
        self.bundle["governance"][POLICY_PATH] = sha256(encode(self.policy))
        self.review["bundle_sha256"] = sha256(encode(self.bundle))
        self.review["inventory_sha256"] = digest(self.inventory)

    def export(self):
        return build_template(self.review, encode(self.bundle), encode(self.policy), encode(self.inventory))

    def test_derivation(self):
        result = self.export()
        self.assertNotIn("challenge", result["context"])
        self.assertEqual(result["context"]["bundle_sha256"], self.review["bundle_sha256"])
        self.assertEqual(result["checks"], {"collector": {
            "command_sha256": digest(self.policy["commands"][0]),
            "collector_sha256": "1"*64, "criteria": self.rules}})

    def test_mutated_artifacts(self):
        for target in ("bundle", "policy", "inventory"):
            with self.subTest(target=target):
                original = deepcopy(getattr(self, target))
                getattr(self, target)["unexpected"] = "modified"
                with self.assertRaises(ValueError):
                    self.export()
                setattr(self, target, original)

    def test_review_task_mismatch(self):
        self.review["task"] = "other"
        with self.assertRaisesRegex(ValueError, "task mismatch"):
            self.export()

    def test_unmeasured_mapped_check_rejected(self):
        self.policy["commands"].append({"id": "other", "argv": ["./other"]})
        self.bundle["plan"]["changes"][0]["check_ids"].append("other")
        self.bundle["plan"]["design_contract"]["verification_checks"][CHECK_CATEGORIES[0]].append("other")
        self.pin()
        with self.assertRaisesRegex(ValueError, "Every mapped check"):
            self.export()

    def test_missing_provenance(self):
        del self.bundle["plan"]["design_contract"]["collector_provenance"]
        self.pin()
        with self.assertRaisesRegex(ValueError, "pinned collectors"):
            self.export()

    def test_inconsistent_criteria(self):
        self.bundle["plan"]["design_contract"]["metric_criteria"][CHECK_CATEGORIES[0]]["collector"][0]["threshold"] = 1
        self.pin()
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            self.export()

    def test_duplicate_policy_identity(self):
        self.policy["commands"].append(deepcopy(self.policy["commands"][0]))
        self.pin()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.export()


    def test_cli_with_trusted_snapshot(self):
        import subprocess
        import tempfile
        from trusted_snapshot import capture
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            snapshot = root / "artifact"
            snapshot.mkdir()
            (snapshot / "app.py").write_bytes(b"reviewed artifact")
            self.inventory = capture(snapshot)
            self.pin()
            for name in ("review", "bundle", "policy"):
                (root / (name + ".json")).write_bytes(encode(getattr(self, name)))
            command = [sys.executable,
                       str(Path(__file__).resolve().parents[1] / ".claude/engineering/acceptance_contract.py"),
                       "--review", str(root / "review.json"), "--bundle", str(root / "bundle.json"),
                       "--policy", str(root / "policy.json"), "--snapshot", str(snapshot)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), self.export())
            (snapshot / "extra").write_bytes(b"unreviewed")
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2, result.stderr)


if __name__ == "__main__":
    unittest.main()
