"""Build the GAICA architecture atlas from one declarative source.

Requires Python 3.10+ and Graphviz dot. The published HTML needs neither:
open index.html in a browser or host the docs directory as static files.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "docs" / "architecture"
SOURCE = ATLAS / "source" / "atlas.json"
REPOSITORY = "https://github.com/vsalesa/good-ai-coding-architecture"
COLORS = {
    "human": ("#f3e8ff", "#8554b2", "Human decision"),
    "agent": ("#fff4dc", "#b98123", "Harness research / judgement"),
    "engine": ("#e0efff", "#3973bd", "GAICA engine"),
    "artifact": ("#edf2f7", "#667a94", "Persistent artifact"),
    "gate": ("#ffe7e8", "#be5360", "Validation / approval gate"),
    "external": ("#e0f4e9", "#41866a", "External tool / integration"),
}
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]*\Z")


def escape(value):
    return html.escape(value, quote=True)


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def page_link(target, extension="html"):
    page, _, anchor = target.partition("#")
    filename = "README.md" if extension == "md" and page == "index" else f"{page}.{extension}"
    return filename + ("#" + anchor if anchor else "")


def validate(data):
    ids = {p["id"]: {s["id"] for s in p["sections"]} for p in data["pages"]}
    if len(ids) != len(data["pages"]) or "index" not in ids:
        raise ValueError("Page IDs must be unique and include index")
    for p in data["pages"]:
        if not IDENTIFIER.fullmatch(p["id"]) or any(not IDENTIFIER.fullmatch(s) for s in ids[p["id"]]):
            raise ValueError("Invalid page or section identifier")
        if len(p["sections"]) != len(ids[p["id"]]):
            raise ValueError("Duplicate section")
        diagram = p["diagram"]
        nodes = {n["id"] for n in diagram["nodes"]}
        if len(nodes) != len(diagram["nodes"]) or diagram["rank"] not in {"TB", "LR"}:
            raise ValueError("Duplicate nodes or invalid rank direction")
        for n in diagram["nodes"]:
            target, _, anchor = n["link"].partition("#")
            if (not IDENTIFIER.fullmatch(n["id"]) or n["kind"] not in COLORS or
                    target not in ids or anchor and anchor not in ids[target]):
                raise ValueError(f"Invalid diagram node: {n}")
        if any(not set(rank) <= nodes for rank in diagram.get("ranks", [])):
            raise ValueError(f"Unknown rank node in {p['id']}")
        if any(e["source"] not in nodes or e["target"] not in nodes for e in diagram["edges"]):
            raise ValueError(f"Invalid edge in {p['id']}")
        for ref in p["references"]:
            if not (ROOT / ref).is_file():
                raise ValueError(f"Missing source reference: {ref}")
    linked = {n["link"].split("#")[0] for n in data["pages"][0]["diagram"]["nodes"]}
    if set(ids) - {"index"} - linked:
        raise ValueError("Every component must be reachable directly from overview")


def dot_source(page):
    diagram = page["diagram"]
    lines = [
        "// Generated from source/atlas.json. Edit the atlas source, then rebuild.",
        "digraph architecture {",
        f'  graph [rankdir={diagram["rank"]}, bgcolor="transparent", pad="0.22", nodesep="0.30", ranksep="0.64", outputorder="edgesfirst"];',
        '  node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=12, fontcolor="#18283c", penwidth=1.3, margin="0.20,0.12", width=2.3, height=0.76];',
        '  edge [fontname="DejaVu Sans", fontsize=9, color="#718096", fontcolor="#45556c", arrowsize=0.7, penwidth=1.15];',
    ]
    for n in diagram["nodes"]:
        fill, border, _ = COLORS[n["kind"]]
        label = n["label"] + "\n" + n["detail"]
        url = "../" + page_link(n["link"])
        lines.append(f'  {quote(n["id"])} [label={quote(label)}, fillcolor="{fill}", color="{border}", URL={quote(url)}, target="_top", tooltip={quote(n["label"] + " — open documentation")}];')
    for rank in diagram.get("ranks", []):
        lines.append("  { rank=same; " + "; ".join(quote(n) for n in rank) + "; }")
    for edge in diagram["edges"]:
        lines.append(f'  {quote(edge["source"])} -> {quote(edge["target"])} [label={quote(edge["label"])}];')
    return "\n".join(lines + ["}", ""])


def render_svg(dot, page):
    raw = subprocess.run(["dot", "-Tsvg"], input=dot, text=True, capture_output=True, check=True).stdout
    svg = raw[raw.index("<svg"):]
    svg = svg.replace("<svg ", f'<svg role="group" aria-label="{escape(page["title"])} — linked architecture diagram" ', 1)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n' + svg).rstrip() + "\n"


def inline_svg(svg):
    svg = svg[svg.index("<svg"):]
    svg = re.sub(r'\b(width|height)="[0-9.]+pt"\s*', "", svg, count=2)
    return svg.replace('xlink:href="../', 'xlink:href="')


def stylesheet_href():
    """Fingerprint the stylesheet so Pages/CDN cannot mix old CSS and new HTML."""
    digest = hashlib.sha256((ATLAS / "architecture.css").read_bytes()).hexdigest()[:16]
    return "architecture.css?v=" + digest


def current_attr(page_id, active_id):
    return 'aria-current="page"' if page_id == active_id else ""


# Shared, local outline icons for the app shell; no icon CDN or script runtime.
APP_ICONS = {
    "home": '<path d="M3 10.5 12 3l9 7.5V21h-6v-6H9v6H3z"/>',
    "blocks": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "read": '<path d="M12 5c-3-2-6-2-9-1v15c3-1 6-1 9 1 3-2 6-2 9-1V4c-3-1-6-1-9 1Zm0 0v15"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "back": '<path d="m15 6-6 6 6 6"/>',
    "human": '<circle cx="12" cy="7" r="3"/><path d="M5 21v-3a7 7 0 0 1 14 0v3"/>',
    "agent": '<path d="M12 2v3M5 5h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2ZM8 10v2m8-2v2m-7 3h6"/>',
    "engine": '<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 9h6v6H9zM8 2v3m8-3v3M8 19v3m8-3v3M2 8h3m-3 8h3m14-8h3m-3 8h3"/>',
    "artifact": '<path d="M6 3h8l4 4v14H6zM14 3v5h5M9 12h6m-6 4h6"/>',
    "gate": '<path d="M12 3 4 6v6c0 4 3 7 8 9 5-2 8-5 8-9V6zM8 12l3 3 5-5"/>',
    "external": '<path d="M9 14 20 3m-6 0h6v6m-1 4v7H4V5h7"/>',
}


def app_icon(name):
    return ('<svg class="app-icon" aria-hidden="true" focusable="false" viewBox="0 0 24 24" '
            'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
            'stroke-linejoin="round">' + APP_ICONS[name] + '</svg>')


def mobile_map(page):
    """Render a touch-sized block navigation and the same graph's edge list."""
    diagram = page["diagram"]
    nodes = {n["id"]: n for n in diagram["nodes"]}
    ordered = []
    for rank in diagram.get("ranks", []):
        ordered.extend(n for n in rank if n not in ordered)
    ordered.extend(n for n in nodes if n not in ordered)
    cards = "".join(
        f'<li><a class="mobile-block {nodes[key]["kind"]}" href="{page_link(nodes[key]["link"])}">'
        f'{app_icon(nodes[key]["kind"])}<strong>{escape(nodes[key]["label"])}</strong><span>{escape(nodes[key]["detail"])}</span>'
        f'<span class="mobile-block-arrow" aria-hidden="true">→</span></a></li>'
        for key in ordered
    )
    connections = "".join(
        f'<li><a href="{page_link(nodes[e["source"]]["link"])}">{escape(nodes[e["source"]]["label"])}</a>'
        f'<span class="connection-label">{escape(e["label"])} →</span>'
        f'<a href="{page_link(nodes[e["target"]]["link"])}">{escape(nodes[e["target"]]["label"])}</a></li>'
        for e in diagram["edges"]
    )
    return f"""<section class="mobile-only mobile-map" id="mobile-blocks" aria-label="Touch-friendly architecture map">
<details open><summary>Architecture blocks <span>{len(nodes)}</span></summary>
<ul class="mobile-grid">{cards}</ul></details>
<details class="mobile-connections"><summary>Connections and data flow</summary><ul>{connections}</ul></details>
<div class="mobile-diagram-actions"><a href="diagrams/{page["id"]}.svg">Open full SVG</a><a href="#contents">Read page sections</a></div>
</section>"""


