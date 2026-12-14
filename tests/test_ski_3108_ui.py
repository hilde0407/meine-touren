"""3.108.0 – Ski Alpin: Ski-Ansicht (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Seiten: Tourseite (#/tour/<id>) mit der Karte „Ski“ nur bei Sportart Ski alpin (auch in einer Liste), Unterseite #/tour/<id>/ski mit Kennzahlen, Karte (Farbe nach Gefälle, Geschwindigkeit, Abfahrt),
Liste der Abfahrten, 3D-Abfahrten (Bühne der Flug-Seite mit Skifahrer-Figur), Höhenprofil, Tagesbilanz und Lifte. Alle Daten sind konstruiert (tests/ski_fixture.py, 1 Hz, drei Abfahrten mit Liften, Rauschen).
Kacheln werden im Browser nachgestellt (page.route auf /tiles/dem|osm|sat/…); nie ein Fremdserver. Der Geländeweg läuft mit echtem WebGL (Chromium headless, SwiftShader); steht WebGL nicht zur Verfügung,
werden nur diese Tests übersprungen. Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt (mit zusammenhängender Landschaft aus tests/kachel_attrappe.py, braucht Pillow)."""
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet  # noqa: E402
from tests.test_gleitschirm_3105_ui import DEM, NO_WEBGL, OSM, SAT, _png, _wait, pw, webgl  # noqa: F401,E402

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, time; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes, tracks
from tests import ski_fixture as F, flug_fixture as FL
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
now = int(time.time()) - 5 * 86400
d = F.muster_tag(rausch_lage=1.5, rausch_hoehe=1.0)
sp = FL.spur()
def tour(tid, name, sport, pts=None, gpx=None):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,9200,2378,1245,1165,47.0,11.0,'t','komoot')", (tid, name, sport, now, now + 2378))
    if gpx: tracks.gpx_file(tid).write_text(gpx, encoding="utf-8")
    routes.store(tid, pts or [(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in d.pts[::4]])
full = [(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in d.pts]
tour("s1", "Skitag Testberg", "skialpin", pts=full, gpx=d.gpx())
tour("s2", "Ski ohne Zeit", "skialpin", pts=[(p['lat'], p['lon'], p['alt'], None) for p in d.pts[::4]], gpx=F.gpx(d.pts, zeit=False))
tour("s3", "Ski ohne Höhe", "skialpin", pts=[(p['lat'], p['lon'], None, p['s'] * 1000) for p in d.pts[::4]], gpx=F.gpx(d.pts, hoehe=False))
lift = F.Tag(); lift.stand(30); lift.lift(1500, 300, 3.0); lift.stand(30)
tour("s4", "Nur Lift", "skialpin", pts=[(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in lift.pts], gpx=F.gpx(lift.pts))
tour("s5", "Wanderung und Ski", "hike,skialpin", pts=full, gpx=d.gpx())
tour("s6", "Ski nur gespeichert", "skialpin", pts=full)
tour("s7", "Ski kurz", "skialpin", pts=[(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in d.pts[:15]], gpx=F.gpx(d.pts[:15]))
gd, gp = F.grober_tag()
tour("s8", "Skitag grob", "skialpin", pts=[(p['lat'], p['lon'], p['alt'], p['s'] * 1000) for p in gp], gpx=F.gpx(gp))
if os.environ.get("MT_SKI_GPX") and os.path.exists(os.environ["MT_SKI_GPX"]):       # echter Track des Nutzers (nur lokal, nie im Repository): MT_SKI_GPX=/pfad/track.gpx
    import re, datetime
    t = open(os.environ["MT_SKI_GPX"], encoding="utf-8").read()
    rp = []
    for m in re.finditer(r'<trkpt lat="([\d.-]+)" lon="([\d.-]+)">\s*<ele>([\d.-]+)</ele>\s*<time>([^<]+)</time>', t):
        ms = datetime.datetime.fromisoformat(m.group(4).replace("Z", "+00:00")).timestamp() * 1000
        rp.append((float(m.group(1)), float(m.group(2)), float(m.group(3)), ms - 0))
    t0 = rp[0][3]
    tour("s9", "Ischgl lokal", "skialpin", pts=[(a, b, c, e - t0) for a, b, c, e in rp], gpx=t)
tour("f1", "Testflug Hochries", "paraglide", pts=[(la, lo, h, s * 1000) for s, la, lo, h in sp], gpx=FL.gpx())
tour("h1", "Wanderung Testberg", "hike")
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("ski3108")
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


def _seite(pw, app, tour="s1", hash_="/ski", width=1280, height=None, scheme="light", lang="de", init=None, attrappe=False, dem=True, osm=True, sat=True, touch=None):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": height or (900 if width > 500 else 844)}, color_scheme=scheme, device_scale_factor=1, reduced_motion="reduce",
                        service_workers="block", has_touch=(width < 500) if touch is None else touch)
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
    if attrappe:
        from tests import kachel_attrappe as K
        if attrappe != "spur":
            K.modus("ski" if attrappe in ("ski", "dem") else "flug")                     # 3.108.1: „ski“ = Berglandschaft mit Kämmen, „dem“ = nur die Höhen aus der Attrappe (Bilder einfach)

    def kachel(stil, png, ok):
        def h(r):
            u = r.request.url.replace(app["url"], "")
            pg.tiles.append(u)
            if not ok:
                return r.fulfill(status=502, body="kaputt", content_type="text/plain")
            if attrappe and (attrappe != "dem" or stil == "dem"):
                m = re.search(r"/tiles/\w+/(\d+)/(\d+)/(\d+)", u)
                return r.fulfill(status=200, body=K.png(stil, *map(int, m.groups())), content_type="image/png")
            r.fulfill(status=200, body=png, content_type="image/png")
        pg.route(f"**/tiles/{stil}/**", h)
    kachel("dem", DEM, dem)
    kachel("osm", OSM, osm)
    kachel("sat", SAT, sat)
    pg.goto(f"{app['url']}/#/tour/{tour}{hash_}")
    return pg


def _bereit(pg, ansicht=None, einzel=True):
    pg.wait_for_selector("#gsstage, #gskeine", timeout=T)
    if einzel and pg.locator("#skitab-einzel").count():          # 3.109.0: Standard ist die Tagesübersicht; die älteren Tests prüfen die Einzelansicht in Echtzeit
        pg.click("#skitab-einzel")
    if ansicht:
        pg.wait_for_function("(a) => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === a; }", arg=ansicht, timeout=60000)
    quiet(pg, 1200)


def _shot(pg, name, voll=True, ziel=None):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        if ziel:
            pg.locator(ziel).screenshot(path=str(Path(d) / name), timeout=60000)
            return
        pg.evaluate("window.scrollTo(0, 0)")
        pg.screenshot(path=str(Path(d) / name), full_page=voll, timeout=60000)


# ---------------------------------------------------------------- Einstieg auf der Tourseite
@pytest.mark.kern
def test_karte_nur_bei_ski_alpin(pw, app):
    pg = _seite(pw, app, "s1", "")
    try:
        pg.wait_for_selector("#skiein", timeout=T)
        expect(pg.locator("#skigo")).to_have_attribute("href", "#/tour/s1/ski")
        expect(pg.locator("#skigo")).to_have_text("Abfahrten ansehen ›")
        expect(pg.locator("#skiein h2")).to_have_text("Ski")
        h = pg.locator("#skiein").bounding_box()["height"]
        assert pg.locator("#skigo").bounding_box()["height"] >= 44 and pg.locator("#ski3dl").bounding_box()["height"] >= 44 and h < 200
        assert pg.locator("#gsein").count() == 0
        for tid in ("h1", "f1"):
            pg.goto(app["url"] + f"/#/tour/{tid}")
            pg.wait_for_selector("#tls-photos", timeout=T)
            quiet(pg, 800)
            assert pg.locator("#skiein").count() == 0, tid
        pg.goto(app["url"] + "/#/tour/s5")                     # Sportart in einer Liste („hike,skialpin“)
        pg.wait_for_selector("#skiein", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_knopf_oeffnet_ski_und_zurueck(pw, app):
    pg = _seite(pw, app, "s1", "")
    try:
        pg.click("#skigo")
        pg.wait_for_selector("#skifigs", timeout=T)
        assert pg.url.endswith("#/tour/s1/ski")
        pg.click("#gsback")
        pg.wait_for_selector("#skiein", timeout=T)
        assert pg.url.endswith("#/tour/s1")
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_andere_sportart_hat_keine_ski_ansicht(pw, app):
    pg = _seite(pw, app, "h1", "/ski")
    try:
        pg.wait_for_selector("#gskeine", timeout=T)
        expect(pg.locator("#gskeine h2")).to_have_text("Kein Skitag")
        assert pg.locator("#gsstage").count() == 0
    finally:
        pg.b_.close()


@pytest.mark.parametrize("tour,grund", [("s2", "keine Zeitangaben"), ("s3", "keine Höhenangaben"), ("s7", "zu wenige Punkte"), ("s4", "keine Abfahrt erkannt")])
def test_ohne_zeit_hoehe_abfahrt_keine_skidaten(pw, app, tour, grund):
    pg = _seite(pw, app, tour, "/ski")
    try:
        pg.wait_for_selector("#gskeine", timeout=T)
        expect(pg.locator("#gskeine h2")).to_have_text("Keine Skidaten")
        expect(pg.locator("#gskeine")).to_contain_text(grund)
        assert pg.locator("#gsstage").count() == 0 and pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Inhalt
def test_kennzahlen_liste_bilanz_und_karte(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        figs = pg.locator("#skifigs .fig")
        assert figs.count() == 6
        txt = [figs.nth(i).inner_text().replace("\n", " ") for i in range(6)]
        assert txt[0].startswith("3") and "Abfahrten" in txt[0]
        assert re.match(r"1\.1\d\d m|1\.16\d", txt[1].replace(" ", "").replace(" ", "")) or "Abstieg" in txt[1]
        assert txt[5].startswith("3") and "Lifte" in txt[5]
        items = pg.locator("#skiabl .skiab")
        assert items.count() == 3
        assert [items.nth(i).locator(".skistufe").first.inner_text().strip() for i in range(3)] == ["blau", "rot", "schwarz"]
        # Karte: Linien und drei Nummern
        pg.wait_for_function("() => document.querySelectorAll('.skinr').length === 3", timeout=T)
        assert pg.locator("#skimap .leaflet-tile").count() > 0 or pg.tiles
        assert pg.locator("#skileg li").count() == 5            # vier Stufen und Lift
        # Tagesbilanz
        dl = pg.locator("#skidaten").inner_text()
        for w in ("Auf der Piste", "Im Lift", "Pausen", "Abstieg", "Aufstieg in Liften", "Längste Abfahrt", "Schnellste Abfahrt", "Steilste Abfahrt", "Höchster Punkt", "Tiefster Punkt"):
            assert w in dl, w
        assert pg.locator("#skilifte .skili").count() == 3
        assert pg.errors == [] and pg.fremd == []
    finally:
        pg.b_.close()


def test_abfahrt_antippen_hebt_hervor_und_springt_im_3d(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        t0 = int(pg.get_attribute("#gsstage", "data-t") or 0)
        pg.click("#skiab-2")
        pg.wait_for_function("(t) => +document.querySelector('#gsstage').dataset.t > t + 600000", arg=t0, timeout=T)
        expect(pg.locator("#skiab-2")).to_have_attribute("aria-pressed", "true")
        assert pg.locator("#skiall").is_visible()
        # nochmal antippen: Wahl aufgehoben
        pg.click("#skiab-2")
        expect(pg.locator("#skiab-2")).to_have_attribute("aria-pressed", "false")
        pg.click("#skiab-3")
        pg.click("#skiall")
        expect(pg.locator("#skiab-3")).to_have_attribute("aria-pressed", "false")
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_farbe_wechselt_karte_legende_profil(pw, app):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        pg.select_option("#skimod", "tempo")
        expect(pg.locator("#skileg")).to_contain_text("unter 20 km/h")
        expect(pg.locator("#skimod3")).to_have_value("tempo")
        pg.select_option("#skimod3", "abfahrt")
        expect(pg.locator("#skimod")).to_have_value("abfahrt")
        expect(pg.locator("#skileg")).to_contain_text("Farbe je Abfahrt")
        pg.reload()
        _bereit(pg, "einfach")
        expect(pg.locator("#skimod")).to_have_value("abfahrt")                      # gemerkt
        pg.select_option("#skimod", "gefaelle")
        expect(pg.locator("#skileg")).to_contain_text("grün")
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_original_und_gespeicherte_strecke(pw, app):
    pg = _seite(pw, app, "s6", "/ski", init=NO_WEBGL)
    try:
        _bereit(pg, "einfach")
        assert "gespeicherte Strecke" in pg.locator("#skidaten").inner_text()
        pg.goto(app["url"] + "/#/tour/s1/ski")
        pg.wait_for_selector("#skidaten", timeout=T)
        quiet(pg, 600)
        assert "Originaldatei" in pg.locator("#skidaten").inner_text()
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- 3D mit WebGL
def _modus(pg, m):
    pg.select_option("#gscam", m)
    pg.wait_for_function("(m) => window.GS_STAGE.getView().mode === m", arg=m, timeout=T)


def test_3d_gelaende_spur_figur_im_kino(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", attrappe=bool(os.environ.get("TS_SHOTS")))
    try:
        _bereit(pg, "gelaende")
        pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
        assert pg.evaluate("() => typeof window.GS_STAGE.hoehenVersatz") == "number"
        assert pg.evaluate("() => window.GS_STAGE.trackPoints") > 20
        _modus(pg, "cine")
        pg.click("#skiab-2")
        quiet(pg, 800)
        _shot(pg, "ski-3d-kino-1280-light.png", ziel="#gsstage")
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Bilder und Layout (390 px)
@pytest.mark.parametrize("breite,schema", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_layout_und_bilder(pw, app, breite, schema):
    pg = _seite(pw, app, "s1", "/ski", width=breite, scheme=schema, init=NO_WEBGL, attrappe=bool(os.environ.get("TS_SHOTS")))
    try:
        _bereit(pg, "einfach")
        pg.wait_for_function("() => document.querySelectorAll('.skinr').length === 3", timeout=T)
        quiet(pg, 800)
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        kleine = pg.evaluate("""() => [...document.querySelectorAll('#skiabl .skiab, #skigo, #skiall, #skimod, #ski3dl')]
            .filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.id || e.className)""")
        assert kleine == []
        for d in pg.locator("details.tlsec").all():
            d.evaluate("e => e.open = true")
        _shot(pg, f"ski-ansicht-{breite}-{schema}.png")
        pg.select_option("#skimod", "tempo")
        quiet(pg, 500)
        pg.evaluate("document.querySelector('#skimap').scrollIntoView()")
        _shot(pg, f"ski-karte-tempo-{breite}-{schema}.png", ziel="#skimap")
        assert pg.errors == []
    finally:
        pg.b_.close()


@pytest.mark.parametrize("breite,schema", [(390, "light"), (1280, "dark")])
def test_3d_bilder(pw, app, webgl, breite, schema):
    pg = _seite(pw, app, "s1", "/ski", width=breite, scheme=schema, attrappe=bool(os.environ.get("TS_SHOTS")))
    try:
        _bereit(pg, "gelaende")
        pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
        for m in ("orbit", "chase", "pilot", "cine"):
            _modus(pg, m)
            pg.click("#skiab-2")
            quiet(pg, 1200)
            _shot(pg, f"ski-3d-{m}-{breite}-{schema}.png", ziel="#gsstage")
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Sprachen
DEUTSCH = re.compile(r"\b(Abfahrt\w*|Gefälle|Tagesbilanz|Geschwindigkeit|Skitag|Lifte|Pausen|Strecke|Höhe\w*|Dauer|Aufstieg\w*|Zwischenstück\w*|grün|schwarz|Zeitpunkt|Skidaten|antippen)\b")


@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_sprachen_ohne_deutsche_reste(pw, app, lang):
    pg = _seite(pw, app, "s1", "/ski", init=NO_WEBGL, lang=lang)
    try:
        _bereit(pg, "einfach")
        for d in pg.locator("details.tlsec").all():
            d.evaluate("e => e.open = true")
        pg.wait_for_function("() => document.querySelectorAll('.skinr').length === 3", timeout=T)
        pg.select_option("#skimod", "tempo")
        txt = pg.evaluate("""() => { const o = [document.querySelector('#gsbody').innerText];
            document.querySelectorAll('#gsbody [aria-label],#gsbody [title]').forEach(e => o.push(e.getAttribute('aria-label') || '', e.getAttribute('title') || ''));
            document.querySelectorAll('#gsbody option').forEach(e => o.push(e.textContent)); return o.join('\\n'); }""")
        assert not DEUTSCH.search(txt), DEUTSCH.search(txt).group(0)
        for tour in ("s2", "h1"):
            pg.goto(app["url"] + f"/#/tour/{tour}/ski")
            pg.wait_for_selector("#gskeine", timeout=T)
            quiet(pg, 500)
            assert not DEUTSCH.search(pg.inner_text("#gskeine")), pg.inner_text("#gskeine")
        pg.goto(app["url"] + "/#/tour/s1")
        pg.wait_for_selector("#skiein", timeout=T)
        assert not DEUTSCH.search(pg.inner_text("#skiein"))
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Schnittstelle
def _get(app, pfad):
    try:
        with urllib.request.urlopen(app["url"] + pfad, timeout=30) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def test_ski_gpx_schnittstelle(app):
    st, h, body = _get(app, "/api/tours/s1/ski-gpx")
    assert st == 200 and h.get("x-ski-quelle") == "original" and b"<trkpt" in body
    st, h, body = _get(app, "/api/tours/s6/ski-gpx")
    assert st == 200 and h.get("x-ski-quelle") != "original"
    assert _get(app, "/api/tours/f1/ski-gpx")[0] == 400           # Gleitschirm
    assert _get(app, "/api/tours/h1/ski-gpx")[0] == 400
    assert _get(app, "/api/tours/gibtsnicht/ski-gpx")[0] == 404
    assert _get(app, "/api/tours/s1/flug-gpx")[0] == 200         # Flug-Schnittstelle wie bisher ohne Sportartprüfung
    st, h, body = _get(app, "/api/tours/f1/flug-gpx")
    assert st == 200 and "x-ski-quelle" not in h
