"""3.97.0 – Oberfläche aufgeräumt (Browser, Chromium; 390 und 1280 px, hell/dunkel):
(5) „Seite anpassen“ und „Ansichten“ stehen nicht mehr als Knopf-Block über dem Inhalt: Computer = Symbol in der Kopfzeile mit Menü, Handy = Blatt „Mehr“ → „Diese Seite“;
    der Schnell-Knopf „Touren holen“ der Übersicht steht in der Kopfzeile bzw. im selben Abschnitt.
(6) Tourseite: Kennzahl und Einheit in einer Zeile, gleich hohe Kacheln (1024, 1280, 1440, 390 px, auch lange Werte); Notiz eingeklappt/aufklappen/speichern; Sterne in der Kopfzeile.
(7) Knopftext senkrecht mittig (alle sichtbaren .btn/.chip der Hauptseiten); Wanderführer-Seite mit genau einem gelben Hauptknopf.
Wettlauf-Regel: nach jeder Aktion auf den Zustand warten, nie nur schlafen. Screenshots nur mit TS_SHOTS=<Ordner>."""
import json
import os
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from tests.helpers_ui import T, quiet, seite_menue, settled
from tests.test_tourseite_ui import LAUNCH, SEED, _wait

ROOT = Path(__file__).resolve().parent.parent
TOUR = "r3"
ANPASSBAR = ["dash", "map", "trips", "areas", "stats", f"tour/{TOUR}"]          # „photos“ fehlt hier: ohne Fotos (Testdaten) zeigt die Seite nur den Leerzustand, ohne Anordnung


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    tmp = tmp_path_factory.mktemp("ob395")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    pr = subprocess.Popen([sys.executable, str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield url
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


def _req(url, path, body=None):
    req = urllib.request.Request(url + path, method="GET" if body is None else "POST", data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read() or b"{}")


def _notiz(url):
    ts = _req(url, "/api/tours")
    ts = ts if isinstance(ts, list) else ts.get("tours", [])
    return next(t for t in ts if t["id"] == TOUR).get("note") or ""


def seite(pw, url, breite, schema="light", weg="dash"):
    handy = breite < 700
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": breite, "height": 844 if handy else 850}, color_scheme=schema, reduced_motion="reduce", has_touch=handy, is_mobile=handy)
    ctx.add_init_script("try { localStorage.setItem('lang', 'de'); } catch (e) {}")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/{weg}")
    bereit(pg, weg)
    return b, pg


def gehe(pg, weg):
    pg.evaluate("(h) => { location.hash = h; }", "#/" + weg)
    bereit(pg, weg)


def bereit(pg, weg):
    k = weg.split("/")[0].split("?")[0]
    pg.wait_for_function("(k) => document.documentElement.dataset.view === k && typeof SL === 'object'", arg=k, timeout=T)
    if weg.split("?")[0] in [a.split("?")[0] for a in ANPASSBAR]:
        pg.wait_for_selector("#slpg", state="attached", timeout=T)
    if k == "tour":
        pg.wait_for_function("() => !!document.querySelector('#tl') && !!document.querySelector('#tnote, html.viewer #tl') && !!document.querySelector('#main > .figs')", timeout=T)
    quiet(pg)


def _shot(pg, name):
    d = os.environ.get("TS_SHOTS")
    if d:
        Path(d).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(d) / f"ob395-{name}.png"))


# Was über dem ersten Inhalt der Seite steht: sichtbare Knöpfe in der Zeile über dem Inhalt (#slopenw) und die alten Knöpfe irgendwo im Inhalt
BLOCK = """() => { const vis = e => !!e && e.offsetParent !== null && getComputedStyle(e).visibility !== 'hidden', w = document.getElementById('slopenw');
  return {zeile: vis(w) ? Math.round(w.getBoundingClientRect().height) : 0, knoepfe: w ? [...w.querySelectorAll('button, a')].filter(vis).map(b => b.id || b.textContent.trim()) : [],
          imInhalt: [...document.querySelectorAll('#main #slopen, #main #slviews, #main #slzepp, .mapui #slopen, .mapui #slviews')].length,
          sichtbar: ['slopen', 'slviews'].filter(i => vis(document.getElementById(i))), over: document.documentElement.scrollWidth - innerWidth}; }"""


# Das erste sichtbare Element des Seiteninhalts (seine id bzw. Klasse)
ERSTES = "() => { const e = [...document.getElementById('main').children].find(c => c.offsetParent !== null && c.getBoundingClientRect().height > 0); return e ? e.id || e.className : ''; }"


