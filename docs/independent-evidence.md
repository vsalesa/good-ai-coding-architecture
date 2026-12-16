# Independent verification evidence — v1

The external verifier is a domain-neutral acceptance component. It does not replace the local workflow completion gate and does not provide a signing service.

## Trust boundary

Run the verifier and its dependencies on a protected host or independently controlled CI job. The agent may supply the measurement payload and detached signature but must not be able to modify the verifier, expected contract, trusted OpenSSL binary, public key fingerprint, signing identity, approval records or the challenge lifecycle. The expected contract comes from an independently reviewed task, immutable final inventory and approved collector configuration, not from claims in the incoming payload.

The independent collector must measure the exact approved artifact, verify the approved command and collector identity, and sign only observed results. Merely signing an agent-generated receipt is not independent measurement. Do not copy a signing secret into a project checkout, agent process or agent-writable CI configuration.

## Protocol

The operator-owned expectation contains:

- `schema_version`: integer 1.
- `context`: task and runner identifiers, lowercase SHA-256 digests of the approved bundle and final inventory, and a fresh 32-byte random challenge encoded as 64 lowercase hex characters.
- `public_key_sha256`: SHA-256 digest of the 44-byte Ed25519 DER SubjectPublicKeyInfo.
- `checks`: exact required check IDs mapped to the approved command SHA-256, collector SHA-256 and quantitative criteria (each uses the existing metric evaluator's id, operator and threshold).

The incoming signed JSON payload contains the same schema version and exact context, and an array of checks, each with id, command_sha256, collector_sha256, exit_code and metrics. The signature is a detached 64-byte Ed25519 signature over the exact UTF-8 payload bytes. No custom cryptography or JSON reserialization before verification.

A valid signature is necessary but insufficient: every check must match the independent expectation, exit successfully, meet the numeric thresholds and appear exactly once. Unknown or missing checks, changed context, modified bytes, mismatched key fingerprints, duplicate JSON keys, malformed metrics and failed criteria block acceptance.

## Operator command

```bash
python .claude/engineering/evidence_attestation.py \
  --expected /trusted/task-expectation.json \
  --payload /incoming/evidence.json \
  --signature /incoming/evidence.sig \
  --public-key /trusted/runner-public.der \
  --openssl /usr/bin/openssl
```

OpenSSL 3 is required. Paths are illustrative; supply actual trusted paths on the verifier host. Exit 0 means signature and acceptance contract verified; exit 2 means blocked. The JSON result includes the evidence digest, public key digest, context and accepted check IDs. Save the outcome in independently controlled acceptance records.

## Replay, isolation and enforcement

Binding a challenge to the task and inventory prevents substitution across distinct challenges. Reusing the same still-valid expectation can accept the same signed evidence again; the verifier does not manage a durable one-time challenge store. The operator must issue unpredictable challenges, expire them, consume them atomically and protect the record against rollback. Signatures do not prove that the claimed measurements are accurate or that the runner actually isolated the collector. The independent runner, challenge lifecycle, secure key custody, dependency provenance and externally enforced mandatory release gate are remaining integration work. Existing local COMPLETE state must not be represented as independent acceptance. Do not enable unattended approval based solely on this initial verifier.

## Tests

`python -m unittest discover -s tests -p test_evidence_attestation.py -v` creates ephemeral keys and exercises real OpenSSL signatures. The suite skips on hosts without OpenSSL 3; Linux CI explicitly requires the supported provider. Production signing keys are never used in these tests.
