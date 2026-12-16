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

ROOT = Path(__file__).resolve().parents[1]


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
    assert not errors, errors
    context.close()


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