# ------------------------------------------------------------------  (5) Seitenmenü  ------------------------------------------------------------------

@pytest.mark.parametrize("schema", ["light", "dark"])
def test_seitenmenue_computer(pw, app, schema):
    b, pg = seite(pw, app, 1280, schema)
    for weg in ANPASSBAR:                                                                          # auf jeder anpassbaren Seite: Symbol in der Kopfzeile, kein Knopf-Block über dem Inhalt
        if weg != "dash":
            gehe(pg, weg)
        btn = pg.locator("header.top #slpgbtn")
        assert btn.is_visible(), weg
        assert btn.get_attribute("title") == "Seite anpassen" and btn.get_attribute("aria-label") == "Seite anpassen" and btn.get_attribute("aria-haspopup") == "menu" and btn.get_attribute("aria-expanded") == "false"
        assert btn.locator("svg").count() == 1 and btn.inner_text().strip() == ""
        m = pg.evaluate(BLOCK)
        assert m == {"zeile": 0, "knoepfe": [], "imInhalt": 0, "sichtbar": [], "over": 0}, (weg, m)
    for weg in ("tours", "wanderfuehrer", "admin"):                                                # Seiten ohne Anordnung: kein Symbol
        gehe(pg, weg)
        pg.wait_for_function("() => !document.getElementById('slpg')", timeout=T)
        assert pg.locator("#slopen, #slviews, #slzepp").count() == 0, weg
    gehe(pg, "dash")
    btn, menu = pg.locator("#slpgbtn"), pg.locator("#slpgmenu")
    box = btn.bounding_box()
    adm = pg.locator("#hadm").bounding_box()
    assert 0 < adm["x"] - (box["x"] + box["width"]) <= 24 and abs(box["y"] - adm["y"]) <= 2 and box["width"] >= 36 and box["height"] >= 36       # neben dem Zahnrad, gleich groß
    # Tastatur: Enter öffnet, Fokus auf dem ersten Eintrag, Pfeile wechseln, Escape schließt und gibt den Fokus zurück
    btn.focus()
    pg.keyboard.press("Enter")
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'slopen'", timeout=T)
    assert menu.is_visible() and btn.get_attribute("aria-expanded") == "true" and menu.get_attribute("role") == "menu"
    assert [x.strip() for x in menu.locator("[role=menuitem]").all_inner_texts()] == ["Seite anpassen", "Ansichten"]
    mb = menu.bounding_box()
    assert mb["x"] >= 0 and mb["x"] + mb["width"] <= 1280 and mb["y"] >= box["y"] + box["height"]
    farben = pg.evaluate("() => { const m = document.getElementById('slpgmenu'), i = document.getElementById('slopen'); return [getComputedStyle(m).backgroundColor, getComputedStyle(i).color]; }")
    assert farben[0] != farben[1]
    _shot(pg, f"menue-1280-{schema}")
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate("() => document.activeElement.id") == "slviews"
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate("() => document.activeElement.id") == "slopen"
    pg.keyboard.press("Escape")
    pg.wait_for_function("() => document.getElementById('slpgmenu').hidden && document.activeElement.id === 'slpgbtn'", timeout=T)
    assert btn.get_attribute("aria-expanded") == "false"
    btn.click()                                                                                    # Klick daneben schließt
    assert menu.is_visible()
    pg.locator("#hlast").click(position={"x": 5, "y": 5})
    pg.wait_for_function("() => document.getElementById('slpgmenu').hidden", timeout=T)
    # „Seite anpassen“ funktioniert: Anpassen-Modus mit der unveränderten Leiste; das Symbol ruht; „Fertig“ gibt den Fokus zurück
    seite_menue(pg)
    pg.wait_for_function("() => document.body.classList.contains('sl-editing') && !!document.querySelector('#slbar [data-a=done]')", timeout=T)
    assert not btn.is_visible() and menu.is_hidden() and pg.locator("main.home .slit").count() > 0
    assert {"done", "discard", "add", "views"} <= set(pg.evaluate("() => [...document.querySelectorAll('#slbar [data-a]')].map(b => b.dataset.a)"))
    pg.locator('#slbar [data-a="done"]').click()
    pg.wait_for_function("() => !document.body.classList.contains('sl-editing') && document.activeElement && document.activeElement.id === 'slpgbtn'", timeout=T)
    assert pg.locator("#slopenw .slok").inner_text().startswith("Anordnung gespeichert")              # Bestätigung an der Stelle über dem Inhalt (kein Knopf)
    assert pg.evaluate(BLOCK)["knoepfe"] == []
    # „Ansichten“ öffnet den Dialog
    seite_menue(pg, "views")
    pg.wait_for_selector(".uimod h2", timeout=T)
    assert pg.locator(".uimod h2").first.inner_text().strip() == "Ansichten"
    pg.keyboard.press("Escape")
    pg.wait_for_function("() => !document.querySelector('.uimod')", timeout=T)
    assert not pg.errors, pg.errors
    b.close()


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_seitenmenue_handy(pw, app, schema):
    b, pg = seite(pw, app, 390, schema)
    assert pg.evaluate("() => document.documentElement.classList.contains('mob')")
    for weg in ANPASSBAR:
        if weg != "dash":
            gehe(pg, weg)
        m = pg.evaluate(BLOCK)
        assert m == {"zeile": 0, "knoepfe": [], "imInhalt": 0, "sichtbar": [], "over": 0}, (weg, m)
        assert not pg.locator("#slpgbtn").is_visible(), weg                                        # die Kopfzeile ist am Handy voll: kein Symbol, die Einträge stehen unter „Mehr“
    gehe(pg, "dash")
    assert pg.evaluate(ERSTES) not in ("slopenw", "slzepp", "slzw")                                # über dem ersten Inhalt steht keine Knopf-Zeile mehr (vorher: zwei Zeilen über dem Aufmacher)
    pg.locator("#tmore").click()
    pg.wait_for_selector("#morepg", timeout=T)
    assert pg.locator(".uimod h4", has_text="Diese Seite").count() == 1
    assert [x.strip() for x in pg.locator("#morepg [data-slpg]").all_inner_texts()] == ["Seite anpassen", "Ansichten"]
    q = pg.locator("#morepg #slzeppm")                                                             # Übersicht: der Schnell-Knopf „Touren holen“ als erster Eintrag
    assert q.count() == 1 and q.inner_text().strip() != "" and pg.evaluate("() => document.querySelector('#morepg').firstElementChild.contains(document.getElementById('slzeppm'))")
    hs = pg.evaluate("() => [...document.querySelectorAll('#morepg button')].map(b => Math.round(b.getBoundingClientRect().height))")
    assert min(hs) >= 44, hs
    _shot(pg, f"mehr-390-{schema}")
    pg.locator('#morepg [data-slpg="edit"]').click()
    pg.wait_for_function("() => document.body.classList.contains('sl-editing') && !!document.querySelector('#slbar') && !document.querySelector('.uimod')", timeout=T)
    assert pg.evaluate("() => slPgSheet()") == ""                                                  # im Anpassen-Modus gibt es den Abschnitt nicht (die Leiste liegt ohnehin über „Mehr“)
    pg.locator('#slbar [data-a="done"]').click()                                                   # „Fertig“: Fokus zurück auf „Mehr“
    pg.wait_for_function("() => !document.body.classList.contains('sl-editing') && document.activeElement && document.activeElement.id === 'tmore'", timeout=T)
    seite_menue(pg, "views")                                                                       # eine Ansicht, nichts ungespeichert: gleich der Dialog
    pg.wait_for_selector(".uimod h2", timeout=T)
    assert pg.locator(".uimod h2").first.inner_text().strip() == "Ansichten"
    pg.keyboard.press("Escape")
    pg.wait_for_function("() => !document.querySelector('.uimod')", timeout=T)
    gehe(pg, "tours")                                                                              # Seite ohne Anordnung: kein Abschnitt „Diese Seite“
    pg.locator("#tmore").click()
    pg.wait_for_selector(".uimod .moregrid", timeout=T)
    assert pg.locator("#morepg").count() == 0 and pg.locator(".uimod h4", has_text="Diese Seite").count() == 0
    assert not pg.errors, pg.errors
    b.close()


