"""3.104.0 – Wanderführer: Vorschläge in der Oberfläche (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Geprüft: Blatt „Vorschläge“ (bis zu drei Buchtouren, nur ungewanderte, Entfernung vom Heimatort, „Anders würfeln“ zeigt andere, Strecke begrenzt, Hinweis „nur im Sommer“ nur als Anzeige,
Ausgangsort ändern und merken, ohne Ausgangsort, Link zur Buchtour, nichts geändert), Übersetzung, kein Seitwärtsscrollen am Handy. Es wird nie auf eine feste Zeit gewartet."""
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T, fetch_json, quiet  # noqa: E402
from tests.test_tourseite_ui import _wait  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, json; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, routes
db.init()
T0 = 1_740_000_000
def line(lat, lon, n=80): return [[round(lat + j * 0.0005, 5), round(lon + j * 0.0004, 5)] for j in range(n)]
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", ("a", "Alpha gelaufen", "hike", T0, T0 + 9000, 9000, 9000, 310, 310, 47.5, 11.0, "x", "komoot"))
routes.store("a", [(47.5 + j * 0.0005, 11.0 + j * 0.0004, 500 + j, j * 30000) for j in range(80)])
def g(book, title, lat, km, txt=None, stars=None):
    return db.execute("INSERT INTO guide_tours(book,title,pts,km,up,beschr,beschr_orig,beschr_edit,my_stars) VALUES(?,?,?,?,?,?,?,0,?)", (book, title, json.dumps(line(lat, 11.0)), km, 250, txt, txt, stars))
g("Testbuch", "Alpha", 47.5, 8.0, "KURZBESCHREIBUNG\nSchön.")
g("Testbuch", "Beta", 47.6, 8.0, "KURZBESCHREIBUNG\nEine Runde im Wald.", stars=4)
g("Testbuch", "Gamma", 47.7, 12.0)
g("Testbuch", "Delta", 47.8, 18.0)
g("Zweitbuch", "Epsilon", 48.0, 22.0)
g("Zweitbuch", "Zeta", 48.1, 9.0, "KURZBESCHREIBUNG\nDer Steig ist nur im Sommer begehbar.")
g("Zweitbuch", "Eta", 48.2, 25.0)
g("Zweitbuch", "Theta", 48.3, 14.0)
db.put("home_name", "Teststadt"); db.put("home_lat", "47.55"); db.put("home_lng", "11.0")
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""
OFFEN = {"Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta"}              # Alpha ist gelaufen


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wfv3104")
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
    yield {"url": url, "tmp": tmp, "data": data, "env": env}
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


def _page(pw, app, width=1280, scheme="light", lang="de", hash_="#/wanderfuehrer", wait="details.gfb"):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 900 if width > 500 else 844}, color_scheme=scheme, device_scale_factor=1, reduced_motion="reduce", service_workers="block")
    ctx.add_init_script("try { if (!sessionStorage.getItem('init')) { localStorage.clear(); sessionStorage.setItem('init', '1'); } localStorage.setItem('lang', %r); } catch (e) {}" % lang)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.b_ = b
    pg.goto(app["url"] + "/" + hash_)
    pg.wait_for_selector(wait, timeout=T)
    quiet(pg, 3000)
    return pg


def _ohne_scroll(pg):
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def _titel(d):
    return {t.strip() for t in d.locator(".gfvt").all_inner_texts()}


def _offen(pg):
    pg.locator("#gfvs").click()
    d = pg.locator(".uibox").last
    expect(d.locator("h2").first).to_be_visible(timeout=T)
    pg.wait_for_selector(".uibox .gfvi, .uibox .gfvnone", timeout=T)
    return d


