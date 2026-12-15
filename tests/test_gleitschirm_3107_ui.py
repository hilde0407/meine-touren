"""3.107.0 – 3D-Flug wie in Flugbuch (Browser, Chromium mit echtem WebGL; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch):
Umgebungsnetz (hasSurround), feines Fluggebiet, scharfe Bodenbilder (DET), vier Kameras (Umkreisen · Verfolger · Pilotensicht · Kino, gemerkt), Kino-Tipp, Vollbild (Fullscreen-API und
Ersatzebene, Bedienung ein/aus, Zurück/Escape), Überhöhungsknöpfe, Übersetzungen. Kacheln werden im Browser nachgestellt (wie test_gleitschirm_3105_ui.py); mit TS_SHOTS=<Ordner>
entstehen Screenshots mit zusammenhängender Landschaft (tests/kachel_attrappe.py, braucht Pillow)."""
import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet, browser_zu, ms  # noqa: E402

TL = ms(60000)        # Wartezeit für Zustände auf langsamen Rechnern (CI: 2 Worker, Software-WebGL)
LANG = 600000     # Ausblendzeit der Bedienung im Vollbild während der Tests (Haken window.AV_DAUER): blendet sich nie von selbst aus
from tests.test_gleitschirm_3105_ui import DEM, NO_WEBGL, OSM, ROOT, SAT, _png, app, pw, webgl  # noqa: F401,E402

try:
    import random
    _r = random.Random(7)
    SAT_RAUSCH = _png(256, 256, [bytes(_r.randrange(40, 200) for _ in range(256 * 3)) for _ in range(256)])     # Satellitenbild mit Zeichnung (nicht einfarbig)
except Exception:                                                                                               # pragma: no cover
    SAT_RAUSCH = SAT


def _seite(pw, app, width=1280, height=None, scheme="light", lang="de", init=None, attrappe=False, sat=None, hash_="/flug", touch=None):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": height or (900 if width > 500 else 844)}, color_scheme=scheme, device_scale_factor=1, reduced_motion="reduce",
                        service_workers="block", has_touch=(width < 500) if touch is None else touch)
    ctx.add_init_script("try { if (!sessionStorage.getItem('init')) { localStorage.clear(); sessionStorage.setItem('init', '1'); } localStorage.setItem('lang', %r); } catch (e) {}" % lang)
    ctx.add_init_script("window.AV_DAUER = %d;" % LANG)
    if init:
        ctx.add_init_script(init)
    pg = ctx.new_page()
    pg.errors, pg.tiles, pg.fremd = [], [], []
    pg.b_ = b
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))

    def alles(r):
        if r.request.url.startswith(app["url"]):
            return r.continue_()
        pg.fremd.append(r.request.url)
        r.abort()
    pg.route("**/*", alles)
    if attrappe:
        from tests import kachel_attrappe as K

    def kachel(stil, png):
        def h(r):
            u = r.request.url.replace(app["url"], "")
            pg.tiles.append(u)
            if attrappe:
                m = re.search(r"/tiles/\w+/(\d+)/(\d+)/(\d+)", u)
                return r.fulfill(status=200, body=K.png(stil, *map(int, m.groups())), content_type="image/png")
            r.fulfill(status=200, body=png, content_type="image/png")
        pg.route(f"**/tiles/{stil}/**", h)
    kachel("dem", DEM)
    kachel("osm", OSM)
    kachel("sat", sat or SAT_RAUSCH)
    pg.goto(f"{app['url']}/#/tour/f1{hash_}")
    return pg


def _bereit(pg, umgebung=False):
    pg.wait_for_selector("#gsstage", timeout=TL)
    pg.wait_for_function("() => document.querySelector('#gsstage').dataset.ansicht === 'gelaende'", timeout=ms(60000))
    if umgebung:
        pg.wait_for_function("() => window.GS_STAGE && window.GS_STAGE.hasSurround === true", timeout=ms(60000))
    quiet(pg, 800)


def _modus(pg, m):
    pg.select_option("#gscam", m)
    pg.wait_for_function("(m) => window.GS_STAGE.getView().mode === m", arg=m, timeout=TL)


