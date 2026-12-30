"""3.127.0 Datenpflege (Browser, Chromium): „Unplausible Touren“ hat „Nicht mehr anzeigen“ statt „Ausblenden“ (Tooltip), die Tour bleibt sichtbar und behält ihre Fotos; Werkzeug-Zeile
„Nicht mehr angezeigt“ mit „Wieder anzeigen“; „Fotos ohne Tour“ nennt die Fotos ausgeblendeter Touren; Englisch, Französisch, Spanisch. Künstliche Touren, kein Netz."""
import json
import os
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
for key, day, name, spec in (("a", 6, "Fahrt am Ende A", [("w", 2000), ("d", 60), ("p", 20)]), ("b", 8, "Fahrt am Ende B", [("w", 2000), ("d", 60), ("p", 20)]),
                             ("c", 9, "Tour mit Fotos", [("w", 2000)])):
    ids[key] = tracks.adopt(gpx(day, spec), key + ".gpx", name=name)[0]["id"]
t = db.one("SELECT start_ts FROM tours WHERE id=?", (ids["c"],))["start_ts"]
for i in range(2):
    db.execute("INSERT INTO photos(path,taken_ts,tour_id,manual) VALUES(?,?,?,0)", ("/x/c%%d.jpg" %% i, t + 60 + i, ids["c"]))
print(json.dumps(ids))
"""


def _wait(url):
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            return
        except Exception:
            time.sleep(0.2)


def _api(url, path, body=None, method=None):
    r = urllib.request.Request(url + path, data=json.dumps(body or {}).encode() if body is not None else None, headers={"content-type": "application/json"}, method=method)
    return json.loads(urllib.request.urlopen(r, timeout=30).read() or b"{}")


@pytest.fixture(scope="module")
def app_ids(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    d = tmp_path_factory.mktemp("dpstill")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(d / "data")}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(d / "data")))
    assert out.returncode == 0, out.stderr
    ids = json.loads(out.stdout.strip().splitlines()[-1])
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, DATA_DIR=str(d / "data"), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    for versuch in range(3):                          # im Build ist die Prüfung einmal gescheitert: wiederholen und das Protokoll zeigen statt mit leerer Liste weiterzutesten
        _api(url, "/api/datenpflege/pruefen", {})
        for _ in range(600):
            j = _api(url, "/api/jobs")
            if not j.get("running"):
                break
            time.sleep(0.2)
        if _api(url, "/api/datenpflege")["zuletzt"]:
            break
        print("Datenpflege-Prüfung gescheitert:", json.dumps(j)[-3000:])
    assert _api(url, "/api/datenpflege")["zuletzt"], j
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


def _page(pw, url, width=390, lang=None, tab="unplausibel"):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 1000})
    if lang:
        ctx.add_init_script(f"try{{localStorage.setItem('lang','{lang}')}}catch(e){{}}")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/admin?tab=pflege&p={tab}")
    pg.browser_ = b
    return pg


def _no_hscroll(pg):
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1"), "horizontaler Seitenlauf"


def test_knopf_tooltip_markieren_und_wieder_anzeigen(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url)
    try:
        lis = pg.locator("#dpfl-unplausibel li.pfli")
        expect(lis).to_have_count(2, timeout=ms(20000))
        e = lis.filter(has_text="Fahrt am Ende A")
        expect(e.locator("[data-ihide]")).to_have_count(0)                                       # kein „Ausblenden“ in der Datenpflege
        assert "Ausblenden" not in " ".join(pg.locator("#dpfl-unplausibel button").all_inner_texts())
        k = e.locator("[data-istill]")
        expect(k).to_have_text("Nicht mehr anzeigen")
        assert k.get_attribute("title") == "Die Tour bleibt sichtbar, ihre Fotos bleiben zugeordnet. Sie wird in der Datenpflege nicht mehr gemeldet."
        assert k.bounding_box()["height"] >= 32
        _no_hscroll(pg)
        k.click()
        expect(lis).to_have_count(1, timeout=ms(20000))
        expect(pg.locator('.dpfr[data-k="unplausibel"] .dpfn')).to_have_text("1")
        assert any(t["id"] == ids["a"] for t in _api(url, "/api/tours"))                           # Tour bleibt sichtbar
        expect(pg.locator('[data-wn="still"]')).to_have_text("(1)")
        pg.locator('[data-dpf-w="still"]').click()
        w = pg.locator("#dpfw-still")
        expect(w.locator("li")).to_have_count(1, timeout=ms(20000))
        expect(w).to_contain_text("Fahrt am Ende A")
        _no_hscroll(pg)
        w.get_by_role("button", name="Wieder anzeigen").click()
        expect(pg.locator('.dpfr[data-k="unplausibel"] .dpfn')).to_have_text("2", timeout=ms(20000))
        expect(w).to_contain_text("Keine Tour ist auf „Nicht mehr anzeigen“ gestellt", timeout=ms(20000))      # das geöffnete Werkzeug bleibt und sagt es
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_hinweis_fotos_ausgeblendeter_touren(pw, app_ids):
    from playwright.sync_api import expect
    url, ids = app_ids
    r = _api(url, f"/api/tours/{ids['c']}/hide", {"hide": True, "bestaetigt": True})
    assert r["ok"]
    pg = _page(pw, url, tab="fotos_ohne_tour")
    try:
        zeile = pg.locator('.dpfr[data-k="fotos_ohne_tour"]')
        expect(zeile.locator(".dpfsub")).to_contain_text("2 davon gehören zu ausgeblendeten Touren – Einblenden holt sie zurück", timeout=ms(20000))
        _no_hscroll(pg)
    finally:
        pg.browser_.close()
        _api(url, f"/api/tours/{ids['c']}/hide", {"hide": False})


@pytest.mark.parametrize("lang,knopf,tip", [("en", "Stop showing", "The tour stays visible, its photos stay assigned. It is no longer reported in Data care."),
                                            ("fr", "Ne plus afficher", "Le parcours reste visible, ses photos restent associées."),
                                            ("es", "No mostrar más", "La ruta sigue visible, sus fotos siguen asignadas.")])
def test_sprachen(pw, app_ids, lang, knopf, tip):
    from playwright.sync_api import expect
    url, ids = app_ids
    pg = _page(pw, url, width=820, lang=lang)
    try:
        k = pg.locator("#dpfl-unplausibel [data-istill]").first
        expect(k).to_have_text(knopf, timeout=ms(20000))
        assert (k.get_attribute("title") or "").startswith(tip)
        _no_hscroll(pg)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
