"""3.87.0 Datenpflege (seit 3.90.1 im Reiter „Daten & Pflege“, seit 3.96.0 die eine Seite für alle Prüfungen: „Letzte Läufe“ ist eine eigene Karte unter den Werkzeugen) (Chromium): Zeilen mit Zahl und Erklärung, „Neu prüfen“, „Ansehen“, Vorschau „Das passiert“, Beheben mit Fortschritt, Protokoll mit
„Rückgängig machen“; 390 px hell/dunkel, 1280 px, Deutsch/Englisch, ohne waagerechten Lauf. Nur Wegwerf-Daten (künstliche Strecken, kein Netz)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests.helpers_ui import free_port, settled, wait_http, ms
from tests.test_wiederherstellung_340_ui import SCAN, _contrast, _im_fenster, _no_hscroll, _page, _req, _shot, expect, pw  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TL = ms(20000)
DE = r"\b(der|die|das|und|nicht|ist|wird|werden|für|mit|auf|noch|oder|kein|keine|Touren|Strecke|Ausreißer|Höhe|Beheben|Ansehen|Prüfen|fehlt|fehlen)\b"

SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from datetime import datetime, timedelta, timezone
from app import db, tracks
db.init()
def gpx(day, spike):
    t0 = datetime(2026, 7, day, 6, 0, tzinfo=timezone.utc)
    pts = []
    for i in range(400):
        lat = 46.5 + i * 0.00005 + (0.02 if spike and i == 100 else 0)
        t = (t0 + timedelta(seconds=5 * i)).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ")
        pts.append('<trkpt lat="%%.6f" lon="10.000000"><ele>%%s</ele><time>%%s</time></trkpt>' %% (lat, 1500 + i * 0.2, t))
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"
for d, sp, nm in ((1, True, "Alpha"), (2, True, "Beta"), (3, True, "Gamma"), (4, False, "Delta")):
    tracks.adopt(gpx(d, sp), "t%%d.gpx" %% d, name=nm)
db.execute("UPDATE tours SET lat=NULL, lng=NULL")
db.execute("UPDATE tours SET name='Tour 04.07.2026' WHERE name='Delta'")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("dp387")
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


def _n(pg, k):
    return pg.locator(f'.dpfr[data-k="{k}"] .dpfn')


@pytest.mark.parametrize("width,scheme,lang,tag", [(390, "dark", "de", "390-dunkel"), (390, "light", "en", "390-hell-en"), (1280, "light", "de", "1280-hell")])
def test_datenpflege_ablauf(pw, app, width, scheme, lang, tag):
    en = lang == "en"
    pg = _page(pw, app, width=width, height=844 if width == 390 else 1000, scheme=scheme, lang=lang)
    try:
        # Ausgangslage: frühere Durchgänge (anderer Parameter) zurücknehmen
        for t in _req(app, "/api/datenpflege")["protokoll"]:
            if t["kann_zurueck"]:
                _req(app, "/api/datenpflege/rueckgaengig", "POST", {"batch": t["batch"]})
        pg.goto(app["url"] + "#/admin?tab=pflege")
        expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
        expect(pg.locator("#dpfp h2")).to_have_text("Data care" if en else "Datenpflege")
        assert pg.locator("#dpf").evaluate("e => !!e.closest('.atab[data-t=pflege]')")      # seit 3.90.1 im Reiter „Daten & Pflege“, nicht mehr im Zustand
        assert pg.locator("#hlt #dpf").count() == 0
        assert _n(pg, "namen").inner_text() == "1"
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf")
        # Neu prüfen: Fortschritt, dann Ergebnis aus dem Hintergrundauftrag
        pg.click("#dpfnew")
        expect(_n(pg, "ausreisser")).to_have_text("3", timeout=TL)
        expect(pg.locator(".dpfst")).to_contain_text("Last checked:" if en else "Zuletzt geprüft:")
        expect(pg.locator("#dpfnew")).to_be_enabled(timeout=TL)
        # Ansehen
        pg.click('[data-dpf-ans="ausreisser"]')
        expect(pg.locator("#dpfl-ausreisser li")).to_have_count(3, timeout=TL)
        assert pg.get_attribute('[data-dpf-ans="ausreisser"]', "aria-expanded") == "true"
        assert pg.locator("#dpfl-ausreisser li a").first.get_attribute("href").startswith("#/tour/")
        assert pg.evaluate("() => document.querySelector('#dpfl-ausreisser li a').getBoundingClientRect().height >= 44")
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf") and _im_fenster(pg, "#dpfl-ausreisser")
        for sel in (".dpfr[data-k=ausreisser] .dpft", ".dpfr[data-k=ausreisser] .dpfe", "#dpfl-ausreisser li a", ".dpfst"):
            assert _contrast(pg, sel) >= 4.5, (sel, _contrast(pg, sel))
        _shot(pg, f"387-liste-{tag}.png")
        if en:
            assert pg.evaluate(SCAN, ["#dpf", DE]) == []
        # Vorschau
        pg.click("#dpfgo")
        box = pg.locator(".uibox")
        expect(box).to_be_visible(timeout=TL)
        expect(box.locator("h2")).to_have_text("Fix everything sensible?" if en else "Alles Sinnvolle beheben?")
        expect(box.locator(".dpfvl li")).to_have_count(1)
        expect(box.locator(".dpfvl li").first).to_contain_text("3 tours" if en else "3 Touren")
        expect(box.locator(".dpfvl li").first).to_contain_text("Align outliers" if en else "Ausreißer angleichen")
        settled(pg)
        assert _im_fenster(pg, ".uibox") and _no_hscroll(pg)
        for sel in (".uibox .dpfvl li", ".uibox .mut"):
            assert _contrast(pg, sel) >= 4.5, (sel, _contrast(pg, sel))
        _shot(pg, f"387-vorschau-{tag}.png")
        if en:
            assert pg.evaluate(SCAN, [".uibox", DE]) == []
        # Abbrechen schließt ohne Änderung
        pg.click("#dpfno")
        expect(box).to_have_count(0)
        assert _n(pg, "ausreisser").inner_text() == "3"
        # Beheben
        pg.click("#dpfgo")
        pg.click("#dpfyes")
        expect(_n(pg, "ausreisser")).to_have_text("0", timeout=TL)
        expect(pg.locator("#dpfmsg")).to_contain_text("3 tours adjusted" if en else "3 Touren angepasst", timeout=TL)
        expect(pg.locator("#dpfhp .dpfpl")).to_be_visible(timeout=TL)                 # 3.96.0: Karte „Letzte Läufe“ (ohne Aufklappen), unter „Werkzeuge“
        assert pg.locator("#dpfhp > h2").inner_text() == ("Recent runs" if en else "Letzte Läufe")
        expect(pg.locator(".dpfpl li").first).to_contain_text("3 tours adjusted" if en else "3 Touren angepasst")
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpf") and _im_fenster(pg, "#dpfhp") and _im_fenster(pg, ".dpfpl")
        assert _contrast(pg, ".dpfpl li b") >= 4.5
        _shot(pg, f"387-protokoll-{tag}.png")
        if en:
            assert pg.evaluate(SCAN, ["#dpf", DE]) == [] and pg.evaluate(SCAN, ["#dpfhp", DE]) == []
        # Rückgängig machen (die Meldung steht an der Stelle der Aktion, in der Karte „Letzte Läufe“)
        pg.click("[data-dpf-undo]")
        expect(_n(pg, "ausreisser")).to_have_text("3", timeout=TL)
        expect(pg.locator("#dpfhmsg")).to_contain_text("3 corrections restored" if en else "3 Korrekturen wiederhergestellt", timeout=TL)
        expect(pg.locator("[data-dpf-undo]")).to_have_count(0)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
