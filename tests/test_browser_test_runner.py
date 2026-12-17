"""Regression tests for the compatibility dispatch, without Playwright."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tools import run_browser_test


class BrowserTestRunnerTests(unittest.TestCase):
    def test_existing_entrypoints_run_relocated_scripts(self):
        root = Path(__file__).resolve().parents[1]
        browser = root / "tests" / "browser"
        for name in ("test_mobile_atlas.py", "test_gde_browser.py", "test_gex_browser.py"):
            with self.subTest(name=name):
                original = sys.path.copy()
                target = browser / name
                self.assertTrue(target.is_file())

                def capture(path, *, run_name):
                    self.assertEqual(Path(path), target)
                    self.assertEqual(run_name, "__main__")
                    self.assertEqual(sys.path[0], str(browser))

                with patch.object(run_browser_test.runpy, "run_path", side_effect=capture):
                    run_browser_test.run(root / "tools" / name)
                self.assertEqual(sys.path, original)

    def test_failure_is_not_swallowed_and_path_is_restored(self):
        original = sys.path.copy()
        with patch.object(run_browser_test.runpy, "run_path", side_effect=RuntimeError("test failed")):
            with self.assertRaisesRegex(RuntimeError, "test failed"):
                run_browser_test.run("test_gex_browser.py")
        self.assertEqual(sys.path, original)


if __name__ == "__main__":
    unittest.main()
