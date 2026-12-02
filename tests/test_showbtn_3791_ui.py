"""3.79.1 – Einheitliche Bedienknöpfe (Browser, Chromium): Diashow-Seite, Foto-Viewer (#lb), Einzelbild-Show (show.html, Link ohne Konto), Baustein „Erinnerungen“.
Je Oberfläche: alle Knöpfe gleich groß (≥ 48 px), rund, ohne Rahmen und Schatten, Symbol (SVG, Strich 1,9, runde Enden) mittig (≤ 1 px), kein Überlauf bei 390 px,
Tastatur-Fokus sichtbar, einheitliche Begriffe, Klick auf das Symbol bedient den Knopf. Mit TS_SHOTS=<Ordner> entstehen Screenshots (…-390/-1280)."""
import json
import os
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.test_erinnerungen_ui import T, app, browser, close, put, ready  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401

IMG = "data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='800' height='600'%3E%3Crect width='800' height='600' fill='%236a8f6a'/%3E%3C/svg%3E"

# Messung aller sichtbaren .sbtn unterhalb von root: Größe, Form, Symbol-Mitte (Union der Pfad-Kästen) gegen Knopf-Mitte; Textknöpfe (Tempo): Mitte des Textes
MESS = """root => [...document.querySelectorAll(root + ' .sbtn')].filter(b => { const r = b.getBoundingClientRect(); return r.width > 0 && getComputedStyle(b).visibility !== 'hidden'; }).map(b => {
  const r = b.getBoundingClientRect(), cs = getComputedStyle(b), svg = b.querySelector('svg');
  let box = null;
  if (svg) { const ps = [...svg.querySelectorAll('path, circle, line, rect')].map(p => p.getBoundingClientRect()); box = {l: Math.min(...ps.map(p => p.left)), r: Math.max(...ps.map(p => p.right)), t: Math.min(...ps.map(p => p.top)), b: Math.max(...ps.map(p => p.bottom))}; }
  else if (b.firstChild && b.firstChild.nodeType === 3) { const g = document.createRange(); g.selectNodeContents(b); const q = g.getBoundingClientRect(); box = {l: q.left, r: q.right, t: q.top, b: q.bottom}; }
  const sv = svg ? getComputedStyle(svg) : null;
  return {id: b.id || b.className, w: r.width, h: r.height, left: r.left, right: r.right, top: r.top, bottom: r.bottom, radius: cs.borderRadius, border: cs.borderTopWidth, shadow: cs.boxShadow, text: b.textContent.trim(), label: b.getAttribute('aria-label'), title: b.title,
    dx: box ? (box.l + box.r) / 2 - (r.left + r.width / 2) : null, dy: box ? (box.t + box.b) / 2 - (r.top + r.height / 2) : null, pill: b.classList.contains('sb-pill'),
    sw: sv && sv.strokeWidth, cap: sv && sv.strokeLinecap, join: sv && sv.strokeLinejoin, fill: sv && sv.fill};
})"""
SB = {"Untertitel", "Vorheriges Foto", "Nächstes Foto", "Pause", "Abspielen", "Vollbild", "Vollbild beenden", "Diashow teilen", "Schließen", "Tempo", "Karte", "Kommentare"}


