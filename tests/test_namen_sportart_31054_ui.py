"""3.105.4 Browser (Chromium, 390 px, hell/dunkel, DE/EN): Namen passend zur Sportart.
* Umbenennen-Dialog einer Gleitschirm-Tour schlägt „Gleitschirmflug …“ vor (Wort aus dem Katalog, nicht „Tour“).
* „Sportart ändern“ auf Gleitschirm passt den Standardnamen an und meldet es; ein eigener Name bleibt.
* Daten & Pflege: Zeile „Noch mit Standardname“ zeigt „n Namen passen nicht zur Sportart“, „Ansehen“ Alt → Neu, „Anpassen“ und „Rückgängig machen“."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.helpers_ui import free_port, settled, wait_http, ms  # noqa: E402
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_wiederherstellung_340_ui import _contrast, _im_fenster, _no_hscroll, _page, expect, pw  # noqa: F401,E402

TL = ms(20000)

SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
import math
from datetime import datetime, timedelta, timezone
from app import db, tracks
db.init()
def gpx(day):
    t0 = datetime(2024, 5, day, 6, 57, tzinfo=timezone.utc)
    def pt(i):
        a = 2 * math.pi * i / 299
        t = (t0 + timedelta(seconds=5 * i)).strftime('%%Y-%%m-%%dT%%H:%%M:%%SZ')
        return f'<trkpt lat="{47.7 + 0.004 * math.sin(a):.6f}" lon="{11.5 + 0.006 * (1 - math.cos(a)):.6f}"><ele>{900 + 0.1 * i:.1f}</ele><time>{t}</time></trkpt>'
    return '<?xml version="1.0"?><gpx version="1.1" creator="t" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + ''.join(pt(i) for i in range(300)) + '</trkseg></trk></gpx>'
# g1: Gleitschirm mit Wanderung-Standardname (Vorschläge, Datenpflege); g2: Wandern mit Standardname (Sportart ändern); g3: eigener Name; k1: Komoot mit Standardname
for day, name, sport in ((19, 'Wanderung 19.05.2024 08:57', 'paraglide'), (20, 'Wanderung 20.05.2024 08:57', 'hike'), (21, 'Mein Flug am Brauneck', 'hike')):
    t, _ = tracks.adopt(gpx(day), 'a.gpx', name=name)
    db.execute('UPDATE tours SET sport=? WHERE id=?', (sport, t['id']))
    print(day, t['id'])
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES('k1','Wanderung 22.05.2024 10:00','paraglide',1716360000,1716363600,5000,3600,100,100,NULL,NULL,'tour_recorded','komoot')")
for r in db.query('SELECT lat,lng FROM tours WHERE lat IS NOT NULL'):
    db.execute('INSERT OR REPLACE INTO geocache(k,name,ts) VALUES(?,?,1)', (f"{r['lat']:.3f},{r['lng']:.3f}", 'Bad Tölz'))
"""


