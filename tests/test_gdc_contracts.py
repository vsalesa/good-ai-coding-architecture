"""Contract boundaries, real installed adapters, and negative paths."""
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import gdc_contracts as gdc


def request(capability, **parameters):
    return {"schema_version": 1, "capability_id": capability, "parameters": parameters}


class CapabilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def install(self, profile="claude"):
        subprocess.run([sys.executable, str(KIT / "install.py"), "--target", str(self.root),
                        "--harness", profile], check=True, capture_output=True)

    def cli(self, *args, data=""):
        return subprocess.run([sys.executable, str(self.root / ".claude/engineering/gdc.py"), *args],
                              cwd=self.root, input=data, text=True, capture_output=True)

    def context(self, **overrides):
        params = dict(flow="audit", query="architecture audit", write=False,
                      domains=[], skills_root=".claude/skills", budget=0)
        params.update(overrides)
        return request("gcr.context", **params)

    def test_strict_json_validation(self):
        for doc in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}', '{"x":}', "[1,]"):
            with self.subTest(doc=doc):
                result = gdc.invoke(self.root, request("json.validate", document=doc))
                self.assertEqual(result["status"], "BLOCKED")
                self.assertFalse(result["result"]["valid"])
        item = request("json.validate", document='{"x":1,"y":[null,true]}')
        result = gdc.invoke(self.root, item)
        self.assertEqual(result, gdc.invoke(self.root, item))
        self.assertTrue(result["result"]["valid"])
        self.assertFalse(result["authorization"])

    def test_json_normalization_preserves_valid_input_and_rejects_unsafe_repair(self):
        for original, expected in (
                (' {"x": 1} ', ' {"x": 1} '),
                ('{"x":[1,]}', '{"x":[1]}'),
                ('```json\n{"x":1,}\n```', '{"x":1}'),
                ('{"x":"a,]"}', '{"x":"a,]"}')):
            with self.subTest(original=original):
                item = request("json.normalize", document=original)
                result = gdc.invoke(self.root, item)
                self.assertEqual(result["status"], "DETERMINISTIC")
                self.assertEqual(result["result"]["document"], expected)
                self.assertEqual(result["result"]["changed"], original != expected)
                self.assertEqual(result, gdc.invoke(self.root, item))
                self.assertFalse(result["authorization"])
        for original in ('{"x":', '{"x":1,"x":2}', '[,]', '[1,,]', '{"x":NaN}', '{"x":1e999}'):
            with self.subTest(original=original):
                self.assertEqual(gdc.invoke(self.root, request("json.normalize", document=original))["status"], "BLOCKED")

    def test_workflow_repair_routes_only_bounded_parameters(self):
        for params in ({}, {"syntax_sha": "bad"}, {"patch_file": "../outside.json"},
                       {"patch_file": "/outside.json"}, {"patch_file": "missing.json"},
                       {"patch_file": "a.json", "syntax_sha": "a" * 64}):
            with patch.object(gdc.subprocess, "run") as run:
                self.assertEqual(gdc.invoke(self.root, request("workflow.repair", **params))["status"], "BLOCKED")
                run.assert_not_called()
        draft = self.root / ".hms-state/workflow/evaluation.json"
        draft.parent.mkdir(parents=True)
        draft.write_bytes(b"[]")
        key = gdc.repair_key({"draft_sha256": "a" * 64, "kind": "syntax"})
        governance = gdc.repair_key({})
        receipt = {"phase": "DISCOVERY", "status": "REPAIRED_SYNTAX", "draft_sha256": hashlib.sha256(b"[]").hexdigest(),
                   "task": "b" * 32, "repair_key": key, "before_sha256": "a" * 64, "attempt": 1,
                   "governance_sha256": governance}
        state_path = self.root / ".claude/engineering/workflow/state.json"
        state_path.parent.mkdir(parents=True)
        record = {"key": key, "task": receipt["task"], "before_sha256": "a" * 64, "attempts": 1,
                  "stage": "COMPLETE", "receipt": receipt, "governance_sha256": governance}
        state = {"phase": "DISCOVERY", "task": receipt["task"], "evaluation_repair_attempts": 1,
                 "initial_governance": {}, "repair_transaction": record}
        state_path.write_text(json.dumps(state), encoding="utf-8")
        with patch.object(gdc.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, stdout=json.dumps(receipt).encode())) as run:
            result = gdc.invoke(self.root, request("workflow.repair", syntax_sha="a" * 64))
            self.assertEqual(result["status"], "DETERMINISTIC")
            self.assertFalse(result["authorization"])
            self.assertEqual(run.call_args.args[0][-3:], ["repair", "--syntax", "a" * 64])
        draft.write_bytes(b"[1]")
        with patch.object(gdc.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=json.dumps(receipt).encode())):
            self.assertEqual(gdc.invoke(self.root, request("workflow.repair", syntax_sha="a" * 64))["status"], "BLOCKED")
        with patch.object(gdc.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, stdout=b"")):
            self.assertEqual(gdc.invoke(self.root, request("workflow.repair", syntax_sha="a" * 64))["status"], "BLOCKED")

    def test_installed_normalization_and_uninitialized_repair(self):
        self.install()
        catalog = json.loads(self.cli("--describe").stdout)["capabilities"]
        self.assertIn("json.normalize", catalog)
        self.assertIn("workflow.repair", catalog)
        normalized = self.cli("--invoke", data=json.dumps(request("json.normalize", document="[1,]")))
        self.assertEqual(normalized.returncode, 0, normalized.stdout + normalized.stderr)
        self.assertEqual(json.loads(normalized.stdout)["result"]["document"], "[1]")
        rejected = self.cli("--invoke", data=json.dumps(request("workflow.repair", syntax_sha="a" * 64)))
        self.assertEqual(rejected.returncode, 2, rejected.stdout + rejected.stderr)
        self.assertEqual(json.loads(rejected.stdout)["status"], "BLOCKED")
        self.assertFalse((self.root / ".hms-state/workflow/evaluation.json").exists())

    def test_unknown_and_malformed_requests_do_not_execute(self):
        with patch.object(gdc.subprocess, "run") as run:
            self.assertEqual(gdc.invoke(self.root, request("shell", command="echo no"))["status"], "NOT_SUPPORTED")
            for item in ([], {}, {**request("json.validate", document="1"), "schema_version": True},
                         self.context(skills_root="../elsewhere"), self.context(write=1),
                         self.context(budget=True), self.context(query=""), self.context(command="echo no"),
                         self.context(domains=["frontend", "frontend"])):
                self.assertEqual(gdc.invoke(self.root, item)["status"], "BLOCKED")
            run.assert_not_called()

    def test_installed_context_and_receipt(self):
        self.install("codex")
        described = self.cli("--describe")
        self.assertEqual(described.returncode, 0)
        catalog = json.loads(described.stdout)["capabilities"]
        self.assertIn("gcr.context", catalog)
        props = catalog["gcr.context"]["input_schema"]["properties"]
        self.assertIn("audit", props["flow"]["enum"])
        self.assertIn("frontend", props["domains"]["items"]["enum"])
        item = self.context(skills_root=".agents/skills/", write=True, domains=["frontend"])
        out = self.cli("--invoke", data=json.dumps(item))
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        result = json.loads(out.stdout)
        self.assertEqual(result["status"], "DETERMINISTIC")
        names = {skill["skill"] for skill in result["result"]["required"]}
        self.assertIn("deterministic-tooling", names)
        self.assertIn("frontend-design", names)
        self.assertEqual(result["result"]["optional"], [])
        self.assertFalse(result["authorization"])
        self.assertEqual(len(result["receipt"]["result_sha256"]), 64)
        self.assertIn('gdc.py --invoke', (self.root / "AGENTS.md").read_text())

    def test_gcr_transport_preserves_unicode_with_legacy_stdout_encoding(self):
        self.install()
        # Real subprocesses inherit this encoding, reproducing the Windows
        # redirected-console failure on platforms with UTF-8 by default.
        item = self.context()
        with patch.dict(os.environ, {"PYTHONIOENCODING": "ascii"}):
            result = self.cli("--invoke", data=json.dumps(item))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        decoded = json.loads(result.stdout)
        self.assertEqual(decoded["status"], "DETERMINISTIC")
        self.assertTrue(gdc.verify_receipt(item, decoded))
        self.assertTrue(any(not entry["content"].isascii() for entry in decoded["result"]["required"]))

    def test_optional_context_provenance(self):
        self.install()
        item = self.context(query="architecture audit maintainability refactor", budget=10000)
        result = gdc.invoke(self.root, item)
        self.assertEqual(result["status"], "DETERMINISTIC", result)
        context = result["result"]
        self.assertTrue(context["optional"])
        context["optional"][0]["body"] += " altered"
        with patch.object(gdc.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, stdout=json.dumps(context).encode())):
            self.assertEqual(gdc.invoke(self.root, item)["status"], "BLOCKED")

    def test_output_mismatch_and_timeout_are_not_success(self):
        self.install()
        with patch.object(gdc.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=b'{"required":[]}')):
            self.assertEqual(gdc.invoke(self.root, self.context())["status"], "BLOCKED")
        with patch.object(gdc.subprocess, "run", side_effect=subprocess.TimeoutExpired([], 120)) as run:
            result = gdc.invoke(self.root, self.context())
            self.assertEqual(result["status"], "UNAVAILABLE")
            self.assertIn("mandatory skills", result["fallback"])
            run.assert_called_once()

    def test_cli_rejects_duplicate_envelope_fields_and_unknown(self):
        self.install()
        for raw in ('{"schema_version":1,"schema_version":1,"capability_id":"json.validate","parameters":{"document":"1"}}',
                    json.dumps(request("unsupported"))):
            result = self.cli("--invoke", data=raw)
            self.assertEqual(result.returncode, 2)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["authorization"])
            self.assertIn(payload["status"], ("BLOCKED", "NOT_SUPPORTED"))


    def test_registered_sequence_stops_on_failure_and_binds_receipts(self):
        item = request("json.normalize_validate", document="[1,]")
        result = gdc.invoke(self.root, item)
        self.assertEqual(result["status"], "DETERMINISTIC")
        self.assertFalse(result["authorization"])
        self.assertEqual(result["result"]["document"], "[1]")
        steps = result["result"]["steps"]
        self.assertEqual([s["capability_id"] for s in steps], ["json.normalize", "json.validate"])
        for step, document in zip(steps, ("[1,]", "[1]")):
            self.assertEqual(step["receipt"], gdc.invoke(self.root, request(step["capability_id"], document=document))["receipt"])
        self.assertEqual(result, gdc.invoke(self.root, item))
        failed = gdc.invoke(self.root, request("json.normalize_validate", document="[1"))
        self.assertEqual(failed["status"], "BLOCKED")
        self.assertEqual(failed["failed_step"], "json.normalize")
        self.assertNotIn("receipt", failed)
        self.assertEqual(gdc.invoke(self.root, request("json.normalize_validate", document="1", steps=[]))["status"], "BLOCKED")

    def test_receipt_binds_request_and_contract_even_when_result_is_equal(self):
        a = request("json.validate", document="1")
        b = request("json.validate", document="2")
        first = gdc.invoke(self.root, a)["receipt"]
        second = gdc.invoke(self.root, b)["receipt"]
        self.assertEqual(first["result_sha256"], second["result_sha256"])
        self.assertNotEqual(first["request_sha256"], second["request_sha256"])
        self.assertEqual(first["contract_sha256"], second["contract_sha256"])
        expected = hashlib.sha256(json.dumps(a, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
        self.assertEqual(first["request_sha256"], expected)
        with patch.dict(gdc.CAPABILITIES["json.validate"], {"output": "changed contract"}):
            self.assertNotEqual(first["contract_sha256"], gdc.invoke(self.root, a)["receipt"]["contract_sha256"])

    def test_nonserializable_request_never_reaches_adapter(self):
        for value in (float("nan"), float("inf"), object()):
            with patch.object(gdc, "gcr_context") as adapter:
                result = gdc.invoke(self.root, self.context(query=value))
                self.assertEqual(result["status"], "BLOCKED")
                adapter.assert_not_called()

    def test_receipt_verification_rejects_stale_and_modified_results(self):
        item = request("json.validate", document="1")
        result = gdc.invoke(self.root, item)
        self.assertTrue(gdc.verify_receipt(item, result))
        self.assertFalse(gdc.verify_receipt(request("json.validate", document="2"), result))
        with patch.dict(gdc.CAPABILITIES["json.validate"], {"output": "changed"}):
            self.assertFalse(gdc.verify_receipt(item, result))
        for field, value in (("authorization", True), ("status", "BLOCKED"),
                             ("result", {"valid": False}), ("receipt", {})):
            self.assertFalse(gdc.verify_receipt(item, {**result, field: value}))

    def test_sequence_blocks_unverified_transition(self):
        item = request("json.normalize_validate", document="[1,]")
        with patch.object(gdc, "verify_receipt", return_value=False) as verify:
            result = gdc.invoke(self.root, item)
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["failed_step"], "json.normalize")
            verify.assert_called_once()
        with patch.object(gdc, "verify_receipt", side_effect=[True, False]):
            result = gdc.invoke(self.root, item)
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["failed_step"], "json.validate")

    def test_registered_sequence_cannot_dispatch_mutating_or_recursive_steps(self):
        item = request("json.normalize_validate", document="1")
        for forbidden in ("workflow.repair", "gcr.context", "json.normalize_validate", "unknown"):
            with self.subTest(step=forbidden):
                with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": ((forbidden, None),)}):
                    with patch.object(gdc, "workflow_repair_call") as repair, patch.object(gdc, "gcr_context") as context:
                        result = gdc.invoke(self.root, item)
                        self.assertEqual(result["status"], "BLOCKED")
                        self.assertEqual(result["failed_step"], forbidden)
                        repair.assert_not_called()
                        context.assert_not_called()

    def test_sequence_preflight_rejects_invalid_later_steps_before_dispatch(self):
        item = request("json.normalize_validate", document="1")
        for program in ((), (("json.normalize", None),) * 17,
                        (("json.normalize", None), ("workflow.repair", None)),
                        (("json.normalize", None), ("json.validate", {"document": "missing"}))):
            with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": program}):
                with patch.object(gdc, "normalize_syntax") as normalize:
                    result = gdc.invoke(self.root, {**item, "parameters": {"document": "[1,]"}})
                    self.assertEqual(result["status"], "BLOCKED")
                    normalize.assert_not_called()

    def test_graph_topological_order_and_shared_dependency(self):
        graph = (("check_a", "json.validate", "normalize"),
                 ("check_b", "json.validate", "normalize"),
                 ("normalize", "json.normalize", None))
        with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
            item = request("json.normalize_validate", document="[1,]")
            result = gdc.invoke(self.root, item)
            self.assertEqual(result["status"], "DETERMINISTIC")
            self.assertEqual([s["node_id"] for s in result["result"]["steps"]],
                             ["normalize", "check_a", "check_b"])
            self.assertEqual(result, gdc.invoke(self.root, item))

    def test_graph_rejects_cycles_missing_dependencies_and_duplicate_ids(self):
        for graph in (
                (("a", "json.normalize", "b"), ("b", "json.normalize", "a")),
                (("a", "json.validate", "missing"),),
                (("a", "json.normalize", None), ("a", "json.validate", None)),
                (("a", "json.normalize", "a"),),
                (("a", "json.validate", None), ("b", "json.validate", "a"))):
            with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
                with patch.object(gdc, "normalize_syntax") as normalize:
                    result = gdc.invoke(self.root, request("json.normalize_validate", document="[1,]"))
                    self.assertEqual(result["status"], "BLOCKED")
                    normalize.assert_not_called()

    def test_graph_receipt_invalidated_by_program_or_step_contract_change(self):
        item = request("json.normalize_validate", document="1")
        result = gdc.invoke(self.root, item)
        self.assertTrue(gdc.verify_receipt(item, result))
        with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": (("other", "json.normalize", None),)}):
            self.assertFalse(gdc.verify_receipt(item, result))
        with patch.dict(gdc.CAPABILITIES["json.validate"], {"output": "new contract"}):
            self.assertFalse(gdc.verify_receipt(item, result))

    def test_graph_join_waits_for_all_predecessors(self):
        graph = (("join", "json.validate", "normalize", ("check_a", "check_b")),
                 ("check_a", "json.validate", "normalize"),
                 ("check_b", "json.validate", "normalize"),
                 ("normalize", "json.normalize", None))
        with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
            result = gdc.invoke(self.root, request("json.normalize_validate", document="[1,]"))
            self.assertEqual(result["status"], "DETERMINISTIC")
            steps = result["result"]["steps"]
            self.assertEqual([step["node_id"] for step in steps], ["normalize", "check_a", "check_b", "join"])
            self.assertEqual(steps[-1]["dependencies"], ["normalize", "check_a", "check_b"])

    def test_graph_join_rejects_missing_cyclic_and_duplicate_dependencies(self):
        for deps in (("missing",), ("join",), ("normalize", "normalize"), (1,)):
            graph = (("normalize", "json.normalize", None),
                     ("join", "json.validate", "normalize", deps))
            with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
                with patch.object(gdc, "normalize_syntax") as normalize:
                    result = gdc.invoke(self.root, request("json.normalize_validate", document="[1,]"))
                    self.assertEqual(result["status"], "BLOCKED")
                    normalize.assert_not_called()

    def test_graph_condition_and_skipped_dependency_propagation(self):
        graph = (("normalize", "json.normalize", None),
                 ("changed", "json.validate", "normalize", (), ("normalize", True)),
                 ("unchanged", "json.validate", "normalize", (), ("normalize", False)),
                 ("follow", "json.validate", "normalize", ("changed",)))
        with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
            for document, skipped in (("[1,]", {"unchanged"}), ("[1]", {"changed", "follow"})):
                result = gdc.invoke(self.root, request("json.normalize_validate", document=document))
                self.assertEqual(result["status"], "DETERMINISTIC")
                self.assertEqual({s["node_id"] for s in result["result"]["steps"] if s.get("status") == "SKIPPED"}, skipped)
                self.assertTrue(gdc.verify_receipt(request("json.normalize_validate", document=document), result))

    def test_graph_condition_rejects_invalid_source_or_type(self):
        for condition in (("missing", True), ("check", True), ("normalize", 1)):
            graph = (("normalize", "json.normalize", None), ("check", "json.validate", "normalize"),
                     ("branch", "json.validate", "normalize", (), condition))
            with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
                self.assertEqual(gdc.invoke(self.root, request("json.normalize_validate", document="1"))["status"], "BLOCKED")

    def test_graph_independent_nodes_run_concurrently_with_stable_receipts(self):
        graph = (("normalize", "json.normalize", None),
                 ("a", "json.validate", "normalize"),
                 ("b", "json.validate", "normalize"))
        barrier = threading.Barrier(2)
        with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
            original_invoke = gdc.invoke
            def wrapped(root, item):
                if item["capability_id"] == "json.validate":
                    barrier.wait(timeout=5)
                return original_invoke(root, item)
            with patch.object(gdc, "invoke", side_effect=wrapped):
                result = gdc.invoke(self.root, request("json.normalize_validate", document="[1,]"))
            self.assertEqual(result["status"], "DETERMINISTIC")
            self.assertEqual([s["node_id"] for s in result["result"]["steps"]], ["normalize", "a", "b"])

    def test_graph_failure_prevents_later_wave(self):
        graph = (("normalize", "json.normalize", None),
                 ("a", "json.validate", "normalize"),
                 ("b", "json.validate", "normalize"),
                 ("join", "json.validate", "normalize", ("a", "b")))
        original = gdc.invoke
        with patch.dict(gdc.SEQUENCES, {"json.normalize_validate": graph}):
            with patch.object(gdc, "invoke", wraps=original) as invoked:
                with patch.object(gdc, "verify_receipt", side_effect=[True, False]):
                    result = gdc.invoke(self.root, request("json.normalize_validate", document="1"))
                self.assertEqual(result["status"], "BLOCKED")
                self.assertLessEqual(invoked.call_count, 4)

    def test_checkpoint_roundtrip_and_corruption_fail_closed(self):
        item = request("json.normalize_validate", document="[1,]")
        result = gdc.invoke_checkpointed(self.root, item)
        self.assertEqual(result["status"], "DETERMINISTIC")
        path = gdc.journal_path(self.root, item)
        self.assertTrue(path.is_file())
        self.assertEqual(gdc.invoke_checkpointed(self.root, item), result)
        self.assertEqual(len(list(path.parent.glob("*.json"))), 1)
        path.write_text('{"invalid":true}', encoding="utf-8")
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "BLOCKED")

    def test_checkpoint_rejects_mutation_and_symlink(self):
        with patch.object(gdc, "workflow_repair_call") as repair:
            self.assertEqual(gdc.invoke_checkpointed(self.root, request("workflow.repair", syntax_sha="a"*64))["status"], "BLOCKED")
            repair.assert_not_called()
        item = request("json.normalize_validate", document="1")
        path = gdc.journal_path(self.root, item)
        path.parent.mkdir(parents=True)
        target = self.root / "outside.json"
        target.write_text("unchanged", encoding="utf-8")
        try:
            path.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "BLOCKED")
        self.assertEqual(target.read_text(encoding="utf-8"), "unchanged")

    def test_installed_checkpoint_cli(self):
        self.install()
        item = request("json.normalize_validate", document="[1,]")
        result = self.cli("--checkpoint", data=json.dumps(item))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(result.stdout)["status"], "DETERMINISTIC")
        self.assertTrue(gdc.journal_path(self.root, item).is_file())

    def test_checkpoint_policy_change_invalidates_identity(self):
        item = request("json.normalize_validate", document="1")
        policy = self.root / ".claude/engineering/policy.json"
        policy.parent.mkdir(parents=True)
        policy.write_text("{}", encoding="utf-8")
        first = gdc.journal_path(self.root, item)
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "DETERMINISTIC")
        policy.write_text('{"changed":true}', encoding="utf-8")
        second = gdc.journal_path(self.root, item)
        self.assertNotEqual(first, second)
        self.assertFalse(second.exists())
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "DETERMINISTIC")
        self.assertTrue(second.exists())

    def test_checkpoint_rejects_policy_drift_during_execution(self):
        item = request("json.normalize_validate", document="1")
        policy = self.root / ".claude/engineering/policy.json"
        policy.parent.mkdir(parents=True)
        policy.write_text("{}", encoding="utf-8")
        original = gdc.invoke(self.root, item)
        def changed(root, request, **kwargs):
            policy.write_text('{"changed":true}', encoding="utf-8")
            return original
        with patch.object(gdc, "invoke", side_effect=changed):
            result = gdc.invoke_checkpointed(self.root, item)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(gdc.journal_path(self.root, item).exists())

    def test_checkpoint_lock_rejects_competing_writer_and_releases(self):
        item = request("json.normalize_validate", document="1")
        with gdc.checkpoint_lock(self.root, item):
            with patch.object(gdc, "invoke") as adapter:
                result = gdc.invoke_checkpointed(self.root, item)
                self.assertEqual(result["status"], "BLOCKED")
                adapter.assert_not_called()
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "DETERMINISTIC")
        self.assertTrue(gdc.journal_path(self.root, item).with_suffix(".lock").is_file())
        self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNLOCKED")

    def test_checkpoint_lock_released_after_exception(self):
        item = request("json.normalize_validate", document="1")
        with self.assertRaises(RuntimeError):
            with gdc.checkpoint_lock(self.root, item):
                raise RuntimeError("interrupted")
        self.assertTrue(gdc.journal_path(self.root, item).with_suffix(".lock").is_file())
        self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNLOCKED")

    def test_partial_node_journal_reconciles_on_rerun(self):
        item = request("json.normalize_validate", document="[1,]")
        identity = gdc.journal_path(self.root, item)
        directory = identity.with_suffix(".nodes")
        original = gdc.invoke
        def fail_validation(root, item, **kwargs):
            if item["capability_id"] == "json.validate":
                return gdc.outcome("json.validate", "BLOCKED", "simulated failure")
            return original(root, item, **kwargs)
        with patch.object(gdc, "invoke", side_effect=fail_validation):
            self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "BLOCKED")
        self.assertTrue((directory / "normalize.json").is_file())
        self.assertFalse(identity.exists())
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "DETERMINISTIC")
        self.assertTrue((directory / "validate.json").is_file())
        self.assertTrue(identity.exists())

    def test_corrupt_node_journal_blocks_completion(self):
        item = request("json.normalize_validate", document="1")
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "DETERMINISTIC")
        identity = gdc.journal_path(self.root, item)
        identity.unlink()
        (identity.with_suffix(".nodes") / "normalize.json").write_text("{}", encoding="utf-8")
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "BLOCKED")
        self.assertFalse(identity.exists())

    def test_graph_expired_deadline_prevents_dispatch(self):
        item = request("json.normalize_validate", document="[1,]")
        with patch.object(gdc, "normalize_syntax") as normalize:
            result = gdc.invoke(self.root, item, deadline=0)
            self.assertEqual(result["status"], "BLOCKED")
            normalize.assert_not_called()

    def test_graph_deadline_exhausted_during_wave(self):
        item = request("json.normalize_validate", document="1")
        with patch.object(gdc.time, "monotonic", side_effect=[0, 0, 2]):
            result = gdc.invoke(self.root, item, deadline=1)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("budget", result["reason"])

    def test_checkpoint_lock_diagnosis_is_conservative(self):
        item = request("json.normalize_validate", document="1")
        lock = gdc.journal_path(self.root, item).with_suffix(".lock")
        self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNLOCKED")
        self.assertFalse(lock.exists(), "inspection must not create a lock")
        with gdc.checkpoint_lock(self.root, item):
            self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "ACTIVE_OR_UNKNOWN")
        self.assertTrue(lock.is_file())
        self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNLOCKED")

    def test_real_process_kill_releases_installed_checkpoint_lock(self):
        self.install()
        item = request("json.normalize_validate", document="[1,]")
        lock = gdc.journal_path(self.root, item).with_suffix(".lock")
        marker = self.root / "ready"
        core = self.root / ".claude/engineering"
        source = (
            "import sys, json; from pathlib import Path; "
            "sys.path.insert(0, sys.argv[1]); import gdc_contracts as gdc\n"
            "root=Path(sys.argv[2]); request=json.loads(sys.argv[3])\n"
            "with gdc.checkpoint_lock(root, request) as identity:\n"
            " node=dict(request, capability_id='json.normalize')\n"
            " gdc.node_journal(root, identity)('normalize', node, gdc.invoke(root, node))\n"
            " Path(sys.argv[4]).touch(); sys.stdin.read()\n"
        )
        with subprocess.Popen([sys.executable, "-c", source, str(core), str(self.root),
                               json.dumps(item), str(marker)], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as holder:
            try:
                limit = time.monotonic() + 10
                while not marker.exists() and holder.poll() is None and time.monotonic() < limit:
                    time.sleep(0.02)
                self.assertTrue(marker.exists(), "child did not acquire the real OS lock")
                before = lock.stat()
                node = gdc.journal_path(self.root, item).with_suffix(".nodes") / "normalize.json"
                self.assertTrue(node.is_file())
                persisted = node.read_bytes()
                denied = self.cli("--checkpoint", data=json.dumps(item))
                self.assertEqual(denied.returncode, 2, denied.stdout + denied.stderr)
                self.assertFalse(gdc.journal_path(self.root, item).exists())
                holder.kill()
                holder.communicate(timeout=10)
                self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNLOCKED")
                resumed = self.cli("--checkpoint", data=json.dumps(item))
                self.assertEqual(resumed.returncode, 0, resumed.stdout + resumed.stderr)
                self.assertEqual(lock.stat().st_ino, before.st_ino)
                self.assertEqual(node.read_bytes(), persisted)
                self.assertTrue(gdc.journal_path(self.root, item).is_file())
            finally:
                if holder.poll() is None:
                    holder.kill()
                    holder.communicate(timeout=10)

    def test_lock_rejects_directory_and_symlink_without_modifying_target(self):
        item = request("json.normalize_validate", document="1")
        lock = gdc.journal_path(self.root, item).with_suffix(".lock")
        lock.parent.mkdir(parents=True)
        lock.mkdir()
        self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNKNOWN")
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "BLOCKED")
        lock.rmdir()
        target = self.root / "target"
        target.write_text("unchanged")
        try:
            lock.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.assertEqual(gdc.inspect_checkpoint_lock(self.root, item)["status"], "UNKNOWN")
        self.assertEqual(gdc.invoke_checkpointed(self.root, item)["status"], "BLOCKED")
        self.assertEqual(target.read_text(), "unchanged")

    def test_installed_lock_diagnosis_cli(self):
        self.install()
        item = request("json.normalize_validate", document="1")
        result = self.cli("--inspect-lock", data=json.dumps(item))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "UNLOCKED")
        with gdc.checkpoint_lock(self.root, item):
            result = self.cli("--inspect-lock", data=json.dumps(item))
            self.assertEqual(result.returncode, 2)
            self.assertFalse(json.loads(result.stdout)["authorization"])

if __name__ == "__main__":
    unittest.main()