def _mitte(pg):
    bb = pg.locator("#gsstage").bounding_box()
    return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] * 0.4


def _shot(pg, name):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(d) / name), timeout=ms(60000))


# ---------------------------------------------------------------- Landschaft
def test_umgebungsnetz_feines_gebiet_und_texturen(pw, app, webgl):
    pg = _seite(pw, app)
    try:
        _bereit(pg, umgebung=True)
        m = pg.evaluate("() => window.GS_STAGE.getMesh()")
        assert m["inner"] and m["outer"], m
        assert m["outer"]["zd"] < m["inner"]["zd"], m                                  # Umgebung gröber als das Fluggebiet
        assert m["outer"]["w"] > 2.5 * m["inner"]["w"] and m["outer"]["h"] > 2.5 * m["inner"]["h"], m       # Umgebung deutlich größer als das Fluggebiet
        dem = {u for u in pg.tiles if "/tiles/dem/" in u}
        assert {int(re.search(r"/dem/(\d+)/", u).group(1)) for u in dem} == {m["inner"]["zd"], m["outer"]["zd"]}
        osm = [u for u in pg.tiles if "/tiles/osm/" in u]
        z_max = max(int(re.search(r"/osm/(\d+)/", u).group(1)) for u in osm)
        assert len({u for u in osm if f"/osm/{z_max}/" in u}) >= 60, (z_max, len(osm))   # deutlich mehr Kacheln als die frühere Obergrenze von 64 insgesamt
        assert pg.fremd == [] and pg.errors == []
    finally:
        browser_zu(pg)


def test_bodenbild_wird_nachgeladen_bei_zoom_und_im_kino(pw, app, webgl):
    pg = _seite(pw, app)
    try:
        _bereit(pg)
        assert pg.evaluate("() => window.GS_STAGE.getDet().every(d => !d.on)")
        pg.evaluate("() => window.GS_STAGE.zoomBy(5)")                                 # Zoom > 2,5: scharfes Bodenbild folgt dem Piloten
        pg.wait_for_function("() => window.GS_STAGE.getDet()[0].on === true", timeout=ms(60000))
        d = pg.evaluate("() => window.GS_STAGE.getDet()[0]")
        assert d["z"] == 17 and d["st"] == "map" and "map17/" in d["key"], d
        assert any(re.search(r"/tiles/osm/17/\d+/\d+", u) for u in pg.tiles)
        # Kino braucht es immer
        pg.evaluate("() => { window.GS_STAGE.zoomBy(0.1); }")
        _modus(pg, "cine")
        pg.wait_for_function("() => window.GS_STAGE.getDet()[0].on === true", timeout=ms(60000))
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_satellit_ohne_bilddaten_behaelt_gebietsbild(pw, app, webgl):
    pg = _seite(pw, app, sat=SAT, init="localStorage.setItem('mt_gs_stil', 'sat'); localStorage.setItem('mt_gs_kamera', 'cine');")      # einfarbige Kacheln = „Keine Bilddaten“
    try:
        _bereit(pg)
        pg.wait_for_function("() => window.GS_STAGE.getDet()[0].bad !== ''", timeout=ms(60000))
        d = pg.evaluate("() => window.GS_STAGE.getDet()")
        assert d[0]["on"] is False and "sat17/" in d[0]["bad"], d
        assert any("/tiles/sat/17/" in u for u in pg.tiles) and pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Kamera
