"""Check local HTML navigation targets in the byte-verified atlas."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a":
            href = attrs.get("href") or attrs.get("xlink:href")
            if href:
                self.links.append(href)


def audit(root):
    root = root.resolve()
    documents = {p: Document(p) for p in root.glob("*.html")}
    failures = []
    for path, doc in documents.items():
        for href in doc.links:
            url = urlsplit(href)
            if url.scheme or url.netloc or url.path.startswith("/"):
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            # Repository source links are outside the atlas navigation scope.
            if not target.is_relative_to(root):
                continue
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                failures.append(f"{path.name}: missing {href}")
            elif url.fragment and target in documents and unquote(url.fragment) not in documents[target].ids:
                failures.append(f"{path.name}: missing anchor {href}")
    if not documents:
        failures.append("No atlas HTML documents found")
    return failures


if __name__ == "__main__":
    errors = audit(Path("docs/architecture"))
    if errors:
        raise SystemExit("\n".join(errors))
    print("Atlas internal HTML navigation passed")
