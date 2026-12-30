"""3.134.0 Browser: „Erscheinungsbild“ im Blatt „Mehr“ setzt Hell/Dunkel fest, auch gegen die Einstellung des Geräts; „Automatisch“ folgt ihr wieder."""
from tests.test_namen_sportart_31054_ui import TL, _page, app, expect, pw  # noqa: F401

HG = "getComputedStyle(document.body).backgroundColor"


def test_ui_erscheinungsbild_waehlen(pw, app):
    pg = _page(pw, app, width=390, height=844, scheme="dark", lang="de")
    try:
        pg.goto(f"{app['url']}/#/dash")
        pg.wait_for_selector("#tmore", timeout=TL)
        dunkel = pg.evaluate(HG)

        def waehle(k):
            pg.locator("#tmore").click()
            pg.locator(f".uimod [data-th={k}]").click()
            expect(pg.locator(".uimod")).to_have_count(0)

        waehle("hell")
        hell = pg.evaluate(HG)
        assert hell != dunkel
        pg.reload()
        pg.wait_for_selector("#tmore", timeout=TL)
        assert pg.evaluate(HG) == hell                      # bleibt nach dem Neuladen
        waehle("auto")
        assert pg.evaluate(HG) == dunkel
        pg.emulate_media(color_scheme="light")
        pg.wait_for_function(f"() => {HG} === '{hell}'", timeout=TL)
        waehle("dunkel")
        assert pg.evaluate(HG) == dunkel
    finally:
        pg.context.close()