def test_vier_kameras_reihenfolge_gemerkt_und_hoeher_tiefer(pw, app, webgl):
    pg = _seite(pw, app)
    try:
        _bereit(pg)
        assert pg.locator("#gscam option").all_inner_texts() == ["Umkreisen", "Verfolger", "Pilotensicht", "Kino"]
        assert pg.input_value("#gscam") == "orbit"
        e0 = pg.evaluate("() => window.GS_STAGE.getExag()")
        pg.click("#gsexup")
        assert pg.evaluate("() => window.GS_STAGE.getExag()") > e0
        pg.click("#gsexdn"); pg.click("#gsexdn")
        assert pg.evaluate("() => window.GS_STAGE.getExag()") < e0 or e0 <= 1.2
        for m in ("chase", "pilot", "cine", "orbit"):
            _modus(pg, m)
            expect(pg.locator("#gsstage")).to_have_attribute("data-kamera", m, timeout=TL)
            assert pg.evaluate("() => localStorage.getItem('mt_gs_kamera')") == m
            assert pg.locator("#gsexup").is_disabled() == (m != "orbit")                # höher/tiefer nur beim Umkreisen
        _modus(pg, "cine")
        pg.reload()                                                                     # Wahl wird gemerkt
        _bereit(pg)
        assert pg.input_value("#gscam") == "cine" and pg.evaluate("() => window.GS_STAGE.getView().mode") == "cine"
        expect(pg.locator("#gshint")).to_contain_text("Kino", timeout=TL)
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_kino_tipp_wechselt_die_einstellung(pw, app, webgl):
    pg = _seite(pw, app, init="localStorage.setItem('mt_gs_kamera', 'cine');")
    try:
        _bereit(pg)
        pg.wait_for_function("() => window.GS_STAGE.getShot() === 'chase'", timeout=TL)
        folge = ["side", "orbit", "front", "high", "chase"]
        x, y = _mitte(pg)
        for s in folge:
            pg.mouse.click(x, y)
            pg.wait_for_function("(s) => window.GS_STAGE.getShot() === s", arg=s, timeout=TL)
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_kino_wechselt_nach_9_sekunden_der_kino_uhr(pw, app, webgl):
    """Die Kino-Uhr zählt je Bild höchstens 120 ms (kein Sprung bei langsamer Darstellung); die Uhr wird deshalb über den Test-Haken kinoVor vorgestellt."""
    pg = _seite(pw, app, init="localStorage.setItem('mt_gs_kamera', 'cine');")
    try:
        _bereit(pg)
        pg.wait_for_function("() => window.GS_STAGE.getShot() === 'chase'", timeout=TL)
        pg.click("#gsspd-15"); pg.click("#gsplay")                                        # auch in der Wiedergabe
        pg.evaluate("() => window.GS_STAGE.kinoVor(8000)")
        pg.wait_for_function("() => window.GS_STAGE.getShot() === 'chase'", timeout=TL)    # noch keine 9 s (die Wiedergabe zählt etwas dazu)
        pg.evaluate("() => window.GS_STAGE.kinoVor(9000)")
        pg.wait_for_function("() => window.GS_STAGE.getShot() !== 'chase'", timeout=TL)
        assert pg.evaluate("() => window.GS_STAGE.getShot()") in ("side", "orbit")
    finally:
        browser_zu(pg)


def test_bisherige_kameras_funktionieren_weiter(pw, app, webgl):
    pg = _seite(pw, app)
    try:
        _bereit(pg)
        for m in ("chase", "pilot"):
            _modus(pg, m)
            pg.locator("#gsseek").fill("400")
            pg.wait_for_function("() => document.querySelector('#gshz').textContent !== '0:00'", timeout=TL)
            if m == "pilot":
                assert pg.evaluate("() => window.GS_STAGE.getPilot() && window.GS_STAGE.getPilot().alt > 0")
        pg.evaluate("() => window.GS_STAGE.setMode('pilot')")
        pg.locator("#gsov").hover()
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Vollbild
def _aus(pg, kurz=1500):
    """Bedienung im Vollbild ausblenden lassen: Ausblendzeit per Test-Haken kurz (oder, mit kurz=None, die echte Vorgabe von 4 s), neu starten, warten, danach wieder „nie von selbst“."""
    pg.evaluate("(k) => { if (k) window.AV_DAUER = k; else delete window.AV_DAUER; }", kurz)
    pg.dispatch_event("#gsspd-60", "pointerdown")                                    # Bedienung angefasst: Ausblendzeit startet neu
    pg.wait_for_function("() => document.querySelector('#gsctl').classList.contains('off')", timeout=TL)
    pg.evaluate("(l) => { window.AV_DAUER = l; }", LANG)


def _voll_an(pg):
    pg.click("#gsfs")
    pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild !== ''", timeout=TL)