def html_page(page, data, svg):
    pid = page["id"]
    nav = "".join(
        f'<li><a {current_attr(p["id"], pid)} href="{page_link(p["id"])}">{escape(p["title"])}</a></li>'
        for p in data["pages"]
    )
    legend = "".join(
        f'<span class="legend {kind}"><i></i>{label}</span>' for kind, (_, _, label) in COLORS.items()
    )
    toc = "".join(f'<li><a href="#{s["id"]}">{escape(s["title"])}</a></li>' for s in page["sections"])
    blocks = "".join(f'<li><a href="{page_link(n["link"])}">{escape(n["label"])}</a><span>{escape(n["detail"])}</span></li>'
                     for n in page["diagram"]["nodes"])
    sections = "".join(f'<section id="{s["id"]}"><h2>{escape(s["title"])}</h2>' +
                       "".join(f"<p>{escape(paragraph)}</p>" for paragraph in s["paragraphs"]) + "</section>"
                       for s in page["sections"])
    refs = "".join(f'<li><a href="{REPOSITORY}/blob/main/{escape(ref)}"><code>{escape(ref)}</code></a></li>'
                   for ref in page["references"])
    idx = data["pages"].index(page)
    prev = data["pages"][idx-1] if idx else None
    nxt = data["pages"][idx+1] if idx+1 < len(data["pages"]) else None
    pager = "".join(f'<a href="{page_link(p["id"])}">{label}{escape(p["title"])}</a>'
                    for p, label in ((prev, "Previous: "), (nxt, "Next: ")) if p)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#f5f7fb">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="manifest" href="app.webmanifest">
