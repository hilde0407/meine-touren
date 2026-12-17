"""3.120.0 Papierkorb „Zuletzt gelöscht“ (Chromium): Löschen auf der Tourseite und in Daten & Pflege (doppelte Touren), Meldung „Tour gelöscht · Rückgängig“ (auch „3 Touren gelöscht“),
Liste unter Verwaltung → Sicherung & Zugang, Wiederherstellen, Endgültig löschen …, Papierkorb leeren …, 30 Tage, Betrachter; 1280 und 390 px, hell und dunkel, große Schrift (130 %), Englisch.
Nur Wegwerf-Daten. Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt."""
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from tests.helpers_ui import free_port, ms, quiet, settled, wait_http

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
pw_api = pytest.importorskip("playwright.sync_api")
expect = pw_api.expect
TL = ms(15000)
SHOTS = os.environ.get("TS_SHOTS")

SEED = """
import sys, os; sys.path.insert(0, {root!r}); os.environ['DATA_DIR'] = {data!r}
import time
from app import db
db.init()
now = int(time.time())
for i in range(6):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               ('h%d' % i, 'Wanderung %d' % i, 'hike', now - (10 + 7 * i) * 86400, now - (10 + 7 * i) * 86400 + 100, (10 + i) * 1000, 3.0 * 3600, 300, 300, 48.0, 8.0, 'tour_recorded', 'komoot'))
db.execute("INSERT INTO tour_notes(id,note) VALUES('h0','Meine Notiz')")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("pk3120")
    data = d / "data"
    out = subprocess.run([sys.executable, "-c", SEED.format(root=str(ROOT), data=str(data))], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    port = free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "bak"), MT_NO_SCHEDULER="1")
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    wait_http(url + "/api/version")
    yield {"url": url, "data": data}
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


def _req(app, path, method="GET", body=None):
    r = urllib.request.Request(app["url"] + path, method=method, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as x:
        return json.loads(x.read() or b"{}")


def _leer(app):
    """Alles wiederherstellen: Ausgangszustand je Test."""
    ids = [t["id"] for t in _req(app, "/api/papierkorb")["touren"]]
    if ids:
        _req(app, "/api/papierkorb/wiederherstellen", "POST", {"ids": ids})


def _ids(app):
    return {t["id"] for t in _req(app, "/api/tours")}


def _page(pw, app, w=1280, h=900, scheme="light", lang="de", big=False):
    b = pw.chromium.launch()
    ctx = b.new_context(locale={"de": "de-DE", "en": "en-GB"}[lang], viewport={"width": w, "height": h}, color_scheme=scheme, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(app["url"] + "/#/")
    if lang != "de":
        pg.evaluate("l => localStorage.setItem('lang', l)", lang)
        pg.reload()
    if big:
        pass
    return b, pg


GROSS = """(sel) => { const L = []; document.querySelectorAll(sel).forEach(r => [r, ...r.querySelectorAll('*')].forEach(e => L.push([e, parseFloat(getComputedStyle(e).fontSize)])));
  L.forEach(([e, f]) => { if (!e.dataset.g) { e.dataset.g = '1'; e.style.fontSize = (f * 1.3) + 'px'; } }); }"""     # Android-WebView textZoom 130 %: jede Schriftgröße mal 1,3


def _shot(pg, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(SHOTS) / f"{name}.png"))


def _loeschen_tourseite(pg, app, tid):
    pg.goto(app["url"] + f"/#/tour/{tid}")
    pg.wait_for_selector("#edel", state="attached", timeout=TL)
    pg.evaluate("() => document.querySelector('#edel').click()")


def test_loeschen_rueckgaengig_und_liste(pw, app):
    _leer(app)
    b, pg = _page(pw, app)
    _loeschen_tourseite(pg, app, "h1")
    expect(pg.locator(".uibox, .uimodal").first).to_contain_text("Zuletzt gelöscht", timeout=TL)
    expect(pg.locator("#dok")).to_have_text("Löschen")
    _shot(pg, "1-dialog-loeschen")
    pg.click("#dok")
    t = pg.locator("#mttoast")
    expect(t).to_be_visible(timeout=TL)
    expect(t).to_contain_text("Tour gelöscht")
    expect(t.locator("button")).to_have_text("Rückgängig")
    assert "h1" not in _ids(app) and [x["id"] for x in _req(app, "/api/papierkorb")["touren"]] == ["h1"]
    _shot(pg, "2-meldung")
    t.locator("button").click()
    expect(t).to_contain_text("Tour wiederhergestellt", timeout=TL)
    assert "h1" in _ids(app) and _req(app, "/api/papierkorb")["n"] == 0
    b.close()


def test_liste_wiederherstellen_endgueltig_leeren(pw, app):
    _leer(app)
    _req(app, "/api/papierkorb/ablegen", "POST", {"ids": ["h2", "h3", "h4"]})
    b, pg = _page(pw, app)
    pg.goto(app["url"] + "/#/admin?tab=sicher")
    expect(pg.locator("#pkp h2")).to_have_text("Zuletzt gelöscht", timeout=TL)
    rows = pg.locator("#pkp .pkz")
    expect(rows).to_have_count(3, timeout=TL)
    r0 = rows.filter(has_text="Wanderung 2")
    for w in ("Wandern", "gelöscht am", "noch 30 Tage", "Tour vom"):
        assert w in r0.inner_text(), w
    pg.locator("#pkp h2").scroll_into_view_if_needed()
    pg.evaluate("() => window.scrollBy(0, -80)")
    settled(pg)
    _shot(pg, "3-liste")
    r0.locator("[data-pk-back]").click()                                   # Wiederherstellen
    expect(rows).to_have_count(2, timeout=TL)
    assert "h2" in _ids(app)
    # Endgültig löschen …: erst Rückfrage, Abbrechen ändert nichts
    rows.first.locator("[data-pk-del]").click()
    dlg = pg.locator(".uibox")
    expect(dlg).to_contain_text("endgültig löschen?", timeout=TL)
    ok = dlg.locator(".uidanger")
    expect(ok).to_have_text("Endgültig löschen")
    _shot(pg, "4-dialog-endgueltig")
    dlg.get_by_role("button", name="Abbrechen").click()
    assert _req(app, "/api/papierkorb")["n"] == 2
    rows.first.locator("[data-pk-del]").click()
    pg.locator(".uibox .uidanger").click()
    expect(rows).to_have_count(1, timeout=TL)
    # Papierkorb leeren …
    pg.click("#pkleer")
    expect(pg.locator(".uibox")).to_contain_text("Papierkorb leeren?", timeout=TL)
    pg.locator(".uibox .uidanger").click()
    expect(pg.locator("#pkp")).to_contain_text("Keine gelöschten Touren.", timeout=TL)
    assert _req(app, "/api/papierkorb")["n"] == 0
    b.close()


def test_dreissig_tage_rest_und_ablauf(pw, app):
    _leer(app)
    _req(app, "/api/papierkorb/ablegen", "POST", {"ids": ["h5", "h4"]})
    con = sqlite3.connect(str(app["data"] / "komoot_hub.sqlite"))
    con.execute("UPDATE papierkorb SET ts=? WHERE id='h5'", (int(time.time()) - 29 * 86400 - 7200,))
    con.execute("UPDATE papierkorb SET ts=? WHERE id='h4'", (int(time.time()) - 31 * 86400,))
    con.commit(); con.close()
    b, pg = _page(pw, app)
    pg.goto(app["url"] + "/#/admin?tab=sicher")
    rows = pg.locator("#pkp .pkz")
    expect(rows).to_have_count(1, timeout=TL)                              # die 31 Tage alte ist weg
    expect(rows.first).to_contain_text("noch 1 Tag")
    b.close()
    _leer(app)


def test_mehrere_touren_meldung_und_rueckgaengig(pw, app):
    _leer(app)
    b, pg = _page(pw, app)
    pg.goto(app["url"] + "/#/tours")
    pg.wait_for_function("() => typeof tourGeloescht === 'function'", timeout=TL)
    _req(app, "/api/papierkorb/ablegen", "POST", {"ids": ["h0", "h1", "h2"]})
    pg.evaluate("() => tourGeloescht(['h0','h1','h2'])")
    t = pg.locator("#mttoast")
    expect(t).to_contain_text("3 Touren gelöscht", timeout=TL)
    t.locator("button").click()
    expect(t).to_contain_text("3 Touren wiederhergestellt", timeout=TL)
    assert {"h0", "h1", "h2"} <= _ids(app) and _req(app, "/api/papierkorb")["n"] == 0
    b.close()


def test_doppelte_aufraeumen_dialog_nutzt_papierkorb(pw, app):
    """Der Dialog aus Daten & Pflege (pflLoeschen) legt in den Papierkorb und zeigt dieselbe Meldung."""
    _leer(app)
    b, pg = _page(pw, app)
    pg.goto(app["url"] + "/#/tours")
    pg.wait_for_function("() => typeof pflLoeschen === 'function'", timeout=TL)
    pg.evaluate("() => pflLoeschen({id: 'h0', name: 'Wanderung 0', km: 13, on_komoot: false, local: false}, async () => {})")
    expect(pg.locator("#dok")).to_have_text("Löschen", timeout=TL)
    pg.click("#dok")
    expect(pg.locator("#mttoast")).to_contain_text("Tour gelöscht", timeout=TL)
    assert [t["id"] for t in _req(app, "/api/papierkorb")["touren"]] == ["h0"]
    b.close()
    _leer(app)


@pytest.mark.parametrize("scheme,big", [("light", False), ("dark", False), ("light", True)])
def test_handy_390_layout(pw, app, scheme, big):
    _leer(app)
    _req(app, "/api/papierkorb/ablegen", "POST", {"ids": ["h0", "h1"]})
    b, pg = _page(pw, app, 390, 844, scheme, big=big)
    pg.goto(app["url"] + "/#/admin?tab=sicher")
    rows = pg.locator("#pkp .pkz")
    expect(rows).to_have_count(2, timeout=TL)
    if big:
        pg.evaluate(GROSS, "#pkp")
    pg.locator("#pkp").scroll_into_view_if_needed()
    settled(pg)
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    for sel in ("#pkp [data-pk-back]", "#pkp [data-pk-del]", "#pkleer"):
        for i in range(pg.locator(sel).count()):
            box = pg.locator(sel).nth(i).bounding_box()
            assert box["height"] >= 43 and box["x"] >= 0 and box["x"] + box["width"] <= 391, (sel, box)
    _shot(pg, f"5-handy-liste-{scheme}{'-gross' if big else ''}")
    pg.evaluate("() => tourGeloescht(['h0'])")
    t = pg.locator("#mttoast")
    expect(t).to_be_visible(timeout=TL)
    if big:
        pg.evaluate(GROSS, "#mttoast")
    tb = t.bounding_box()
    assert tb["x"] >= 0 and tb["x"] + tb["width"] <= 391
    assert t.locator("button").bounding_box()["height"] >= 43
    # nichts verdeckt die Tabbar-Leiste: Meldung liegt über ihr
    tab = pg.locator("#tabbar").bounding_box()
    assert tb["y"] + tb["height"] <= tab["y"] + 1
    _shot(pg, f"6-handy-meldung-{scheme}{'-gross' if big else ''}")
    b.close()
    _leer(app)


def test_englisch(pw, app):
    _leer(app)
    _req(app, "/api/papierkorb/ablegen", "POST", {"ids": ["h0"]})
    b, pg = _page(pw, app, lang="en")
    pg.goto(app["url"] + "/#/admin?tab=sicher")
    expect(pg.locator("#pkp h2")).to_have_text("Recently deleted", timeout=TL)
    expect(pg.locator("#pkp")).to_contain_text("Restore")
    expect(pg.locator("#pkp")).to_contain_text("Delete permanently …")
    expect(pg.locator("#pkp")).to_contain_text("Empty trash …")
    expect(pg.locator("#pkp")).to_contain_text("days left")
    pg.evaluate("() => tourGeloescht(['h0'])")
    expect(pg.locator("#mttoast")).to_contain_text("Tour deleted", timeout=TL)
    _shot(pg, "7-englisch")
    b.close()
    _leer(app)
