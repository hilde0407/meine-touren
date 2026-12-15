"""3.98.0 – Filterzeile der Tourenliste und kompakter Kopf der Statistik (Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch und Englisch):
Tourenliste: eine Zeile (Suche, Sportart, Sortierung, „Filter“), Zusatzfilter hinter dem Knopf (Computer: Popover ohne Verschiebung der Liste, Handy: unter der Zeile), Zähler, Chips,
Chip entfernen, „Alle zurücksetzen“, Escape und Fokusrückgabe, Adress-Parameter; Statistik: eine Zeile mit Zeitraum und Sportart, erste Kennzahl am Handy ohne Rollen sichtbar,
jede Zeitraum-Option wirkt, Adress-Parameter. Screenshots mit TS_SHOTS=<Ordner>."""
import re

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import filter_oeffnen, quiet
from tests.test_bausteine_ui import T, _browser, _shot  # noqa: F401
from tests.test_bausteine_ui import app, pw  # noqa: F401  (Fixtures)

GROESSEN = [(390, 844), (1280, 850)]


def _liste(pw, app, hash_="#/tours", lang="de", **kw):
    pg = _browser(pw, app, locale="en-US" if lang == "en" else "de-DE", **kw)
    pg.goto(f"{app}/")
    pg.evaluate("(l) => { try { sessionStorage.removeItem('tf'); localStorage.setItem('lang', l); } catch (e) {} }", lang)
    pg.goto(f"{app}/{hash_}")
    pg.reload()
    pg.wait_for_selector("#tl a.tr, #tl .empty", timeout=T)
    pg.wait_for_function("() => document.fonts.status === 'loaded'", timeout=T)
    return pg


def _hash_hat(pg, teil):
    pg.wait_for_function("(t) => location.hash.includes(t)", arg=teil, timeout=T)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("w,h", GROESSEN)
