"""3.133.2 Browser (390 px): Im Dialog „Tour umbenennen“ steht „auch bei Komoot umbenennen“ auch bei lokal gespeicherten Touren, die hochgeladen sind – sonst nicht."""
from tests.test_namen_sportart_31054_ui import TL, _menue, _page, app, expect, pw  # noqa: F401


def test_ui_schalter_nur_bei_hochgeladener_lokaler_tour(pw, app):
    import sqlite3
    pfad = app["data"] / "komoot_hub.sqlite"
    with sqlite3.connect(pfad) as c:
        c.execute("INSERT INTO tour_uploads(tour_id,portal,remote_id,status,msg,ts) VALUES(?,'komoot','4711','uploaded','',1)", (app["g1"],))
    pg = _page(pw, app, width=390, height=844, scheme="light", lang="de")
    try:
        for tid, sichtbar in ((app["g1"], True), (app["g2"], False)):
            pg.goto(f"{app['url']}/#/tour/{tid}")
            pg.wait_for_selector(".tact-bar [data-g=edit]", timeout=TL)
            _menue(pg, "ren")
            schalter = pg.locator(".uimod #rkom")
            if sichtbar:
                expect(schalter).to_be_visible(timeout=TL)
            else:
                expect(pg.locator(".uimod #rsg")).to_be_visible(timeout=TL)
                expect(schalter).to_be_hidden()
            pg.locator(".uimod #rcx").click()
            expect(pg.locator(".uimod")).to_have_count(0)
    finally:
        pg.context.close()