@pytest.mark.parametrize("width,scheme", [(390, "light"), (1280, "dark")])
def test_blatt_drei_vorschlaege_und_anders_wuerfeln(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        vorher = fetch_json(pg, "/api/guides/progress")
        d = _offen(pg)
        expect(d.locator("h2").first).to_have_text("Vorschläge")
        expect(d.locator("#gfvon")).to_have_text("Teststadt")                              # Vorgabe: Heimatort
        expect(d.locator(".gfvi")).to_have_count(3)
        erste = _titel(d)
        assert erste <= OFFEN and "Alpha" not in erste
        for i in range(3):
            z = d.locator(".gfvi").nth(i)
            expect(z.locator(".gfdist")).to_contain_text("entfernt")
            expect(z.locator(".gfvm")).to_contain_text("km")
            expect(z.locator(".gfvgo")).to_be_visible()
        expect(d.locator("#gfvcnt")).to_contain_text("Aus 7 passenden Buchtouren")
        expect(d.locator("#gfvcnt")).to_contain_text("Jahreszeit:")
        assert d.locator(".gfvi").first.locator(".gfvgo").inner_text() in ("Beschreibung ansehen", "Zur Buchtour")
        _ohne_scroll(pg)
        # Anders würfeln: andere Buchtouren, solange es andere gibt
        d.locator("#gfvdice").click()
        pg.wait_for_function("(a) => { const t = [...document.querySelectorAll('.uibox:last-of-type .gfvt')].map(x => x.textContent.trim()); return t.length === 3 && t.every(x => !a.includes(x)); }", arg=sorted(erste), timeout=T)
        zweite = _titel(d)
        assert not (erste & zweite) and zweite <= OFFEN
        d.locator("#gfvdice").click()                                                       # dritte Runde: vier übrig, drei dürfen wieder dabei sein
        expect(d.locator(".gfvi")).to_have_count(3, timeout=T)
        _ohne_scroll(pg)
        assert fetch_json(pg, "/api/guides/progress") == vorher                              # nichts geändert
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_strecke_hinweis_und_nur_anzeige(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        d = _offen(pg)
        d.locator("#gfvkm").select_option("10")
        pg.wait_for_function("() => document.querySelectorAll('.uibox:last-of-type .gfvi').length === 2", timeout=T)
        assert _titel(d) == {"Beta", "Zeta"}
        expect(d.locator(".gfvalle")).to_have_text("Das sind alle passenden Buchtouren.")
        z = d.locator(".gfvi", has=pg.locator(".gfvt", has_text="Zeta"))
        expect(z.locator(".gfvh")).to_contain_text("Hinweis aus der Beschreibung:")
        expect(z.locator(".gfvh q")).to_have_text("nur im Sommer")                         # Wortlaut aus dem Buch, der Vorschlag bleibt trotzdem drin (kein Filter)
        expect(z.locator(".gfvgo")).to_have_text("Beschreibung ansehen")
        be = d.locator(".gfvi", has=pg.locator(".gfvt", has_text="Beta"))
        expect(be.locator(".gfms")).to_have_attribute("aria-label", "Meine Bewertung: 4 von 5 Sternen")
        expect(be.locator(".gfvh")).to_have_count(0)
        # gemerkt (nur dieser Browser)
        assert pg.evaluate("localStorage.getItem('mt_gf_vs_km')") == "10"
        d.locator("#gfvkm").select_option("0")
        pg.wait_for_function("() => document.querySelectorAll('.uibox:last-of-type .gfvi').length === 3", timeout=T)
        _ohne_scroll(pg)
    finally:
        pg.b_.close()


def test_keine_passende_buchtour(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        d = _offen(pg)
        pg.route("**/api/guides/vorschlaege*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"touren": [], "passend": 0, "monat": 1, "jahreszeit": "winter", "sportarten": []})))
        d.locator("#gfvkm").select_option("10")
        expect(d.locator(".gfvnone")).to_have_text("Keine Buchtour passt. Wähle eine längere Strecke oder eine andere Sportart.", timeout=T)
        expect(d.locator("#gfvcnt")).to_contain_text("Winter")
        pg.unroute("**/api/guides/vorschlaege*")
    finally:
        pg.b_.close()


def test_sportart_nur_bei_mehreren(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        d = _offen(pg)
        expect(d.locator("#gfvspw")).to_be_hidden()
        pg.route("**/api/guides/vorschlaege*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"touren": [], "passend": 5, "monat": 1, "jahreszeit": "winter", "sportarten": [{"k": "hike", "n": 4}, {"k": "racebike", "n": 1}]})))
        d.locator("#gfvdice").click()
        expect(d.locator("#gfvspw")).to_be_visible(timeout=T)
        assert d.locator("#gfvsp option").count() == 3
        pg.unroute("**/api/guides/vorschlaege*")
    finally:
        pg.b_.close()


def test_ausgangsort_aendern_merken_und_ohne(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        pg.route("**/api/geo/search*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"name": "Nordstadt, Landkreis, Land", "lat": 48.25, "lng": 11.0}, {"name": "Südstadt, Kreis", "lat": 47.0, "lng": 11.0}])))
        d = _offen(pg)
        expect(d.locator("#gfvoed")).to_be_hidden()
        d.locator("#gfvoc").click()
        expect(d.locator("#gfvoc")).to_have_attribute("aria-expanded", "true")
        expect(d.locator("#gfvheim")).to_be_visible()
        expect(d.locator("#gfvgeo")).to_have_text("Mein Standort")
        d.locator("#gfvq").fill("Nordstadt")
        d.locator("#gfvsb").click()
        d.locator(".gfvr", has_text="Nordstadt").click()
        expect(d.locator("#gfvon")).to_have_text("Nordstadt, Landkreis", timeout=T)
        expect(d.locator("#gfvoed")).to_be_hidden()
        pg.wait_for_selector(".uibox .gfvi", timeout=T)
        # die Nordstadt liegt bei Theta/Eta: der Abstand zum Heimatort-Wert ist ein anderer
        assert pg.evaluate("JSON.parse(localStorage.getItem('mt_gf_vs_ort')).n") == "Nordstadt, Landkreis"
        d.locator("[data-x]").click()
        expect(pg.locator(".uibox")).to_have_count(0)
        d = _offen(pg)                                                                       # gemerkt: der zuletzt gewählte Ort ist die Vorgabe
        expect(d.locator("#gfvon")).to_have_text("Nordstadt, Landkreis")
        d.locator("#gfvoc").click()
        d.locator("#gfvheim").click()
        expect(d.locator("#gfvon")).to_have_text("Teststadt", timeout=T)
        # Standort nicht verfügbar: ehrliche Meldung
        d.locator("#gfvoc").click()
        d.locator("#gfvgeo").click()
        expect(d.locator("#gfvres")).to_contain_text("Der Standort ist nicht", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_ohne_ausgangsort(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        pg.add_init_script("localStorage.removeItem('mt_gf_vs_ort')")
        pg.route("**/api/settings", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        d = _offen(pg)
        expect(d.locator("#gfvon")).to_have_text("Kein Ausgangsort gewählt")
        expect(d.locator("#gfvcnt")).to_contain_text("Ohne Ausgangsort zählt die Entfernung nicht.")
        expect(d.locator(".gfvi")).to_have_count(3)
        expect(d.locator(".gfdist")).to_have_count(0)
        pg.unroute("**/api/settings")
    finally:
        pg.b_.close()


def test_link_oeffnet_buchtour(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        d = _offen(pg)
        d.locator("#gfvkm").select_option("10")
        pg.wait_for_function("() => document.querySelectorAll('.uibox:last-of-type .gfvi').length === 2", timeout=T)
        d.locator(".gfvi", has=pg.locator(".gfvt", has_text="Zeta")).locator(".gfvgo").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        pg.wait_for_selector(".gfr.gfziel", timeout=T)
        expect(pg.locator(".gfr.gfziel")).to_contain_text("Zeta")
        expect(pg.locator(".gfdw:not([hidden]) .gfdbody")).to_contain_text("nur im Sommer begehbar", timeout=T)
    finally:
        pg.b_.close()


def test_betrachter_ohne_schreibknoepfe_aber_mit_vorschlaegen(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        pg.evaluate("GF.ro = true")
        expect(pg.locator("#gfvs")).to_be_visible()
        expect(pg.locator("#gfek")).to_be_visible()
    finally:
        pg.b_.close()


LANGS = {
    "en": {"btn": "Suggestions …", "h": "Suggestions", "ort": "Starting point", "km": "Distance", "kmo": ["Any", "Up to 10 km", "Up to 15 km", "Up to 20 km"], "dice": "Roll again", "zeit": "Season:",
           "lead": "Up to three guide tours you have not hiked yet.", "cnt": "From 7 matching guide tours", "hint": "Note from the description:", "go": "View description", "ent": "entfernt", "alle": "These are all the matching guide tours."},
    "fr": {"btn": "Suggestions …", "h": "Suggestions", "ort": "Point de départ", "km": "Distance", "kmo": ["Peu importe", "Jusqu’à 10 km", "Jusqu’à 15 km", "Jusqu’à 20 km"], "dice": "Tirer au sort à nouveau", "zeit": "Saison :",
           "lead": "Jusqu’à trois parcours du livre que vous n’avez pas encore faits.", "cnt": "Parmi 7 parcours du livre adaptés", "hint": "Remarque de la description :", "go": "Voir la description", "ent": "entfernt", "alle": "Ce sont tous les parcours du livre adaptés."},
    "es": {"btn": "Sugerencias …", "h": "Sugerencias", "ort": "Punto de partida", "km": "Distancia", "kmo": ["Cualquiera", "Hasta 10 km", "Hasta 15 km", "Hasta 20 km"], "dice": "Volver a sortear", "zeit": "Estación:",
           "lead": "Hasta tres rutas de la guía que aún no has hecho.", "cnt": "De 7 rutas de la guía adecuadas", "hint": "Nota de la descripción:", "go": "Ver la descripción", "ent": "entfernt", "alle": "Estas son todas las rutas de la guía adecuadas."},
}


@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_uebersetzung(pw, app, lang):
    L = LANGS[lang]
    pg = _page(pw, app, 390, "light", lang)
    try:
        expect(pg.locator("#gfvs")).to_have_text(L["btn"])
        d = _offen(pg)
        expect(d.locator("h2").first).to_have_text(L["h"])
        expect(d.locator(".gfvl")).to_have_text(L["ort"])
        expect(d.locator("#gfvlead")).to_contain_text(L["lead"])
        expect(d.locator("#gfvdice")).to_have_text(L["dice"])
        expect(d.locator("#gfvcnt")).to_contain_text(L["cnt"])
        expect(d.locator("#gfvcnt")).to_contain_text(L["zeit"])
        assert d.locator("#gfvkm option").all_inner_texts() == L["kmo"]
        d.locator("#gfvkm").select_option("10")
        pg.wait_for_function("() => document.querySelectorAll('.uibox:last-of-type .gfvi').length === 2", timeout=T)
        expect(d.locator(".gfvh span").first).to_have_text(L["hint"])
        expect(d.locator(".gfvgo").first).to_have_text(L["go"])
        expect(d.locator(".gfvalle")).to_have_text(L["alle"])
        txt = d.evaluate("(b) => { const c = b.cloneNode(true); c.querySelectorAll('[translate=no], .gfvh q').forEach(x => x.remove()); return c.innerText; }")
        for w in ("Vorschläge", "Ausgangsort", "Buchtour", "Beschreibung", "Strecke", "würfeln", "Jahreszeit", "entfernt", "passenden", "Schließen"):
            assert w not in txt, (lang, w, txt[:400])
        assert pg.errors == []
    finally:
        pg.b_.close()
