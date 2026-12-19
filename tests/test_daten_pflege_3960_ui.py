"""3.96.0 EINE Seite „Daten & Pflege“ (Chromium): #/check leitet weiter, der Reiter „Prüfen & Aufräumen“ und „Mehr → Prüfen“ sind weg, jede Prüfung steht genau einmal da,
die Zahl im Zustand (Allgemein) ist die Zahl der Seite, jede frühere Einzelaktion der Seite „Prüfen“ ist erreichbar und wirkt (doppelte Tour entscheiden, Namen vergeben,
unplausible Tour ausblenden und wieder einblenden, Sportart ändern, Höhe korrigieren, Kamerauhr, Umbenennen nach Regeln); 390 px ohne waagerechten Lauf, hell/dunkel, vier Sprachen.
Nur Wegwerf-Daten (künstliche Strecken, kein Netz)."""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest
from tests.helpers_ui import free_port, quiet, settled, wait_http, ms
from tests.test_wiederherstellung_340_ui import SCAN, _contrast, _im_fenster, _no_hscroll, _req, _shot, expect, pw  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TL = ms(20000)
KATEGORIEN = ["ausreisser", "hoehe", "region", "duplikate", "unplausibel", "namen", "ohne_strecke", "fotos_ohne_tour", "fotos_ohne_ort"]
# Wörter, die nur in einem deutschen Satz stehen (Namen der Touren und Sportarten sind bewusst nicht dabei)
DE = r"\b(der|die|das|und|nicht|ist|wird|werden|für|mit|auf|noch|oder|kein|keine|Touren|Strecke|Ausreißer|Höhe|Beheben|Ansehen|Prüfen|fehlt|fehlen|Werkzeuge|Öffnen|Schließen|Löschen|Speichern|Vorschläge|ausgeblendet|Ausblenden|Sportart|ändern|korrigieren|Umbenennen|Vorschau|Kamerauhr|Läufe)\b"

SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from datetime import datetime, timedelta, timezone
from app import db, tracks
db.init()
def gpx(day, minute=0, n=400, schritt=0.00005):
    t0 = datetime(2026, 7, day, 6, minute, tzinfo=timezone.utc)
    pts = []
    for i in range(n):
        t = (t0 + timedelta(seconds=5 * i)).strftime("%%Y-%%m-%%dT%%H:%%M:%%SZ")
        pts.append('<trkpt lat="%%.6f" lon="10.000000"><ele>%%s</ele><time>%%s</time></trkpt>' %% (46.5 + i * schritt, 1500 + i * 0.2, t))
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"
tracks.adopt(gpx(1), "a.gpx", name="Alpha")
tracks.adopt(gpx(1, 1, 395), "a2.gpx", name="Alpha Kopie")                  # eine Minute später, fast gleich lang: mögliche doppelte Tour
tracks.adopt(gpx(2), "b.gpx", name="Tour 02.07.2026")                       # noch mit Standardname
tracks.adopt(gpx(3), "c.gpx", name="Tour 03.07.2026")
tracks.adopt(gpx(4, 0, 400, 0.0003), "d.gpx", name="Schnell")               # rund 24 km/h als Wanderung: unplausibel
tracks.adopt(gpx(5, 0, 400, 0.0003), "e.gpx", name="Rasant")
tracks.adopt(gpx(6), "f.gpx", name="Steil")
tracks.adopt(gpx(7), "g.gpx", name="Gamma Runde")
tracks.adopt(gpx(8), "h.gpx", name="Gamma Tal")
db.execute("UPDATE tours SET up_m=5000 WHERE name='Steil'")                 # auffällige Höhe
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("dp396")
    data = d / "data"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    port = free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1", TILE_FETCH="0")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    wait_http(url + "/api/version")
    yield {"url": url, "data": data}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


LOCALE = {"de": "de-DE", "en": "en-GB", "fr": "fr-FR", "es": "es-ES"}