def pruefen(pg, root, name, width, min_n=3, rund=True):
    """Alle Knöpfe einer Oberfläche: gleiche Größe, ≥ 48 px, Form, Symbol, mittig, im Fenster."""
    m = pg.evaluate(MESS, root)
    assert len(m) >= min_n, (name, m)
    runde = [b for b in m if not b["pill"]]
    assert len({(round(b["w"]), round(b["h"])) for b in runde}) == 1, (name, [(b["id"], b["w"], b["h"]) for b in runde])       # alle runden Knöpfe gleich groß
    for b in m:
        assert b["h"] >= 48 and b["w"] >= 48, (name, b["id"], b["w"], b["h"])
        assert b["border"] == "0px" and b["shadow"] == "none", (name, b)                                                           # kein Rahmen-/Schatten-Mix
        assert b["radius"] != "0px", (name, b)                                                                                     # rund
        assert b["left"] >= -0.5 and b["right"] <= width + 0.5 and b["top"] >= -0.5 and b["bottom"] <= pg.evaluate("innerHeight") + 0.5, (name, b)
        if not b["pill"]:
            assert abs(b["dx"]) <= 1 and abs(b["dy"]) <= 1, (name, b["id"], b["dx"], b["dy"])                                      # Symbol bzw. Text mittig
            assert b["w"] == b["h"], (name, b)
        if b["sw"]:
            assert b["sw"] == "1.9px" and b["cap"] == "round" and b["join"] == "round" and b["fill"] == "none", (name, b)             # ein Symbolstil
        assert (b["label"] and b["title"]) if not b["pill"] else b["text"], (name, b)
        if not b["pill"] and b["label"] not in ("Tempo",) and not b["label"].startswith("Kommentare"):
            assert b["label"] in SB, (name, b["label"])                                                                             # einheitliche Begriffe
    assert pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, name                                              # kein Überlauf
    return m


def fokus(pg, n=3, start=None):
    """Tab-Taste (ab Knopf start): der fokussierte Knopf hat einen sichtbaren Ring."""
    if start:
        pg.locator(start).focus()
    for _ in range(n):
        pg.keyboard.press("Tab")
        if pg.evaluate("document.activeElement && document.activeElement.classList.contains('sbtn')"):
            break
    cs = pg.evaluate("(() => { const e = document.activeElement; const s = getComputedStyle(e); return {sbtn: e.classList.contains('sbtn'), st: s.outlineStyle, w: parseFloat(s.outlineWidth)}; })()")
    assert cs["sbtn"] and cs["st"] != "none" and cs["w"] >= 2, cs


def shot(pg, name, width):
    if os.environ.get("TS_SHOTS"):
        Path(os.environ["TS_SHOTS"]).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(os.environ["TS_SHOTS"]) / f"{name}-{width}.png"))


