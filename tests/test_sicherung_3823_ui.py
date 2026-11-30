"""3.82.3 – Sicherungsfehler (Browser, Chromium, 390 und 1280 px): „Erneut sichern“ in der Leiste und in Verwaltung → Sicherung & Zugang."""
import pytest

from tests.test_bausteine_ui import T  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401  (Fixture)
from tests.test_wachter_348_ui import app, _db, _page, _state  # noqa: F401

FEHLER = "/var/backups/x: [Errno 13] Permission denied"


def _kein_ueberlauf(pg):
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


@pytest.mark.parametrize("breite", [390, 1280])
def test_leiste_erneut_sichern(pw, app, breite):
    _state(app, tage=None, fehler=FEHLER)
    pg = _page(pw, app, width=breite, route="#/admin?tab=sicher")
    try:
        pg.wait_for_selector(".warnbar [data-act=backup]", timeout=T)
        assert pg.inner_text(".warnbar [data-act=backup]").strip() == "Erneut sichern"
        assert "Permission denied" in pg.inner_text(".warnbar")
        _kein_ueberlauf(pg)
        pg.click(".warnbar [data-act=backup]")
        pg.wait_for_function("() => !document.querySelector('.warnbar [data-act=backup]') && !(document.querySelector('.warnbar') || {innerText: ''}).innerText.includes('kann nicht geschrieben')", timeout=T)
        assert not pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("breite", [390, 1280])
def test_verwaltung_erneut_sichern(pw, app, breite):
    _state(app, tage=None, fehler=FEHLER)
    pg = _page(pw, app, width=breite, route="#/admin?tab=sicher")
    try:
        pg.wait_for_selector("#bkerr #bkretry", timeout=T)
        assert "Letzte Sicherung fehlgeschlagen" in pg.inner_text("#bkerr") and pg.inner_text("#bkretry").strip() == "Erneut sichern"
        _kein_ueberlauf(pg)
        pg.click("#bkretry")
        pg.wait_for_function("() => !document.getElementById('bkerr') && document.getElementById('bkst').innerText.includes('Letzte Sicherung:')", timeout=T)
        assert not pg.errors
    finally:
        pg.browser_.close()


def test_verwaltung_englisch(pw, app):
    _state(app, tage=None, fehler=FEHLER)
    pg = _page(pw, app, locale="en-US", route="#/admin?tab=sicher")
    try:
        pg.wait_for_selector("#bkretry", timeout=T)
        assert pg.inner_text("#bkretry").strip() == "Back up again"
    finally:
        pg.browser_.close()
