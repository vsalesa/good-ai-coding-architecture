"""Exercise the beginner guide locally and against the published Pages URL."""
import json
import os
import re
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from test_mobile_atlas import QuietHandler, capture

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
CASES = json.loads((DOCS / "architecture/source/interaction-use-cases.json").read_text(encoding="utf-8"))["cases"]


def scenario(engine, options, base, label):
    context = engine.new_context(**options)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base + "architecture/index.html")
    page.get_by_role("link", name="Guided Explorer — beginner guide (ES)").click()
    expect(page).to_have_url(base + "architecture/gex/index.html")
    expect(page.get_by_role("heading", name="Guided Explorer")).to_be_visible()
    expect(page.locator("#case")).to_be_enabled()
    expect(page.locator("#case option")).to_have_count(len(CASES))
    expect(page.locator("#status")).to_contain_text(f"{len(CASES)} ejemplos")
    expect(page.locator("#example")).to_be_visible()
    for item in CASES:
        page.locator("#case").select_option(item["id"])
        expect(page.locator("#example h3").first).to_have_text(item["title"])
        expect(page.locator("#example pre").first).to_have_text(item["prompt"])
        expect(page.locator(".choice input:checked")).to_have_count(0)
        expect(page.locator("legend")).to_have_text(item["interaction"]["question"])
        radio = page.get_by_role("radio", name="No lo sé. Recomiéndame una opción.")
        radio.check()
        recommendation = item["interaction"]["recommendation"]
        expected = next(o["label"] for o in item["interaction"]["options"] if o["id"] == recommendation["option_id"])
        expect(page.locator(".choice-result")).to_contain_text(expected)
        expect(page.locator(".choice-result")).to_contain_text(recommendation["reason"])
        expect(page.locator("fieldset pre")).to_be_visible()
        expect(page.locator("fieldset small")).to_contain_text("no autoriza")
        page.get_by_role("radio", name=item["interaction"]["options"][0]["label"], exact=True).check()
        expect(page.locator(".choice-result")).to_contain_text(item["interaction"]["options"][0]["label"])
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), item["id"]
    technical_cases = {s["id"]: s for s in json.loads(
        (DOCS / "architecture/source/explorer-scenarios.json").read_text(encoding="utf-8")
    )["scenarios"]}
    activation = json.loads((DOCS / "architecture/source/explorer-activation.json").read_text(encoding="utf-8"))
    verified_links = set()
    for item in CASES:
        ref = item["simulation"]["scenario_ref"]
        if not ref:
            continue
        page.locator("#case").select_option(item["id"])
        expect(page.locator("#example h3").first).to_have_text(item["title"])
        page.get_by_text("Ver el flujo técnico de este ejemplo", exact=True).click()
        steps = technical_cases[ref]["steps"]
        count = len(steps)
        detail = page.locator("#example > details")
        expect(detail).to_have_attribute("open", "")
        expect(detail.locator("ol.technical-steps > li")).to_have_count(count)
        expect(detail.locator(".technical-step:visible")).to_have_count(1)
        expect(detail.locator(".technical-step:visible")).to_contain_text("Contrato ilustrativo")
        expect(detail.locator(".step-progress")).to_have_text(f"Paso 1 de {count}")
        expect(detail.get_by_role("button", name="Anterior")).to_be_disabled()
        detail.get_by_text("Ver el mapa de activación del atlas", exact=True).click()
        active = detail.locator(".activation-tile[data-activation=current]")
        expect(active).to_have_count(1)
        expect(active).to_have_attribute("data-component", activation["scenarios"][ref][steps[0]["id"]])
        if count > 1:
            detail.get_by_role("button", name="Siguiente").click()
            expect(detail.locator(".step-progress")).to_have_text(f"Paso 2 de {count}")
            expect(active).to_have_attribute("data-component", activation["scenarios"][ref][steps[1]["id"]])
            detail.get_by_role("button", name="Anterior").click()
            expect(detail.locator(".step-progress")).to_have_text(f"Paso 1 de {count}")
        detail.get_by_text("Índice de pasos", exact=True).click()
        detail.locator(".technical-steps button").last.click()
        expect(detail.locator(".step-progress")).to_have_text(f"Paso {count} de {count}")
        expect(detail.get_by_role("button", name="Siguiente")).to_be_disabled()
        expect(active).to_have_attribute("data-component", activation["scenarios"][ref][steps[-1]["id"]])
        for href in set(detail.locator("a").evaluate_all("links => links.map(a => a.href)")):
            target = href.split("#")[0]
            if target not in verified_links:
                assert page.request.get(target).ok, href
                verified_links.add(target)
        capture(page, label + "-gex-technical-" + ref)
        overflow = page.evaluate("""() => ({
            viewport: innerWidth, actual: document.documentElement.scrollWidth,
            offenders: Array.from(document.querySelectorAll('#example details *'))
              .filter(node => node.getBoundingClientRect().right > innerWidth)
              .map(node => [node.tagName, node.textContent.slice(0, 100)])
        })""")
        assert overflow["actual"] <= overflow["viewport"], (ref, overflow)
    page.locator("#case").select_option("first-web")
    page.get_by_text("Ver el flujo técnico de este ejemplo", exact=True).click()
    detail = page.locator("#example > details")
    detail.get_by_role("button", name="Siguiente").click()
    current = detail.locator(".technical-step:visible")
    expect(current).to_contain_text("Ejecución: Determinista")
    expect(current).to_contain_text("Selección del siguiente paso: Determinista")
    current.get_by_text("Contratos y garantías verificables", exact=True).click()
    expect(current.locator(".contract-definition").first).to_be_visible()
    expect(current.locator(".contract-definition").first).to_contain_text("Implementado en GAICA")
    evidence = current.locator(".contract-definition a").first
    contracts = json.loads((DOCS / "architecture/source/explorer-contracts.json").read_text(encoding="utf-8"))
    revision = contracts["evidence_revision"]
    init_ref = next(ref for contract in contracts["contracts"].values() for ref in contract["evidence"]
                    if ref["path"] == ".claude/engineering/workflow.py" and ref["symbol"] == "init")
    expect(evidence).to_have_attribute("href", f"https://github.com/vsalesa/good-ai-coding-architecture/blob/{revision}/{init_ref['path']}#L{init_ref['line']}")
    current.get_by_role("button", name="Explorar fallo (simulación)").click()
    expect(current.locator(".failure-branch")).to_be_visible()
    expect(current.locator(".failure-branch")).to_contain_text("Bloqueado (simulación)")
    expect(detail.get_by_role("button", name="Siguiente")).to_be_disabled()
    current.get_by_role("button", name="Volver al recorrido").click()
    expect(current.locator(".failure-branch")).not_to_be_visible()
    expect(detail.get_by_role("button", name="Siguiente")).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page).to_have_url(re.compile(r"[?&]case=first-web&step=init(?:&|$)"))
    saved_url = page.url
    page.reload()
    expect(detail.locator(".step-progress")).to_contain_text("Paso 2 de")
    current.get_by_role("link", name="Componente:", exact=False).click()
    page.go_back()
    expect(page).to_have_url(saved_url)
    expect(detail.locator(".step-progress")).to_contain_text("Paso 2 de")
    page.locator("#case").select_option("first-web")
    page.get_by_role("radio", name="No lo sé. Recomiéndame una opción.").check()
    capture(page, label + "-gex-beginner")
    assert not errors, errors
    # A missing catalog is an explicit, recoverable failure, not a silent blank page.
    page.route("**/interaction-use-cases.json", lambda route: route.abort())
    page.reload()
    expect(page.locator("#status")).to_contain_text("No se pudo cargar")
    expect(page.locator("#case")).to_be_disabled()
    context.close()


def run(base):
    with sync_playwright() as pw:
        for name, device in [("chromium", "Pixel 7"), ("webkit", "iPhone 13")]:
            with getattr(pw, name).launch() as engine:
                scenario(engine, pw.devices[device], base, name + "-mobile")
                scenario(engine, {"viewport": {"width": 1440, "height": 900}}, base, name + "-desktop")
                print(f"{name}: 20 GEX examples, choices, technical links and error handling passed", flush=True)


def main():
    public = os.environ.get("GAICA_PUBLIC_URL")
    if public:
        run(public.rstrip("/") + "/")
        return
    subprocess.run([sys.executable, str(ROOT / "tools/build_gde_atlas.py")], check=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=DOCS)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
