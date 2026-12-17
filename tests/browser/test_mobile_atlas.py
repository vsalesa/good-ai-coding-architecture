"""Browser integration tests; run in CI with Playwright's Chromium and WebKit.

Install: python -m pip install playwright==1.62.0
         python -m playwright install --with-deps chromium webkit
Run:     python tests/browser/test_mobile_atlas.py
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

DOCS = Path(__file__).resolve().parents[2] / "docs"
SCREENSHOTS = os.environ.get("GAICA_SCREENSHOT_DIR")


def capture(page, name):
    if SCREENSHOTS:
        directory = Path(SCREENSHOTS)
        directory.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=directory / (name + ".png"))


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def swipe(page, x1, y1, x2, y2, selector="main"):
    """Dispatch a touch sequence so both browser engines exercise identical input."""
    page.locator(selector).evaluate("""
        (element, [x1, y1, x2, y2]) => {
          function send(type, x, y, ended = false) {
            const touch = {clientX: x, clientY: y, identifier: 1};
            const event = new Event(type, {bubbles: true, cancelable: true});
            Object.defineProperties(event, {
              touches: {value: ended ? [] : [touch]},
              changedTouches: {value: [touch]}
            });
            element.dispatchEvent(event);
          }
          send("touchstart", x1, y1);
          send("touchmove", x2, y2);
          send("touchend", x2, y2, true);
        }
    """, [x1, y1, x2, y2])


def layout_ok(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal page overflow"
    expect(page.locator(".mobile-topbar")).to_be_visible()
    expect(page.locator(".app-tabs")).to_be_visible()
    assert page.locator("details:visible").count() == 0, "Desktop disclosure visible"


def mobile_scenario(engine, device, base, name):
    context = engine.new_context(**device)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base)
    page.wait_for_url("**/architecture/index.html")
    expect(page.locator("body")).to_have_attribute("data-view", "blocks")
    layout_ok(page)
    expect(page.locator("#mobile-blocks")).to_be_visible()
    expect(page.locator(".reader")).to_be_hidden()
    capture(page, name + "-blocks")
    page.get_by_role("button", name="Open chapters").tap()
    expect(page.locator("#chapter-drawer")).to_be_visible()
    assert page.locator("#chapter-drawer nav a").count() >= 18
    capture(page, name + "-drawer")
    swipe(page, 240, 280, 65, 280, "#chapter-drawer")
    expect(page.locator("#chapter-drawer")).to_be_hidden()
    page.get_by_role("button", name="Open chapters").tap()
    page.locator("#chapter-drawer nav a[href='approval.html']").tap()
    page.wait_for_url("**/approval.html")
    page.get_by_role("link", name="Flow", exact=True).tap()
    expect(page.locator("#mobile-flow")).to_be_visible()
    expect(page.locator("#mobile-blocks")).to_be_hidden()
    capture(page, name + "-flow")
    page.get_by_role("link", name="View interactive diagram").tap()
    expect(page.locator("#diagram-view")).to_be_visible()
    layout_ok(page)
    page.get_by_role("link", name="Back to flow").tap()
    expect(page.locator("#mobile-flow")).to_be_visible()
    page.get_by_role("link", name="Read", exact=True).tap()
    expect(page.locator(".reader")).to_be_visible()
    expect(page.locator("#mobile-flow")).to_be_hidden()
    page.locator(".contents a[href='#autonomy']").tap()
    expect(page.locator("#autonomy")).to_be_visible()
    assert page.url.endswith("#autonomy")
    layout_ok(page)
    capture(page, name + "-reader")
    next_chapter = page.locator("body").get_attribute("data-next")
    swipe(page, 290, 350, 60, 350)
    page.wait_for_url("**/" + next_chapter + "#contents")
    expect(page.locator(".reader")).to_be_visible()
    swipe(page, 60, 350, 290, 350)
    page.wait_for_url("**/approval.html#contents")
    swipe(page, 160, 400, 165, 190)
    assert page.url.endswith("approval.html#contents"), "Vertical scroll changed chapter"
    page.get_by_role("link", name="Next chapter").tap()
    page.wait_for_url("**/" + next_chapter + "#contents")
    page.get_by_role("link", name="Atlas", exact=True).tap()
    page.wait_for_url("**/index.html")
    expect(page.locator("#mobile-blocks")).to_be_visible()
    layout_ok(page)
    assert not errors, errors
    context.close()


def desktop_scenario(engine, base):
    page = engine.new_page(viewport={"width": 1440, "height": 900})
    page.goto(base)
    expect(page.locator("figure .diagram svg")).to_be_visible()
    expect(page.locator("aside")).to_be_visible()
    expect(page.locator(".app-tabs")).to_be_hidden()
    expect(page.locator(".reader")).to_be_visible()
    capture(page, engine.browser_type.name + "-desktop")
    page.close()


def run_scenarios(base):
    with sync_playwright() as pw:
        for name, device in [("chromium", "Pixel 7"), ("webkit", "iPhone 13")]:
            with getattr(pw, name).launch() as engine:
                mobile_scenario(engine, pw.devices[device], base, name)
                desktop_scenario(engine, base)
                print(f"{name}: {device} mobile and desktop passed", flush=True)


def main():
    public_base = os.environ.get("GAICA_PUBLIC_URL")
    if public_base:
        run_scenarios(public_base.rstrip("/") + "/architecture/index.html")
        return
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=DOCS)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/"
        try:
            run_scenarios(base)
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
