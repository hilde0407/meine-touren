"""3.112.0 – Gerätecheck (Browser, Chromium): nur mit Entwicklermodus (Schalter in der Verwaltung, localStorage mt_debug) sichtbar und erreichbar;
Messung mit Attrappe (kurz) und einmal mit der echten 3D-Standardszene (verkürzt); Ergebnis mit Ampel, „Ergebnis kopieren“, ohne persönliche Daten; vier Sprachen; 390 px.
Der Browser wird mit about:blank und close geschlossen."""
import re
import time

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet
from tests.test_gleitschirm_3105_ui import NO_WEBGL, pw, webgl  # noqa: F401
from tests.test_ski_3108_ui import _seite, _shot
from tests.test_wander_3112_ui import app  # noqa: F401

DBG = "try { localStorage.setItem('mt_debug', '1'); } catch (e) {}"


def _zu(pg):
    try:
        pg.goto("about:blank")
    except Exception:
        pass
    pg.b_.close()
    time.sleep(0.5)


def _hin(pg, app, hash_):
    pg.goto(f"{app['url']}/#{hash_}")
    quiet(pg, 600)


def test_ohne_entwicklermodus_nirgends_sichtbar(pw, app):
    pg = _seite(pw, app, "w1", "", width=390)
    try:
        pg.wait_for_selector("#waein", timeout=T)
        assert "geraetecheck" not in pg.evaluate("() => document.body.innerHTML.replace(/<script[^>]*><\\/script>/g, '')").lower()
        # Verwaltung: kein Feld, kein Link
        _hin(pg, app, "/admin")
        pg.wait_for_selector("#dbgsw", state="attached", timeout=4 * T)
        assert pg.locator("#gcpanel").count() == 0 and pg.locator('a[href="#/geraetecheck"]').count() == 0
        # Mehr-Menü am Handy
        pg.locator("#tmore").click()
        pg.wait_for_selector(".moregrid", timeout=T)
        assert pg.locator('a[href="#/geraetecheck"]').count() == 0
        pg.keyboard.press("Escape")
        # direkter Link: nur der Hinweis, keine Prüfung
        _hin(pg, app, "/geraetecheck")
        expect(pg.locator("#main h2")).to_have_text("Nur im Entwicklermodus", timeout=4 * T)
        assert pg.locator("#gcgo").count() == 0 and pg.locator("#gcres").count() == 0 and pg.locator("#gccv").count() == 0
        expect(pg.locator('#main a[href="#/admin"]')).to_be_visible()
        assert not pg.errors, pg.errors
    finally:
        _zu(pg)


def test_mit_entwicklermodus_eintraege_und_messung(pw, app):
    pg = _seite(pw, app, "w1", "", width=390, init=DBG)
    try:
        pg.wait_for_selector("#waein", timeout=T)
        _hin(pg, app, "/admin")
        pg.wait_for_selector("#gcpanel", timeout=4 * T)
        expect(pg.locator('#gcpanel a[href="#/geraetecheck"]')).to_have_text("Gerätecheck öffnen")
        pg.locator("#tmore").click()
        pg.wait_for_selector('.moregrid a[href="#/geraetecheck"]', timeout=T)
        pg.locator('.moregrid a[href="#/geraetecheck"]').click()
        pg.wait_for_selector("#gcgo", timeout=4 * T)
        pg.evaluate("() => { GC_MESS.dauerMs = 400; GC_MESS.szene = async () => ({abstaende: [0,0,0].concat(Array(60).fill(16.7)), verdeckt: false}); }")
        pg.locator("#gcgo").click()
        pg.wait_for_selector("#gcres:not([hidden]) .gczeile", timeout=4 * T)
        assert pg.locator(".gczeile").count() == 7
        fps = pg.locator('.gczeile:has-text("Bildrate")')
        expect(fps.locator(".gcl")).to_have_attribute("data-s", "gruen")
        expect(fps.locator(".gcl")).to_have_text("In Ordnung")
        gesamt = pg.locator(".gcgesamt .gcl").get_attribute("data-s")
        assert gesamt in ("gruen", "gelb", "rot")
        txt = pg.locator("#gctext").input_value()
        assert re.match(r"Gerätecheck Meine Touren\nApp: \d+\.\d+\.\d+\nHandy: ", txt) and "Bildrate (3D-Test): 60 Bilder/s" in txt
        for verboten in ("Wanderung Testberg", "127.0.0.1", "http://", "localhost"):
            assert verboten not in txt, verboten
        pg.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=app["url"])
        pg.locator("#gccopy").click()
        expect(pg.locator("#gcok")).to_have_text("Kopiert", timeout=T)
        assert pg.evaluate("() => navigator.clipboard.readText()") == txt
        # Layout 390 px: kein Überlauf, Knopfhöhe
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        assert pg.locator("#gcgo").bounding_box()["height"] >= 39.5 and pg.locator("#gccopy").bounding_box()["height"] >= 39.5
        _shot(pg, "gc-390.png")
        assert not pg.errors, pg.errors
    finally:
        _zu(pg)


