"""3.125.0 – Track korrigieren: Lücke statt Verbindungslinie (Karte), Fahrt am Ende kürzt den Track, „Stück entfernen“ (Blatt, Regler, 390 px, hell/dunkel; Browser, Chromium)."""
import os
from tests.helpers_ui import ms  # noqa: E402,F401
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SHOTS = os.environ.get("MT_SHOTS", "")

SEED = r"""
import sys, os, json; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from datetime import datetime, timedelta, timezone
from app import db, tracks
db.init()
def gpx(day, spec):
    t0 = datetime(2026, 7, day, 6, 0, tzinfo=timezone.utc)
    lon, pts, i = 10.0, [], 0
    for kind, n in spec:
        for k in range(n):
            lon += {"w": 0.0000783, "d": 0.00091, "p": 0.0}[kind]
            ele = 1500 + 0.05 * i + (22 * ((i %% 16) / 16) if kind == "d" else 0)
            t = (t0 + timedelta(seconds=5 * i)).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ")
            pts.append('<trkpt lat="46.500000" lon="%%.6f"><ele>%%.1f</ele><time>%%s</time></trkpt>' %% (lon, ele, t))
            i += 1
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"
ids = {}
for key, day, name, spec in (("mitte", 5, "Mit Autofahrt", [("w", 250), ("d", 130), ("w", 220)]),
                              ("ende", 6, "Fahrt am Ende", [("w", 400), ("d", 110), ("p", 60)]),
                              ("eigen", 7, "Ohne Auffälligkeit", [("w", 400)])):
    ids[key] = tracks.adopt(gpx(day, spec), key + ".gpx", name=name)[0]["id"]
print(json.dumps(ids))
"""

JS_SUBPATHS = """() => [...document.querySelectorAll('#tm .leaflet-overlay-pane path')].map(p => (p.getAttribute('d') || '').split('M').length - 1)"""


def _wait(url):
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            return
        except Exception:
            time.sleep(0.2)


@pytest.fixture(scope="module")
def app_ids(tmp_path_factory):
    import json
    pytest.importorskip("playwright.sync_api")
    d = tmp_path_factory.mktemp("luecke")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(d / "data")}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(d / "data")))
    assert out.returncode == 0, out.stderr
    ids = json.loads(out.stdout.strip().splitlines()[-1])
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, DATA_DIR=str(d / "data"), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield url, ids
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


def _page(pw, url, tid, width=390, scheme="light", lang=None):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 900}, color_scheme=scheme)
    if lang:
        ctx.add_init_script(f"try{{localStorage.setItem('lang','{lang}')}}catch(e){{}}")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/tour/{tid}")
    pg.browser_ = b
    return pg


def _shot(pg, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(SHOTS) / name), full_page=True)


def _no_hscroll(pg):
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"), "horizontaler Seitenlauf"


def _karte_bereit(pg):
    pg.wait_for_function("() => document.querySelector('#etfix') && document.querySelectorAll('#tm .leaflet-overlay-pane path').length > 0", timeout=ms(20000))


