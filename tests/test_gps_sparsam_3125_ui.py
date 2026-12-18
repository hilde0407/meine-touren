"""3.125.1 – GPS sparsam (Browser, Chromium, mit nachgestellter Android-Brücke und Attrappe für navigator.geolocation).

Geprüft wird: Beim Öffnen der Seite „Aufzeichnen“ startet KEINE Ortung des Browsers (Akku); „GPS prüfen“ startet sie, nach 2 Minuten (Playwright-Uhr) endet sie von selbst
(„GPS aus nach …“, danach „zuletzt“), Seitenwechsel, unsichtbare Seite und Start der Aufzeichnung beenden sie sofort; der Schalter „GPS beim Öffnen vorwärmen“ (je Gerät, Standard
aus) bringt das frühere Verhalten zurück und speichert sofort; Karte „Mein Standort“: Seitenwechsel und unsichtbare Seite beenden den Watch, nach 10 Minuten endet er mit Hinweis;
390 px ohne Querrollen, Tippflächen mindestens 44 px; Texte in vier Sprachen. Regeln (tests/README.md): keine festen Wartezeiten, Wartezeit 15 s."""
import pytest
from playwright.sync_api import expect

from tests.helpers_ui import open_details
from tests.test_app_aufzeichnen_349_ui import T, _mock, _open, app, pw  # noqa: F401

# zählt watchPosition/clearWatch (window._gw) und liefert sofort einen Fix mit ±5 m
GEO = r"""
(() => {
  const w = window._gw = {start: 0, clear: 0, active: new Set(), next: 1, opts: []};
  const fix = {coords: {accuracy: 5, latitude: 47.42, longitude: 10.98}, timestamp: Date.now()};
  Object.defineProperty(navigator, 'geolocation', {configurable: true, value: {
    watchPosition(ok, err, o) { const id = w.next++; w.start++; w.opts.push(o); w.active.add(id); Promise.resolve().then(() => w.active.has(id) && ok(fix)); return id; },
    clearWatch(id) { w.clear++; w.active.delete(id); },
    getCurrentPosition(ok) { ok(fix); }}});
  window._hide = h => { Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => h ? 'hidden' : 'visible'}); document.dispatchEvent(new Event('visibilitychange')); };
})();
"""
ACTIVE = "() => window._gw.active.size"
STARTS = "() => window._gw.start"


def _rec(pw, app, **kw):
    pg = _open(pw, app, mock=_mock() + GEO, **kw)
    pg.wait_for_selector("#rstart", timeout=T)
    pg.clock.install()
    return pg


def _no_hscroll(pg):
    assert pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0


