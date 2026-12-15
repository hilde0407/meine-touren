"""3.76.5 – Seite Wanderführer (Browser, Chromium): bei langsamer Antwort erscheint nach 2 s der Hinweis zum Abgleich, danach die Seite wie gewohnt."""
from playwright.sync_api import expect
from tests.helpers_ui import ms  # noqa: E402,F401

from tests.test_wanderfuehrer_373_ui import app, pw, _page, T  # noqa: F401

HINT = "Der Abgleich ‚schon gewandert‘ wird berechnet, das kann beim ersten Mal etwas dauern."


def test_hinweis_nach_zwei_sekunden_bei_langsamem_abgleich(pw, app):
    pg = _page(pw, app)
    pg.evaluate("""() => { const f = window.fetch; window.fetch = (u, o) => String(u).includes('/api/guides/progress') ? new Promise(r => setTimeout(r, 3200)).then(() => f(u, o)) : f(u, o); }""")
    pg.evaluate("location.hash = '#/uebersicht'")
    pg.evaluate("location.hash = '#/wanderfuehrer'")
    expect(pg.locator("#plb")).to_contain_text("Wird geladen", timeout=ms(1500))
    assert pg.locator("#gfslow").count() == 0
    expect(pg.locator("#gfslow")).to_have_text(HINT, timeout=T)
    pg.wait_for_selector("#gfl details.gfb", timeout=T)
    assert pg.locator("#gfslow").count() == 0 and not pg.errors