def _page(pw, app, width=1280, height=1000, scheme="light", lang="de"):
    b = pw.chromium.launch()
    ctx = b.new_context(locale=LOCALE[lang], viewport={"width": width, "height": height}, color_scheme=scheme, reduced_motion="reduce")
    ctx.add_init_script("try { localStorage.setItem('lang', %r); localStorage.removeItem('admtab'); } catch (e) {}" % lang)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("dialog", lambda d: (pg.errors.append("window-Dialog: " + d.message), d.dismiss()))          # kein window.confirm/alert
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app["url"]) else r.continue_())
    pg.browser_ = b
    return pg


def _seite(pg, app, hash_="#/admin?tab=pflege"):
    pg.goto(app["url"] + hash_)
    expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
    expect(pg.locator("#dpfw .dpfr")).not_to_have_count(0, timeout=TL)


def _lage(app):
    j = _req(app, "/api/datenpflege")
    return j, {k["id"]: k["n"] for k in j["kategorien"]}


def _n(pg, k):
    return pg.locator(f'#dpf .dpfr[data-k="{k}"] .dpfn')


def _auf(pg, k):
    """Detailansicht einer Prüfung öffnen (falls noch zu) und auf den Inhalt warten."""
    b = pg.locator(f'[data-dpf-ans="{k}"]')
    if b.get_attribute("aria-expanded") != "true":
        b.click()
    expect(b).to_have_attribute("aria-expanded", "true")
    pg.wait_for_function("(k) => { const l = document.querySelector('#dpfl-' + k); return l && !l.hidden && l.querySelector('ul, .bad'); }", arg=k, timeout=TL)
    return pg.locator(f"#dpfl-{k}")


def _werkzeug(pg, w):
    b = pg.locator(f'[data-dpf-w="{w}"]')
    if b.get_attribute("aria-expanded") != "true":
        b.click()
    expect(b).to_have_attribute("aria-expanded", "true")
    pg.wait_for_function("(w) => { const l = document.querySelector('#dpfw-' + w); return l && !l.hidden && l.children.length && !/Wird geladen|Loading/.test(l.textContent); }", arg=w, timeout=TL)
    return pg.locator(f"#dpfw-{w}")


def _tour(app, name):
    return next(t for t in _req(app, "/api/tours") if t["name"] == name)


