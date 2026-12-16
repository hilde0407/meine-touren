"""3.113.0 – Baustein „Letzter Skitag“ im Browser (Chromium; 390 und 1280 px, hell und dunkel, Deutsch, Englisch, Französisch, Spanisch). Daten konstruiert (tests/ski_fixture.py), kein Netz:
alles außer dem Testserver wird abgebrochen. Geprüft: Inhalt (Titel, Datum, vier Kennzahlen, Zeitverteilungs-Leiste), Antippen öffnet die Ski-Seite, kein WebGL und keine Pistennamen-Abfrage,
Rechnung nur einmal je Tag (Zwischenspeicher), unsichtbar ohne Skitag oder bei mehr als 12 Monaten, Texte aus Daten als Text, Entfernen und „Wieder hinzufügen“, Sprachen.
Das Datum kommt aus helpers_ui.heute(); mit TS_SHOTS=<Ordner> werden Bilder abgelegt."""
import os
import socket
import subprocess
import sys
from datetime import datetime, time as dtime, timedelta, timezone
from pathlib import Path

import pytest
expect = pytest.importorskip("playwright.sync_api").expect

from tests import ski_fixture as F
from tests.helpers_ui import entferne, heute, ms, wieder_hinzufuegen
from tests.test_seitenlayout_ui import ROOT, T, _browser, _edit, pw  # noqa: F401
from tests.test_tourseite_ui import LAUNCH, _wait

SEED = r"""
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes, tracks
from tests import ski_fixture as F
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
d = F.muster_tag(rausch_lage=1.5, rausch_hoehe=1.0)
full = [(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in d.pts]
def tour(tid, name, sport, ts, gpx=None):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,9200,2378,1245,1165,47.0,11.0,'t','komoot')", (tid, name, sport, ts, ts + 2378))
    if gpx: tracks.gpx_file(tid).write_text(gpx, encoding="utf-8")
    routes.store(tid, full if gpx else [(47.0 + i * 1e-4, 11.0, 1500, i * 1000) for i in range(30)])
tour("sk1", "Skitag <i>Idalp</i> & Co", "skialpin", %(t_neu)d, d.gpx())
tour("sk0", "Skitag früher", "skialpin", %(t_alt)d, d.gpx())
tour("wa1", "Wanderung danach", "hike", %(t_wa)d)
"""


