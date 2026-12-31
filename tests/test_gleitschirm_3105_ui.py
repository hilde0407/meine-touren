"""3.105.0 – Gleitschirm: Flug-Ansicht (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Seiten: Tourseite (#/tour/<id>) mit der Karte „Flug“ nur bei Sportart Gleitschirm, Unterseite #/tour/<id>/flug mit Flugdaten, Höhenprofil, Thermiken, Wertung und 3D-Flug.
Alle Daten sind konstruiert (tests/flug_fixture.py, 1 Hz, zwei Thermiken, Wind 3 m/s). Kacheln werden im Browser nachgestellt (page.route auf /tiles/dem|osm|sat/…, erzeugte PNG);
nie ein Fremdserver (alles außerhalb des Testservers wird abgebrochen). Der Geländeweg läuft mit echtem WebGL (Chromium headless, SwiftShader); steht WebGL nicht zur Verfügung,
werden nur diese Tests übersprungen (der Rückfall ohne WebGL wird immer geprüft, durch einen Eingriff in getContext).
Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt."""
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.request
import zlib
from pathlib import Path

import pytest
from playwright.sync_api import expect
from tests.helpers_ui import T, quiet, browser_zu, ms  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, time; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes, tracks
from tests import flug_fixture as F
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
now = int(time.time()) - 5 * 86400
sp = F.spur()
def tour(tid, name, sport, pts=None, gpx=None):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,4600,520,388,236,47.0,11.0,'t','komoot')", (tid, name, sport, now, now + 520))
    if gpx: tracks.gpx_file(tid).write_text(gpx, encoding="utf-8")
    routes.store(tid, pts or [(la, lo, h, s * 1000) for s, la, lo, h in sp[::4]])
tour("f1", "Testflug Hochries", "paraglide", pts=[(la, lo, h, s * 1000) for s, la, lo, h in sp], gpx=F.gpx())
tour("f2", "Flug ohne Zeit", "paraglide", pts=[(la, lo, h, None) for s, la, lo, h in sp[::4]], gpx=F.gpx(zeit=False))
tour("f3", "Flug ohne Höhe", "paraglide", pts=[(la, lo, None, s * 1000) for s, la, lo, h in sp[::4]], gpx=F.gpx(hoehe=False))
tour("h1", "Wanderung Testberg", "hike")
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


def _wait(url):
    for _ in range(150):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            return
        except Exception:
            time.sleep(0.2)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("gs3105")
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


@pytest.fixture(scope="module")
def pw():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        yield p