@pytest.mark.kern
@pytest.mark.parametrize("width", [1280, 390])
def test_vollbild_api_betreten_und_verlassen(pw, app, webgl, width):
    pg = _seite(pw, app, width=width)
    try:
        _bereit(pg)
        n0 = pg.evaluate("() => history.length")
        _voll_an(pg)
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === 'api' || !document.fullscreenEnabled", timeout=TL)
        if pg.evaluate("() => document.fullscreenEnabled"):
            assert pg.evaluate("() => document.fullscreenElement && document.fullscreenElement.id") == "gs3d"      # echtes Vollbild (Fullscreen-API)
        expect(pg.locator("#gsfs")).to_have_attribute("aria-label", "Vollbild beenden", timeout=TL)
        assert pg.evaluate("() => history.length") == n0 + 1                                                    # Verlaufseintrag für „Zurück“
        vp = pg.viewport_size
        bk = pg.locator("#gs3d").bounding_box()
        assert abs(bk["width"] - vp["width"]) <= 2 and abs(bk["height"] - vp["height"]) <= 2, (bk, vp)
        pg.wait_for_function("(w) => Math.abs(document.querySelector('#gsgl').width - w) <= 2", arg=vp["width"], timeout=TL)   # Zeichenfläche neu berechnet
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === ''", timeout=TL)
        pg.wait_for_function("() => !document.fullscreenElement", timeout=TL)
        assert "gsfull" not in pg.get_attribute("#gs3d", "class")
        expect(pg.locator("#gsfs")).to_have_attribute("aria-label", "Vollbild", timeout=TL)
        assert pg.url.endswith("#/tour/f1/flug") and pg.errors == []
    finally:
        browser_zu(pg)


NO_FS_API = "delete Element.prototype.requestFullscreen; delete Element.prototype.webkitRequestFullscreen; "


