import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.verify_published_docs import verify


class Response:
    status = 200

    def __init__(self, url, data):
        self.url = url
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.data


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "index.html").write_bytes(b"hello")
        self.base = "https://example.test/docs/"
        self.files = {
            "source-revision.txt": b"abc\n",
            "SHA256SUMS": (hashlib.sha256(b"hello").hexdigest() + "  ./index.html\n").encode(),
            "index.html": b"hello",
        }
        self.files["graphviz-version.txt"] = b"dot version\n"
        self.files["SHA256SUMS"] = b"".join(
            (hashlib.sha256(self.files[name]).hexdigest() + "  ./" + name + "\n").encode()
            for name in ("index.html", "source-revision.txt", "graphviz-version.txt")
        )

    def fetch(self, url, timeout):
        name = url.split("?")[0].removeprefix(self.base)
        return Response(url, self.files[name])

    def check(self):
        with patch("tools.verify_published_docs.urlopen", side_effect=self.fetch):
            verify(self.base, self.root, "abc")

    def test_valid(self):
        self.check()

    def test_stale_revision(self):
        self.files["source-revision.txt"] = b"old"
        with self.assertRaisesRegex(ValueError, "revision"):
            self.check()

    def test_corrupted_public_file(self):
        self.files["index.html"] = b"corrupted"
        with self.assertRaisesRegex(ValueError, "Published bytes"):
            self.check()

    def test_manifest_mismatch(self):
        self.files["SHA256SUMS"] = self.files["SHA256SUMS"].replace(hashlib.sha256(b"hello").hexdigest().encode(), b"bad")
        with self.assertRaisesRegex(ValueError, "Manifest differs"):
            self.check()

    def test_duplicate_manifest_entry(self):
        self.files["SHA256SUMS"] *= 2
        with self.assertRaisesRegex(ValueError, "Invalid manifest"):
            self.check()

    def test_missing_manifest_entry(self):
        self.files["SHA256SUMS"] = self.files["SHA256SUMS"].splitlines(keepends=True)[0]
        with self.assertRaisesRegex(ValueError, "file set"):
            self.check()

    def test_corrupted_metadata(self):
        self.files["graphviz-version.txt"] = b"changed"
        with self.assertRaisesRegex(ValueError, "Published metadata"):
            self.check()

    def test_external_redirect(self):
        with patch("tools.verify_published_docs.urlopen", return_value=Response("https://other.test/", b"abc")):
            with self.assertRaisesRegex(ValueError, "Unexpected response"):
                verify(self.base, self.root, "abc")
