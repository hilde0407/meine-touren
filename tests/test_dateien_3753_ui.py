"""3.75.3 – saveFile in der Oberfläche: im Browser ein Blob-Download, in der App (MTApp vorhanden) über eine echte Adresse /api/dl/<Marke> mit Dateinamen;
Meldung „<Datei> gespeichert“, Fehler „<Vorgang> nicht möglich: <Grund>“. Browser (Chromium), die App wird mit einer Attrappe von MTApp nachgestellt (nicht auf dem Handy geprüft)."""
from pathlib import Path

from playwright.sync_api import expect

from tests.test_wanderfuehrer_373_ui import app, pw, T  # noqa: F401
from tests.helpers_ui import quiet


def _page(pw, app, mtapp):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, service_workers="block", accept_downloads=True, reduced_motion="reduce")
    ctx.add_init_script("try { localStorage.setItem('lang', 'de'); } catch (e) {}" + ("window.MTApp = {version: () => '1.0'};" if mtapp else ""))
    pg = ctx.new_page()
    pg.b_ = b
    pg.goto(app["url"] + "/#/wanderfuehrer")
    pg.wait_for_selector("#gfl details.gfb, #gfempty", timeout=T)
    quiet(pg, 2000)
    return pg


SAVE = "async () => { try { return await saveFile('Ansicht exportieren', 'ansicht-test.json', JSON.stringify({a: 'ü'}), 'application/json'); } catch (e) { return 'FEHLER ' + e.message; } }"


def test_browser_blob_download(pw, app):
    pg = _page(pw, app, False)
    with pg.expect_download() as dl:
        msg = pg.evaluate(SAVE)
    assert msg == "ansicht-test.json gespeichert" and dl.value.url.startswith("blob:")
    assert dl.value.suggested_filename == "ansicht-test.json" and '"ü"' in Path(dl.value.path()).read_text(encoding="utf-8")
    pg.b_.close()


def test_app_download_ueber_echte_adresse(pw, app):
    pg = _page(pw, app, True)
    with pg.expect_download() as dl:
        msg = pg.evaluate(SAVE)
    assert msg == "ansicht-test.json gespeichert · Ordner „Downloads“"
    assert "/api/dl/" in dl.value.url and not dl.value.url.startswith("blob:")
    assert dl.value.suggested_filename == "ansicht-test.json" and '"ü"' in Path(dl.value.path()).read_text(encoding="utf-8")
    pg.b_.close()


def test_app_fehler_als_meldung_nach_fehlerregel(pw, app):
    pg = _page(pw, app, True)
    pg.route("**/api/dl?*", lambda r: r.fulfill(status=413, json={"detail": "Die Datei ist zu groß (höchstens 300 MB)"}))
    started = []
    pg.on("download", lambda d: started.append(d))
    msg = pg.evaluate(SAVE)
    assert msg == "FEHLER Ansicht exportieren nicht möglich: Die Datei ist zu groß (höchstens 300 MB)" and not started
    pg.unroute("**/api/dl?*")
    pg.route("**/api/dl?*", lambda r: r.abort())
    assert pg.evaluate(SAVE).startswith("FEHLER Ansicht exportieren nicht möglich: Keine Verbindung zum Server")
    pg.b_.close()
