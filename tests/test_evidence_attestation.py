"""Independent cryptographic verification and negative acceptance cases."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ENGINE = Path(__file__).resolve().parents[1] / ".claude" / "engineering"
sys.path.insert(0, str(ENGINE))
from evidence_attestation import sha256, verify, validate_expectation


class AttestationTests(unittest.TestCase):
    def setUp(self):
        openssl = shutil.which("openssl")
        if not openssl:
            self.skipTest("OpenSSL 3 not available")
        self.openssl = str(Path(openssl).resolve())
        version = subprocess.check_output([self.openssl, "version"], text=True)
        if not version.startswith("OpenSSL 3."):
            self.skipTest("OpenSSL 3 required")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.private = self.root / "private.pem"
        self.public = self.root / "public.der"
        self.run_ssl("genpkey", "-algorithm", "ED25519", "-out", str(self.private))
        self.run_ssl("pkey", "-in", str(self.private), "-pubout", "-outform", "DER", "-out", str(self.public))
        self.key = self.public.read_bytes()
        self.context = {"task": "task-1", "bundle_sha256": "1" * 64, "inventory_sha256": "2" * 64,
                        "runner": "independent-ci", "challenge": "3" * 64}
        self.expected = {
            "schema_version": 1, "context": deepcopy(self.context), "public_key_sha256": sha256(self.key),
            "checks": {"collector": {"command_sha256": "4" * 64, "collector_sha256": "5" * 64,
                                      "criteria": [{"id": "violations", "operator": "max", "threshold": 0}]}},
        }
        self.payload = {
            "schema_version": 1, "context": deepcopy(self.context),
            "checks": [{"id": "collector", "command_sha256": "4" * 64, "collector_sha256": "5" * 64,
                        "exit_code": 0, "metrics": {"violations": 0}}],
        }

    def run_ssl(self, *args):
        subprocess.run([self.openssl, *args], check=True, capture_output=True, timeout=30)

    def signed(self, payload):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        path, signature = self.root / "payload.json", self.root / "signature.bin"
        path.write_bytes(data)
        self.run_ssl("pkeyutl", "-sign", "-inkey", str(self.private), "-rawin",
                     "-in", str(path), "-out", str(signature))
        return data, signature.read_bytes()

    def check(self, data, signature, expected=None, key=None):
        return verify(data, signature, self.key if key is None else key,
                      self.expected if expected is None else expected, self.openssl)

    def test_authentic_evidence(self):
        data, signature = self.signed(self.payload)
        result = self.check(data, signature)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["evidence_sha256"], sha256(data))

    def test_tampering_and_key_substitution(self):
        data, signature = self.signed(self.payload)
        with self.assertRaisesRegex(ValueError, "signature"):
            self.check(data + b" ", signature)
        with self.assertRaisesRegex(ValueError, "signature"):
            self.check(data, bytes(64))
        with self.assertRaisesRegex(ValueError, "Untrusted public key"):
            self.check(data, signature, key=self.key[:-1] + bytes([self.key[-1] ^ 1]))
        with self.assertRaises(ValueError):
            self.check(data, signature[:-1])

    def test_context_and_provenance(self):
        for field in ("task", "runner", "bundle_sha256", "inventory_sha256", "challenge"):
            with self.subTest(field=field):
                altered = deepcopy(self.payload)
                altered["context"][field] = "6" * 64
                data, signature = self.signed(altered)
                with self.assertRaisesRegex(ValueError, "context mismatch"):
                    self.check(data, signature)
        for field in ("command_sha256", "collector_sha256"):
            altered = deepcopy(self.payload)
            altered["checks"][0][field] = "6" * 64
            data, signature = self.signed(altered)
            with self.assertRaisesRegex(ValueError, "provenance mismatch"):
                self.check(data, signature)

    def test_valid_signature_does_not_override_acceptance(self):
        for change in ({"exit_code": 1}, {"exit_code": False}, {"metrics": {"violations": 1}},
                       {"metrics": {"violations": True}}, {"metrics": {"other": 0}}, {"id": "unknown"}):
            altered = deepcopy(self.payload)
            altered["checks"][0].update(change)
            data, signature = self.signed(altered)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check(data, signature)
        altered = deepcopy(self.payload)
        altered["checks"].append(deepcopy(altered["checks"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check(*self.signed(altered))
        expected = deepcopy(self.expected)
        expected["checks"]["other"] = deepcopy(expected["checks"]["collector"])
        with self.assertRaisesRegex(ValueError, "cover"):
            self.check(*self.signed(self.payload), expected=expected)

    def test_strict_json_and_expected_contract(self):
        data = json.dumps(self.payload).encode().replace(b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.check(*self.signed(data))
        expected = deepcopy(self.expected)
        expected["checks"]["collector"]["criteria"][0]["threshold"] = True
        with self.assertRaises(ValueError):
            validate_expectation(expected)

    def test_cli(self):
        self.signed(self.payload)
        expected_path = self.root / "expected.json"
        expected_path.write_text(json.dumps(self.expected), encoding="utf-8")
        command = [sys.executable, str(ENGINE / "evidence_attestation.py"),
                   "--expected", str(expected_path), "--payload", str(self.root / "payload.json"),
                   "--signature", str(self.root / "signature.bin"), "--public-key", str(self.public),
                   "--openssl", self.openssl]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "verified")
        (self.root / "signature.bin").write_bytes(bytes(64))
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
