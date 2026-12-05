"""3.101.0 – Wanderführer: Beschreibung und Bilder der Buchtouren in der Oberfläche (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch und Englisch).
Geprüft: Knopf „Beschreibung“ in der Zeile, aufklappbarer Abschnitt (Abschnitte einklappbar, Quellen immer sichtbar, Hinweis GPX gilt), Bild vergrößern (Vorheriges/Nächstes),
Suche findet Beschreibungstexte, Bearbeiten (Text speichern, „von dir geändert“, Wiederherstellen nur auf Knopf mit Rückfrage), Bilder hinzufügen/Reihenfolge/entfernen,
Link der Tourseite öffnet die Beschreibung, Betrachter ohne Bearbeiten, kein Seitwärtsscrollen am Handy. Es wird nie auf eine feste Zeit gewartet."""
import io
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

TEXT = """01 – Seenrunde mit Gipfelblick
Nr. (Reihenfolge): 01

Länge: 8,0 km | Aufstieg: 137 m
Die Runde führt am Lindenweiher entlang und endet mit weitem Blick.

WEITERE ANGABEN VON BEISPIEL.DE (abgerufen am 04.12.2026)
Schwierigkeit: mittel | Beste Jahreszeit: Frühling

TIPPS UND BESONDERHEITEN
- Rast an der Quelle
- Badesachen mitnehmen

START UND ANREISE (laut Broschüre)
Parken: Wanderparkplatz am Weiher

QUELLEN
- Tourenseite: https://example.org/seenrunde (abgerufen am 04.12.2026)
"""

SEED = r"""
import sys, os, math, json, io; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, config, routes, wf_beschreibung as wb
from PIL import Image
db.init()
config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
def loop(lat0=48.0, lng0=11.0, r=0.01, n=120):
    return [(lat0 + r * math.sin(2 * math.pi * i / (n - 1)), lng0 + r * (1 - math.cos(2 * math.pi * i / (n - 1))), 500.0, i * 40000) for i in range(n)]
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES(?,?,?,?,?,?,?,?,?,'t','komoot')", ("z1", "Meine Runde am See", "hike", 1750000000, 1750003600, 6000, 3600, 200, 200))
routes.store("z1", loop())
def jpg(color):
    b = io.BytesIO(); Image.new("RGB", (640, 420), color).save(b, "JPEG"); return b.getvalue()
def buch(book, title, text, n_img, **kw):
    gid = db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, title, json.dumps([[a, c, d] for a, c, d, _ in loop(**kw)]), 6.0, 200))
    wb.fuelle(gid, text, [jpg((40 + 60 * k, 100, 160)) for k in range(n_img)])
    return gid
buch("Rother Beispielland", "Seenrunde mit Gipfelblick", %(text)r, 3)
buch("Rother Beispielland", "Waldrunde ohne Text", None, 0, lat0=49.0)
buch("Rother Beispielland", "Wiesenpfad", "Nur ein kurzer Fließtext mit Kirschblüten.", 0, lat0=50.0)
wb.buchtext_fuellen("Rother Beispielland", "Beispielland – Wanderführer\n\nQUELLEN\nDas Buch.")
"""
LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wfb3101")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data), "text": TEXT}], capture_output=True, text=True, cwd=ROOT, env=env)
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


def _page(pw, app, width=1280, scheme="light", lang="de", hash_="#/wanderfuehrer", wait=".gfb"):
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


def _buch_auf(pg):
    d = pg.locator("details.gfb").first
    if not d.evaluate("e => e.open"):
        d.locator("summary").click()
    expect(d.locator(".gfrows .gfr").first).to_be_visible(timeout=T)
    return d


def _zeile(pg, titel):
    return pg.locator(".gfr", has=pg.locator("span[translate=no]", has_text=titel)).first


def _panel(pg, titel):
    z = _zeile(pg, titel)
    return z.locator("xpath=following-sibling::div[contains(@class,'gfdw')][1]")


def _ohne_scroll(pg):
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def _png(farbe=(200, 60, 60)):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (500, 300), farbe).save(b, "PNG")
    return b.getvalue()


