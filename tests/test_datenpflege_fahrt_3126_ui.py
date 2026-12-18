"""3.126.0 Datenpflege (Browser, Chromium): „Unplausible Touren“ zeigt je Tour die Zeile zur Fahrt, „Fahrt abschneiden“ (nur am Ende/Anfang), Meldung an der Stelle der Aktion,
„Alles Sinnvolle beheben“ nennt die Fahrten, Letzte Läufe, Englisch, 390 und 820 px ohne seitliches Laufen. Künstliche Touren."""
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
from tests.helpers_ui import ms  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent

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
for key, day, name, spec in (("ende", 6, "Fahrt am Ende", [("w", 2000), ("d", 60), ("p", 20)]),
                              ("ende2", 8, "Zweite Fahrt am Ende", [("w", 2000), ("d", 60), ("p", 20)]),
                              ("mitte", 5, "Fahrt in der Mitte", [("w", 1000), ("d", 60), ("w", 1000)]),
                              ("ohne", 7, "Ohne Auffälligkeit", [("w", 2000)])):
    ids[key] = tracks.adopt(gpx(day, spec), key + ".gpx", name=name)[0]["id"]
print(json.dumps(ids))
"""


def _wait(url):
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            return
        except Exception:
            time.sleep(0.2)


def _api(url, path, body=None):
    r = urllib.request.Request(url + path, data=json.dumps(body or {}).encode() if body is not None else None, headers={"content-type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=30).read() or b"{}")


@pytest.fixture(scope="module")
def app_ids(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    d = tmp_path_factory.mktemp("dpfahrt")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(d / "data")}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(d / "data")))
    assert out.returncode == 0, out.stderr
    ids = json.loads(out.stdout.strip().splitlines()[-1])
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, DATA_DIR=str(d / "data"), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    _api(url, "/api/datenpflege/pruefen", {})
    for _ in range(200):
        j = _api(url, "/api/datenpflege")
        if j["zuletzt"]:
            break
        time.sleep(0.2)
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


def _page(pw, url, width=390, lang=None):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 1000})
    if lang:
        ctx.add_init_script(f"try{{localStorage.setItem('lang','{lang}')}}catch(e){{}}")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/admin?tab=pflege&p=unplausibel")
    pg.browser_ = b
    return pg


def _no_hscroll(pg):
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"), "horizontaler Seitenlauf"


def _li(pg, name):
    return pg.locator("#dpfl-unplausibel li.pfli").filter(has_text=name)


def test_zeilen_knoepfe_und_abschneiden_an_der_stelle_der_aktion(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url)
    try:
        expect(pg.locator("#dpfl-unplausibel li.pfli")).to_have_count(3, timeout=ms(20000))
        zeile = pg.locator('.dpfr[data-k="unplausibel"]')
        expect(zeile.locator(".dpfn")).to_have_text("3")                                          # eine Zeile, eine Zahl: Touren, die zu entscheiden sind
        e = _li(pg, "Zweite Fahrt am Ende")
        txt = e.locator(".pflfahrt").inner_text()
        assert re.search(r"^Fahrt am Ende: 4,\d km, ab \d\d:\d\d, 5\d km/h \(Wertung 4,\d km/h\)", txt.replace("\u00a0", " ")), txt
        expect(e.get_by_role("button", name="Fahrt abschneiden")).to_have_count(1)
        expect(e.get_by_role("button", name="Track korrigieren")).to_have_count(1)
        m = _li(pg, "Fahrt in der Mitte")
        assert m.locator(".pflfahrt").inner_text().startswith("Fahrt in der Mitte:")
        expect(m.get_by_role("button", name="Fahrt abschneiden")).to_have_count(0)               # in der Mitte entscheidet der Dialog
        expect(m.get_by_role("button", name="Track korrigieren")).to_have_count(1)
        assert e.get_by_role("button", name="Fahrt abschneiden").bounding_box()["height"] >= 32
        _no_hscroll(pg)
        e.get_by_role("button", name="Fahrt abschneiden").click()
        expect(pg.locator("#dpfmsg")).to_contain_text("Fahrt abgeschnitten", timeout=ms(20000))
        expect(pg.locator("#dpfl-unplausibel li.pfli")).to_have_count(2, timeout=ms(20000))
        expect(zeile.locator(".dpfn")).to_have_text("2")
        expect(pg.locator("#dpfh .dpfpl li").first).to_contain_text("Fahrten")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_sammelknopf_nennt_fahrten_kuerzt_nur_eindeutige_und_ist_rueckgaengig(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url)
    try:
        expect(pg.locator("#dpfgo")).to_be_enabled(timeout=ms(20000))
        pg.locator("#dpfgo").click()
        dlg = pg.locator(".uibox")
        expect(dlg).to_contain_text("Fahrt am Ende oder Anfang abschneiden", timeout=ms(20000))
        dlg.get_by_role("button", name="Beheben").click()
        expect(pg.locator("#dpfmsg")).to_contain_text("Tour angepasst", timeout=ms(30000))
        expect(pg.locator("#dpfmsg")).to_contain_text("abgeschnitten")
        expect(pg.locator("#dpfl-unplausibel li.pfli, #dpf .dpfr[data-k=unplausibel] .dpfn").first).to_be_visible()
        assert pg.locator('.dpfr[data-k="unplausibel"] .dpfn').inner_text() == "1"                # die Fahrt in der Mitte bleibt eine Entscheidung
        _no_hscroll(pg)
        pg.locator("#dpfh [data-dpf-undo]").first.click()
        expect(pg.locator("#dpfhmsg")).to_contain_text("wiederhergestellt", timeout=ms(20000))
        assert pg.locator('.dpfr[data-k="unplausibel"] .dpfn').inner_text() == "2"
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("lang,erwartet", [("en", "Ride at the end:"), ("fr", "Trajet à la fin"), ("es", "Trayecto al final")])
def test_sprachen_und_tablet(pw, app_ids, lang, erwartet):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, width=820, lang=lang)
    try:
        expect(pg.locator("#dpfl-unplausibel .pflfahrt").first).to_be_visible(timeout=ms(20000))
        alle = " ".join(pg.locator("#dpfl-unplausibel .pflfahrt").all_inner_texts())
        assert erwartet in alle and "Fahrt" not in alle and "Wertung" not in alle, alle
        _no_hscroll(pg)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