# ---- erzeugte Kacheln (PNG ohne Bibliothek) ----
def _png(w, h, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


def _dem_png():
    """Terrarium: Höhe = R*256 + G + B/256 − 32768; sanfte Hänge zwischen 1200 und 2100 m."""
    import math
    rows = []
    for y in range(256):
        r = bytearray()
        for x in range(256):
            e = 1650 + 450 * math.sin(x / 41.0) * math.cos(y / 53.0) + 32768
            r += bytes((int(e) // 256, int(e) % 256, int((e - int(e)) * 256)))
        rows.append(bytes(r))
    return _png(256, 256, rows)


def _farbe_png(rgb):
    return _png(256, 256, [bytes(rgb) * 256] * 256)


DEM, OSM, SAT = _dem_png(), _farbe_png((120, 170, 90)), _farbe_png((60, 90, 70))


def _page(pw, app, tour="f1", hash_=None, width=1280, scheme="light", lang="de", init=None, dem=True, osm=True, sat=True, fn_webgl=True):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 900 if width > 500 else 844}, color_scheme=scheme, device_scale_factor=1, reduced_motion="reduce", service_workers="block", has_touch=width < 500)
    ctx.add_init_script("try { if (!sessionStorage.getItem('init')) { localStorage.clear(); sessionStorage.setItem('init', '1'); } localStorage.setItem('lang', %r); } catch (e) {}" % lang)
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

    def kachel(stil, png, ok):
        def h(r):
            pg.tiles.append(r.request.url.replace(app["url"], ""))
            if ok:
                r.fulfill(status=200, body=png, content_type="image/png")
            else:
                r.fulfill(status=502, body="kaputt", content_type="text/plain")
        pg.route(f"**/tiles/{stil}/**", h)
    kachel("dem", DEM, dem)
    kachel("osm", OSM, osm)
    kachel("sat", SAT, sat)
    pg.goto(f"{app['url']}/#/tour/{tour}" + (hash_ if hash_ is not None else "/flug"))
    return pg


def _bereit(pg, ansicht=None):
    pg.wait_for_selector("#gsstage, #gskeine", timeout=T)
    if ansicht:
        pg.wait_for_function("(a) => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === a; }", arg=ansicht, timeout=ms(30000))
    quiet(pg, 1500)


def _shot(pg, name):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.screenshot(path=str(Path(d) / name), full_page=True, timeout=ms(60000))


def _webgl(pw):
    b = pw.chromium.launch()
    try:
        pg = b.new_page()
        return bool(pg.evaluate("() => { const c = document.createElement('canvas'); return !!(c.getContext('webgl') || c.getContext('experimental-webgl')); }"))
    finally:
        b.close()


@pytest.fixture(scope="module")
def webgl(pw):
    if not _webgl(pw):
        pytest.skip("kein WebGL in diesem Chromium")


NO_WEBGL = "(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (/webgl/.test(t)) return null; return g.call(this, t, ...a); }; })();"


# ---------------------------------------------------------------- Einstieg auf der Tourseite
@pytest.mark.kern
def test_karte_nur_bei_gleitschirm(pw, app):
    pg = _page(pw, app, "f1", "")
    try:
        pg.wait_for_selector("#gsein", timeout=T)
        expect(pg.locator("#gsego")).to_have_attribute("href", "#/tour/f1/flug")
        expect(pg.locator("#gsego")).to_have_text("Flug ansehen ›")
        h = pg.locator("#gsein").bounding_box()["height"]
        assert pg.locator("#gsego").bounding_box()["height"] >= 44 and h < 200
        pg.goto(app["url"] + "/#/tour/h1")
        pg.wait_for_selector("#tls-photos", timeout=T)
        quiet(pg, 800)
        assert pg.locator("#gsein").count() == 0
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_knopf_oeffnet_flug_und_zurueck(pw, app):
    pg = _page(pw, app, "f1", "")
    try:
        pg.click("#gsego")
        _bereit(pg)
        assert pg.url.endswith("#/tour/f1/flug")
        pg.click("#gsback")
        pg.wait_for_selector("#gsein", timeout=T)
        assert pg.url.endswith("#/tour/f1")
    finally:
        browser_zu(pg)


def test_andere_sportart_hat_keinen_flug(pw, app):
    pg = _page(pw, app, "h1")
    try:
        _bereit(pg)
        expect(pg.locator("#gskeine h2")).to_have_text("Kein Gleitschirmflug")
        assert pg.locator("#gsstage").count() == 0
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("tour,grund", [("f2", "keine Zeitangaben"), ("f3", "keine Höhenangaben")])
def test_ohne_zeit_oder_hoehe_keine_flugdaten(pw, app, tour, grund):
    pg = _page(pw, app, tour)
    try:
        _bereit(pg)
        expect(pg.locator("#gskeine h2")).to_have_text("Keine Flugdaten")
        expect(pg.locator("#gskeine p").first).to_contain_text(grund)
        assert pg.locator("#gsstage").count() == 0 and pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Daten
def test_flugdaten_thermiken_profil_und_wertung(pw, app):
    pg = _page(pw, app, "f1")
    try:
        _bereit(pg)
        labels = pg.locator("#gsfigs .l").all_inner_texts()
        assert labels == ["Flugdauer", "Höchster Punkt", "Aufstieg", "Strecke", "Max. Steigen", "Thermiken"], labels
        assert pg.locator("#gsthl .gsth").count() == 2
        assert pg.locator("#gsps path.gsl").count() >= 3 and pg.locator("#gsps rect.gsthr").count() == 2        # Steigen, Gleiten, Sinken; zwei Thermiken
        d = pg.locator("#gsdaten").inner_text()
        for w in ("Start", "Landung", "Flugdauer", "Gleitzahl", "Luftlinie", "Steigen in Thermiken", "Originaldatei"):
            assert w in d, (w, d)
        assert "Schätzung" in pg.locator("#gsbody").inner_text()
        pg.locator("#tls-gswert > summary").click()
        pg.wait_for_selector("#gswt", timeout=T)
        assert pg.locator("#gswt tbody tr").count() >= 1 and pg.locator("#gswind").count() == 1
        assert "Schätzung" in pg.locator("#tls-gswert").inner_text() and "keine offizielle Wertung" in pg.locator("#tls-gswert").inner_text()
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- 3D-Flug: Gelände (echtes WebGL)
@pytest.mark.parametrize("width,scheme", [(1280, "light"), (390, "dark")])
def test_gelaende_abspielen_regler_thermik_stil_vollbild(pw, app, webgl, width, scheme):
    pg = _page(pw, app, "f1", width=width, scheme=scheme)
    try:
        _bereit(pg, "gelaende")
        assert pg.fremd == [], pg.fremd
        assert any("/tiles/dem/" in u for u in pg.tiles) and any("/tiles/osm/" in u for u in pg.tiles)
        assert not any("/tiles/sat/" in u for u in pg.tiles)
        assert pg.locator("#gsmsg").is_hidden()
        expect(pg.locator("#gsattr")).to_contain_text("OpenStreetMap")
        t0 = int(pg.get_attribute("#gsstage", "data-t"))
        # Zeitregler
        pg.locator("#gsseek").fill("500")
        pg.wait_for_function("(t) => +document.querySelector('#gsstage').dataset.t > t + 60000", arg=t0, timeout=T)
        t1 = int(pg.get_attribute("#gsstage", "data-t"))
        # Abspielen: Zeit läuft, Pause hält an
        pg.locator("#gsseek").fill("0")
        pg.wait_for_function("(t) => +document.querySelector('#gsstage').dataset.t < t", arg=t1, timeout=T)
        t1 = int(pg.get_attribute("#gsstage", "data-t"))
        pg.click("#gsspd-15")
        expect(pg.locator("#gsplay")).to_have_attribute("aria-label", "Abspielen")
        pg.click("#gsplay")
        expect(pg.locator("#gsplay")).to_have_attribute("aria-label", "Pause")
        pg.wait_for_function("(t) => +document.querySelector('#gsstage').dataset.t > t + 3000", arg=t1, timeout=T)
        h_spiel = pg.inner_text("#gsha")
        pg.click("#gsplay")
        expect(pg.locator("#gsplay")).to_have_attribute("aria-label", "Abspielen")
        t2 = int(pg.get_attribute("#gsstage", "data-t"))
        quiet(pg, 600)
        assert int(pg.get_attribute("#gsstage", "data-t")) == t2                                          # Pause hält die Zeit an
        assert t2 > t1 and h_spiel
        # Thermik springt zum Zeitpunkt
        ziel = int(pg.locator("#gsthl .gsth").nth(1).get_attribute("data-t"))
        pg.locator("#gsthl .gsth").nth(1).click()
        pg.wait_for_function("(t) => Math.abs(+document.querySelector('#gsstage').dataset.t - t) < 1500", arg=ziel, timeout=T)
        # Zeiger im Profil folgt
        assert float(pg.get_attribute("#gscur", "x1")) > 0
        # Zoom, Zurücksetzen, Kamera
        pg.click("#gszoomin"); pg.click("#gszoomout"); pg.click("#gsreset")
        pg.select_option("#gscam", "chase"); pg.select_option("#gscam", "orbit")
        # Karte -> Satellit: Satellitenkacheln über den eigenen Server
        pg.select_option("#gsstyle", "sat")
        pg.wait_for_function("() => (window.GS_STAGE && window.GS_STAGE.getStyle && window.GS_STAGE.getStyle()) === 'sat'", timeout=T)
        assert any("/tiles/sat/" in u for u in pg.tiles)
        pg.select_option("#gsstyle", "map")
        # Vollbild
        pg.click("#gsfs")
        expect(pg.locator("#gs3d")).to_have_class("gs3d gsfull")
        vp = pg.viewport_size
        bk = pg.locator("#gs3d").bounding_box()
        assert abs(bk["width"] - vp["width"]) <= 2 and abs(bk["height"] - vp["height"]) <= 2, (bk, vp)
        bb = pg.locator("#gsstage").bounding_box()
        assert bb["width"] >= vp["width"] - 20 and bb["height"] >= vp["height"] * 0.5, (bb, vp)
        _shot(pg, f"flug-vollbild-{width}-{scheme}.png")
        if pg.evaluate("() => document.querySelector('#gsctl').classList.contains('off')"):        # 3.107.0: die Bedienung blendet sich im Vollbild nach einigen Sekunden aus; ein Tipp aufs Bild holt sie zurück
            bb2 = pg.locator("#gsstage").bounding_box()
            pg.mouse.click(bb2["x"] + bb2["width"] / 2, bb2["y"] + bb2["height"] / 2)
        pg.click("#gsfs")
        expect(pg.locator("#gs3d")).not_to_have_class("gs3d gsfull")
        _shot(pg, f"flug-gelaende-{width}-{scheme}.png")
        assert pg.fremd == [] and pg.errors == []
    finally:
        browser_zu(pg)


def test_gelaende_zeichnet_pixel(pw, app, webgl):
    """Das Gelände ist wirklich gezeichnet (nicht nur angekündigt): die Leinwand enthält verschiedene Farben."""
    pg = _page(pw, app, "f1", width=1280)
    try:
        _bereit(pg, "gelaende")
        n = pg.evaluate("""() => { const c = document.getElementById('gsgl'); const t = document.createElement('canvas'); t.width = 64; t.height = 48;
          const x = t.getContext('2d'); x.drawImage(c, 0, 0, 64, 48); const d = x.getImageData(0, 0, 64, 48).data; const s = new Set();
          for (let i = 0; i < d.length; i += 4) s.add((d[i] >> 4) + ',' + (d[i + 1] >> 4) + ',' + (d[i + 2] >> 4)); return s.size; }""")
        assert n >= 4, n
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Rückfälle
@pytest.mark.kern
def test_ohne_webgl_einfache_ansicht(pw, app):
    pg = _page(pw, app, "f1", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        expect(pg.locator("#gsmsg")).to_contain_text("kein WebGL")
        assert pg.locator("#gsretry").count() == 0 and pg.locator("#gsgl").is_hidden()
        assert not any("/tiles/" in u for u in pg.tiles)
        # trotzdem bedienbar: Regler, Abspielen, Thermik-Sprung
        pg.locator("#gsseek").fill("400")
        pg.wait_for_function("() => +document.querySelector('#gsstage').dataset.t > 0 && document.querySelector('#gshz').textContent !== '0:00'", timeout=T)
        t = int(pg.get_attribute("#gsstage", "data-t"))
        pg.click("#gsspd-240")
        pg.click("#gsplay")
        pg.wait_for_function("(t) => +document.querySelector('#gsstage').dataset.t > t", arg=t, timeout=T)
        pg.click("#gsplay")
        pg.locator("#gsthl .gsth").first.click()
        pg.wait_for_function("(t) => Math.abs(+document.querySelector('#gsstage').dataset.t - t) < 1500", arg=int(pg.locator("#gsthl .gsth").first.get_attribute("data-t")), timeout=T)
        _shot(pg, "flug-einfach-1280-light.png")
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_hoehenkacheln_nicht_erreichbar_fallback_und_nochmal(pw, app, webgl):
    pg = _page(pw, app, "f1", dem=False)
    try:
        _bereit(pg, "einfach")
        expect(pg.locator("#gsmsg")).to_contain_text("Höhendaten sind nicht erreichbar")
        assert pg.locator("#gsretry").count() == 1
        # wieder erreichbar: „Noch einmal versuchen“ holt das Gelände
        pg.unroute("**/tiles/dem/**")
        pg.route("**/tiles/dem/**", lambda r: r.fulfill(status=200, body=DEM, content_type="image/png"))
        pg.click("#gsretry")
        pg.wait_for_function("() => document.querySelector('#gsstage').dataset.ansicht === 'gelaende'", timeout=ms(30000))
        assert pg.locator("#gsmsg").is_hidden()
    finally:
        browser_zu(pg)


def test_kartenbild_nicht_erreichbar_gelaende_ohne_karte(pw, app, webgl):
    pg = _page(pw, app, "f1", osm=False)
    try:
        _bereit(pg, "gelaende")
        expect(pg.locator("#gsmsg")).to_contain_text("Kartenbild ist nicht erreichbar")
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Handy
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_390_layout_und_tippflaechen(pw, app, scheme):
    pg = _page(pw, app, "f1", width=390, scheme=scheme, init=NO_WEBGL)         # einfache Ansicht: deterministisch, ohne GPU
    try:
        _bereit(pg, "einfach")
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"), pg.evaluate("() => document.documentElement.scrollWidth")
        # nichts ragt über den Rand
        ueber = pg.evaluate("""() => [...document.querySelectorAll('#gsbody *')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1) && !e.closest('svg') && !e.closest('.sr-only'); }).map(e => e.tagName + '.' + e.className).slice(0, 8)""")
        assert ueber == [], ueber
        for sel in ("#gsplay", "#gszoomin", "#gszoomout", "#gsreset", "#gsfs", "#gsego"):
            if pg.locator(sel).count():
                bb = pg.locator(sel).bounding_box()
                assert bb["width"] >= 44 and bb["height"] >= 44, (sel, bb)
        for sel in ("#gsspd", "#gsspd-15", "#gsthl .gsth", "#gsseek"):
            bb = pg.locator(sel).first.bounding_box()
            assert bb["height"] >= 44, (sel, bb)
        # Profil lässt sich antippen: setzt die Zeit
        pg.locator("#gsprof").scroll_into_view_if_needed()
        bb = pg.locator("#gsprof").bounding_box()
        pg.mouse.click(bb["x"] + bb["width"] * 0.8, bb["y"] + bb["height"] / 2)
        pg.wait_for_function("() => document.querySelector('#gsseek').value > 600", timeout=T)
        _shot(pg, f"flug-390-{scheme}.png")
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_390_tourseite_karte(pw, app):
    pg = _page(pw, app, "f1", "", width=390)
    try:
        pg.wait_for_selector("#gsein", timeout=T)
        quiet(pg, 800)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        _shot(pg, "tour-390-light.png")
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- Sprachen
@pytest.mark.parametrize("lang,erwartet,verboten", [
    ("en", ["Flight time", "Thermals"], ["Flugdauer", "Thermik", "Höhe", "Strecke", "Gelände", "Zeitregler", "Wertung"]),
    ("fr", ["Durée du vol", "Thermiques"], ["Flugdauer", "Thermik", "Höhe", "Strecke", "Gelände", "Zeitregler", "Wertung"]),
    ("es", ["Duración del vuelo", "Térmicas"], ["Flugdauer", "Thermik", "Höhe", "Strecke", "Gelände", "Zeitregler", "Wertung"]),
])
def test_uebersetzung(pw, app, lang, erwartet, verboten):
    pg = _page(pw, app, "f1", width=390, lang=lang, init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        pg.locator("#tls-gswert > summary").click()
        quiet(pg, 600)
        txt = pg.evaluate("() => { const c = document.getElementById('main').cloneNode(true); c.querySelectorAll('[translate=no]').forEach(x => x.remove()); return c.innerText; }")
        for w in erwartet:
            assert w in txt, (lang, w, txt[:600])
        for w in verboten:
            assert w not in txt, (lang, w, txt[:600])
        labels = pg.evaluate("() => [...document.querySelectorAll('#gsbody [aria-label], #gsbody [title]')].map(e => (e.getAttribute('aria-label') || '') + '|' + (e.title || '')).join(' ')")
        for w in ("Abspielen", "Vergrößern", "Verkleinern", "Vollbild", "Zeitregler", "springen"):
            assert w not in labels, (lang, w, labels)
        assert pg.errors == []
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("meereshoehe", [1750, 100])
def test_hoehenabgleich_mit_dem_gelaende(pw, app, webgl, monkeypatch, meereshoehe):
    """3.137.0: liegt das Gelände am Start 50 m unter der GPS-Höhe (1800 m), wird abgeglichen; bei unglaubwürdig großem Abstand nicht."""
    wert = meereshoehe + 32768
    monkeypatch.setitem(globals(), "DEM", _farbe_png((wert // 256, wert % 256, 0)))
    pg = _page(pw, app, "f1")
    try:
        _bereit(pg, "gelaende")
        if meereshoehe == 1750:
            expect(pg.locator("#gsabgl")).to_contain_text("(−")
        else:
            assert pg.locator("#gsabgl").count() == 0
        assert pg.errors == []
    finally:
        pg.close()
