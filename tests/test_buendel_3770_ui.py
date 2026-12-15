"""3.77.0 – Tourenliste (Browser, Chromium): mehrfach gelaufene Strecken als EINE aufklappbare Zeile. Alle Daten konstruiert (vier Läufe derselben Strecke, ein Einzelgänger)."""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from tests.helpers_ui import filter_oeffnen, quiet, waehle, ms  # noqa: E402,F401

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
tour("w1", 1683712800, "Wispertrail – Schwälbchen’s Flug", 6000, 7200, 300)
tour("w2", 1717236000, "Wispertrail – Schwälbchen’s Flug", 6100, 7500, 310)
tour("w3", 1726308000, "Wispertrail – Herbstflug", 6050, 7000, 305)
tour("w4", 1754301600, "Wispertrail – Schwälbchen’s Flug", 6200, 6900, 320)
tour("e1", 1754388000, "Einzelrunde", 6000, 7000, 300, lat0=49.5)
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


def _page(pw, url, width=1280, height=1000):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": height}, mt_buendel=True)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/tours")
    pg.wait_for_selector("#tl a.tr, #tl .trg", timeout=ms(15000))
    pg.wait_for_selector("#tl .trg", timeout=ms(15000))               # die Wiederholungs-Auswertung kommt nach
    pg.browser_ = b
    return pg


