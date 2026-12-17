"""Exercise both GDE perspectives in desktop and mobile browsers."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from test_mobile_atlas import QuietHandler, capture

ROOT = Path(__file__).resolve().parents[2]


def assert_svg_export(page, mode, base, check_download):
    from xml.etree import ElementTree as ET

    ns = {"s": "http://www.w3.org/2000/svg"}
    expect(page.locator("#" + mode)).to_be_visible()
    expect(page.locator('.tabs a[href="#' + mode + '"]')).to_have_attribute("aria-current", "true")
    diagram = "#flow .flow-graph" if mode == "flow" else "#structure .structure-diagram"
    expect(page.locator(diagram)).to_be_visible()
    content = page.evaluate("(mode) => window.GDEExport.build(mode)", mode)
    root = ET.fromstring(content)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.find("s:title", ns) is not None
    assert float(root.attrib["width"]) > 0 and float(root.attrib["height"]) > 0
    assert not root.findall(".//s:script", ns)
    assert not root.findall(".//s:foreignObject", ns)
    links = root.findall(".//s:a", ns)
    assert len(links) == page.locator("#" + mode + " .architecture-card").count()
    assert all(link.attrib["href"].startswith(base) for link in links)
    assert all(link.findall("s:text", ns) for link in links)
    if mode == "flow":
        paths = root.findall(".//s:path[@data-edge]", ns)
        assert len(paths) == page.locator("#flow li[data-source]").count()
        assert all(path.attrib["marker-end"] == "url(#arrow)" for path in paths)
        assert len(root.findall(".//s:text[@data-edge-label]", ns)) == len(paths)
    if check_download:
        with page.expect_download() as downloaded:
            page.locator('[data-export="' + mode + '"]').click()
        download = downloaded.value
        assert download.suggested_filename.endswith("-" + mode + ".svg")
        assert ET.parse(download.path()).getroot().tag == root.tag


def scenario(engine, options, base, label):
    context = engine.new_context(**options)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base + "index.html#structure")
    expect(page.locator("#structure")).to_be_visible()
    expect(page.locator("#flow")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Structure overflow"
    if options.get("is_mobile"):
        expect(page.locator(".chapter-sidebar")).to_be_hidden()
        page.get_by_role("button", name="Open chapters").tap()
        expect(page.locator("#chapter-drawer")).to_be_visible()
        assert page.locator("#chapter-drawer a[data-chapter]").count() >= 19
        page.get_by_role("button", name="Close chapters").tap()
        expect(page.locator("#chapter-drawer")).to_be_hidden()
    else:
        expect(page.locator(".chapter-sidebar")).to_be_visible()
        assert page.locator(".chapter-sidebar nav a").count() >= 19
    expect(page.locator("#doc-contract")).to_contain_text("The harness researches alternatives")
    page.get_by_role("link", name="Read", exact=True).click()
    expect(page.locator("#structure")).to_be_hidden()
    expect(page.locator("#read")).to_be_visible()
    expect(page.locator("#doc-contract .practical-example")).to_be_visible()
    expect(page.locator("#doc-contract .practical-example")).to_contain_text("CSV export")
    page.get_by_role("link", name="Structure", exact=True).click()
    assert_svg_export(page, "structure", base, not options.get("is_mobile"))
    capture(page, label + "-gde-overview")
    page.locator('#structure a.architecture-card[href="gve.html#structure"]').click()
    expect(page).to_have_url(base + "gve.html#structure")
    expect(page.get_by_role("heading", name="Verification Engine", exact=True)).to_be_visible()
    structure_card = page.locator('#structure a.architecture-card[href="gve-evaluator.html#structure"]')
    style = structure_card.evaluate("(n) => {const s=getComputedStyle(n);return [s.backgroundColor,s.borderColor,s.borderRadius,s.padding,s.fontFamily]}")
    page.get_by_role("link", name="Flow", exact=True).click()
    expect(page.locator("#flow")).to_be_visible()
    expect(page.locator("#structure")).to_be_hidden()
    flow_card = page.locator('#flow a.architecture-card[href="gve-evaluator.html#flow"]')
    assert style == flow_card.evaluate("(n) => {const s=getComputedStyle(n);return [s.backgroundColor,s.borderColor,s.borderRadius,s.padding,s.fontFamily]}")
    count = page.locator("#flow li[data-source]").count()
    expect(page.locator("svg.flow-lines path[data-edge]")).to_have_count(count)
    assert count > 0
    expect(page.locator("svg.flow-lines text[data-edge-label]")).to_have_count(count)
    assert page.locator("svg.flow-lines path[data-edge][marker-end]").count() == count
    assert page.locator("svg.flow-lines text[data-edge-label]:not([data-label-fallback])").count() > 0
    for edge in page.locator("#flow li[data-source]").all():
        assert edge.get_attribute("data-label")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Flow overflow"
    assert_svg_export(page, "flow", base, not options.get("is_mobile"))
    capture(page, label + "-gde-flow")
    flow_card.click()
    expect(page).to_have_url(base + "gve-evaluator.html#flow")
    expect(page.get_by_role("heading", name="Metric evaluator", exact=True)).to_be_visible()
    expect(page.locator(".practical-example").first).to_contain_text("89")
    page.locator('.breadcrumbs a').last.click()
    expect(page).to_have_url(base + "gve.html#flow")
    expect(page.locator("#flow")).to_be_visible()
    page.get_by_role("link", name="Structure", exact=True).click()
    expect(page.locator("#structure")).to_be_visible()
    page.go_back()
    expect(page.locator("#flow")).to_be_visible()
    page.goto(base + "quality-gate.html#structure")
    page.locator('.related-sections a[href="quality.html#doc-final"]').click()
    expect(page).to_have_url(base + "quality.html#doc-final")
    expect(page.locator("#doc-final")).to_be_visible()
    expect(page.locator("#structure")).to_be_hidden()
    assert_perspective_scroll(page, base)
    audit_chapter_flows(page, base, label)
    assert not errors, errors
    context.close()


def assert_perspective_scroll(page, base):
    """A selected view must actually enter the viewport, including history anchors."""
    def visible_below_tabs(selector):
        page.wait_for_function(
            """selector => {
                const node = document.querySelector(selector);
                const tabs = document.querySelector('.tabs');
                const r = node.getBoundingClientRect();
                const top = getComputedStyle(tabs).position === 'sticky'
                    ? tabs.getBoundingClientRect().bottom : 0;
                return r.height > 0 && r.top >= top - 2 && r.top < innerHeight - 30;
            }""", arg=selector
        )

    def tab(mode, selector):
        page.locator('.tabs a[href="#' + mode + '"]').click()
        expect(page).to_have_url(base + "gve.html#" + mode)
        expect(page.locator('.tabs a[href="#' + mode + '"]')).to_have_attribute("aria-current", "true")
        visible_below_tabs(selector)

    page.goto(base + "gve.html#doc-future")
    visible_below_tabs("#doc-future h2")
    tab("structure", "#structure .architecture-card")
    tab("read", "#read .contents")
    page.locator('.contents a[href="#doc-future"]').click()
    expect(page).to_have_url(base + "gve.html#doc-future")
    visible_below_tabs("#doc-future h2")
    tab("flow", "#flow .architecture-card")
    page.go_back()
    expect(page).to_have_url(base + "gve.html#doc-future")
    visible_below_tabs("#doc-future h2")
    page.go_forward()
    expect(page).to_have_url(base + "gve.html#flow")
    visible_below_tabs("#flow .architecture-card")
    # Perspective navigation must not rely on the browser restoring a
    # position calculated before the hidden diagram was revealed.
    page.evaluate("history.scrollRestoration = 'manual'")
    try:
        page.go_back()
        expect(page).to_have_url(base + "gve.html#doc-future")
        visible_below_tabs("#doc-future h2")
        page.go_forward()
        expect(page).to_have_url(base + "gve.html#flow")
        visible_below_tabs("#flow .architecture-card")
    finally:
        page.evaluate("history.scrollRestoration = 'auto'")
    # A same-hash click must scroll back from prose without a new history entry.
    page.locator("#doc-future h2").scroll_into_view_if_needed()
    previous = page.evaluate("history.length")
    tab("flow", "#flow .architecture-card")
    assert page.evaluate("history.length") == previous


def audit_chapter_flows(page, base, label):
    """Report label fidelity for every chapter, not just the small GVE graph."""
    page.goto(base + "index.html#structure")
    chapters = page.locator(".chapter-sidebar a[data-chapter]").evaluate_all(
        "(links) => [...new Set(links.map(a => a.href.split('#')[0]))]"
    )
    assert len(chapters) >= 19
    fallback = []
    geometry_reports = []
    total = 0
    for url in chapters:
        page.goto(url + "#flow")
        graph = page.locator("#flow .flow-graph")
        if not graph.count():
            continue
        expect(graph).to_be_visible()
        edges = page.locator("#flow li[data-source]")
        labels = page.locator("svg.flow-lines text[data-edge-label]")
        expect(labels).to_have_count(edges.count())
        total += edges.count()
        for index in range(edges.count()):
            text = labels.nth(index)
            expected = edges.nth(index).get_attribute("data-label")
            if text.get_attribute("data-label-fallback"):
                fallback.append((url, expected))
            else:
                assert text.text_content() == expected
        geometry = graph.evaluate("""graph => {
            const bounds = graph.getBoundingClientRect();
            const cards = [...graph.querySelectorAll('.architecture-card')].map(card => {
                const r = card.getBoundingClientRect();
                return {x:r.left-bounds.left,y:r.top-bounds.top,w:r.width,h:r.height};
            });
            const paths = [...graph.querySelectorAll('path[data-edge]')];
            const samples = paths.map(path => {
                const length = path.getTotalLength();
                const n = Math.max(1, Math.ceil(length / 4));
                return Array.from({length:n+1}, (_,i) => path.getPointAtLength(length*i/n));
            });
            const intrusions = samples.flatMap((points,i) =>
                cards.flatMap((c,j) => points.some(p => p.x>c.x+2 && p.x<c.x+c.w-2 &&
                    p.y>c.y+2 && p.y<c.y+c.h-2) ? [[i+1,j+1]] : []));
            return {edges:paths.length, intrusions};
        }""")
        geometry_reports.append((url.split("/")[-1], geometry))
        if geometry["intrusions"]:
            capture(page, label + "-geometry-" + url.split("/")[-1].split(".")[0])
        viewport = page.evaluate("""() => ({
            inner: innerWidth, root: document.documentElement.scrollWidth,
            body: document.body.scrollWidth,
            offenders: Array.from(document.querySelectorAll('body *')).flatMap(el => {
                const r = el.getBoundingClientRect();
                if (!r.width || !r.height || (r.right <= innerWidth && r.left >= 0)) return [];
                const s = getComputedStyle(el);
                return [{tag: el.tagName, cls: el.getAttribute('class'), id: el.id,
                         left: Math.round(r.left * 100) / 100, right: Math.round(r.right * 100) / 100,
                         width: Math.round(r.width * 100) / 100, scroll: el.scrollWidth,
                         overflow: s.overflowX, text: el.textContent.trim().slice(0, 100)}];
            }).sort((a,b) => b.right-a.right).slice(0, 16)
        })""")
        if viewport["root"] > viewport["inner"]:
            capture(page, label + "-overflow-" + url.split("/")[-1].split(".")[0])
            raise AssertionError((url, viewport))
    print(f"{label}: sampled edge/card geometry: {geometry_reports}", flush=True)
    assert total >= 100, (label, total)
    print(f"{label}: {total-len(fallback)}/{total} full labels; numbered fallbacks: {fallback}", flush=True)
    # No silent regressions: the existing dense overview is included in the audit.
    assert not fallback, (label, fallback)


def run(base):
    with sync_playwright() as pw:
        for name, device in [("chromium", "Pixel 7"), ("webkit", "iPhone 13")]:
            with getattr(pw, name).launch() as engine:
                scenario(engine, pw.devices[device], base, name + "-mobile")
                scenario(engine, {"viewport": {"width": 1440, "height": 900}}, base, name + "-desktop")
                print(name + ": GDE structure, flow, drill-down and history passed", flush=True)


def main():
    public = os.environ.get("GAICA_PUBLIC_URL")
    if public:
        run(public.rstrip("/") + "/architecture/gde/")
        return
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp)
        subprocess.run([sys.executable, str(ROOT / "tools/build_gde_atlas.py"),
                        "--output", str(output)], check=True)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=output)) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                run(f"http://127.0.0.1:{server.server_port}/")
            finally:
                server.shutdown()


if __name__ == "__main__":
    main()
