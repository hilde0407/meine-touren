"""3.86.0 „Gehärtete Wiederherstellung“ (Chromium): Vorschau Sicherung/Heute mit Warnung („Aktuell sind 3 Touren neuer …“), Bestätigung per Tastatur,
„Wiederherstellung rückgängig machen“, 390 px ohne waagerechten Lauf, hell/dunkel, Deutsch/Englisch. Nur Wegwerf-Daten.
Das Hilfsmaterial (Server, Seite, Bereich) kommt aus test_wiederherstellung_340_ui.py."""
import sqlite3
import time

import pytest
from tests.helpers_ui import settled
from tests.test_wiederherstellung_340_ui import (SCAN, DE, TL, _bereich, _contrast, _im_fenster, _no_hscroll, _page, _pruefen, _req, _shot, _zeile, app, expect, pw)  # noqa: F401


@pytest.fixture
def stand(app):
    """Sicherung mit 5 Touren; danach 3 neuere Touren direkt in die Datenbank des Testservers (heute: 8 Touren)."""
    for f in app["bak"].glob("*.zip") if app["bak"].exists() else []:
        f.unlink()
    c = sqlite3.connect(str(app["data"] / "komoot_hub.sqlite"))
    c.execute("DELETE FROM tours WHERE id LIKE 'neu%'"); c.commit()
    name = _req(app, "/api/backup/now", "POST")["name"]
    now = int(time.time())
    for i in range(3):
        c.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (f"neu{i}", f"Neue Wanderung {i}", "hike", now - (1 + i) * 3600, now - (1 + i) * 3600 + 100, 5000, 3600, 100, 100, 48.0, 8.0, "tour_recorded", "komoot"))
    c.commit(); c.close()
    yield app["bak"] / name
    c = sqlite3.connect(str(app["data"] / "komoot_hub.sqlite"))
    c.execute("DELETE FROM tours WHERE id LIKE 'neu%'"); c.commit(); c.close()


def _tour_ids(app):
    return sorted(t["id"] for t in _req(app, "/api/tours") if t["id"].startswith("neu"))


@pytest.mark.parametrize("width,scheme,lang,tag", [(390, "dark", "de", "390-dunkel"), (390, "light", "en", "390-hell-en"), (1280, "light", "de", "1280-hell")])
def test_vorschau_warnung_tastatur_und_rueckgaengig(pw, app, stand, width, scheme, lang, tag):
    en = lang == "en"
    pg = _page(pw, app, width=width, height=844 if width == 390 else 1000, scheme=scheme, lang=lang)
    try:
        _bereich(pg, app)
        expect(pg.locator("#rsun")).to_be_empty()                                       # noch nichts zurückgespielt: kein „Rückgängig“
        pg.locator("#rsls .rsi input").first.check()
        _pruefen(pg)
        box = pg.locator(".rsbox")
        # Vorschau: Gegenüberstellung mit neuester Tour, Warnung mit Zahl
        assert _zeile(pg, 0) == ["5", "8"]
        expect(box.locator(".rswarn")).to_contain_text("Attention: this backup is not up to date." if en else "Achtung: Diese Sicherung ist nicht auf dem neuesten Stand.")
        expect(box.locator(".rswarn")).to_contain_text("Currently 3 tours are newer than this backup and will be lost." if en else "Aktuell sind 3 Touren neuer als diese Sicherung und gehen verloren.")
        expect(box.locator(".rswarn li")).to_have_count(1)                              # „Touren: 5 statt 8“ wäre dieselbe Aussage noch einmal
        expect(box.locator(".rstab tbody tr").last).to_contain_text("Newest tour" if en else "Neueste Tour")
        assert box.locator(".rswarn").get_attribute("role") == "alert"
        if en:
            assert pg.evaluate(SCAN, [".rsbox", DE]) == []
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, ".rsbox") and _im_fenster(pg, ".rsbox .rstab")
        for sel in (".rsbox .rswarn", ".rsbox .rswarn li", ".rsbox .rstab tbody th"):
            assert _contrast(pg, sel) >= 4.5, (sel, _contrast(pg, sel))
        _shot(pg, f"386-vorschau-{tag}.png")

        # Bestätigung nur mit der Tastatur: Abbrechen -> Tab -> Häkchen (Leertaste) -> Tab -> Abbrechen -> Tab -> Knopf (Enter)
        assert pg.evaluate("() => document.activeElement.id") == "rsno"
        pg.keyboard.press("Tab")
        assert pg.evaluate("() => document.activeElement.id") == "rsok"
        pg.keyboard.press("Space")
        expect(pg.locator("#rsyes")).to_be_enabled(timeout=TL)
        pg.keyboard.press("Tab")
        assert pg.evaluate("() => document.activeElement.id") == "rsno"                 # Reihenfolge wie im Dialog: Abbrechen vor dem gefährlichen Knopf
        pg.keyboard.press("Tab")
        assert pg.evaluate("() => document.activeElement.id") == "rsyes"
        pg.keyboard.press("Enter")
        expect(pg.locator("#rsdone")).to_be_visible(timeout=TL)
        assert _zeile(pg, 0) == ["8", "5"] and _tour_ids(app) == []
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, ".rsbox")
        with pg.expect_navigation(timeout=TL):
            pg.click("#rsno")

        # Rückgängig: eigener Knopf im Bereich, gleiche Vorschau, gleiche Bestätigung
        _bereich(pg, app)
        expect(pg.locator("#rsundo")).to_be_visible(timeout=TL)
        expect(pg.locator("#rsundo")).to_have_text("Undo the restore" if en else "Wiederherstellung rückgängig machen")
        assert pg.evaluate("() => document.querySelector('#rsundo').getBoundingClientRect().height >= 44")
        assert _no_hscroll(pg) and _im_fenster(pg, "#rsun")
        assert _contrast(pg, "#rsundo") >= 4.5
        _shot(pg, f"386-rueckgaengig-bereich-{tag}.png")
        pg.click("#rsundo")
        expect(pg.locator(".rsbox")).to_be_visible(timeout=TL)
        expect(pg.locator(".rsbox h2")).to_have_text("Undo the restore" if en else "Wiederherstellung rückgängig machen")
        assert _zeile(pg, 0) == ["8", "5"]
        expect(pg.locator(".rswarn")).to_have_count(0)                                  # der Stand vorher ist nicht „älter“
        expect(pg.locator("#rsyes")).to_have_text("Undo now" if en else "Jetzt rückgängig machen")
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, ".rsbox")
        _shot(pg, f"386-rueckgaengig-vorschau-{tag}.png")
        pg.locator("#rsok").scroll_into_view_if_needed()
        pg.locator("#rsok").check()
        pg.click("#rsyes")
        expect(pg.locator("#rsdone")).to_contain_text("Done: the previous state is back." if en else "Fertig: Der vorherige Stand ist wieder da.", timeout=TL)
        assert _tour_ids(app) == ["neu0", "neu1", "neu2"]
        if en:
            assert pg.evaluate(SCAN, [".rsbox", DE]) == []
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()
