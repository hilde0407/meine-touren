"""3.102.0 – „Eigener Wanderführer“ in der Oberfläche (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Geprüft: Assistent (Region, Sportart, Mindestbewertung, Vorschlagsliste nach Bewertung, abwählen, weitere Tour per Suche, Buchname-Vorschlag, Ordner), das fertige Buch wie jedes andere
(Fortschritt „gewandert“, Beschreibung aus Notiz und Eckdaten, Bilder aus den Tourfotos), „Neue Touren hinzufügen …“, Foto-Auswahl-Dialog, Bilder per Ziehen sortieren, Übersetzung,
kein Seitwärtsscrollen am Handy. Es wird nie auf eine feste Zeit gewartet."""
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T, quiet  # noqa: E402
from tests.test_tourseite_ui import _wait  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, json; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from pathlib import Path
from app import db, routes
from PIL import Image
db.init()
T0 = 1_740_000_000
tmp = Path(%(tmp)r); tmp.mkdir(parents=True, exist_ok=True)
def tour(tid, name, ts, stars, sport="hike", lat=49.3, lng=7.9, note=None, state=None, fotos=0):
    lat += (ord(tid[0]) - 97) * 0.02
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (tid, name, sport, ts, ts + 9000, 9500, 9000, 310, 310, lat, lng, "x", "komoot"))
    if stars: db.execute("INSERT INTO tour_rating(id,stars) VALUES(?,?)", (tid, stars))
    if note: db.execute("INSERT INTO tour_notes(id,note) VALUES(?,?)", (tid, note))
    if state: db.execute("INSERT INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,?)", (tid, state[0], state[1], "", "", 1))
    routes.store(tid, [(lat + j * 0.0005, lng + j * 0.0004, 500 + j, j * 30000) for j in range(80)])
    for k in range(fotos):
        f = tmp / f"{tid}-{k}.jpg"
        Image.new("RGB", (800, 600), (20 + 25 * k, 90, 140)).save(f, "JPEG")
        db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,dated,rating) VALUES(?,?,?,?,?,1,?)", (str(f), 1.0, f.stat().st_size, ts + 60 * (k + 1), tid, 5 if k == 2 else None))
if %(erst)s:
    st = ("Deutschland", "Rheinland-Pfalz")
    tour("a", "Hauptrunde Dahn", T0 + 100, 5, note="Schöner Rundweg mit Aussicht.", state=st, fotos=8)
    tour("b", "Felsenpfad", T0 + 200, 5, state=st, fotos=2)
    tour("c", "Weinsteig", T0 + 300, 4, state=st)
    tour("d", "Burgenweg", T0 + 400, 4, state=st)
    tour("e", "Kurze Runde", T0 + 500, 3, state=st)
    tour("f", "Rad im Wald", T0 + 600, 5, sport="racebike", state=st)
    tour("g", "Saarschleife", T0 + 700, 5, lat=49.5, lng=6.9, state=("Deutschland", "Saarland"))
else:
    tour("h", "Neu entdeckt", T0 + 9000, 5, state=("Deutschland", "Rheinland-Pfalz"), fotos=1)
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


def _seed(env, tmp, data, erst):
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data), "tmp": str(tmp / "fotos"), "erst": "True" if erst else "False"}],
                         capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wfe3102")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    _seed(env, tmp, data, True)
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


def _page(pw, app, width=1280, scheme="light", lang="de", hash_="#/wanderfuehrer", wait="#gfeig"):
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


def _dialog(pg):
    return pg.locator(".uibox").last


def _zeilen(d):
    return d.locator("#gfel .gfer")


def _namen(d):
    return d.locator("#gfel .gfer b").all_inner_texts()


def _oeffnen(pg):
    pg.locator("#gfeig").click()
    d = _dialog(pg)
    expect(d.locator("h2")).to_have_text("Eigenen Wanderführer anlegen", timeout=T)
    pg.wait_for_function("() => document.querySelector('#gfel') && !document.querySelector('#gfel').hasAttribute('aria-busy')", timeout=T)
    return d


def _buch(pg, name):
    return pg.locator("details.gfb", has=pg.locator(".gfname", has_text=name)).first


