"""3.112.0 – Touren (Wandern, Rad, andere): Tagesübersicht (Browser, Chromium; 390 und 1280 px, hell/dunkel, vier Sprachen).
Tourseite mit der Karte „Tagesübersicht“ (nicht bei Ski und Gleitschirm), Unterseite #/tour/<id>/uebersicht: Kennzahlen, 3D-Gelände im Sommer- oder Winterlook (Färben nach Tempo, Steigung, Höhe, Tageszeit;
Legende; Nummern der Etappen, Gipfel, Pausen), Etappenliste mit Balken (Antippen hebt hervor, die Kamera fliegt hin), Wertekarte mit Höhenprofil, Doppeltipp setzt zurück, Vollbild, einfache Ansicht ohne WebGL.
Daten konstruiert (tests/wander_fixture.py); mit MT_WANDER_GPX=<Datei> zusätzlich eine echte Tour. Mit TS_SHOTS=<Ordner> werden Bilder abgelegt (zusammenhängende Landschaft aus tests/kachel_attrappe.py).
Der Browser wird mit about:blank und close geschlossen, damit der GPU-Prozess nicht nachläuft."""
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet
from tests.test_gleitschirm_3105_ui import NO_WEBGL, _wait, pw, webgl  # noqa: F401
from tests.test_ski_3108_ui import _seite, _shot

ROOT = Path(__file__).resolve().parent.parent
SHOTS = bool(os.environ.get("TS_SHOTS"))
W3 = 4 * T