# ------------------------------------------------------------------ ein Ort, eine Liste, eine Zahl ------------------------------------------------------------------
@pytest.mark.parametrize("alt", ["#/check", "#/check?x=1", "#check"])
def test_check_leitet_auf_daten_und_pflege_weiter(pw, app, alt):
    pg = _page(pw, app)
    try:
        _seite(pg, app, alt)
        assert pg.evaluate("() => location.hash") == "#/admin?tab=pflege"
        assert pg.locator("#atabs button.on").get_attribute("data-t") == "pflege"
        expect(pg.locator('.atab[data-t="pflege"]')).to_be_visible()
        assert pg.locator("#chb, #impl, .backl").count() == 0                       # nichts mehr von der alten Seite
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_reiterleiste_ohne_pruefen_und_aufraeumen(pw, app):
    pg = _page(pw, app)
    try:
        _seite(pg, app, "#/admin")
        tabs = pg.evaluate("() => [...document.querySelectorAll('#atabs > *')].map(b => [b.tagName, b.dataset.t || '', b.textContent.trim()])")
        assert [t[1] for t in tabs] == ["allgemein", "sportarten", "quellen", "fotos", "handy", "pflege", "sicher"], tabs
        assert all(t[0] == "BUTTON" for t in tabs), tabs                             # kein zehnter (grauer) Link mehr
        expect(pg.locator("#atabs")).to_be_visible()
        assert pg.evaluate("() => document.querySelector('#atabs').scrollWidth <= document.querySelector('#atabs').clientWidth + 1")      # alle sieben Reiter in einer Zeile (1280 px)
        assert pg.locator("#atabs .atlink, #main a[href='#/check']").count() == 0
        assert "Prüfen & Aufräumen" not in pg.inner_text("#main")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_handy_mehr_ohne_pruefen_verwaltung_fuehrt_hin(pw, app):
    pg = _page(pw, app, width=390, height=844)
    try:
        pg.goto(app["url"] + "#/dash")
        pg.click("#tmore")
        box = pg.locator(".uibox")
        expect(box).to_be_visible(timeout=TL)
        links = box.locator("a").evaluate_all("as => as.map(a => a.getAttribute('href'))")
        assert "#/check" not in links and "#/admin" in links, links
        assert "Prüfen" not in box.inner_text() and "Konto & Verwaltung" in box.inner_text()
        box.locator('a[href="#/admin"]').click()
        expect(pg.locator('#atabs [data-t="pflege"]')).to_be_visible(timeout=TL)
        pg.click('#atabs [data-t="pflege"]')
        expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_jede_pruefung_genau_einmal_und_aufbau_von_oben_nach_unten(pw, app):
    pg = _page(pw, app)
    try:
        _seite(pg, app)
        assert pg.locator("#dpf .dpfr").evaluate_all("rs => rs.map(r => r.dataset.k)") == KATEGORIEN
        titel = pg.locator("#dpf .dpfr .dpft").all_inner_texts()
        assert len(set(titel)) == 9 and "Mögliche doppelte Touren" in titel and "Auffällige Höhe" in titel, titel
        text = pg.inner_text('.atab[data-t="pflege"]')
        for weg in ("Mögliche Duplikate", "Auffälliger Aufstieg", "Überblick", "Prüfen & Aufräumen"):
            assert weg not in text, weg
        for einmal in ("Mögliche doppelte Touren", "Unplausible Touren", "Noch mit Standardname", "Auffällige Höhe", "Touren ohne Region", "Touren ohne gespeicherte Strecke"):
            assert text.count(einmal) == 1, (einmal, text.count(einmal))
        # Aufbau: Kopf (Stand, zwei Knöpfe) → Liste → Werkzeuge → Letzte Läufe
        assert pg.locator('.atab[data-t="pflege"] .gbody > .panel > h2').all_inner_texts() == ["Datenpflege", "Werkzeuge", "Letzte Läufe"]
        y = lambda sel: pg.locator(sel).first.bounding_box()["y"]
        assert y(".dpfst") < y("#dpf .dpfrows") < y("#dpfwp") < y("#dpfhp")
        assert pg.locator(".dpfst #dpfnew, .dpfst #dpfgo").count() == 2
        assert pg.locator("#dpfw .dpfr").evaluate_all("rs => rs.map(r => r.dataset.w)") == ["kamerauhr", "umbenennen", "ausgeblendet"]
        expect(pg.locator("#dpfh")).to_contain_text("Noch kein Lauf")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_zahl_im_zustand_ist_die_zahl_der_seite_und_der_alten_schnittstelle(pw, app):
    j, n = _lage(app)
    assert j["vorschlaege"] == sum(k["n"] for k in j["kategorien"] if not k.get("info")) > 0
    alt = _req(app, "/api/check")                                                    # alte Schnittstelle (alte Clients): dieselben Zahlen, nie eine zweite Wahrheit
    assert len(alt["duplicates"]) == n["duplikate"] and len(alt["implausible"]) == n["unplausibel"] and len(alt["default_names"]) == n["namen"]
    assert len(alt["suspicious"]) == n["hoehe"] and alt["gaps"]["no_route"] == n["ohne_strecke"] and alt["gaps"]["no_region"] == n["region"]
    assert alt["total"] == j["touren"] and alt["gaps"]["no_photos"] == j["ohne_fotos"]
    pg = _page(pw, app)
    try:
        pg.goto(app["url"] + "#/admin?tab=allgemein")
        kurz = pg.locator("#hlt .dpfkurz .dpfsum")
        expect(kurz).to_have_text(f"{j['vorschlaege']} Vorschläge", timeout=TL)
        pg.click("#hlt .dpfkurz a")
        expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
        expect(pg.locator("#dpf .dpfstand .dpfsum")).to_have_text(f"{j['vorschlaege']} Vorschläge")
        for k in KATEGORIEN:
            if k != "ausreisser":                                                    # Ausreißer: vor „Neu prüfen“ ehrlich „–“
                assert _n(pg, k).inner_text() == str(n[k]), k
        zeilen = sum(int(_n(pg, k).inner_text()) for k in KATEGORIEN if k not in ("ausreisser", "fotos_ohne_ort"))
        assert zeilen == j["vorschlaege"]
        expect(pg.locator("#dpf .dpffakt")).to_contain_text(f"{j['touren']} Touren insgesamt")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