def test_mitte_luecke_karte_zeigt_keine_linie_dazwischen(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["mitte"])
    try:
        _karte_bereit(pg)
        assert max(pg.evaluate(JS_SUBPATHS)) == 1                      # vorher: eine durchgehende Linie
        pg.evaluate("id => trackFixDialog(id)", ids["mitte"])
        dlg = pg.locator(".uibox.tfbox")
        expect(dlg.locator("[data-f]").first).to_be_visible(timeout=ms(20000))
        dlg.locator("[data-f]").first.check()
        expect(dlg.locator("#tfp")).to_contain_text("In der Mitte entsteht eine Lücke")
        expect(dlg.locator("[data-hint]")).to_have_count(0)            # keine Kürzen-Hinweise bei der Fahrt in der Mitte
        dlg.get_by_role("button", name="Korrigieren").click()
        pg.wait_for_function("() => !document.querySelector('.uibox.tfbox')", timeout=ms(20000))
        pg.wait_for_function("() => document.querySelector('#ausnote')", timeout=ms(20000))
        pg.wait_for_function("() => [...document.querySelectorAll('#tm .leaflet-overlay-pane path')].some(p => (p.getAttribute('d') || '').split('M').length - 1 === 2)", timeout=ms(20000))
        sub = pg.evaluate(JS_SUBPATHS)
        assert 2 in sub and max(sub) == 2                              # zwei Teilstücke: nichts wird über die Lücke gezeichnet
        _no_hscroll(pg)
        # Höhenprofil: ein Teilstück je Fläche, keine Verbindung
        d = pg.evaluate("() => [...document.querySelectorAll('#psvg path')].map(p => (p.getAttribute('d') || '').split('M').length - 1)")
        assert 2 in d, d
        assert not pg.errors, pg.errors
        pg.locator("#ausnote").get_by_role("button", name="Original wiederherstellen").click()
        pg.wait_for_function("() => !document.querySelector('#ausnote')", timeout=ms(20000))
    finally:
        pg.browser_.close()