def test_filterzeile_zaehler_chips_zuruecksetzen(pw, app, w, h, scheme):
    pg = _liste(pw, app, width=w, height=h, scheme=scheme, dpr=2 if w < 600 else 1)
    try:
        for i in ("q", "fs", "so", "fmore"):
            expect(pg.locator("#" + i)).to_be_visible(timeout=T)
        for i in ("fy", "fz", "fb", "fr", "fg", "ft"):
            expect(pg.locator("#" + i)).to_be_hidden()
        expect(pg.locator("#fchips")).to_be_hidden()
        assert pg.evaluate("() => document.querySelectorAll('#flt > select, #flt > input, #flt > button').length") == 4
        if w >= 1000:                                                                                  # Computer: wirklich eine Zeile
            tops = pg.evaluate("() => ['q', 'fs', 'so', 'fmore'].map(i => Math.round(document.getElementById(i).getBoundingClientRect().top))")
            assert max(tops) - min(tops) <= 3, tops
        else:
            assert pg.evaluate("() => document.querySelector('#flt').getBoundingClientRect().height") < 200
        top0 = pg.evaluate("() => document.querySelector('#tl').getBoundingClientRect().top")
        filter_oeffnen(pg)
        assert pg.get_attribute("#fmore", "aria-expanded") == "true"
        if w >= 1000:                                                                                  # Popover: überlagert, schiebt die Liste nicht
            assert pg.evaluate("() => document.querySelector('#tl').getBoundingClientRect().top") == top0
            r = pg.evaluate("() => { const b = document.querySelector('#fxtra').getBoundingClientRect(); return [b.left >= 0, b.right <= innerWidth, getComputedStyle(document.querySelector('#fxtra')).position]; }")
            assert r == [True, True, "absolute"], r
        _shot(pg, f"filterzeile-{w}-{scheme}-offen.png", full=False)
        total = int(pg.evaluate("() => document.querySelector('#cnt').textContent.match(/^(\\d+)/)[1]"))
        pg.select_option("#fz", "winter")
        pg.wait_for_function("() => document.querySelector('#fcnt').textContent === '1'", timeout=T)
        pg.select_option("#fb", "3")
        pg.wait_for_function("() => document.querySelector('#fcnt').textContent === '2'", timeout=T)
        chips = pg.evaluate("() => [...document.querySelectorAll('#fchips .fchip')].map(c => c.textContent.trim().replace(/\\s+/g, ' '))")
        assert len(chips) == 2 and chips[0].startswith("Jahreszeit: Winterhalbjahr") and chips[1].startswith("Bewertung: ab"), chips
        expect(pg.locator("#fclear")).to_be_visible()
        assert pg.inner_text("#fclear").strip() == "Alle zurücksetzen"
        assert pg.get_attribute("#fmore", "aria-label") == "Filter (2 aktiv)"
        # Escape schließt, Fokus zurück an „Filter“
        pg.locator("#fz").focus()
        pg.keyboard.press("Escape")
        expect(pg.locator("#fxtra")).to_be_hidden()
        assert pg.evaluate("() => document.activeElement.id") == "fmore" and pg.get_attribute("#fmore", "aria-expanded") == "false"
        expect(pg.locator("#fchips")).to_be_visible()                                                  # aktive Filter bleiben sichtbar
        _shot(pg, f"filterzeile-{w}-{scheme}-chips.png", full=False)
        # Chip entfernen: der Filter fällt weg, der Fokus geht an den Nachbar-Chip
        pg.locator('#fchips .fchip[data-f="fz"]').click()
        pg.wait_for_function("() => document.querySelector('#fcnt').textContent === '1' && document.querySelector('#fz').value === '' && document.querySelector('#fb').value === '3'", timeout=T)
        assert pg.evaluate("() => document.activeElement.dataset.f") == "fb"
        # Alle zurücksetzen
        pg.select_option("#fz", "sommer") if pg.locator("#fz").is_visible() else (filter_oeffnen(pg), pg.select_option("#fz", "sommer"))
        pg.wait_for_function("() => document.querySelector('#fcnt').textContent === '2'", timeout=T)
        pg.locator("#fclear").click()
        pg.wait_for_function("() => document.querySelector('#fcnt').hidden && document.querySelector('#fchips').hidden && document.querySelector('#fz').value === '' && document.querySelector('#fb').value === ''", timeout=T)
        assert int(pg.evaluate("() => document.querySelector('#cnt').textContent.match(/^(\\d+)/)[1]")) == total
        assert pg.evaluate("() => document.activeElement.id") == "fmore"
        # Klick daneben schließt das Popover (Computer)
        if w >= 1000:
            filter_oeffnen(pg)
            pg.mouse.click(40, 700)
            expect(pg.locator("#fxtra")).to_be_hidden()
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_tastatur_oeffnen_und_adressparameter(pw, app):
    pg = _liste(pw, app, "#/tours?z=sommer", width=1280, height=850)
    try:
        # aus der Adresse gesetzter Filter ist sofort als Chip und Zähler sichtbar, das Popover bleibt zu
        expect(pg.locator("#fxtra")).to_be_hidden()
        assert pg.inner_text("#fcnt") == "1" and pg.locator("#fchips .fchip").count() == 1
        # Tastatur: Enter öffnet und setzt den Fokus in das erste Feld
        pg.locator("#fmore").focus()
        pg.keyboard.press("Enter")
        expect(pg.locator("#fxtra")).to_be_visible()
        assert pg.evaluate("() => document.activeElement.id") == "fy"
        y = pg.evaluate("() => [...document.querySelectorAll('#fy option')].map(o => o.value).filter(v => v !== '0')[0]")
        pg.select_option("#fy", y)
        pg.wait_for_function("() => document.querySelector('#fcnt').textContent === '2'", timeout=T)
        _hash_hat(pg, "z=sommer")
        _hash_hat(pg, "y=" + y)
        # Chip entfernen nimmt den Parameter aus der Adresse
        pg.locator('#fchips .fchip[data-f="fz"]').click()
        pg.wait_for_function("() => !location.hash.includes('z=sommer')", timeout=T)
        assert "y=" + y in pg.evaluate("() => location.hash")
        # geteilter Link: Neuladen stellt Zähler und Chip wieder her
        pg.reload()
        pg.wait_for_selector("#tl a.tr, #tl .empty", timeout=T)
        assert pg.inner_text("#fcnt") == "1" and pg.inner_text('#fchips .fchip[data-f="fy"]').replace("\n", " ").strip().startswith("Zeitraum: " + y)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("w,h", GROESSEN)
