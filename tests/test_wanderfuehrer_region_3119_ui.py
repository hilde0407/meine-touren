"""3.119.0 – Wanderführer (Browser): Ordner stehen in der Hauptansicht, „Nach Region ordnen …“ mit Vorschau (links Abbrechen, rechts Ordnen), Meldung mit „Rückgängig“,
„Ordnung nach Region zurücknehmen …“, Titelbild nur „ändern“ (kein Entfernen). 390 px hell/dunkel und mit 130 % Schrift, Tippflächen mindestens 44 px, Englisch.
Screenshots mit MT_SHOTS=<Ordner>. Fantasiebücher (synthetisch)."""
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T, quiet  # noqa: E402
from tests.test_tourseite_ui import _wait  # noqa: E402
from tests.test_wanderfuehrer_353_ui import LAUNCH, pw, _ctx, _page, _shots  # noqa: E402,F401

ROOT = Path(__file__).resolve().parent.parent

SEED = r"""
import sys, os, json; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db
db.init()
B = [("Rother Allgäu Ost", 47.5, 10.3), ("Rother Allgäu West", 47.45, 10.2), ("Rother Gran Canaria", 27.95, -15.6), ("Rother Teneriffa Süd", 28.1, -16.7),
     ("Rother Harz", 51.7, 10.6), ("Nirgendwo Wandern", 10.0, 10.0)]
for book, la, lo in B:
    for i in range(2):
        pts = [[round(la + i * 0.02 + j * 0.0005, 5), round(lo + j * 0.0004, 5)] for j in range(60)]
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, "%%d Rundweg" %% (i + 1), json.dumps(pts), 5.0 + i, 300))
"""


