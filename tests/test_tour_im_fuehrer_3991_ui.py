"""3.99.1 – Tourseite: ruhige Zeile „Aus dem Wanderführer: Titel (Buch)“ (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch und Englisch).
Treffer sichtbar (zwei Treffer mit „ · “), kein Treffer und geplante Tour = keine Zeile, kein Seitenüberlauf am Handy, Klick führt zur Wanderführer-Seite.
Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt."""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from tests.helpers_ui import quiet, ms  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, math, json; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
def loop(lat0=48.0, lng0=11.0, r=0.01, n=120):
    return [(lat0 + r * math.sin(2 * math.pi * i / (n - 1)), lng0 + r * (1 - math.cos(2 * math.pi * i / (n - 1))), 500.0, i * 40000) for i in range(n)]
def tour(tid, name, **kw):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES(?,?,?,?,?,?,?,?,?,'t','komoot')", (tid, name, "hike", 1750000000, 1750003600, 6000, 3600, 200, 200))
    routes.store(tid, loop(**kw))
tour("z1", "Meine Runde am See")
tour("z2", "Ganz woanders", lat0=49.5, lng0=9.0)
for b, t in (("Rother Beispielland", "Seenrunde mit Gipfelblick"), ("Zweites Beispielbuch", "Gipfelrunde")):
    db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (b, t, json.dumps([[a, c, d] for a, c, d, _ in loop()]), 6.0, 200))
db.execute("INSERT INTO plans(name,sport,pts,km,ts) VALUES('Geplante Runde','hike',?,6.0,1750000000)", (json.dumps([[a, c, d] for a, c, d, _ in loop()]),))
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    tmp = tmp_path_factory.mktemp("tf")
    data = tmp / "data"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(150):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1); break
        except Exception:
            time.sleep(0.2)
    yield url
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


def _open(pw, url, hash_, width=1280, scheme="light", locale="de-DE"):
    b = pw.chromium.launch()
    ctx = b.new_context(locale=locale, viewport={"width": width, "height": 900 if width > 600 else 844}, color_scheme=scheme)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/{hash_}")
    pg.wait_for_selector("#tmeta, .prow, #main", timeout=ms(15000))
    quiet(pg, 1500)
    pg.browser_ = b
    return pg


def _shot(pg, name):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(d) / name))


@pytest.mark.parametrize("width,scheme", [(1280, "light"), (390, "light"), (390, "dark"), (1280, "dark")])
def test_treffer_sichtbar(app, pw, width, scheme):
    pg = _open(pw, app, "tour/z1", width, scheme)
    try:
        pg.wait_for_selector("#imbuch", timeout=ms(15000))
        txt = pg.inner_text("#imbuch")
        assert txt.startswith("Aus dem Wanderführer: ") and " · " in txt
        assert "Seenrunde mit Gipfelblick (Rother Beispielland)" in txt and "Gipfelrunde (Zweites Beispielbuch)" in txt
        assert pg.locator("#imbuch").count() == 1
        assert pg.evaluate("() => document.querySelector('#tmeta').nextElementSibling.id") == "imbuch"      # direkt unter Sportart/Datum
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")          # kein Seitenüberlauf (390 px)
        assert not pg.errors
        _shot(pg, f"tour-im-fuehrer-{width}-{scheme}.png")
    finally:
        pg.browser_.close()


def test_klick_fuehrt_zur_wanderfuehrer_seite(app, pw):
    pg = _open(pw, app, "tour/z1")
    try:
        pg.wait_for_selector("#imbuch a", timeout=ms(15000))
        pg.click("#imbuch a >> nth=0")
        pg.wait_for_function("() => location.hash.startsWith('#/wanderfuehrer')", timeout=ms(15000))
    finally:
        pg.browser_.close()


def test_englisch(app, pw):
    pg = _open(pw, app, "tour/z1", locale="en-GB")
    try:
        pg.evaluate("() => localStorage.setItem('lang','en')")
        pg.reload(); quiet(pg, 1500)
        pg.wait_for_selector("#imbuch", timeout=ms(15000))
        txt = pg.inner_text("#imbuch")
        assert txt.startswith("From the guidebook: ") and "Seenrunde mit Gipfelblick (Rother Beispielland)" in txt
    finally:
        pg.browser_.close()


def test_kein_treffer_keine_zeile(app, pw):
    pg = _open(pw, app, "tour/z2", 390)
    try:
        quiet(pg, 1500)
        assert pg.locator("#imbuch").count() == 0
    finally:
        pg.browser_.close()


def test_geplante_tour_keine_zeile(app, pw):
    pg = _open(pw, app, "plan/1", 390)
    try:
        quiet(pg, 1500)
        assert pg.locator("#imbuch").count() == 0 and pg.locator(".tguide").count() == 0
    finally:
        pg.browser_.close()
