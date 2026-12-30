"""3.136.0 Browser (Chromium, 390 px): „Eigene Wanderkarte“ – ohne Eintrag keine dritte Kartenart; zu kurzer Schlüssel wird abgelehnt; mit Schlüssel erscheint „Wanderkarte“,
die Kacheln gehen direkt an den Anbieter (nicht über den Server) und die CSP lässt sie zu; „Aus“ räumt wieder auf."""
from tests.test_namen_sportart_31054_ui import TL, _page, app, expect, pw  # noqa: F401


def test_eigene_wanderkarte(pw, app):
    pg = _page(pw, app, width=390, height=844, scheme="light")
    errs, csp, geholt = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: "Content Security Policy" in m.text and csp.append(m.text))
    pg.route("https://tile.thunderforest.com/**", lambda r: (geholt.append(r.request.url), r.abort()))
    lagen = "() => [...document.querySelectorAll('.leaflet-control-layers-base span')].map(s => s.textContent.trim()).filter(Boolean)"
    try:
        pg.goto(f"{app['url']}/#/map")
        expect(pg.locator("#klbar")).to_be_visible(timeout=TL)
        assert "Wanderkarte" not in pg.evaluate(lagen)
        pg.evaluate("() => Wanderkarte.dialog()")
        pg.locator('[data-wkv="thunderforest"]').click()
        pg.locator("#wkk").fill("kurz")
        pg.locator("#wks").click()
        expect(pg.locator("#wkm")).to_contain_text("vollständig")
        pg.locator("#wkk").fill("testschluessel123")
        pg.locator("#wks").click()
        expect(pg.locator(".uimod")).to_have_count(0)
        pg.wait_for_function("() => [...document.querySelectorAll('.leaflet-control-layers-base span')].some(s => s.textContent.trim() === 'Wanderkarte')", timeout=TL)
        for _ in range(100):
            if geholt:
                break
            pg.wait_for_timeout(100)
        assert geholt and "apikey=testschluessel123" in geholt[0] and "/outdoors/" in geholt[0]
        assert not csp, csp
        pg.evaluate("() => Wanderkarte.dialog()")
        pg.locator('[data-wkv=""]').click()
        pg.locator("#wks").click()
        pg.wait_for_function("() => !!document.querySelector('.leaflet-control-layers-base') && ![...document.querySelectorAll('.leaflet-control-layers-base span')].some(s => s.textContent.trim() === 'Wanderkarte')", timeout=TL)
        assert pg.evaluate("() => localStorage.getItem('mapstyle')") != "eigen"
        assert not errs, errs
    finally:
        pg.context.close()
