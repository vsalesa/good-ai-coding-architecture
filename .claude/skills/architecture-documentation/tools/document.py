"""Shared documentation shell and full-text sections for every GDE project."""
from html import escape


def esc(value):
    return escape(str(value), quote=True)


def chapter_nav(model, node, nodes):
    root = model["root"]
    active = node["id"]
    chapter = active
    while nodes[chapter]["parent"] not in (None, root):
        chapter = nodes[chapter]["parent"]
    entries = [nodes[root], *(n for n in nodes.values() if n["parent"] == root)]
    links = []
    for item in entries:
        key = item["id"]
        current = ' aria-current="page"' if key == chapter else ""
        links.append(f'<li><a data-chapter href="{key}.html#structure"{current}>{esc(item["name"])}</a></li>')
    return ('<nav aria-label="Architecture chapters"><ul>' + "".join(links) + '</ul></nav>')


def shell(model, node, nodes, content):
    nav = chapter_nav(model, node, nodes)
    return ('<a class="skip" href="#main">Skip to content</a>'
            '<header class="mobile-header"><button type="button" class="menu-trigger" '
            'aria-controls="chapter-drawer" aria-label="Open chapters">☰</button>'
            f'<strong>{esc(model["title"])}</strong></header>'
            '<dialog id="chapter-drawer" aria-label="Architecture chapters">'
            '<div class="drawer-header"><strong>Architecture</strong>'
            '<button type="button" class="drawer-close" aria-label="Close chapters">×</button></div>'
            + nav + '</dialog><div class="documentation-layout"><aside class="chapter-sidebar">'
            f'<a class="brand" data-chapter href="{model["root"]}.html#structure">{esc(model["title"])}</a>'
            + nav + '</aside><main id="main">' + content + '</main></div>')


def example(text):
    if not text:
        return ""
    return ('<div class="practical-example"><strong>Practical example</strong>'
            + f'<p>{esc(text)}</p></div>')


def reader(node):
    sections = node.get("sections", [])
    if not sections:
        return ""
    toc = "".join(f'<li><a href="#doc-{s["id"]}">{esc(s["title"])}</a></li>' for s in sections)
    body = "".join(f'<section class="doc-section" id="doc-{s["id"]}"><h2>{esc(s["title"])}</h2>'
                   + "".join(f'<p>{esc(p)}</p>' for p in s["paragraphs"]) + example(s.get("example")) + '</section>' for s in sections)
    return ('<article class="reader" id="read"><nav class="contents" aria-label="On this page">'
            '<h2>On this page</h2><ul>' + toc + '</ul></nav>' + body + '</article>')


def related_sections(node, nodes):
    links = []
    for link in node.get("related_sections", []):
        target = nodes[link["component"]]
        section = next(s for s in target["sections"] if s["id"] == link["section"])
        links.append(f'<li><a href="{target["id"]}.html#doc-{section["id"]}">'
                     f'{esc(target["name"])} — {esc(section["title"])}</a></li>')
    return ('<nav class="related-sections" aria-label="Related documentation">'
            '<h2>Read in context</h2><ul>' + "".join(links) + '</ul></nav>') if links else ""
