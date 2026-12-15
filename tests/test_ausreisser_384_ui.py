"""3.84.0 – Ausreißer auf der Tourseite (Hinweis, Markierung auf der Karte), Dialog „Ausreißer angleichen“, Wiederherstellen; 390 px, hell/dunkel, Englisch (Browser, Chromium)."""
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
def gpx(pos, alt):
    t0 = datetime(2026, 7, 5, 6, 0, tzinfo=timezone.utc)
    pts = []
    for i in range(400):
        lat = 46.5 + i * 0.00005 + (0.02 if pos and i == 100 else 0)
        ele = 1500 + i * 0.2 + (400 if alt and 200 <= i <= 202 else 0)
        t = (t0 + timedelta(seconds=5 * i)).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ")
        pts.append('<trkpt lat="%%.6f" lon="10.000000"><ele>%%s</ele><time>%%s</time></trkpt>' %% (lat, ele, t))
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"
a, _ = tracks.adopt(gpx(True, True), "a.gpx", name="Mit Ausreißern")
b, _ = tracks.adopt(gpx(False, False).replace("2026-07-05", "2026-07-06"), "b.gpx", name="Sauber")
print(json.dumps({"a": a["id"], "b": b["id"]}))
"""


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
    d = tmp_path_factory.mktemp("aus")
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


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_hint_markers_dialog_apply_and_restore(pw, app_ids, scheme):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["a"], scheme=scheme)
    try:
        note = pg.locator("#ausnote")
        expect(note).to_be_visible(timeout=ms(20000))
        expect(note).to_contain_text("4 Ausreißer erkannt")
        expect(note).to_contain_text("Lagesprünge (rot markiert): 1")
        expect(note).to_contain_text("Höhensprünge (orange markiert): 3")
        pg.wait_for_function("() => document.querySelectorAll('#tm path.leaflet-interactive[fill=\"#c0392b\"]').length === 1 && document.querySelectorAll('#tm path.leaflet-interactive[fill=\"#d97706\"]').length === 1", timeout=ms(15000))
        _no_hscroll(pg)
        _shot(pg, f"hinweis_390_{scheme}.png")
        btn = note.get_by_role("button", name="Ausreißer angleichen …")
        assert btn.bounding_box()["height"] >= 30
        btn.click()
        dlg = pg.locator(".uibox.tfbox")
        expect(dlg.locator("#tfs")).to_be_visible(timeout=ms(20000))
        expect(dlg).to_contain_text("Ausreißer angleichen (4)")
        expect(dlg).to_contain_text("Lagesprünge (rot auf der Karte): 1")
        expect(dlg).to_contain_text("Aufstieg:")
        box = dlg.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 391
        _no_hscroll(pg)
        _shot(pg, f"dialog_390_{scheme}.png")
        dlg.get_by_label("Punkte auf die Verbindungslinie legen").check()
        dlg.get_by_role("button", name="Korrigieren").click()
        pg.wait_for_function("() => !document.querySelector('.uibox.tfbox')", timeout=ms(20000))
        note2 = pg.locator("#ausnote")
        expect(note2).to_contain_text("4 Ausreißer angeglichen", timeout=ms(20000))
        expect(note2).to_contain_text("Das Original bleibt erhalten")
        _shot(pg, f"angeglichen_390_{scheme}.png")
        note2.get_by_role("button", name="Original wiederherstellen").click()
        expect(pg.locator("#ausnote")).to_contain_text("4 Ausreißer erkannt", timeout=ms(20000))
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_clean_tour_shows_no_hint(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["b"])
    try:
        pg.wait_for_selector("#ewarn", state="attached", timeout=ms(20000))
        pg.wait_for_function("() => document.querySelector('#etfix')", timeout=ms(20000))
        time.sleep(1.0)
        assert pg.locator("#ausnote").count() == 0
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_hint_in_english_and_french(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    for lang, word, btn in (("en", "outlier(s) detected", "Adjust outliers"), ("fr", "valeur(s) aberrante(s) détectée(s)", "Ajuster les valeurs aberrantes"), ("es", "valor(es) atípico(s) detectado(s)", "Ajustar valores atípicos")):
        pg = _page(pw, url, ids["a"], lang=lang)
        try:
            note = pg.locator("#ausnote")
            expect(note).to_be_visible(timeout=ms(20000))
            expect(note).to_contain_text(word, timeout=ms(15000))
            expect(note.locator("#ausfix")).to_contain_text(btn, timeout=ms(15000))
            _no_hscroll(pg)
        finally:
            pg.browser_.close()