def test_englisch(pw, app, w, h):
    pg = _liste(pw, app, "#/tours?z=winter", lang="en", width=w, height=h)
    try:
        assert pg.inner_text("#fmore").strip().startswith("Filter") and pg.get_attribute("#fmore", "aria-label") == "Filter (1 active)"
        chip = pg.inner_text('#fchips .fchip[data-f="fz"]').replace("\n", " ").strip()
        assert chip.startswith("Season:") and "Winter" in chip, chip
        assert pg.inner_text("#fclear").strip() == "Reset all"
        assert pg.get_attribute('#fchips .fchip[data-f="fz"]', "aria-label").endswith("Remove filter")
        filter_oeffnen(pg)
        assert pg.locator(".fxk").all_inner_texts() == ["Period", "Season", "Rating", "Region", "Area", "Keyword"]
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def _stat(pw, app, hash_="#/stats", lang="de", **kw):
    pg = _browser(pw, app, locale="en-US" if lang == "en" else "de-DE", **kw)
    pg.goto(f"{app}/")
    pg.evaluate("(l) => { try { localStorage.setItem('lang', l); } catch (e) {} }", lang)
    pg.goto(f"{app}/{hash_}")
    pg.wait_for_selector("#stf #stz", timeout=T)
    pg.wait_for_function("() => document.fonts.status === 'loaded' && !!document.querySelector('#tls-kpi .fig .v')", timeout=T)
    return pg


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("w,h", GROESSEN)
def test_statistik_eine_zeile_erste_kennzahl(pw, app, w, h, scheme):
    pg = _stat(pw, app, width=w, height=h, scheme=scheme, dpr=2 if w < 600 else 1)
    try:
        assert pg.locator("#stf .years, #stf #sch, #stf .stz").count() == 0                              # keine Jahres-Reiter, keine Chip-Zeilen mehr
        tops = pg.evaluate("() => ['stz', 'sts'].map(i => Math.round(document.getElementById(i).getBoundingClientRect().top))")
        assert abs(tops[0] - tops[1]) <= 2, tops
        hs = pg.evaluate("() => [...document.querySelectorAll('#stz, #sts')].map(e => Math.round(e.getBoundingClientRect().height))")
        assert all(x >= (40 if w < 600 else 36) for x in hs), hs
        opts = pg.evaluate("() => [...document.querySelectorAll('#stz option')].map(o => o.textContent.trim())")
        assert opts[0] == "Gesamte Zeit" and opts[-1] == "Von–bis …" and "Letzte 12 Monate" in opts and "Letzte 90 Tage" in opts, opts
        assert any("Laufendes Jahr" in o for o in opts) and any("Vorjahr" in o for o in opts), opts
        jahre = [int(re.match(r"\d{4}", o).group()) for o in opts if re.match(r"\d{4}", o)]
        assert jahre == sorted(jahre, reverse=True) and len(jahre) >= 2, jahre                           # Regel 7: Jahre absteigend
        # erste Kennzahl ohne Rollen sichtbar
        r = pg.evaluate("() => { const b = document.querySelector('#tls-kpi .fig .v').getBoundingClientRect(); return {bottom: b.bottom, h: innerHeight, scroll: scrollY}; }")
        assert r["scroll"] == 0 and 0 < r["bottom"] <= r["h"], r
        expect(pg.locator("#stf .recaplink")).to_be_visible()                                              # Jahresrückblick bleibt
        _shot(pg, f"statistik-{w}-{scheme}.png", full=False)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("w,h", GROESSEN)
