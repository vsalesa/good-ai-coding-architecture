"""Project the existing canonical GAICA atlas into the generic GDE contract."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/architecture/source"
TOOL = ROOT / ".claude/skills/architecture-documentation/tools"
sys.path.insert(0, str(TOOL))
from generate import generate, unique_object


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def flow_rows(order, edges):
    """Stable longest-path ranks after excluding DFS feedback edges from ranking.

    All original edges, including cycles, are still rendered and documented.
    """
    children = {key: [] for key in order}
    for edge in edges:
        children[edge["source"]].append(edge["target"])
    visiting, visited, forward, finish = set(), set(), set(), []

    def visit(key):
        if key in visited:
            return
        visiting.add(key)
        for target in children[key]:
            if target not in visiting:
                forward.add((key, target))
                visit(target)
        visiting.remove(key)
        visited.add(key)
        finish.append(key)

    for key in order:
        visit(key)
    ranks = dict.fromkeys(order, 0)
    for key in reversed(finish):
        for target in children[key]:
            if (key, target) in forward:
                ranks[target] = max(ranks[target], ranks[key] + 1)
    return [[key for key in order if ranks[key] == level]
            for level in sorted(set(ranks.values()))]


def build_model(atlas, layout):
    pages = {p["id"]: p for p in atlas["pages"]}
    if layout["schema_version"] != 1 or set(layout["layers"]) != pages.keys():
        raise ValueError("GDE layout must cover every atlas chapter")
    overview = pages["index"]["diagram"]["nodes"]
    root_map = layout["overview_components"]
    if set(root_map) != {n["id"] for n in overview}:
        raise ValueError("Overview component mapping is incomplete")
    if len(set(root_map.values())) != len(root_map) or not (pages.keys() - {"index"}) <= set(root_map.values()):
        raise ValueError("Overview must reference every chapter exactly once")
    local = {p["id"] + "/" + n["id"]: n for p in pages.values() for n in p["diagram"]["nodes"]}
    aliases = layout["shared_nodes"]
    if not set(aliases) <= local.keys() or not set(aliases.values()) <= local.keys():
        raise ValueError("Unknown shared component")

    def identity(key, seen=()):
        if key in seen:
            raise ValueError("Cyclic shared component alias")
        if key in aliases:
            return identity(aliases[key], (*seen, key))
        pid, nid = key.split("/")
        return root_map[nid] if pid == "index" else pid + "-" + nid

    def sources(pid):
        page = pages[pid]
        guide = "README.md" if pid == "index" else pid + ".md"
        return list(dict.fromkeys(["docs/architecture/" + guide, *page["references"]]))

    components = {}
    root_kind = {root_map[n["id"]]: n["kind"] for n in overview}
    for pid, page in pages.items():
        components[pid] = dict(id=pid, name=re.sub(r"^\d+\s*·\s*", "", page["title"]),
                               description=page["lead"], type=root_kind.get(pid, "engine"),
                               status="implemented", parent=None if pid == "index" else "index",
                               sources=sources(pid), sections=page["sections"])
    for key, node in local.items():
        if key in aliases:
            continue
        pid = key.split("/")[0]
        cid = identity(key)
        if cid in pages:
            continue
        if cid in components:
            raise ValueError("Component identity collision: " + cid)
        target, _, anchor = node["link"].partition("#")
        relevant_sections = [section for section in pages[target]["sections"]
                             if not anchor or section["id"] == anchor]
        status = "reference" if pid == "agent-systems" and node["id"] not in {"gaica", "persist"} else "implemented"
        components[cid] = dict(id=cid, name=node["label"], description=node["detail"],
                               type=node["kind"], status=status, parent=pid,
                               sources=sources(target), sections=relevant_sections,
                               related_sections=[{"component": target, "section": section["id"]}
                                                 for section in relevant_sections])

    for pid, page in pages.items():
        diagram = page["diagram"]
        order = [identity(pid + "/" + n["id"]) for n in diagram["nodes"]]
        groups = layout["layers"][pid]
        listed = [nid for _, members in groups for nid in members]
        if len(set(listed)) != len(listed) or set(listed) != {n["id"] for n in diagram["nodes"]}:
            raise ValueError("Incomplete or overlapping structural layers: " + pid)
        layers = [dict(id=pid + "-layer-" + str(i + 1), name=name,
                       members=[identity(pid + "/" + nid) for nid in members])
                  for i, (name, members) in enumerate(groups)]
        edges = [dict(source=identity(pid + "/" + e["source"]),
                      target=identity(pid + "/" + e["target"]), label=e["label"])
                 for e in diagram["edges"]]
        components[pid].update(layers=layers, flow=dict(rows=flow_rows(order, edges), edges=edges))

    # Additional subsystems are maintained as semantic data, not generated markup.
    extension = layout.get("extensions", {})
    for node in extension.get("components", []):
        if node["id"] in components:
            raise ValueError("Extension identity collision: " + node["id"])
        components[node["id"]] = node
    for addition in extension.get("structural_references", []):
        layer = next(layer for layer in components[addition["parent"]]["layers"]
                     if layer["id"] == addition["layer"])
        layer["members"].extend(addition["members"])
    return dict(schema_version=1, title="GAICA Documentation Engine atlas", root="index",
                components=list(components.values()))


def attach_examples(atlas, layout, component_examples, section_examples):
    """Fail closed if any canonical component or authored section lacks its example."""
    atlas, layout = deepcopy(atlas), deepcopy(layout)
    authored = [*atlas["pages"], *(n for n in layout["extensions"]["components"]
                                  if n.get("sections"))]
    if set(section_examples) != {p["id"] for p in authored}:
        raise ValueError("Section example chapter coverage mismatch")
    for page in authored:
        examples = section_examples[page["id"]]
        if set(examples) != {s["id"] for s in page["sections"]}:
            raise ValueError("Section example coverage mismatch: " + page["id"])
        for section in page["sections"]:
            section["example"] = examples[section["id"]]
    model = build_model(atlas, layout)
    if set(component_examples) != {n["id"] for n in model["components"]}:
        raise ValueError("Component example coverage mismatch")
    for node in model["components"]:
        node["example"] = component_examples[node["id"]]
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/architecture/gde")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    model = attach_examples(read_json(SOURCE / "atlas.json"), read_json(SOURCE / "gde-layout.json"),
                            read_json(SOURCE / "gde-component-examples.json"),
                            read_json(SOURCE / "gde-section-examples.json"))
    files = generate(model, ROOT, args.output, "https://github.com/vsalesa/good-ai-coding-architecture/blob/main")
    if args.check:
        drift = [name for name, value in files.items() if not (args.output / name).is_file()
                 or (args.output / name).read_bytes() != value.encode("utf-8")]
        if drift:
            raise SystemExit("GDE generation drift: " + ", ".join(drift))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, value in files.items():
            (args.output / name).write_bytes(value.encode("utf-8"))
    print(f"GDE: {len(model['components'])} components, {len(files)} files")


if __name__ == "__main__":
    main()
