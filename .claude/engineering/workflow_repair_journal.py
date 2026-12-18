"""Repair-only durable intent/receipt state; never authorizes other mutations."""
import hashlib
import json
import re


def bytes_digest(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def repair_key(intent):
    return bytes_digest(json.dumps(intent, sort_keys=True, ensure_ascii=True, allow_nan=False).encode())


def patch_intent(request):
    if (not isinstance(request, dict) or set(request) != {"draft_sha256", "patches"}
            or not isinstance(request["draft_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", request["draft_sha256"])
            or not isinstance(request["patches"], list)):
        raise ValueError("Invalid repair request")
    return {"draft_sha256": request["draft_sha256"], "kind": "patch", "patches": request["patches"]}


class RepairJournal:
    FIELD = "repair_transaction"
    PENDING = ("STARTED", "PREPARED")

    def __init__(self, state, key, save):
        self.state, self.key, self.save = state, key, save
        self.governance = repair_key(state["initial_governance"])
        self.record = state.get(self.FIELD)
        if self.record is not None:
            required = {"key", "task", "stage", "before_sha256", "attempts", "receipt", "governance_sha256"}
            if (not isinstance(self.record, dict) or set(self.record) != required
                    or self.record["task"] != state["task"]
                    or self.record["stage"] not in (*self.PENDING, "COMPLETE", "REJECTED")
                    or not isinstance(self.record["key"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", self.record["key"])
                    or not isinstance(self.record["before_sha256"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", self.record["before_sha256"])
                    or not isinstance(self.record["governance_sha256"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", self.record["governance_sha256"])
                    or type(self.record["attempts"]) is not int
                    or not 1 <= self.record["attempts"] <= 3
                    or type(state.get("evaluation_repair_attempts")) is not int
                    or self.record["attempts"] > state["evaluation_repair_attempts"]
                    or (self.record["stage"] in self.PENDING
                        and self.record["attempts"] != state["evaluation_repair_attempts"])):
                raise ValueError("Invalid repair journal; inspect state")
            if self.record["key"] != key or self.record["governance_sha256"] != self.governance:
                if self.record["stage"] in self.PENDING:
                    raise ValueError("Pending repair must be reconciled with its original request and governance")
                self.record = None
            elif self.record["stage"] == "REJECTED" or self.record["attempts"] != state["evaluation_repair_attempts"]:
                raise ValueError("This repair request is rejected or stale; correct the request before retrying")

    def _persist(self):
        self.state[self.FIELD] = self.record
        self.save(self.state)

    def start(self, before):
        if self.record is not None:
            if self.record["stage"] not in self.PENDING or self.record["before_sha256"] != before:
                raise ValueError("Repair journal does not match the current draft")
            return
        attempts = self.state.get("evaluation_repair_attempts", 0)
        if type(attempts) is not int or not 0 <= attempts < 3:
            raise ValueError("Evaluation repair budget exhausted")
        self.state["evaluation_repair_attempts"] = attempts + 1
        self.record = {"key": self.key, "task": self.state["task"], "stage": "STARTED",
                       "before_sha256": before, "attempts": attempts + 1, "receipt": None,
                       "governance_sha256": self.governance}
        # Reservation and budget consumption are one atomic state write.
        self._persist()

    def prepare(self, receipt):
        if self.record["stage"] == "PREPARED":
            if self.record["receipt"] != receipt:
                raise ValueError("Prepared repair differs from recomputed result")
            return
        if self.record["stage"] != "STARTED":
            raise ValueError("Invalid repair transaction stage")
        self.record.update(stage="PREPARED", receipt=receipt)
        self._persist()

    def reject(self):
        if self.record is not None and self.record["stage"] == "STARTED":
            self.record["stage"] = "REJECTED"
            self._persist()

    def complete(self, current):
        if self.record["stage"] not in ("PREPARED", "COMPLETE"):
            raise ValueError("Repair was not prepared")
        receipt = self.record["receipt"]
        if not isinstance(receipt, dict) or receipt.get("draft_sha256") != current:
            raise ValueError("Repair output differs from prepared receipt")
        if self.record["stage"] != "COMPLETE":
            self.record["stage"] = "COMPLETE"
            self._persist()
        return receipt
