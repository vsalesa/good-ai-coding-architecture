"""Exercise the declarative documentation CLI as a standalone tool."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude/skills/architecture-documentation"
TOOL = SKILL / "tools/generate.py"


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((SKILL / "examples/minimal.json").read_text(encoding="utf-8"))

    def invoke(self, folder, model, *args):
        source = folder / "model.json"
        source.write_text(json.dumps(model), encoding="utf-8")
        return subprocess.run([sys.executable, str(TOOL), str(source),
                               "--project-root", str(ROOT), "--output", str(folder / "atlas"), *args],
                              capture_output=True, text=True, timeout=30)

    def test_generation_and_drift(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            result = self.invoke(folder, self.model)
            self.assertEqual(result.returncode, 0, result.stderr)
            atlas = folder / "atlas"
            html = (atlas / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="processor.html#structure"', html)
            self.assertIn('href="processor.html#flow"', html)
            self.assertIn('data-export="structure"', html)
            self.assertIn('data-export="flow"', html)
            self.assertTrue((atlas / "svg-export.js").is_file())
            self.assertEqual(html.count("Perform the authorized operation."), 2)
            before = {p.name: p.read_bytes() for p in atlas.iterdir()}
            result = self.invoke(folder, self.model)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(before, {p.name: p.read_bytes() for p in atlas.iterdir()})
            self.assertEqual(self.invoke(folder, self.model, "--check").returncode, 0)
            (atlas / "index.html").write_text("changed", encoding="utf-8")
            self.assertNotEqual(self.invoke(folder, self.model, "--check").returncode, 0)

    def test_invalid_contracts_fail_closed(self):
        def changed(fn):
            model = copy.deepcopy(self.model)
            fn(model)
            return model
        bad = [
            changed(lambda m: m["components"][1].update(related_sections=[{"component":"missing","section":"details"}])),
            changed(lambda m: m["components"][1].update(related_sections=[{"component":m["root"],"section":"missing"}])),
            changed(lambda m: m["components"][1].update(example="TODO")),
            changed(lambda m: m["components"][1].update(sections=[{"id":"test","title":"Test","paragraphs":["Text"],"example":""}])),
            changed(lambda m: m["components"][1].update(name="Group 1")),
            changed(lambda m: m["components"][1].update(name=m["components"][2]["name"])),
            changed(lambda m: m["components"][1].update(description="")),
            changed(lambda m: m["components"][1].update(parent="request")),
            changed(lambda m: m["components"][1].update(style="arbitrary")),
            changed(lambda m: m["components"][0]["flow"]["edges"][0].update(target="missing")),
            changed(lambda m: m["components"][0]["layers"][0].update(members=["missing"])),
            changed(lambda m: m["components"][1].update(status="implemented")),
            changed(lambda m: m["components"][1].update(sources=["../secret"])),
            changed(lambda m: m["components"][0].pop("flow")),
        ]
        for model in bad:
            with self.subTest(model=model), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                self.assertNotEqual(self.invoke(folder, model).returncode, 0)
                self.assertFalse((folder / "atlas").exists())

    def test_escaped_description(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.model["components"][1]["description"] = '<script>alert(1)</script>'
            result = self.invoke(folder, self.model)
            self.assertEqual(result.returncode, 0, result.stderr)
            html = (folder / "atlas/index.html").read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
            self.assertNotIn("<script>alert(1)</script>", html)

    def test_published_source_links_and_terminal_anchors(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.model["components"][1].update(status="implemented", sources=["README.md"])
            result = self.invoke(folder, self.model, "--source-base-url",
                                 "https://example.org/repository/blob/main")
            self.assertEqual(result.returncode, 0, result.stderr)
            html = (folder / "atlas/request.html").read_text(encoding="utf-8")
            self.assertIn('href="https://example.org/repository/blob/main/README.md"', html)
            self.assertIn('id="structure"', html)
            self.assertIn('id="flow"', html)
            result = self.invoke(folder, self.model, "--source-base-url", "javascript:alert(1)")
            self.assertNotEqual(result.returncode, 0, result.stderr)

    def test_gaica_atlas_projection(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "gde"
            command = [sys.executable, str(ROOT / "tools/build_gde_atlas.py"),
                       "--output", str(output)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            atlas = json.loads((ROOT / "docs/architecture/source/atlas.json").read_text(encoding="utf-8"))
            for chapter in atlas["pages"]:
                html = (output / (chapter["id"] + ".html")).read_text(encoding="utf-8")
                self.assertIn('id="structure"', html)
                self.assertIn('id="flow"', html)
                self.assertIn('class="chapter-sidebar"', html)
                for section in chapter["sections"]:
                    from html import escape
                    self.assertIn('id="doc-' + section["id"] + '"', html)
                    for paragraph in section["paragraphs"]:
                        self.assertIn(escape(paragraph, quote=True), html)
            from html import escape
            source = ROOT / "docs/architecture/source"
            examples = json.loads((source / "gde-component-examples.json").read_text(encoding="utf-8"))
            section_examples = json.loads((source / "gde-section-examples.json").read_text(encoding="utf-8"))
            simulations = set()
            for key, example in examples.items():
                self.assertEqual(example.count(" Simulation: "), 1, key)
                simulation = example.split(" Simulation: ", 1)[1]
                self.assertTrue(simulation.strip(), key)
                self.assertNotIn(simulation, simulations, key)
                simulations.add(simulation)
                html = (output / (key + ".html")).read_text(encoding="utf-8")
                self.assertIn('class="practical-example"', html)
                self.assertIn(escape(example, quote=True), html)
            for chapter, sections in section_examples.items():
                html = (output / (chapter + ".html")).read_text(encoding="utf-8")
                for example in sections.values():
                    self.assertIn(" Simulation: ", example)
                    self.assertIn(escape(example, quote=True), html)
            self.assertEqual(len(list(output.glob("*.html"))), len(examples))
            leaf = (output / "quality-gate.html").read_text(encoding="utf-8")
            self.assertIn('href="quality.html#doc-final"', leaf)
            self.assertIn("Read in context", leaf)
            for name in ("gve.html", "gde.html"):
                self.assertTrue((output / name).is_file())
            sys.path.insert(0, str(ROOT / "tools"))
            try:
                from check_atlas_links import audit
                self.assertEqual(audit(output), [])
            finally:
                sys.path.pop(0)
            result = subprocess.run([*command, "--check"], capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_examples_are_escaped(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.model["components"][1]["example"] = '<script>alert(1)</script>'
            self.model["components"][1]["sections"] = [{"id":"details","title":"Details",
                "paragraphs":["An explanation."],"example":"Use a <button> element."}]
            result = self.invoke(folder, self.model)
            self.assertEqual(result.returncode, 0, result.stderr)
            html = (folder / "atlas/request.html").read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
            self.assertNotIn("<script>alert(1)</script>", html)
            self.assertIn("Use a &lt;button&gt; element.", html)