# ------------------------------------------------------------------ Einzelaktionen der früheren Seite „Prüfen“ ------------------------------------------------------------------
def test_doppelte_tour_je_paar_entscheiden(pw, app):
    j0, n0 = _lage(app)
    assert n0["duplikate"] == 1
    pg = _page(pw, app)
    try:
        _seite(pg, app)
        l = _auf(pg, "duplikate")
        expect(l.locator(".pflpaar")).to_have_count(1)
        assert sorted(l.locator(".pflpaar .pflt a").all_inner_texts()) == ["Alpha", "Alpha Kopie"]
        kopie = l.locator(".pflt", has_text="Alpha Kopie")
        kopie.locator("[data-pfl-del]").click()
        box = pg.locator(".uibox")
        expect(box).to_contain_text("Tour löschen?")
        expect(box).to_contain_text("Alpha Kopie")
        box.locator("#dx").click()                                                   # Abbrechen ändert nichts
        expect(box).to_have_count(0)
        assert _lage(app)[1]["duplikate"] == 1
        kopie.locator("[data-pfl-del]").click()
        pg.locator(".uibox #dok").click()
        expect(_n(pg, "duplikate")).to_have_text("0", timeout=TL)
        expect(pg.locator('[data-dpf-ans="duplikate"]')).to_have_count(0)            # nichts mehr anzusehen
        j1, n1 = _lage(app)
        assert n1["duplikate"] == 0 and j1["touren"] == j0["touren"] - 1
        assert [t["name"] for t in _req(app, "/api/tours") if t["name"].startswith("Alpha")] == ["Alpha"]
        expect(pg.locator("#dpf .dpfstand .dpfsum")).to_have_text(f"{j1['vorschlaege']} Vorschläge")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_namen_vergeben(pw, app):
    n0 = _lage(app)[1]["namen"]
    assert n0 == 2
    pg = _page(pw, app)
    try:
        pg.route("**/name-suggestions**", lambda r: r.fulfill(json={"suggestions": ["Vorschlag Eins", "Vorschlag Zwei"]}))   # die echten Vorschläge brauchen das Netz
        _seite(pg, app)
        l = _auf(pg, "namen")
        expect(l.locator("li.nm")).to_have_count(2)
        zeile = l.locator("li.nm").first
        alt = zeile.locator(".nin").input_value()
        assert alt.startswith("Tour 0")
        zeile.locator("[data-sug]").click()
        expect(zeile.locator(".sugs .btn")).to_have_count(2, timeout=TL)
        assert zeile.locator(".nin").input_value() == "Vorschlag Eins"               # Standardname wird mit dem ersten Vorschlag vorbelegt
        zeile.locator(".sugs .btn").nth(1).click()
        assert zeile.locator(".nin").input_value() == "Vorschlag Zwei"
        zeile.locator(".nin").fill("Sonnenrunde")
        zeile.locator("[data-save]").click()
        expect(zeile.locator(".ok")).to_have_text("Sonnenrunde", timeout=TL)        # (der Haken davor ist ein gezeichnetes Symbol)
        expect(_n(pg, "namen")).to_have_text("1", timeout=TL)                        # die Zahl folgt, die Liste bleibt offen
        expect(l.locator("li.nm .nin")).to_have_count(1)
        assert "Sonnenrunde" in [t["name"] for t in _req(app, "/api/tours")] and alt not in [t["name"] for t in _req(app, "/api/tours")]
        # „Vorschläge für die nächsten 10 laden“
        l.locator("#sugall").click()
        expect(l.locator("#sugm")).to_contain_text("Fertig", timeout=TL)
        expect(l.locator("li.nm .sugs .btn")).to_have_count(2)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_unplausible_tour_nicht_mehr_anzeigen_und_wieder_anzeigen(pw, app):
    n0 = _lage(app)[1]["unplausibel"]
    assert n0 == 2
    pg = _page(pw, app)
    try:
        _seite(pg, app)
        l = _auf(pg, "unplausibel")
        expect(l.locator("li.pfli")).to_have_count(2)
        zeile = l.locator("li.pfli").filter(has=pg.get_by_role("link", name="Schnell", exact=True))
        expect(zeile.locator(".pflwhy")).to_contain_text("zu schnell für Wandern")
        for sel in ("[data-isp]", "[data-itf]", "[data-istill]", "[data-idel]", "select.isp"):
            expect(zeile.locator(sel)).to_be_visible()
        expect(zeile.locator("[data-ihide]")).to_have_count(0)                       # 3.127.0: kein „Ausblenden“ mehr in der Datenpflege
        expect(zeile.locator("[data-istill]")).to_have_text("Nicht mehr anzeigen")
        zeile.locator("[data-istill]").click()
        expect(_n(pg, "unplausibel")).to_have_text("1", timeout=TL)
        expect(l.locator("li.pfli")).to_have_count(1, timeout=TL)                    # die Detailansicht bleibt offen und zeigt den neuen Stand
        assert "Schnell" in [t["name"] for t in _req(app, "/api/tours")]             # die Tour bleibt sichtbar
        expect(pg.locator('#dpfw [data-wn="still"]')).to_have_text("(1)")
        expect(pg.locator('#dpfw [data-wn="ausgeblendet"]')).to_have_text("")
        # Werkzeug „Nicht mehr angezeigt“: wieder anzeigen
        w = _werkzeug(pg, "still")
        expect(w.locator("li")).to_have_count(1)
        expect(w.locator("li")).to_contain_text("Schnell")
        w.locator("[data-istillaus]").click()
        expect(_n(pg, "unplausibel")).to_have_text("2", timeout=TL)
        expect(w).to_contain_text("Keine Tour ist auf „Nicht mehr anzeigen“ gestellt", timeout=TL)      # das geöffnete Werkzeug bleibt (wie „Läufe von der Uhr“) und sagt es
        assert "Schnell" in [t["name"] for t in _req(app, "/api/tours")]
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_unplausible_tour_sportart_aendern(pw, app):
    pg = _page(pw, app)
    try:
        _seite(pg, app)
        l = _auf(pg, "unplausibel")
        zeile = l.locator("li.pfli", has_text="Rasant")
        assert zeile.locator("select.isp").input_value() == "touringbicycle"         # Vorschlag bei 24 km/h
        zeile.locator("[data-isp]").click()
        expect(l.locator("li.pfli", has_text="Rasant")).to_have_count(0, timeout=TL)
        assert _tour(app, "Rasant")["sport"] == "touringbicycle"
        expect(_n(pg, "unplausibel")).to_have_text(str(_lage(app)[1]["unplausibel"]))
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_auffaellige_hoehe_einzeln_korrigieren(pw, app):
    assert _lage(app)[1]["hoehe"] == 1
    pg = _page(pw, app)
    try:
        ruf = []
        # das Geländemodell braucht das Netz: die Antwort der Korrektur wird hier gestellt, geprüft werden Knopf, Aufruf und Anzeige
        pg.route("**/versuchen", lambda r: (ruf.append(r.request.method), r.fulfill(json={"ok": True, "up_m": 80, "orig_up": 5000}))[1])
        _seite(pg, app)
        l = _auf(pg, "hoehe")
        expect(l.locator("[data-pfl-fixall]")).to_be_visible()
        expect(l.locator("li")).to_have_count(1)
        expect(l.locator("li")).to_contain_text("Steil")
        l.locator("li [data-fix]").click()
        expect(l.locator("li")).to_contain_text("korrigiert:", timeout=TL)
        expect(l.locator("li")).to_contain_text("vorher 5.000 m")
        assert ruf == ["POST"]
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_werkzeuge_kamerauhr_und_umbenennen_nach_regeln(pw, app):
    pg = _page(pw, app)
    try:
        _seite(pg, app)
        assert pg.locator("#dpfwp > h2").inner_text() == "Werkzeuge"
        expect(pg.locator('#dpfw .dpfr[data-w="kamerauhr"] .dpft')).to_have_text("Kamerauhr")
        expect(pg.locator('#dpfw .dpfr[data-w="umbenennen"] .dpft')).to_have_text("Umbenennen nach Regeln")
        k = _werkzeug(pg, "kamerauhr")
        expect(k).to_contain_text("Die Kamerauhr passt zu den Strecken der letzten Touren")
        u = _werkzeug(pg, "umbenennen")
        u.locator("#rn_q").fill("Gamma")
        u.locator("#rn_a").select_option("pre")
        u.locator("#rn_x").fill("Urlaub: ")
        u.locator("#rn_p").click()
        expect(u.locator("#rn_m")).to_have_text("2 Touren betroffen")
        expect(u.locator("#rn_l .r")).to_have_count(2)
        u.locator("#rn_go").click()
        box = pg.locator(".uibox")
        expect(box).to_contain_text("2 Touren umbenennen?")
        box.locator("button", has_text="Umbenennen").click()
        expect(u.locator("#rn_m")).to_have_text("Fertig.", timeout=TL)
        assert sorted(t["name"] for t in _req(app, "/api/tours") if "Gamma" in t["name"]) == ["Urlaub: Gamma Runde", "Urlaub: Gamma Tal"]
        # schließen und wieder öffnen
        pg.click('[data-dpf-w="kamerauhr"]')
        expect(pg.locator("#dpfw-kamerauhr")).to_be_hidden()
        assert pg.get_attribute('[data-dpf-w="kamerauhr"]', "aria-expanded") == "false"
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_direkte_adresse_oeffnet_die_zeile(pw, app):
    pg = _page(pw, app)
    try:
        _seite(pg, app, "#/admin?tab=pflege&p=umbenennen")
        expect(pg.locator('[data-dpf-w="umbenennen"]')).to_have_attribute("aria-expanded", "true", timeout=TL)
        expect(pg.locator("#rn_p")).to_be_visible(timeout=TL)
        pg.goto(app["url"] + "#/admin?tab=pflege&p=hoehe")                            # von derselben Seite aus (nur die Adresse ändert sich): die Seite baut sich neu auf
        expect(pg.locator('[data-dpf-ans="hoehe"]')).to_have_attribute("aria-expanded", "true", timeout=TL)
        expect(pg.locator("#dpfl-hoehe li")).to_have_count(1, timeout=TL)
        pg.wait_for_function("() => location.hash === '#/admin?tab=pflege'", timeout=TL)   # die Kennung wirkt einmal; danach steht die normale Adresse des Reiters da
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


