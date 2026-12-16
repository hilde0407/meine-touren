"""3.110.0 – Ski Alpin: Tagesübersicht (Browser, Chromium; 390 und 1280 px, hell/dunkel, vier Sprachen).
Kein Tagesfilm, keine Einzelfahrt: oben Kennzahlen, die 3D-Tagesübersicht (Färben nach Tempo, Gefälle, Tageszeit; Legende; Start- und Zielnummern, Lifte mit Nummer), darunter die Abfahrtsliste mit Tempo-Balken
(Antippen hebt hervor, die Kamera fliegt hin), Wertekarte mit Höhenprofil, Doppeltipp setzt zurück, Vollbild. Daten konstruiert (tests/ski_fixture.py); mit MT_SKI_GPX=<Datei> zusätzlich ein echter Skitag (nie ins Repository).
Mit TS_SHOTS=<Ordner> werden Bilder abgelegt (zusammenhängende Landschaft aus tests/kachel_attrappe.py). Der Browser wird mit about:blank und close geschlossen, damit der GPU-Prozess nicht nachläuft."""
import os
import re
import time

import pytest
from playwright.sync_api import expect

from tests import ski_fixture as F
from tests.helpers_ui import T, quiet, browser_zu
from tests.test_gleitschirm_3105_ui import NO_WEBGL, pw, webgl  # noqa: F401
from tests.test_ski_3108_ui import _seite, _shot, app  # noqa: F401

SHOTS = bool(os.environ.get("TS_SHOTS"))
W3 = 4 * T


def _zu(pg):
    """Browser schließen und warten, bis auch der GPU-Prozess (SwiftShader) weg ist."""
    try:
        pg.evaluate("() => { if (window.GS_STAGE && GS_STAGE.destroy) try { GS_STAGE.destroy(); } catch (e) {} }")
        pg.goto("about:blank")
    except Exception:
        pass
    browser_zu(pg)
    time.sleep(1.0)


def _gpx_punkte(pfad):
    t = open(pfad, encoding="utf-8").read()
    return [(float(a), float(b), float(c)) for a, b, c in re.findall(r'<trkpt lat="([\d.-]+)" lon="([\d.-]+)">\s*<ele>([\d.-]+)</ele>', t)]


def _syn():
    d, g = F.grober_tag()
    return [(p["lat"], p["lon"], p["alt"]) for p in g]


def _bereit(pg, ansicht):
    pg.wait_for_selector("#gsstage", timeout=W3)
    pg.wait_for_function("(a) => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === a; }", arg=ansicht, timeout=W3 * 2)
    if ansicht == "gelaende":
        pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=W3)
    quiet(pg, 900)


def _fertig(pg):
    """Kameraflug ans Ziel setzen und ein Bild zeichnen lassen."""
    pg.evaluate("() => { if (window.GS_STAGE && GS_STAGE.flugEnde) GS_STAGE.flugEnde(); }")
    quiet(pg, 500)


def _offen(pg):
    for d in pg.locator("details.tlsec").all():
        d.evaluate("e => e.open = true")


