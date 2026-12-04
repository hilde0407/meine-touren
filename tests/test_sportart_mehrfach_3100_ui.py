"""3.100.0 – Statistik: „Mehrere Sportarten …“ (Blatt mit Häkchen), Browser, Chromium; 390 und 1280 px, hell/dunkel, Deutsch und Englisch.
Einzelwahl bleibt ein Tipp; das Blatt setzt denselben Zustand wie die Adresse ?s=a,b; Abbrechen/Esc ändern nichts; „Alle Sportarten“ und Einzelne schließen sich aus.
Screenshots mit TS_SHOTS=<Ordner>. Layouts ohne Zeilenzahl-Annahmen (die CI-Schrift ist breiter als die lokale)."""
import pytest
from playwright.sync_api import expect

from tests.test_bausteine_ui import T, _shot  # noqa: F401
from tests.test_bausteine_ui import app, pw  # noqa: F401  (Fixtures)
from tests.test_filterzeile_398_ui import GROESSEN, _stat

SHEET = ".spmultifen"


def _blatt_oeffnen(pg, wert="__pick"):
    """Öffnet das Mehrfach-Blatt über das Feld #sts: Computer = Eintrag wählen, Handy = Sportart-Blatt öffnen und dort den Chip tippen."""
    if pg.evaluate("() => document.documentElement.classList.contains('mob')"):
        pg.locator("#sts").click()
        pg.wait_for_selector(".spsheet", timeout=T)
        pg.locator(f'.spsheet .chip[data-v="{wert}"]').click()
    else:
        pg.select_option("#sts", wert)
    pg.wait_for_selector(SHEET, state="visible", timeout=T)


def _namen(pg):
    return pg.evaluate("() => [...document.querySelectorAll('.spmultifen .flchip input:not([data-all])')].map(i => i.value)")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("w,h", GROESSEN)
def test_mehrfachblatt_wirkt_wie_adresse(pw, app, w, h, scheme):
    pg = _stat(pw, app, width=w, height=h, scheme=scheme, dpr=2 if w < 600 else 1)
    try:
        opts = pg.evaluate("() => [...document.querySelectorAll('#sts option')].map(o => o.value)")
        assert opts[0] == "" and opts[-1] == "__pick", opts                                             # am Ende der Liste, nach den Sportarten
        pg.select_option("#sts", "hike")                                                                # Einzelwahl bleibt ein Tipp
        pg.wait_for_function("() => location.hash.includes('s=hike') && !location.hash.includes(',')", timeout=T)
        pg.wait_for_selector("#sts", timeout=T)
        _blatt_oeffnen(pg)
        namen = _namen(pg)
        assert "hike" in namen and "touringbicycle" in namen and len(namen) >= 3, namen
        assert pg.locator(f"{SHEET} [data-all]").is_checked() is False and pg.locator(f'{SHEET} input[value="hike"]').is_checked()      # die aktuelle Wahl ist angehakt
        r = pg.evaluate("() => { const b = document.querySelector('.spmultifen .uibox').getBoundingClientRect(); return [b.left >= 0, b.right <= innerWidth, b.top >= 0, b.bottom <= innerHeight]; }")
        assert r == [True, True, True, True], r
        assert pg.evaluate("() => document.querySelector('.spmultifen [data-x]').textContent.trim() + '|' + document.querySelector('.spmultifen [data-ok]').textContent.trim()") == "Abbrechen|Anzeigen"
        _shot(pg, f"sportart-mehrfach-{w}-{scheme}.png", full=False)
        # „Alle Sportarten“ und Einzelne schließen sich aus
        pg.locator(f'{SHEET} input[value="touringbicycle"]').check(force=True)
        pg.locator(f"{SHEET} [data-all]").check(force=True)
        assert pg.evaluate("() => document.querySelectorAll('.spmultifen .flchip input:not([data-all]):checked').length") == 0
        pg.locator(f'{SHEET} input[value="hike"]').check(force=True)
        pg.locator(f'{SHEET} input[value="touringbicycle"]').check(force=True)
        assert not pg.locator(f"{SHEET} [data-all]").is_checked()
        # Abbrechen ändert nichts
        pg.locator(f"{SHEET} [data-x]").click()
        expect(pg.locator(SHEET)).to_have_count(0, timeout=T)
        assert "s=hike" in pg.evaluate("() => location.hash") and "touringbicycle" not in pg.evaluate("() => location.hash")
        assert pg.input_value("#sts") == "hike"
        # Escape ändert auch nichts, das Feld zeigt den gültigen Stand
        _blatt_oeffnen(pg)
        pg.locator(f'{SHEET} input[value="touringbicycle"]').check(force=True)
        pg.keyboard.press("Escape")
        expect(pg.locator(SHEET)).to_have_count(0, timeout=T)
        assert pg.input_value("#sts") == "hike" and "touringbicycle" not in pg.evaluate("() => location.hash")
        # Anzeigen: derselbe Zustand wie ?s=hike,touringbicycle
        _blatt_oeffnen(pg)
        pg.locator(f'{SHEET} input[value="touringbicycle"]').check(force=True)
        pg.locator(f"{SHEET} [data-ok]").click()
        pg.wait_for_function("() => location.hash.includes('s=hike,touringbicycle')", timeout=T)
        pg.wait_for_selector("#sts option[value='__multi']", state="attached", timeout=T)
        assert pg.locator("#sts option:checked").inner_text().strip() == "Wandern und Radtour"
        assert pg.evaluate("() => document.querySelector('#stf h2').textContent.includes('Wandern und Radtour')")
        # die Mehrfachauswahl öffnet beim erneuten Tipp dasselbe Blatt mit den gesetzten Häkchen
        _blatt_oeffnen(pg, "__multi")
        assert pg.locator(f'{SHEET} input[value="hike"]').is_checked() and pg.locator(f'{SHEET} input[value="touringbicycle"]').is_checked()
        assert pg.input_value("#sts") == "__multi"
        # alles abwählen = „Alle Sportarten“ = keine Einschränkung
        pg.locator(f'{SHEET} input[value="hike"]').uncheck(force=True)
        pg.locator(f'{SHEET} input[value="touringbicycle"]').uncheck(force=True)
        assert pg.locator(f"{SHEET} [data-all]").is_checked()
        pg.locator(f"{SHEET} [data-ok]").click()
        pg.wait_for_function("() => !location.hash.includes('s=')", timeout=T)
        pg.wait_for_function("() => { const s = document.getElementById('sts'); return !!s && s.value === ''; }", timeout=T)
        # die Adresse mit drei Sportarten bleibt „3 Sportarten“, ein Tipp auf das Feld öffnet das Blatt mit drei Häkchen
        pg.goto(f"{app}/#/stats?s=hike,touringbicycle,jogging")
        pg.wait_for_selector("#sts option[value='__multi']", state="attached", timeout=T)
        assert pg.locator("#sts option:checked").inner_text().strip() == "3 Sportarten"
        _blatt_oeffnen(pg, "__multi")
        assert pg.evaluate("() => document.querySelectorAll('.spmultifen .flchip input:not([data-all]):checked').length") == 3
        pg.keyboard.press("Escape")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("w", [390, 1280])