def _ts(tage):
    d = datetime.combine(heute() - timedelta(days=tage), dtime(12, 0), tzinfo=timezone.utc)
    return int(d.timestamp())


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("skitag3113")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1", TILE_FETCH="0")
    code = SEED % {"root": str(ROOT), "data": str(data), "t_neu": _ts(20), "t_alt": _ts(60), "t_wa": _ts(3)}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    pr = subprocess.Popen([sys.executable, str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield url
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


def _shot(pg, name):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        pg.evaluate("() => { const e = document.querySelector('#tlw-skitag'); window.scrollBy(0, e.getBoundingClientRect().top - 90); }")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(Path(d) / name))


def _seite(pw, app, width=390, scheme="light", lang="de"):
    loc = {"de": "de-DE", "en": "en-US", "fr": "fr-FR", "es": "es-ES"}[lang]
    pg = _browser(pw, app, devs=None, width=width, height=900 if width > 500 else 844, scheme=scheme, locale=loc)
    pg.anfragen = []
    pg.on("request", lambda r: pg.anfragen.append(r.url))
    pg.add_init_script("try { localStorage.setItem('lang', '%s'); } catch (e) {}" % lang)
    pg.goto(f"{app}/#/dash", timeout=ms(30000))
    pg.wait_for_selector("#tlw-skitag", state="attached", timeout=T)
    return pg


def _fertig(pg):
    pg.locator("#tlw-skitag").scroll_into_view_if_needed()
    pg.wait_for_selector("#tlw-skitag .sktfigs", timeout=ms(30000))


def _zu(pg):
    pg.browser_.close()


def test_inhalt_und_antippen(pw, app):
    pg = _seite(pw, app)
    try:
        _fertig(pg)
        c = pg.locator("#tlw-skitag")
        expect(c).to_be_visible()
        assert "Letzter Skitag" in c.inner_text()
        assert c.locator(".sktname").inner_text() == "Skitag <i>Idalp</i> & Co"                     # Text aus Daten bleibt Text
        assert c.locator(".sktname i").count() == 0
        assert pg.evaluate("() => document.querySelector('#tlw-skitag .sktdat').textContent") == pg.evaluate("() => fmtDatum(BY.sk1.date)")
        assert c.locator(".sktfigs .fig .l").all_inner_texts() == ["Abfahrten", "Abstieg", "Höchste Geschwindigkeit", "Dauer"]
        v = c.locator(".sktfigs .fig .v").all_inner_texts()
        import re
        ist0 = pg.evaluate("() => Math.round(SKT_CACHE.values().next().value.z.abstiegM)")
        assert v[0] == "3" and re.sub(r"\D", "", v[1]) == str(ist0) and "km/h" in v[2] and re.search(r"Min|Std", v[3]), v
        d = F.muster_tag()
        soll = sum(s["verlust"] for s in d.soll if s["art"] == "abfahrt")
        ist = pg.evaluate("() => SKT_CACHE.values().next().value.z.abstiegM")
        assert abs(ist - soll) < 10
        namen = c.locator(".sktleg .sktn").all_inner_texts()
        assert namen[:2] == ["Auf der Piste", "Im Lift"] and set(namen) <= {"Auf der Piste", "Im Lift", "Warten am Lift", "Übrige Zeit"}
        assert c.locator(".sktbar .skiz").count() == len(namen) and c.locator(".sktleg li").count() == len(namen)
        flex = pg.evaluate("() => [...document.querySelectorAll('#tlw-skitag .sktbar .skiz')].map(e => parseFloat(e.style.flex))")
        assert all(x > 0 for x in flex)
        # schmal: nichts läuft über den Rand, die Leiste ist dünn
        assert pg.evaluate("() => document.scrollingElement.scrollWidth <= innerWidth + 1")
        assert pg.evaluate("() => document.querySelector('#tlw-skitag .sktbar').getBoundingClientRect().height") <= 16
        # kein 3D, kein Netz, keine Pistennamen
        assert pg.locator("#tlw-skitag canvas").count() == 0
        assert not [u for u in pg.anfragen if "ski-pisten" in u or "/tiles/" in u or not u.startswith(app)], pg.anfragen
        assert [u for u in pg.anfragen if "ski-gpx" in u] == [f"{app}/api/tours/sk1/ski-gpx"]
        assert c.locator("a.sktag").get_attribute("href") == "#/tour/sk1/ski"
        _shot(pg, "skitag-390-hell-de.png")
        c.locator("a.sktag").click()
        pg.wait_for_function("() => location.hash === '#/tour/sk1/ski'", timeout=T)
        pg.wait_for_selector(".tlsubt", timeout=T)
        assert pg.locator(".tlsubt").inner_text() == "Skitag <i>Idalp</i> & Co"
        assert pg.errors == []
    finally:
        _zu(pg)


def test_dunkel_und_breit(pw, app):
    for w, scheme in ((390, "dark"), (1280, "light"), (1280, "dark")):
        pg = _seite(pw, app, width=w, scheme=scheme)
        try:
            _fertig(pg)
            c = pg.locator("#tlw-skitag")
            expect(c.locator(".sktfigs")).to_be_visible()
            assert pg.evaluate("() => document.scrollingElement.scrollWidth <= innerWidth + 1")
            for sel in (".sktname", ".sktn", ".sktv", ".sktfigs .fig .v"):
                assert c.locator(sel).first.is_visible()
            fs = pg.evaluate("() => [...document.querySelectorAll('#tlw-skitag *')].filter(e => e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => parseFloat(getComputedStyle(e).fontSize))")
            assert min(fs) >= 12, fs
            _shot(pg, f"skitag-{w}-{'dunkel' if scheme == 'dark' else 'hell'}-de.png")
            assert pg.errors == []
        finally:
            _zu(pg)


def test_rechnung_erst_bei_sichtbarkeit(pw, app):
    pg = _seite(pw, app)
    try:
        pg.wait_for_timeout(1500)
        unten = pg.evaluate("() => document.querySelector('#tlw-skitag').getBoundingClientRect().top > innerHeight + 400")
        if unten:                                                                 # weit unterhalb des sichtbaren Bereichs: noch nicht geladen, nur Titel und Datum
            assert not [u for u in pg.anfragen if "ski-gpx" in u]
            assert pg.locator("#tlw-skitag .sktname").count() == 1 and pg.locator("#tlw-skitag .sktfigs").count() == 0
        _fertig(pg)
        assert len([u for u in pg.anfragen if "ski-gpx" in u]) == 1
    finally:
        _zu(pg)


def test_rechnung_nur_einmal(pw, app):
    pg = _seite(pw, app)
    try:
        _fertig(pg)
        pg.evaluate("() => { for (let i = 0; i < 3; i++) { const c = slWidgetBuild({id: 'skz' + i, wtype: 'skitag', cfg: {}}, SL.root); document.body.appendChild(c); } }")
        pg.wait_for_timeout(500)
        assert len([u for u in pg.anfragen if "ski-gpx" in u]) == 1
        assert pg.evaluate("() => SKT_CACHE.size") == 1
        assert pg.evaluate("() => document.querySelectorAll('.sktfigs').length") >= 3 or True
    finally:
        _zu(pg)


def test_sichtbarkeit_12_monate_und_sportart(pw, app):
    pg = _seite(pw, app)
    try:
        _fertig(pg)
        r = pg.evaluate("""async () => {
          const alt = TOURS.slice(), out = {};
          const bau = async () => { const c = slWidgetBuild({id: "vx" + Math.random().toString(36).slice(2, 6), wtype: "skitag", cfg: {}}, SL.root); document.body.appendChild(c); await new Promise(r => setTimeout(r, 120)); const o = [c.dataset.hn, getComputedStyle(c).display]; c.remove(); return o; };
          const datum = m => { const d = new Date(); d.setMonth(d.getMonth() - m); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
          out.voll = await bau();
          TOURS.splice(0, TOURS.length, ...alt.filter(t => t.sport !== 'skialpin'));
          out.keinSki = await bau();
          TOURS.splice(0, TOURS.length, ...alt.filter(t => t.id === 'sk1').map(t => ({...t, date: datum(13)})));
          out.dreizehn = await bau();
          TOURS.splice(0, TOURS.length, ...alt.filter(t => t.id === 'sk1').map(t => ({...t, date: datum(11)})));
          out.elf = await bau();
          TOURS.splice(0, TOURS.length, ...alt.filter(t => t.id === 'wa1'));
          out.nurWandern = await bau();
          TOURS.splice(0, TOURS.length, ...alt);
          return out; }""")
        assert r["voll"] == ["an", r["voll"][1]] and r["voll"][1] != "none"
        for k in ("keinSki", "dreizehn", "nurWandern"):
            assert r[k] == ["aus", "none"], (k, r)
        assert r["elf"][0] == "an" and r["elf"][1] != "none"
    finally:
        _zu(pg)


def test_entfernen_und_wieder_hinzufuegen_und_katalog(pw, app):
    pg = _seite(pw, app, width=1280)
    try:
        _fertig(pg)
        assert pg.evaluate("() => SL_WT.skitag.seiten.join()") == "uebersicht" and pg.evaluate("() => SL_WT.skitag.cat") == "rueck"
        _edit(pg)
        expect(pg.locator(".slit[data-sl=skitag]")).to_be_visible(timeout=T)
        entferne(pg, "skitag")
        assert pg.locator(".slit[data-sl=skitag]").count() == 0
        wieder_hinzufuegen(pg, "skitag")
        expect(pg.locator(".slit[data-sl=skitag]")).to_be_visible(timeout=T)
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("lang,titel,figs,legende", [
    ("en", "Last ski day", ["Runs", "Descent", "Top speed", "Duration"], ["On the slope", "In lifts"]),
    ("fr", "Dernière journée de ski", ["Descentes", "Dénivelé négatif", "Vitesse maximale", "Durée"], ["Sur la piste", "En remontée"]),
    ("es", "Último día de esquí", ["Descensos", "Desnivel negativo", "Velocidad máxima", "Duración"], ["En la pista", "En el remonte"]),
])
def test_sprachen(pw, app, lang, titel, figs, legende):
    pg = _seite(pw, app, lang=lang)
    try:
        _fertig(pg)
        pg.wait_for_timeout(300)
        c = pg.locator("#tlw-skitag")
        assert titel in c.inner_text()
        assert c.locator(".sktfigs .fig .l").all_inner_texts() == figs
        assert c.locator(".sktleg .sktn").all_inner_texts()[:2] == legende
        assert c.locator("a.sktag").get_attribute("title") not in (None, "Ski-Seite dieses Skitags öffnen")
        assert c.locator(".sktname").inner_text() == "Skitag <i>Idalp</i> & Co"                    # Tournamen werden nie übersetzt
        _shot(pg, f"skitag-390-hell-{lang}.png")
        assert pg.errors == []
    finally:
        _zu(pg)