def test_ende_fahrt_kuerzt_track_ohne_luecke(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["ende"])
    try:
        _karte_bereit(pg)
        pg.evaluate("id => trackFixDialog(id)", ids["ende"])
        dlg = pg.locator(".uibox.tfbox")
        expect(dlg.locator("[data-f]").first).to_be_visible(timeout=ms(20000))
        dlg.locator("[data-f]").first.check()
        expect(dlg.locator("[data-hint]")).to_be_visible()
        expect(dlg.locator("[data-hint]")).to_contain_text("Der Track endet dann am letzten gelaufenen Punkt")
        expect(dlg.locator("#tfp")).not_to_contain_text("Lücke")
        dlg.get_by_role("button", name="Korrigieren").click()
        pg.wait_for_function("() => !document.querySelector('.uibox.tfbox')", timeout=ms(20000))
        pg.wait_for_function("() => document.querySelector('#ausnote')", timeout=ms(20000))
        assert max(pg.evaluate(JS_SUBPATHS)) == 1
        assert pg.evaluate("id => fetch('/api/tours/' + id + '/coords').then(r => r.json()).then(c => c.length)", ids["ende"]) < 450
        pg.locator("#ausnote").get_by_role("button", name="Original wiederherstellen").click()
        pg.wait_for_function("() => !document.querySelector('#ausnote')", timeout=ms(20000))
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_stueck_entfernen_blatt_regler_390(pw, app_ids, scheme):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["eigen"], scheme=scheme)
    try:
        _karte_bereit(pg)
        pg.evaluate("id => trackFixDialog(id)", ids["eigen"])
        dlg = pg.locator(".uibox.tfbox").first
        expect(dlg.locator("#tfca")).to_be_visible(timeout=ms(20000))
        assert dlg.locator("#tfca").bounding_box()["height"] >= 43.5
        assert dlg.locator("#tfok").is_hidden()                        # nichts Auffälliges und noch kein Stück gewählt
        dlg.locator("#tfca").click()
        sheet = pg.locator(".uibox.tfbox").last
        expect(sheet.locator("#tfcr1")).to_be_visible()
        expect(sheet.locator("#tfcl1")).to_have_text("Der Track endet hier")
        expect(sheet.locator("#tfcm2")).to_be_hidden()                 # „Ende kürzen“ ist die erste Wahl: ein Regler
        assert sheet.locator("#tfcr1").bounding_box()["height"] >= 43.5
        for r in sheet.locator("label.chk").all():
            assert r.bounding_box()["height"] >= 43.5
        assert sheet.locator("#tfcno").bounding_box()["height"] >= 43.5 and sheet.locator("#tfcok").bounding_box()["height"] >= 43.5
        box = sheet.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 391
        expect(sheet.locator("#tfcmap .leaflet-overlay-pane path").first).to_be_attached(timeout=ms(10000))
        # Regler: Track endet bei etwa 2/3
        sheet.locator("#tfcr1").fill("150")
        expect(sheet.locator("#tfcs")).to_contain_text("werden entfernt – Original bleibt erhalten")
        expect(sheet.locator("#tfcv1")).to_contain_text("km")
        assert pg.evaluate("() => [...document.querySelectorAll('#tfcmap .leaflet-overlay-pane path')].some(p => p.getAttribute('stroke') === '#c0392b')")      # das Stück ist rot
        _no_hscroll(pg)
        _shot(pg, f"stueck_ende_390_{scheme}.png")
        sheet.get_by_label("Stück in der Mitte") if False else sheet.locator("input[value=mid]").check()
        expect(sheet.locator("#tfcm2")).to_be_visible()
        sheet.locator("#tfcr1").fill("20")
        sheet.locator("#tfcr2").fill("30")
        expect(sheet.locator("#tfcs")).to_contain_text("werden entfernt")
        sheet.locator("#tfcr2").fill("20")
        expect(sheet.locator("#tfcs")).to_contain_text("Wähle Anfang und Ende")
        assert sheet.locator("#tfcok").is_disabled()
        sheet.locator("input[value=end]").check()
        sheet.locator("#tfcr1").fill("150")
        sheet.locator("#tfcok").click()
        expect(pg.locator(".uibox.tfbox")).to_have_count(1)             # Blatt zu, Dialog bleibt
        dlg = pg.locator(".uibox.tfbox")
        expect(dlg.locator(".tfcrow")).to_have_count(1)
        expect(dlg.locator(".tfcrow")).to_contain_text("Ende gekürzt")
        expect(dlg.locator("#tfp")).to_contain_text("Eigene Stücke entfernt: 1 Stück")
        assert dlg.locator("#tfok").is_visible()
        _shot(pg, f"stueck_vorgemerkt_390_{scheme}.png")
        dlg.locator("[data-cx]").click()                                # zurücknehmen
        expect(dlg.locator(".tfcrow")).to_have_count(0)
        assert dlg.locator("#tfok").is_hidden()
        dlg.locator("#tfca").click()
        sheet = pg.locator(".uibox.tfbox").last
        sheet.locator("#tfcr1").fill("150")
        sheet.locator("#tfcok").click()
        dlg = pg.locator(".uibox.tfbox")
        dlg.get_by_role("button", name="Korrigieren").click()
        ask = pg.locator(".uidlg").last
        expect(ask).to_contain_text("werden entfernt – Original bleibt erhalten.")
        ask.get_by_role("button", name="Entfernen").click()
        pg.wait_for_function("() => !document.querySelector('.uibox.tfbox')", timeout=ms(20000))
        expect(pg.locator("#ausnote")).to_contain_text("1 Stück entfernt.", timeout=ms(20000))
        assert pg.evaluate("id => fetch('/api/tours/' + id + '/coords').then(r => r.json()).then(c => c.length)", ids["eigen"]) < 400
        assert max(pg.evaluate(JS_SUBPATHS)) == 1                      # Ende gekürzt: keine Lücke
        assert not pg.errors, pg.errors
        pg.locator("#ausnote").get_by_role("button", name="Original wiederherstellen").click()
        pg.wait_for_function("() => !document.querySelector('#ausnote')", timeout=ms(20000))
    finally:
        pg.browser_.close()


def test_stueck_blatt_englisch(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["eigen"], lang="en")
    try:
        _karte_bereit(pg)
        pg.evaluate("id => trackFixDialog(id)", ids["eigen"])
        dlg = pg.locator(".uibox.tfbox").first
        expect(dlg.locator("#tfca")).to_have_text("Remove a section …", timeout=ms(20000))
        dlg.locator("#tfca").click()
        sheet = pg.locator(".uibox.tfbox").last
        expect(sheet.locator("#tfcl1")).to_have_text("The track ends here")
        expect(sheet.locator("#tfcok")).to_have_text("Mark section")
    finally:
        pg.browser_.close()
