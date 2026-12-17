"""Regression coverage for conservative CI routing."""
import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "ci_portability_scope", Path(__file__).resolve().parents[1] / "tools/ci_portability_scope.py"
)
scope = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scope)


class PortabilityScopeTests(unittest.TestCase):
    def test_release_web_changes(self):
        self.assertFalse(scope.requires_portability([
            ".claude/skills/architecture-documentation/SKILL.md",
            ".claude/skills/architecture-documentation/tools/assets/atlas.css",
            ".claude/skills/architecture-documentation/tools/assets/atlas.js",
            "HANDOFF.md",
            "docs/architecture/source/gde-component-examples.json",
            "docs/architecture/source/gde-section-examples.json",
            "tests/test_architecture_documentation.py",
            "tools/test_gde_browser.py",
            ".github/workflows/portable-architecture-tools.yml",
            "tools/ci_portability_scope.py",
            "tests/test_ci_portability_scope.py",
        ]))

    def test_shared_runtime_and_unknown_paths_require_full_matrix(self):
        for path in [
            "tools/build_gde_atlas.py",
            ".claude/skills/architecture-documentation/tools/render.py",
            ".claude/skills/architecture-documentation/schema/architecture-v1.schema.json",
            "docs/architecture/source/unknown.json",
            "tests/test_verification_quality.py",
            ".github/workflows/pages.yml",
            ".claude/skills/architecture-documentation/tools/assets/unknown.py",
            "unknown",
        ]:
            with self.subTest(path=path):
                self.assertTrue(scope.requires_portability(["HANDOFF.md", path]))

    def test_gex_static_site_and_catalog_changes_skip_native_matrix(self):
        self.assertFalse(scope.requires_portability([
            "docs/architecture/gex/index.html",
            "docs/architecture/gex/explorer.css",
            "docs/architecture/gex/explorer.js",
            "docs/architecture/source/explorer-scenarios.json",
            "docs/architecture/source/explorer-activation.json",
            "docs/architecture/source/explorer-contracts.json",
            "tools/validate_explorer_contracts.py",
            "tests/test_explorer_contracts.py",
            "tools/build_explorer_activation.py",
            "tests/test_explorer_activation.py",
            "docs/architecture/source/interaction-use-cases.json",
            "tools/validate_explorer.py",
            "tools/validate_interaction_cases.py",
            "tools/test_gex_browser.py",
            "tests/test_guided_explorer.py",
            "tests/test_interaction_cases.py",
            "HANDOFF.md",
            "tools/ci_portability_scope.py",
            "tests/test_ci_portability_scope.py",
        ]))

    def test_browser_test_relocation_is_web_only(self):
        self.assertFalse(scope.requires_portability([
            "tools/test_mobile_atlas.py",
            "tools/test_gde_browser.py",
            "tools/test_gex_browser.py",
            "tools/run_browser_test.py",
            "tests/test_browser_test_runner.py",
            "tests/browser/README.md",
            "tests/browser/test_mobile_atlas.py",
            "tests/browser/test_gde_browser.py",
            "tests/browser/test_gex_browser.py",
        ]))
        self.assertTrue(scope.requires_portability([
            "tests/browser/unknown_native_probe.py",
        ]))

    def test_gex_with_unknown_or_shared_code_requires_native_matrix(self):
        for path in [
            "docs/architecture/gex/unreviewed-runtime.py",
            "tools/build_architecture_docs.py",
            "tools/build_gde_atlas.py",
            ".claude/engineering/workflow.py",
            ".github/workflows/ci.yml",
            ".github/workflows/pages.yml",
        ]:
            with self.subTest(path=path):
                self.assertTrue(scope.requires_portability([
                    "docs/architecture/source/explorer-scenarios.json", path
                ]))

    def test_empty_diff_fails_closed(self):
        self.assertTrue(scope.requires_portability([]))
        with self.assertRaises(ValueError):
            scope.changed_paths("0" * 40, "HEAD")

    def test_diff_includes_both_rename_paths(self):
        result = subprocess.CompletedProcess([], 0, stdout=b"tools/build_gde_atlas.py\0HANDOFF.md\0")
        with patch.object(scope.subprocess, "run", return_value=result) as run:
            paths = scope.changed_paths("base", "head")
        self.assertIn("--no-renames", run.call_args.args[0])
        self.assertTrue(scope.requires_portability(paths))


if __name__ == "__main__":
    unittest.main()
