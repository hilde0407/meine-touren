"""3.103.0 – Wanderführer in der Oberfläche (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch, Englisch, Französisch, Spanisch).
Geprüft: kleine Sterne und Notiz-Symbol in der Zeile (mit Verknüpfung gilt die Tour, ohne die eigenen Felder), Notiz einklappbar, Bearbeiten im Dialog (eigene Felder und Tour),
Suche in der Notiz, Buch und deine Tour im Vergleich (nur mit sicheren Werten), Blatt „Einkehr“ (Suche, Filter Buch/Ordner, Link zur Buchtour, Hinweis), Übersetzung,
kein Seitwärtsscrollen am Handy. Es wird nie auf eine feste Zeit gewartet."""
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
db.execute("INSERT INTO tour_rating(id,stars) VALUES('a',3)")
db.execute("INSERT INTO tour_notes(id,note) VALUES('a','Notiz der Tour: Bus fährt selten')")
def g(book, title, lat, txt=None, stars=None, note=None):
    return db.execute("INSERT INTO guide_tours(book,title,pts,km,up,beschr,beschr_orig,beschr_edit,my_stars,my_note) VALUES(?,?,?,?,?,?,?,0,?,?)", (book, title, json.dumps(line(lat, 11.0)), 8.0, 250, txt, txt, stars, note))
g("Testbuch", "Alpha", 47.5, "01 – Alpha\nLänge: 8,2 km | Aufstieg: 250 m\nGehzeit: 2:30 h\n\nTIPPS\n- Aussicht\n\nEINKEHR UND RAST\n- Waldwirt am Parkplatz")
g("Testbuch", "Beta", 47.6, "Länge: 8 km\n\nEINKEHR UND RAST LAUT WEBSITE\n- Weinstube Beta", stars=4, note="Brunnen am Weg, Parkplatz früh voll")
g("Testbuch", "Gamma", 47.7, "Länge: 8 km\nLänge: 20 km\n\nTIPPS\n- Nur Aussicht")
g("Testbuch", "Epsilon", 47.8)
g("Zweitbuch", "Delta", 48.0, "EINKEHR / GASTGEBER AM WEG (laut Broschüre)\n- Gasthaus Rebstock, Hirzenach")
db.execute("INSERT OR IGNORE INTO guide_folders(k,name) VALUES(?,?)", ("rheinland", "Rheinland"))
db.execute("INSERT OR IGNORE INTO guide_book_folder(book,fk) VALUES(?,?)", ("Zweitbuch", "rheinland"))
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wfm3103")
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


def _buch(pg, name):
    return pg.locator("details.gfb", has=pg.locator(".gfname", has_text=name)).first


def _auf(pg, name):
    b = _buch(pg, name)
    if b.get_attribute("open") is None:
        b.locator("summary").first.click()
    pg.wait_for_selector(f"details.gfb[open]:has(.gfname:text-is('{name}')) .gfrows .gfr", timeout=T)
    return b


def _zeile(buch, titel):
    return buch.locator(".gfrows .gfr", has=buch.page.locator("span[translate=no]", has_text=titel)).filter(has=buch.page.locator(f"span[translate=no]:text-is('{titel}')")).first


def _panel(zeile, kind):
    return zeile.locator(f"xpath=following-sibling::div[contains(@class,'{kind}')][1]")