def test_oeffnen_startet_keine_ortung(pw, app):
    pg = _rec(pw, app)
    try:
        expect(pg.locator("#rgpst")).to_have_text("GPS ist aus – die Aufzeichnung startet die Ortung", timeout=T)
        assert pg.get_attribute("#rgps", "data-q") == ""
        expect(pg.locator("#rgpsgo")).to_have_text("GPS prüfen", timeout=T)
        assert pg.evaluate(STARTS) == 0 and pg.evaluate(ACTIVE) == 0
        pg.clock.run_for(30000)                                    # auch nach einiger Zeit läuft nichts
        assert pg.evaluate(STARTS) == 0
        h = pg.evaluate("() => document.querySelector('#rgpsgo').getBoundingClientRect().height")
        assert h >= 44, h                                           # Regel 47
        _no_hscroll(pg)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_pruefen_endet_nach_zwei_minuten(pw, app):
    pg = _rec(pw, app)
    try:
        pg.click("#rgpsgo")
        expect(pg.locator("#rgpst")).to_have_text("GPS bereit, ±5 m", timeout=T)
        assert pg.evaluate(STARTS) == 1 and pg.evaluate(ACTIVE) == 1
        assert pg.evaluate("() => window._gw.opts[0].enableHighAccuracy") is True
        expect(pg.locator("#rgpsgo")).to_be_hidden()
        assert pg.inner_text("#rgpsn").startswith("GPS aus nach ")
        pg.clock.run_for(60000)
        pg.wait_for_function("() => /^GPS aus nach 1:[0-5]\\d$/.test(document.querySelector('#rgpsn').textContent)", timeout=T)
        assert pg.evaluate(ACTIVE) == 1                              # nach 1 Minute läuft es noch
        pg.clock.run_for(62000)
        pg.wait_for_function(ACTIVE.replace("size", "size === 0"), timeout=T)
        assert pg.evaluate("() => window._gw.clear") == 1
        expect(pg.locator("#rgpst")).to_have_text("GPS aus – zuletzt ±5 m", timeout=T)
        expect(pg.locator("#rgpsgo")).to_have_text("GPS prüfen", timeout=T)        # noch einmal möglich
        pg.click("#rgpsgo")
        expect(pg.locator("#rgpst")).to_have_text("GPS bereit, ±5 m", timeout=T)
        assert pg.evaluate(STARTS) == 2 and pg.evaluate(ACTIVE) == 1
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_seitenwechsel_hidden_und_start_beenden(pw, app):
    pg = _rec(pw, app)
    try:
        pg.click("#rgpsgo")
        expect(pg.locator("#rgpst")).to_have_text("GPS bereit, ±5 m", timeout=T)
        pg.evaluate("() => { location.hash = '#/dash'; }")           # Seite verlassen
        pg.wait_for_function("() => window._gw.active.size === 0", timeout=T)
        pg.evaluate("() => { location.hash = '#/record'; }")
        pg.wait_for_selector("#rgpsgo", timeout=T)
        assert pg.evaluate(STARTS) == 1                               # beim Zurückkommen startet nichts von selbst
        pg.click("#rgpsgo")
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        pg.evaluate("() => window._hide(true)")                       # App im Hintergrund
        assert pg.evaluate(ACTIVE) == 0
        pg.evaluate("() => window._hide(false)")                      # wieder da: nicht von selbst
        expect(pg.locator("#rgpsgo")).to_have_text("GPS prüfen", timeout=T)
        assert pg.evaluate(STARTS) == 2 and pg.evaluate(ACTIVE) == 0
        expect(pg.locator("#rgpst")).to_have_text("GPS ist aus – die Aufzeichnung startet die Ortung", timeout=T)   # keine veraltete Genauigkeit
        pg.click("#rgpsgo")
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        pg.click("#rstart")                                           # Aufzeichnung startet: Prüfung endet sofort, die App holt den Standort selbst
        assert pg.evaluate(ACTIVE) == 0
        pg.wait_for_selector("#rstop", timeout=T)
        assert pg.evaluate("() => window._calls.some(c => c.startsWith('start:'))")
        assert pg.evaluate(STARTS) == 3 and pg.evaluate(ACTIVE) == 0  # die Seite startet während der Aufzeichnung keine Ortung
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_schalter_vorwaermen(pw, app):
    pg = _rec(pw, app)
    try:
        open_details(pg, "#rset")
        assert not pg.is_checked("#rwarm")                            # Standard: aus
        assert pg.evaluate("() => localStorage.getItem('mt_rec_warm')") is None
        h = pg.evaluate("() => document.querySelector('#rwarm').closest('label').getBoundingClientRect().height")
        assert h >= 44, h
        pg.check("#rwarm")
        expect(pg.locator("#rwarmok")).to_have_text("Einstellung gespeichert", timeout=T)     # Regel 55: sofort gespeichert
        assert pg.evaluate("() => localStorage.getItem('mt_rec_warm')") == "1"
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        expect(pg.locator("#rgpst")).to_have_text("GPS bereit, ±5 m", timeout=T)
        expect(pg.locator("#rgpsgo")).to_be_hidden()
        pg.clock.run_for(180000)                                      # kein Ablauf nach 2 Minuten
        assert pg.evaluate(ACTIVE) == 1
        pg.uncheck("#rwarm")
        pg.wait_for_function("() => window._gw.active.size === 0", timeout=T)
        assert pg.evaluate("() => localStorage.getItem('mt_rec_warm')") is None
        expect(pg.locator("#rgpsgo")).to_have_text("GPS prüfen", timeout=T)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_gespeicherter_schalter_altes_verhalten(pw, app):
    pg = _open(pw, app, mock=_mock() + GEO, ls={"mt_rec_warm": "1"})
    try:
        pg.wait_for_selector("#rstart", timeout=T)
        expect(pg.locator("#rgpst")).to_have_text("GPS bereit, ±5 m", timeout=T)
        assert pg.evaluate(STARTS) == 1
        expect(pg.locator("#rgpsgo")).to_be_hidden()
        open_details(pg, "#rset")
        assert pg.is_checked("#rwarm")
        pg.evaluate("() => window._hide(true)")
        assert pg.evaluate(ACTIVE) == 0
        pg.evaluate("() => window._hide(false)")                      # sichtbar: Vorwärmen läuft wieder
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("lang,words", [
    ("en", ["GPS is off – the recording starts location tracking", "Check GPS", "GPS ready, ±5 m", "GPS off after ", "GPS off – last ±5 m", "Warm up GPS when opening"]),
    ("fr", ["GPS désactivé – l’enregistrement lance la localisation", "Vérifier le GPS", "GPS prêt, ±5 m", "GPS coupé dans ", "GPS coupé – dernier ±5 m", "Préchauffer le GPS à l’ouverture"]),
    ("es", ["GPS apagado: la grabación inicia la ubicación", "Comprobar GPS", "GPS listo, ±5 m", "GPS se apaga en ", "GPS apagado: último ±5 m", "Calentar el GPS al abrir"]),
])
def test_sprachen(pw, app, lang, words):
    pg = _open(pw, app, mock=_mock() + GEO, lang=lang)
    try:
        pg.wait_for_selector("#rstart", timeout=T)
        pg.clock.install()
        expect(pg.locator("#rgpst")).to_have_text(words[0], timeout=T)
        expect(pg.locator("#rgpsgo")).to_have_text(words[1], timeout=T)
        open_details(pg, "#rset")
        assert words[5] in pg.inner_text("#rset")
        pg.click("#rgpsgo")
        expect(pg.locator("#rgpst")).to_have_text(words[2], timeout=T)
        assert pg.inner_text("#rgpsn").startswith(words[3])
        pg.clock.run_for(125000)
        expect(pg.locator("#rgpst")).to_have_text(words[4], timeout=T)
    finally:
        pg.browser_.close()


