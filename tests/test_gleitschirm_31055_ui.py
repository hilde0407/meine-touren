"""3.105.5 – Flug-Seite: Kamera „Pilotensicht“ und stufenloses Tempo (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Gleiche Bauweise wie tests/test_gleitschirm_3105_ui.py (eigener Server, erzeugte Kacheln, nie ein Fremdserver, kein WebGL = einfache Ansicht). Die reine Rechnung (Kurs ohne Sprünge in einer
synthetischen Spirale, Tempo-Abbildung) prüft tests/test_gleitschirm_3105.py unter Node. Hier: Bedienung und Anzeige. Nur auf einem echten Handy prüfbar: wie sich die Kamerabewegung anfühlt und das Ziehen mit dem Finger."""
import math

import pytest
from playwright.sync_api import expect
from tests.helpers_ui import T, quiet, browser_zu, ms  # noqa: F401
from tests.test_gleitschirm_3105_ui import NO_WEBGL, _bereit, _page, _shot, app, pw, webgl  # noqa: F401

DATA_T = "() => +document.querySelector('#gsstage').dataset.t"
SPEICHER = "try { localStorage.setItem('mt_gs_%s', '%s'); } catch (e) {}"


def _tempo(pg):
    return pg.evaluate("() => ({t: document.querySelector('#gsstage').dataset.tempo, txt: document.querySelector('#gsspdv').textContent, wert: +document.querySelector('#gsspd').value,"
                       " an: [...document.querySelectorAll('#gsstufen .gstb')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.f), speed: window.GS_STAGE && window.GS_STAGE.speed})")


def _pilot_bereit(pg):
    pg.select_option("#gscam", "pilot")
    pg.wait_for_function("() => window.GS_STAGE && window.GS_STAGE.getPilot && !!window.GS_STAGE.getPilot()", timeout=T)


