"""3.109.0 – Ski: Tagesübersicht (Standard-Reiter) und Tagesfilm (Browser, Chromium mit WebGL; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Tagesübersicht: ganzer Tag im Gelände, Abfahrten nach Geschwindigkeit, Antippen einer Abfahrt hebt sie hervor und zeigt die Werte. Tagesfilm: Titel, Highlights im Zeitraffer, Lifte als Schwenk, Schluss; Bedienung.
Nichts hängt an echter Zeit oder Bildrate: die Film-Uhr wird gesetzt (window.SKI_FILM.seek), die Bühne zeichnet dann ein Bild; nur der Wiedergabe-Test wartet auf einen Zustand (Film-Uhr > 0).
Gelände: Attrappe aus den Höhen der Spur (tests/kachel_attrappe.py, „spur“). Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt; mit MT_SKI_GPX=<Pfad> läuft ein Teil auf dem echten Track (nur lokal)."""
import os
import re

import pytest
from playwright.sync_api import expect

from tests import ski_fixture as F
from tests.helpers_ui import T, quiet  # noqa: E402
from tests.test_gleitschirm_3105_ui import NO_WEBGL, pw, webgl  # noqa: F401,E402
from tests.test_ski_3108_ui import _bereit, _seite, _shot, app  # noqa: F401,E402
from tests.test_ski_31081_grob import _gpx_punkte, _seite_grob, _syn, _zu  # noqa: E402
from tests.test_ski_31081_ui import PRUEFEN  # noqa: E402

ECHT = os.environ.get("MT_SKI_GPX") and os.path.exists(os.environ["MT_SKI_GPX"])
DEUTSCH = re.compile(
    r"\b(Abfahrt\w*|Gefälle|Tagesbilanz|Geschwindigkeit|Skitag|Lifte|Pausen|Strecke|Höhe\w*|Höchste\w*|Dauer|Aufstieg\w*|Abstieg|Länge|Längste|Steilste\w*|Beste|Gute|Echtzeit|Zeitleiste|Voriges|Nächstes|Auswahl|Tagesübersicht|Tagesfilm|Einzelne|antippen|Zeitraffer|Aktive Zeit|Legende|Ansicht)\b")


def _ws(pg):
    pg.wait_for_selector("#gsstage", timeout=90000)
    pg.wait_for_function("() => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === 'gelaende'; }", timeout=120000)
    pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
    quiet(pg, 800)


def _gelaende(pw, app, tour="s8", quelle=_syn, **kw):
    """Seite mit Gelände-Attrappe aus der Spur; Größe und Farbschema wie gewünscht (Standard: Handy, hell)."""
    from tests import kachel_attrappe as K
    K.spur(quelle())
    pg = _seite(pw, app, tour, "/ski", attrappe="spur", width=kw.pop("width", 390), scheme=kw.pop("scheme", "light"), lang=kw.pop("lang", "de"), **kw)
    _ws(pg)
    return pg


def _gpx_echt():
    return _gpx_punkte(os.environ["MT_SKI_GPX"])


def _punkt_auf_abfahrt(pg):
    """Ein Bildpunkt (Leinwandkoordinaten) auf einer Abfahrt und ein leerer Punkt, gefunden über die Pick-Funktion der Bühne."""
    pg.evaluate("() => document.getElementById('gsstage').scrollIntoView({block: 'center'})")
    return pg.evaluate("""() => { const G = window.GS_STAGE, r = document.getElementById('gsov').getBoundingClientRect(); let hit = null, leer = null;
        const y0 = Math.max(20, 70 - r.top), y1 = Math.min(r.height - 20, innerHeight - 90 - r.top);                  // nur der Teil, der zwischen Kopfzeile und Menü sichtbar ist
        for (let y = y0; y < y1 && !(hit && leer); y += 6) for (let x = 20; x < r.width - 70; x += 6) { const h = G.pick(x, y, 12);
          if (h && !hit) hit = {x: x + r.left, y: y + r.top, nr: h.nr}; if (!h && !leer && y > y0 + 0.5 * (y1 - y0)) leer = {x: x + r.left, y: y + r.top}; if (hit && leer) break; }
        return {hit, leer}; }""")


