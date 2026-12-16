"""Verify independent signed quantitative evidence against operator-owned expectations.

The caller, executable, trust anchor and expected contract belong to a trusted
verification boundary, not the agent's mutable workspace. No signer is provided.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from verification_quality import evaluate, unique_object

MAX_JSON_BYTES = 2 * 1024 * 1024
HEX = re.compile(r"[0-9a-f]{64}\Z")
ED25519_SPKI_PREFIX = bytes.fromhex("302a300506032b6570032100")
CONTEXT_FIELDS = ("task", "bundle_sha256", "inventory_sha256", "runner", "challenge")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def fields(obj, names, label):
    require(isinstance(obj, dict) and set(obj) == set(names), "Invalid " + label + " fields")


def identity(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 256


def reject_constant(value):
    raise ValueError("Invalid JSON numeric constant: " + value)


def load_json(data):
    require(isinstance(data, bytes) and 0 < len(data) <= MAX_JSON_BYTES, "Invalid JSON size")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def validate_context(context):
    fields(context, CONTEXT_FIELDS, "attestation context")
    require(identity(context["task"]) and identity(context["runner"]), "Invalid task or runner identity")
    for field in ("bundle_sha256", "inventory_sha256", "challenge"):
        require(fingerprint(context[field]), "Invalid context fingerprint: " + field)


def validate_expectation(expected):
    fields(expected, ("schema_version", "context", "public_key_sha256", "checks"), "expected contract")
    require(type(expected["schema_version"]) is int and expected["schema_version"] == 1,
            "Unsupported expected contract version")
    validate_context(expected["context"])
    require(fingerprint(expected["public_key_sha256"]), "Invalid trusted key fingerprint")
    require(isinstance(expected["checks"], dict) and expected["checks"], "Expected checks required")
    for key, check in expected["checks"].items():
        require(identity(key), "Invalid check ID")
        fields(check, ("command_sha256", "collector_sha256", "criteria"), "expected check")
        for field in ("command_sha256", "collector_sha256"):
            require(fingerprint(check[field]), "Invalid expected " + field)
        criteria = check["criteria"]
        require(isinstance(criteria, list) and criteria and all(isinstance(r, dict) for r in criteria),
                "Invalid expected criteria")
        evaluate(criteria, {r.get("id"): 0 for r in criteria if isinstance(r.get("id"), str)})


def verify_signature(payload, signature, public_key, openssl):
    """Use a trusted OpenSSL 3 executable; constrain the wire format to Ed25519."""
    require(isinstance(signature, bytes) and len(signature) == 64, "Invalid Ed25519 signature length")
    require(isinstance(public_key, bytes) and len(public_key) == 44
            and public_key.startswith(ED25519_SPKI_PREFIX), "Expected Ed25519 DER public key")
    executable = Path(openssl)
    require(executable.is_absolute() and executable.is_file(), "Trusted absolute OpenSSL path required")
    # Verify a private snapshot of the exact bytes that will be parsed, not the
    # mutable paths supplied by a caller. The verifier host must itself be trusted.
    with tempfile.TemporaryDirectory(prefix="gaica-attestation-") as directory:
        root = Path(directory)
        for name, value in (("payload", payload), ("signature", signature), ("key.der", public_key)):
            (root / name).write_bytes(value)
        result = subprocess.run(
            [str(executable), "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
             "-inkey", str(root / "key.der"), "-rawin", "-in", str(root / "payload"),
             "-sigfile", str(root / "signature")],
            cwd=root, shell=False, capture_output=True, timeout=30, check=False,
        )
        require(result.returncode == 0, "Invalid independent evidence signature")


def validate_payload(payload, expected):
    fields(payload, ("schema_version", "context", "checks"), "signed evidence")
    require(type(payload["schema_version"]) is int and payload["schema_version"] == 1,
            "Unsupported signed evidence version")
    validate_context(payload["context"])
    require(payload["context"] == expected["context"], "Independent evidence context mismatch")
    rows = payload["checks"]
    require(isinstance(rows, list) and rows, "Signed checks required")
    seen = set()
    for row in rows:
        fields(row, ("id", "command_sha256", "collector_sha256", "exit_code", "metrics"), "signed check")
        key = row["id"]
        require(identity(key) and key in expected["checks"] and key not in seen,
                "Unexpected or duplicate signed check")
        seen.add(key)
        contract = expected["checks"][key]
        for field in ("command_sha256", "collector_sha256"):
            require(row[field] == contract[field], "Signed check provenance mismatch: " + key)
        require(type(row["exit_code"]) is int and row["exit_code"] == 0, "Signed check failed: " + key)
        require(all(evaluate(contract["criteria"], row["metrics"]).values()),
                "Independent metric acceptance failed: " + key)
    require(seen == set(expected["checks"]), "Independent evidence does not cover all expected checks")


def verify(payload, signature, public_key, expected, openssl):
    """Authenticate and evaluate evidence; the independent caller supplies trust."""
    validate_expectation(expected)
    require(isinstance(payload, bytes) and 0 < len(payload) <= MAX_JSON_BYTES, "Invalid evidence size")
    require(isinstance(public_key, bytes) and sha256(public_key) == expected["public_key_sha256"],
            "Untrusted public key")
    verify_signature(payload, signature, public_key, openssl)
    validate_payload(load_json(payload), expected)
    return {"status": "verified", "evidence_sha256": sha256(payload),
            "public_key_sha256": expected["public_key_sha256"],
            "context": expected["context"], "checks": sorted(expected["checks"])}


def bounded_read(path, limit):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, "Evidence input exceeds size limit")
    return data


def main():
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", required=True, type=Path,
                        help="Operator-owned expected contract; never derive trust from the evidence")
    parser.add_argument("--payload", required=True, type=Path)
    parser.add_argument("--signature", required=True, type=Path)
    parser.add_argument("--public-key", required=True, type=Path, help="Ed25519 DER SubjectPublicKeyInfo")
    parser.add_argument("--openssl", required=True, type=Path, help="Trusted absolute OpenSSL 3 path")
    args = parser.parse_args()
    try:
        result = verify(bounded_read(args.payload, MAX_JSON_BYTES), bounded_read(args.signature, 64),
                        bounded_read(args.public_key, 44),
                        load_json(bounded_read(args.expected, MAX_JSON_BYTES)), args.openssl)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
