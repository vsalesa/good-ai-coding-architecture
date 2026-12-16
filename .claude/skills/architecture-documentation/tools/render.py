"""Deterministic HTML renderer: no agent-supplied executable markup or styling."""
from html import escape
from urllib.parse import quote
from document import shell, reader, example, related_sections

LABELS = {"human": "Human", "agent": "Agent / LLM", "knowledge": "Knowledge",
          "engine": "Deterministic engine", "artifact": "Artifact / state",
          "gate": "Verification / gate", "external": "External integration"}


def esc(value):
    return escape(str(value), quote=True)


def href(key, mode):
    return key + ".html#" + mode


def card(node, mode):
    key = node["id"]
    marker = f' data-node="{key}"' if mode == "flow" else ""
    return (f'<a class="architecture-card {node["type"]} {node["status"]}" href="{href(key, mode)}"{marker}>'
            f'<strong>{esc(node["name"])}</strong><span>{esc(node["description"])}</span>'
            f'<small>{LABELS[node["type"]]} · {node["status"]} ↗</small></a>')


def row(members, nodes, mode):
    return '<div class="card-row">' + "".join(card(nodes[key], mode) for key in members) + '</div>'


def structure(node, nodes):
    return "".join(f'<section class="layer" id="{layer["id"]}"><h2><a href="#{layer["id"]}">'
                   f'{esc(layer["name"])}</a></h2>' + row(layer["members"], nodes, "structure") + '</section>'
                   for layer in node["layers"])


def flow(node, nodes):
    rows = "".join(row(members, nodes, "flow") for members in node["flow"]["rows"])
    edges = "".join(f'<li data-source="{edge["source"]}" data-target="{edge["target"]}" data-label="{esc(edge["label"])}">'
                    f'<a href="{href(edge["source"], "flow")}">{esc(nodes[edge["source"]]["name"])}</a>'
                    f' <span>{esc(edge["label"])} →</span> '
                    f'<a href="{href(edge["target"], "flow")}">{esc(nodes[edge["target"]]["name"])}</a></li>'
                    for edge in node["flow"]["edges"])
    return ('<div class="flow-graph"><svg class="flow-lines" aria-hidden="true"></svg>' + rows
            + '</div><details open class="edge-list"><summary>Directed transitions</summary><ol>'
            + edges + '</ol></details>')


def page(model, node, nodes, source_prefix):
    ancestors = []
    parent = node["parent"]
    while parent is not None:
        ancestors.append(nodes[parent])
        parent = nodes[parent]["parent"]
    crumbs = "".join(f'<a href="{href(n["id"], "structure")}">{esc(n["name"])}</a> / ' for n in reversed(ancestors))
    refs = "".join(f'<li><a href="{esc(source_prefix + quote(ref, safe="/"))}">{esc(ref)}</a></li>'
                   for ref in node["sources"])
    views = ""
    if "layers" in node:
        views = ('<nav class="tabs" aria-label="Diagram perspective"><a href="#structure">Structure</a>'
                 '<a href="#flow">Flow</a></nav><section id="structure" class="view">'
                 + '<button type="button" class="export-svg" data-export="structure">Download structure SVG</button>'
                 + '<div class="structure-diagram">' + structure(node, nodes) + '</div></section><section id="flow" class="view">'
                 + '<button type="button" class="export-svg" data-export="flow">Download flow SVG</button>'
                 + flow(node, nodes) + '</section>')
    else:
        views = '<span id="structure"></span><span id="flow"></span>'
    title = esc(node["name"])
    read = reader(node)
    if read and "layers" in node:
        views = views.replace('<a href="#flow">Flow</a></nav>', '<a href="#flow">Flow</a><a href="#read">Read</a></nav>', 1)
    content = (f'<nav class="breadcrumbs" aria-label="Breadcrumbs">{crumbs}{title}</nav>'
               f'<h1>{title}</h1><p>{esc(node["description"])}</p>'
               f'<p class="meta">{LABELS[node["type"]]} · {node["status"]}</p>{views}{example(node.get("example"))}{related_sections(node, nodes)}{read}'
               f'<section class="source-references"><h2>Source references</h2><ul>{refs}</ul></section>')
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title} | {esc(model["title"])}</title><link rel="stylesheet" href="atlas.css">'
            '<script src="flow-layout.js" defer></script><script src="svg-export.js" defer></script><script src="atlas.js" defer></script></head><body>'
            + shell(model, node, nodes, content) + '</body></html>\n')


def markdown(model, nodes):
    lines = ["# " + model["title"], ""]
    for node in nodes.values():
        lines += ["## " + node["name"], "", node["description"], "",
                  f'[{node["status"]} · Open interactive detail]({href(node["id"], "structure")})', ""]
        if node.get("example"):
            lines += ["**Practical example:** " + escape(node["example"], quote=False), ""]
        for link in node.get("related_sections", []):
            target = nodes[link["component"]]
            section = next(s for s in target["sections"] if s["id"] == link["section"])
            lines += [f'[Read in context: {target["name"]} — {section["title"]}]({target["id"]}.html#doc-{section["id"]})', "" ]
        for layer in node.get("layers", []):
            lines += ["### " + layer["name"], ""]
            lines += [f'- [{nodes[key]["name"]}]({href(key, "structure")}) — {nodes[key]["description"]}'
                      for key in layer["members"]]
            lines += [""]
        for edge in node.get("flow", {}).get("edges", []):
            lines += [f'- {nodes[edge["source"]]["name"]} → {nodes[edge["target"]]["name"]}: {edge["label"]}']
        for section in node.get("sections", []):
            lines += ["", "### " + section["title"], "", *section["paragraphs"]]
            if section.get("example"):
                lines += ["", "**Practical example:** " + escape(section["example"], quote=False)]
        lines += [""]
    return "\n".join(lines)