# ---------------------------------------------------------------------------------------------- Karte
def _karte(pw, app, lang="de"):
    pg = _open(pw, app, hsh="/#/map", mock=GEO, lang=lang)
    pg.wait_for_selector("#mloc", state="attached", timeout=T)
    pg.wait_for_function("() => typeof map !== 'undefined' && !!map", timeout=T)
    pg.clock.install()
    return pg


def test_karte_standort_endet_bei_seitenwechsel(pw, app):
    pg = _karte(pw, app)
    try:
        pg.click("#mloc")
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        assert pg.get_attribute("#mloc", "aria-pressed") == "true"
        pg.evaluate("() => { location.hash = '#/dash'; }")
        pg.wait_for_function("() => window._gw.active.size === 0", timeout=T)
        assert pg.evaluate("() => window._gw.clear") == 1
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_karte_standort_hidden_und_zeitlimit(pw, app):
    pg = _karte(pw, app)
    try:
        pg.click("#mloc")
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        pg.evaluate("() => window._hide(true)")
        assert pg.evaluate(ACTIVE) == 0
        pg.evaluate("() => window._hide(false)")
        expect(pg.locator("#mlocn")).to_contain_text("Standort ausgeschaltet, um Akku zu sparen", timeout=T)
        assert pg.get_attribute("#mloc", "aria-pressed") == "false" and pg.evaluate(STARTS) == 1
        pg.click("#mloc")                                               # Antippen schaltet wieder ein, Hinweis weg
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        expect(pg.locator("#mlocn")).to_be_hidden()
        pg.clock.run_for(9 * 60000)
        assert pg.evaluate(ACTIVE) == 1                                 # nach 9 Minuten läuft es noch
        pg.clock.run_for(70000)
        pg.wait_for_function("() => window._gw.active.size === 0", timeout=T)
        expect(pg.locator("#mlocn")).to_contain_text("Zum Fortsetzen", timeout=T)
        assert pg.get_attribute("#mloc", "aria-pressed") == "false"
        assert pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        assert pg.evaluate("() => document.querySelector('#mloc').getBoundingClientRect().height") >= 40
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_karte_hinweis_englisch(pw, app):
    pg = _karte(pw, app, lang="en")
    try:
        pg.click("#mloc")
        pg.wait_for_function("() => window._gw.active.size === 1", timeout=T)
        pg.clock.run_for(11 * 60000)
        expect(pg.locator("#mlocn")).to_have_text("Location switched off to save battery. Tap “My location” to continue.", timeout=T)
    finally:
        pg.browser_.close()


def test_aufzeichnen_seite_fragt_im_hintergrund_nicht_ab(pw, app):
    """Der 2-Sekunden-Takt der Aufzeichnungsseite (App-Status, während der Aufzeichnung) ruht, solange die Seite unsichtbar ist."""
    from tests.test_app_aufzeichnen_349_ui import REC
    pg = _open(pw, app, mock=_mock(state=dict(REC)) + GEO, before=lambda p: p.clock.install())      # Uhr vor dem Laden, damit der Takt ihr gehört
    pg.wait_for_selector("#rstop", timeout=T)
    try:
        pg.evaluate("() => { window._n = 0; const f = MTApp.status; MTApp.status = () => (window._n++, f()); }")
        pg.clock.run_for(10000)
        assert pg.evaluate("() => window._n") >= 3                     # sichtbar: Takt läuft
        pg.evaluate("() => window._hide(true)")
        n = pg.evaluate("() => window._n")
        pg.clock.run_for(60000)
        assert pg.evaluate("() => window._n") == n                      # unsichtbar: keine Abfrage
        pg.evaluate("() => window._hide(false)")
        pg.clock.run_for(5000)
        assert pg.evaluate("() => window._n") > n
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