def test_mehrfachblatt_englisch(pw, app, w):
    pg = _stat(pw, app, lang="en", width=w, height=844 if w < 600 else 850)
    try:
        assert pg.evaluate("() => [...document.querySelectorAll('#sts option')].pop().textContent.trim()") == "Several sports …"
        _blatt_oeffnen(pg)
        assert pg.evaluate("() => document.querySelector('.spmultifen [data-x]').textContent.trim() + '|' + document.querySelector('.spmultifen [data-ok]').textContent.trim()") == "Cancel|Show"
        assert pg.locator(f"{SHEET} [data-all]").locator("xpath=..").inner_text().strip() == "All sports"
        pg.locator(f'{SHEET} input[value="hike"]').check(force=True)
        pg.locator(f'{SHEET} input[value="touringbicycle"]').check(force=True)
        pg.locator(f"{SHEET} [data-ok]").click()
        pg.wait_for_function("() => location.hash.includes('s=hike,touringbicycle')", timeout=T)
        pg.wait_for_selector("#sts option[value='__multi']", state="attached", timeout=T)
        assert pg.locator("#sts option:checked").inner_text().strip() == "Hiking and Bike ride"          # Namen und „und“ werden einzeln übersetzt
        assert pg.evaluate("() => document.querySelector('#stf h2').textContent").startswith("All tours, Hiking and Bike ride")
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_alle_sportarten_nach_einzelwahl(pw, app):
    """Fund bei 3.100.0: „Alle Sportarten“ nach einer gewählten Sportart blieb auf der Wahl (die Adresse ohne Parameter lädt den Sitzungsfilter)."""
    pg = _stat(pw, app, width=1280, height=850)
    try:
        pg.select_option("#sts", "hike")
        pg.wait_for_function("() => document.getElementById('sts').value === 'hike' && location.hash.includes('s=hike')", timeout=T)
        pg.select_option("#sts", "")
        pg.wait_for_function("() => document.getElementById('sts').value === '' && !location.hash.includes('s=')", timeout=T)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
