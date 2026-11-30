"""3.78.1 – Seitenwechsel, während globale Daten noch laden (Browser): die Tourenliste und die Strecken der Karte hingen früher an der verlassenen Seite.
api() beantwortet Anfragen einer inzwischen verlassenen Seite nie (STALE); Tourenliste, Statistik-Gruppen, Favoriten, Gebiete, Strecken und Wiederholungen sind aber globale Daten."""
import time

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T, quiet, tours_bereit  # noqa: E402
from tests.test_browser import app_url  # noqa: E402,F401  (Server mit Beispieldaten, ein Mal je Datei)
from tests.test_seitenlayout_ui import pw  # noqa: E402,F401


def _seite(pw, url, **kw):
    b = pw.chromium.launch()
    pg = b.new_page(locale="de-DE", viewport={"width": 1280, "height": 900})
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())       # keine Kartenkacheln, kein Internet
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.b_ = b
    return pg


def _verzoegert(pg, muster, sekunden):
    """Antwort der Anfragen an `muster` um `sekunden` verzögern (die Seite wechselt in der Zwischenzeit)."""
    def h(r):
        time.sleep(sekunden)
        r.continue_()
    pg.route(muster, h)


def test_adresse_wechselt_waehrend_tourenliste_noch_laedt(pw, app_url):
    """Ein Link auf eine Tour, kurz nachdem TOURS gesetzt ist, aber bevor Gruppen/Favoriten/Gebiete da sind: früher „Tour nicht gefunden“ oder leer."""
    pg = _seite(pw, app_url)
    _verzoegert(pg, "**/api/gebiete/eigene", 0.8)
    pg.goto(app_url + "/#/dash")
    pg.wait_for_function("() => typeof TOURS !== 'undefined' && TOURS.length > 0", timeout=T)          # TOURS ist da, BY noch nicht gefüllt (Gebiete laden noch)
    tid = pg.evaluate("TOURS.find(t => t.source === 'local').id")
    pg.evaluate("id => { location.hash = '#/tour/' + id; }", tid)
    pg.wait_for_selector("#e3d", state="attached", timeout=T)
    assert "nicht gefunden" not in pg.inner_text("#main")
    assert pg.locator("#tname").inner_text().startswith("Runde")
    tours_bereit(pg)
    assert not pg.errors, pg.errors
    pg.b_.close()


def test_strecken_der_karte_laden_nach_schnellem_seitenwechsel(pw, app_url):
    """Die Strecken (/api/routes) werden vom Dashboard angestoßen; verlässt man es vor der Antwort, blieb der gemeinsame Zwischenspeicher für immer „in Arbeit“ und die Karte lud nie."""
    pg = _seite(pw, app_url)
    _verzoegert(pg, "**/api/routes", 0.8)
    pg.goto(app_url + "/#/dash")
    tours_bereit(pg)
    pg.evaluate("location.hash = '#/tours'")
    quiet(pg, 1500)                                          # die verspätete Antwort trifft ein, während die Tourenliste offen ist
    pg.evaluate("location.hash = '#/map'")
    pg.wait_for_selector("#mloc", state="attached", timeout=T)
    expect(pg.locator(".mapui #mc")).not_to_be_empty(timeout=T)                                      # Anzahl der Strecken steht da: loadRoutes() ist zurückgekehrt
    assert not pg.errors, pg.errors
    pg.b_.close()
