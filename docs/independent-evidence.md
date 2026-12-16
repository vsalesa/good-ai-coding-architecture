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

Binding a challenge to the task and inventory prevents substitution across distinct challenges. The standalone signature verifier can accept the same signed evidence again. For one-time acceptance, use the protected SQLite challenge ledger below. The operator must protect that database, clock and state against rollback. Signatures do not prove that the claimed measurements are accurate or that the runner actually isolated the collector. The independent runner, protected deployment of the challenge ledger, secure key custody, dependency provenance and externally enforced mandatory release gate remain integration work. Existing local COMPLETE state must not be represented as independent acceptance. Do not enable unattended approval based solely on this initial verifier.

## Derive expectations from reviewed GAICA artifacts

Use the deterministic adapter instead of manually copying metric criteria. In the trusted operator environment, independently review the exact sealed bundle, policy, final inventory snapshot and runner/key assignment. Save an operator-owned JSON review record containing `task`, `bundle_sha256` (hash of the exact bundle bytes), `inventory_sha256` (GAICA canonical inventory digest), `runner` and `public_key_sha256`. Never manufacture this review record automatically from an agent-controlled COMPLETE state.

```bash
python .claude/engineering/acceptance_contract.py \
  --review /trusted/review.json \
  --bundle /incoming/bundle.json \
  --policy /incoming/policy.json \
  --inventory /trusted/final-inventory.json > /trusted/expectation-template.json
```

The adapter checks the bundle hash and task against the protected review, the policy bytes against sealed governance, and the inventory digest against the reviewed snapshot. It derives command and collector hashes and thresholds from that bundle and policy. The initial adapter deliberately requires a quantitative frontend design contract with complete metric coverage and pinned provenance for every mapped check. Reused commands must have identical metric criteria across categories. Missing coverage, duplicate command IDs and mismatched artifacts block export. Other domain adapters remain future work.

The operator must obtain the inventory independently and approve the review record outside the agent's mutable workspace. This tool validates supplied snapshots, not the live filesystem or the identity of the human approver. It does not execute collectors, issue signatures or enforce a release gate. The resulting template is the input to challenge issuance below.

## Protected artifact snapshot capture

On an independently controlled host, materialize the reviewed final artifact as an ordinary, immutable directory containing exactly the inventoried regular files, preserving executable mode bits. Do not mount the agent's mutable checkout. Do not include secrets, Git metadata, governance files or build caches unless they are deliberately part of the reviewed inventory. The capture tool does not read Git configuration, ignore patterns or agent-controlled exclusion rules. It hashes every regular file and fails on symlinks, reparse points, hardlinks, special files, filesystem crossings, ambiguous portable names, or detected changes during capture. Limits are 100,000 directory entries, 1 GiB of file contents, and 64 directory levels. Empty directories are not represented in the existing GAICA file-inventory digest; use a different artifact contract if those or other metadata matter.

```bash
python .claude/engineering/trusted_snapshot.py --root /protected/artifact \
  --expected-sha256 REVIEWED_INVENTORY_SHA256 > /trusted/final-inventory.json
```

The digest is the same canonical JSON file-inventory digest used by the local workflow, but this capture has a closed-world scope. Materialize the exact reviewed artifact on a compatible platform: executable mode fingerprints can differ across OS/filesystems. An extra ignored file or a changed byte fails verification. The operator can also replace `--inventory /trusted/final-inventory.json` in the contract export command with `--snapshot /protected/artifact` to capture and compare directly against the protected review. Capture alone does not create approval; an independent reviewer must establish the expected digest.

The directory and its ancestors, runtime and host must be protected from concurrent untrusted writes. Metadata checks are defense in depth, not race-free confinement or proof that a process measured the captured bytes. Snapshot creation, OS-level execution isolation, dependency provenance, key custody and external release enforcement remain separate responsibilities.

## One-time acceptance ledger

The operator starts with a trusted expectation template that omits the challenge field. The issuer creates a cryptographically random challenge, records the expected contract digest, and sets a bounded expiry (one hour by default, maximum 24 hours).

```bash
python .claude/engineering/challenge_ledger.py issue \
  --template /trusted/expectation-template.json \
  --database /trusted/acceptance.sqlite \
  --ttl 3600 > /trusted/task-expectation.json
```

The independent runner receives the reviewed context and signs its own measurements. To accept the signed result once:

```bash
python .claude/engineering/challenge_ledger.py accept \
  --database /trusted/acceptance.sqlite \
  --expected /trusted/task-expectation.json \
  --payload /incoming/evidence.json \
  --signature /incoming/evidence.sig \
  --public-key /trusted/runner-public.der \
  --openssl /usr/bin/openssl
```

The ledger first verifies signature and thresholds, then atomically consumes the unexpired challenge in a SQLite write transaction. Changing the expected criteria after issuance, replaying an accepted challenge, or racing two acceptances cannot produce a second accepted result. A failed signature or metric does not consume the challenge. Status `accepted` is distinct from the stateless verifier's `verified`.

This is not a distributed consensus or tamper-resistant ledger. Deploy with restrictive permissions and independently managed durable storage, clock, backups and recovery; a compromised or rolled-back database can defeat replay protection. Do not mount it into an agent-writable workspace.

## Tests

`python -m unittest discover -s tests -p test_evidence_attestation.py -v` creates ephemeral keys and exercises real OpenSSL signatures. The suite skips on hosts without OpenSSL 3; Linux CI explicitly requires the supported provider. Production signing keys are never used in these tests.
