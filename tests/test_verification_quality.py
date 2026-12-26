import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
import verification_quality
from verification_quality import evaluate


class MetricTests(unittest.TestCase):
    def setUp(self):
        self.criteria = [{"id": "violations", "operator": "max", "threshold": 0},
                         {"id": "coverage", "operator": "min", "threshold": 95}]

    def test_boundary(self):
        self.assertEqual(evaluate(self.criteria, {"violations": 0, "coverage": 95}),
                         {"violations": True, "coverage": True})

    def test_failed_threshold(self):
        self.assertEqual(evaluate(self.criteria, {"violations": 1, "coverage": 94}),
                         {"violations": False, "coverage": False})

    def test_invalid_observations(self):
        for value in (True, None, "95", float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                evaluate(self.criteria, {"violations": 0, "coverage": value})

    def test_missing_and_extra(self):
        for values in ({"violations": 0}, {"violations": 0, "coverage": 95, "extra": 1}):
            with self.assertRaises(ValueError):
                evaluate(self.criteria, values)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            evaluate(self.criteria + self.criteria, {"violations": 0, "coverage": 95})

    def test_invalid_criterion(self):
        for criterion in ({"id": "x", "operator": "unknown", "threshold": 0},
                          {"id": "x", "operator": "max", "threshold": True}):
            with self.assertRaises(ValueError):
                evaluate([criterion], {"x": 0})


class CollectorTests(unittest.TestCase):
    def test_protocol(self):
        from verification_quality import parse_stdout
        self.assertEqual(parse_stdout('log\nGAICA_METRICS {"count":0}\n' + "x" * 4000), {"count": 0})

    def test_invalid_protocol(self):
        from verification_quality import parse_stdout
        for output in ("log", 'GAICA_METRICS {"x":1,"x":2}',
                       'GAICA_METRICS {"x":NaN}', 'GAICA_METRICS {"x":true}',
                       'GAICA_METRICS {"x":1}\nGAICA_METRICS {"x":2}',
                       'GAICA_METRICS []', 'GAICA_METRICS {"x":' + "1" * 65536 + "}"):
            with self.subTest(output=output[:80]), self.assertRaises(ValueError):
                parse_stdout(output)

    def test_executor(self):
        import tool_operations
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            row = {"id": "test", "argv": [sys.executable, "-c",
                   'print(\'GAICA_METRICS {"count":0}\'); print("x"*4000)'],
                   "capture_metrics": True}
            receipt = tool_operations.execute(Path(directory), row)
            self.assertEqual(receipt["metrics"], {"count": 0})
            self.assertEqual(receipt["exit_code"], 0)
            row["capture_metrics"] = False
            self.assertNotIn("metrics", tool_operations.execute(Path(directory), row))

    def test_final_gate(self):
        from design_contract import CHECK_CATEGORIES
        from visual_evidence import validate_receipts
        from workflow_catalog import digest
        inventory = {"file": "fingerprint"}
        rules = [{"id": "count", "operator": "max", "threshold": 0}]
        plan = {"design_contract": {
            "verification_checks": {key: [key] for key in CHECK_CATEGORIES},
            "metric_criteria": {key: {key: rules} for key in CHECK_CATEGORIES}}}
        receipts = [{"id": key, "exit_code": 0, "inventory_sha256": digest(inventory),
                     "metrics": {"count": 0}} for key in CHECK_CATEGORIES]
        validate_receipts(plan, receipts, inventory)
        receipts[0]["metrics"]["count"] = 1
        with self.assertRaises(ValueError):
            validate_receipts(plan, receipts, inventory)
        receipts[0]["metrics"]["count"] = 0
        with self.assertRaises(ValueError):
            validate_receipts(plan, receipts + [receipts[0]], inventory)

    def test_reviewed_preview_exposes_metric_policy(self):
        from tool_operations import preview
        row = {"id": "test", "argv": [sys.executable, "-V"]}
        self.assertIs(preview(row)["capture_metrics"], False)
        row["capture_metrics"] = True
        self.assertIs(preview(row)["capture_metrics"], True)
        row["capture_metrics"] = "true"
        with self.assertRaises(ValueError):
            preview(row)

    def test_legacy_receipt_uniqueness(self):
        from design_contract import CHECK_CATEGORIES
        from visual_evidence import validate_receipts
        from workflow_catalog import digest
        inventory = {"file": "fingerprint"}
        plan = {"design_contract": {
            "verification_checks": {key: [key] for key in CHECK_CATEGORIES}}}
        receipts = [{"id": key, "exit_code": 0,
                     "inventory_sha256": digest(inventory)} for key in CHECK_CATEGORIES]
        validate_receipts(plan, receipts, inventory)
        for extra in (receipts[0], None, {}, {"id": []}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                validate_receipts(plan, receipts + [extra], inventory)

    def test_approved_command_binding(self):
        from design_contract import CHECK_CATEGORIES
        from visual_evidence import validate_receipts
        from workflow_catalog import digest
        inventory = {"file": "fingerprint"}
        plan = {"design_contract": {
            "verification_checks": {key: [key] for key in CHECK_CATEGORIES}}}
        pool = {key: {"id": key, "argv": ["check", key]} for key in CHECK_CATEGORIES}
        receipts = [{"id": key, "exit_code": 0,
                     "inventory_sha256": digest(inventory),
                     "command_sha256": digest(pool[key])} for key in CHECK_CATEGORIES]
        validate_receipts(plan, receipts, inventory, pool)
        key = CHECK_CATEGORIES[0]
        changed = {**pool, key: {**pool[key], "argv": ["different"]}}
        with self.assertRaises(ValueError):
            validate_receipts(plan, receipts, inventory, changed)
        for invalid in ("missing", "incorrect"):
            altered = [dict(row) for row in receipts]
            if invalid == "missing":
                del altered[0]["command_sha256"]
            else:
                altered[0]["command_sha256"] = "incorrect"
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_receipts(plan, altered, inventory, pool)
        validate_receipts(plan, receipts, inventory)

    def test_workflow_context_binding(self):
        from design_contract import CHECK_CATEGORIES
        from visual_evidence import validate_receipts
        from workflow_catalog import digest
        inventory = {"file": "fingerprint"}
        plan = {"design_contract": {
            "verification_checks": {key: [key] for key in CHECK_CATEGORIES}}}
        context = {"task": "task-a", "bundle_sha256": "bundle-a"}
        receipts = [{"id": key, "exit_code": 0,
                     "inventory_sha256": digest(inventory),
                     "context_sha256": digest(context)} for key in CHECK_CATEGORIES]
        validate_receipts(plan, receipts, inventory, context=context)
        for changed in ({"task": "task-b"}, {"bundle_sha256": "bundle-b"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                validate_receipts(plan, receipts, inventory, context={**context, **changed})
        del receipts[0]["context_sha256"]
        with self.assertRaises(ValueError):
            validate_receipts(plan, receipts, inventory, context=context)

    def test_pinned_collector_files(self):
        import tempfile
        from hashlib import sha256
        from design_contract import CHECK_CATEGORIES, verify_collector_files
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            collector = root / "collector"
            collector.write_bytes(b"reviewed collector")
            rules = [{"id": "count", "operator": "max", "threshold": 0}]
            plan = {"changes": [{"check_ids": ["collector"]}], "design_contract": {
                "verification_checks": {key: ["collector"] for key in CHECK_CATEGORIES},
                "metric_criteria": {key: {"collector": rules} for key in CHECK_CATEGORIES},
                "collector_provenance": {"collector": {
                    "path": "collector", "sha256": sha256(collector.read_bytes()).hexdigest()}}}}
            command = {"id": "collector", "argv": ["./collector"], "capture_metrics": True}
            policy = {"commands": [command]}
            verify_collector_files(root, plan, policy)
            command["argv"] = ["echo", "collector"]
            with self.assertRaises(ValueError):
                verify_collector_files(root, plan, policy)
            command["argv"] = ["./collector"]
            collector.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify_collector_files(root, plan, policy)
            collector.unlink()
            with self.assertRaises(ValueError):
                verify_collector_files(root, plan, policy)
            target = root / "target"
            target.write_bytes(b"reviewed collector")
            try:
                collector.symlink_to(target)
            except (OSError, NotImplementedError):
                return
            with self.assertRaises(ValueError):
                verify_collector_files(root, plan, policy)

    def test_isolated_python_collector_profile(self):
        import tempfile
        from copy import deepcopy
        from collector_profiles import verify_entry
        from tool_operations import digest_file, execute
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            script = root / "collector.py"
            script.write_text('print(\'GAICA_METRICS {"count": 0}\')\n', encoding="utf-8")
            python = Path(sys.executable).resolve()
            entry = {"path": "collector.py", "sha256": digest_file(script),
                     "interpreter": {"profile": "python-isolated", "path": str(python),
                                     "sha256": digest_file(python)}}
            argv = [str(python), "-I", "-S", "./collector.py"]
            verify_entry(root, "collector", entry, argv)
            receipt = execute(root, {"id": "collector", "argv": argv, "capture_metrics": True})
            self.assertEqual(receipt["exit_code"], 0)
            self.assertEqual(receipt["metrics"], {"count": 0})
            for invalid in ([str(python), "./collector.py"], ["python", *argv[1:]],
                            [*argv[:3], "-c", "./collector.py"]):
                with self.subTest(argv=invalid), self.assertRaises(ValueError):
                    verify_entry(root, "collector", entry, invalid)
            for field, value in (("sha256", "0" * 64), ("path", "python"),
                                 ("profile", "unknown")):
                altered = deepcopy(entry)
                altered["interpreter"][field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    verify_entry(root, "collector", altered, argv)
            script.write_text("changed", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_entry(root, "collector", entry, argv)


class CaseReferenceTests(unittest.TestCase):
    def receipt(self, passed):
        return {"id": "unittest", "metrics": {"tests_run": len(passed)}, "cases": {"passed": passed}}

    def test_a_folder_prefix_difference_is_the_same_test_when_unambiguous(self):
        verification_quality.validate_case_evidence({"tests.test_a.T.test_x"}, self.receipt(["test_a.T.test_x"]))
        verification_quality.validate_case_evidence({"test_a.T.test_x"}, self.receipt(["tests.test_a.T.test_x"]))

    def test_short_or_ambiguous_references_still_fail_and_name_the_missing_test(self):
        for ref, passed in (("test_x", ["T.test_x"]), ("T.test_x", ["a.T.test_x", "b.T.test_x"]), ("test_a.T.test_y", ["test_a.T.test_x"])):
            with self.assertRaises(ValueError) as caught:
                verification_quality.validate_case_evidence({ref}, self.receipt(passed))
            self.assertIn(ref, str(caught.exception))

    def test_only_one_literal_tests_root_is_optional_on_a_full_unittest_id(self):
        for planned, native in (
            ("tests.T.test_x", "T.test_x"),
            ("tests.tests.test_a.T.test_x", "tests.test_a.T.test_x"),
            ("tests.test_a.T.test_x[param]", "test_a.T.test_x[param]"),
            ("src.tests.test_a.T.test_x", "test_a.T.test_x"),
        ):
            with self.subTest(planned=planned), self.assertRaises(ValueError):
                verification_quality.validate_case_evidence({planned}, self.receipt([native]))

    def test_test_root_normalization_keeps_nested_packages_distinct(self):
        verification_quality.validate_case_evidence(
            {"tests.north.test_a.T.test_x", "south.test_a.T.test_x"},
            self.receipt(["tests.south.test_a.T.test_x", "north.test_a.T.test_x"]))
