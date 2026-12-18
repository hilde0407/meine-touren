"""3.123.0 Doppelte Touren zusammenführen (Chromium): „Behalten …“ je Zeile neben „Löschen …“, Blatt „Dieselbe Tour zusammenführen“ mit Zahlen, Abbrechen ändert nichts,
„Zusammenführen“ legt die andere Tour nach „Zuletzt gelöscht“ und übernimmt, Meldung „Andere Tour wiederherstellen“; 390 px (Tippflächen >= 44 px, kein waagerechter Lauf), hell/dunkel, Englisch.
Nur Wegwerf-Daten (künstliche Strecken, kein Netz)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests.helpers_ui import free_port, wait_http, ms
from tests.test_daten_pflege_3960_ui import _auf, _lage, _page, _seite  # noqa: F401
from tests.test_wiederherstellung_340_ui import _contrast, _no_hscroll, _req, _shot, expect, pw  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TL = ms(20000)

SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from datetime import datetime, timedelta, timezone
from app import db, tracks
db.init()
def gpx(day, minute=0, n=400, schritt=0.00005):
    t0 = datetime(2026, 7, day, 6, minute, tzinfo=timezone.utc)
    pts = []
    for i in range(n):
        t = (t0 + timedelta(seconds=5 * i)).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ")
        pts.append('<trkpt lat="%%.6f" lon="10.000000"><ele>%%s</ele><time>%%s</time></trkpt>' %% (46.5 + i * schritt, 1500 + i * 0.2, t))
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"
a, _ = tracks.adopt(gpx(1), "a.gpx", name="Alpha", ident="keep1")
b, _ = tracks.adopt(gpx(1, 1, 395), "a2.gpx", name="Alpha Kopie <b>X</b>", ident="alt1")
tracks.adopt(gpx(3), "c.gpx", name="Tour 03.07.2026")
tracks.adopt(gpx(7), "g.gpx", name="Gamma Runde")
db.execute("INSERT INTO tour_notes(id,note) VALUES('keep1','Eigene Notiz')")
db.execute("INSERT INTO tour_notes(id,note) VALUES('alt1','Notiz der Uhr')")
for i in range(2):
    db.execute("INSERT INTO photos(path,mtime,size,taken_ts,lat,lng,tour_id,manual) VALUES(?,1,1,1,46.5,10.0,'alt1',1)", ('/p/f%%d.jpg' %% i,))
tracks.add_tag('alt1', 'Familie')
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("zf3123")
    data = d / "data"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    port = free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1", TILE_FETCH="0")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    wait_http(url + "/api/version")
    yield {"url": url, "data": data}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


@pytest.mark.parametrize("breite,scheme,lang", [(1280, "light", "de"), (390, "light", "de"), (390, "dark", "de"), (390, "light", "en")])
def test_blatt_zahlen_und_tippflaechen(pw, app, breite, scheme, lang):
    pg = _page(pw, app, width=breite, height=900, scheme=scheme, lang=lang)
    try:
        _seite(pg, app)
        l = _auf(pg, "duplikate")
        for b in l.locator("[data-pfl-keep], [data-pfl-del]").all():
            bb = b.bounding_box()
            assert bb["height"] >= 43.5 and bb["width"] >= 43.5, bb          # Regel 47
        assert l.locator("[data-pfl-keep]").count() == 2 and l.locator("[data-pfl-del]").count() == 2
        assert _no_hscroll(pg)
        l.locator(".pflt", has_text="Alpha").first.locator("[data-pfl-keep]").click()      # Alpha behalten, die Kopie kommt hinein
        box = pg.locator(".uibox")
        de = lang == "de"
        expect(box.locator("h2")).to_have_text("Dieselbe Tour zusammenführen" if de else "Merge the same tour")
        expect(box).to_contain_text("Alpha Kopie <b>X</b>")                           # Namen als Text, nie als HTML
        expect(box.locator(".pflzf li")).to_have_count(3, timeout=TL)
        txt = box.locator(".pflzf").inner_text()
        if de:
            assert "Notiz wird unter deine Notiz angehängt" in txt and "2 Fotos (fest zugeordnet)" in txt and "1 Schlagwort" in txt
        else:
            assert "Note is appended below your note" in txt and "2 photos (assigned manually)" in txt and "1 tag" in txt
        assert box.locator("#dok").inner_text() == ("Zusammenführen" if de else "Merge") and box.locator("#dok").is_enabled()
        for sel in ("#dok", "#dx"):
            bb = box.locator(sel).bounding_box()
            assert bb["height"] >= 43.5, (sel, bb)
        assert _no_hscroll(pg) and pg.evaluate("() => { const r = document.querySelector('.uibox').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 0.5; }")
        assert _contrast(pg, ".uibox .mut") >= 4.5
        _shot(pg, f"zf-{breite}-{scheme}-{lang}.png")
        box.locator("#dx").click()
        expect(pg.locator(".uibox")).to_have_count(0)
        assert _lage(app)[1]["duplikate"] == 1 and len(_req(app, "/api/papierkorb")["touren"]) == 0       # Abbrechen ändert nichts
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_zusammenfuehren_und_wiederherstellen(pw, app):
    pg = _page(pw, app)
    try:
        _seite(pg, app)
        l = _auf(pg, "duplikate")
        l.locator(".pflt", has_text="Alpha Kopie").locator("[data-pfl-keep]").click()           # die Kopie bleibt, Alpha wird hineingeführt
        box = pg.locator(".uibox")
        expect(box.locator(".pflzf")).to_be_visible(timeout=TL)
        expect(box.locator(".pflzf")).to_contain_text("Notiz wird unter deine Notiz angehängt")
        box.locator("#dok").click()
        t = pg.locator("#mttoast")
        expect(t).to_contain_text("Touren zusammengeführt", timeout=TL)
        expect(t.locator("button")).to_have_text("Andere Tour wiederherstellen")
        ids = {x["id"] for x in _req(app, "/api/tours")}
        assert "alt1" in ids and "keep1" not in ids and [x["id"] for x in _req(app, "/api/papierkorb")["touren"]] == ["keep1"]
        assert _req(app, "/api/tours/alt1/tagebuch")["notiz"]["text"].startswith("Notiz der Uhr\n\n———") and _req(app, "/api/tours/alt1/tagebuch")["notiz"]["text"].endswith("Eigene Notiz")
        expect(pg.locator('[data-dpf-ans="duplikate"]')).to_have_count(0, timeout=TL)              # Paar ist weg
        t.locator("button").click()
        expect(t).to_contain_text("Tour wiederhergestellt", timeout=TL)
        assert {"alt1", "keep1"} <= {x["id"] for x in _req(app, "/api/tours")} and _req(app, "/api/papierkorb")["n"] == 0
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