<link rel="apple-touch-icon" href="icons/gaica-180.png">
<title>{escape(page["title"])} | GAICA Architecture</title>
<link rel="stylesheet" href="{stylesheet_href()}">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="mobile-only mobile-topbar">
<a class="mobile-brand" href="index.html">{app_icon("back")}<span>GAICA</span></a>
<span class="mobile-page-title">{escape(page["title"].split(" · ", 1)[-1])}</span>
</div>
<div class="layout">
<aside><a class="brand" href="index.html">GAICA<span>Architecture atlas · v{data["version"]}</span></a>
<nav aria-label="Architecture components"><ul>{nav}</ul></nav>
<a class="repo" href="{REPOSITORY}">Project repository</a>
</aside>
<main id="main">
<header><p class="eyebrow"><a href="index.html">Architecture atlas</a> / {escape(pid.replace("-", " "))}</p>
<h1>{escape(page["title"])}</h1><p class="lead">{escape(page["lead"])}</p></header>
{mobile_map(page)}
<figure class="{pid}"><div class="diagram" tabindex="0" aria-label="Scrollable interactive architecture diagram">{inline_svg(svg)}</div>
<figcaption>Select any block to open its documentation. On narrow screens, use the touch-friendly block map or open the full SVG.
<div class="legend-row">{legend}</div>
<div class="downloads"><a href="diagrams/{pid}.svg">Open standalone SVG</a> <a href="diagrams/{pid}.dot">Edit Graphviz source</a> <a href="{REPOSITORY}/blob/main/docs/architecture/{page_link(pid, "md")}">GitHub Markdown version</a></div>
</figcaption></figure>
<details class="block-list"><summary>Diagram block links (text alternative)</summary><ul>{blocks}</ul></details>
<nav class="contents" id="contents" aria-label="On this page"><h2>On this page</h2><ul>{toc}</ul></nav>
{sections}
<section id="sources"><h2>Implementation and further reading</h2><p>Inspect the actual implementation and documented constraints in the repository.</p><ul class="sources">{refs}</ul></section>
<nav class="pager" aria-label="Next and previous components">{pager}</nav>
<footer>GAICA architecture atlas · v{data["version"]} · generated from the checked-in documentation source.</footer>
</main></div>
<nav class="mobile-only app-tabs" aria-label="Mobile app navigation">
<a class="app-tab" {current_attr("index", pid)} href="index.html">{app_icon("home")}<span>Atlas</span></a>
<a class="app-tab" href="#mobile-blocks">{app_icon("blocks")}<span>Blocks</span></a>
<a class="app-tab" href="#contents">{app_icon("read")}<span>Read</span></a>
<details class="mobile-menu">
<summary class="app-tab">{app_icon("menu")}<span>Chapters</span></summary>
<div class="chapter-sheet"><div class="sheet-handle" aria-hidden="true"></div><h2>Chapters</h2>
<nav aria-label="Mobile architecture components"><ul>{nav}</ul><a class="mobile-repository" href="{REPOSITORY}">Project repository</a></nav>
</div></details>
</nav>
</body></html>
"""


def markdown_page(page, data):
    pid = page["id"]
    lines = [f'# {page["title"]}', "", page["lead"], "",
             "[Architecture atlas](README.md) · [Interactive HTML](" + page_link(pid) + ") · "
             f"[Standalone SVG](diagrams/{pid}.svg) · [Graphviz DOT](diagrams/{pid}.dot)", "",
             f'![{page["title"]} block diagram](diagrams/{pid}.svg)', "",
             "**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. "
             "GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:", ""]
    lines += [f'- [{n["label"]}]({page_link(n["link"], "md")}) — {n["detail"]}' for n in page["diagram"]["nodes"]]
    for s in page["sections"]:
        lines += ["", f'<a id="{s["id"]}"></a>', f'## {s["title"]}', ""]
        lines += [part for paragraph in s["paragraphs"] for part in (paragraph, "")]
    lines += ["## Implementation and further reading", ""]
    lines += [f"- [{ref}](../../{ref})" for ref in page["references"]]
    if pid == "index":
        lines += ["", "## All component guides", ""]
        lines += [f'- [{p["title"]}]({page_link(p["id"], "md")})' for p in data["pages"] if p["id"] != "index"]
        lines += ["", "## Open the interactive portal", "",
                  "Download or clone the repository, then open `docs/architecture/index.html` in a browser. "
                  "Alternatively serve the docs folder locally:", "", "```bash", "python3 -m http.server 8000 --directory docs", "```", "",
                  "Then open [http://localhost:8000/architecture/](http://localhost:8000/architecture/). "
                  "The portal is also ready for static hosting (for GitHub Pages, select main /docs as the publishing source if available). "
                  "No JavaScript, network requests or backend are necessary for the diagrams. "
                  "For maintenance, edit `source/atlas.json` and run `python3 tools/build_architecture_docs.py` from the repository root. "
                  "Graphviz dot is required to regenerate the SVGs, not to read them. "
                  "Run the same command with `--check` to verify outputs with the same Graphviz version."]
    return "\n".join(lines).rstrip() + "\n"


def generate(data):
    for page in data["pages"]:
        pid = page["id"]
        dot = dot_source(page)
        svg = render_svg(dot, page)
        yield ATLAS / "diagrams" / (pid + ".dot"), dot
        yield ATLAS / "diagrams" / (pid + ".svg"), svg
        yield ATLAS / page_link(pid), html_page(page, data, svg)
        yield ATLAS / page_link(pid, "md"), markdown_page(page, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare generated files with checked-in files")
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    validate(data)
    count, drift = 0, []
    for path, content in generate(data):
        count += 1
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                drift.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    if drift:
        print("Regeneration required:\n" + "\n".join(drift), file=sys.stderr)
        return 1
    print(f"{'Verified' if args.check else 'Generated'} {count} atlas files ({len(data['pages'])} pages).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