def test_vollbild_ersatzebene_ohne_api_zurueck_und_escape(pw, app, webgl):
    pg = _seite(pw, app, width=390, init=NO_FS_API, hash_="")                        # wie iPhone-Safari: keine Fullscreen-API
    try:
        pg.click("#gsego")
        _bereit(pg)
        _voll_an(pg)
        assert pg.get_attribute("#gs3d", "data-vollbild") == "ersatz"
        css = pg.evaluate("() => { const s = getComputedStyle(document.querySelector('#gs3d')); return [s.position, s.top, s.left]; }")
        assert css == ["fixed", "0px", "0px"], css
        vp = pg.viewport_size
        bb = pg.locator("#gsstage").bounding_box()
        assert abs(bb["width"] - vp["width"]) <= 2 and abs(bb["height"] - vp["height"]) <= 2, bb
        # Zurück (Handy-Taste) verlässt zuerst das Vollbild, nicht die Seite
        pg.go_back()
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === ''", timeout=TL)
        assert pg.url.endswith("#/tour/f1/flug") and pg.locator("#gsstage").count() == 1
        # Escape
        _voll_an(pg)
        pg.keyboard.press("Escape")
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === ''", timeout=TL)
        assert pg.url.endswith("#/tour/f1/flug")
        # Knopf nimmt den Verlaufseintrag zurück: ein späteres „Zurück“ führt zur Tourseite
        _voll_an(pg)
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === ''", timeout=TL)
        pg.go_back()
        pg.wait_for_selector("#gsein", timeout=TL)
        assert pg.errors == []
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("init", ["", NO_FS_API])
def test_vollbild_bedienung_ueber_dem_bild_ein_aus_und_bedienbar(pw, app, webgl, init):
    pg = _seite(pw, app, width=390, init=init or None)
    try:
        _bereit(pg)
        _voll_an(pg)
        ctl = lambda: pg.evaluate("() => document.querySelector('#gsctl').classList.contains('off')")
        pos = pg.evaluate("() => getComputedStyle(document.querySelector('#gsctl')).position")
        assert pos == "absolute" and ctl() is False                                       # liegt über dem Bild
        bb, st = pg.locator("#gsctl").bounding_box(), pg.locator("#gsstage").bounding_box()
        assert bb["y"] + bb["height"] <= st["y"] + st["height"] + 1 and bb["y"] > st["y"] + 40
        # bedienbar: Tempo, Kamera, Wiedergabe, Zeitleiste
        pg.click("#gsspd-240"); assert pg.evaluate("() => localStorage.getItem('mt_gs_tempo')") == "240"
        pg.select_option("#gscam", "chase"); assert pg.evaluate("() => window.GS_STAGE.getView().mode") == "chase"
        pg.click("#gsplay"); expect(pg.locator("#gsplay")).to_have_attribute("aria-label", "Pause", timeout=TL); pg.click("#gsplay")
        pg.locator("#gsseek").fill("600")
        pg.wait_for_function("() => +document.querySelector('#gsstage').dataset.t > 0 && document.querySelector('#gshz').textContent !== '0:00'", timeout=TL)
        for sel in ("#gsplay", "#gsfs", "#gszoomin", "#gsspd-60", "#gsseek"):
            b2 = pg.locator(sel).bounding_box()
            assert b2["width"] >= 44 and b2["height"] >= 44, (sel, b2)
        # nach einigen Sekunden aus
        _aus(pg)
        pg.wait_for_function("() => getComputedStyle(document.querySelector('#gsctl')).visibility === 'hidden'", timeout=TL)
        assert pg.evaluate("() => document.querySelector('#gstools').classList.contains('off')")
        # Tipp aufs Bild: ein
        x, y = _mitte(pg)
        pg.mouse.click(x, y)
        pg.wait_for_function("() => !document.querySelector('#gsctl').classList.contains('off')", timeout=TL)
        # Tipp aufs Bild: aus
        pg.mouse.click(x, y)
        pg.wait_for_function("() => document.querySelector('#gsctl').classList.contains('off')", timeout=TL)
        # Ziehen ist kein Tipp
        pg.mouse.click(x, y)
        pg.wait_for_function("() => !document.querySelector('#gsctl').classList.contains('off')", timeout=TL)
        pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 60, y + 30, steps=4); pg.mouse.up()
        assert ctl() is False
        # außerhalb des Vollbilds bleibt die Bedienung immer sichtbar
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === ''", timeout=TL)
        assert ctl() is False and pg.evaluate("() => getComputedStyle(document.querySelector('#gsctl')).visibility") == "visible"
        x, y = _mitte(pg)
        pg.mouse.click(x, y)
        assert ctl() is False                                                               # Tipp aufs Bild blendet außerhalb des Vollbilds nichts aus
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_vollbild_kino_tipp_wechselt_einstellung_und_zeigt_nur_bedienung(pw, app, webgl):
    pg = _seite(pw, app, width=390, init="localStorage.setItem('mt_gs_kamera', 'cine');")
    try:
        _bereit(pg)
        _voll_an(pg)
        _aus(pg, None)                                                                   # hier die echte Vorgabe (4 s)
        s0 = pg.evaluate("() => window.GS_STAGE.getShot()")
        x, y = _mitte(pg)
        pg.mouse.click(x, y)
        pg.wait_for_function("(s) => window.GS_STAGE.getShot() !== s", arg=s0, timeout=TL)
        assert pg.evaluate("() => document.querySelector('#gsctl').classList.contains('off')") is False     # im Kino: Tipp blendet nur ein
        pg.mouse.click(x, y)
        assert pg.evaluate("() => document.querySelector('#gsctl').classList.contains('off')") is False
    finally:
        browser_zu(pg)


