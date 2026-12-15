"""3.78.2 – Symbole in runden Schaltflächen sind mittig (Browser, Chromium): Foto-Viewer (×, ‹, ›), Start-Kopf (‹ ›), Verwaltungs-Zahnrad.
Gemessen wird der Mittelpunkt des sichtbaren Symbols (Union der path-/circle-Kästen des SVG) gegen den Mittelpunkt der Schaltfläche, höchstens 1 px Abweichung, mobil (390 px, html.mob) und Desktop (1280 px)."""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from tests.helpers_ui import quiet, ms  # noqa: E402

expect = pytest.importorskip("playwright.sync_api").expect

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, math; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
def loop(lat0=48.0, lng0=11.0, r=0.01, n=120):
    return [(lat0 + r * math.sin(2 * math.pi * i / (n - 1)), lng0 + r * (1 - math.cos(2 * math.pi * i / (n - 1))), 500 + 20 * math.sin(i / 9), i * 1000) for i in range(n)]
def tour(tid, ts, name, dist, dur, up, **kw):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES(?,?,?,?,?,?,?,?,?,'t','komoot')", (tid, name, "hike", ts, ts + dur, dist, dur, up, up))
    routes.store(tid, loop(**kw))
# 2023-05-10, 2024-06-01, 2024-09-14, 2025-08-04 (jeweils 10 Uhr UTC)
tour("w1", 1683712800, "Erste Runde", 6000, 7200, 300)
tour("w2", 1717236000, "Zweite Runde", 6100, 7500, 310, lat0=48.5)
tour("w3", 1726308000, "Dritte Runde", 6050, 7000, 305, lat0=49.0)
"""

LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


def _wait(url):
    for _ in range(150):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            return
        except Exception:
            time.sleep(0.2)


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    tmp = tmp_path_factory.mktemp("bd")
    data = tmp / "d"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    u = f"http://127.0.0.1:{port}"
    _wait(u)
    yield u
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



IMG = "data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='800' height='600'%3E%3Crect width='800' height='600' fill='%236a8f6a'/%3E%3C/svg%3E"

MESS = """el => {
  const b = el.getBoundingClientRect();
  const parts = [...el.querySelectorAll('svg path, svg circle, svg line, svg polyline, svg rect')];
  if (!parts.length) return null;
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const p of parts) { const r = p.getBoundingClientRect(); x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom); }
  return {dx: (x0 + x1) / 2 - (b.left + b.width / 2), dy: (y0 + y1) / 2 - (b.top + b.height / 2), w: b.width, text: el.textContent.trim()};
}"""


def _mittig(loc, name):
    m = loc.evaluate(MESS)
    assert m is not None, f"{name}: kein SVG-Symbol"
    assert m["text"] == "", f"{name}: noch ein Text-Zeichen {m['text']!r}"
    assert abs(m["dx"]) <= 1 and abs(m["dy"]) <= 1, f"{name}: Symbol um ({m['dx']:.2f}, {m['dy']:.2f}) px verschoben"


def _seite(pw, url, width):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 900}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) and not r.request.url.startswith("data:") else r.continue_())
    pg.goto(f"{url}/#/start")
    pg.wait_for_selector("#lb", state="attached", timeout=ms(15000))
    pg.browser_ = b
    return pg


@pytest.mark.parametrize("width", [390, 1280])
def test_viewer_symbole_mittig(pw, url, width):
    pg = _seite(pw, url, width)
    try:
        assert pg.evaluate("document.documentElement.classList.contains('mob')") == (width == 390)
        pg.evaluate("src => openLb([{id: 1, src, taken_ts: 1700000000}, {id: 2, src, taken_ts: 1700000100}], 0)", IMG)
        expect(pg.locator("#lb")).to_be_visible()
        for a, n in (("close", "Schließen ×"), ("prev", "Zurück ‹"), ("next", "Weiter ›")):
            b = pg.locator(f'#lb button[data-a="{a}"]')
            assert b.evaluate("e => e.getBoundingClientRect().width") == 48
            _mittig(b, n)
        pg.locator('#lb button[data-a="next"] svg').click()              # Klick auf das Symbol selbst bedient den Knopf (data-a am Knopf)
        expect(pg.locator("#lbc")).to_contain_text("2/2")
        pg.locator('#lb button[data-a="close"] svg').click()
        expect(pg.locator("#lb")).to_be_hidden()
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("width", [390, 1280])
def test_weitere_runde_knoepfe_mittig(pw, url, width):
    pg = _seite(pw, url, width)
    try:
        pg.wait_for_selector(".hlnav button", timeout=ms(15000))
        for sel, n in (("#hadm", "Verwaltung (Zahnrad)"), (".hlnav button >> nth=0", "Start ‹"), (".hlnav button >> nth=1", "Start ›")):
            loc = pg.locator(sel)
            if loc.is_visible():
                assert abs(loc.evaluate("e => e.getBoundingClientRect().width - e.getBoundingClientRect().height")) <= 1
                _mittig(loc, n)
        for loc in pg.locator("button.hnav").all():
            if loc.is_visible():
                _mittig(loc, "Tour-Pfeil")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
