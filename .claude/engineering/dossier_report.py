"""Deterministic, paginated Markdown dossier generated from validated workflow data."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re

import plan_report
import tool_operations
from workflow_evidence import ARGUMENT_FIELDS
from automation_assessment import FIELDS, backlog

PAGE_SIZE = 8
FORMAT = 1
PAGE_NAME = re.compile(r"pages/[0-9]{3,}-[a-z0-9-]+\.md\Z")
DECISIONS = ("APPLY", "EVALUATE", "REJECT", "DEFER", "NOT_APPLICABLE")
CORE_SECTIONS = [
    ("architecture", "Current and proposed architecture",
     ("Current architecture (observed / evidence gaps)", "Proposed architecture (not implemented)")),
    ("baseline", "Measured baseline and audit", ("Measured BEFORE inventory",)),
    ("discovery", "Skills, discovery and specialist evidence",
     ("Skill discovery (performed before planning)", "Superpowers / specialist evidence")),
    ("selection", "Architecture choices and constraints",
     ("Options and constraints", "Selected architecture / design patterns", "Agent architecture research decisions")),
    ("execution", "Tooling and implementation sequence",
     ("Reproducible tooling selection", "Planned changes (not executed)")),
    ("validation", "Behavior contracts, verification and human review",
     ("Behavior preservation", "Testing design (planned, not executed)", "Targets (proposed, unmeasured until after implementation)", "Human review")),
]


@dataclass
class Page:
    slug: str
    title: str
    body: str
    kind: str = "core"
    group: str = ""
    candidate_ids: list[str] = field(default_factory=list)
    path: str = ""


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def hash_file(path):
    return hash_bytes(path.read_bytes())


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-") or "section"


def cell(value):
    return plan_report.cell(value)


def group_name(value):
    return value.replace("_", " ").replace("/", " / ")


def decision_summary(rows):
    counts = Counter(row["decision"] for row in rows)
    return ", ".join(f"{key}: {counts[key]}" for key in DECISIONS if counts[key]) or "No candidates"


def sections(plan, before):
    """Reuse the legacy renderer's controlled section headings without duplicating visuals."""
    chunks = {}
    current = None
    for line in plan_report.render(plan, before).splitlines():
        if line.startswith("## "):
            current = line[3:]
            if current in chunks:
                raise ValueError(f"Duplicated report section: {current}")
            chunks[current] = [line, ""]
        elif current is not None:
            chunks[current].append(line)
    recognized = {name for _, _, names in CORE_SECTIONS for name in names}
    if unexpected := chunks.keys() - recognized:
        raise ValueError(f"Unmapped report sections: {sorted(unexpected)}")
    return chunks


def execution_details(plan, policy):
    return "\n".join(["## Executable sequence", "",
        *plan_report.table(["Step", "Operations", "Checks"],
            [[s["id"], ", ".join(s.get("operation_ids", [])), ", ".join(s["check_ids"])]
             for s in plan["changes"]]),
        "## Approved executable command definitions", "",
        *plan_report.table(["Role", "ID", "Command / declarative recipe", "Timeout (s)"],
            [[role, c["id"], json.dumps(tool_operations.preview(c)), c.get("timeout", 120)]
             for role in ("operations", "commands") for c in policy.get(role, [])])])


