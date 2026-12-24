"""Host planning recommendations never grant execution or invoke tools."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
import native_planning
from harness_capabilities import profiles


class NativePlanningTests(unittest.TestCase):
    def test_all_harness_profiles_have_documented_mechanism(self):
        for host, profile in profiles().items():
            decision = native_planning.decision(
                {"phase":"PLANNING", "intent":"complex_refactor", "mode":"rework"},
                {}, host, transition=True)
            self.assertTrue(decision["trigger"])
            self.assertEqual(decision["host"], profile["planning"])
            self.assertFalse(decision["changes_host_mode"])
            self.assertTrue(decision["final_sealed_approval_required"])

    def test_selective_policy(self):
        for intent in native_planning.INTENTS:
            for mode in ("greenfield", "rework"):
                state = {"phase":"PLANNING", "intent":intent, "mode":mode}
                expected = intent in native_planning.COMPLEX or (intent == "unspecified" and mode == "greenfield")
                self.assertEqual(native_planning.decision(state, {}, transition=True)["trigger"], expected)
                self.assertFalse(native_planning.decision(state, {"native_planning":"off"}, transition=True)["trigger"])
                self.assertFalse(native_planning.decision(state, {})["trigger"])
                for phase in ("DISCOVERY", "APPROVAL", "READY", "EXECUTING", "VALIDATION", "COMPLETE"):
                    self.assertFalse(native_planning.decision({**state,"phase":phase}, {}, transition=True)["trigger"])

    def test_old_state_unknown_host_and_policy_validation(self):
        state = {"phase":"PLANNING", "mode":"greenfield"}
        result = native_planning.decision(state, {}, "unknown", transition=True)
        self.assertEqual(result["harness"], "generic")
        self.assertEqual(result["host"]["mechanism"], "unknown")
        with self.assertRaises(ValueError):
            native_planning.decision(state, {"native_planning":"always"}, transition=True)
        with self.assertRaises(ValueError):
            native_planning.decision({**state, "intent":"magic"}, {})