def _tipp(pg, x, y):
    """Ein Tipp aufs Bild. Die Uhr der Seite springt vorher eine Sekunde weiter, damit zwei Tipps nie als Doppeltipp zählen (der setzt die Ansicht zurück); echte Wartezeit gibt es nicht."""
    pg.evaluate("() => { if (!window.__dn) { const d = Date.now.bind(Date); window.__off = 0; Date.now = () => d() + window.__off; window.__dn = 1; } window.__off += 1000; }")
    pg.mouse.click(x, y)


# ---------------------------------------------------------------- Reiter (ohne WebGL: einfache Ansicht)
def test_standard_ist_tagesuebersicht_reiter_bedienen(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL, width=390)
    try:
        pg.wait_for_selector("#gsstage", timeout=T)
        pg.wait_for_function("() => document.querySelector('#gsstage').dataset.ansicht === 'einfach'", timeout=T)
        expect(pg.locator("#skitab-tag")).to_have_attribute("aria-selected", "true")
        assert [pg.locator(f"#skitab-{k}").inner_text() for k in ("tag", "film", "einzel")] == ["Tagesübersicht", "Tagesfilm", "Einzelne Abfahrt"]
        assert pg.get_attribute("#gsstage", "data-tab") == "tag"
        assert pg.locator("#skip-tag").is_visible() and not pg.locator("#skip-film").is_visible() and not pg.locator("#skip-einzel").is_visible()
        assert pg.locator("#skileg4 li").count() == 5                           # vier Geschwindigkeitsstufen und Lift
        assert pg.locator("#skikarte0").is_visible() and not pg.locator("#skikarte").is_visible()
        assert not pg.locator("#gshud").is_visible()                            # die Einblendung der Echtzeit-Ansicht gehört nicht zur Übersicht
        # Tagesfilm ohne Gelände: Hinweis, Bedienung gesperrt
        pg.click("#skitab-film")
        expect(pg.locator("#skifnote")).to_be_visible()
        assert pg.locator("#skifplay").is_disabled() and pg.locator("#skifseek").is_disabled()
        assert pg.get_attribute("#skitab-film", "aria-selected") == "true" and pg.get_attribute("#skitab-tag", "aria-selected") == "false"
        # Einzelne Abfahrt: die bisherige Echtzeit-Ansicht (Leiste mit Abspielen, Zeitregler, Tempo, Farbe)
        pg.click("#skitab-einzel")
        assert pg.locator("#gsplay").is_visible() and pg.locator("#gsseek").is_visible() and pg.locator("#gsspd").is_visible() and pg.locator("#skimod3").is_visible()
        assert pg.locator("#gshud").is_visible() and not pg.locator("#skifov").is_visible()
        # Pfeiltasten wechseln den Reiter
        pg.focus("#skitab-einzel")
        pg.keyboard.press("ArrowRight")
        expect(pg.locator("#skitab-tag")).to_have_attribute("aria-selected", "true")
        # Tippen auf die einfache Ansicht wählt ebenfalls
        p = _punkt_auf_abfahrt(pg)
        assert p["hit"], p
        _tipp(pg, p["hit"]["x"], p["hit"]["y"])
        expect(pg.locator("#skikarte")).to_be_visible()
        expect(pg.locator(f"#skiab-{p['hit']['nr']}")).to_have_attribute("aria-pressed", "true")
        _tipp(pg, p["leer"]["x"], p["leer"]["y"])
        expect(pg.locator("#skikarte")).to_be_hidden()
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Tagesübersicht im Gelände
@pytest.mark.parametrize("breite,schema", [(390, "light"), (390, "dark"), (1280, "light")])
def test_uebersicht_tippen_hebt_hervor_und_zeigt_karte(pw, app, webgl, breite, schema):
    pg = _gelaende(pw, app, width=breite, scheme=schema)
    try:
        assert pg.evaluate("() => [GS_STAGE.getMode(), GS_STAGE.getFilm(), !!GS_STAGE.getUebersicht(), GS_STAGE.getUebersicht().sel]") == ["orbit", 0, True, None]
        gelb = """() => { const c = document.getElementById('gsov'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, z = 0;
            for (let i = 0; i < d.length; i += 4) { if (d[i] > 240 && d[i + 1] > 190 && d[i + 1] < 225 && d[i + 2] < 40 && d[i + 3] > 200) n++; if (d[i + 3] > 0) z++; } return [n, z]; }"""
        pg.evaluate("() => GS_STAGE.now()")
        g0, z0 = pg.evaluate(gelb)
        assert g0 == 0 and z0 > 200                                              # Spur gezeichnet, nichts hervorgehoben
        _shot(pg, f"tag-uebersicht-{breite}-{schema}.png", ziel="#skitag")
        p = _punkt_auf_abfahrt(pg)
        assert p["hit"], p
        _tipp(pg, p["hit"]["x"], p["hit"]["y"])
        expect(pg.locator("#skikarte")).to_be_visible()
        nr = p["hit"]["nr"]
        assert pg.evaluate("() => GS_STAGE.getUebersicht().sel") == pg.evaluate("(n) => [SKI.A.abfahrten[n - 1].a, SKI.A.abfahrten[n - 1].e]", nr)
        expect(pg.locator(f"#skiab-{nr}")).to_have_attribute("aria-pressed", "true")
        expect(pg.locator("#skikarte")).to_contain_text(f"Abfahrt {nr}")
        pg.evaluate("() => GS_STAGE.now()")
        assert pg.evaluate(gelb)[0] > 100                                       # gelbe Unterlage der gewählten Abfahrt
        txt = pg.inner_text("#skikarte")
        for w in ("Geschwindigkeit", "Höhe", "Gefälle", "Länge", "Dauer", "km/h", "%", "In Echtzeit ansehen"):
            assert w in txt, w
        assert pg.locator("#skikarte .skikx").bounding_box()["height"] >= 44 and pg.locator("#skikecht").bounding_box()["height"] >= 36
        _shot(pg, f"tag-gewaehlt-{breite}-{schema}.png", ziel="#skitag")
        # leere Stelle antippen hebt die Wahl auf (Bildschirmlage nach dem Screenshot neu bestimmen)
        p = _punkt_auf_abfahrt(pg)
        _tipp(pg, p["leer"]["x"], p["leer"]["y"])
        expect(pg.locator("#skikarte")).to_be_hidden()
        pg.evaluate("() => GS_STAGE.now()")
        assert pg.evaluate(gelb)[0] == 0
        # Liste unten wählt ebenfalls; „Auswahl aufheben“ und „In Echtzeit ansehen“
        pg.locator("#tls-skiab").evaluate("e => e.open = true")
        pg.click("#skiab-2")
        expect(pg.locator("#skikarte")).to_contain_text("Abfahrt 2")
        pg.click("#skikx")
        expect(pg.locator("#skikarte")).to_be_hidden()
        pg.click("#skiab-3")
        pg.click("#skikecht")
        expect(pg.locator("#skitab-einzel")).to_have_attribute("aria-selected", "true")
        assert pg.evaluate("() => Math.abs(GS_STAGE.getT() - SKI.A.abfahrten[2].t0) < 1") and pg.evaluate("() => [GS_STAGE.getUebersicht(), GS_STAGE.getFilm()]") == [None, 0]
        assert pg.errors == [] and pg.fremd == []
    finally:
        _zu(pg)