@pytest.fixture()
def app(tmp_path, request):
    data = tmp_path / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp_path / "p"), BACKUP_DIR=str(tmp_path / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    if getattr(request, "param", "") == "auto":
        env.pop("MT_NO_AUTO_ORDNEN", None)
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp_path / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    fh = open(tmp_path / "access.log", "w")
    pr = subprocess.Popen([sys.executable, "-u", str(script)], cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield {"url": url}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)
    fh.close()


def _open(pg, app):
    pg.goto(app["url"] + "/#/wanderfuehrer")
    pg.wait_for_selector("#gfl details.gfb", timeout=T)
    quiet(pg, 3000)


@pytest.mark.parametrize("scheme,gross", [("light", False), ("dark", False), ("light", True)])
def test_region_ordnen_vorschau_ordnen_rueckgaengig(pw, app, scheme, gross):
    ctx = _ctx(pw, 390, scheme)
    pg = _page(ctx)
    _open(pg, app)
    if gross:
        pg.evaluate("() => { document.documentElement.style.fontSize = '130%'; }")
    assert pg.locator("#gfl .gfsec").count() == 0                                           # ohne Ordner: flache Liste
    btn = pg.locator("#gfreg")
    expect(btn).to_have_text("Nach Region ordnen …")
    assert btn.bounding_box()["height"] >= 44
    assert pg.locator("#gfregz").count() == 0
    btn.click()
    box = pg.locator(".uibox")
    expect(box).to_contain_text("Das wird angelegt:")
    expect(box).to_contain_text("Alpen")
    expect(box).to_contain_text("Kanarische Inseln")
    expect(box).to_contain_text("Deutsche Mittelgebirge")                                     # auch ein einzelnes Buch bekommt seinen Ordner
    expect(box).to_contain_text("Region nicht erkennbar")
    foot = box.locator("button")
    texts = [t.strip() for t in foot.all_inner_texts()]
    assert texts[-2:] == ["Abbrechen", "Ordnen"], texts                                        # Abbrechen links, Hauptaktion rechts
    assert min(b.bounding_box()["height"] for b in foot.all()) >= 44
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    _shots(pg, f"region-vorschau-390-{scheme}{'-130' if gross else ''}.png")
    pg.locator(".uibox button", has_text="Abbrechen").click()
    assert pg.locator("#gfl .gfsec").count() == 0                                           # Abbrechen ändert nichts
    pg.click("#gfreg")
    pg.locator(".uibox button", has_text="Ordnen").click()
    expect(pg.locator("#gfmsg")).to_contain_text("3 Ordner gespeichert · 5 Bücher einsortiert", timeout=T)
    expect(pg.locator("#gfl .gfsec")).to_have_count(4, timeout=T)                             # die Ordner stehen in der Hauptansicht (Alpen, Mittelgebirge, Kanarische Inseln, Ohne Ordner)
    assert pg.locator("#gfl .gfsec .gfot b").all_inner_texts() == ["Alpen", "Deutsche Mittelgebirge", "Kanarische Inseln", "Ohne Ordner"]
    assert pg.locator("#gfmsg .gfundo").count() == 1 and pg.locator("#gfregz").count() == 1
    _shots(pg, f"region-geordnet-390-{scheme}{'-130' if gross else ''}.png", pg.locator("#gfl"))
    pg.locator("#gfmsg .gfundo").click()
    expect(pg.locator("#gfmsg")).to_contain_text("Ordnung zurückgenommen", timeout=T)
    expect(pg.locator("#gfl .gfsec")).to_have_count(0, timeout=T)
    assert pg.locator("#gfregz").count() == 0
    assert not pg.errors, pg.errors
    ctx.browser_.close()


def test_zuruecknehmen_ueber_knopf_und_englisch(pw, app):
    ctx = _ctx(pw, 390, "light", "en")
    pg = _page(ctx)
    _open(pg, app)
    pg.click("#gfreg")
    expect(pg.locator(".uibox")).to_contain_text("Canary Islands")
    pg.locator(".uibox button", has_text="Sort").click()
    expect(pg.locator("#gfl .gfsec")).to_have_count(4, timeout=T)
    assert pg.locator("#gfl .gfsec .gfot b").all_inner_texts()[:3] == ["Alps", "Canary Islands", "German Uplands"]
    pg.reload()
    pg.wait_for_selector("#gfl .gfsec", timeout=T)
    pg.click("#gfregz")
    pg.locator(".uibox button").last.click()
    expect(pg.locator("#gfl .gfsec")).to_have_count(0, timeout=T)
    assert not pg.errors, pg.errors
    ctx.browser_.close()


def test_titelbild_nur_aendern_kein_entfernen(pw, app):
    ctx = _ctx(pw, 390)
    pg = _page(ctx)
    _open(pg, app)
    d = pg.locator("details.gfb").first
    d.locator("summary").click()
    expect(d.locator(".gfcov")).to_have_text("Titelbild wählen")
    assert d.locator(".gfcovx").count() == 0
    ctx.browser_.close()


@pytest.mark.parametrize("app", ["auto"], indirect=True)
def test_neue_buecher_ordnen_sich_von_selbst(pw, app):
    ctx = _ctx(pw, 390)
    pg = _page(ctx)
    pg.goto(app["url"] + "/#/wanderfuehrer")
    expect(pg.locator("#gfmsg")).to_contain_text("5 Bücher einsortiert", timeout=T)
    expect(pg.locator("#gfl .gfsec")).to_have_count(4, timeout=T)
    pg.locator("#gfmsg .gfundo").click()
    expect(pg.locator("#gfmsg")).to_contain_text("Ordnung zurückgenommen", timeout=T)
    expect(pg.locator("#gfl .gfsec")).to_have_count(0, timeout=T)
    pg.reload()
    pg.wait_for_selector("#gfl details.gfb", timeout=T)
    quiet(pg, 3000)
    assert pg.locator("#gfl .gfsec").count() == 0                                           # zurückgenommen bleibt zurückgenommen
    assert not pg.errors, pg.errors
    ctx.browser_.close()
