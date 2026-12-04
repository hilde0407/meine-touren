"""3.100.1 – Wanderführer: Ordner lassen sich ein- und ausklappen (Browser, Chromium; 390 und 1280 px, hell/dunkel).
Fehler davor: `.gfoc{display:flex}` schlug das Attribut `hidden`; der Pfeil zeigte „zu“, die Bücher blieben sichtbar.
Geprüft: Klick und Tastatur (Enter/Leertaste, Fokus bleibt, aria-expanded), Pfeil = Zustand, Stift/Papierkorb klappen nicht, Zustand bleibt nach Verschieben,
Suche/Filter (Treffer nie unsichtbar, Trefferzahl am Kopf) und Neuladen, „Ohne Ordner“, Betrachter-Rolle ohne Stift/Papierkorb."""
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
from app import db
db.init()
def line(lat, lon, n=40):
    return [[round(lat + j * 0.0005, 5), round(lon + j * 0.0004, 5)] for j in range(n)]
for book, n, lat in (("Rother Allgäu", 3, 47.5), ("Rother Harz", 2, 51.7), ("Rother Eifel", 2, 50.3), ("Wispertrails", 1, 50.1)):
    for i in range(n):
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, "%%s Tour %%d" %% (book.split()[-1], i + 1), json.dumps(line(lat + i * 0.02, 8.0)), 3.0 + i, 200))
for k, name in (("heimat", "Heimat"), ("urlaub", "Urlaub")):
    db.execute("INSERT INTO guide_folders(k,name) VALUES(?,?)", (k, name))
for book, fk in (("Rother Allgäu", "heimat"), ("Rother Harz", "heimat"), ("Rother Eifel", "urlaub")):
    db.execute("INSERT INTO guide_book_folder(book,fk) VALUES(?,?)", (book, fk))
"""

LAUNCH = r"""
import sys, os; sys.path.insert(0, %(root)r)
import uvicorn
from app.main import app
uvicorn.run(app, host="127.0.0.1", port=%(port)d, log_level="warning")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wf3101")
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


def _page(pw, app, width=1280, scheme="light", lang="de", hash_="#/wanderfuehrer"):
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 900 if width > 500 else 844}, color_scheme=scheme, device_scale_factor=1, reduced_motion="reduce", service_workers="block")
    ctx.add_init_script("try { if (!sessionStorage.getItem('init')) { localStorage.clear(); sessionStorage.setItem('init', '1'); } localStorage.setItem('lang', %r); %s } catch (e) {}" % (lang, "localStorage.setItem('viewmode', 'mobile');" if width < 500 else ""))
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.b_ = b
    pg.goto(app["url"] + "/" + hash_)
    pg.wait_for_selector("#gfl .gfsec", timeout=T)
    quiet(pg, 3000)
    return pg


def _sec(pg, name):
    return pg.locator(".gfsec", has=pg.locator(".gfot b", has_text=name)).first


def _head(pg, name):
    return _sec(pg, name).locator(".gfot")


def _pfeil(pg, name, grad):
    """Der Pfeil dreht in .15 s: auf den Endzustand warten, nicht auf eine Zeit."""
    pg.wait_for_function("([n, g]) => { const s = [...document.querySelectorAll('.gfsec')].find(x => x.querySelector('.gfot b').textContent === n); const m = new DOMMatrix(getComputedStyle(s.querySelector('.gfpf')).transform); return Math.round(Math.atan2(m.b, m.a) * 180 / Math.PI) === g; }", arg=[name, grad], timeout=T)


def _zu(pg, name):
    expect(_head(pg, name)).to_have_attribute("aria-expanded", "false")
    expect(_sec(pg, name).locator(".gfoc")).to_be_hidden()
    expect(_sec(pg, name).locator("details.gfb").first).to_be_hidden()
    _pfeil(pg, name, -45)


def _auf(pg, name):
    expect(_head(pg, name)).to_have_attribute("aria-expanded", "true")
    expect(_sec(pg, name).locator(".gfoc")).to_be_visible()
    expect(_sec(pg, name).locator("details.gfb").first).to_be_visible()
    _pfeil(pg, name, 45)