@pytest.fixture()
def app(tmp_path):
    data = tmp_path / "data"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    ids = {int(a): b for a, b in (x.split() for x in out.stdout.split("\n") if x.strip())}
    port = free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp_path / "p"), BACKUP_DIR=str(tmp_path / "b"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    wait_http(url + "/api/version")
    yield {"url": url, "data": data, "g1": ids[19], "g2": ids[20], "g3": ids[21]}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


def _menue(pg, eid):
    """Menü „Bearbeiten“ der Tourseite → Eintrag (wie ein Nutzer; die Einzelknöpfe sind versteckt)."""
    settled(pg)                                                      # die Knöpfe sind erst nach dem Aufbau der Seite belegt (das Menü steht schon früher da)
    pg.locator('.tact-bar [data-g="edit"]').click()
    expect(pg.locator(f".uimod [data-e={eid}]")).to_have_count(1, timeout=TL)
    pg.locator(f".uimod [data-e={eid}]").click()


@pytest.mark.parametrize("scheme,lang", [("light", "de"), ("dark", "en")])
def test_ui_umbenennen_vorschlag_und_sportart_aendern(pw, app, scheme, lang):
    en = lang == "en"
    pg = _page(pw, app, width=390, height=844, scheme=scheme, lang=lang)
    try:
        # 1. Umbenennen-Dialog: Vorschlag mit dem Wort der Sportart
        pg.goto(f"{app['url']}/#/tour/{app['g1']}")
        pg.wait_for_selector(".tact-bar [data-g=edit]", timeout=TL)
        _menue(pg, "ren")
        expect(pg.locator(".uimod #rnn")).to_have_value("Wanderung 19.05.2024 08:57", timeout=TL)
        vorschlag = pg.locator(".uimod #rsg button").filter(has_text="Gleitschirmflug bei Bad Tölz")
        expect(vorschlag).to_have_count(1, timeout=TL)
        assert pg.locator(".uimod #rsg button").filter(has_text="Tour bei").count() == 0
        vorschlag.click()
        expect(pg.locator(".uimod #rnn")).to_have_value("Gleitschirmflug bei Bad Tölz")
        pg.locator(".uimod #rcx").click()
        expect(pg.locator(".uimod")).to_have_count(0)
        # 2. Sportart ändern: eigener Name bleibt, Standardname folgt
        for tid, erwartet in ((app["g3"], "Mein Flug am Brauneck"), (app["g2"], "Gleitschirmflug 20.05.2024 08:57")):
            pg.goto(f"{app['url']}/#/tour/{tid}")
            pg.wait_for_selector(".tact-bar [data-g=edit]", timeout=TL)
            _menue(pg, "esport")
            expect(pg.locator("#espsel")).to_have_count(1, timeout=TL)
            pg.locator("#espmore summary").click()
            pg.locator('.uibox [data-sp="paraglide"]').click()
            pg.locator("#espok").click()
            expect(pg.locator("#espsel")).to_have_count(0, timeout=TL)
            expect(pg.locator("#tname")).to_have_text(erwartet, timeout=TL)
            if tid == app["g2"]:
                expect(pg.locator("#ksm")).to_have_text(("Name adjusted: " if en else "Name angepasst: ") + erwartet, timeout=TL)
                settled(pg)
                assert pg.evaluate("() => { const r = document.querySelector('#ksm').getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.right <= innerWidth + 1; }")
                assert _contrast(pg, "#ksm") >= 4.5 and _no_hscroll(pg)
            else:
                expect(pg.locator("#ksm")).to_have_text("")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("scheme,lang", [("light", "de"), ("dark", "en")])
def test_ui_datenpflege_name_passt_nicht_zur_sportart(pw, app, scheme, lang):
    en = lang == "en"
    pg = _page(pw, app, width=390, height=844, scheme=scheme, lang=lang)
    row = '.dpfr[data-k="namen"]'
    try:
        pg.goto(app["url"] + "#/admin?tab=pflege")
        expect(pg.locator(row)).to_have_count(1, timeout=TL)
        sub = pg.locator(row + " .dpfsub")
        expect(sub).to_contain_text("1 name does not match the sport" if en else "1 Name passt nicht zur Sportart", timeout=TL)
        expect(sub).to_contain_text("1 on Komoot (never renamed automatically)" if en else "1 bei Komoot (werden nie automatisch umbenannt)")
        assert _contrast(pg, row + " .dpfsub") >= 4.5
        pg.locator(row + " [data-dpf-ans]").click()
        li = pg.locator("#dpfl-namen .pflspl li.sp")
        expect(li).to_have_count(2, timeout=TL)                                       # lokal (Anpassen) und Komoot (nur Hinweis)
        lokal = pg.locator(f'#dpfl-namen .pflspl li.sp[data-id="{app["g1"]}"]')
        expect(lokal.locator(".pflsab")).to_contain_text("Wanderung 19.05.2024 08:57 → Gleitschirmflug 19.05.2024 08:57")
        expect(lokal.locator("[data-spfix]")).to_have_text("Adjust" if en else "Anpassen")
        assert pg.locator('#dpfl-namen .pflspl li.sp[data-id="k1"] [data-spfix]').count() == 0
        assert pg.evaluate("() => document.querySelector('[data-spfix]').getBoundingClientRect().height >= 44")
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf")
        lokal.locator("[data-spfix]").click()
        expect(lokal.locator(".pflsab")).to_contain_text("Gleitschirmflug 19.05.2024 08:57", timeout=TL)
        expect(lokal.locator("[data-spundo]")).to_have_count(1)
        expect(pg.locator(row + " .dpfsub")).not_to_contain_text("1 Name passt" if not en else "1 name does not", timeout=TL)
        lokal.locator("[data-spundo]").click()
        expect(pg.locator(row + " .dpfsub")).to_contain_text("1 name does not match the sport" if en else "1 Name passt nicht zur Sportart", timeout=TL)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