def test_uebersicht_ganzer_tag_im_bild_und_kamera_frei(pw, app, webgl):
    pg = _gelaende(pw, app)
    try:
        # Startansicht: alle Messpunkte des Tages liegen im Bild
        r = pg.evaluate("""() => { const G = window.GS_STAGE, c = document.getElementById('gsov').getBoundingClientRect(); G.now(); let aus = 0, n = 0;
            for (let i = SKI.A.startIdx; i <= SKI.A.endeIdx; i += 7) { const q = G.projiziere(i); n++; if (!q || q[0] < 0 || q[0] > c.width || q[1] < 0 || q[1] > c.height) aus++; } return [aus, n]; }""")
        assert r[0] == 0 and r[1] > 100, r
        # frei drehbar: Ziehen ändert den Blickwinkel, Doppeltipp setzt zurück, Zoom
        v0 = pg.evaluate("() => GS_STAGE.getView()")
        b = pg.locator("#gsov").bounding_box()
        pg.mouse.move(b["x"] + 100, b["y"] + 200)
        pg.mouse.down()
        pg.mouse.move(b["x"] + 220, b["y"] + 150, steps=4)
        pg.mouse.up()
        v1 = pg.evaluate("() => GS_STAGE.getView()")
        assert abs(v1["yaw"] - v0["yaw"]) > 0.3 and v1["mode"] == "orbit"
        pg.click("#gszoomin")
        assert pg.evaluate("() => GS_STAGE.getView().zoom") > v0["zoom"]
        # nach dem Drehen liegen die Kameras weiter über dem Gelände
        c = pg.evaluate("() => Object.assign({t: GS_STAGE.getT()}, (GS_STAGE.now(), GS_STAGE.getCam()))")
        assert pg.evaluate(PRUEFEN, [c]) == []
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Tagesfilm
def _film(pg, f):
    pg.evaluate("(f) => SKI_FILM.seek(f)", f)


