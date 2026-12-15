"""3.105.1 Datenpflege „Auffällige Höhe“ ehrlich (Chromium): die Zeile zählt nur Vorschläge und nennt getrennt „n nicht automatisch behebbar“; „Ansehen“ zeigt je Tour den GRUND
(keine Strecke, zu wenige Punkte, Kacheln fehlen/kein Internet) mit „Noch einmal versuchen“ und „Als geprüft markieren“ (dauerhaft, „Zurücknehmen“). 390 px hell/dunkel,
Deutsch/Englisch/Französisch/Spanisch ohne deutsche Reste. Nur Wegwerf-Daten: ein Geländekachel-Satz liegt vorab im Zwischenspeicher (flaches Gelände), alles andere hat
keinen Netzzugang (HTTPS_PROXY zeigt ins Leere) – so scheitert „Noch einmal versuchen“ an einem anderen Ort verlässlich, auch mit Internet."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from tests.helpers_ui import free_port, settled, wait_http, ms
from tests.test_wiederherstellung_340_ui import SCAN, _contrast, _im_fenster, _no_hscroll, _req, _shot, expect, pw  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TL = ms(20000)
DE = r"\b(der|die|das|und|nicht|ist|wird|werden|für|mit|auf|noch|oder|kein|keine|Touren|Strecke|Höhe|Beheben|Ansehen|Prüfen|fehlt|fehlen|geprüft|markieren|Gelände\w*)\b"

SEED = """
import sys, os; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
import time
from math import floor
from PIL import Image
from app import db, routes, elev, datenpflege
db.init()
now = int(time.time())
def tour(i, name, lat, lng, pts):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (i, name, 'hike', now - (10 + len(i)) * 86400 - int(i[1:]) * 3600, now - 5000, 5000, 7200, 2000, 2000, lat, lng, 'tour_recorded', 'komoot'))
    if pts:
        routes.store(i, [(lat + k * 1e-4, lng, 800.0 + k, k * 1000) for k in range(pts)])
tour('t1', 'Zugspitzrunde', 47.0, 10.0, 60)             # behebbar
tour('t2', 'Rundweg Alpha', 47.0, 10.0, 0)
tour('t3', 'Rundweg Beta', 47.0, 10.0, 3)
tour('t4', 'Rundweg Gamma', 47.0, 10.0, 60)         # früher gescheitert, Kachel liegt jetzt vor
tour('t5', 'Rundweg Delta', 10.0, 10.0, 60)       # früher gescheitert, Kachel fehlt weiterhin
datenpflege.ensure()
datenpflege.hoehe_merken('t4', 'kein_dem', 'Geländedaten: HTTP 503')
datenpflege.hoehe_merken('t5', 'kein_dem', 'Geländedaten: HTTP 503')
def px(lat, lng):
    return elev._px(lat, lng)
