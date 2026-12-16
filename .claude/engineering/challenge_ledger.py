"""Operator-owned one-time acceptance challenges for independent evidence.

The database must live in a protected, persistent trust boundary. SQLite
transactions prevent concurrent reuse; filesystem rollback remains out of scope.
"""
import argparse
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import time

from evidence_attestation import (MAX_JSON_BYTES, bounded_read, load_json, require,
                                  sha256, validate_expectation, verify)


def expectation_digest(expected):
    return sha256(json.dumps(expected, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8"))


def connection(database, create=False):
    path = Path(database).resolve()
    mode = "rwc" if create else "rw"
    return sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=30)


def issue(template, database, ttl_seconds=3600):
    """Create an unpredictable, time-limited challenge for a reviewed contract."""
    require(type(ttl_seconds) is int and 0 < ttl_seconds <= 86400, "Invalid challenge lifetime")
    expected = deepcopy(template)
    require(isinstance(expected, dict) and isinstance(expected.get("context"), dict)
            and "challenge" not in expected["context"], "Challenge-free expected template required")
    challenge = secrets.token_hex(32)
    expected["context"]["challenge"] = challenge
    validate_expectation(expected)
    now = int(time.time())
    with closing(connection(database, create=True)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS challenges (
            challenge TEXT PRIMARY KEY, expectation_sha256 TEXT NOT NULL,
            issued_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
            accepted_at INTEGER, evidence_sha256 TEXT
        )""")
        db.execute("""INSERT INTO challenges (challenge, expectation_sha256, issued_at, expires_at)
                      VALUES (?, ?, ?, ?)""",
                   (challenge, expectation_digest(expected), now, now + ttl_seconds))
    return expected


def verify_once(payload, signature, public_key, expected, openssl, database):
    """Only authentic passing evidence can atomically consume an active challenge."""
    result = verify(payload, signature, public_key, expected, openssl)
    with closing(connection(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        now = int(time.time())
        changed = db.execute("""UPDATE challenges SET accepted_at = ?, evidence_sha256 = ?
            WHERE challenge = ? AND expectation_sha256 = ?
            AND issued_at <= ? AND expires_at > ? AND accepted_at IS NULL""",
            (now, result["evidence_sha256"], expected["context"]["challenge"],
             expectation_digest(expected), now, now))
        require(changed.rowcount == 1, "Challenge unknown, changed, expired or already consumed")
    return {**result, "status": "accepted"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("issue")
    start.add_argument("--template", required=True, type=Path)
    start.add_argument("--database", required=True, type=Path)
    start.add_argument("--ttl", type=int, default=3600)
    accept = commands.add_parser("accept")
    for field in ("database", "expected", "payload", "signature", "public-key", "openssl"):
        accept.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.action == "issue":
            result = issue(load_json(bounded_read(args.template, MAX_JSON_BYTES)), args.database, args.ttl)
        else:
            result = verify_once(bounded_read(args.payload, MAX_JSON_BYTES),
                                 bounded_read(args.signature, 64), bounded_read(args.public_key, 44),
                                 load_json(bounded_read(args.expected, MAX_JSON_BYTES)),
                                 args.openssl, args.database)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
