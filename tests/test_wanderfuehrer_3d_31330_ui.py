"""3.133.0 – Wanderführer (Browser): jede Buchtour hat „3D“, öffnet die Geländeansicht im Vollbild; Schließen und Zurück-Taste führen zur Liste. 390 px. Fantasiebücher."""
import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T  # noqa: E402
from tests.test_gleitschirm_3105_ui import DEM, OSM  # noqa: E402
from tests.test_wanderfuehrer_353_ui import pw, _ctx, _page, _shots  # noqa: E402,F401
from tests.test_wanderfuehrer_region_3119_ui import app, _open  # noqa: E402,F401


def test_3d_karte_oeffnen_schliessen_zurueck(pw, app):
    ctx = _ctx(pw, 390)
    pg = _page(ctx)
    _open(pg, app)
    pg.locator("details.gfb").first.locator("summary").click()
    knopf = pg.locator(".gf3d").first
    b = knopf.bounding_box()
    assert b["height"] >= 40 and b["width"] >= 40
    knopf.click()
    expect(pg.locator(".wf3d .wf3dt")).to_contain_text("Rundweg", timeout=T)
    expect(pg.locator(".wf3d .gsstage")).to_have_attribute("data-ansicht", __import__("re").compile("gelaende|einfach"), timeout=T)
    for k in pg.locator(".wf3d .gstools button:visible").all():
        assert k.bounding_box()["height"] >= 44
    assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
    _shots(pg, "wf-3d-390.png")
    pg.click("#wf3dx")
    expect(pg.locator(".wf3d")).to_have_count(0)
    knopf.click()
    expect(pg.locator(".wf3d")).to_have_count(1, timeout=T)
    pg.go_back()
    expect(pg.locator(".wf3d")).to_have_count(0, timeout=T)
    assert "#/wanderfuehrer" in pg.url
    assert not pg.errors, pg.errors
    ctx.browser_.close()


def test_3d_karte_mit_gelaende(pw, app):
    ctx = _ctx(pw, 390)
    pg = _page(ctx)
    pg.route("**/tiles/dem/**", lambda r: r.fulfill(status=200, body=DEM, content_type="image/png"))
    pg.route("**/tiles/osm/**", lambda r: r.fulfill(status=200, body=OSM, content_type="image/png"))
    _open(pg, app)
    pg.locator("details.gfb").first.locator("summary").click()
    pg.locator(".gf3d").first.click()
    expect(pg.locator(".wf3d .gsstage")).to_have_attribute("data-ansicht", "gelaende", timeout=T)
    expect(pg.locator("#walook")).to_be_enabled()
    expect(pg.locator("#gsexup")).to_be_visible()
    pg.wait_for_timeout(1200)
    _shots(pg, "wf-3d-gelaende-390.png")
    assert not pg.errors, pg.errors
    ctx.browser_.close()