def test_fehlerzaehler_zaehlt_in_der_seite(pw, app):
    pg = _seite(pw, app, "w1", "", width=390, init=DBG)
    try:
        pg.wait_for_selector("#waein", timeout=T)
        pg.evaluate("() => { setTimeout(() => { throw new Error('Testfehler https://geheim.example/pfad/datei.js?x=1'); }, 0); Promise.reject(new Error('abgelehnt')); }")
        quiet(pg, 500)
        z = pg.evaluate("() => ({a: __fz.anzahl, u: __fz.abgelehnt, l: __fz.letzte.map(x => x.text).join('|')})")
        assert z["a"] >= 1 and z["u"] >= 1 and "geheim.example" not in z["l"] and "datei.js" in z["l"]
        _hin(pg, app, "/geraetecheck")
        pg.wait_for_selector("#gcgo", timeout=4 * T)
        pg.evaluate("() => { GC_MESS.szene = async () => ({abstaende: [0,0,0].concat(Array(60).fill(16.7)), verdeckt: false}); }")
        pg.locator("#gcgo").click()
        pg.wait_for_selector("#gcres:not([hidden]) .gczeile", timeout=4 * T)
        f = pg.locator('.gczeile:has-text("Fehler seit dem Start")')
        expect(f.locator(".gcl")).to_have_attribute("data-s", re.compile("gelb|rot"))
        assert "Letzte Fehler" in pg.locator("#gctext").input_value() and "geheim.example" not in pg.locator("#gctext").input_value()
    finally:
        _zu(pg)


def test_verdeckte_messung_ist_grau(pw, app):
    pg = _seite(pw, app, "w1", "", width=390, init=DBG)
    try:
        pg.wait_for_selector("#waein", timeout=T)
        _hin(pg, app, "/geraetecheck")
        pg.wait_for_selector("#gcgo", timeout=4 * T)
        pg.evaluate("() => { GC_MESS.szene = async () => ({abstaende: [], verdeckt: true}); }")
        pg.locator("#gcgo").click()
        pg.wait_for_selector("#gcres:not([hidden]) .gczeile", timeout=4 * T)
        f = pg.locator('.gczeile:has-text("Bildrate")')
        expect(f.locator(".gcl")).to_have_attribute("data-s", "grau")
    finally:
        _zu(pg)


def test_echte_szene_kurz(pw, app, webgl):  # noqa: F811
    pg = _seite(pw, app, "w1", "", width=390, init=DBG)
    try:
        pg.wait_for_selector("#waein", timeout=T)
        _hin(pg, app, "/geraetecheck")
        pg.wait_for_selector("#gcgo", timeout=4 * T)
        pg.evaluate("() => { GC_MESS.dauerMs = 1500; }")
        pg.locator("#gcgo").click()
        pg.wait_for_selector("#gcres:not([hidden]) .gczeile", timeout=8 * T)
        w = pg.locator('.gczeile:has-text("WebGL")')
        expect(w).to_contain_text("WebGL")
        assert pg.locator('.gczeile:has-text("Bildrate")').count() == 1
        f = pg.locator('.gczeile:has-text("Bildrate")').locator(".gcl").get_attribute("data-s")
        assert f in ("gruen", "gelb", "rot", "grau")                    # Wert hängt vom Rechner ab; die Szene muss laufen und werten
        assert "nicht gemessen" not in pg.locator('.gczeile:has-text("Bildrate")').inner_text() or f == "grau"
        _shot(pg, "gc-echt-390.png")
        assert not pg.errors, pg.errors
    finally:
        _zu(pg)


DEUTSCH = re.compile(r"\b(Gerätecheck|Prüfen|Ergebnis|Gesamtergebnis|Eingeschränkt|Speicherplatz|Verbindung|Bildrate|kopieren|Entwicklermodus|Vordergrund|Sekunden)\b")


@pytest.mark.parametrize("lang", ["en", "fr", "es"])
def test_sprachen_ohne_deutsche_reste(pw, app, lang):
    pg = _seite(pw, app, "w1", "", width=390, init=DBG, lang=lang)
    try:
        pg.wait_for_selector("#waein", timeout=T)
        _hin(pg, app, "/geraetecheck")
        pg.wait_for_selector("#gcgo", timeout=4 * T)
        pg.evaluate("() => { GC_MESS.szene = async () => ({abstaende: [0,0,0].concat(Array(60).fill(70)), verdeckt: false}); }")
        pg.locator("#gcgo").click()
        pg.wait_for_selector("#gcres:not([hidden]) .gczeile", timeout=4 * T)
        quiet(pg, 600)
        txt = pg.evaluate("() => document.querySelector('#main .inner').innerText")
        for z in pg.locator("#gcres [data-notr]").all():                      # technische Werte bleiben absichtlich deutsch/unübersetzt
            txt = txt.replace(z.inner_text(), "")
        txt = re.sub(r"(?i)\bpas\b", "", txt)
        m = DEUTSCH.search(txt)
        assert not m, (lang, m.group(0), txt[:400])
    finally:
        _zu(pg)
