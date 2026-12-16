import tempfile
import unittest
from pathlib import Path
from tools.check_atlas_links import audit


class AtlasLinksTests(unittest.TestCase):
    def test_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text('<a href="other.html#section">Go</a>')
            (root / "other.html").write_text('<section id="section"></section>')
            self.assertEqual(audit(root), [])
            (root / "other.html").write_text("<section></section>")
            self.assertIn("missing anchor", audit(root)[0])
            (root / "other.html").unlink()
            self.assertIn("missing other.html", audit(root)[0])

    def test_empty_atlas(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertTrue(audit(Path(directory)))