def test_schnellknopf_touren_holen_in_der_kopfzeile(pw, app):
    b, pg = seite(pw, app, 1280)
    q = pg.locator("header.top #slzepp")
    pg.wait_for_function("() => { const q = document.querySelector('header.top #slzepp'); return !!q && !!q.getAttribute('aria-label'); }", timeout=T)
    assert q.is_visible() and pg.locator("#main #slzepp").count() == 0 and q.locator("svg").count() == 1
    qb, sb = q.bounding_box(), pg.locator("#slpgbtn").bounding_box()
    assert qb["x"] + qb["width"] <= sb["x"] and abs(qb["y"] - sb["y"]) <= 2 and qb["height"] == sb["height"]          # links neben dem Symbol „Seite anpassen“, gleiche Höhe
    assert q.get_attribute("title") == q.get_attribute("aria-label") and "holen" in q.get_attribute("aria-label").lower() or "einrichten" in q.get_attribute("aria-label")
    assert pg.evaluate(ERSTES) not in ("slopenw", "slzepp", "slzw")                                # keine eigene Zeile über dem Aufmacher
    gehe(pg, "stats")                                                                              # nur auf der Übersicht
    pg.wait_for_function("() => !document.getElementById('slzepp')", timeout=T)
    assert pg.locator("#slpgbtn").is_visible()
    gehe(pg, "dash")
    pg.wait_for_selector("header.top #slzepp", timeout=T)
    assert pg.evaluate("() => document.documentElement.scrollWidth - innerWidth") == 0 and not pg.errors, pg.errors
    b.close()