def _kamera_ok(pg):
    c = pg.evaluate("() => Object.assign({t: GS_STAGE.getT()}, GS_STAGE.getCam())")
    return pg.evaluate(PRUEFEN, [c])


def test_film_abschnitte_einblendungen_und_buehne(pw, app, webgl):
    pg = _gelaende(pw, app)
    try:
        pg.click("#skitab-film")
        pg.wait_for_function("() => SKI_FILM.zustand().tab === 'film'", timeout=T)
        plan = pg.evaluate("() => SKI_FILM.plan()")
        segs = plan["segmente"]
        assert 45 <= plan["dauerS"] <= 60 and [s["art"] for s in segs][0] == "titel" and segs[-1]["art"] == "ende"
        assert pg.locator("#skifov").is_visible() and pg.locator("#skitabs").is_visible()
        # Zeitleiste: Marken für alle Highlights, Anzeige der Zeit
        assert pg.locator("#skifticks i").count() == len(plan["highlights"])
        for k, s in enumerate(segs):
            for u in (0.15, 0.5, 0.95):
                f = s["f0"] + u * s["dauerS"]
                _film(pg, f)
                assert pg.evaluate("() => SKI_FILM.zustand().seg") == k
                assert pg.get_attribute("#gsstage", "data-film") == str(k)
                tm = pg.inner_text("#skiftime")
                assert re.fullmatch(r"\d+:\d\d / \d+:\d\d", tm), tm
                assert abs(int(pg.input_value("#skifseek")) - round(f / plan["dauerS"] * 1000)) <= 1
                vis = {i: pg.locator("#" + i).is_visible() for i in ("skiftitel", "skifende", "skifcap", "skifhud")}
                if s["art"] == "titel":
                    assert vis == {"skiftitel": True, "skifende": False, "skifcap": False, "skifhud": False}
                    assert pg.evaluate("() => [GS_STAGE.getMode(), GS_STAGE.getFilm(), !!GS_STAGE.getUebersicht()]") == ["orbit", 0, True]
                    txt = pg.text_content("#skiftitel")
                    assert "Skitag grob" in txt and "Abfahrten" in txt and "Abstieg" in txt and "Strecke Abfahrten" in txt and "18" in txt
                elif s["art"] == "ende":
                    assert vis == {"skiftitel": False, "skifende": True, "skifcap": False, "skifhud": False}
                    txt = pg.text_content("#skifende")
                    for w in ("Tagesbilanz", "Abfahrten", "Abstieg", "Strecke Abfahrten", "Höchste Geschwindigkeit", "Steilstes Gefälle", "Aktive Zeit"):
                        assert w in txt, w
                else:
                    assert vis == {"skiftitel": False, "skifende": False, "skifcap": True, "skifhud": True}
                    assert pg.evaluate("() => [GS_STAGE.getMode(), GS_STAGE.getUebersicht()]") == ["cine", None]
                    assert pg.evaluate("() => GS_STAGE.getFilm()") == pytest.approx(s["lapse"])
                    # Stand der Bühne = Zeit des Plans
                    assert abs(pg.evaluate("() => GS_STAGE.getT()") - pg.evaluate("(f) => SkiRechnung.filmAt(SKI.plan, f).t", f)) < 1
                    # Einblendung: Werte aus den Messpunkten (unabhängig nachgerechnet), Profilpunkt im Profil
                    exp = pg.evaluate("""(t) => { const A = SKI.A, i = SkiRechnung.idxAt(A.t, t), j = Math.min(A.t.length - 1, i + 1), u = j > i ? (t - A.t[i]) / (A.t[j] - A.t[i]) : 0;
                        return [A.vKmh[i] + (A.vKmh[j] - A.vKmh[i]) * u, A.alt[i] + (A.alt[j] - A.alt[i]) * u, Math.max(0, A.gef[i] + (A.gef[j] - A.gef[i]) * u)]; }""", pg.evaluate("(f) => SkiRechnung.filmAt(SKI.plan, f).t", f))
                    num = lambda sel: float(re.sub(r"[^\d,]", "", pg.inner_text(sel)).replace(",", ".") or 0)
                    assert abs(num("#skifv") - exp[0]) <= 0.51 and abs(num("#skifh") - exp[1]) <= 0.51
                    if s["art"] == "highlight":
                        assert abs(num("#skifg") - exp[2]) <= 0.51
                        cap = pg.inner_text("#skifcap")
                        assert f"{s['hl'] + 1}/{len(plan['highlights'])}" in cap and f"Abfahrt {s['nr']}" in cap
                        h = plan["highlights"][s["hl"]]
                        assert any(w in cap for w in ("Schnellste", "Längste", "Steilste", "Höchste", "Beste", "Gute"))
                    else:
                        assert "Lift" in pg.inner_text("#skifcap")
                    dot = pg.locator("#skifdot").bounding_box(); pb = pg.locator(".skifprof").bounding_box()
                    assert pb["x"] - 7 <= dot["x"] + 6 <= pb["x"] + pb["width"] + 7 and pb["y"] - 7 <= dot["y"] + 6 <= pb["y"] + pb["height"] + 7
                    assert _kamera_ok(pg) == []
                # keine Überlappung der festen Einblendungen mit dem Rand der Bühne (390 px)
                sb = pg.locator("#gsstage").bounding_box()
                for i in ("skifcap", "skifhud", "skiftitel", "skifende"):
                    if pg.locator("#" + i).is_visible():
                        bb = pg.locator("#" + i).bounding_box()
                        assert bb["x"] >= sb["x"] - 1 and bb["x"] + bb["width"] <= sb["x"] + sb["width"] + 1 and bb["y"] >= sb["y"] - 1 and bb["y"] + bb["height"] <= sb["y"] + sb["height"] + 1, (i, bb, sb)
                if u == 0.5:
                    _shot(pg, f"film-{k:02d}-{s['art']}-390-light.png", ziel="#gsstage")
        assert pg.errors == [] and pg.fremd == []
    finally:
        _zu(pg)