def test_vollbild_drehen_berechnet_zeichenflaeche_neu(pw, app, webgl):
    pg = _seite(pw, app, width=390, init=NO_FS_API)
    try:
        _bereit(pg)
        _voll_an(pg)
        pg.set_viewport_size({"width": 844, "height": 390})                              # Handy gedreht
        pg.wait_for_function("() => Math.abs(document.querySelector('#gsgl').width - 844) <= 2 && Math.abs(document.querySelector('#gsgl').height - 390) <= 2", timeout=TL)
        # Querformat: Bedienung nimmt nicht das ganze Bild ein
        h = pg.locator("#gsctl").bounding_box()["height"]
        assert h <= 390 * 0.62 + 1, h
        pg.click("#gsfs")
        pg.set_viewport_size({"width": 390, "height": 844})
        pg.wait_for_function("() => document.querySelector('#gsgl').getBoundingClientRect().width < 400", timeout=TL)
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_seite_verlassen_beendet_vollbild(pw, app, webgl):
    pg = _seite(pw, app, width=390, init=NO_FS_API)
    try:
        _bereit(pg)
        _voll_an(pg)
        pg.evaluate("() => { location.hash = '#/tour/f1'; }")
        pg.wait_for_selector("#gsein", timeout=TL)
        assert pg.evaluate("() => document.documentElement.classList.contains('gsfs')") is False
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- einfache Ansicht ohne WebGL
def test_ohne_webgl_kein_kamera_kino_und_vollbild_geht(pw, app):
    pg = _seite(pw, app, width=390, init=NO_WEBGL + NO_FS_API)
    try:
        pg.wait_for_function("() => document.querySelector('#gsstage') && document.querySelector('#gsstage').dataset.ansicht === 'einfach'", timeout=ms(60000))
        assert pg.locator("#gscamw").is_hidden() and pg.locator("#gsexup").is_hidden() and pg.locator("#gsexdn").is_hidden()
        expect(pg.locator("#gshint")).to_contain_text("Kino", timeout=TL)
        _voll_an(pg)
        pg.click("#gsfs")
        pg.wait_for_function("() => document.querySelector('#gs3d').dataset.vollbild === ''", timeout=TL)
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- 390 px: Tippflächen, hell/dunkel, Kontrast
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_390_neue_knoepfe_44px_nichts_ragt_hinaus(pw, app, webgl, scheme):
    pg = _seite(pw, app, width=390, scheme=scheme)
    try:
        _bereit(pg)
        for sel in ("#gsexup", "#gsexdn", "#gszoomin", "#gszoomout", "#gsreset", "#gsfs"):
            bb = pg.locator(sel).bounding_box()
            assert bb["width"] >= 44 and bb["height"] >= 44, (sel, bb)
        st = pg.locator("#gsstage").bounding_box()
        tl = pg.locator("#gstools").bounding_box()
        assert tl["y"] >= st["y"] and tl["y"] + tl["height"] <= st["y"] + st["height"] + 1 and tl["x"] + tl["width"] <= st["x"] + st["width"] + 1, (tl, st)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        # Überhöhungsknöpfe sind beschriftet
        assert pg.get_attribute("#gsexup", "aria-label") == "Gelände stärker überhöhen" and pg.get_attribute("#gsexdn", "aria-label") == "Gelände weniger überhöhen"
        assert pg.errors == []
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_vollbild_kontrast_der_bedienung(pw, app, webgl, scheme):
    """Text und Beschriftungen der Bedienung im Vollbild (dunkle Fläche über dem Bild): Kontrast mindestens 4,5 : 1 (Leitfaden), Hell und Dunkel."""
    pg = _seite(pw, app, width=390, scheme=scheme, init=NO_FS_API)
    try:
        _bereit(pg)
        _voll_an(pg)
        res = pg.evaluate("""() => {
          const lum = c => { const [r, g, b] = c.match(/[\\d.]+/g).slice(0, 3).map(Number).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
          const bg = (e) => { for (; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; const m = c.match(/[\\d.]+/g); if (m && (m.length < 4 || +m[3] > 0.5)) return c; } return 'rgb(255,255,255)'; };
          const out = [];
          for (const s of ['#gsplay', '#gstime', '.gstk label', '#gsspdv', '.gsol span', '#gsspd-15', '#gsspd-60']) {
            const e = document.querySelector('#gsctl ' + s) || document.querySelector(s); if (!e) continue;
            const f = lum(getComputedStyle(e).color), g = lum(bg(e)); out.push([s, (Math.max(f, g) + 0.05) / (Math.min(f, g) + 0.05)]);
          }
          return out; }""")
        assert res, res
        for s, k in res:
            assert k >= 4.5, (s, k, res)
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Übersetzungen
NEU = ["Kino", "Gelände stärker überhöhen", "Gelände weniger überhöhen", "Tipp aufs Bild blendet die Bedienung ein und aus.",
       "Kino: Die Kamera wechselt alle paar Sekunden die Einstellung. Ein Tipp aufs Bild wechselt sofort.",
       "In der einfachen Ansicht gibt es nur diese Kamera: Umkreisen, Verfolger, Pilotensicht und Kino brauchen das Gelände.", "Vollbild", "Vollbild beenden"]