# ---------------------------------------------------------------- Aufbau ohne WebGL (einfache Ansicht)
def test_aufbau_kennzahlen_reihenfolge_keine_reiter(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        figs = pg.locator("#skifigs .fig")
        assert figs.count() == 3                                                    # 3.115.1: Kopf wie im Tourentagebuch
        txt = [figs.nth(i).inner_text().replace("\n", " ") for i in range(3)]
        for i, w in enumerate(("Abfahrten", "Abstieg", "Höchste Geschwindigkeit")):
            assert w in txt[i], txt
        bil = (pg.text_content("#skidaten") or "")                                             # Rest steht in der Tagesbilanz
        for w in ("Dauer", "Strecke Abfahrten", "Höchster Punkt", "Abfahrten", "Abstieg"):
            assert w in bil, (w, bil)
        assert txt[0].startswith("3")
        # keine Reiter, kein Film, keine Einzelansicht
        assert pg.locator("[id^=skitab], #skifilm, #skifig, .skitabs").count() == 0
        body = pg.inner_text("#gsbody")
        assert "Tagesfilm" not in body and "Einzelne Abfahrt" not in body and "Highlight" not in body
        # Reihenfolge der Abschnitte
        ids = pg.evaluate("() => [...document.querySelectorAll('#gsbody [id^=tls-ski]')].map(e => e.id)")
        assert ids == ["tls-skitag", "tls-skizeit", "tls-skiab", "tls-skimap", "tls-skiprof", "tls-skibilanz", "tls-skili"], ids
        assert pg.locator("#skimodus .skimb").count() == 3
        assert pg.errors == [] and pg.fremd == []
    finally:
        _zu(pg)


def test_liste_tempobalken_und_wertekarte(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        items = pg.locator("#skiabl .skiab")
        assert items.count() == 3
        assert pg.locator("#skiabl .skitbar i").count() == 3
        assert [items.nth(i).locator(".gsthn").inner_text().strip() for i in range(3)] == ["1", "2", "3"]
        assert pg.locator("#skikarte").is_hidden() and pg.locator("#skikarte0").is_visible()
        pg.click("#skiab-2")
        expect(pg.locator("#skiab-2")).to_have_attribute("aria-pressed", "true")
        pg.wait_for_function("() => SKI.sel === 1", timeout=W3)
        assert pg.locator("#skikarte").is_visible()
        assert pg.locator("#skikprof svg").count() == 1 and pg.locator("#skikarte .skikn").inner_text().strip() == "2"
        assert pg.evaluate("() => !document.getElementById('skiall').hidden && GS_STAGE.getUebersicht().sel !== null")
        pg.click("#skiab-2")                                          # nochmal: Wahl aufgehoben
        expect(pg.locator("#skiab-2")).to_have_attribute("aria-pressed", "false")
        pg.click("#skiab-3")
        pg.click("#skikx")
        expect(pg.locator("#skiab-3")).to_have_attribute("aria-pressed", "false")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_farbwechsel_legende_und_merken(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        leg = pg.locator("#skileg")
        expect(leg).to_contain_text("unter 20 km/h")                  # Standard: Tempo
        assert pg.locator("#skileg li").count() == 6 and pg.locator("#skimodus .skimb[aria-pressed=true]").inner_text().strip() == "Tempo"
        pg.click("#skimodus .skimb[data-m=gefaelle]")
        expect(leg).to_contain_text("bis 15 %")
        pg.click("#skimodus .skimb[data-m=zeit]")
        assert pg.evaluate("() => SKI.modus") == "zeit"
        pg.reload()
        _bereit(pg, "einfach")
        assert pg.evaluate("() => SKI.modus") == "zeit"                 # gemerkt
        assert pg.errors == []
    finally:
        _zu(pg)


def test_marken_start_ziel_lifte_einfache_ansicht(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        m = pg.evaluate("() => SKI.marken")
        starts = sorted(x["nr"] for x in m if x["art"] == "start")
        assert starts == [1, 2, 3]
        assert any(x["art"] == "lift" for x in m) and any(x["art"] == "tal" for x in m)
        pg.click("#skiab-2")
        # Marken werden beim nächsten Zeichnen neu gesetzt (nach dem Klick evtl. noch der alte Stand): auf den Zustand warten, nicht auf eine Zeit
        pg.wait_for_function("() => SKI.sel === 1 && (SKI.marken || []).some(x => x.nr === 2 && x.art === 'ziel')", timeout=T)
        m = pg.evaluate("() => SKI.marken")
        assert {x["art"] for x in m if x["nr"] == 2} >= {"start", "ziel"}    # die gewählte Abfahrt zeigt immer Start und Ziel
        assert pg.errors == []
    finally:
        _zu(pg)


def test_vollbild_und_schliessen(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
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


# ---------------------------------------------------------------- mit WebGL
def test_3d_uebersicht_zeigt_alles_flug_zur_abfahrt_doppeltipp(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        v0 = pg.evaluate("() => GS_STAGE.getView()")
        n = pg.evaluate("() => GS_STAGE.trackPoints")
        assert n > 20
        # alle Punkte der Abfahrten liegen im Bild (Startansicht passt den ganzen Tag ein)
        r = pg.evaluate("""() => { const o = document.getElementById('gsov').getBoundingClientRect(); let drin = 0, ges = 0;
          for (let i = 0; i < GS_STAGE.trackPoints; i += 7) { const q = GS_STAGE.projiziere(i); if (!q) continue; ges++; if (q[0] >= 0 && q[0] <= o.width && q[1] >= 0 && q[1] <= o.height) drin++; } return [drin, ges]; }""")
        assert r[1] > 5 and r[0] >= r[1] - 1, r
        _shot(pg, "ueb-start-1280-light.png", ziel="#gs3d")
        pg.click("#skiab-2")
        _fertig(pg)
        v1 = pg.evaluate("() => GS_STAGE.getView()")
        assert abs(v1["zoom"] - v0["zoom"]) > 0.05 or abs(v1["yaw"] - v0["yaw"]) > 0.02 or abs(v1["x"] - v0["x"]) > 5
        assert pg.evaluate("() => GS_STAGE.getUebersicht().sel[0]") >= 0
        _shot(pg, "ueb-abfahrt-1280-light.png", ziel="#gs3d")
        # Doppeltipp (zweimal schnell klicken) auf die Bühne setzt zurück
        b = pg.locator("#gsstage").bounding_box()
        pg.mouse.dblclick(b["x"] + b["width"] * 0.5, b["y"] + b["height"] * 0.55)
        _fertig(pg)
        v2 = pg.evaluate("() => GS_STAGE.getView()")
        assert abs(v2["zoom"] - v0["zoom"]) < 0.02 and abs(v2["x"] - v0["x"]) < 1
        assert pg.errors == []
    finally:
        _zu(pg)


def test_3d_antippen_im_bild_waehlt_abfahrt(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        ziel = pg.evaluate("""() => { const A = SKI.A; const s = A.abfahrten[2]; const i = (s.a + s.e) >> 1; const q = GS_STAGE.projiziere(i); return q; }""")
        b = pg.locator("#gsov").bounding_box()
        pg.mouse.click(b["x"] + ziel[0], b["y"] + ziel[1])
        pg.wait_for_function("() => SKI.sel === 2", timeout=W3)
        expect(pg.locator("#skiab-3")).to_have_attribute("aria-pressed", "true")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_3d_verdeckte_teile_dunkler_statt_weg(pw, app, webgl):
    pg = _seite(pw, app, "s8", "/ski", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        a = pg.evaluate("() => { const o = []; for (let i = 0; i < GS_STAGE.trackPoints; i += 3) { const q = GS_STAGE.projiziere(i); if (q) o.push(1); } return o.length; }")
        assert a > 100                                                  # jeder Punkt hat eine Bildlage; Verdecktes wird gedunkelt gezeichnet, nicht ausgelassen
        assert pg.evaluate("() => GS_STAGE.getLook ? 1 : 0") == 1
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("modus", ["tempo", "gefaelle", "zeit"])
def test_3d_farbmodi_wechseln_ohne_fehler(pw, app, webgl, modus):
    pg = _seite(pw, app, "s1", "/ski", attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        pg.click(f"#skimodus .skimb[data-m={modus}]")
        quiet(pg, 600)
        assert pg.evaluate("() => SKI.modus") == modus
        _shot(pg, f"ueb-farbe-{modus}-1280-light.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Bilder und Layout
@pytest.mark.parametrize("breite,schema", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_layout_und_bilder(pw, app, webgl, breite, schema):
    pg = _seite(pw, app, "s1", "/ski", width=breite, scheme=schema, attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        _offen(pg)
        quiet(pg, 600)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        kleine = pg.evaluate("""() => [...document.querySelectorAll('#skiabl .skiab, #skigo, #skiall, #skimodus .skimb, #gstools .sbtn, #skilook select')]
            .filter(e => e.offsetParent && e.getBoundingClientRect().height < 39.5).map(e => e.id || e.className)""")
        assert kleine == []
        _shot(pg, f"ueb-seite-{breite}-{schema}.png")
        pg.click("#skiab-2")
        _fertig(pg)
        _shot(pg, f"ueb-buehne-abfahrt-{breite}-{schema}.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_einfache_ansicht_bilder(pw, app):
    for breite, schema in ((390, "light"), (1280, "dark")):
        pg = _seite(pw, app, "s1", "/ski", width=breite, scheme=schema, init=NO_WEBGL, attrappe=SHOTS)
        try:
            _bereit(pg, "einfach")
            _offen(pg)
            _shot(pg, f"ueb-einfach-{breite}-{schema}.png")
            assert pg.errors == []
        finally:
            _zu(pg)


def test_vollbild_3d(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", width=390, attrappe=SHOTS)
    try:
        _bereit(pg, "gelaende")
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').classList.contains('gsfull')", timeout=W3)
        quiet(pg, 1200)
        _shot(pg, "ueb-vollbild-390-light.png", voll=False)
        pg.keyboard.press("Escape")
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Sprachen
DEUTSCH = re.compile(r"\b(Abfahrt\w*|Gefälle|Tagesbilanz|Geschwindigkeit|Skitag|Lifte|Pausen|Strecke|Höhe\w*|Dauer|Aufstieg\w*|Zwischenstück\w*|grün|schwarz|Zeitpunkt|Skidaten|antippen|Tageszeit|Tagesübersicht|Färben|Tempo|hervorheben|zeigen|Schnee|Karte|Darstellung|Ganzen|Ziehen|Doppeltipp)\b")


@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_sprachen_ohne_deutsche_reste(pw, app, lang):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL, lang=lang)
    try:
        _bereit(pg, "einfach")
        _offen(pg)
        pg.click("#skiab-2")
        quiet(pg, 600)
        txt = pg.evaluate("""() => { const o = [document.querySelector('#gsbody').innerText];
            document.querySelectorAll('#gsbody [aria-label],#gsbody [title]').forEach(e => o.push(e.getAttribute('aria-label') || '', e.getAttribute('title') || ''));
            document.querySelectorAll('#gsbody option').forEach(e => o.push(e.textContent)); return o.join('\\n'); }""")
        m = DEUTSCH.search(txt)
        assert not m, (m.group(0), txt[max(0, m.start() - 60):m.end() + 40])
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- echter Skitag und grobe Abtastung
def test_echter_skitag_bilder_und_marken(pw, app, webgl):
    pfad = os.environ.get("MT_SKI_GPX")
    if not pfad or not os.path.exists(pfad):
        pytest.skip("MT_SKI_GPX nicht gesetzt")
    from tests import kachel_attrappe as K
    K.spur(_gpx_punkte(pfad))
    pg = _seite(pw, app, "s9", "/ski", attrappe="spur", width=390)
    try:
        _bereit(pg, "gelaende")
        _shot(pg, "ueb-ischgl-390-light.png", ziel="#tls-skitag")
        steil = pg.evaluate("() => SKI.A.summary.steilste.gefMaxPct")
        assert steil < 70, steil
        assert pg.evaluate("() => SKI.marken.filter(x => x.art === 'start').length") >= 5
        pg.click("#skiab-5")
        _fertig(pg)
        _shot(pg, "ueb-ischgl-abfahrt-390-light.png", ziel="#tls-skitag")
        for m in ("gefaelle", "zeit"):
            pg.click(f"#skimodus .skimb[data-m={m}]")
            quiet(pg, 500)
            _shot(pg, f"ueb-ischgl-{m}-390-light.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_grobe_abtastung_alles_sichtbar(pw, app, webgl):
    from tests import kachel_attrappe as K
    K.spur(_syn())
    pg = _seite(pw, app, "s8", "/ski", attrappe="spur")
    try:
        _bereit(pg, "gelaende")
        _shot(pg, "ueb-grob-1280-light.png", ziel="#gs3d")
        assert pg.evaluate("() => SKI.marken.filter(x => x.art === 'start').length") >= 5
        assert pg.errors == []
    finally:
        _zu(pg)
