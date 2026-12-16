"""Versioned declarative contract for the GAICA Documentation Engine."""
import re
from pathlib import Path

TYPES = {"human", "agent", "knowledge", "engine", "artifact", "gate", "external"}
STATUSES = {"implemented", "in-progress", "planned", "reference"}
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]*\Z")
PLACEHOLDER = re.compile(r"(?:component(?: group)?|group|layer)\s+(?:\d+|x+)|tbd|todo|placeholder", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys()
            and obj.keys() <= set(required) | set(optional), "Invalid or unknown fields")


def name_key(value):
    return " ".join(value.casefold().split())


def meaningful(value):
    return isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER.fullmatch(value.strip())


def validate(model, project_root=None):
    fields(model, ("schema_version", "title", "root", "components"))
    require(type(model["schema_version"]) is int and model["schema_version"] == 1, "Unsupported model version")
    require(meaningful(model["title"]), "Missing title")
    require(isinstance(model["components"], list) and model["components"], "Missing components")
    nodes, names, groups = {}, set(), set()
    for node in model["components"]:
        fields(node, ("id", "name", "description", "type", "status", "parent", "sources"), ("layers", "flow", "sections", "example", "related_sections"))
        key, name = node["id"], node["name"]
        require(isinstance(key, str) and IDENTIFIER.fullmatch(key) and key not in nodes, "Duplicate or invalid ID")
        require(meaningful(name) and name_key(name) not in names, "Duplicate or placeholder name")
        require(meaningful(node["description"]), "Missing description: " + key)
        require(node["type"] in TYPES and node["status"] in STATUSES, "Invalid type or status")
        require(isinstance(node["sources"], list), "Invalid source list")
        require(node["status"] == "planned" or node["sources"], "Missing implementation evidence: " + key)
        for ref in node["sources"]:
            require(isinstance(ref, str) and all(part not in {"", ".", ".."} for part in ref.split("/"))
                    and "\\" not in ref and ":" not in ref, "Invalid source path")
            if project_root is not None:
                root = Path(project_root).resolve()
                candidate = root / ref
                require(candidate.is_file() and candidate.resolve().is_relative_to(root), "Missing or external source: " + ref)
        if "example" in node:
            require(meaningful(node["example"]), "Invalid component example: " + key)
        section_ids = set()
        require(isinstance(node.get("sections", []), list), "Invalid documentation sections")
        for section in node.get("sections", []):
            fields(section, ("id", "title", "paragraphs"), ("example",))
            if "example" in section:
                require(meaningful(section["example"]), "Invalid section example: " + key)
            sid = section["id"]
            require(isinstance(sid, str) and IDENTIFIER.fullmatch(sid) and sid not in section_ids,
                    "Invalid or duplicate documentation section ID")
            require(meaningful(section["title"]), "Missing section title")
            require(isinstance(section["paragraphs"], list) and section["paragraphs"]
                    and all(isinstance(p, str) and p.strip() for p in section["paragraphs"]),
                    "Missing documentation paragraphs")
            section_ids.add(sid)
        nodes[key] = node
        names.add(name_key(name))
    for node in nodes.values():
        related = node.get("related_sections", [])
        require(isinstance(related, list), "Invalid related section list")
        seen_links = set()
        for link in related:
            fields(link, ("component", "section"))
            target, section = link["component"], link["section"]
            require(isinstance(target, str) and target in nodes and target != node["id"], "Invalid related component")
            require(isinstance(section, str) and any(s["id"] == section for s in nodes[target].get("sections", [])), "Missing related section")
            require((target, section) not in seen_links, "Duplicate related section")
            seen_links.add((target, section))
    root = model["root"]
    require(isinstance(root, str) and root in nodes and nodes[root]["parent"] is None, "Invalid root")
    require("index" not in nodes or root == "index", "index is reserved for the atlas entrypoint")
    for key, node in nodes.items():
        parent, seen = node["parent"], {key}
        while parent is not None:
            require(isinstance(parent, str) and parent in nodes and parent not in seen, "Invalid ownership or cycle")
            seen.add(parent)
            parent = nodes[parent]["parent"]
        require(root in seen, "Orphan component: " + key)
        children = {i for i, n in nodes.items() if n["parent"] == key}
        require(("layers" in node) == ("flow" in node), "Both views required")
        if "layers" not in node:
            require(not children, "Terminal node has children")
            continue
        require(isinstance(node["layers"], list) and node["layers"], "Missing structural layers")
        placed = set()
        for layer in node["layers"]:
            fields(layer, ("id", "name", "members"))
            gid, title = layer["id"], layer["name"]
            require(isinstance(gid, str) and IDENTIFIER.fullmatch(gid) and gid not in groups and gid not in nodes, "Duplicate or invalid layer ID")
            require(meaningful(title) and name_key(title) not in names, "Duplicate or placeholder layer name")
            require(isinstance(layer["members"], list) and layer["members"], "Empty layer")
            for member in layer["members"]:
                require(isinstance(member, str) and member in nodes and member != key and member not in placed, "Invalid structural reference")
                placed.add(member)
            names.add(name_key(title))
            groups.add(gid)
        require(children <= placed, "Missing owned component in structure")
        flow = node["flow"]
        fields(flow, ("rows", "edges"))
        require(isinstance(flow["rows"], list) and flow["rows"] and isinstance(flow["edges"], list), "Invalid flow")
        active = set()
        for row in flow["rows"]:
            require(isinstance(row, list) and row, "Empty flow row")
            for member in row:
                require(isinstance(member, str) and member in placed and member not in active, "Invalid flow node")
                active.add(member)
        edges = set()
        for edge in flow["edges"]:
            fields(edge, ("source", "target", "label"))
            require(isinstance(edge["source"], str) and isinstance(edge["target"], str)
                    and edge["source"] in active and edge["target"] in active
                    and meaningful(edge["label"]), "Invalid flow edge")
            signature = (edge["source"], edge["target"], name_key(edge["label"]))
            require(signature not in edges, "Duplicate flow edge")
            edges.add(signature)
    return nodes