def test_film_bedienung_vor_zurueck_leiste_wiedergabe_vollbild(pw, app, webgl):
    pg = _gelaende(pw, app)
    pg.set_default_timeout(60000)
    try:
        pg.click("#skitab-film")
        pg.wait_for_function("() => SKI_FILM.zustand().tab === 'film'", timeout=4 * T)
        plan = pg.evaluate("() => SKI_FILM.plan()")
        starts = [m["f"] for m in plan["marken"]]                                # Titel, Highlights, Schluss
        zust = lambda: pg.evaluate("() => SKI_FILM.zustand().f")
        # Vor
        got = [zust()]
        for _ in starts[1:]:
            pg.click("#skifnext")
            got.append(zust())
        assert got == pytest.approx(starts)
        pg.click("#skifnext")
        assert zust() == pytest.approx(plan["dauerS"])                           # nach dem Schluss: ans Ende
        # Zurück: zuerst auf den Beginn des Schlusses, dann Highlight für Highlight bis zum Anfang
        for s in reversed(starts):
            pg.click("#skifprev")
            assert zust() == pytest.approx(s), (s, starts, plan["dauerS"])
        pg.click("#skifprev")
        assert zust() == 0
        # Zeitleiste ziehen
        pg.evaluate("() => { const e = document.getElementById('skifseek'); e.value = '500'; e.dispatchEvent(new Event('input', {bubbles: true})); }")
        assert zust() == pytest.approx(plan["dauerS"] / 2, abs=0.05)
        # Leertaste im Bild, Pfeiltasten springen
        pg.focus("#gsstage")
        pg.keyboard.press("ArrowRight")
        assert zust() > plan["dauerS"] / 2
        # Wiedergabe: Film-Uhr läuft, Pause hält an (kein fester Zeitpunkt, nur der Zustand)
        _film(pg, 0)
        pg.click("#skifplay")
        expect(pg.locator("#skifplay")).to_have_attribute("aria-label", "Pause")
        pg.wait_for_function("() => SKI_FILM.zustand().f > 0.3 && SKI_FILM.zustand().spielt", timeout=180000)
        assert pg.evaluate("() => GS_STAGE.isPlaying()") is False                # die Bühne läuft nicht selbst, die Film-Uhr treibt sie
        pg.click("#skifplay")
        expect(pg.locator("#skifplay")).to_have_attribute("aria-label", "Abspielen")
        f1 = zust()
        quiet(pg, 600)
        assert zust() == f1 and not pg.evaluate("() => SKI_FILM.zustand().spielt")
        # Wiedergabe bis zum Schluss: Sprung ans Ende, dann hält der Film von selbst an
        pg.evaluate("() => SKI_FILM.seek(SKI_FILM.plan().dauerS - 0.4)")
        pg.click("#skifplay")
        pg.wait_for_function("() => !SKI_FILM.zustand().spielt", timeout=180000)
        assert zust() == pytest.approx(plan["dauerS"]) and pg.get_attribute("#skifplay", "aria-label") == "Abspielen"
        # Vollbild: Bühne und Film-Bedienung im Vollbild, Einblendung bleibt im Bild
        _film(pg, starts[1] + 3)
        pg.click("#gsfs")
        pg.wait_for_function("() => document.getElementById('gs3d').classList.contains('gsfull')", timeout=4 * T)
        quiet(pg, 600)
        assert pg.locator("#skifplay").is_visible() and pg.locator("#skifcap").is_visible() and pg.locator("#skifhud").is_visible()
        sb, hb, cb = pg.locator("#gsstage").bounding_box(), pg.locator("#skifhud").bounding_box(), pg.locator("#gsctl").bounding_box()
        assert hb["y"] + hb["height"] <= cb["y"] + 1, (hb, cb)                   # die Werte liegen nicht unter der Bedienung
        _shot(pg, "film-vollbild-390-light.png")
        pg.click("#gsfs")
        pg.wait_for_function("() => !document.getElementById('gs3d').classList.contains('gsfull')", timeout=4 * T)
        assert pg.errors == []
    finally:
        _zu(pg)