def candidate_body(rows, ownership=None):
    ownership = ownership or {}
    lines = []
    for row in rows:
        lines.extend([f"## {cell(row['candidate'])} — {cell(row['decision'])}", "",
                      f"**Candidate ID:** `{cell(row['id'])}` · **Catalogue:** {cell(row['reference'])}", "",
                      f"**Decision ownership:** {cell(ownership.get('candidate:' + row['id'], 'Legacy full dossier review'))}", "",
                      f"**Source:** {cell(row['source'])}", "",
                      f"**Reason:** {cell(row['reason'])}", "",
                      f"**Next action:** {cell(row['next_action']) or 'Not required by disposition'}", "",
                      "### Structured argument", "",
                      f"- **Basis:** {cell(row['argument']['basis'])}",
                      *[f"- **{key.replace('_', ' ').capitalize()}:** {cell(row['argument'][key])}"
                        for key in ARGUMENT_FIELDS if key in row["argument"]], "", "### Verified initial evidence", ""])
        if not row["evidence"]:
            lines.extend(["No original file anchor required for this greenfield decision. Review the argument above.", ""])
        for anchor in row["evidence"]:
            receipt = anchor["receipt"]
            location = (f'{anchor["path"]}:{anchor["start_line"]}-{anchor["end_line"]}'
                        if anchor["kind"] == "lines" else anchor["path"])
            lines.extend([f"- **{cell(location)}** — {cell(anchor['observation'])}",
                          f"  - Original file SHA-256: `{receipt['file_sha256']}`",
                          f"  - Size: {receipt['size_bytes']} bytes"])
            if anchor["kind"] == "lines":
                lines.extend([f"  - Original file lines: {receipt['line_count']}",
                              f"  - Exact span SHA-256: `{receipt['span_sha256']}`"])
            else:
                lines.append(f"  - Whole-file evidence limitation: {cell(receipt['limitation'])}")
        automation = row["automation"]
        lines.extend(["", "### Automation / progressive persistence", "",
                      f"- **Status:** {cell(automation['status'])}",
                      f"- **Disposition:** {cell(automation['decision'])}",
                      f"- **Existing tool:** {cell(automation['existing_tool']) or 'None established'}",
                      f"- **Reason:** {cell(automation['reason'])}"])
        if automation["proposal"]:
            lines.extend([f"- **Proposed artifact:** {cell(automation['proposal']['artifact_type'])}",
                          *[f"- **{key.replace('_',' ').capitalize()}:** {cell(automation['proposal'][key])}"
                            for key in FIELDS]])
        lines.extend(["", "---", ""])
    return "\n".join(lines)


def automation_body(evaluations, pages):
    proposals = backlog(evaluations)
    counts = Counter(r["automation"]["decision"] for r in evaluations)
    ids = {r["id"] for r in proposals}
    lines = ["All options were assessed for existing deterministic tools or progressive persistence.", "",
             *plan_report.chart("Automation/persistence dispositions", dict(counts)),
             "## Proposed reusable capability backlog", "",
             "Proposals are hypotheses, not implementations or evidence of autonomy. Retain the approved human gate "
             "until controlled fixtures, regression checks and promotion criteria pass.", "",
             f"{len(proposals)} proposals. Full contracts and promotion criteria are on these candidate pages:", ""]
    for page in pages:
        count = len(set(page.candidate_ids) & ids)
        if count:
            lines.append(f"- [{cell(page.title)}]({Path(page.path).name}) — {count} persistence proposals")
    if not proposals:
        lines.append("No persistence proposals selected.")
    return "\n".join(lines)


def review_pages(review):
    if review is None:
        return []
    config = review["config"]
    owners = Counter(row["owner"] for row in review["decisions"])
    overview = "\n".join(["## Decision ownership policy", "",
        f"**Mode: {cell(config['mode'])}** — {owners['HUMAN_REVIEW']} explicit human decisions; "
        f"{owners['AGENT_DELEGATED']} delegated proposals.", "",
        "Delegation authorizes a design recommendation, not execution; exact sealed human approval is still required.",
        "The complete ledger, including every delegated proposal and its evidence, is in bundle.json.", "",
        *plan_report.table(["Category", "Effective decision", "Non-delegable reason"],
            [[key, value, config["non_delegable"].get(key, "")] for key, value in config["effective"].items()]),
        "## Required human questions", "",
        "Review the following pages and acknowledge each required decision ID. A rejection requires revising the plan and resealing.",
        "Human review acknowledges the exact proposal, not merely the category or its label.", ""])
    pages = [Page("decision-policy", "Decision policy and delegation summary", overview, "decision_review")]
    required = [row for row in review["decisions"] if row["owner"] == "HUMAN_REVIEW"]
    for offset in range(0, len(required), PAGE_SIZE):
        rows = required[offset:offset + PAGE_SIZE]
        lines = []
        for row in rows:
            lines.extend([f"## {cell(row['label'])}", "",
                f"- **Decision ID:** `{cell(row['id'])}`",
                f"- **Category:** {cell(row['category'])}",
                f"- **Proposed choice:** {cell(json.dumps(row['choice'], ensure_ascii=False))}",
                f"- **Evidence / rationale:** {cell(json.dumps(row['evidence'], ensure_ascii=False))}", "",
                "Review this exact choice; approve it or return the plan for revision.", ""])
        pages.append(Page("decision-questions", f"Human decision questions — part {offset // PAGE_SIZE + 1}",
                          "\n".join(lines), "decision_review"))
    return pages