@pytest.mark.parametrize("width,scheme", [(390, "light"), (1280, "dark")])
def test_sterne_und_notiz_in_der_zeile(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        b = _auf(pg, "Testbuch")
        # Alpha ist gelaufen: die Tour gilt (3 Sterne, Notiz der Tour)
        a = _zeile(b, "Alpha")
        expect(a.locator(".gfms")).to_have_attribute("aria-label", "Meine Bewertung: 3 von 5 Sternen")
        expect(a.locator(".gfms .stars")).to_have_text("★★★")
        # Beta ohne Verknüpfung: eigene Felder
        be = _zeile(b, "Beta")
        expect(be.locator(".gfms .stars")).to_have_text("★★★★")
        # Gamma, Epsilon: nichts
        expect(_zeile(b, "Gamma").locator(".gfms")).to_have_count(0)
        expect(_zeile(b, "Gamma").locator(".gfnotb")).to_have_count(0)
        # Notiz einklappbar
        nb = be.locator(".gfnotb")
        expect(nb).to_have_attribute("aria-expanded", "false")
        nb.click()
        p = _panel(be, "gfnw")
        expect(p.locator(".gfnt")).to_have_text("Brunnen am Weg, Parkplatz früh voll", timeout=T)
        expect(nb).to_have_attribute("aria-expanded", "true")
        expect(p).to_contain_text("Deine Notiz zu dieser Buchtour. Sie steht nicht im Buch.")
        nb.click()
        expect(p).to_be_hidden()
        # mit Tour: Notiz der Tour und Verweis
        na = a.locator(".gfnotb")
        na.click()
        pa = _panel(a, "gfnw")
        expect(pa.locator(".gfnt")).to_have_text("Notiz der Tour: Bus fährt selten", timeout=T)
        expect(pa.locator("a")).to_have_text("Alpha gelaufen")
        # Stern-Farbe hat Kontrast zum Hintergrund (hell und dunkel)
        c = pg.evaluate("() => { const s = document.querySelector('.gfms .stars'); return [getComputedStyle(s).color, getComputedStyle(document.body).backgroundColor]; }")
        assert c[0] != c[1]
        # nichts läuft über den Rand, Zeile bleibt bedienbar
        _ohne_scroll(pg)
        box = be.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= width + 1
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_eigene_bewertung_bearbeiten_und_tour_bewertung(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        b = _auf(pg, "Testbuch")
        # ohne Verknüpfung: eigene Felder (Epsilon)
        e = _zeile(b, "Epsilon")
        e.locator(".gfrm").click()
        pg.locator(".slmenu [data-m=meine]").click()
        d = pg.locator(".uibox").last
        expect(d.locator("h2").first).to_have_text("Bewertung und Notiz", timeout=T)
        expect(d).to_contain_text("Deine eigene Bewertung und Notiz zu dieser Buchtour.")
        expect(d.locator("#gfmta")).to_have_attribute("placeholder", "z. B. Parkplatz früh voll")
        d.locator("#gfmst .st").nth(4).click()
        expect(d.locator("#gfmst .st.on")).to_have_count(5)
        d.locator("#gfmst .st").nth(4).click()                                         # derselbe Stern noch einmal: Bewertung weg
        expect(d.locator("#gfmst .st.on")).to_have_count(0)
        d.locator("#gfmst .st").nth(1).click()
        d.locator("#gfmta").fill("Parkplatz früh voll")
        _ohne_scroll(pg)
        d.locator("#gfmsave").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        expect(pg.locator("#gfmsg")).to_have_text("Bewertung und Notiz gespeichert", timeout=T)
        b = _auf(pg, "Testbuch")
        e = _zeile(b, "Epsilon")
        expect(e.locator(".gfms .stars")).to_have_text("★★", timeout=T)
        e.locator(".gfnotb").click()
        expect(_panel(e, "gfnw").locator(".gfnt")).to_have_text("Parkplatz früh voll", timeout=T)
        # Buchtext unberührt
        info = fetch_json(pg, "/api/guides/tour/%d/info" % int(e.get_attribute("data-t")))
        assert info["text"] == "" and info["geaendert"] is False
        # mit Verknüpfung (Alpha): ändert die Tour
        a = _zeile(b, "Alpha")
        a.locator(".gfrm").click()
        pg.locator(".slmenu [data-m=meine]").click()
        d = pg.locator(".uibox").last
        expect(d).to_contain_text("Diese Buchtour gehört zu deiner Tour.", timeout=T)
        expect(d.locator(".gfmtour")).to_have_text("Alpha gelaufen")
        expect(d.locator("#gfmst .st.on")).to_have_count(3)
        assert d.locator("#gfmta").input_value() == "Notiz der Tour: Bus fährt selten"
        d.locator("#gfmst .st").nth(4).click()
        d.locator("#gfmta").fill("Neu in der Tour")
        d.locator("#gfmsave").click()
        expect(pg.locator("#gfmsg")).to_have_text("Bewertung und Notiz gespeichert", timeout=T)
        m = fetch_json(pg, "/api/guides/tour/%d/meine" % int(a.get_attribute("data-t")))
        assert m["tour"] == "a" and m["sterne"] == 5 and m["notiz"] == "Neu in der Tour"
        assert {x["id"]: x for x in fetch_json(pg, "/api/tours")}["a"]["stars"] == 5                  # die Tourenliste zeigt dieselbe Bewertung
        b = _auf(pg, "Testbuch")
        expect(_zeile(b, "Alpha").locator(".gfms .stars")).to_have_text("★★★★★", timeout=T)
        assert pg.errors == []
    finally:
        fetch_json(pg, "/api/guides/tour/%d/meine" % int(_zeile(_buch(pg, "Testbuch"), "Alpha").get_attribute("data-t")), "POST", {"stars": 3, "note": "Notiz der Tour: Bus fährt selten"})      # Ausgangslage für die übrigen Tests
        pg.b_.close()


def test_suche_findet_die_notiz(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        pg.locator("#gfq").fill("brunnen")
        b = _buch(pg, "Testbuch")
        pg.wait_for_selector("details.gfb[open] .gfr .gftd", timeout=T)
        z = _zeile(b, "Beta")
        expect(z.locator(".gftd")).to_have_text("Treffer in der Notiz", timeout=T)
        expect(b.locator(".gfrows .gfr")).to_have_count(1)
        # Beschreibung bleibt Beschreibung
        pg.locator("#gfq").fill("weinstube")
        expect(_zeile(_buch(pg, "Testbuch"), "Beta").locator(".gftd")).to_have_text("Treffer in der Beschreibung", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_vergleich_buch_und_tour(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        b = _auf(pg, "Testbuch")
        a = _zeile(b, "Alpha")
        a.locator(".gfnotb").click()                                                    # Notiz und Beschreibung sind getrennte Abschnitte unter der Zeile
        expect(_panel(a, "gfnw").locator(".gfnt")).to_have_text("Notiz der Tour: Bus fährt selten", timeout=T)
        a.locator(".gfbs").click()
        p = _panel(a, "gfdw")
        v = p.locator(".gfsi")
        expect(v.locator("h4")).to_have_text("Buch und deine Tour im Vergleich", timeout=T)
        rows = v.locator("tbody tr")
        expect(rows).to_have_count(3)
        assert [r.locator("th").inner_text() for r in rows.all()] == ["Länge", "Aufstieg", "Dauer"]
        z = lambda i: [c.inner_text().replace(" ", " ") for c in rows.nth(i).locator("td").all()]
        assert z(0) == ["8,2 km", "9,0 km", "+10 %"]
        assert z(1) == ["250 m", "310 m", "+24 %"]
        assert z(2) == ["2:30 Std.", "2:30 Std.", "0 %"]
        expect(v).to_contain_text("Die Werte deiner Tour (GPX) gelten. Die Angaben aus dem Buch sind nur ein Hinweis.")
        expect(p.locator(".gfdbody")).to_contain_text("Waldwirt am Parkplatz")
        expect(_panel(a, "gfnw").locator(".gfsi")).to_have_count(0)
        expect(_panel(a, "gfnw").locator(".gfnt")).to_have_text("Notiz der Tour: Bus fährt selten")
        _ohne_scroll(pg)
        # widersprüchliche Angabe (Gamma ist nicht gelaufen) und nicht gelaufen: kein Vergleich
        g = _zeile(b, "Gamma")
        g.locator(".gfbs").click()
        expect(_panel(g, "gfdw").locator(".gfdbody")).to_be_visible(timeout=T)
        expect(_panel(g, "gfdw").locator(".gfsi")).to_have_count(0)
        # nur Anzeige: die Werte der Tour sind unverändert
        t = {x["id"]: x for x in fetch_json(pg, "/api/tours")}["a"]
        assert t["dist_m"] == 9000 and t["up_m"] == 310
        assert pg.errors == []
    finally:
        pg.b_.close()


@pytest.mark.parametrize("width,scheme", [(390, "light"), (1280, "dark")])
def test_einkehr_liste(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        expect(pg.locator("#gfek")).to_have_text("Einkehr …")
        pg.locator("#gfek").click()
        d = pg.locator(".uibox").last
        expect(d.locator("h2").first).to_have_text("Einkehr und Rast", timeout=T)
        expect(d).to_contain_text("Öffnungszeiten prüfen, Angaben aus dem Buch.")
        expect(d.locator(".gfei")).to_have_count(3, timeout=T)                           # Alpha, Beta, Delta (Gamma hat keine Einkehr)
        assert d.locator(".gfet").all_inner_texts() == ["Alpha", "Beta", "Delta"]
        expect(d.locator("#gfecnt")).to_have_text("3 Buchtouren")
        # Suche
        d.locator("#gfeq").fill("rebstock")
        expect(d.locator(".gfei")).to_have_count(1)
        expect(d.locator("#gfecnt")).to_have_text("1 Treffer")
        d.locator("#gfeq").fill("zzz")
        expect(d.locator(".gfenone")).to_have_text("Keine Einkehr zu „zzz“ gefunden.")
        d.locator("#gfeq").fill("")
        expect(d.locator(".gfei")).to_have_count(3)
        # Filter: Ordner und Buch
        d.locator("#gfef").select_option("f:Rheinland")
        assert d.locator(".gfet").all_inner_texts() == ["Delta"]
        d.locator("#gfef").select_option("b:Testbuch")
        assert d.locator(".gfet").all_inner_texts() == ["Alpha", "Beta"]
        d.locator("#gfef").select_option("")
        expect(d.locator(".gfei")).to_have_count(3)
        expect(d.locator(".gfei").nth(2)).to_contain_text("Zweitbuch · Rheinland")
        _ohne_scroll(pg)
        # Link zur Buchtour: Sheet zu, Buch auf, Zeile markiert, Beschreibung offen
        d.locator(".gfet", has_text="Delta").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        pg.wait_for_selector(".gfr.gfziel", timeout=T)
        expect(pg.locator(".gfr.gfziel")).to_contain_text("Delta")
        expect(pg.locator(".gfdw:not([hidden]) .gfdbody")).to_contain_text("Gasthaus Rebstock", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_einkehr_link_setzt_filter_zurueck(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        pg.locator("[data-gff=gewandert]").click()                                       # „Gewandert“ blendet Delta aus
        pg.locator("#gfek").click()
        d = pg.locator(".uibox").last
        d.locator(".gfet", has_text="Beta").click()
        pg.wait_for_selector(".gfr.gfziel", timeout=T)
        expect(pg.locator("[data-gff='']")).to_have_attribute("aria-pressed", "true")
        expect(pg.locator(".gfr.gfziel")).to_contain_text("Beta")
    finally:
        pg.b_.close()


LANGS = {
    "en": {"ek": "Food and rest …", "h": "Food and rest stops", "hint": "Check opening hours; the details are from the book.", "star": "My rating: 3 of 5 stars", "menu": "Edit rating and note …",
           "dlg": "Rating and note", "vgl": "Book and your tour compared", "cols": ["According to the book", "Your tour", "Difference"], "ph": "Search book, guide tour, description or note"},
    "fr": {"ek": "Restauration et pauses …", "h": "Restauration et haltes", "hint": "Vérifiez les horaires d’ouverture ; indications tirées du livre.", "star": "Mon évaluation : 3 sur 5 étoiles", "menu": "Modifier l’évaluation et la note …",
           "dlg": "Évaluation et note", "vgl": "Le livre et votre parcours comparés", "cols": ["Selon le livre", "Votre parcours", "Écart"], "ph": "Rechercher un livre, un parcours, une description ou une note"},
    "es": {"ek": "Comida y descanso …", "h": "Comida y descanso", "hint": "Comprueba los horarios de apertura; datos tomados del libro.", "star": "Mi valoración: 3 de 5 estrellas", "menu": "Editar valoración y nota …",
           "dlg": "Valoración y nota", "vgl": "El libro y tu ruta, comparados", "cols": ["Según el libro", "Tu ruta", "Diferencia"], "ph": "Buscar libro, ruta, descripción o nota"},
}


@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_uebersetzung(pw, app, lang):
    L = LANGS[lang]
    pg = _page(pw, app, 390, "light", lang)
    try:
        expect(pg.locator("#gfek")).to_have_text(L["ek"])
        expect(pg.locator("#gfq")).to_have_attribute("placeholder", L["ph"])
        b = _auf(pg, "Testbuch")
        a = _zeile(b, "Alpha")
        expect(a.locator(".gfms")).to_have_attribute("aria-label", L["star"])
        a.locator(".gfbs").click()
        v = _panel(a, "gfdw").locator(".gfsi")
        expect(v.locator("h4")).to_have_text(L["vgl"], timeout=T)
        assert v.locator("thead th").all_inner_texts() == L["cols"]
        a.locator(".gfrm").click()
        expect(pg.locator(".slmenu [data-m=meine]")).to_contain_text(L["menu"])
        pg.locator(".slmenu [data-m=meine]").click()
        d = pg.locator(".uibox").last
        expect(d.locator("h2").first).to_have_text(L["dlg"], timeout=T)
        d.locator("[data-x]").click()
        pg.locator("#gfek").click()
        d = pg.locator(".uibox").last
        expect(d.locator("h2").first).to_have_text(L["h"], timeout=T)
        expect(d).to_contain_text(L["hint"])
        # keine deutschen Reste in den Beschriftungen der Blätter (Namen und Texte aus Büchern bleiben, wie sie sind)
        txt = d.evaluate("(b) => { const c = b.cloneNode(true); c.querySelector('#gfel').remove(); return c.innerText; }")
        for w in ("Einkehr", "Öffnungszeiten", "Buchtouren", "suchen", "Schließen", "Bücher", "Ordner"):
            assert w not in txt, (lang, w, txt[:300])
        assert pg.errors == []
    finally:
        pg.b_.close()