# ------------------------------------------------------------------ Handy, hell/dunkel, vier Sprachen ------------------------------------------------------------------
@pytest.mark.parametrize("width,scheme,lang", [(390, "light", "de"), (390, "dark", "en"), (390, "dark", "fr"), (390, "light", "es"), (1280, "dark", "de"), (1280, "light", "fr")])
def test_layout_ohne_ueberlauf_tippflaechen_kontrast_und_sprache(pw, app, width, scheme, lang, tmp_path):
    pg = _page(pw, app, width=width, height=844 if width == 390 else 1000, scheme=scheme, lang=lang)
    try:
        pg.route("**/name-suggestions**", lambda r: r.fulfill(json={"suggestions": ["Monte Sirente – Val d’Arano – Rifugio Sebastiani – Lago della Duchessa", "Kurz"]}))
        _seite(pg, app)
        offen = [k["id"] for k in _lage(app)[0]["kategorien"] if k["liste"] and k["n"]]
        assert {"unplausibel", "namen", "hoehe", "region"} <= set(offen), offen
        for k in offen:
            _auf(pg, k)
        if "namen" in offen:
            pg.locator("#dpfl-namen [data-sug]").first.click()
            expect(pg.locator("#dpfl-namen .sugs .btn").first).to_be_visible(timeout=TL)
        for w in ("kamerauhr", "umbenennen", "ausgeblendet"):
            _werkzeug(pg, w)
        settled(pg)
        assert _no_hscroll(pg), pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
        for sel in ("#dpfp", "#dpfwp", "#dpfhp", "#dpfl-unplausibel", "#dpfl-namen", "#dpfw-umbenennen"):
            assert _im_fenster(pg, sel), sel
        # nichts ragt seitlich aus seiner Karte
        raus = pg.evaluate("""() => [...document.querySelectorAll('.atab[data-t=pflege] .gbody > .panel')].flatMap(c => { const R = c.getBoundingClientRect();
            return [...c.querySelectorAll('button, a, input, select, li, p, label')].filter(e => e.offsetParent && (e.getBoundingClientRect().right > R.right + 0.5 || e.getBoundingClientRect().left < R.left - 0.5))
              .map(e => e.tagName + ':' + (e.textContent || e.id).trim().slice(0, 30)); })""")
        assert raus == [], raus
        # Tippflächen: Knöpfe, Eingaben und die Links zu den Touren mindestens 44 px hoch
        klein = pg.evaluate("""() => [...document.querySelectorAll('.atab[data-t=pflege] .btn, .atab[data-t=pflege] .dpfl input:not([type=checkbox]), .atab[data-t=pflege] .dpfl select, .atab[data-t=pflege] .dpful li a')]
            .filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.tagName + ':' + (e.textContent || e.id).trim().slice(0, 30) + ':' + Math.round(e.getBoundingClientRect().height))""")
        assert klein == [], klein
        for sel in ("#dpfp > h2", "#dpf .dpfr .dpft", "#dpf .dpfr .dpfe", "#dpf .dpfstand .dpfsum", "#dpfl-unplausibel .pflwhy", "#dpfl-unplausibel li a", "#dpfw .dpfr .dpfe", "#dpfh p", "#dpf .dpffakt"):
            assert _contrast(pg, sel) >= 4.5, (sel, _contrast(pg, sel))
        if lang != "de":
            for sel in ("#dpfp", "#dpfwp", "#dpfhp"):
                assert pg.evaluate(SCAN, [sel, DE]) == [], sel
            # auch Platzhalter, Tooltips und aria-label sind übersetzt
            attr = pg.evaluate("""(re) => { const R = new RegExp(re, 'i'), out = [];
                document.querySelectorAll('.atab[data-t=pflege] [placeholder], .atab[data-t=pflege] [title], .atab[data-t=pflege] [aria-label]').forEach(e => ['placeholder', 'title', 'aria-label'].forEach(a => {
                  const v = e.getAttribute(a); if (v && (R.test(v) || /^(Text [/] Suchen|Ersetzen durch|Name enthält …|Sportart|Gebiet|Regel)$/.test(v))) out.push(a + '=' + v); }));
                return [...new Set(out)]; }""", DE)
            assert attr == [], attr
            assert pg.locator("#atabs button.on").inner_text() == {"en": "Data & care", "fr": "Données et entretien", "es": "Datos y mantenimiento"}[lang]
            assert pg.locator("#dpfwp > h2").inner_text() == {"en": "Tools", "fr": "Outils", "es": "Herramientas"}[lang]
            assert pg.locator('#dpf .dpfr[data-k="duplikate"] .dpft').inner_text() == {"en": "Possible duplicate tours", "fr": "Parcours en double possibles", "es": "Posibles rutas duplicadas"}[lang]
        pg.screenshot(path=str(tmp_path / f"pflege-{width}-{scheme}-{lang}.png"), full_page=True)
        _shot(pg, f"396-pflege-{width}-{scheme}-{lang}.png")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_loesch_dialog_am_handy_im_fenster(pw, app):
    pg = _page(pw, app, width=390, height=844, scheme="dark")
    try:
        _seite(pg, app)
        l = _auf(pg, "unplausibel")
        l.locator("[data-idel]").first.click()
        box = pg.locator(".uibox")
        expect(box).to_be_visible(timeout=TL)
        expect(box.locator("#dok")).to_have_text("Löschen")
        quiet(pg)
        assert _im_fenster(pg, ".uibox") and _no_hscroll(pg)
        box.locator("#dx").click()
        expect(box).to_have_count(0)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
