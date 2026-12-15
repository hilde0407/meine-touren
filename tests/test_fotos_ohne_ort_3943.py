"""3.94.3 „Fotos ohne Ort“ in Verwaltung → Daten & Pflege ist ein Hinweis, kein Fehler: neutrale Zahl (nicht rot), nicht in der Problemzählung (Zeile „Datenpflege: n Vorschläge“),
neuer Text in vier Sprachen, „Nicht mehr melden“ / „Wieder anzeigen“ gespeichert in den Einstellungen. API-Test plus Chromium (390 px und 1280 px, hell/dunkel)."""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.helpers_ui import free_port, settled, wait_http, ms  # noqa: E402
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_messwerte import _client  # noqa: E402
from tests.test_wiederherstellung_340_ui import _contrast, _im_fenster, _no_hscroll, _page, expect, pw  # noqa: F401,E402
from app import db  # noqa: E402

NEU = "Keine GPS-Position in diesen Fotos. Das lässt sich nachträglich nicht ergänzen; die Fotos werden trotzdem normal verwendet."
TL = ms(20000)


def _z(c, k="fotos_ohne_ort"):
    return next(x for x in c.get("/api/datenpflege").json()["kategorien"] if x["id"] == k)


def test_api_info_ausblenden_persistiert():
    c = _client()
    db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,lat,lng) VALUES('a.jpg',1,1,1,NULL,NULL,NULL),('b.jpg',1,1,2,NULL,NULL,NULL)")
    z = _z(c)
    assert z["n"] == 2 and z["info"] is True and z["aus"] is False
    assert "info" not in _z(c, "fotos_ohne_tour")                       # nur der Hinweis, nicht die übrigen Zeilen
    assert c.post("/api/datenpflege/hinweis", json={"id": "fotos_ohne_ort", "aus": True}).json() == {"id": "fotos_ohne_ort", "aus": True}
    assert _z(c)["aus"] is True and _z(c)["n"] == 2                      # gespeichert (Einstellung), Zahl bleibt
    assert db.get_int("datenpflege_hinweis_aus_fotos_ohne_ort", 0) == 1
    assert c.post("/api/datenpflege/hinweis", json={"id": "fotos_ohne_ort", "aus": False}).status_code == 200
    assert _z(c)["aus"] is False
    assert c.post("/api/datenpflege/hinweis", json={"id": "namen", "aus": True}).status_code == 404


def test_text_in_vier_sprachen():
    js = (ROOT / "app/static/js/00-i18n-neu.js").read_text(encoding="utf-8")
    zeile = next(x for x in js.splitlines() if x.startswith(NEU + " ||"))
    teile = [t.strip() for t in zeile.split("||")]
    assert len(teile) == 4 and all(teile) and teile[1].startswith("No GPS position") and teile[2].startswith("Aucune position GPS") and teile[3].startswith("Sin posición GPS")
    for de in ("Nicht mehr melden", "Wieder anzeigen", "Fotos ohne Ort: nicht mehr gemeldet.", "Zu den Fotos"):
        z = next(x for x in js.splitlines() if x.startswith(de + " ||"))
        assert len([t for t in z.split("||") if t.strip()]) == 4
    assert "In diesen Aufnahmen steckt keine GPS-Position" not in (ROOT / "app/static/js/68-datenpflege.js").read_text(encoding="utf-8")


def test_problemzaehlung_ohne_hinweis():
    # „Datenpflege: n Vorschläge“ (Zustand und Kopf der Seite) zählt Hinweise nicht; seit 3.96.0 rechnet der Server die eine Summe (`vorschlaege`), die Oberfläche zeigt sie nur
    py = (ROOT / "app/datenpflege.py").read_text(encoding="utf-8")
    assert re.search(r'"vorschlaege": sum\(z\["n"\] for z in zeilen if not z\.get\("info"\)\)', py)
    js = (ROOT / "app/static/js/68-datenpflege.js").read_text(encoding="utf-8")
    assert "j.vorschlaege" in js and "k.info ? 0" not in js


SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db
db.init()
db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,lat,lng) VALUES('a.jpg',1,1,1,NULL,NULL,NULL),('b.jpg',1,1,2,NULL,NULL,NULL),('c.jpg',1,1,3,NULL,NULL,NULL)")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("oo3943")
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


@pytest.mark.parametrize("width,scheme,lang", [(390, "light", "de"), (390, "dark", "en"), (1280, "dark", "de")])
def test_ui_hinweis_neutral_und_ausblenden(pw, app, width, scheme, lang):
    en = lang == "en"
    pg = _page(pw, app, width=width, height=844 if width == 390 else 1000, scheme=scheme, lang=lang)
    sel = '.dpfr[data-k="fotos_ohne_ort"]'
    try:
        pg.goto(app["url"] + "#/admin?tab=pflege")
        row = pg.locator(sel)
        expect(row).to_have_count(1, timeout=TL)
        assert row.locator(".dpfn").inner_text() == "3"
        expect(row.locator(".dpfe")).to_have_text("No GPS position in these photos. This cannot be added afterwards; the photos are still used as normal." if en else NEU)
        rot = pg.evaluate("() => { const e = document.createElement('span'); e.className = 'bad'; document.body.appendChild(e); const c = getComputedStyle(e).color; e.remove(); return c; }")
        assert pg.evaluate("(s) => getComputedStyle(document.querySelector(s)).color", sel + " .dpfn") != rot       # Zahl nicht rot
        assert "bad" not in (row.locator(".dpfn").get_attribute("class") or "")
        assert _contrast(pg, sel + " .dpfn") >= 4.5
        assert row.locator("a.btn").get_attribute("href") == "#/photos"
        expect(row.locator("[data-dpf-aus]")).to_have_text("Stop reporting" if en else "Nicht mehr melden")
        assert pg.evaluate("() => document.querySelector('[data-dpf-aus]').getBoundingClientRect().height >= 44")
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf")
        row.locator("[data-dpf-aus]").click()
        expect(pg.locator(sel)).to_have_count(0, timeout=TL)
        expect(pg.locator(".dpfaus [data-dpf-ein]")).to_have_text("Show again" if en else "Wieder anzeigen")
        pg.reload()
        expect(pg.locator(".dpfaus [data-dpf-ein]")).to_have_count(1, timeout=TL)
        expect(pg.locator(sel)).to_have_count(0)
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf") and _contrast(pg, ".dpfaus span") >= 4.5
        pg.click("[data-dpf-ein]")
        expect(pg.locator(sel)).to_have_count(1, timeout=TL)
        expect(pg.locator(".dpfaus")).to_have_count(0)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
