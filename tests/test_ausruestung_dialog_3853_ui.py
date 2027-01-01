"""3.85.3 Dialog „Neue Ausrüstung“/„Ausrüstung bearbeiten“: Felder untereinander mit Beschriftung darüber, Sportarten als gleichmäßiges Chip-Raster (.flchips),
Knopfleiste unten sichtbar. 390 px und 1280 px, hell und dunkel. Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt. Wettlauf-Regel: auf Zustände warten, nie nur schlafen."""
import pytest
expect = pytest.importorskip("playwright.sync_api").expect

from tests.test_seitenlayout_ui import T, _browser, pw  # noqa: F401
from tests.test_reise_seiten_ui import app  # noqa: F401
from tests.test_tourseite_ui import _shot
from tests.helpers_ui import quiet, ms

TL = ms(30000)
MESS = """() => {
  const q = s => document.querySelector(s), r = e => e.getBoundingClientRect(), box = r(q('.uimod .uibox'));
  const chips = [...document.querySelectorAll('#gsp .flchip')].map(e => r(e)), dots = [...document.querySelectorAll('#gsp .flchip')].map(e => { const a = r(e), d = r(e.querySelector('i')); return Math.abs((d.top + d.bottom) / 2 - (a.top + a.bottom) / 2); });
  const lab = id => { const i = r(q(id)), l = r(q(id).closest('label')); return {top: l.top, inTop: i.top, left: i.left, w: i.width}; };
  const f = r(q('.uimod .uifoot')), sp = q('#gsp').getBoundingClientRect();
  return {hs: [...new Set(chips.map(c => Math.round(c.height)))], n: chips.length, dotOff: Math.max(...dots), scrollW: document.documentElement.scrollWidth, inW: innerWidth,
    boxW: box.width, boxLeft: box.left, boxRight: box.right, boxTop: box.top, boxBottom: box.bottom, innerH: innerHeight,
    name: lab('#gn'), kind: lab('#gk'), gsW: sp.width, gsLeft: sp.left, footBottom: f.bottom, footTop: f.top, saveVis: r(q('#gsave')).bottom <= box.bottom + 1,
    chipR: Math.max(...chips.map(c => c.right)), chipL: Math.min(...chips.map(c => c.left)), ph: q('#gn').placeholder, boxScrollW: q('.uimod .uibox').scrollWidth, boxClientW: q('.uimod .uibox').clientWidth,
    hint: !!q('.gshint')};
}"""


def _oeffne(pw, url, w, scheme, locale="de-DE"):
    pg = _browser(pw, url, width=w, height=900 if w > 600 else 844, scheme=scheme, devs=None, locale=locale)
    pg.goto(f"{url}/#/gear", timeout=TL)                               # 3.139.0: eigene Seite
    pg.wait_for_selector("#gnew", timeout=TL)
    quiet(pg, 3000, 500)
    pg.click("#gnew")
    expect(pg.locator(".uimod #gn")).to_be_visible(timeout=T)
    return pg


@pytest.mark.parametrize("w,scheme", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_dialog_neue_ausruestung_sauber(pw, app, w, scheme):
    pg = _oeffne(pw, app, w, scheme)
    try:
        _shot(pg, f"ausruestung-neu-{w}-{scheme}.png", full=False)
        m = pg.evaluate(MESS)
        assert len(m["hs"]) == 1 and m["n"] >= 10, m                                  # alle Chips gleich hoch
        assert m["hs"][0] >= 40 and m["dotOff"] < 1.5, m                              # Farbpunkt vertikal mittig
        assert m["scrollW"] <= m["inW"] and m["boxScrollW"] <= m["boxClientW"], m     # kein waagerechter Lauf
        assert m["name"]["inTop"] > m["name"]["top"] + 8 and m["kind"]["inTop"] > m["kind"]["top"] + 8, m   # Beschriftung über dem Feld
        assert m["kind"]["top"] > m["name"]["inTop"] + 20, m                          # Felder untereinander
        assert m["name"]["w"] > 250 and abs(m["name"]["w"] - m["kind"]["w"]) < 2, m   # volle Breite
        assert m["gsW"] > m["name"]["w"] - 4 and m["chipR"] <= m["gsLeft"] + m["gsW"] + 1, m   # Chips über die volle Breite
        assert m["boxTop"] >= 0 and m["boxBottom"] <= m["innerH"] and m["saveVis"], m  # max. Höhe, Knopfleiste sichtbar
        assert m["ph"].startswith("z. B. Rennrad Canyon") and pg.evaluate("() => { const i = document.querySelector('#gn'); return i.scrollWidth <= i.clientWidth + 1 || i.offsetWidth > 250; }")
        _shot(pg, f"ausruestung-neu-{w}-{scheme}.png", full=False)
        # Tastatur: Fokus auf Chip, Leertaste wählt, nochmal Leertaste hebt auf
        pg.locator("#gsp input").first.focus()
        pg.keyboard.press("Space")
        expect(pg.locator("#gsp input").first).to_be_checked(timeout=T)
        assert pg.evaluate("() => getComputedStyle(document.querySelector('#gsp .flchip')).backgroundColor") != pg.evaluate("() => getComputedStyle(document.querySelectorAll('#gsp .flchip')[1]).backgroundColor")
        pg.keyboard.press("Tab"); pg.keyboard.press("Space")
        expect(pg.locator("#gsp input").nth(1)).to_be_checked(timeout=T)
        pg.keyboard.press("Shift+Tab"); pg.keyboard.press("Space")
        expect(pg.locator("#gsp input").first).not_to_be_checked(timeout=T)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_speichern_und_bearbeiten(pw, app):
    pg = _oeffne(pw, app, 390, "dark")
    try:
        pg.fill("#gn", "Testrad 3853")
        pg.locator("#gsp .flchip").nth(7).click()
        pg.locator("#gsp .flchip").nth(8).click()
        pg.click("#gsave")
        expect(pg.locator(".uimod")).to_have_count(0, timeout=T)
        item = pg.get_by_text("Testrad 3853").first
        expect(item).to_be_visible(timeout=T)
        item.click()
        if not pg.locator(".uimod #gn").count():
            pg.get_by_role("button", name="Bearbeiten").first.click()
        expect(pg.locator(".uimod #gn")).to_have_value("Testrad 3853", timeout=T)
        assert pg.locator("#gsp input:checked").count() == 2
        m = pg.evaluate(MESS)
        assert len(m["hs"]) == 1 and m["scrollW"] <= m["inW"] and m["saveVis"], m
        _shot(pg, "ausruestung-bearbeiten-390-dark.png", full=False)
        pg.click("#gcancel")
        expect(pg.locator(".uimod")).to_have_count(0, timeout=T)
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("loc", ["en-US", "fr-FR", "es-ES"])
def test_sprachen(pw, app, loc):
    pg = _oeffne(pw, app, 390, "light", locale=loc)
    try:
        m = pg.evaluate(MESS)
        assert len(m["hs"]) == 1 and m["scrollW"] <= m["inW"] and m["saveVis"], m
        assert "automatisch" not in pg.locator(".gshint").inner_text(), pg.locator(".gshint").inner_text()
    finally:
        pg.browser_.close()


