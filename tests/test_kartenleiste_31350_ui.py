"""3.135.0 Browser (Chromium, Computer hell und 390 px dunkel): Karte mit einer Leiste; „Sportarten“ und „Anzeige“ klappen auf und wieder zu;
Ansicht „Gebiete“ mit Liste, Suche, Zoom und Link zur Gebietsseite; kein Menüpunkt „Gebiete“ mehr."""
import pytest

from tests.test_namen_sportart_31054_ui import TL, _page, app, expect, pw  # noqa: F401


@pytest.mark.parametrize("width,height,scheme", [(1400, 800, "light"), (390, 844, "dark")])
def test_leiste_und_gebiete(pw, app, width, height, scheme):
    pg = _page(pw, app, width=width, height=height, scheme=scheme)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    handy = width < 500
    try:
        pg.goto(f"{app['url']}/#/map")
        expect(pg.locator("#klbar")).to_be_visible(timeout=TL)
        expect(pg.locator("#nav a[data-k=areas]")).to_have_count(0)
        expect(pg.locator("#klgeb")).to_be_hidden()
        if not handy:
            expect(pg.locator("#ms")).to_be_hidden()
            pg.locator("#klsp").click()
            expect(pg.locator("#ms")).to_be_visible()
            pg.locator("#ms .chip[data-s]").first.click()
            expect(pg.locator("#klsp")).to_contain_text("von")
            pg.locator("#ms .chip[data-s]").first.click()
            expect(pg.locator("#klsp")).to_contain_text("alle")
            pg.locator("#klan").click()
            expect(pg.locator("#mht")).to_be_visible()
            expect(pg.locator("#ms")).to_be_hidden()
            pg.keyboard.press("Escape")
            expect(pg.locator("#mht")).to_be_hidden()
        pg.locator("[data-klm=gebiete]").click()
        zeile = pg.locator(".klgz").first
        expect(zeile).to_be_visible(timeout=TL)
        zeile.click()
        expect(zeile).to_have_attribute("aria-pressed", "true")
        pg.locator("#klgq").fill("gibtesnicht")
        expect(pg.locator("#klgl")).to_contain_text("Kein Gebiet gefunden")
        pg.locator("#klgq").fill("")
        assert pg.locator(".klga").first.get_attribute("href").startswith("#/area/")
        assert pg.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        # die Wahl bleibt beim Zurückkommen, „Touren“ blendet die Liste aus
        pg.goto(f"{app['url']}/#/tours")
        pg.goto(f"{app['url']}/#/map")
        expect(pg.locator("#klgeb")).to_be_visible(timeout=TL)
        pg.locator("[data-klm=touren]").click()
        expect(pg.locator("#klgeb")).to_be_hidden()
        assert not errs, errs
    finally:
        pg.context.close()