# ------------------------------------------------------------------  (6a) Kennzahl-Kacheln  ------------------------------------------------------------------

FIGS = """(vals) => { const fs = [...document.querySelectorAll('#main > .figs > .fig')].filter(f => f.offsetParent !== null);
  if (vals) fs.forEach((f, i) => { const v = f.querySelector('.v'), u = v.querySelector('.u'); if (!u || !vals[i]) return; v.firstChild.nodeValue = vals[i][0]; u.textContent = vals[i][1]; });
  return {over: document.documentElement.scrollWidth - innerWidth, figs: fs.map(f => { const v = f.querySelector('.v'), u = v.querySelector('.u'), r = f.getBoundingClientRect(), vr = v.getBoundingClientRect(), ur = u.getBoundingClientRect(),
      fz = parseFloat(getComputedStyle(v).fontSize), g = document.createRange(); g.selectNodeContents(v); const tr = g.getBoundingClientRect(); g.selectNode(v.firstChild); const zr = g.getBoundingClientRect();
    return {t: v.textContent, top: Math.round(r.top), h: Math.round(r.height), fz: Math.round(fz), zeilen: Math.round(vr.height / fz), einheit_daneben: ur.left >= zr.right - 1 && ur.top < zr.bottom && ur.bottom > zr.top,
            ragt: Math.round(tr.right - r.right)}; })}; }"""
LANG = [["123,4", "km"], ["12.345", "m"], ["12.345", "m"], ["23:59", "Std."], ["99,9", "km/h"], ["12.345", "m"], ["100", "%"]]


@pytest.mark.parametrize("breite", [1024, 1280, 1440, 390])
def test_kennzahl_und_einheit_in_einer_zeile(pw, app, breite):
    b, pg = seite(pw, app, breite, weg=f"tour/{TOUR}")
    settled(pg)
    for vals in (None, LANG):
        m = pg.evaluate(FIGS, vals)
        assert len(m["figs"]) >= 5 and m["over"] == 0, m
        for f in m["figs"]:
            assert f["zeilen"] == 1 and f["einheit_daneben"] and f["ragt"] <= 0, (breite, f)          # eine Zeile, Einheit rechts neben der Zahl, nichts ragt aus der Kachel
        for top in {f["top"] for f in m["figs"]}:                                                  # gleich hohe Kacheln je Zeile
            assert len({f["h"] for f in m["figs"] if f["top"] == top}) == 1, (breite, m)
        assert len({f["h"] for f in m["figs"]}) == 1 and max(f["fz"] for f in m["figs"]) - min(f["fz"] for f in m["figs"]) <= 1, (breite, m)
    if breite >= 1024:
        assert m["figs"][0]["fz"] >= 36, m["figs"][0]                                              # die Zahl bleibt groß (nicht einfach alles klein gemacht)
    _shot(pg, f"kennzahlen-{breite}")
    assert not pg.errors, pg.errors
    b.close()


# ------------------------------------------------------------------  (6b) Notiz und Bewertung  ------------------------------------------------------------------