@pytest.mark.parametrize("width,scheme", [(1280, "light"), (390, "light"), (390, "dark"), (1280, "dark")])
def test_beschreibung_zeigen_abschnitte_quellen_und_bilder(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        _buch_auf(pg)
        # Knopf nur, wo es Text oder Bilder gibt
        assert _zeile(pg, "Seenrunde").locator(".gfbs").count() == 1 and _zeile(pg, "Wiesenpfad").locator(".gfbs").count() == 1
        assert _zeile(pg, "Waldrunde").locator(".gfbs").count() == 0
        bt = _zeile(pg, "Seenrunde").locator(".gfbs")
        expect(bt).to_have_attribute("aria-expanded", "false")
        p = _panel(pg, "Seenrunde")
        expect(p).to_be_hidden()
        bt.click()
        expect(bt).to_have_attribute("aria-expanded", "true")
        expect(p.locator(".gfdbody")).to_be_visible(timeout=T)
        # Einstieg sichtbar, Abschnitte zu, Quellen immer offen; Kopfzeile mit Nummer entfällt
        expect(p.locator(".gfdintro")).to_contain_text("Die Runde führt am Lindenweiher")
        expect(p.locator(".gfdintro")).not_to_contain_text("01 – Seenrunde")
        sums = p.locator("details.gfds > summary")
        assert sums.all_inner_texts() == ["Weitere Angaben von beispiel.de (abgerufen am 04.12.2026)", "Tipps und Besonderheiten", "Start und Anreise (laut Broschüre)"]
        assert p.locator("details.gfds[open]").count() == 0
        expect(p.locator(".gfdq")).to_be_visible()
        expect(p.locator(".gfdq a")).to_have_attribute("href", "https://example.org/seenrunde")
        expect(p.locator(".gfdq a")).to_have_attribute("rel", "noopener noreferrer")
        expect(p.locator("details.gfds").nth(1).locator(".gfdt")).to_be_hidden()
        sums.nth(1).click()
        expect(p.locator("details.gfds").nth(1).locator(".gfdt")).to_contain_text("Badesachen mitnehmen")
        # Hinweis: GPX gilt, nur privat
        expect(p.locator(".gfdnote")).to_contain_text("GPX-Datei")
        expect(p.locator(".gfdnote")).to_contain_text("privaten Gebrauch")
        # Bilder: drei Knöpfe, erstes groß, alle geladen
        assert p.locator(".gfth").count() == 3
        pg.wait_for_function("(sel) => [...document.querySelectorAll(sel)].every(i => i.complete && i.naturalWidth > 0)", arg=".gfth img", timeout=T)
        ph = p.locator(".gfth").first.bounding_box()
        assert ph["width"] >= 44 and p.locator(".gfth").nth(1).bounding_box()["width"] >= 44
        _ohne_scroll(pg)
        # zuklappen
        bt.click()
        expect(p).to_be_hidden()
        expect(bt).to_have_attribute("aria-expanded", "false")
        # nur Fließtext ohne Überschriften: ganzer Text
        _zeile(pg, "Wiesenpfad").locator(".gfbs").click()
        expect(_panel(pg, "Wiesenpfad").locator(".gfdintro")).to_have_text("Nur ein kurzer Fließtext mit Kirschblüten.", timeout=T)
        assert _panel(pg, "Wiesenpfad").locator(".gfth").count() == 0 and _panel(pg, "Wiesenpfad").locator("details.gfds").count() == 0
        assert pg.errors == []
    finally:
        pg.b_.close()


@pytest.mark.parametrize("width", [1280, 390])
def test_bild_vergroessern_und_blaettern(pw, app, width):
    pg = _page(pw, app, width)
    try:
        _buch_auf(pg)
        _zeile(pg, "Seenrunde").locator(".gfbs").click()
        p = _panel(pg, "Seenrunde")
        p.locator(".gfth").first.click()
        m = pg.locator(".uibox")
        expect(m.locator(".gfbig img")).to_be_visible(timeout=T)
        expect(m.locator(".gfbn")).to_have_text("Bild 1 von 3")
        pg.wait_for_function("() => { const i = document.querySelector('.gfbig img'); return i.complete && i.naturalWidth > 0; }", timeout=T)
        box = m.locator(".gfbig img").bounding_box()
        assert box["width"] <= width and box["width"] > 100
        s1 = m.locator(".gfbig img").get_attribute("src")
        m.locator("[data-n]").click()
        expect(m.locator(".gfbn")).to_have_text("Bild 2 von 3")
        assert m.locator(".gfbig img").get_attribute("src") != s1
        m.locator("[data-p]").click()
        m.locator("[data-p]").click()
        expect(m.locator(".gfbn")).to_have_text("Bild 3 von 3")                                   # von vorn nach hinten herum
        pg.keyboard.press("ArrowRight")
        expect(m.locator(".gfbn")).to_have_text("Bild 1 von 3")
        _ohne_scroll(pg)
        m.locator("[data-x]").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_suche_findet_beschreibungstexte(pw, app):
    pg = _page(pw, app, 390)
    try:
        pg.fill("#gfq", "kirschbluten")                                                             # ohne Akzent, klein
        z = _zeile(pg, "Wiesenpfad")
        expect(z).to_be_visible(timeout=T)
        expect(z.locator(".gftd")).to_have_text("Treffer in der Beschreibung")
        expect(pg.locator(".gfr")).to_have_count(1)
        pg.fill("#gfq", "Lindenweiher")
        expect(_zeile(pg, "Seenrunde")).to_be_visible(timeout=T)
        expect(pg.locator(".gfr")).to_have_count(1)
        pg.fill("#gfq", "Waldrunde")                                                                # Titeltreffer wie bisher, ohne Hinweis
        expect(_zeile(pg, "Waldrunde")).to_be_visible(timeout=T)
        expect(pg.locator(".gftd")).to_have_count(0)
        pg.fill("#gfq", "gibtesgarnicht")
        expect(pg.locator("#gfl")).to_contain_text("passt zu", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_buchbeschreibung_einklappbar(pw, app):
    pg = _page(pw, app, 390)
    try:
        d = _buch_auf(pg)
        bi = d.locator("details.gfbi2")
        expect(bi.locator(".gfbib")).to_be_hidden()
        bi.locator("summary").click()
        expect(bi.locator(".gfbib")).to_contain_text("Beispielland – Wanderführer", timeout=T)
        expect(bi.locator(".gfdq")).to_be_visible()
        _ohne_scroll(pg)
    finally:
        pg.b_.close()


@pytest.mark.parametrize("width,scheme", [(390, "light"), (1280, "dark")])
def test_bearbeiten_speichern_wiederherstellen_und_bilder(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        _buch_auf(pg)
        z = _zeile(pg, "Waldrunde")
        z.locator(".gfrm").click()
        pg.locator("[data-m=desc]").click()
        m = pg.locator(".uibox")
        expect(m.locator("#gfdta")).to_be_visible(timeout=T)
        expect(m.locator("#gfdrest")).to_be_hidden()                                              # kein Import-Stand: nichts wiederherzustellen
        m.locator("#gfdta").fill("Mein eigener Text zur Waldrunde.\n\nQUELLEN\nMeine Notizen")
        m.locator("#gfdsave").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        # Zeile hat jetzt den Knopf; Text steht da und ist als „von dir geändert“ gekennzeichnet
        bt = _zeile(pg, "Waldrunde").locator(".gfbs")
        expect(bt).to_be_visible(timeout=T)
        bt.click()
        p = _panel(pg, "Waldrunde")
        expect(p.locator(".gfdintro")).to_have_text("Mein eigener Text zur Waldrunde.", timeout=T)
        expect(p.locator(".gfchg")).to_have_text("von dir geändert")
        _ohne_scroll(pg)
        # Seenrunde: Text ändern, Wiederherstellen nur auf Knopf (mit Rückfrage)
        _zeile(pg, "Seenrunde").locator(".gfbs").click()
        pe = _panel(pg, "Seenrunde")
        pe.locator(".gfdedit").click()
        expect(pg.locator("#gfdta")).to_be_visible(timeout=T)
        orig = pg.locator("#gfdta").input_value()
        assert "Lindenweiher" in orig
        pg.locator("#gfdta").fill("Ganz anders")
        pg.locator("#gfdsave").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        pe = _panel(pg, "Seenrunde")
        expect(pe.locator(".gfdintro")).to_have_text("Ganz anders", timeout=T)
        expect(pe.locator(".gfchg")).to_be_visible()
        pe.locator(".gfdedit").click()
        expect(pg.locator("#gfdrest")).to_be_visible(timeout=T)
        pg.locator("#gfdrest").click()
        expect(pg.locator(".uibox").last).to_contain_text("Deine Änderungen gehen verloren")
        pg.locator(".uibox").last.get_by_role("button", name="Abbrechen").click()                 # Abbrechen: nichts passiert
        assert pg.locator("#gfdta").input_value() == "Ganz anders"
        pg.locator("#gfdrest").click()
        pg.locator(".uibox").last.get_by_role("button", name="Wiederherstellen").click()
        pg.wait_for_function("() => document.querySelector('#gfdta') && document.querySelector('#gfdta').value.includes('Lindenweiher')", timeout=T)
        pg.locator("#gfdsave").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        pe = _panel(pg, "Seenrunde")
        expect(pe.locator(".gfdintro")).to_contain_text("Lindenweiher", timeout=T)
        expect(pe.locator(".gfchg")).to_have_count(0)
        # Bilder: hinzufügen, nach vorn schieben, entfernen (mit Rückfrage)
        pe.locator(".gfdedit").click()
        m = pg.locator(".uibox")
        expect(m.locator(".gfbr")).to_have_count(3, timeout=T)
        expect(m.locator(".gfbr").first).to_contain_text("Bild 1 (Titelbild)")
        for b in m.locator(".gfbr .ico").all():
            assert b.bounding_box()["width"] >= 44
        m.locator("#gfdfile").set_input_files({"name": "neu.png", "mimeType": "image/png", "buffer": _png()})
        expect(m.locator(".gfbr")).to_have_count(4, timeout=T)
        m.locator(".gfbr").nth(3).locator("[data-a=up]").click()
        pg.wait_for_function("() => document.querySelectorAll('.gfbr')[2] && !document.querySelectorAll('.gfbr')[3].querySelector('[data-a=down]:not([disabled])') ", timeout=T)
        m.locator(".gfbr").nth(0).locator("[data-a=del]").click()
        pg.locator(".uibox").last.get_by_role("button", name="Entfernen").click()
        expect(m.locator(".gfbr")).to_have_count(3, timeout=T)
        expect(m.locator(".gfbr").first.locator("[data-a=up]")).to_be_disabled()
        _ohne_scroll(pg)
        m.locator("[data-x]").click()
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        pg.wait_for_function("() => document.querySelectorAll('.gfdw[data-t] .gfth').length === 3", timeout=T)      # der offene Abschnitt zeigt die neue Liste
        # Server-Zustand: gleiche Reihenfolge
        ids = pg.evaluate("async () => { const g = GF.books[0].tours.find(t => t.title.startsWith('Seenrunde')); const i = await api('/api/guides/tour/' + g.id + '/info'); return i.bilder.length; }")
        assert ids == 3 and pg.errors == []
    finally:
        pg.b_.close()


def test_link_der_tourseite_oeffnet_beschreibung(pw, app):
    pg = _page(pw, app, 390, hash_="#/tour/z1", wait="#imbuch")
    try:
        href = pg.locator("#imbuch a").first.get_attribute("href")
        assert "wt=" in href and "wq=" in href
        pg.locator("#imbuch a").first.click()
        pg.wait_for_function("() => location.hash.startsWith('#/wanderfuehrer')", timeout=T)
        p = pg.locator(".gfdw:not([hidden])")
        expect(p).to_have_count(1, timeout=T)
        expect(p.locator(".gfdintro")).to_contain_text("Lindenweiher", timeout=T)
        expect(_zeile(pg, "Seenrunde").locator(".gfbs")).to_have_attribute("aria-expanded", "true")
        pg.wait_for_function("() => !location.hash.includes('wt=')", timeout=T)                  # nur einmal öffnen
        # Adresse mit wt direkt: Buch (und Ordner) werden geöffnet
        pg.goto(app["url"] + "/#/wanderfuehrer?wt=" + str(pg.evaluate("GF.books[0].tours[0].id")))
        pg.reload()
        pg.wait_for_selector(".gfdw:not([hidden]) .gfdbody", timeout=T)
        _ohne_scroll(pg)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_englisch_und_betrachter(pw, app):
    pg = _page(pw, app, 390, "dark", "en")
    try:
        _buch_auf(pg)
        _zeile(pg, "Seenrunde").locator(".gfbs").click()
        p = _panel(pg, "Seenrunde")
        expect(p.locator(".gfdnote")).to_contain_text("Track and ascent come from the GPX file", timeout=T)
        expect(p.locator(".gfdnote")).to_contain_text("private use")
        expect(p.locator(".gfdedit")).to_have_text("Edit description …")
        expect(pg.locator("#gfq")).to_have_attribute("placeholder", "Search book, guide tour, description or note")
        # Betrachter: keine Bearbeiten-Knöpfe, Anzeige bleibt
        pg.evaluate("ME.user = Object.assign({}, ME.user, {role: 'viewer'}); gfMount(document.querySelector('#gfx'), GF.books, new URLSearchParams(), GF.folders)")
        quiet(pg, 3000)
        _buch_auf(pg)
        expect(_panel(pg, "Seenrunde").locator(".gfdbody")).to_be_visible(timeout=T)                # geöffnete Beschreibungen bleiben beim Neuzeichnen offen
        assert _panel(pg, "Seenrunde").locator(".gfdedit").count() == 0 and pg.locator(".gfrm").count() == 0
        _ohne_scroll(pg)
        assert pg.errors == []
    finally:
        pg.b_.close()
