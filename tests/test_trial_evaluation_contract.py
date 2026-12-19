"""Regression coverage for corrective trial evaluation contracts (INC #26)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
from workflow_catalog import draft_row, evaluation_contract, validate, EvaluationValidationError


def candidate(identity):
    return {"id": identity, "group": "architecture", "candidate": identity,
            "reference": "references/patterns.md"}


def valid_row(identity):
    row = draft_row(candidate(identity))
    row.update(decision="REJECT", source="Project brief", reason="Alternative preferred")
    row["argument"] = {"basis": "REQUIREMENT", "premise": identity + " premise",
                       "analysis": identity + " analysis", "tradeoff": identity + " tradeoff",
                       "conclusion": identity + " conclusion"}
    row["automation"].update(status="NONE", decision="DEFER", reason="No reusable operation")
    return row


class TrialEvaluationTests(unittest.TestCase):
    def validate_rows(self, rows):
        return validate([candidate("a"), candidate("b")], rows, mode="greenfield", initial={})

    def test_multiple_invalid_rows(self):
        with self.assertRaises(ValueError) as caught:
            self.validate_rows([draft_row(candidate("a")), draft_row(candidate("b"))])
        self.assertIn("/0/decision:", str(caught.exception))
        self.assertIn("/1/decision:", str(caught.exception))

    def test_duplicate_and_missing(self):
        with self.assertRaises(ValueError) as caught:
            self.validate_rows([valid_row("a"), valid_row("a")])
        self.assertIn("duplicate candidate", str(caught.exception))
        self.assertIn("Missing 1 candidates", str(caught.exception))

    def test_non_object_and_unknown(self):
        with self.assertRaises(ValueError) as caught:
            self.validate_rows([None, valid_row("unknown")])
        self.assertIn("/0: Candidate must be an object", str(caught.exception))
        self.assertIn("/1/id:", str(caught.exception))
        self.assertIn("Missing 2 candidates", str(caught.exception))

    def test_valid_rows_return_canonical_order(self):
        self.assertEqual(["a", "b"], [r["id"] for r in self.validate_rows(
            [valid_row("b"), valid_row("a")])])

    def test_identity_change_names_expected_value_and_where_to_find_it(self):
        row = valid_row("a")
        row["reference"] = "references/wrong.md"
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        item = next(d for d in caught.exception.diagnostics if d["code"] == "immutable_field")
        self.assertEqual("/0/reference", item["path"])
        self.assertIn("references/patterns.md", item["message"])
        self.assertIn("catalogue.queue", item["message"])
        self.assertIn("repair", item["message"])

    def short_row(self, identity, decision, **extra):
        row = draft_row(candidate(identity))
        row.update(decision=decision, source="Task spec", reason="No UI in this CLI")
        row["argument"] = {"basis": "REQUIREMENT"}
        row["automation"].update(status="NOT_APPLICABLE", decision="NOT_APPLICABLE",
                                 reason="Candidate not applicable; no automation assessment needed.")
        row.update(extra)
        return row

    def test_reject_and_not_applicable_accept_the_short_argument(self):
        for decision in ("REJECT", "NOT_APPLICABLE"):
            rows = self.validate_rows([self.short_row("a", decision), valid_row("b")])
            self.assertEqual({"basis": "REQUIREMENT"}, rows[0]["argument"])

    def test_blank_leftover_argument_fields_count_as_short_form(self):
        row = self.short_row("a", "REJECT")
        row["argument"] = {"basis": "REQUIREMENT", "premise": "", "analysis": "", "tradeoff": "", "conclusion": ""}
        rows = self.validate_rows([row, valid_row("b")])
        self.assertEqual({"basis": "REQUIREMENT"}, rows[0]["argument"])

    def test_apply_evaluate_and_defer_still_need_the_full_argument(self):
        for decision in ("APPLY", "EVALUATE", "DEFER"):
            row = self.short_row("a", decision, next_action="Do it")
            with self.assertRaises(EvaluationValidationError) as caught:
                self.validate_rows([row, valid_row("b")])
            paths = {d["path"] for d in caught.exception.diagnostics}
            self.assertTrue(any(p.startswith("/0/argument") for p in paths), (decision, paths))

    def test_partial_argument_on_a_short_form_decision_is_rejected(self):
        row = self.short_row("a", "REJECT")
        row["argument"] = {"basis": "REQUIREMENT", "premise": "Only one field filled"}
        with self.assertRaises(EvaluationValidationError):
            self.validate_rows([row, valid_row("b")])

    def test_structured_field_errors(self):
        row = draft_row(candidate("a"))
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        paths = {item["path"] for item in caught.exception.diagnostics}
        self.assertTrue({"/0/decision", "/0/source", "/0/reason", "/0/automation"} <= paths)
        self.assertTrue(all(item["code"] for item in caught.exception.diagnostics))

    def test_nested_persistence_errors(self):
        row = valid_row("a")
        row["automation"].update(decision="PERSIST", proposal={})
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        paths = {item["path"] for item in caught.exception.diagnostics}
        for field in ("artifact_type", "bounded_task", "contract", "fixtures",
                      "promotion_criteria", "human_oversight"):
            self.assertIn("/0/automation/proposal/" + field, paths)

    def test_nested_argument_errors(self):
        row = valid_row("a")
        row.update(decision="APPLY", next_action="Use it")  # APPLY keeps the full 4-part argument
        row["argument"] = {}
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        paths = {item["path"] for item in caught.exception.diagnostics}
        for field in ("basis", "premise", "analysis", "tradeoff", "conclusion"):
            self.assertIn("/0/argument/" + field, paths)
        row["decision"] = "REJECT"  # short form still requires the basis
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        self.assertIn("/0/argument/basis", {item["path"] for item in caught.exception.diagnostics})

    def test_evidence_anchor_fields(self):
        row = valid_row("a")
        row["evidence"] = [{"path": "missing.py", "kind": "lines",
                            "start_line": 0, "end_line": 2, "observation": ""}]
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        paths = {item["path"] for item in caught.exception.diagnostics}
        self.assertTrue({"/0/evidence/0/path", "/0/evidence/0/observation",
                         "/0/evidence/0"} <= paths)

    def test_schema_structure(self):
        green = evaluation_contract("greenfield")["schema"]["items"]
        rework = evaluation_contract("rework")["schema"]["items"]
        self.assertFalse(green["additionalProperties"])
        self.assertEqual(0, green["properties"]["evidence"]["minItems"])
        # Rework requires an anchor via a conditional rule, except non-project-basis N/A rows.
        self.assertEqual(0, rework["properties"]["evidence"]["minItems"])
        self.assertIn(1, [r["else"]["properties"]["evidence"]["minItems"] for r in rework["allOf"] if "else" in r])
        self.assertEqual(set(draft_row(candidate("a"))), set(green["required"]))
        self.assertNotIn("OBSERVED_PROJECT",
                         green["properties"]["argument"]["properties"]["basis"]["enum"])

    def test_schema_rejects_extra_and_wrong_typed_optional_fields(self):
        row = valid_row("a")
        row["extra"] = "unexpected"
        row["next_action"] = False
        row["automation"]["proposal"] = []
        with self.assertRaises(EvaluationValidationError) as caught:
            self.validate_rows([row, valid_row("b")])
        paths = {d["path"] for d in caught.exception.diagnostics if d["code"] == "schema_violation"}
        self.assertTrue({"/0/extra", "/0/next_action", "/0/automation/proposal"} <= paths)

    def test_contract_mode_and_vocabulary(self):
        green = evaluation_contract("greenfield")
        rework = evaluation_contract("rework")
        self.assertNotIn("OBSERVED_PROJECT", green["argument"]["basis"])
        self.assertIn("OBSERVED_PROJECT", rework["argument"]["basis"])
        self.assertIn("PERSIST", green["automation"]["decision"])
        self.assertEqual(["id", "group", "candidate", "reference"], green["immutable"])


if __name__ == "__main__":
    unittest.main()