def test_einzelne_abfahrt_bleibt_in_echtzeit_nach_film_und_uebersicht(pw, app, webgl):
    pg = _gelaende(pw, app)
    try:
        pg.click("#skitab-film")
        _film(pg, 12)
        pg.click("#skitab-einzel")
        pg.wait_for_function("() => GS_STAGE.getUebersicht() === null && GS_STAGE.getFilm() === 0", timeout=T)
        assert pg.evaluate("() => [GS_STAGE.getMode(), document.getElementById('gscam').value, GS_STAGE.isPlaying()]") == ["orbit", "orbit", False]
        assert pg.locator("#gsplay").is_visible() and not pg.locator("#skifov").is_visible()
        pg.select_option("#gscam", "chase")
        pg.evaluate("() => { GS_STAGE.speed = 1; GS_STAGE.setT(SKI.A.abfahrten[1].t0 + 20000); GS_STAGE.now(); }")
        assert pg.evaluate("() => GS_STAGE.getFigur().imLift") is False
        assert pg.evaluate("() => GS_STAGE.getCam().mode") == "chase"
        # Echtzeit: Wiedergabe im Tempo 1× schreitet voran
        t0 = pg.evaluate("() => GS_STAGE.getT()")
        pg.click("#gsstufen #gsspd-1") if pg.locator("#gsspd-1").count() else None
        pg.click("#gsplay")
        pg.wait_for_function("(t) => GS_STAGE.getT() > t + 200", arg=t0, timeout=60000)
        pg.click("#gsplay")
        # wieder Übersicht: die Echtzeit-Wiedergabe ist angehalten
        pg.click("#skitab-tag")
        assert pg.evaluate("() => [GS_STAGE.isPlaying(), GS_STAGE.getMode(), !!GS_STAGE.getUebersicht()]") == [False, "orbit", True]
        pg.click("#skitab-einzel")
        assert pg.evaluate("() => GS_STAGE.getMode()") == "chase"
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("schema,breite", [("dark", 390), ("light", 1280)])
def test_film_bilder_dunkel_und_breit(pw, app, webgl, schema, breite):
    pg = _gelaende(pw, app, width=breite, scheme=schema)
    try:
        pg.click("#skitab-film")
        plan = pg.evaluate("() => SKI_FILM.plan()")
        for k, s in enumerate(plan["segmente"]):
            if s["art"] in ("titel", "highlight", "ende"):
                _film(pg, s["f0"] + 0.55 * s["dauerS"])
                quiet(pg, 200)
                _shot(pg, f"film-{k:02d}-{s['art']}-{breite}-{schema}.png", ziel="#gsstage")
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
    finally:
        _zu(pg)