@pytest.mark.parametrize("width", [390, 1280])
def test_diashow_seite(pw, app, width):
    pg = browser(pw, app, width=width, height=800, wait=False, touch=(width == 390))
    try:
        pg.add_init_script("try { Object.defineProperty(window, 'PresentationRequest', {value: undefined, configurable: true}); } catch (e) {}")      # ohne Cast-Web-Sender: Knopfreihe wie bisher (3.83.0 zeigt in Chromium zusätzlich #bcast)
        pg.goto(f"{app}/slideshow.html?sec=15")
        pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent)", timeout=T)
        pg.mouse.move(width / 2, 300)
        assert pg.evaluate("!document.querySelector('#ctl').classList.contains('off')")
        m = pruefen(pg, "#ctl", "Diashow", width, min_n=7)
        assert [b["id"] for b in m] == ["bprv", "bpp", "bnxt", "bspd", "bshr", "bfs", "bx"]                                       # gleiche Reihenfolge auf Handy und Desktop
        shot(pg, "diashow-nachher", width)
        fokus(pg)
        cap = lambda: pg.inner_text("#cap")
        pg.mouse.move(width / 2, 300); pg.locator("#bnxt svg").click()                                                              # Klick auf das Symbol
        assert "(2/" in cap(), cap()
        pg.mouse.move(width / 2, 320); pg.locator("#bprv svg").click()
        assert "(1/" in cap(), cap()
        pg.mouse.move(width / 2, 300); pg.locator("#bpp svg").click()
        assert pg.get_attribute("#bpp", "aria-label") == "Abspielen" and pg.evaluate("document.querySelector('#bpp path').getAttribute('d')").startswith("M7 5")
        pg.mouse.move(width / 2, 320); pg.locator("#bpp svg").click()
        assert pg.get_attribute("#bpp", "aria-label") == "Pause"
        before = pg.inner_text("#bspd")
        pg.mouse.move(width / 2, 300); pg.locator("#bspd").click()
        assert pg.inner_text("#bspd") != before
        pg.keyboard.press("Space")                                                                                                 # Leertaste: Pause (nur einmal, auch mit Fokus im Knopf)
        assert pg.get_attribute("#bpp", "aria-label") == "Abspielen"
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("width", [390, 1280])
def test_foto_viewer(pw, app, width):
    pg = browser(pw, app, width=width, height=800, wait=False)
    try:
        pg.evaluate("src => openLb([{id: 1, src, taken_ts: 1700000000}, {id: 2, src, taken_ts: 1700000100}], 0)", IMG)
        expect(pg.locator("#lb")).to_be_visible()
        m = pruefen(pg, "#lb", "Viewer", width, min_n=3)
        assert [b["label"] for b in m] == ["Vorheriges Foto", "Nächstes Foto", "Schließen"]
        shot(pg, "viewer-nachher", width)
        fokus(pg, start='#lb [data-a="prev"]')
        pg.locator('#lb [data-a="next"] svg').click()
        expect(pg.locator("#lbc")).to_contain_text("2/2")
        pg.locator('#lb [data-a="prev"] svg').click()
        expect(pg.locator("#lbc")).to_contain_text("1/2")
        pg.locator('#lb [data-a="close"] svg').click()
        expect(pg.locator("#lb")).to_be_hidden()
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def _link(app):
    req = urllib.request.Request(app + "/api/tours/h0/share", method="POST", data=json.dumps({"show": True, "days": 7, "comments": True}).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return app + json.loads(r.read())["url"]


@pytest.mark.parametrize("width", [390, 1280])
def test_einzelbild_show(pw, app, width):
    link = _link(app)
    pg = browser(pw, app, width=width, height=800, wait=False)
    try:
        pg.goto(link)
        pg.wait_for_selector("#h:not(:empty)", timeout=T)
        pg.wait_for_function("() => document.querySelector('#cb').style.display !== 'none'", timeout=T)                            # Kommentare an: alle Knöpfe sichtbar
        m = pruefen(pg, "#bot", "Show", width, min_n=5)
        assert [b["id"] for b in m][:3] == ["pv", "pl", "nx"] and m[-1]["id"] == "fs"
        shot(pg, "show-nachher", width)
        fokus(pg)
        pg.locator("#nx svg").click()
        pg.wait_for_function("() => /^2 \\//.test(document.querySelector('#cnt').textContent)", timeout=T)
        pg.locator("#pv svg").click()
        pg.locator("#pl svg").click()
        assert pg.get_attribute("#pl", "aria-label") == "Abspielen"
        pg.locator("#pl svg").click()
        assert pg.get_attribute("#pl", "aria-label") == "Pause"
        pg.locator("#cb svg").click()
        expect(pg.locator("#cm")).to_be_visible()
        pg.locator("#cmx svg").click()
        expect(pg.locator("#cm")).to_be_hidden()
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("width", [390, 1280])
def test_baustein_erinnerungen(pw, app, width):
    put(app, {"mode": "best", "n": 6, "view": "show", "shuffle": True, "link": True}, w="voll")
    pg = browser(pw, app, width=width, height=900)
    try:
        pg.locator("#hmemsec").scroll_into_view_if_needed()
        m = pruefen(pg, "#hmemsec", "Erinnerungen", width, min_n=5)
        assert {b["text"] for b in m if b["pill"]} >= {"Neu mischen", "Diashow starten", "Zufalls-Diashow"}
        assert all(b["h"] == 48 for b in m), [(b["id"], b["h"]) for b in m]                                                        # Textknöpfe und Rundknöpfe gleich hoch
        for sel in (".ernew", ".erdia", ".erzufall"):
            assert pg.locator(f"#hmemsec {sel} svg").count() == 1, sel
        if os.environ.get("TS_SHOTS"):
            Path(os.environ["TS_SHOTS"]).mkdir(parents=True, exist_ok=True)
            pg.locator("#hmemsec").screenshot(path=str(Path(os.environ["TS_SHOTS"]) / f"erinnerungen-nachher-{width}.png"))
        fokus(pg, start="#hmemsec .ernew")
        pg.locator("#hmemsec .ernext svg").click()
        pg.locator("#hmemsec .erpp svg").click()
        assert pg.get_attribute("#hmemsec .erpp", "aria-label") in ("Abspielen", "Pause")
        assert not pg.errors, pg.errors
    finally:
        close(pg)