def test_neue_texte_in_allen_vier_sprachen():
    zeilen = {}
    for src in ("00-i18n-neu.js",):
        t = (ROOT / "app" / "static" / "js" / src).read_text(encoding="utf8")
        for r in t.split("\n"):
            c = [x.strip() for x in r.split(" || ")]
            if len(c) == 4:
                zeilen.setdefault(c[0], c)
    for k in NEU:
        assert k in zeilen, k
        c = zeilen[k]
        assert all(c) and len(set(c)) >= 3, c
    assert zeilen["Kino"][1:] == ["Cinema", "Cinéma", "Cine"]


@pytest.mark.parametrize("lang,kino,voll,hoeher", [("en", "Cinema", "Full screen", "Exaggerate the terrain more"), ("fr", "Cinéma", "Plein écran", "Accentuer davantage le relief"),
                                                  ("es", "Cine", "Pantalla completa", "Exagerar más el relieve")])
def test_oberflaeche_uebersetzt(pw, app, webgl, lang, kino, voll, hoeher):
    pg = _seite(pw, app, width=390, lang=lang)
    try:
        _bereit(pg)
        assert kino in pg.locator("#gscam option").all_inner_texts()
        assert pg.get_attribute("#gsfs", "aria-label") == voll
        assert pg.get_attribute("#gsexup", "aria-label") == hoeher
        _voll_an(pg)
        assert pg.get_attribute("#gsfs", "aria-label") != "Vollbild beenden"
        txt = pg.evaluate("() => document.getElementById('gsmsg').innerText")
        assert "Bedienung" not in txt
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Screenshots (nur mit TS_SHOTS)
@pytest.mark.skipif(not os.environ.get("TS_SHOTS"), reason="nur mit TS_SHOTS")
@pytest.mark.parametrize("width,scheme", [(390, "light"), (1280, "light"), (390, "dark")])
def test_screenshots(pw, app, webgl, width, scheme):
    pg = _seite(pw, app, width=width, scheme=scheme, attrappe=True, init="localStorage.setItem('mt_gs_stil', 'sat');")
    try:
        _bereit(pg, umgebung=True)
        pg.evaluate("() => document.querySelector('#gsstage').scrollIntoView()")
        pg.locator("#gsseek").fill("420")
        pg.wait_for_timeout(2500)
        _shot(pg, f"umkreisen-{width}-{scheme}.png")
        pg.evaluate("() => window.GS_STAGE.zoomBy(4)")
        pg.wait_for_timeout(4000)
        _shot(pg, f"nah-{width}-{scheme}.png")
        pg.evaluate("() => window.GS_STAGE.resetView()")
        _modus(pg, "cine")
        pg.wait_for_timeout(5000)
        _shot(pg, f"kino-{width}-{scheme}.png")
        _modus(pg, "pilot")
        pg.wait_for_timeout(4000)
        _shot(pg, f"pilot-{width}-{scheme}.png")
        _modus(pg, "chase")
        pg.wait_for_timeout(3000)
        _shot(pg, f"verfolger-{width}-{scheme}.png")
        _modus(pg, "orbit")
        pg.click("#gsfs")
        pg.wait_for_timeout(2500)
        _shot(pg, f"vollbild-{width}-{scheme}.png")
        pg.wait_for_timeout(5000)
        _shot(pg, f"vollbild-aus-{width}-{scheme}.png")
    finally:
        browser_zu(pg)


@pytest.mark.skipif(not os.environ.get("TS_SHOTS"), reason="nur mit TS_SHOTS")
def test_screenshots_querformat_vollbild(pw, app, webgl):
    pg = _seite(pw, app, width=844, height=390, attrappe=True, init="localStorage.setItem('mt_gs_stil', 'sat');", touch=True)
    try:
        _bereit(pg, umgebung=True)
        _voll_an(pg)
        pg.wait_for_timeout(3000)
        _shot(pg, "vollbild-querformat-844x390.png")
        _aus(pg)
        pg.wait_for_timeout(600)
        _shot(pg, "vollbild-querformat-aus-844x390.png")
    finally:
        browser_zu(pg)