@pytest.mark.parametrize("width,scheme,name", [(390, "light", "Beste Wandern 390"), (1280, "dark", "Beste Wandern 1280")])
def test_assistent_legt_normales_buch_an(pw, app, width, scheme, name):
    pg = _page(pw, app, width, scheme)
    try:
        expect(pg.locator("#gfeig")).to_have_text("Eigenen Wanderführer anlegen …")
        d = _oeffnen(pg)
        # Vorgabe: alle Regionen, alle Sportarten, ab 4 Sternen -> Bewertung absteigend, dann neueste zuerst
        assert d.locator("#gfemin").input_value() == "4"
        assert _namen(d) == ["Saarschleife", "Rad im Wald", "Felsenpfad", "Hauptrunde Dahn", "Burgenweg", "Weinsteig"]
        d.locator("#gfergn").select_option("g:pfaelzerwald")
        d.locator("#gfesp").select_option("hike")
        pg.wait_for_function("() => document.querySelectorAll('#gfel .gfer').length === 4", timeout=T)
        assert _namen(d) == ["Felsenpfad", "Hauptrunde Dahn", "Burgenweg", "Weinsteig"]
        expect(d.locator("#gfecnt")).to_have_text("4 von 4 gewählt")
        assert d.locator("#gfenm").input_value() == "Beste Wandern – Pfälzerwald"                       # Vorschlag für den Buchnamen
        expect(_zeilen(d).nth(1).locator("small")).to_contain_text("★★★★★")
        expect(_zeilen(d).nth(1).locator("small")).to_contain_text("mit Notiz")
        expect(_zeilen(d).nth(1).locator("small")).to_contain_text("8 Fotos")
        # abwählen
        _zeilen(d).nth(3).locator("input").uncheck()
        expect(d.locator("#gfecnt")).to_have_text("3 von 4 gewählt")
        # Mindestbewertung senken: Liste wächst, „Weinsteig“ bleibt abgewählt? (neue Auswahl nach Kriterienwechsel: alles gewählt)
        d.locator("#gfemin").select_option("3")
        pg.wait_for_function("() => document.querySelectorAll('#gfel .gfer').length === 5", timeout=T)
        d.locator("#gfemin").select_option("4")
        pg.wait_for_function("() => document.querySelectorAll('#gfel .gfer').length === 4", timeout=T)
        expect(d.locator("#gfecnt")).to_have_text("4 von 4 gewählt")
        # Buchname und Ordner
        d.locator("#gfenm").fill(name)
        d.locator("#gfeor").select_option("\u0001")
        expect(d.locator("#gfenl")).to_be_visible()
        expect(d.locator("#gfego")).to_be_disabled()                                                    # neuer Ordner braucht einen Namen
        d.locator("#gfenn").fill("Eigene Führer")
        expect(d.locator("#gfego")).to_be_enabled()
        _ohne_scroll(pg)
        d.locator("#gfego").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        pg.wait_for_selector("details.gfb[open] .gfrows .gfr", timeout=T)                              # das neue Buch ist aufgeklappt
        expect(pg.locator("#gfmsg")).to_contain_text(f"Wanderführer „{name}“ angelegt", timeout=T)
        buch = _buch(pg, name)
        expect(buch.locator(".gfn")).to_have_text("4 von 4 gewandert")                                  # alle Touren sind eigene Touren: Fortschritt voll
        expect(buch.locator(".gfring")).to_be_visible()
        expect(pg.locator(".gfoh", has_text="Eigene Führer")).to_be_visible()
        expect(buch.locator(".gfeai")).to_contain_text("Pfälzerwald")
        expect(buch.locator(".gfeneu")).to_be_visible()
        zeilen = buch.locator(".gfrows .gfr")
        assert zeilen.locator("span[translate=no]").all_inner_texts()[:4] == ["Felsenpfad", "Hauptrunde Dahn", "Burgenweg", "Weinsteig"]
        # Beschreibung aus Notiz und Eckdaten, Bilder aus den Tourfotos
        z = zeilen.filter(has_text="Hauptrunde Dahn").first
        z.locator(".gfbs").click()
        p = z.locator("xpath=following-sibling::div[contains(@class,'gfdw')][1]")
        expect(p.locator(".gfdintro")).to_contain_text("Strecke: 9,5 km | Aufstieg: 310 m | Dauer: 2:30 h | Bewertung: 5 von 5 Sternen", timeout=T)
        expect(p.locator(".gfdintro")).to_contain_text("Schöner Rundweg mit Aussicht.")
        expect(p.locator(".gfth")).to_have_count(6)
        expect(p.locator(".gfchg")).to_have_count(0)                                                    # unverändert: kein „von dir geändert“
        _ohne_scroll(pg)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_weitere_tour_per_suche_und_vorhandener_name(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        d = _oeffnen(pg)
        d.locator("#gfergn").select_option("s|Deutschland|Saarland")
        pg.wait_for_function("() => document.querySelectorAll('#gfel .gfer').length === 1", timeout=T)
        assert _namen(d) == ["Saarschleife"]
        d.locator("#gfeplus").click()
        w = _dialog(pg)
        expect(w.locator("h2")).to_have_text("Weitere Tour hinzufügen", timeout=T)
        pg.wait_for_function("() => document.querySelectorAll('#gfewl .gfer').length > 0", timeout=T)
        assert "Saarschleife" not in w.locator("#gfewl .gfer b").all_inner_texts()                    # schon in der Liste
        w.locator("#gfewq").fill("kurze")
        pg.wait_for_function("() => document.querySelectorAll('#gfewl .gfer').length === 1", timeout=T)
        w.locator("#gfewl .gfer input").check()
        expect(w.locator("#gfewok")).to_have_text("1 hinzufügen")
        _ohne_scroll(pg)
        w.locator("#gfewok").click()
        d = _dialog(pg)
        expect(_zeilen(d)).to_have_count(2, timeout=T)
        expect(_zeilen(d).filter(has_text="Kurze Runde").locator("small")).to_contain_text("zusätzlich")
        expect(_zeilen(d).filter(has_text="Kurze Runde").locator("input")).to_be_checked()
        expect(d.locator("#gfecnt")).to_have_text("2 von 2 gewählt")
        # ein vorhandener Buchname wird mit verständlicher Meldung abgelehnt, nichts geht verloren
        d.locator("#gfenm").fill("beste wandern 390")
        d.locator("#gfego").click()
        expect(d.locator("#gfeerr")).to_contain_text("gibt es schon", timeout=T)
        expect(d.locator("#gfego")).to_be_enabled()
        d.locator("#gfenm").fill("Saar und Eifel")
        d.locator("#gfego").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        expect(_buch(pg, "Saar und Eifel").locator(".gfn")).to_have_text("2 von 2 gewandert", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_keine_treffer_zeigt_hinweis_und_sperrt_anlegen(pw, app):
    pg = _page(pw, app, 390, "dark")
    try:
        d = _oeffnen(pg)
        d.locator("#gfergn").select_option("s|Deutschland|Saarland")
        d.locator("#gfesp").select_option("racebike")
        pg.wait_for_function("() => document.querySelector('.gfenone')", timeout=T)
        expect(d.locator(".gfenone")).to_contain_text("Keine Tour passt")
        expect(d.locator("#gfego")).to_be_disabled()
        _ohne_scroll(pg)
        d.locator("[data-x]").click()
        expect(pg.locator(".uibox")).to_have_count(0)
    finally:
        pg.b_.close()


def test_mehrere_sportarten_im_assistenten(pw, app):
    pg = _page(pw, app, 1280, "light")
    try:
        d = _oeffnen(pg)
        d.locator("#gfergn").select_option("g:pfaelzerwald")
        d.locator("#gfesp").select_option("__pick")
        blatt = pg.locator(".spmultifen")
        expect(blatt).to_be_visible(timeout=T)
        blatt.locator(".flchip", has_text="Wandern").first.click()
        blatt.locator(".flchip", has_text="Rennrad").first.click()
        blatt.locator("[data-ok]").click()
        pg.wait_for_function("() => document.querySelectorAll('#gfel .gfer').length === 5", timeout=T)          # Wandern und Rennrad im Pfälzerwald, ab 4 Sternen
        assert d.locator("#gfenm").input_value() == "Beste Touren – Pfälzerwald"                                # mehrere Sportarten: „Touren“
        d.locator("[data-x]").click()
    finally:
        pg.b_.close()


def test_aktualisieren_neue_touren_hinzufuegen(pw, app):
    pg = _page(pw, app, 390, "light", wait="details.gfb")
    try:
        buch = _buch(pg, "Beste Wandern 390")
        if not buch.evaluate("e => e.open"):
            buch.locator("summary").click()
        expect(buch.locator(".gfrows .gfr").first).to_be_visible(timeout=T)
        buch.locator(".gfeneu").click()
        d = _dialog(pg)
        expect(d.locator("#gfenone")).to_have_text("Keine neuen Touren, die zur Auswahl passen.", timeout=T)        # nichts Neues seit dem Anlegen („Kurze Runde“ stand schon zur Wahl)
        d.get_by_role("button", name="Schließen").click()
        # eine neue, passende Tour kommt dazu
        _seed(app["env"], app["tmp"], app["data"], False)
        pg.reload()
        pg.wait_for_selector("details.gfb", timeout=T)
        quiet(pg, 3000)
        buch = _buch(pg, "Beste Wandern 390")
        if not buch.evaluate("e => e.open"):
            buch.locator("summary").click()
        buch.locator(".gfeneu").click()
        d = _dialog(pg)
        expect(d.locator("#gfel .gfer")).to_have_count(1, timeout=T)
        expect(d.locator("#gfel .gfer b")).to_have_text("Neu entdeckt")
        expect(d.locator("#gfecnt")).to_have_text("1 von 1 gewählt")
        expect(d.locator(".gfeai")).to_contain_text("Pfälzerwald")
        _ohne_scroll(pg)
        d.locator("#gfenok").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        expect(pg.locator("#gfmsg")).to_contain_text("1 Buchtour hinzugefügt", timeout=T)
        buch = _buch(pg, "Beste Wandern 390")
        expect(buch.locator(".gfn")).to_have_text("5 von 5 gewandert", timeout=T)
        assert "Neu entdeckt" in buch.locator(".gfrows .gfr span[translate=no]").all_inner_texts()
        # danach: nichts mehr neu; vorhandene Buchtouren sind unverändert
        buch.locator(".gfeneu").click()
        expect(_dialog(pg).locator("#gfenone")).to_be_visible(timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def _bearbeiten(pg, buch, titel):
    buch.locator(".gfrows .gfr", has=pg.locator("span[translate=no]", has_text=titel)).first.locator(".gfrm").click()
    pg.locator("[data-m=desc]").click()
    m = pg.locator(".uibox", has=pg.locator("#gfdta"))                                                  # bleibt der Bearbeiten-Dialog, auch wenn ein zweiter Dialog darüber liegt
    expect(m.locator("#gfdta")).to_be_visible(timeout=T)
    return m


@pytest.mark.parametrize("width,scheme", [(390, "dark"), (1280, "light")])
def test_tourfotos_waehlen_und_bilder_ziehen(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme, wait="details.gfb")
    try:
        bname = f"Beste Wandern {width}"
        buch = _buch(pg, bname)
        if not buch.evaluate("e => e.open"):
            buch.locator("summary").click()
        expect(buch.locator(".gfrows .gfr").first).to_be_visible(timeout=T)
        m = _bearbeiten(pg, buch, "Hauptrunde Dahn")
        expect(m.locator(".gfbr")).to_have_count(6, timeout=T)
        assert m.locator("#gfdfoto").is_disabled()                                                      # voll: erst ein Bild entfernen
        # ein Bild entfernen, dann aus den Tourfotos ein anderes wählen
        m.locator(".gfbr").nth(5).locator("[data-a=del]").click()
        pg.locator(".uibox").last.get_by_role("button", name="Entfernen").click()
        expect(m.locator(".gfbr")).to_have_count(5, timeout=T)
        m.locator("#gfdfoto").click()
        f = _dialog(pg)
        expect(f.locator("h2")).to_have_text("Fotos der Tour wählen", timeout=T)
        expect(f.locator(".gfpf")).to_have_count(8, timeout=T)
        assert f.locator(".gfpf[data-schon]").count() == 5
        expect(f.locator("#gfpinfo")).to_have_text("0 von 1 möglichen Bildern gewählt")
        frei = f.locator(".gfpf:not([data-schon])")
        frei.first.click()
        expect(f.locator("#gfpinfo")).to_have_text("1 von 1 möglichen Bildern gewählt")
        assert frei.nth(1).is_disabled() and frei.nth(2).is_disabled()                                   # mehr als frei geht nicht
        _ohne_scroll(pg)
        f.locator("#gfpok").click()
        expect(m.locator(".gfbr")).to_have_count(6, timeout=T)
        pg.wait_for_function("() => document.querySelector('#gfdfoto').disabled", timeout=T)
        # Ziehen: das dritte Bild an den Anfang
        ids = lambda: pg.evaluate("() => [...document.querySelectorAll('.uibox .gfbr')].map(r => +r.dataset.id)")
        vor = ids()
        m.locator(".gfbr").nth(0).scroll_into_view_if_needed()
        griff = m.locator(".gfbr").nth(2).locator(".gfgrip")
        ziel = m.locator(".gfbr").nth(0).bounding_box()
        b = griff.bounding_box()
        pg.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(b["x"] + b["width"] / 2, ziel["y"] + 4, steps=8)
        pg.mouse.up()
        pg.wait_for_function("([a, c]) => { const r = [...document.querySelectorAll('.uibox .gfbr')].map(x => +x.dataset.id); return r[0] === c && r[1] === a; }", arg=[vor[0], vor[2]], timeout=T)
        nach = ids()
        assert nach[0] == vor[2] and nach[1:3] == [vor[0], vor[1]]
        expect(m.locator(".gfbr").first).to_contain_text("Bild 1 (Titelbild)")
        gid = pg.evaluate("n => GF.books.find(b => b.book === n).tours.find(t => t.title === 'Hauptrunde Dahn').id", bname)
        pg.wait_for_function("async ([g, ids]) => { const i = await (await fetch('/api/guides/tour/' + g + '/info')).json(); return JSON.stringify(i.bilder.map(b => b.id)) === JSON.stringify(ids); }", arg=[gid, nach], timeout=T)    # gespeichert
        _ohne_scroll(pg)
        m.locator("[data-x]").click()
        assert pg.errors == []
    finally:
        pg.b_.close()


@pytest.mark.parametrize("lang,titel,knopf,intro,min4", [
    ("en", "Create your own guide", "Create guide", "Choose a region, sport and minimum rating", "from ★★★★"),
    ("fr", "Créer votre propre guide", "Créer le guide", "Choisissez une région, un sport et une note minimale", "à partir de ★★★★"),
    ("es", "Crear tu propia guía", "Crear guía", "Elige una región, un deporte y una valoración mínima", "desde ★★★★"),
])
def test_uebersetzt_in_drei_sprachen(pw, app, lang, titel, knopf, intro, min4):
    pg = _page(pw, app, 390, "light", lang)
    try:
        expect(pg.locator("#gfeig")).to_contain_text(titel + " …")
        pg.locator("#gfeig").click()
        d = _dialog(pg)
        expect(d.locator("h2")).to_have_text(titel, timeout=T)
        pg.wait_for_function("() => document.querySelector('#gfel') && !document.querySelector('#gfel').hasAttribute('aria-busy')", timeout=T)
        expect(d.locator(".gfeintro")).to_contain_text(intro)
        expect(d.locator("#gfego")).to_have_text(knopf)
        expect(d.locator("#gfemin option[value='4']")).to_have_text(min4)
        txt = d.inner_text()
        for deutsch in ("Mindestbewertung", "Wanderführer anlegen", "Wähle Region", "Name des Buchs", "Weitere Tour hinzufügen"):
            assert deutsch not in txt, deutsch
        _ohne_scroll(pg)
        d.locator("#gfeplus").click()
        w = _dialog(pg)
        assert "Weitere Tour" not in w.inner_text() and "Tour suchen" not in (w.locator("#gfewq").get_attribute("placeholder") or "")
        w.locator("[data-x]").click()
        d.locator("[data-x]").click()
        assert pg.errors == []
    finally:
        pg.b_.close()
