"""Provisioning recipes are declarative and network tests use controlled responses."""
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import tool_operations


class Response(io.BytesIO):
    def geturl(self):
        return "https://example.invalid/tool"


class ToolOperationTests(unittest.TestCase):
    def test_pinned_packages_and_stable_locations(self):
        row = {"id": "scaffolder", "kind": "pip-install", "package": "cookiecutter",
               "version": "2.6.0", "index_url": "https://pypi.org/simple"}
        first = tool_operations.preview(row)["destination"]
        self.assertEqual(first, tool_operations.preview(row)["destination"])
        self.assertNotEqual(first, tool_operations.preview({**row, "version": "2.6.1"})["destination"])
        for invalid in ({**row, "version": "latest"}, {**row, "version": ">=2.6"},
                        {**row, "index_url": "http://example.invalid/simple"}, {**row, "id": "../escape"}):
            with self.assertRaises(ValueError):
                tool_operations.preview(invalid)
        npm = {"id": "web-scaffold", "kind": "npm-install", "package": "create-vite",
               "version": "1.2.3", "registry": "https://registry.npmjs.org"}
        self.assertIn("--ignore-scripts", tool_operations.preview(npm)["execution"])

    def test_symbolic_tool_references(self):
        row = {"id": "tool", "kind": "pip-install", "package": "cookiecutter",
               "version": "2.6.0", "index_url": "https://pypi.org/simple"}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = ["@gaica-python:tool", "-m", "cookiecutter", "@gaica-tool:tool"]
            resolved = tool_operations.resolve_argv(root, args, {"tool": row})
            self.assertTrue(resolved[0].startswith(str(root / tool_operations.destination(row))))
            self.assertEqual(resolved[-1], str(root / tool_operations.destination(row)))
            with self.assertRaises(ValueError):
                tool_operations.resolve_argv(root, ["@gaica-tool:tool/../../escape"], {"tool": row})

    def test_download_hash_and_atomic_failure(self):
        data = b"fixture artifact"
        row = {"id": "tool", "kind": "https-download", "url": "https://example.invalid/tool",
               "filename": "tool.bin", "sha256": hashlib.sha256(data).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("tool_operations.build_opener") as opener:
                opener.return_value.open.return_value = Response(b"bad")
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    tool_operations.execute(root, row)
                target = root / tool_operations.destination(row) / row["filename"]
                self.assertFalse(target.exists())
                opener.return_value.open.return_value = Response(data)
                result = tool_operations.execute(root, row)
                self.assertEqual(result["exit_code"], 0)
                self.assertEqual(target.read_bytes(), data)
                self.assertTrue(tool_operations.execute(root, row)["cached"])

    def test_install_commands_isolated_and_noninteractive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("tool_operations.argv_result", return_value={"exit_code": 0, "output": ""}) as runner:
                row = {"id": "scaffolder", "kind": "pip-install", "package": "cookiecutter", "version": "2.6.0",
                       "index_url": "https://pypi.org/simple"}
                tool_operations.execute(root, row)
                self.assertIn("venv", runner.call_args_list[0].args[1])
                self.assertIn("cookiecutter==2.6.0", runner.call_args_list[1].args[1])
                self.assertIn("--only-binary=:all:", runner.call_args_list[1].args[1])
                row = {"id": "node-tool", "kind": "npm-install", "package": "create-vite", "version": "1.2.3",
                       "registry": "https://registry.npmjs.org"}
                tool_operations.execute(root, row)
                self.assertIn("--ignore-scripts", runner.call_args.args[1])
                self.assertIn("create-vite@1.2.3", runner.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
