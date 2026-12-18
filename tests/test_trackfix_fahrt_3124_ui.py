"""3.124.0 – Track korrigieren: Fahrt auch aus dem Track entfernen (Schalter je Fahrt, Standard an), 390 px, Tippflächen, hell/dunkel (Browser, Chromium)."""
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
t0 = datetime(2026, 7, 5, 6, 0, tzinfo=timezone.utc)
lon, pts = 10.0, []
for i in range(600):
    lon += 0.00091 if 250 <= i < 380 else 0.0000783
    t = (t0 + timedelta(seconds=5 * i)).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ")
    pts.append('<trkpt lat="46.500000" lon="%%.6f"><ele>%%.1f</ele><time>%%s</time></trkpt>' %% (lon, 1500 + 0.05 * i + (22 * ((i %% 16) / 16) if 250 <= i < 380 else 0), t))
g = '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"
a, _ = tracks.adopt(g, "a.gpx", name="Mit Autofahrt")
print(json.dumps({"a": a["id"]}))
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
def test_fahrt_dialog_schalter_und_anwenden(pw, app_ids, scheme):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, ids["a"], scheme=scheme)
    try:
        pg.wait_for_function("() => document.querySelector('#etfix')", timeout=ms(20000))
        pg.evaluate("id => trackFixDialog(id)", ids["a"])             # am Handy liegt „Track korrigieren“ im Tour-Menü; der Dialog ist derselbe
        dlg = pg.locator(".uibox.tfbox")
        expect(dlg.locator("[data-f]").first).to_be_visible(timeout=ms(20000))
        sw = dlg.locator(".tfrm")
        assert dlg.locator("[data-f]").first.is_checked()           # 3.126.1: eine sichere Fahrt ist vorgewählt
        expect(sw).to_be_visible()
        dlg.locator("[data-f]").first.uncheck()
        expect(sw).to_be_hidden()                                   # der Schalter gehört zum Haken in der Zeile
        dlg.locator("[data-f]").first.check()
        expect(sw).to_be_visible()
        expect(sw).to_contain_text("Auch aus dem Track entfernen")
        assert dlg.locator("[data-rm]").is_checked()                # Standard: Fahrt ausgewählt = Wertung und Track
        assert sw.bounding_box()["height"] >= 43.5
        assert dlg.locator(".tfx > label.r").first.bounding_box()["height"] >= 43.5
        expect(dlg.locator("#tfp")).to_contain_text("Aus dem Track entfernt: 1 Fahrt")
        expect(dlg.locator("#tfp")).to_contain_text("Aufstieg:")
        box = dlg.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 391
        _no_hscroll(pg)
        _shot(pg, f"fahrt_dialog_390_{scheme}.png")
        dlg.locator("[data-rm]").uncheck()                          # Seilbahn-Art: nur Wertung
        expect(dlg.locator("#tfp")).not_to_contain_text("Aus dem Track entfernt")
        dlg.locator("[data-rm]").check()
        dlg.get_by_role("button", name="Korrigieren").click()
        pg.wait_for_function("() => !document.querySelector('.uibox.tfbox')", timeout=ms(20000))
        note = pg.locator("#ausnote")
        expect(note).to_contain_text("1 Fahrt herausgerechnet (1 Fahrt auch aus dem Track entfernt)", timeout=ms(20000))
        _shot(pg, f"fahrt_angewendet_390_{scheme}.png")
        note.get_by_role("button", name="Original wiederherstellen").click()
        pg.wait_for_function("() => !document.querySelector('#ausnote')", timeout=ms(20000))
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
