"""GAICA per-case evidence adapter for Python unittest (standard library only).

Copy to the project (e.g. run_tests.py), do not rewrite it, and register it as the
required check command. Run from the project root; it discovers ./tests and puts the project root on the import path.
Prints the two records the controller verifies, derived from the real result object:
  GAICA_METRICS {"tests_run": N, "tests_failed": N, "tests_skipped": N}
  GAICA_CASES {"passed": ["module.Class.method", ...]}
"""
import json
import os
import sys
import unittest


class Result(unittest.TextTestResult):
    def startTestRun(self):
        super().startTestRun()
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


def main(start_dir="tests"):
    root = os.getcwd()
    sys.path.insert(0, root)  # the code under test lives next to tests/, not inside it
    # With tests/__init__.py the ids are tests.test_x.Class.method; without it they are test_x.Class.method.
    package = os.path.isfile(os.path.join(start_dir, "__init__.py"))
    suite = unittest.defaultTestLoader.discover(start_dir, top_level_dir=root if package else None)
    result = unittest.TextTestRunner(resultclass=Result).run(suite)
    failed = len(result.failures) + len(result.errors) + len(result.unexpectedSuccesses)
    print("GAICA_METRICS " + json.dumps({"tests_run": result.testsRun, "tests_failed": failed,
                                         "tests_skipped": len(result.skipped)}))
    print("GAICA_CASES " + json.dumps({"passed": result.passed}))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
