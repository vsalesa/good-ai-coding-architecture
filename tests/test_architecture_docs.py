"""Verify the shipped atlas links without requiring Graphviz in the test runtime."""
from collections import Counter
from html.parser import HTMLParser
import importlib.util
import json
import struct
from pathlib import Path
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "docs" / "architecture"
NS = {"svg": "http://www.w3.org/2000/svg", "xlink": "http://www.w3.org/1999/xlink"}
XLINK = f"{{{NS['xlink']}}}href"
SPEC = importlib.util.spec_from_file_location("atlas_builder", ROOT / "tools" / "build_architecture_docs.py")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.ids = set()
        self.svg_links = []
        self.mobile_links = []
        self.svg = False
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "svg":
            self.svg = True
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a":
            href = attrs.get("href") or attrs.get("xlink:href")
            if href:
                self.links.append(href)
                if self.svg:
                    self.svg_links.append(href)
                if "mobile-block" in attrs.get("class", "").split():
                    self.mobile_links.append(href)
        elif tag == "link" and "href" in attrs:
            self.links.append(attrs["href"])
        elif tag == "script" and "src" in attrs:
            self.links.append(attrs["src"])

    def handle_endtag(self, tag):
        if tag == "svg":
            self.svg = False


class ArchitectureDocsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(BUILDER.SOURCE.read_text(encoding="utf-8"))

    def test_source_is_valid_and_all_artifacts_match_catalogue(self):
        BUILDER.validate(self.data)
        self.assertGreaterEqual(len(self.data["pages"]), 18)
        for page in self.data["pages"]:
            with self.subTest(page=page["id"]):
                pid = page["id"]
                source = ATLAS / "diagrams" / (pid + ".dot")
                self.assertEqual(source.read_text(encoding="utf-8"), BUILDER.dot_source(page))
                markdown = ATLAS / BUILDER.page_link(pid, "md")
                self.assertEqual(markdown.read_text(encoding="utf-8"), BUILDER.markdown_page(page, self.data))
                svg = ATLAS / "diagrams" / (pid + ".svg")
                html = ATLAS / BUILDER.page_link(pid)
                self.assertEqual(html.read_text(encoding="utf-8"),
                                 BUILDER.html_page(page, self.data, svg.read_text(encoding="utf-8")))

    def test_each_block_is_linked_in_standalone_and_inline_svgs(self):
        for page in self.data["pages"]:
            with self.subTest(page=page["id"]):
                pid = page["id"]
                expected = Counter(BUILDER.page_link(n["link"]) for n in page["diagram"]["nodes"])
                tree = ElementTree.parse(ATLAS / "diagrams" / (pid + ".svg"))
                links = [a.attrib[XLINK] for a in tree.findall(".//svg:a", NS)]
                self.assertEqual(Counter(links), Counter({"../" + k: v for k, v in expected.items()}))
                html_page = Page(ATLAS / BUILDER.page_link(pid))
                self.assertEqual(Counter(html_page.svg_links), expected)
                self.assertEqual(Counter(html_page.mobile_links), expected)

    def test_standalone_mobile_app_shell(self):
        manifest = json.loads((ATLAS / "app.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["start_url"], "./index.html")
        for icon in manifest["icons"]:
            self.assertEqual(icon["type"], "image/png")
            self.assertTrue((ATLAS / icon["src"]).is_file())
        for size in (180, 192, 512):
            image = (ATLAS / "icons" / f"gaica-{size}.png").read_bytes()
            self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", image[16:24]), (size, size))
        for page in self.data["pages"]:
            with self.subTest(page=page["id"]):
                markup = (ATLAS / BUILDER.page_link(page["id"])).read_text(encoding="utf-8")
                for required in ("viewport-fit=cover", 'href="app.webmanifest"',
                                 'href="icons/gaica-180.png"', 'class="mobile-only app-tabs"',
                                 'id="chapter-drawer"', 'class="icon-action menu-trigger"',
                                 'id="mobile-blocks"', 'id="mobile-flow"', 'id="diagram-view"',
                                 'id="contents"', BUILDER.asset_href("mobile-app.js")):
                    self.assertIn(required, markup)
                self.assertEqual(markup.count("<details"), 1)  # desktop-only text alternative

    def test_all_local_links_and_anchors_resolve(self):
        files = sorted(ATLAS.glob("*.html")) + [ROOT / "docs" / "index.html"]
        pages = {f.resolve(): Page(f) for f in files}
        checked = 0
        for path, page in pages.items():
            for href in page.links:
                parsed = urlsplit(href)
                if parsed.scheme or parsed.netloc:
                    continue
                target = (path.parent / parsed.path).resolve() if parsed.path else path
                self.assertTrue(target.is_file(), f"{path.name}: {href}")
                if parsed.fragment:
                    self.assertIn(parsed.fragment, pages[target].ids, f"{path.name}: {href}")
                checked += 1
        self.assertGreater(checked, 300)


if __name__ == "__main__":
    unittest.main()