@pytest.mark.parametrize("breite,schema", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_notiz_eingeklappt_aufklappen_speichern(pw, app, breite, schema):
    _req(app, f"/api/tours/{TOUR}/note", {"note": ""})
    _req(app, f"/api/tours/{TOUR}/rating", {"stars": 0})
    b, pg = seite(pw, app, breite, schema, f"tour/{TOUR}")
    tnb, note = pg.locator("#tnb"), pg.locator("#note")
    # eingeklappt: eine schmale Zeile, kein Eingabefeld, kein Block „Meine Bewertung:“
    assert tnb.get_attribute("aria-expanded") == "false" and tnb.get_attribute("aria-controls") == "tnbody" and not note.is_visible()
    assert pg.locator("#tnp").inner_text() == "Notiz hinzufügen" and tnb.locator("svg").count() == 1
    g = pg.evaluate("() => { const r = s => document.querySelector(s).getBoundingClientRect(); return {n: r('#tnote').height, b: r('#tnb').height, w: r('#tnb').width, figs: r('#main > .figs').top, kopf: r('header.top').bottom}; }")
    assert g["b"] == 44 and g["n"] <= 50 and g["w"] >= 300, g
    assert "Meine Bewertung:" not in pg.locator("#main").inner_text()
    sr = pg.locator("#tmeta #starrow")                                                             # Sterne kompakt in der Zeile mit Sportart und Datum
    assert sr.count() == 1 and sr.get_attribute("role") == "group" and sr.get_attribute("aria-label") == "Meine Bewertung" and sr.locator("button.st").count() == 5
    box = pg.evaluate("() => { const m = document.querySelector('#tmeta').getBoundingClientRect(), s = document.querySelector('#starrow').getBoundingClientRect(), h = document.querySelector('#main h1').getBoundingClientRect(); return {in: s.top >= m.top - 1 && s.bottom <= m.bottom + 1, vorTitel: s.bottom <= h.top + 1, r: s.right, vw: innerWidth}; }")
    assert box["in"] and box["vorTitel"] and box["r"] <= box["vw"], box
    if breite < 700:
        assert min(pg.evaluate("() => [...document.querySelectorAll('#starrow .st')].map(b => b.getBoundingClientRect().height)")) >= 44
    # aufklappen: Feld sichtbar, Fokus im Feld
    tnb.click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'note'", timeout=T)
    assert tnb.get_attribute("aria-expanded") == "true" and note.is_visible() and pg.locator("#tnbody label").inner_text().startswith("Notiz zur Tour")
    farben = pg.evaluate("() => { const c = getComputedStyle(document.getElementById('note')); return [c.backgroundColor, c.color]; }")
    assert farben[0] != farben[1]
    pg.keyboard.type("Sonnig, Einkehr in der Hütte. Mit Anna und Ben unterwegs, weite Sicht bis zu den Alpen.")
    _shot(pg, f"notiz-offen-{breite}-{schema}")
    # erneuter Druck klappt zu und speichert; die Zeile zeigt den Anfang einzeilig gekürzt
    with pg.expect_response(lambda r: r.url.endswith(f"/api/tours/{TOUR}/note") and r.request.method == "POST") as resp:
        tnb.click()
    assert resp.value.ok
    pg.wait_for_function("() => document.getElementById('tnb').getAttribute('aria-expanded') === 'false' && document.getElementById('notes').textContent === 'Notiz gespeichert'", timeout=T)
    assert not note.is_visible() and pg.locator("#tnp").inner_text().startswith("Sonnig, Einkehr") and _notiz(app).startswith("Sonnig, Einkehr in der Hütte.")
    z = pg.evaluate("() => { const p = document.getElementById('tnp'), b = document.getElementById('tnb').getBoundingClientRect(); return {h: b.height, lh: p.getBoundingClientRect().height, cut: p.scrollWidth > p.clientWidth, over: document.documentElement.scrollWidth - innerWidth}; }")
    assert z["h"] == 44 and z["lh"] <= 24 and z["over"] == 0, z
    if breite < 700:
        assert z["cut"], z                                                                         # am Handy passt der Satz nicht in die Zeile: gekürzt mit Auslassung
    # Bewertung setzen und entfernen (Druck auf den gewählten Stern)
    pg.locator("#starrow .st").nth(3).click()
    pg.wait_for_function("() => document.querySelectorAll('#starrow .st.on').length === 4", timeout=T)
    assert pg.locator("#starrow .st").nth(3).get_attribute("aria-pressed") == "true" and pg.locator("#starrow .st").nth(3).get_attribute("title") == "Bewertung entfernen"
    assert pg.locator("#stclr").is_visible() == (breite >= 700)
    _shot(pg, f"notiz-zu-{breite}-{schema}")
    pg.locator("#starrow .st").nth(3).click()
    pg.wait_for_function("() => document.querySelectorAll('#starrow .st.on').length === 0", timeout=T)
    # Escape klappt zu (Fokus zurück auf die Zeile); Verlassen des Felds klappt zu und speichert
    tnb.click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'note'", timeout=T)
    pg.keyboard.press("Escape")
    pg.wait_for_function("() => document.getElementById('tnb').getAttribute('aria-expanded') === 'false' && document.activeElement.id === 'tnb'", timeout=T)
    tnb.click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'note'", timeout=T)
    pg.keyboard.press("End")
    pg.keyboard.type(" Ende.")
    with pg.expect_response(lambda r: r.url.endswith(f"/api/tours/{TOUR}/note") and r.request.method == "POST"):
        pg.locator("#tname").click()
    pg.wait_for_function("() => document.getElementById('tnb').getAttribute('aria-expanded') === 'false'", timeout=T)
    assert _notiz(app).endswith("Ende.") and not note.is_visible()
    # neu geladen: wieder eingeklappt, mit Vorschau
    pg.reload()
    bereit(pg, f"tour/{TOUR}")
    assert pg.locator("#tnb").get_attribute("aria-expanded") == "false" and not pg.locator("#note").is_visible() and pg.locator("#tnp").inner_text().startswith("Sonnig, Einkehr")
    assert not pg.errors, pg.errors
    b.close()


def test_notiz_offen_seite_verlassen_speichert_ohne_fehler(pw, app):
    """Rückfall aus der Entwicklung: Wird die Seite verlassen, während das Feld offen ist (Zurück-Taste, Adresse geändert – kein Klick, der das Feld vorher verlässt),
    lief das Zuklappen ins Leere (TypeError in tourNote). Jetzt: kein Fehler, und der getippte Text wird noch gespeichert."""
    _req(app, f"/api/tours/{TOUR}/note", {"note": ""})
    b, pg = seite(pw, app, 1280, weg=f"tour/{TOUR}")
    pg.locator("#tnb").click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'note'", timeout=T)
    pg.keyboard.type("Unterwegs getippt")
    pg.evaluate("() => { location.hash = '#/tours'; }")
    pg.wait_for_function("() => document.documentElement.dataset.view === 'tours' && !document.getElementById('tnote')", timeout=T)
    quiet(pg)
    assert not pg.errors, pg.errors
    for _ in range(50):                                                                            # das Speichern läuft nach dem Seitenwechsel noch durch
        if _notiz(app) == "Unterwegs getippt":
            break
        pg.wait_for_timeout(100)
    assert _notiz(app) == "Unterwegs getippt"
    gehe(pg, f"tour/{TOUR}")                                                                       # zurück: eingeklappt, mit dem Text als Vorschau
    pg.wait_for_function("() => { const p = document.getElementById('tnp'); return !!p && p.textContent === 'Unterwegs getippt'; }", timeout=T)
    assert pg.locator("#tnb").get_attribute("aria-expanded") == "false" and not pg.errors, pg.errors
    _req(app, f"/api/tours/{TOUR}/note", {"note": ""})
    b.close()


def test_betrachter_sieht_die_notiz_nur_als_text(pw, app):
    _req(app, f"/api/tours/{TOUR}/note", {"note": "Nur zum Lesen: Nebel am Gipfel."})
    b, pg = seite(pw, app, 390, weg="dash")
    pg.evaluate("() => { ME.user = {role: 'viewer', name: 'Oma'}; applyView(); }")
    pg.evaluate("(h) => { location.hash = h; }", f"#/tour/{TOUR}")
    pg.wait_for_selector("#tnro", timeout=T)
    assert pg.locator("#tnro").inner_text().strip() == "Nur zum Lesen: Nebel am Gipfel."
    assert pg.locator("#tnb").count() == 0 and pg.locator("#note").count() == 0 and pg.locator("#main textarea").count() == 0          # keine Eingabe, kein Knopf
    assert not pg.locator("#starrow").is_visible() and pg.locator("#slpg").count() == 0                                          # Betrachter: keine Bewertung, kein Seitenmenü
    _req(app, f"/api/tours/{TOUR}/note", {"note": ""})
    pg.evaluate("(id) => { BY[id].note = ''; }", TOUR)                                             # die Seite hat die Tourenliste schon geladen
    gehe_viewer = "(h) => { location.hash = h; }"
    pg.evaluate(gehe_viewer, "#/dash")
    pg.wait_for_selector("main.home #hlast", timeout=T)
    pg.evaluate(gehe_viewer, f"#/tour/{TOUR}")
    pg.wait_for_function("() => !!document.querySelector('#tl') && !!document.querySelector('#main > .figs')", timeout=T)
    quiet(pg)
    assert not pg.locator("#tnote").is_visible() and pg.locator("#tnro, #tnb, #note").count() == 0  # ohne Notiz steht für Betrachter nichts da
    b.close()


# ------------------------------------------------------------------  (7) Knöpfe  ------------------------------------------------------------------

# Abstand des Inhalts (Text, Symbole) zur oberen und unteren Innenkante (ohne Rahmen): die halbe Differenz ist die Abweichung von der Mitte
MITTIG = """() => { const out = [];
  for (const el of document.querySelectorAll('#main .btn, #main .chip, header.top .slpgb, .uimod .btn')) {
    if (el.offsetParent === null) continue;
    const r = el.getBoundingClientRect(); if (r.width < 4 || r.height < 4) continue;
    let top = 1e9, bot = -1e9, any = false; const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      let q = null;
      if (n.nodeType === 3) { if (!n.nodeValue.trim()) continue; const g = document.createRange(); g.selectNodeContents(n); q = g.getBoundingClientRect(); }
      else if (n.tagName === 'svg' || n.tagName === 'IMG') q = n.getBoundingClientRect(); else continue;
      const cs = getComputedStyle(n.nodeType === 3 ? n.parentElement : n);
      if (!q.width || !q.height || cs.visibility === 'hidden' || cs.position === 'absolute') continue;
      top = Math.min(top, q.top); bot = Math.max(bot, q.bottom); any = true;
    }
    if (!any) continue;
    const cs = getComputedStyle(el), d = ((top - r.top - parseFloat(cs.borderTopWidth)) - (r.bottom - parseFloat(cs.borderBottomWidth) - bot)) / 2;
    if (Math.abs(d) > 2) out.push({tag: el.tagName, id: el.id, cls: String(el.className), txt: el.textContent.trim().slice(0, 30), h: Math.round(r.height), ab: Math.round(d * 10) / 10});
  }
  return out; }"""
SEITEN = ["dash", "map", "tours", "trips", "areas", "photos", "stats", "places", "records", "wanderfuehrer", f"tour/{TOUR}", "admin", "admin?tab=pflege", "admin?tab=quellen", "account"]


@pytest.mark.parametrize("breite", [1280, 390])
def test_knopftext_senkrecht_mittig(pw, app, breite):
    b, pg = seite(pw, app, breite)
    # der gemeldete Fall: ein Link als kleiner umrandeter Knopf mit 44 px Mindesthöhe (Datenpflege „Ansehen“, „Zu den Fotos“, Verwaltung „Zur Datenpflege“)
    pg.evaluate("""() => { const d = document.createElement('div'); d.id = 'probe395'; d.style.cssText = 'display:flex;gap:8px;align-items:flex-start';
      d.innerHTML = '<a class="btn alt sm" href="#/dash" style="min-height:44px">Ansehen</a><button class="btn alt sm" style="min-height:44px">Neu prüfen</button><a class="btn" href="#/dash" style="min-height:60px">Zu den Fotos</a><label class="chip" style="min-height:40px">Wegen folgen</label>';
      document.getElementById('main').prepend(d); }""")
    m = pg.evaluate(MITTIG)
    assert pg.locator("#probe395 .btn, #probe395 .chip").count() == 4 and m == [], m
    assert pg.evaluate("() => [...document.querySelectorAll('#probe395 > *')].map(e => getComputedStyle(e).alignItems)") == ["center"] * 4
    pg.evaluate("() => document.getElementById('probe395').remove()")
    for weg in SEITEN:
        if weg != "dash":
            gehe(pg, weg)
        if weg.startswith("admin"):
            pg.wait_for_selector("#main .atabs, #main .panel", timeout=T)
        pg.evaluate("() => document.querySelectorAll('#main details').forEach(d => { d.open = true; })")
        quiet(pg)
        m = pg.evaluate(MITTIG)
        assert m == [], (breite, weg, m)
    if breite >= 700:                                                                              # auch im Menü der Kopfzeile und im Dialog
        gehe(pg, "dash")
        pg.locator("#slpgbtn").click()
        mm = pg.evaluate("""() => [...document.querySelectorAll('#slpgmenu .slvmi')].map(b => { const r = b.getBoundingClientRect(), t = b.querySelector('.slbt').getBoundingClientRect(); return Math.abs((t.top - r.top) - (r.bottom - t.bottom)) / 2; })""")
        assert len(mm) == 2 and max(mm) <= 2, mm
    else:
        gehe(pg, "dash")
        pg.locator("#tmore").click()
        pg.wait_for_selector("#morepg", timeout=T)
        assert pg.evaluate(MITTIG) == []
    assert not pg.errors, pg.errors
    b.close()


GELB = """() => { const p = document.createElement('i'); p.style.background = 'var(--yellow)'; document.body.appendChild(p); const y = getComputedStyle(p).backgroundColor; p.remove();
  return [...document.querySelectorAll('#main button, #main a.btn')].filter(e => e.offsetParent !== null && !e.classList.contains('chip') && getComputedStyle(e).backgroundColor === y).map(e => e.id || e.textContent.trim()); }"""


@pytest.mark.parametrize("breite,schema", [(1280, "light"), (1280, "dark"), (390, "light"), (390, "dark")])
def test_wanderfuehrer_genau_ein_gelber_knopf(pw, app, breite, schema):
    b, pg = seite(pw, app, breite, schema, "wanderfuehrer")
    pg.wait_for_selector("#gfadd", timeout=T)
    assert pg.evaluate(GELB) == ["gfadd"]                                                          # nur „Buch anlegen …“ ist der gelbe Hauptknopf
    ks = pg.evaluate("""() => ['gfadd', 'gffold', 'gfexp', 'gfimp'].map(i => { const e = document.getElementById(i), c = getComputedStyle(e), r = e.getBoundingClientRect();
      return {id: i, h: Math.round(r.height), fz: c.fontSize, rahmen: parseFloat(c.borderTopWidth) > 0 && c.borderTopStyle === 'solid', cls: e.className}; })""")
    assert len({k["h"] for k in ks}) == 1 and len({k["fz"] for k in ks}) == 1, ks                  # alle gleich groß
    assert all(k["rahmen"] for k in ks) and all("sm" not in k["cls"].split() for k in ks), ks      # die anderen umrandet; Größe wie auf den anderen Seiten (kein .sm)
    assert ks[0]["h"] >= (44 if breite < 700 else 34), ks
    assert [k["cls"] for k in ks[1:]] == ["btn alt"] * 3
    assert pg.evaluate(MITTIG) == [] and pg.evaluate("() => document.documentElement.scrollWidth - innerWidth") == 0
    _shot(pg, f"wanderfuehrer-{breite}-{schema}")
    assert not pg.errors, pg.errors
    b.close()


# ------------------------------------------------------------------  Version, Texte, Regeln  ------------------------------------------------------------------

def test_version_texte_und_leitfaden():
    from app import config
    assert config.VERSION.startswith("3.105.3 · Meine Touren")
    js = ROOT / "app" / "static" / "js"
    assert 'SL_APPV = "3.105.3"' in (js / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v239"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    i18n = (js / "00-i18n-neu.js").read_text(encoding="utf-8")
    for de in ("Diese Seite", "Notiz hinzufügen", "Notiz zur Tour bearbeiten"):                    # neue Texte in vier Sprachen
        zeile = next(z for z in i18n.splitlines() if z.startswith(de + " || "))
        assert len([t for t in zeile.split(" || ") if t.strip()]) == 4, zeile
    lf = (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    assert "höchstens **einen gelben Hauptknopf**" in lf and "„Diese Seite“" in lf and "Einklappbare Eingabe" in lf
    assert (ROOT / "docs" / "versionen" / "3.97.0.md").read_text(encoding="utf-8").startswith("# 3.97.0")
    assert "Version 3.97.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "[3.97.0](3.97.0.md)" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    assert "Ab 3.97.0" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    teil = css[css.index("3.97.0 Oberfläche"):]
    assert "@media (prefers-color-scheme" not in teil and "@media(prefers-color-scheme" not in teil                                                      # hell/dunkel nur über die globalen Farben
    wf = (js / "10-auswertung.js").read_text(encoding="utf-8")
    assert 'class="btn" id="gfadd"' in wf and all(f'class="btn alt" id="{i}"' in wf for i in ("gffold", "gfnames", "gfexp", "gfimp"))