def paginate(plan, before, evaluations, policy, review=None):
    chunks = sections(plan, before)
    pages = []
    for key, title, names in CORE_SECTIONS:
        body = "\n".join("\n".join(chunks[name]) for name in names if name in chunks)
        if key == "execution":
            body += "\n" + execution_details(plan, policy)
        pages.append(Page(key, title, body))
    pages.extend(review_pages(review))
    ownership = {r["id"]: r["owner"] for r in review["decisions"]} if review is not None else {}
    automation = Page("automation-backlog", "Progressive automation and persistence backlog", "")
    pages.append(automation)
    directory = Page("candidate-directory", "Candidate research directory", "", "directory")
    pages.append(directory)
    grouped = defaultdict(list)
    for row in evaluations:
        grouped[row["group"]].append(row)
    for group, rows in grouped.items():
        total = (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE
        for offset in range(0, len(rows), PAGE_SIZE):
            part = rows[offset:offset + PAGE_SIZE]
            ordinal = offset // PAGE_SIZE + 1
            title = f"{group_name(group)} — part {ordinal}/{total}"
            body = f"**{len(part)} candidates · {decision_summary(part)}**\n\n" + candidate_body(part, ownership)
            pages.append(Page(slug(group), title, body, "candidates", group, [r["id"] for r in part]))
    for number, page in enumerate(pages, 1):
        page.path = f"pages/{number:03d}-{page.slug}.md"
    automation.body = automation_body(evaluations, pages)
    links = []
    for group, rows in grouped.items():
        listed = [p for p in pages if p.group == group]
        links.extend([f"## {cell(group_name(group))}", "",
                      f"{len(rows)} options · {decision_summary(rows)}", "",
                      *[f"- [{cell(p.title)}]({Path(p.path).name}) — {len(p.candidate_ids)} options" for p in listed], ""])
    directory.body = "\n".join(["Browse by family. Each page contains at most "
                               f"{PAGE_SIZE} decisions, with its argument and original evidence together.", "", *links])
    return pages


def excluded_section(excluded):
    """Groups skipped by declared intent stay visible to the approving human."""
    if not excluded:
        return []
    return ["## Excluded by declared intent", "",
            *plan_report.table(["Group", "Candidates", "Reason"],
                               [(cell(group_name(row["group"])), row["candidates"], cell(row["reason"]))
                                for row in excluded]), ""]


def index_markdown(plan, before, evaluations, pages, excluded=()):
    core = [p for p in pages if p.kind != "candidates"]
    metrics = before["metrics"]
    counts = Counter(row["decision"] for row in evaluations)
    covered = sum(bool(r["evidence"]) for r in evaluations)
    return "\n".join([plan_report.MARKER, f"# {cell(plan['title'])}", "",
        "**Status: PROPOSED — human approval required before implementation.**", "",
        f"Mode: {cell(plan['mode'])} | Architecture: {cell(plan['architecture'])} | Scaffold: {cell(plan['scaffold'])}", "",
        f"Goal: {cell(plan['goal'])}", "",
        "## Executive summary", "",
        *plan_report.table(["Measure", "Value"], [
            ("Candidate decisions and structured arguments", f"{len(evaluations)}/{len(evaluations)}"),
            ("Candidates with original file anchors", covered),
            ("Original file citations", sum(len(r["evidence"]) for r in evaluations)),
            ("Planned implementation slices", len(plan["changes"])),
            ("Scanned source files before", metrics["scanned_files"]),
            ("Effective blocking findings before", metrics["effective_blocking_findings"]),
            ("Report pages (including this index)", len(pages) + 1)]),
        *plan_report.chart("Disposition of all researched options", dict(counts)),
        *excluded_section(excluded),
        "## Read the dossier", "",
        *[f"- [{cell(page.title)}]({page.path})" for page in core], "",
        f"The research directory links to all {sum(p.kind == 'candidates' for p in pages)} candidate pages, "
        f"grouped by family (at most {PAGE_SIZE} options per page). Each page displays a decision alongside its argument and file receipts.",
        "", "## Approval", "",
        "Review the entire linked dossier, including candidate evidence and the executable plan. "
        "The sealed bundle pins every page by SHA-256. Missing, added or altered pages invalidate approval. "
        "No generator, source edit or implementation may start on the basis of this index alone.", ""])


def render(plan, before, evaluations, policy, review=None, excluded=()):
    """Pure rendering: stable order, complete coverage, no LLM or external dependencies."""
    pages = paginate(plan, before, evaluations, policy, review)
    result = {"report.md": index_markdown(plan, before, evaluations, pages, excluded)}
    entries = []
    for idx, page in enumerate(pages):
        nav = ["[Contents](../report.md)"]
        if idx:
            nav.append(f"[Previous]({Path(pages[idx-1].path).name})")
        if idx + 1 < len(pages):
            nav.append(f"[Next]({Path(pages[idx+1].path).name})")
        nav_link = " · ".join(nav)
        result[page.path] = "\n".join([f"# {cell(page.title)}", "",
            f"Page {idx+2} of {len(pages)+1} · {nav_link}", "", page.body, "", nav_link, ""])
        entries.append({"path": page.path, "kind": page.kind, "title": page.title, "group": page.group,
                        "candidate_ids": page.candidate_ids, "sha256": hash_bytes(result[page.path].encode())})
    manifest = {"format": FORMAT, "page_size": PAGE_SIZE,
                "index_sha256": hash_bytes(result["report.md"].encode()), "pages": entries}
    return result, manifest


def write_dossier(report, plan, before, evaluations, policy, review=None, excluded=()):
    files, manifest = render(plan, before, evaluations, policy, review, excluded)
    directory = report.parent
    page_dir = directory / "pages"
    if any(p.is_symlink() for p in (directory, page_dir, report)):
        raise ValueError("Report directory or index is a symlink")
    page_dir.mkdir(parents=True, exist_ok=True)
    # No stale pages from a failed/retried seal.
    for path in page_dir.iterdir():
        if path.is_symlink() or not path.is_file() or not PAGE_NAME.fullmatch(f"pages/{path.name}"):
            raise ValueError("Unexpected report page artifact")
        path.unlink()
    for name, content in files.items():
        (directory / name).write_bytes(content.encode("utf-8"))
    return manifest


def actual_hashes(report):
    """Read only this task's index and immediate pages; reject symlinked artifacts."""
    folder = report.parent / "pages"
    if report.is_symlink() or report.parent.is_symlink() or folder.is_symlink():
        raise ValueError("Symlinked report artifact")
    if not report.is_file() or not folder.is_dir():
        raise ValueError("Dossier index or pages missing")
    result = {"report.md": hash_file(report)}
    for path in sorted(folder.iterdir()):
        name = f"pages/{path.name}"
        if path.is_symlink() or not path.is_file() or not PAGE_NAME.fullmatch(name):
            raise ValueError("Unexpected dossier page artifact")
        result[name] = hash_file(path)
    return result


def verify(report, manifest, evaluations):
    if (not isinstance(manifest, dict) or manifest.get("format") != FORMAT
            or manifest.get("page_size") != PAGE_SIZE):
        raise ValueError("Paginated dossier manifest missing or invalid; reseal using current controller")
    expected = {"report.md": manifest["index_sha256"]}
    ids = []
    for page in manifest["pages"]:
        name = page["path"]
        if not PAGE_NAME.fullmatch(name) or name in expected:
            raise ValueError("Invalid or duplicate dossier page path")
        expected[name] = page["sha256"]
        candidate_ids = page["candidate_ids"]
        if page["kind"] == "candidates":
            if not 1 <= len(candidate_ids) <= PAGE_SIZE:
                raise ValueError("Invalid candidate pagination")
            ids.extend(candidate_ids)
        elif candidate_ids:
            raise ValueError("Unexpected candidate IDs in core page")
    grouped = defaultdict(list)
    for row in evaluations:
        grouped[row["group"]].append(row["id"])
    if ids != [identity for group in grouped.values() for identity in group]:
        raise ValueError("Dossier candidate coverage/order mismatch")
    if expected != actual_hashes(report):
        raise ValueError("Dossier page changed, missing or added; exact full report approval required")
