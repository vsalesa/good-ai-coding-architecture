import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
from gcr_qmd_project import COLLECTION, QMDProject


class ManagedQMDTests(unittest.TestCase):
    def test_isolated_index_and_query(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = QMDProject(root)
            project.references.mkdir(parents=True)
            with patch("gcr_qmd_project.subprocess.run") as run:
                run.return_value.stdout = "[]"
                self.assertFalse(project.enabled)
                self.assertEqual(project.reindex(), "indexed")
                self.assertTrue(project.enabled)
                self.assertEqual(project("query", 3), [])
                calls = run.call_args_list
                self.assertEqual([x.args[0][3] for x in calls], ["update", "embed", "vsearch"])
                for call in calls:
                    self.assertEqual(call.args[0][:3], ["qmd", "--index", "gaica"])
                    env = call.kwargs["env"]
                    self.assertEqual(env["QMD_CONFIG_DIR"], str(project.config))
                    self.assertEqual(env["XDG_CACHE_HOME"], str(project.cache))
                    self.assertNotIn("INDEX_PATH", env)
                    self.assertNotEqual(call.kwargs["cwd"], str(root))
                config = json.loads((project.config / "gaica.yml").read_text())
                self.assertEqual(config, {"collections": {COLLECTION: {
                    "path": str(project.references), "pattern": "**/*.md"}}})
                (project.config / "gaica.yml").write_text("{}")
                with self.assertRaises(ValueError):
                    project("query", 3)
                self.assertEqual(run.call_count, 3)

    def test_direct_baseline_preserves_full_qmd_query(self):
        with tempfile.TemporaryDirectory() as directory:
            project = QMDProject(directory)
            project.references.mkdir(parents=True)
            with patch("gcr_qmd_project.subprocess.run") as run:
                run.return_value.stdout = "[]"
                self.assertEqual(project.reindex(), "indexed")
                self.assertEqual(project.direct_query("fact", 3), [])
                self.assertEqual(run.call_args.args[0][3], "query")
                self.assertGreater(run.call_args.kwargs["timeout"], 120)

    def test_failed_embed_disables_query(self):
        with tempfile.TemporaryDirectory() as directory:
            project = QMDProject(directory)
            project.references.mkdir(parents=True)
            with patch("gcr_qmd_project.subprocess.run") as run:
                run.return_value.stdout = "[]"
                self.assertEqual(project.reindex(), "indexed")
                run.side_effect = [run.return_value, subprocess.CalledProcessError(1, ["qmd"])]
                self.assertEqual(project.reindex(), "unavailable")
                self.assertTrue(project.enabled)
                with self.assertRaises(ValueError):
                    project("query", 3)


    def test_changed_reference_blocks_stale_managed_qmd(self):
        with tempfile.TemporaryDirectory() as directory:
            project = QMDProject(directory)
            project.references.mkdir(parents=True)
            reference = project.references / "example.md"
            reference.write_text("# Old content\n", encoding="utf-8")
            with patch("gcr_qmd_project.subprocess.run") as run:
                run.return_value.stdout = "[]"
                self.assertEqual(project.reindex(), "indexed")
                reference.write_text("# New content\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    project("query", 3)
                self.assertEqual(run.call_count, 2)


    def test_failed_embed_exposes_bounded_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            project = QMDProject(directory)
            project.references.mkdir(parents=True)
            with patch("gcr_qmd_project.subprocess.run") as run:
                run.return_value.stdout = "[]"
                run.side_effect = [run.return_value, subprocess.CalledProcessError(
                    1, ["qmd"], stderr="x" * 2048 + " embedding failure")]
                self.assertEqual(project.reindex(), "unavailable")
                self.assertIn("embed", project.last_error)
                self.assertIn("embedding failure", project.last_error)
                self.assertLess(len(project.last_error), 1200)


    def test_qmd_normalizes_config_between_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            project = QMDProject(directory)
            project.references.mkdir(parents=True)
            with patch("gcr_qmd_project.subprocess.run") as run:
                def normalize(*args, **kwargs):
                    (project.config / "gaica.yml").write_text("collections:\n  gaica-references:\n    pattern: '**/*.md'\n")
                    return subprocess.CompletedProcess(args[0], 0, stdout="[]", stderr="")
                run.side_effect = normalize
                self.assertEqual(project.reindex(), "indexed")
                self.assertEqual(project("query", 3), [])
                self.assertEqual(run.call_count, 3)
                self.assertEqual(json.loads((project.config / "gaica.yml").read_text())["collections"][COLLECTION]["path"],
                                 str(project.references))


if __name__ == "__main__":
    unittest.main()
