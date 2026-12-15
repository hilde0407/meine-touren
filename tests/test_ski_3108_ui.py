"""3.108.0 (ab 3.111.0 nur noch Einstieg, Fehlerfälle, Schnittstelle und Testhilfen; die Tagesübersicht prüft test_ski_3110_ui.py) – Ski Alpin (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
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

from tests.helpers_ui import T, quiet, browser_zu, ms  # noqa: E402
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
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1", TILE_FETCH="0")      # 3.111.0: der Server holt nichts aus dem Netz (auch keine Pistennamen)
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


def _seite(pw, app, tour="s1", hash_="/ski", width=1280, height=None, scheme="light", lang="de", init=None, attrappe=False, dem=True, osm=True, sat=True, touch=None, vorher=None):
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
    if vorher:
        vorher(pg)                                                                       # 3.111.0: z. B. die Antwort der Pistennamen nachstellen
    pg.goto(f"{app['url']}/#/tour/{tour}{hash_}")
    return pg


def _bereit(pg, ansicht=None):
    pg.wait_for_selector("#gsstage, #gskeine", timeout=T)
    if ansicht:
        pg.wait_for_function("(a) => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === a; }", arg=ansicht, timeout=ms(60000))
    quiet(pg, 1200)


def _shot(pg, name, voll=True, ziel=None):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        if ziel:
            pg.locator(ziel).screenshot(path=str(Path(d) / name), timeout=ms(60000))
            return
        pg.evaluate("window.scrollTo(0, 0)")
        pg.screenshot(path=str(Path(d) / name), full_page=voll, timeout=ms(60000))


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
        browser_zu(pg)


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
        browser_zu(pg)


def test_andere_sportart_hat_keine_ski_ansicht(pw, app):
    pg = _seite(pw, app, "h1", "/ski")
    try:
        pg.wait_for_selector("#gskeine", timeout=T)
        expect(pg.locator("#gskeine h2")).to_have_text("Kein Skitag")
        assert pg.locator("#gsstage").count() == 0
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("tour,grund", [("s2", "keine Zeitangaben"), ("s3", "keine Höhenangaben"), ("s7", "zu wenige Punkte"), ("s4", "keine Abfahrt erkannt")])
def test_ohne_zeit_hoehe_abfahrt_keine_skidaten(pw, app, tour, grund):
    pg = _seite(pw, app, tour, "/ski")
    try:
        pg.wait_for_selector("#gskeine", timeout=T)
        expect(pg.locator("#gskeine h2")).to_have_text("Keine Skidaten")
        expect(pg.locator("#gskeine")).to_contain_text(grund)
        assert pg.locator("#gsstage").count() == 0 and pg.errors == []
    finally:
        browser_zu(pg)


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