def test_vier_laeufe_eine_zeile_aufklappen_umschalter(pw, url):
    pg = _page(pw, url)
    try:
        expect(pg.locator("#tl .trg")).to_have_count(1)
        expect(pg.locator("#tl > a.tr")).to_have_count(1)                                   # nur „Einzelrunde“ ist eine normale Zeile
        b = pg.locator("#tl .trgb")
        expect(b).to_have_attribute("aria-expanded", "false")
        txt = b.inner_text()
        assert "Wispertrail – Schwälbchen’s Flug" in txt and "4×" in txt and "zuletzt 04.08.2025" in txt
        assert "6,2" in txt and "320" in txt                                                 # Werte der neuesten Tour (km, Aufstieg)
        expect(pg.locator("#tl .trgl a.tr")).to_have_count(4)
        expect(pg.locator("#tl .trgl")).to_be_hidden()
        expect(pg.locator("#tl .trgb svg.mini path")).to_have_count(1)                        # Streckenbild kommt auch in der gebündelten Zeile an (patchMinis)
        pg.locator("#tl .trgb").focus()
        pg.keyboard.press("Enter")                                                           # per Tastatur aufklappen
        expect(b).to_have_attribute("aria-expanded", "true")
        expect(pg.locator("#tl .trgl a.tr")).to_have_count(4)
        expect(pg.locator("#tl .trgl a.tr").first).to_be_visible()
        assert "04.08.2025" in pg.locator("#tl .trgl a.tr").first.inner_text()               # neueste zuerst
        pg.locator("#tl .trgl a.tr").nth(3).click()                                          # Einzeltour öffnet wie bisher
        expect(pg).to_have_url(f"{url}/#/tour/w1")
        pg.go_back()
        pg.wait_for_selector("#tl .trg", timeout=ms(15000))
        expect(pg.locator("#tl .trgb")).to_have_attribute("aria-expanded", "true")           # Auf-Zustand bleibt in der Sitzung
        pg.locator("#tl .trgb").click()
        expect(pg.locator("#tl .trgl")).to_be_hidden()
        # Umschalter aus: vier einzelne Zeilen (plus Einzelrunde), Zustand bleibt nach Neuladen
        pg.locator("#tlbdc").uncheck()
        expect(pg.locator("#tl .trg")).to_have_count(0)
        expect(pg.locator("#tl > a.tr")).to_have_count(5)
        pg.reload()
        pg.wait_for_selector("#tlbdc", timeout=ms(15000))
        expect(pg.locator("#tlbdc")).not_to_be_checked()
        pg.wait_for_function("() => Object.keys(REP).length > 0", timeout=ms(15000))
        expect(pg.locator("#tl > a.tr")).to_have_count(5)
        pg.locator("#tlbdc").check()
        expect(pg.locator("#tl .trg")).to_have_count(1)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_filter_zaehlt_nur_sichtbare_touren(pw, url):
    pg = _page(pw, url)
    try:
        waehle(pg, "#fy", "2024")                                                      # w2 + w3
        expect(pg.locator("#tl .trg")).to_have_count(1)
        expect(pg.locator("#tl .trgb")).to_contain_text("2×")
        expect(pg.locator("#tl .trgb .repl")).to_have_text("(2 weitere nicht in der Liste)")      # 3.77.1: w1 und w4 sind per Jahresfilter ausgeblendet
        expect(pg.locator("#tl .trgl a.tr")).to_have_count(2)
        expect(pg.locator("#cnt")).to_contain_text("2 Touren")                               # die Kopfzeile zählt Touren, nicht Zeilen
        waehle(pg, "#fy", "0")
        pg.fill("#q", "Herbstflug")                                                          # nur w3: normale Zeile mit Badge wie bisher
        expect(pg.locator("#tl .trg")).to_have_count(0)
        expect(pg.locator("#tl > a.tr")).to_have_count(1)
        expect(pg.locator("#tl > a.tr .rep")).to_contain_text("4×")
        pg.fill("#q", "")
        pg.select_option("#so", "km")                                                        # Sortierung bleibt: Bündel an der Stelle seiner ersten Tour
        expect(pg.locator("#tl > *")).to_have_count(2)
        assert pg.locator("#tl > *").first.get_attribute("class").startswith("trg")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_handy_390_ohne_waagerechtes_scrollen(pw, url):
    pg = _page(pw, url, 390, 800)
    try:
        sw = pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
        assert sw[0] <= sw[1], sw
        pg.locator("#tl .trgb").click()
        expect(pg.locator("#tl .trgl a.tr").first).to_be_visible()
        sw = pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
        assert sw[0] <= sw[1], sw
        box = pg.locator("#tl .trgb").bounding_box()
        assert box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= 390
        assert pg.locator("#tlbdc").is_visible()
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_badge_nennt_ausgeblendete_touren_3771(pw, url):
    pg = _page(pw, url)
    try:
        # ungefiltert: alle vier sichtbar -> kein Zusatz
        expect(pg.locator("#tl .trgb .rep")).to_contain_text("4×")
        expect(pg.locator("#tl .rep .repl")).to_have_count(0)
        pg.locator("#tlbdc").uncheck()                                                       # auch ungebündelt: keiner fehlt, also kein Zusatz
        expect(pg.locator("#tl > a.tr")).to_have_count(5)
        expect(pg.locator("#tl .repl")).to_have_count(0)
        pg.locator("#tlbdc").check()
        # Filter trifft 1 von 4 -> normale Zeile mit „3 weitere“ und Tooltip mit Datum + Name
        pg.fill("#q", "Herbstflug")
        expect(pg.locator("#tl .trg")).to_have_count(0)
        rep = pg.locator("#tl > a.tr .rep")
        expect(rep).to_contain_text("4×")
        expect(rep.locator(".repl")).to_have_text("(3 weitere nicht in der Liste)")
        expect(rep.locator(".reps")).to_be_hidden()                                          # Kurzform nur am Handy
        title = rep.get_attribute("title")
        assert title.startswith("Weitere Touren dieser Strecke:") and "10.05.2023 (Wispertrail – Schwälbchen’s Flug)" in title and "04.08.2025" in title and "Herbstflug" not in title, title
        # Filter trifft 3 von 4 -> Bündel „3×“ mit „1 weitere“
        pg.fill("#q", "Schwälbchen")
        expect(pg.locator("#tl .trgb .rep")).to_contain_text("3×")
        expect(pg.locator("#tl .trgb .repl")).to_have_text("(1 weitere nicht in der Liste)")
        assert "14.09.2024 (Wispertrail – Herbstflug)" in pg.locator("#tl .trgb .rep").get_attribute("title")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_badge_zusatz_handy_390_3771(pw, url):
    pg = _page(pw, url, 390, 800)
    try:
        pg.fill("#q", "Herbstflug")
        rep = pg.locator("#tl > a.tr .rep")
        expect(rep.locator(".reps")).to_have_text("+3 ausgeblendet")
        expect(rep.locator(".repl")).to_be_hidden()
        sw = pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
        assert sw[0] <= sw[1], sw
        box = rep.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= 390, box
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