# ---------------------------------------------------------------- Tempo
@pytest.mark.kern
@pytest.mark.parametrize("width,scheme", [(390, "light"), (390, "dark"), (1280, "light")])
def test_tempo_regler_tastatur_klick_beschriftung_schnellwahl(pw, app, width, scheme):
    pg = _page(pw, app, "f1", width=width, scheme=scheme, init=NO_WEBGL)       # einfache Ansicht: deterministisch, ohne GPU; der Regler ist in beiden Ansichten derselbe
    try:
        _bereit(pg, "einfach")
        r = _tempo(pg)
        assert r["t"] == "60" and r["txt"] == "60×" and r["an"] == ["60"] and r["speed"] == 60            # Vorgabe wie bisher
        # Tippflächen (44 px) und kein seitliches Scrollen
        for sel in ("#gsspd", "#gsspd-15", "#gsspd-60", "#gsspd-240"):
            bb = pg.locator(sel).bounding_box()
            assert bb["width"] >= 44 and bb["height"] >= 44, (sel, bb)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        # Echtzeit am linken Ende, 480× am rechten; Pfeiltasten in kleinen Schritten
        pg.locator("#gsspd").fill("0")
        r = _tempo(pg)
        assert r["txt"] == "Echtzeit" and r["t"] == "1" and r["an"] == ["15"] and r["speed"] == 1, r       # 3.106.0: bei Echtzeit ist die nächstliegende Stufe (15×) markiert
        pg.locator("#gsspd").focus()
        pg.keyboard.press("ArrowRight")
        r = _tempo(pg)
        assert r["wert"] == 1 and r["t"] == "1.1" and r["txt"] == "1,1×", r
        pg.keyboard.press("End")
        r = _tempo(pg)
        assert r["txt"] == "480×" and r["t"] == "480" and r["speed"] == 480, r
        pg.keyboard.press("ArrowLeft")
        assert _tempo(pg)["wert"] == 99
        pg.keyboard.press("Home")
        assert _tempo(pg)["txt"] == "Echtzeit"
        # Klick/Berührung auf die Leiste ändert Faktor und Beschriftung
        bb = pg.locator("#gsspd").bounding_box()
        ziel = (bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] / 2)
        if width < 500:
            pg.touchscreen.tap(*ziel)
        else:
            pg.mouse.click(*ziel)
        r = _tempo(pg)
        erwartet = pg.evaluate("(v) => GsRechnung.tempoVon(v)", r["wert"])
        assert 40 <= r["wert"] <= 60 and float(r["t"]) == erwartet and r["txt"] == f"{erwartet}×", r
        # Schnellwahl: setzt Faktor und Regler, markiert genau diese Stufe
        for f, stand in ((15, 44), (240, 89), (60, 66)):
            pg.click(f"#gsspd-{f}")
            r = _tempo(pg)
            assert r["t"] == str(f) and r["txt"] == f"{f}×" and r["wert"] == stand and r["an"] == [str(f)] and r["speed"] == f, r
            expect(pg.locator(f"#gsspd-{f}")).to_have_attribute("aria-pressed", "true")
        # der Regler rastet auf der Stufe ein (Stand 66 = 60×) und markiert sie, daneben nicht
        pg.locator("#gsspd").fill("66")
        assert _tempo(pg)["an"] == ["60"]
        pg.locator("#gsspd").fill("67")
        r = _tempo(pg)
        assert r["an"] == ["60"] and r["txt"] == "63×", r                 # 3.106.0: zwischen den Stufen ist die nächstliegende markiert (nicht mehr keine)
        # genau eine Stufe markiert, immer die nächste auf der logarithmischen Skala (Regler Stand → Faktor → Stufe)
        for stand, stufe in ((0, "15"), (20, "15"), (50, "15"), (56, "60"), (78, "240"), (80, "240"), (100, "240")):
            pg.locator("#gsspd").fill(str(stand))
            r = _tempo(pg)
            assert r["an"] == [stufe], (stand, stufe, r)
            expect(pg.locator(f"#gsspd-{stufe}")).to_have_attribute("aria-pressed", "true")
        pg.locator("#gsspd").fill("67")
        # gemerkt: nach dem Neuladen derselbe Faktor
        pg.reload()
        _bereit(pg, "einfach")
        r = _tempo(pg)
        assert r["t"] == "63" and r["txt"] == "63×" and r["speed"] == 63, r
        # Wiedergabe mit dem eingestellten Tempo; Pause und Neustart lassen es unverändert
        t0 = pg.evaluate(DATA_T)
        pg.click("#gsspd-240")
        pg.click("#gsplay")
        pg.wait_for_function("(t) => +document.querySelector('#gsstage').dataset.t > t + 5000", arg=t0, timeout=T)
        pg.click("#gsplay")
        assert _tempo(pg)["t"] == "240" and _tempo(pg)["speed"] == 240
        _shot(pg, f"flug-tempo-{width}-{scheme}.png")
        assert pg.errors == [] and pg.fremd == []
    finally:
        browser_zu(pg)


def test_tempo_alte_gespeicherte_werte_und_unsinn(pw, app):
    for gespeichert, erwartet in (("15", "15×"), ("240", "240×"), ("37", "37×"), ("1", "Echtzeit"), ("abc", "60×"), ("9999", "60×"), ("0", "60×")):
        pg = _page(pw, app, "f1", init=NO_WEBGL.replace("(() =>", "(() => { try { localStorage.setItem('mt_gs_tempo', %r); } catch (e) {} }) ();(() =>" % gespeichert, 1))
        try:
            _bereit(pg, "einfach")
            assert pg.inner_text("#gsspdv") == erwartet, (gespeichert, pg.inner_text("#gsspdv"))
        finally:
            browser_zu(pg)