SEED = r"""
import sys, os, time, datetime; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes, tracks
from tests import wander_fixture as F, ski_fixture as SF, flug_fixture as FL
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
def ts(y, m, d, h=7, mi=30):
    return int(datetime.datetime(y, m, d, h, mi, tzinfo=datetime.timezone.utc).timestamp())
def tour(tid, name, sport, tour_obj=None, start=None, km=15.0, pts=None, gpx=None, mit_v=False):
    start = start or ts(2026, 7, 11)
    dur = (tour_obj.pts[-1]["s"] if tour_obj else 3600)
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,1100,1100,47.5,11.8,'t','komoot')", (tid, name, sport, start, start + dur, km * 1000, dur))
    if gpx: tracks.gpx_file(tid).write_text(gpx, encoding="utf-8")
    routes.store(tid, pts if pts is not None else tour_obj.stuetzen())
w, r, m, u, h = F.wanderung(), F.radtour(), F.mehrtagestour(), F.rundweg_ohne_pause(), F.hin_und_zurueck()
tour("w1", "Wanderung Testberg", "hike", w, km=15.0, gpx=w.gpx())
tour("w2", "Radtour Testpass", "touringbicycle", r, start=ts(2026, 6, 20), km=62.0, gpx=r.gpx(mit_v=True))
tour("w3", "Hüttentour drei Tage", "hike", m, start=ts(2026, 8, 3, 6, 30), km=26.0, gpx=m.gpx())
tour("w4", "Rundweg Gipfel", "hike", u, km=9.2, gpx=u.gpx())
tour("w5", "Am See hin und zurück", "walk", h, km=8.0, gpx=h.gpx())
tour("w6", "Wanderung im Januar", "hike", w, start=ts(2027, 1, 20), km=15.0, gpx=w.gpx())
tour("w7", "Ohne Zeit", "hike", w, km=15.0, pts=[(p["lat"], p["lon"], p["alt"], None) for p in w.pts[::6]], gpx=SF.gpx(w.pts, zeit=False))
tour("w8", "Ohne Höhe", "hike", w, km=15.0, pts=[(p["lat"], p["lon"], None, p["s"] * 1000) for p in w.pts[::6]], gpx=SF.gpx(w.pts, hoehe=False))
tour("w9", "Nur gespeichert", "hike", w, km=15.0)
tour("w10", "Zu kurz", "hike", w, km=0.2, pts=[(p["lat"], p["lon"], p["alt"], p["s"] * 1000) for p in w.pts[:30]], gpx=SF.gpx(w.pts[:30]))
d = SF.muster_tag()
tour("s1", "Skitag Testberg", "skialpin", None, start=ts(2027, 1, 16, 9, 0), km=9.2, pts=[(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in d.pts[::4]], gpx=d.gpx())
tour("s5", "Wanderung und Ski", "hike,skialpin", None, start=ts(2027, 1, 16, 9, 0), km=9.2, pts=[(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in d.pts[::4]], gpx=d.gpx())
sp = FL.spur()
tour("f1", "Testflug Hochries", "paraglide", None, km=4.6, pts=[(la, lo, hh, s * 1000) for s, la, lo, hh in sp], gpx=FL.gpx())
tour("n1", "Ohne Strecke", "hike", None, km=0.0, pts=[])
if os.environ.get("MT_WANDER_GPX") and os.path.exists(os.environ["MT_WANDER_GPX"]):       # echter Track (nur lokal, nie im Repository)
    import re, datetime as dt
    t = open(os.environ["MT_WANDER_GPX"], encoding="utf-8").read()
    rp = []
    for mm in re.finditer(r'<trkpt lat="([\d.-]+)" lon="([\d.-]+)">\s*<ele>([\d.-]+)</ele>\s*<time>([^<]+)</time>', t):
        ms = dt.datetime.fromisoformat(mm.group(4).replace("Z", "+00:00")).timestamp() * 1000
        rp.append((float(mm.group(1)), float(mm.group(2)), float(mm.group(3)), ms))
    t0 = rp[0][3]
    class _T: pts = [{"s": (e[3] - t0) / 1000} for e in rp]
    tour("w99", "Echte Tour lokal", "hike", _T, km=20.0, pts=[(a, b, c, e - t0) for a, b, c, e in rp], gpx=t)
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wa3112")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    pr = subprocess.Popen([sys.executable, "-u", str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield {"url": url}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


def _zu(pg):
    """Browser schließen und warten, bis auch der GPU-Prozess (SwiftShader) weg ist."""
    try:
        pg.evaluate("() => { if (window.GS_STAGE && GS_STAGE.destroy) try { GS_STAGE.destroy(); } catch (e) {} }")
        pg.goto("about:blank")
    except Exception:
        pass
    pg.b_.close()
    time.sleep(1.0)


def _bereit(pg, ansicht):
    pg.wait_for_selector("#gsstage", timeout=W3)
    pg.wait_for_function("(a) => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === a; }", arg=ansicht, timeout=W3 * 2)
    if ansicht == "gelaende":
        pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=W3)
    quiet(pg, 900)


def _fertig(pg):
    pg.evaluate("() => { if (window.GS_STAGE && GS_STAGE.flugEnde) GS_STAGE.flugEnde(); }")
    quiet(pg, 500)


def _offen(pg):
    for d in pg.locator("details.tlsec").all():
        d.evaluate("e => e.open = true")


def _seite_w(pw, app, tour, hash_="/uebersicht", **kw):
    return _seite(pw, app, tour, hash_, **kw)


def _gpx_punkte(pfad):
    t = open(pfad, encoding="utf-8").read()
    return [(float(a), float(b), float(c)) for a, b, c in re.findall(r'<trkpt lat="([\d.-]+)" lon="([\d.-]+)">\s*<ele>([\d.-]+)</ele>', t)]


# ---------------------------------------------------------------- Einstieg auf der Tourseite
@pytest.mark.kern
def test_karte_bei_wanderung_nicht_bei_ski_und_flug(pw, app):
    pg = _seite_w(pw, app, "w1", "")
    try:
        pg.wait_for_selector("#waein", timeout=T)
        expect(pg.locator("#wago")).to_have_attribute("href", "#/tour/w1/uebersicht")
        expect(pg.locator("#wago")).to_have_text("Tagesübersicht ansehen ›")
        expect(pg.locator("#waein h2")).to_have_text("Tagesübersicht")
        h = pg.locator("#waein").bounding_box()["height"]
        assert pg.locator("#wago").bounding_box()["height"] >= 44 and pg.locator("#wa3dl").count() == 0 and h < 200
        assert pg.locator("#skiein, #gsein").count() == 0
        for tid in ("s1", "s5", "f1", "n1"):
            pg.goto(app["url"] + f"/#/tour/{tid}")
            pg.wait_for_selector("#tls-photos", timeout=T)
            quiet(pg, 800)
            assert pg.locator("#waein").count() == 0, tid
        pg.goto(app["url"] + "/#/tour/w2")                          # Radtour: auch dort
        pg.wait_for_selector("#waein", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_knopf_oeffnet_uebersicht_und_zurueck(pw, app):
    pg = _seite_w(pw, app, "w1", "")
    try:
        pg.click("#wago")
        pg.wait_for_selector("#wafigs", timeout=T)
        assert pg.url.endswith("#/tour/w1/uebersicht")
        pg.click("#gsback")
        pg.wait_for_selector("#waein", timeout=T)
        assert pg.url.endswith("#/tour/w1")
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_ski_und_flug_haben_ihre_eigene_ansicht(pw, app):
    for tid, titel in (("s1", "Keine Tagesübersicht"), ("f1", "Keine Tagesübersicht")):
        pg = _seite_w(pw, app, tid)
        try:
            pg.wait_for_selector("#gskeine", timeout=T)
            expect(pg.locator("#gskeine h2")).to_have_text(titel)
            assert pg.locator("#gsstage").count() == 0
        finally:
            pg.b_.close()


@pytest.mark.parametrize("tour,grund", [("w7", "keine Zeitangaben"), ("w8", "keine Höhenangaben"), ("w10", "zu kurz")])
def test_ohne_zeit_hoehe_kurz_keine_tourdaten(pw, app, tour, grund):
    pg = _seite_w(pw, app, tour)
    try:
        pg.wait_for_selector("#gskeine", timeout=T)
        expect(pg.locator("#gskeine h2")).to_have_text("Keine Tourdaten")
        expect(pg.locator("#gskeine")).to_contain_text(grund)
        assert pg.locator("#gsstage").count() == 0 and pg.errors == []
    finally:
        pg.b_.close()


def test_nur_gespeicherte_strecke_wird_ausgewertet(pw, app):
    pg = _seite_w(pw, app, "w9", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        assert pg.locator("#waetl .waet").count() >= 2
        assert "gespeicherte Strecke" in pg.evaluate("() => (document.querySelector('#tls-wabilanz') || document.body).textContent")
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Aufbau ohne WebGL (einfache Ansicht)
def test_aufbau_kennzahlen_und_reihenfolge(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        figs = pg.locator("#wafigs .fig")
        assert figs.count() == 3                                                    # 3.115.1: Kopf wie im Tourentagebuch: Etappen, Pausen, Höchste Geschwindigkeit
        txt = [figs.nth(i).inner_text().replace("\n", " ") for i in range(3)]
        for i, w in enumerate(("Etappen", "Pausen", "Höchste Geschwindigkeit")):
            assert w in txt[i], txt
        bil = (pg.text_content("#wadaten") or "")                                              # alles andere steht in der Tourbilanz (nichts geht verloren)
        for w in ("Dauer", "Bewegungszeit", "Pausen", "Etappen", "Strecke", "Aufstieg", "Abstieg", "Höchster Punkt", "Ø Tempo", "Strecke durch Bewegungszeit", "Höchste Geschwindigkeit"):
            assert w in bil, (w, bil)
        assert "Geschwindigkeit Ø" not in bil and "in Bewegung" not in bil
        ids = pg.evaluate("() => [...document.querySelectorAll('#gsbody [id^=tls-wa]')].map(e => e.id)")
        assert ids == ["tls-watag", "tls-waet", "tls-waprof", "tls-wabilanz"], ids
        assert pg.locator("#wamodus .wamb").count() == 4
        assert pg.locator("#walook option").count() == 3
        body = pg.inner_text("#gsbody")
        assert "Tagesfilm" not in body and "Abfahrt" not in body and "Flug" not in body and "Lift" not in body
        assert pg.errors == [] and pg.fremd == []
    finally:
        _zu(pg)


def test_etappenliste_balken_wertekarte_und_abwahl(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        items = pg.locator("#waetl .waet")
        assert items.count() == 3
        assert pg.locator("#waetl .watbar i").count() == 3
        assert [items.nth(i).locator(".gsthn").inner_text().strip() for i in range(3)] == ["1", "2", "3"]
        assert pg.locator("#wakarte").is_hidden() and pg.locator("#wakarte0").is_visible()
        # Balken im Verhältnis der Strecke (Etappe 1 ist die längste)
        f = pg.evaluate("() => [...document.querySelectorAll('#waetl .watbar i')].map(i => +i.style.getPropertyValue('--f'))")
        assert f[0] == 1 and f[1] < f[0] and f[2] < f[0], f
        pg.click("#waet-2")
        expect(pg.locator("#waet-2")).to_have_attribute("aria-pressed", "true")
        pg.wait_for_function("() => WA.sel === 1", timeout=W3)
        assert pg.locator("#wakarte").is_visible()
        assert pg.locator("#wakprof svg").count() == 1 and pg.locator("#wakarte .wakn").inner_text().strip() == "2"
        assert pg.evaluate("() => GS_STAGE.getUebersicht().sel !== null")
        pg.click("#waet-2")                                               # nochmal: Wahl aufgehoben
        expect(pg.locator("#waet-2")).to_have_attribute("aria-pressed", "false")
        pg.click("#waet-3")
        pg.click("#wakx")
        expect(pg.locator("#waet-3")).to_have_attribute("aria-pressed", "false")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_farbwechsel_legende_und_merken(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        leg = pg.locator("#waleg")
        expect(leg).to_contain_text("unter 2 km/h")                         # Standard: Tempo (Fußtour)
        assert pg.locator("#waleg li").count() == 7 and pg.locator("#wamodus .wamb[aria-pressed=true]").inner_text().strip() == "Tempo"
        pg.click("#wamodus .wamb[data-m=steigung]")
        expect(leg).to_contain_text("steil bergab")
        expect(leg).to_contain_text("ab 25 %")
        pg.click("#wamodus .wamb[data-m=hoehe]")
        expect(leg).to_contain_text(" m")
        pg.click("#wamodus .wamb[data-m=zeit]")
        assert pg.evaluate("() => WA.modus") == "zeit"
        assert pg.locator("#waleg li").count() == 7
        pg.reload()
        _bereit(pg, "einfach")
        assert pg.evaluate("() => WA.modus") == "zeit"                      # gemerkt
        assert pg.errors == []
    finally:
        _zu(pg)


def test_radtour_hat_eigene_tempostufen(pw, app):
    pg = _seite_w(pw, app, "w2", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        expect(pg.locator("#waleg")).to_contain_text("unter 10 km/h")
        assert pg.evaluate("() => WA.A.art") == "rad" and pg.locator("#waetl .waet").count() == 3
        assert pg.errors == []
    finally:
        _zu(pg)


def test_marken_start_ziel_gipfel_pausen(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        m = pg.evaluate("() => WA.marken")
        assert sorted(x["nr"] for x in m if x["art"] == "start") == [1, 2, 3]
        assert [x["art"] for x in m if x["art"] in ("gipfel",)] == ["gipfel"]       # höchster Punkt
        assert sorted(x["nr"] for x in m if x["art"] == "pause") == [1, 2]
        assert [x["nr"] for x in m if x["art"] == "ziel"] == [3]                      # nur das Ende des Tages; Enden vor Pausen haben keine eigene Marke
        pg.click("#waet-2")
        # Marken werden beim nächsten Zeichnen neu gesetzt (nach dem Klick evtl. noch der alte Stand): auf den Zustand warten, nicht auf eine Zeit
        pg.wait_for_function("() => (WA.marken || []).some(x => x.nr === 2 && x.art === 'ziel')", timeout=T)
        m = pg.evaluate("() => WA.marken")
        assert {x["art"] for x in m if x["nr"] == 2} >= {"start", "ziel"}            # die gewählte Etappe zeigt immer Start und Ende
        assert pg.errors == []
    finally:
        _zu(pg)


def test_mehrtagestour_tage_und_etappen(pw, app):
    pg = _seite_w(pw, app, "w3", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        assert pg.locator("#waetl .watagk").count() == 3
        assert pg.locator("#waetl .waet").count() == 5
        assert pg.evaluate("() => WA.A.tage.length") == 3
        expect(pg.locator("#watagk-2")).to_contain_text("Tag 2")
        # Zeitfärbung nennt Tag und Uhrzeit
        pg.click("#wamodus .wamb[data-m=zeit]")
        assert pg.locator("#waleg li").count() == 7
        assert "Dauer" in (pg.text_content("#wadaten") or "")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_rundweg_gipfel_und_see_wendepunkt(pw, app):
    for tid, ende in (("w4", "Gipfel"), ("w5", "Wendepunkt")):
        pg = _seite_w(pw, app, tid, init=NO_WEBGL)
        try:
            _bereit(pg, "einfach")
            assert pg.locator("#waetl .waet").count() == 2, tid
            expect(pg.locator("#waet-1")).to_contain_text(ende)
            assert pg.errors == []
        finally:
            _zu(pg)


def test_vollbild_und_schliessen(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').classList.contains('gsfull')", timeout=W3)
        assert pg.locator("#gsctl").count() == 1
        pg.keyboard.press("Escape")
        pg.wait_for_function("() => !document.querySelector('#gs3d').classList.contains('gsfull')", timeout=W3)
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Sommer und Winter
def test_look_nach_jahreszeit_und_wahl(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        assert pg.evaluate("() => WA.look") == "sommer"
        assert pg.locator("#walook").input_value() == "sommer"
        assert pg.is_disabled("#walook")                                    # ohne Gelände gibt es nur die einfache Ansicht
    finally:
        _zu(pg)
    pg = _seite_w(pw, app, "w6", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        assert pg.evaluate("() => WA.look") == "schnee" and pg.locator("#walook").input_value() == "schnee"
    finally:
        _zu(pg)


# ---------------------------------------------------------------- mit WebGL
def test_3d_uebersicht_zeigt_alles_flug_zur_etappe_doppeltipp(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        assert pg.evaluate("() => GS_STAGE.getLook()") == "sommer"
        v0 = pg.evaluate("() => GS_STAGE.getView()")
        n = pg.evaluate("() => GS_STAGE.trackPoints")
        assert n > 20
        r = pg.evaluate("""() => { const o = document.getElementById('gsov').getBoundingClientRect(); let drin = 0, ges = 0;
          for (let i = 0; i < GS_STAGE.trackPoints; i += 7) { const q = GS_STAGE.projiziere(i); if (!q) continue; ges++; if (q[0] >= 0 && q[0] <= o.width && q[1] >= 0 && q[1] <= o.height) drin++; } return [drin, ges]; }""")
        assert r[1] > 5 and r[0] >= r[1] - 1, r
        _shot(pg, "wa-start-1280-light.png", ziel="#gs3d")
        pg.click("#waet-2")
        _fertig(pg)
        v1 = pg.evaluate("() => GS_STAGE.getView()")
        assert abs(v1["zoom"] - v0["zoom"]) > 0.05 or abs(v1["yaw"] - v0["yaw"]) > 0.02 or abs(v1["x"] - v0["x"]) > 5
        assert pg.evaluate("() => GS_STAGE.getUebersicht().sel[0]") >= 0
        _shot(pg, "wa-etappe-1280-light.png", ziel="#gs3d")
        b = pg.locator("#gsstage").bounding_box()
        pg.mouse.dblclick(b["x"] + b["width"] * 0.5, b["y"] + b["height"] * 0.55)
        _fertig(pg)
        v2 = pg.evaluate("() => GS_STAGE.getView()")
        assert abs(v2["zoom"] - v0["zoom"]) < 0.02 and abs(v2["x"] - v0["x"]) < 1
        assert pg.errors == []
    finally:
        _zu(pg)


def test_3d_antippen_im_bild_waehlt_etappe(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        ziel = pg.evaluate("""() => { const e = WA.A.etappen[2]; const i = (e.a + e.e) >> 1; return GS_STAGE.projiziere(i); }""")
        b = pg.locator("#gsov").bounding_box()
        pg.mouse.click(b["x"] + ziel[0], b["y"] + ziel[1])
        pg.wait_for_function("() => WA.sel === 2", timeout=W3)
        expect(pg.locator("#waet-3")).to_have_attribute("aria-pressed", "true")
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("modus", ["tempo", "steigung", "hoehe", "zeit"])
def test_3d_farbmodi_wechseln_ohne_fehler(pw, app, webgl, modus):
    pg = _seite_w(pw, app, "w1", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        pg.click(f"#wamodus .wamb[data-m={modus}]")
        quiet(pg, 600)
        assert pg.evaluate("() => WA.modus") == modus
        _shot(pg, f"wa-farbe-{modus}-1280-light.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("look", ["sommer", "schnee", "karte"])
def test_3d_look_wechseln(pw, app, webgl, look):
    pg = _seite_w(pw, app, "w1", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        pg.select_option("#walook", look)
        quiet(pg, 700)
        assert pg.evaluate("() => GS_STAGE.getLook()") == look and pg.evaluate("() => WA.look") == look
        _shot(pg, f"wa-look-{look}-1280-light.png", ziel="#gs3d")
        pg.reload()                                                          # die Wahl wird gemerkt
        _bereit(pg, "gelaende")
        assert pg.evaluate("() => GS_STAGE.getLook()") == look
        assert pg.errors == []
    finally:
        _zu(pg)


def test_3d_winter_im_januar_und_nacht(pw, app, webgl):
    pg = _seite_w(pw, app, "w6", scheme="dark", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        assert pg.evaluate("() => GS_STAGE.getLook()") == "schnee"
        _shot(pg, "wa-winter-1280-dark.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Bilder und Layout
@pytest.mark.parametrize("breite,schema", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_layout_und_bilder(pw, app, webgl, breite, schema):
    pg = _seite_w(pw, app, "w1", width=breite, scheme=schema, attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        _offen(pg)
        quiet(pg, 600)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        kleine = pg.evaluate("""() => [...document.querySelectorAll('#waetl .waet, #wago, #wamodus .wamb, #gstools .sbtn, #walook, #wakx')]
            .filter(e => e.offsetParent && e.getBoundingClientRect().height < 39.5).map(e => e.id || e.className)""")
        assert kleine == []
        _shot(pg, f"wa-seite-{breite}-{schema}.png")
        pg.click("#waet-2")
        _fertig(pg)
        _shot(pg, f"wa-buehne-etappe-{breite}-{schema}.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_einfache_ansicht_bilder(pw, app):
    for breite, schema, tid in ((390, "light", "w1"), (1280, "dark", "w3"), (390, "dark", "w2")):
        pg = _seite_w(pw, app, tid, width=breite, scheme=schema, init=NO_WEBGL, attrappe=SHOTS)
        try:
            _bereit(pg, "einfach")
            _offen(pg)
            assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            _shot(pg, f"wa-einfach-{tid}-{breite}-{schema}.png")
            assert pg.errors == []
        finally:
            _zu(pg)


def test_vollbild_3d(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", width=390, attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').classList.contains('gsfull')", timeout=W3)
        quiet(pg, 1200)
        _shot(pg, "wa-vollbild-390-light.png", voll=False)
        pg.keyboard.press("Escape")
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Sprachen
DEUTSCH = re.compile(r"\b(Etappe\w*|Steigung|Tourbilanz|Geschwindigkeit|Höhe\w*|Dauer|Aufstieg|Abstieg|Bewegungszeit|Pausen|Gipfel|Wendepunkt|Tagesende|Tageszeit|Tagesübersicht|Färben|hervorheben|antippen|Darstellung|Ziehen|Doppeltipp|Sommer|bergauf|bergab|flach|Zurück|Strecke)\b")


@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_sprachen_ohne_deutsche_reste(pw, app, lang):
    pg = _seite_w(pw, app, "w3", init=NO_WEBGL, lang=lang)
    try:
        _bereit(pg, "einfach")
        _offen(pg)
        pg.click("#waet-2")
        quiet(pg, 600)
        txt = pg.evaluate("""() => { const o = [document.querySelector('#gsbody').innerText];
            document.querySelectorAll('#gsbody [aria-label],#gsbody [title]').forEach(e => o.push(e.getAttribute('aria-label') || '', e.getAttribute('title') || ''));
            document.querySelectorAll('#gsbody option').forEach(e => o.push(e.textContent)); return o.join('\\n'); }""")
        m = DEUTSCH.search(txt)
        assert not m, (m.group(0), txt[max(0, m.start() - 60):m.end() + 40])
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- eine echte Tour
def test_echte_tour_bilder_und_etappen(pw, app, webgl):
    pfad = os.environ.get("MT_WANDER_GPX")
    if not pfad or not os.path.exists(pfad):
        pytest.skip("MT_WANDER_GPX nicht gesetzt")
    from tests import kachel_attrappe as K
    K.spur(_gpx_punkte(pfad))
    pg = _seite_w(pw, app, "w99", attrappe="spur", width=390)
    try:
        _bereit(pg, "gelaende")
        _shot(pg, "wa-echt-390-light.png", ziel="#tls-watag")
        assert pg.evaluate("() => WA.A.etappen.length") >= 1
        assert pg.errors == []
    finally:
        _zu(pg)
