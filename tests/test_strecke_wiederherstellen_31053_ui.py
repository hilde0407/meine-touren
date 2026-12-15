"""3.105.3 Browser (Chromium, 390 px, hell/dunkel, DE/EN): Daten & Pflege am Handy.
* „Touren ohne gespeicherte Strecke“ zählt nur Touren ohne Strecke UND ohne Original-GPX; je Fall der passende Hilfetext (Komoot / lokal ohne GPX).
* Keine Leerlücke zwischen der letzten Zeile und „Fotos ohne Ort: nicht mehr gemeldet.“.
* In der App (runder Aufzeichnen-Knopf über der festen Leiste) bleibt „Wieder anzeigen“ am Seitenende vollständig sichtbar und anklickbar."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.helpers_ui import free_port, settled, wait_http, ms  # noqa: E402
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_app_aufzeichnen_349_ui import _mock  # noqa: E402
from tests.test_wiederherstellung_340_ui import _contrast, _im_fenster, _no_hscroll, _page, expect, pw  # noqa: F401,E402

TL = ms(20000)
KOMOOT = "Die Strecke fehlt lokal. Holen: Verwaltung → Touren holen → Komoot → „Fehlende Strecken holen“."
LOKAL = "Strecke und Original-GPX fehlen. Die GPX-Datei neu importieren: Verwaltung → Touren holen → Dateien importieren."
LOKAL_EN = "Track and original GPX are missing. Import the GPX file again: Admin → Fetch tours → Import files."

SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
import math
from datetime import datetime, timedelta, timezone
from app import db, tracks, routes
db.init()
t0 = datetime(2021, 12, 5, 15, 10, 17, tzinfo=timezone.utc)
def pt(i):
    a = 2 * math.pi * i / 499
    t = (t0 + timedelta(seconds=5 * i)).strftime('%%Y-%%m-%%dT%%H:%%M:%%SZ')
    return f'<trkpt lat="{48.0 + 0.004 * math.sin(a):.6f}" lon="{8.0 + 0.006 * (1 - math.cos(a)):.6f}"><ele>{400 + 0.02 * i:.1f}</ele><time>{t}</time></trkpt>'
pts = ''.join(pt(i) for i in range(500))
g = '<?xml version="1.0"?><gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + pts + '</trkseg></trk></gpx>'
t, _ = tracks.adopt(g, 'a.gpx', name='Nur Anzeige-Strecke fehlt')
routes.path_full(t['id']).unlink(); routes.path_small(t['id']).unlink()
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES('zl1','Lokal ohne alles','hike',1600000000,1600003600,5000,3600,100,100,48.0,8.0,'tour_recorded','local')")
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES('k1','Komoot ohne Strecke','hike',1610000000,1610003600,5000,3600,100,100,48.0,8.0,'tour_recorded','komoot')")
db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,lat,lng) VALUES('a.jpg',1,1,1,NULL,NULL,NULL),('b.jpg',1,1,2,NULL,NULL,NULL)")
db.put('datenpflege_hinweis_aus_fotos_ohne_ort', 1)
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("sw31053")
    data = d / "data"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    port = free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    wait_http(url + "/api/version")
    yield {"url": url, "data": data}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


@pytest.mark.parametrize("scheme,lang", [("light", "de"), ("dark", "en")])
def test_ui_ohne_strecke_hilfe_leerluecke_und_seitenende(pw, app, scheme, lang):
    en = lang == "en"
    pg = _page(pw, app, width=390, height=844, scheme=scheme, lang=lang)
    pg.context.add_init_script(_mock(ver="3.105.3"))                       # App: runder Aufzeichnen-Knopf ragt über die feste Leiste
    row = '.dpfr[data-k="ohne_strecke"]'
    try:
        assert pg.context.request.post(app["url"] + "/api/datenpflege/hinweis", data={"id": "fotos_ohne_ort", "aus": True}).ok      # Ausgangslage (der Lauf davor hat „Wieder anzeigen“ gedrückt)
        pg.goto(app["url"] + "#/admin?tab=pflege")
        expect(pg.locator(row)).to_have_count(1, timeout=TL)
        expect(pg.locator(row + " .dpfn")).to_have_text("2", timeout=TL)              # Komoot ohne Strecke + lokal ohne GPX; die Tour mit GPX zählt nicht
        expect(pg.locator(row + " .dpfe")).to_have_text("The track is missing locally. Fetch it: Admin → Get tours → Komoot → “Fetch missing tracks”." if en else KOMOOT)
        expect(pg.locator(row + " .dpfstr")).to_have_text(LOKAL_EN if en else LOKAL)
        assert _contrast(pg, row + " .dpfstr") >= 4.5
        pg.locator(row + " [data-dpf-ans]").click()
        expect(pg.locator("#dpfl-ohne_strecke li")).to_have_count(2, timeout=TL)
        assert pg.locator("#dpfl-ohne_strecke li").filter(has_text="Nur Anzeige-Strecke fehlt").count() == 0
        expect(pg.locator("#dpfl-ohne_strecke li").filter(has_text="Lokal ohne alles").locator("span span")).to_have_text("local, without original GPX" if en else "lokal, ohne Original-GPX")
        pg.locator(row + " [data-dpf-ans]").click()
        # keine Leerlücke vor „nicht mehr gemeldet“
        settled(pg)
        luecke = pg.evaluate("() => { const a = document.querySelector('.dpfrows').getBoundingClientRect().bottom, b = document.querySelector('.dpfaus').getBoundingClientRect().top; return b - a; }")
        assert -1 <= luecke <= 12, luecke
        # App-Leiste mit rundem Knopf: „Wieder anzeigen“ vollständig sichtbar und anklickbar
        expect(pg.locator("#tabbar.app a.trec")).to_have_count(1, timeout=TL)
        pg.evaluate("() => document.querySelector('[data-dpf-ein]').scrollIntoView({block: 'end'})")
        settled(pg)
        r = pg.evaluate("""() => { const b = document.querySelector('[data-dpf-ein]'), q = b.getBoundingClientRect(), c = document.querySelector('#tabbar .trc').getBoundingClientRect(),
            top = Math.min(document.querySelector('#tabbar').getBoundingClientRect().top, c.top), e = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
            return {bottom: q.bottom, top, hit: !!e && b.contains(e), h: q.height}; }""")
        assert r["bottom"] <= r["top"] + 0.5 and r["hit"] and r["h"] >= 44, r
        # Seitenende: der letzte Inhalt liegt über dem Aufzeichnen-Knopf
        pg.evaluate("() => scrollTo(0, document.documentElement.scrollHeight)")
        settled(pg)
        ende = pg.evaluate("() => { const l = [...document.querySelectorAll('main *, #app *, body > *')].filter(e => e.offsetParent && !e.closest('#tabbar')); let m = 0; for (const e of l) { const b = e.getBoundingClientRect().bottom; if (b > m && b < innerHeight + 5) m = b; } return [m, document.querySelector('#tabbar .trc').getBoundingClientRect().top]; }")
        assert ende[0] <= ende[1] + 0.5, ende
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf")
        pg.evaluate("() => scrollTo(0, 0)")
        pg.locator("[data-dpf-ein]").scroll_into_view_if_needed()
        pg.locator("[data-dpf-ein]").click()
        expect(pg.locator('.dpfr[data-k="fotos_ohne_ort"]')).to_have_count(1, timeout=TL)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