@pytest.mark.parametrize("width,scheme", [(1280, "light"), (1280, "dark"), (390, "light"), (390, "dark")])
def test_klick_tastatur_und_zustand(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        _auf(pg, "Heimat"); _auf(pg, "Urlaub"); _auf(pg, "Ohne Ordner")
        _head(pg, "Heimat").click()
        _zu(pg, "Heimat"); _auf(pg, "Urlaub")
        _head(pg, "Heimat").click()
        _auf(pg, "Heimat")
        # Tastatur: Enter und Leertaste, Fokus bleibt auf dem Kopf
        _head(pg, "Urlaub").focus()
        pg.keyboard.press("Enter")
        _zu(pg, "Urlaub")
        assert pg.evaluate("document.activeElement.classList.contains('gfot')")
        pg.keyboard.press("Space")
        _auf(pg, "Urlaub")
        pg.keyboard.press("Space")
        _zu(pg, "Urlaub")
        # Stift und Papierkorb am Kopf klappen nicht (öffnen nur ihren Dialog)
        _sec(pg, "Heimat").locator(".gfoi[data-a=ren]").click()
        expect(pg.locator(".uibox")).to_be_visible(timeout=T)
        _auf(pg, "Heimat")
        pg.keyboard.press("Escape")
        expect(pg.locator(".uibox")).to_have_count(0, timeout=T)
        # „Ohne Ordner“ lässt sich ebenfalls zuklappen
        _head(pg, "Ohne Ordner").click()
        _zu(pg, "Ohne Ordner")
        # Zustand bleibt beim Neuzeichnen (Verschieben) und nach dem Neuladen
        _head(pg, "Heimat").click()
        _zu(pg, "Heimat")
        pg.evaluate("gfReload('x')")
        pg.wait_for_selector("#gfl .gfsec", timeout=T)
        quiet(pg, 3000)
        _zu(pg, "Heimat"); _zu(pg, "Urlaub"); _zu(pg, "Ohne Ordner")
        pg.reload()
        pg.wait_for_selector("#gfl .gfsec", timeout=T)
        quiet(pg, 3000)
        _zu(pg, "Heimat"); _zu(pg, "Urlaub"); _zu(pg, "Ohne Ordner")
        assert pg.errors == []
        # kein Seitwärtsscrollen
        assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    finally:
        pg.b_.close()


def test_suche_und_filter_zeigen_treffer(pw, app):
    pg = _page(pw, app, 390, "light")
    try:
        _head(pg, "Heimat").click()
        _zu(pg, "Heimat")
        pg.fill("#gfq", "Harz")
        # Treffer in einem zugeklappten Ordner bleiben nicht unsichtbar: Ordner offen, Trefferzahl am Kopf
        expect(_head(pg, "Heimat").locator(".gfanz")).to_have_text("1", timeout=T)
        _auf(pg, "Heimat")
        expect(_sec(pg, "Heimat").locator(".gfanz")).to_have_attribute("aria-label", "1 Treffer")
        # Zuklappen bei aktiver Suche gilt nur dort und wird nicht gemerkt
        _head(pg, "Heimat").click()
        _zu(pg, "Heimat")
        pg.fill("#gfq", "")
        expect(_head(pg, "Heimat").locator(".gfanz")).to_have_text("2", timeout=T)
        _zu(pg, "Heimat")
        pg.fill("#gfq", "Harz")
        _auf(pg, "Heimat")
        pg.fill("#gfq", "")
        # Filter
        pg.locator("[data-gff=offen]").click()
        _auf(pg, "Heimat")                                                                     # Filter: Ordner bleibt offen, Zahl = Bücher
        expect(_head(pg, "Heimat").locator(".gfanz")).to_have_text("2")
        pg.locator("[data-gff='']").click()
        _zu(pg, "Heimat")
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_englisch_und_betrachter(pw, app):
    pg = _page(pw, app, 1280, "dark", "en")
    try:
        _head(pg, "Heimat").click()
        expect(_head(pg, "Heimat")).to_have_attribute("aria-expanded", "false")
        pg.fill("#gfq", "Harz")
        expect(_sec(pg, "Heimat").locator(".gfanz")).to_have_attribute("aria-label", "1 match")
        pg.fill("#gfq", "")
        # Betrachter: kein Stift, kein Papierkorb – Klappen geht trotzdem
        pg.evaluate("ME.user = Object.assign({}, ME.user, {role: 'viewer'}); gfMount(document.querySelector('#gfx'), GF.books, new URLSearchParams(), GF.folders)")
        quiet(pg, 3000)
        assert pg.locator(".gfoi").count() == 0
        expect(_head(pg, "Heimat")).to_have_attribute("aria-expanded", "false")
        _head(pg, "Heimat").click()
        expect(_head(pg, "Heimat")).to_have_attribute("aria-expanded", "true")
    finally:
        pg.b_.close()
