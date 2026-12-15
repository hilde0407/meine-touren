"""3.88.0 Plan-PDF (Oberfläche, Chromium): Knopf „Als PDF exportieren“ in der Aktionsleiste der Planungsseite – 390 px und Desktop, hell und dunkel, kein seitliches Scrollen,
ungespeichert → Meldung, gespeichert → Download mit Dateiname und Meldung „<Datei> gespeichert“, vier Sprachen. Server ohne Netz (TILE_FETCH=0): das PDF zeigt dann nur die Strecke."""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.helpers_ui import quiet, ms  # noqa: E402

pw_api = pytest.importorskip("playwright.sync_api")
expect = pw_api.expect
TL = ms(15000)


def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("ppdf388")
    data = d / "data"
    port = _free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "bak"), TILE_FETCH="0")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    yield {"url": url}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


@pytest.fixture(scope="module")
def pw():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        yield p


def _req(app, path, method="GET", body=None):
    r = urllib.request.Request(app["url"] + path, method=method, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as x:
        return json.loads(x.read() or b"{}")


def _plan(app, name="Gipfelrunde Äpfel"):
    return _req(app, "/api/plans", "POST", {"name": name, "sport": "hike", "pts": [[48.0 + 0.001 * i, 8.0 + 0.0005 * i] for i in range(60)], "km": 6.6, "up": 300, "down": 300, "est_h": 2.5,
                                            "plan_datum": "2026-07-18", "plan_start": "08:30", "note": "Einkehr unterwegs"})["id"]


def _page(pw, app, width=390, scheme="light", locale="de-DE", **ctx_kw):
    b = pw.chromium.launch()
    ctx = b.new_context(locale=locale, viewport={"width": width, "height": 900}, color_scheme=scheme, reduced_motion="reduce", accept_downloads=True, **ctx_kw)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app["url"]) else r.continue_())
    pg.route("**/api/plan/elevation", lambda r: r.fulfill(json={"ele": [500 + i for i in range(len(json.loads(r.request.post_data)["points"]))], "up": 300, "down": 300, "max": 600, "min": 500}))
    pg.browser_ = b
    return pg


def _open(pg, app, pid=None):
    pg.goto(app["url"] + (f"#/plan/{pid}" if pid else "#/plan"))
    pg.wait_for_function("() => !!document.querySelector('#pn') && !!document.querySelector('#ppdf')", timeout=TL)
    quiet(pg)


def _no_hscroll(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


@pytest.mark.parametrize("width,scheme", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_knopf_in_der_aktionsleiste_und_download(pw, app, width, scheme):
    pid = _plan(app)
    pg = _page(pw, app, width=width, scheme=scheme)
    try:
        _open(pg, app, pid)
        b = pg.locator("#ppdf")
        expect(b).to_be_visible(timeout=TL)
        expect(b).to_contain_text("Als PDF exportieren")
        assert pg.evaluate("() => document.querySelector('#ppdf').parentElement === document.querySelector('#pdl').parentElement && document.querySelector('#psave').parentElement === document.querySelector('#ppdf').parentElement")
        box = b.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= width + 1 and box["height"] >= 36, box           # ganz im Bild, gut antippbar
        assert _no_hscroll(pg)
        assert b.get_attribute("title") and "PDF" in b.get_attribute("title")
        assert pg.evaluate("() => !!document.querySelector('#ppdf svg')")                                        # Liniensymbol wie beim GPX-Knopf, kein Emoji
        with pg.expect_download(timeout=ms(90000)) as dl:
            b.click()
        f = dl.value
        assert f.suggested_filename == "Plan_Gipfelrunde_Äpfel_2026-07-18.pdf", f.suggested_filename
        data = Path(f.path()).read_bytes()
        assert data[:5] == b"%PDF-" and len(data) > 3000
        expect(pg.locator("#pmsg")).to_contain_text("Plan_Gipfelrunde_Äpfel_2026-07-18.pdf gespeichert", timeout=TL)
        expect(b).to_be_enabled()
        assert _no_hscroll(pg)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_ungespeichert_meldet_statt_zu_laden(pw, app):
    pg = _page(pw, app)
    try:
        _open(pg, app)
        with pytest.raises(Exception):
            with pg.expect_download(timeout=ms(1500)):
                pg.click("#ppdf")
        expect(pg.locator("#pmsg")).to_contain_text("PDF exportieren nicht möglich: Bitte die geplante Tour zuerst speichern", timeout=TL)
        assert _no_hscroll(pg)
    finally:
        pg.browser_.close()


def test_fehler_vom_server_wird_gemeldet(pw, app):
    pid = _plan(app, "Fehlerfall")
    pg = _page(pw, app)
    try:
        _open(pg, app, pid)
        pg.route("**/api/plans/*/pdf", lambda r: r.fulfill(status=403, json={"detail": "Die Tourplanung ist in den Einstellungen ausgeschaltet"}))
        pg.click("#ppdf")
        expect(pg.locator("#pmsg")).to_contain_text("PDF exportieren nicht möglich: Die Tourplanung ist in den Einstellungen ausgeschaltet", timeout=TL)
        expect(pg.locator("#ppdf")).to_be_enabled()
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("lang,locale,knopf,ungespeichert", [
    ("en", "en-GB", "Export as PDF", "PDF export not possible: please save the planned tour first"),
    ("fr", "fr-FR", "Exporter en PDF", "Export PDF impossible : veuillez d’abord enregistrer le parcours planifié"),
    ("es", "es-ES", "Exportar como PDF", "No se puede exportar el PDF: guarda primero la ruta planificada"),
])
def test_vier_sprachen(pw, app, lang, locale, knopf, ungespeichert):
    pg = _page(pw, app, locale=locale)
    try:
        _open(pg, app)
        pg.wait_for_function("(l) => document.documentElement.lang === l", arg=lang, timeout=TL)
        expect(pg.locator("#ppdf")).to_contain_text(knopf, timeout=TL)
        assert not re.search(r"Exportieren|Als PDF", pg.locator("#ppdf").inner_text() + (pg.get_attribute("#ppdf", "title") or ""))
        pg.click("#ppdf")
        expect(pg.locator("#pmsg")).to_contain_text(ungespeichert, timeout=TL)
        assert _no_hscroll(pg)
    finally:
        pg.browser_.close()