fx, fy = px(47.0, 10.0)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        f = elev.DIR / str(elev.Z) / str(floor(fx) + dx) / ("%%d.png" %% (floor(fy) + dy))
        f.parent.mkdir(parents=True, exist_ok=True)
        v = 800 + 32768
        Image.new("RGB", (256, 256), (v // 256, v %% 256, 0)).save(f)
"""
LANGS = {"de": "de-DE", "en": "en-GB", "fr": "fr-FR", "es": "es-ES"}


@pytest.fixture()
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("dp3105")
    data = d / "data"
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr
    port = free_port()
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1", HTTPS_PROXY="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9",
               https_proxy="http://127.0.0.1:9", http_proxy="http://127.0.0.1:9")
    env.pop("NO_PROXY", None); env.pop("no_proxy", None)
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    wait_http(url + "/api/version")
    yield {"url": url, "data": data}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


def _page(pw, app, width, scheme, lang):
    b = pw.chromium.launch()
    ctx = b.new_context(locale=LANGS[lang], viewport={"width": width, "height": 844}, color_scheme=scheme, reduced_motion="reduce")
    ctx.add_init_script("try { localStorage.setItem('lang', %r); localStorage.removeItem('admtab'); } catch (e) {}" % lang)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("dialog", lambda d: (pg.errors.append("window-Dialog: " + d.message), d.dismiss()))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app["url"]) else r.continue_())
    pg.browser_ = b
    return pg


def _li(pg, name):
    return pg.locator("#dpfl-hoehe li.pfli", has_text=name)


def _sub(pg):
    return pg.locator('#dpf .dpfr[data-k="hoehe"] .dpfsub')


@pytest.mark.parametrize("scheme,lang", [("dark", "de"), ("light", "en"), ("light", "fr"), ("dark", "es")])
def test_hoehe_ehrlich_gezaehlt_mit_grund_und_auswegen(pw, app, scheme, lang, tmp_path):
    pg = _page(pw, app, 390, scheme, lang)
    de = lang == "de"
    try:
        pg.goto(app["url"] + "#/admin?tab=pflege")
        zahl = pg.locator('#dpf .dpfr[data-k="hoehe"] .dpfn')
        expect(zahl).to_have_text("1", timeout=TL)                                            # nur der behebbare Vorschlag zählt
        expect(_sub(pg)).to_be_visible()
        assert _sub(pg).locator("b").inner_text().startswith("4 ")                            # t2, t3, t4, t5: „4 nicht automatisch behebbar“ (übersetzt)
        j = _req(app, "/api/datenpflege")
        assert j["nicht_behebbar"] == 4 and next(k for k in j["kategorien"] if k["id"] == "hoehe")["n"] == 1
        if de:
            assert "4 nicht automatisch behebbar" in pg.locator("#dpf .dpfstand").inner_text()
        pg.locator('[data-dpf-ans="hoehe"]').click()
        expect(pg.locator("#dpfl-hoehe li.pfli")).to_have_count(5, timeout=TL)
        settled(pg)
        # jede nicht behebbare Tour nennt ihren Grund (je ein eigener Satz); „Noch einmal versuchen“ nur, wo es helfen kann
        assert _li(pg, "Alpha").locator(".pflwhy").count() == 1 and _li(pg, "Alpha").locator("[data-fix]").count() == 0
        assert _li(pg, "Beta").locator(".pflwhy").count() == 1 and _li(pg, "Beta").locator("[data-fix]").count() == 0
        assert _li(pg, "Gamma").locator("[data-fix]").count() == 1 and _li(pg, "Delta").locator("[data-fix]").count() == 1
        assert pg.locator("#dpfl-hoehe [data-pfl-ok]").count() == 5                           # markieren geht überall
        if de:
            assert "Keine gespeicherte Strecke" in _li(pg, "Alpha").inner_text()
            assert "Strecke hat zu wenige Punkte" in _li(pg, "Beta").inner_text()
            assert "Geländekacheln fehlen oder kein Internet" in _li(pg, "Gamma").inner_text()
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpfp") and _im_fenster(pg, "#dpfl-hoehe")
        klein = pg.evaluate("""() => [...document.querySelectorAll('#dpfl-hoehe .btn, #dpfl-hoehe li a')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5)
            .map(e => e.tagName + ':' + (e.textContent || '').trim().slice(0, 30) + ':' + Math.round(e.getBoundingClientRect().height))""")
        assert klein == [], klein
        for sel in ("#dpfl-hoehe .pflwhy", "#dpfl-hoehe .pfldiag", "#dpf .dpfsub b", "#dpfl-hoehe .pflgr"):
            assert _contrast(pg, sel) >= 4.5, (sel, _contrast(pg, sel))
        raus = pg.evaluate("""() => { const R = document.querySelector('#dpfp').getBoundingClientRect();
            return [...document.querySelectorAll('#dpfl-hoehe *')].filter(e => e.offsetParent && (e.getBoundingClientRect().right > R.right + 0.5 || e.getBoundingClientRect().left < R.left - 0.5)).map(e => e.tagName); }""")
        assert raus == [], raus
        if not de:
            assert pg.evaluate(SCAN, ["#dpfp", DE]) == []
        _shot(pg, f"3105-hoehe-390-{scheme}-{lang}.png")
        # Als geprüft markieren: die Tour verlässt die Zählung, bleibt aber unverändert und lässt sich zurückholen
        _li(pg, "Alpha").locator("[data-pfl-ok]").click()
        expect(pg.locator("#dpfl-hoehe [data-pfl-undo]")).to_have_count(1, timeout=TL)
        assert _req(app, "/api/datenpflege")["nicht_behebbar"] == 3 and next(k for k in _req(app, "/api/datenpflege")["kategorien"] if k["id"] == "hoehe")["n_geprueft"] == 1
        assert "1" in _sub(pg).inner_text() and _no_hscroll(pg)
        pg.locator("#dpfl-hoehe [data-pfl-undo]").click()
        expect(pg.locator("#dpfl-hoehe [data-pfl-undo]")).to_have_count(0, timeout=TL)
        assert _req(app, "/api/datenpflege")["nicht_behebbar"] == 4
        # Noch einmal versuchen: mit vorhandener Kachel klappt es, ohne Kachel steht der Grund wieder da
        _li(pg, "Delta").locator("[data-fix]").click()
        expect(_li(pg, "Delta").locator(".pflmsg")).not_to_be_empty(timeout=TL)
        assert _li(pg, "Delta").locator(".pflwhy").count() == 1 and _req(app, "/api/datenpflege")["nicht_behebbar"] == 4
        _li(pg, "Gamma").locator("[data-fix]").click()
        expect(_li(pg, "Gamma").locator(".ok")).to_have_count(1, timeout=TL)
        j = _req(app, "/api/datenpflege")
        assert j["nicht_behebbar"] == 3
        expect(_sub(pg).locator("b")).to_contain_text("3", timeout=TL)
        assert _no_hscroll(pg)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_alles_beheben_meldet_was_nicht_ging(pw, app):
    """Der Lauf behebt t1 (Kachel liegt vor) und sagt am Ende ehrlich, wie viele Touren nicht gingen – ohne dass die Zeile danach wieder „Vorschläge“ zeigt."""
    pg = _page(pw, app, 390, "light", "de")
    try:
        pg.goto(app["url"] + "#/admin?tab=pflege")
        expect(pg.locator('#dpf .dpfr[data-k="hoehe"] .dpfn')).to_have_text("1", timeout=TL)
        pg.click("#dpfgo")
        pg.click("#dpfyes")
        expect(pg.locator("#dpfmsg")).to_contain_text("angepasst", timeout=TL)
        expect(pg.locator('#dpf .dpfr[data-k="hoehe"] .dpfn')).to_have_text("0", timeout=TL)
        expect(_sub(pg)).to_contain_text("4 nicht automatisch behebbar")
        expect(pg.locator("#dpfmsg")).to_contain_text("nicht automatisch behebbar")
        assert _req(app, "/api/datenpflege")["protokoll"][0]["hoehe"] == 1
        assert _no_hscroll(pg)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