@pytest.mark.parametrize("lang,echtzeit,tempo,gruppe,hinweis", [
    ("en", "Real time", "Speed", "Quick pick", "Pilot view"),
    ("fr", "Temps réel", "Vitesse", "Choix rapide", "Vue du pilote"),
    ("es", "Tiempo real", "Velocidad", "Selección rápida", "Vista del piloto"),
])
def test_uebersetzung_tempo_und_hinweis_ohne_webgl(pw, app, lang, echtzeit, tempo, gruppe, hinweis):
    pg = _page(pw, app, "f1", width=390, lang=lang, init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        pg.locator("#gsspd").fill("0")
        expect(pg.locator("#gsspdv")).to_have_text(echtzeit)
        expect(pg.locator("label[for=gsspd]")).to_have_text(tempo)
        expect(pg.locator("#gsstufen")).to_have_attribute("aria-label", gruppe)
        expect(pg.locator("#gsspd")).to_have_attribute("aria-valuetext", echtzeit)
        txt = pg.inner_text("#gshint")
        assert hinweis in txt and "Gelände" not in txt and "Verfolger" not in txt and "einfachen" not in txt, txt
        for w in ("Echtzeit", "Schnellwahl", "Pilotensicht"):
            assert w not in pg.evaluate("() => document.getElementById('gs3d').innerText"), (lang, w)
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Einfache Ansicht: ehrlicher Hinweis statt Kamera
def test_einfache_ansicht_ohne_kameraschalter_mit_hinweis_und_gespeicherter_pilotensicht(pw, app):
    pg = _page(pw, app, "f1", init=NO_WEBGL.replace("(() =>", "(() => { %s }) ();(() =>" % (SPEICHER % ("kamera", "pilot")), 1))
    try:
        _bereit(pg, "einfach")
        assert pg.locator("#gscamw").is_hidden()
        expect(pg.locator("#gshint")).to_contain_text("nur diese Kamera")
        expect(pg.locator("#gshint")).to_contain_text("Pilotensicht")
        assert pg.get_attribute("#gsstage", "data-kamera") == ""
        pg.locator("#gsseek").fill("400")                                         # trotzdem alles bedienbar
        pg.wait_for_function("() => document.querySelector('#gshz').textContent !== '0:00'", timeout=T)
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Pilotensicht im Gelände (echtes WebGL)
@pytest.mark.kern
@pytest.mark.parametrize("width,scheme", [(1280, "light"), (390, "dark")])
def test_pilotensicht_waehlbar_blick_nick_rollen_umschauen_und_zurueck(pw, app, webgl, width, scheme):
    pg = _page(pw, app, "f1", width=width, scheme=scheme)
    try:
        _bereit(pg, "gelaende")
        # Vorgabe bleibt Umkreisen; Pilotensicht steht im selben Schalter
        assert pg.input_value("#gscam") == "orbit" and pg.evaluate("() => window.GS_STAGE.getView().mode") == "orbit"
        assert pg.locator("#gscam option").all_inner_texts() == ["Umkreisen", "Verfolger", "Pilotensicht", "Kino"]
        expect(pg.locator("#gshint")).not_to_contain_text("Pilotensicht")
        bb = pg.locator("#gscam").bounding_box()
        assert bb["height"] >= 44
        if width < 500:
            assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        # Erste Gleitstrecke (nach Osten, geradeaus, sinkend)
        pg.locator("#gsseek").fill("100")
        pg.wait_for_function("() => +document.querySelector('#gsseek').value === 100 && +document.querySelector('#gsstage').dataset.t > 0", timeout=T)
        _pilot_bereit(pg)
        assert pg.get_attribute("#gsstage", "data-kamera") == "pilot" and pg.evaluate("() => window.GS_STAGE.getView().mode") == "pilot"
        expect(pg.locator("#gshint")).to_contain_text("Der Blick geht in Flugrichtung")
        pg.wait_for_function("() => Math.abs(window.GS_STAGE.getPilot().kurs - Math.PI / 2) < 0.15", timeout=T)
        c = pg.evaluate("() => ({...window.GS_STAGE.getPilot(), alt: window.GS_STAGE.getPilot().alt - window.GS_STAGE.state().alt})")
        assert c["nick"] < 0 and abs(c["rollen"]) < 0.03 and c["alt"] >= 0.5, c               # Gleiten: Blick leicht nach unten, keine Neigung
        # Rechtskreis der ersten Thermik: Neigung nach rechts, Blick nach oben (Steigen)
        ziel = int(pg.locator("#gsthl .gsth").first.get_attribute("data-t"))
        pg.locator("#gsseek").fill(str(pg.evaluate("(z) => Math.round((z + 30000 - GS_STAGE.minT) / (GS_STAGE.maxT - GS_STAGE.minT) * 1000)", ziel)))     # 30 s nach Beginn der ersten Thermik
        pg.wait_for_function("() => window.GS_STAGE.getPilot().rollen > 0.03 && window.GS_STAGE.getPilot().nick > 0", timeout=T)
        c = pg.evaluate("() => window.GS_STAGE.getPilot()")
        assert 0 < c["rollen"] <= 0.3 + 1e-9 and 0 < c["nick"] <= 0.3 + 1e-9, c                                  # dezent begrenzt (höchstens 17 Grad)
        # Das Bild ist wirklich gezeichnet (verschiedene Farben)
        n = pg.evaluate("""() => { const c = document.getElementById('gsgl'); const t = document.createElement('canvas'); t.width = 64; t.height = 48;
          const x = t.getContext('2d'); x.drawImage(c, 0, 0, 64, 48); const d = x.getImageData(0, 0, 64, 48).data; const s = new Set();
          for (let i = 0; i < d.length; i += 4) s.add((d[i] >> 4) + ',' + (d[i + 1] >> 4) + ',' + (d[i + 2] >> 4)); return s.size; }""")
        assert n >= 4, n
        # Umschauen: Ziehen nach rechts = nach links schauen; Pfeiltaste; Zurücksetzen
        sb = pg.locator("#gsov").bounding_box()
        pg.mouse.move(sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(sb["x"] + sb["width"] / 2 + 80, sb["y"] + sb["height"] / 2, steps=4)
        pg.mouse.up()
        pg.wait_for_function("() => window.GS_STAGE.getView().lookYaw < -0.3", timeout=T)
        pg.wait_for_function("() => window.GS_STAGE.getPilot().lookYaw < -0.3", timeout=T)
        pg.click("#gsreset")
        pg.wait_for_function("() => window.GS_STAGE.getView().lookYaw === 0 && window.GS_STAGE.getView().lookPitch === 0", timeout=T)
        pg.locator("#gsstage").focus()
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_function("() => window.GS_STAGE.getView().lookYaw < 0", timeout=T)
        pg.keyboard.press("Home")
        pg.wait_for_function("() => window.GS_STAGE.getView().lookYaw === 0", timeout=T)
        # Wiedergabe mit höchstem Tempo: kein Sprung des Kurses von Bild zu Bild (höchstens 2,5 rad/s, je Bild über höchstens 50 ms gerechnet)
        pg.locator("#gsspd").focus()
        pg.keyboard.press("End")
        assert _tempo(pg)["txt"] == "480×"
        pg.locator("#gsseek").fill("0")
        pg.click("#gsplay")
        r = pg.evaluate("""() => new Promise(res => { let n = 0, last = null, lt = 0, max = 0, bad = 0; const f = tm => { const p = window.GS_STAGE.getPilot(); if (p && last !== null) { let d = p.kurs - last; d = Math.atan2(Math.sin(d), Math.cos(d));
            const erlaubt = 2.5 * 0.05 + 0.005;      // je Bild höchstens 2,5 rad/s über höchstens 50 ms
             if (Math.abs(d) > erlaubt) bad++; max = Math.max(max, Math.abs(d)); } last = p ? p.kurs : null; lt = tm; if (++n < 90) requestAnimationFrame(f); else res({max, bad, n}); }; requestAnimationFrame(f); })""")
        assert r["bad"] == 0, r
        pg.wait_for_function("() => document.querySelector('#gsplay').getAttribute('aria-label') === 'Abspielen'", timeout=T)         # bei 480-fach ist der Flug in Sekunden zu Ende
        # Das Tempo blieb beim Kamerawechsel erhalten; zurück zu Umkreisen und Verfolger
        pg.select_option("#gscam", "chase")
        pg.select_option("#gscam", "orbit")
        assert pg.evaluate("() => window.GS_STAGE.getView().mode") == "orbit" and pg.get_attribute("#gsstage", "data-kamera") == "orbit"
        expect(pg.locator("#gshint")).not_to_contain_text("Pilotensicht")
        r = _tempo(pg)
        assert r["t"] == "480" and r["speed"] == 480, r
        _shot(pg, f"flug-pilotensicht-{width}-{scheme}.png")
        assert pg.fremd == [] and pg.errors == []
    finally:
        browser_zu(pg)


def test_pilotensicht_wird_gemerkt_und_zurueck_zu_umkreisen(pw, app, webgl):
    pg = _page(pw, app, "f1")
    try:
        _bereit(pg, "gelaende")
        _pilot_bereit(pg)
        assert pg.evaluate("() => localStorage.getItem('mt_gs_kamera')") == "pilot"
        pg.reload()
        _bereit(pg, "gelaende")
        assert pg.input_value("#gscam") == "pilot" and pg.evaluate("() => window.GS_STAGE.getView().mode") == "pilot"
        pg.select_option("#gscam", "orbit")
        pg.reload()
        _bereit(pg, "gelaende")
        assert pg.input_value("#gscam") == "orbit" and pg.evaluate("() => window.GS_STAGE.getView().mode") == "orbit"
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_pilotensicht_bleibt_bei_kartenwechsel_und_neustart_der_ansicht(pw, app, webgl):
    """Fällt das Gelände aus und kommt per „Noch einmal versuchen“ wieder, gilt die gewählte Kamera und das gewählte Tempo."""
    pg = _page(pw, app, "f1", dem=False, init=SPEICHER_BEIDE)
    try:
        _bereit(pg, "einfach")
        assert pg.locator("#gscamw").is_hidden() and _tempo(pg)["t"] == "37"
        pg.unroute("**/tiles/dem/**")
        from tests.test_gleitschirm_3105_ui import DEM
        pg.route("**/tiles/dem/**", lambda r: r.fulfill(status=200, body=DEM, content_type="image/png"))
        pg.click("#gsretry")
        pg.wait_for_function("() => document.querySelector('#gsstage').dataset.ansicht === 'gelaende'", timeout=ms(30000))
        pg.wait_for_function("() => window.GS_STAGE.getView().mode === 'pilot'", timeout=T)
        assert pg.input_value("#gscam") == "pilot" and _tempo(pg)["speed"] == 37
        assert pg.errors == []
    finally:
        browser_zu(pg)


SPEICHER_BEIDE = SPEICHER % ("kamera", "pilot") + SPEICHER % ("tempo", "37")


@pytest.mark.parametrize("lang,name,haupt", [("en", "Pilot view", "Camera"), ("fr", "Vue du pilote", "Caméra"), ("es", "Vista del piloto", "Cámara")])
def test_uebersetzung_pilotensicht_im_gelaende(pw, app, webgl, lang, name, haupt):
    pg = _page(pw, app, "f1", width=390, lang=lang)
    try:
        _bereit(pg, "gelaende")
        assert name in pg.locator("#gscam option").all_inner_texts()
        expect(pg.locator("#gscamw span")).to_have_text(haupt)
        _pilot_bereit(pg)
        txt = pg.inner_text("#gshint")
        assert "Flugrichtung" not in txt and "Blick" not in txt and "Ansicht zurücksetzen" not in txt and name in txt, txt
        assert pg.errors == []
    finally:
        browser_zu(pg)