@pytest.mark.skipif(not ECHT, reason="kein echter Track (MT_SKI_GPX)")
def test_echter_track_uebersicht_und_film(pw, app, webgl):
    pg = _gelaende(pw, app, tour="s9", quelle=_gpx_echt)
    try:
        _shot(pg, "echt-uebersicht-390-light.png", ziel="#skitag")
        p = _punkt_auf_abfahrt(pg)
        assert p["hit"]
        _tipp(pg, p["hit"]["x"], p["hit"]["y"])
        _shot(pg, "echt-gewaehlt-390-light.png", ziel="#skitag")
        pg.click("#skitab-film")
        plan = pg.evaluate("() => SKI_FILM.plan()")
        assert 45 <= plan["dauerS"] <= 60 or len(plan["highlights"]) < 4
        for k, s in enumerate(plan["segmente"]):
            for u in (0.1, 0.5, 0.9):
                _film(pg, s["f0"] + u * s["dauerS"])
                if s["art"] in ("highlight", "lift"):
                    assert _kamera_ok(pg) == []
                if u == 0.5:
                    _shot(pg, f"echt-film-{k:02d}-{s['art']}-390-light.png", ziel="#gsstage")
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Sprachen
@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_sprachen_ohne_deutsche_reste(pw, app, webgl, lang):
    pg = _gelaende(pw, app, lang=lang)
    try:
        def sammeln():
            return pg.evaluate("""() => { const o = [document.querySelector('#skitag').textContent];
                document.querySelectorAll('#skitag [aria-label],#skitag [title]').forEach(e => o.push(e.getAttribute('aria-label') || '', e.getAttribute('title') || ''));
                document.querySelectorAll('#skitag option').forEach(e => o.push(e.textContent)); o.push(document.getElementById('gshint').textContent); return o.join('\\n'); }""")
        p = _punkt_auf_abfahrt(pg)
        _tipp(pg, p["hit"]["x"], p["hit"]["y"])
        texte = [sammeln()]
        pg.click("#skitab-film")
        plan = pg.evaluate("() => SKI_FILM.plan()")
        for s in plan["segmente"]:
            _film(pg, s["f0"] + 0.5 * s["dauerS"])
            texte.append(sammeln())
        pg.click("#skitab-einzel")
        texte.append(sammeln())
        for t in texte:
            t = re.sub(r"©[^\n]*", "", t)                              # Quellenangabe der Karte (bestehend, nicht übersetzt)
            m = DEUTSCH.search(t)
            assert not m, (m and m.group(0), t[max(0, m.start() - 80):m.end() + 80])
        assert pg.errors == []
    finally:
        _zu(pg)