def test_statistik_jede_zeitraum_option_wirkt(pw, app, w, h):
    pg = _stat(pw, app, width=w, height=h)
    try:
        werte = pg.evaluate("() => [...document.querySelectorAll('#stz option')].map(o => o.value)")
        erwartet = {"all": lambda hh: hh == "#/stats", "12m": lambda hh: "z=12m" in hh, "90d": lambda hh: "z=90d" in hh}
        for v in [x for x in werte if x != "c"]:
            if v == werte[0]:
                continue
            pg.select_option("#stz", v)
            if v in erwartet:
                pg.wait_for_function("(v) => location.hash.includes('z=' + v)", arg=v, timeout=T)
            else:
                pg.wait_for_function("(y) => location.hash.includes('y=' + y)", arg=v[1:], timeout=T)
            quiet(pg)                                                                                    # die Seite baut sich nach dem Adresswechsel neu auf (die Auswahl wird dabei ersetzt): erst messen, wenn es ruhig ist
            expect(pg.locator("#stz")).to_have_value(v, timeout=T)                                       # die Auswahl zeigt den gewählten Zeitraum (wiederholt, bis der Neuaufbau durch ist)
            pg.wait_for_function("() => { const h = document.querySelector('#stf .sec h2'); return !!h && h.textContent.trim() !== ''; }", timeout=T)
            assert pg.locator("#stf .sec h2").inner_text()                                              # Überschrift folgt dem Zeitraum
        pg.select_option("#stz", "all")
        pg.wait_for_function("() => location.hash === '#/stats' || location.hash === '#/stats?z=all'", timeout=T)
        # Von–bis …: öffnet die Zeile mit den Daten, „Anzeigen“ wendet an
        pg.select_option("#stz", "c")
        expect(pg.locator("#stfc")).to_be_visible(timeout=T)
        pg.fill('#stfc [name="von"]', "2025-01-01")
        pg.fill('#stfc [name="bis"]', "2025-06-30")
        pg.locator("#stfc button[type=submit]").click()
        pg.wait_for_function("() => location.hash.includes('z=c') && location.hash.includes('von=2025-01-01') && location.hash.includes('bis=2025-06-30')", timeout=T)
        quiet(pg)
        expect(pg.locator("#stz")).to_have_value("c", timeout=T)
        assert "2025" in pg.locator("#stz option:checked").inner_text()
        # Neuladen: der Zeitraum aus der Adresse gilt weiter
        pg.reload()
        pg.wait_for_selector("#stz", timeout=T)
        quiet(pg)
        expect(pg.locator("#stz")).to_have_value("c", timeout=T)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_statistik_sportart_und_mehrfach_aus_adresse(pw, app):
    pg = _stat(pw, app, width=1280, height=850)
    try:
        sport = pg.evaluate("() => [...document.querySelectorAll('#sts option')].map(o => o.value).filter(v => v && !v.startsWith('sgrp:'))[0]")
        pg.select_option("#sts", sport)
        pg.wait_for_function("(s) => location.hash.includes('s=' + s)", arg=sport, timeout=T)
        pg.wait_for_selector("#sts", timeout=T)
        assert pg.input_value("#sts") == sport
        pg.select_option("#sts", "")
        pg.wait_for_function("() => !location.hash.includes('s=')", timeout=T)
        # mehrere Sportarten aus der Adresse gelten weiter und stehen als „Wandern und Radtour“ (ab drei: „3 Sportarten“) im Feld
        pg.goto(f"{app}/#/stats?s=hike,touringbicycle")
        pg.wait_for_selector("#sts", timeout=T)
        assert pg.locator("#sts option:checked").inner_text().strip() == "Wandern und Radtour"
        pg.select_option("#sts", "")
        pg.wait_for_function("() => !location.hash.includes('s=')", timeout=T)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_statistik_englisch_mobil(pw, app):
    pg = _stat(pw, app, lang="en", width=390, height=844)
    try:
        opts = pg.evaluate("() => [...document.querySelectorAll('#stz option')].map(o => o.textContent.trim())")
        assert opts[0] == "All time" and opts[-1] == "From–to …" and any("Current year" in o for o in opts) and any("Previous year" in o for o in opts), opts
        assert pg.get_attribute("#sts", "aria-label") == "Sport" and pg.get_attribute("#stz", "aria-label") == "Period"
        r = pg.evaluate("() => document.querySelector('#tls-kpi .fig .v').getBoundingClientRect().bottom <= innerHeight")
        assert r
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
