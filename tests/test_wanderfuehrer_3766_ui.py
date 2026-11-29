"""3.76.6 – Tournamen angleichen (Browser): Abdeckung je Zeile, „nur teilweise“ (< 85 %) nicht vorgewählt, Hinweis zur Anzahl je Buchtour."""
import json

from playwright.sync_api import expect

from tests.test_wanderfuehrer_373_ui import app, pw, _page, _dlg, _btn, T  # noqa: F401

ITEMS = [
    {"tour": "t1", "name": "Lauf 1", "title": "Rhein-Wisper-Glück", "book": "Wispertrail", "gid": 1, "ts": 1700000500, "komoot": False, "mehrere": False, "abdeckung": 98, "anzahl": 3},
    {"tour": "t2", "name": "Lauf 2", "title": "Rhein-Wisper-Glück", "book": "Wispertrail", "gid": 1, "ts": 1700000400, "komoot": False, "mehrere": False, "abdeckung": 85, "anzahl": 3},
    {"tour": "t3", "name": "Kurz", "title": "Rhein-Wisper-Glück", "book": "Wispertrail", "gid": 1, "ts": 1700000300, "komoot": False, "mehrere": False, "abdeckung": 78, "anzahl": 3},
]


def test_vorauswahl_unter_85_prozent_nicht_vorgewaehlt(pw, app):
    pg = _page(pw, app)
    pg.route("**/api/guides/rename-suggestions", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"items": ITEMS, "komoot_moeglich": False, "komoot_grund": ""})))
    pg.click("#gfnames")
    rows = _dlg(pg).locator(".gfnr")
    expect(rows).to_have_count(3, timeout=T)
    expect(rows.nth(0).locator("small")).to_contain_text("deckt 98 % der Buchtour ab")
    expect(rows.nth(0).locator("small")).to_contain_text("3 Touren zu „Rhein-Wisper-Glück“")
    expect(rows.nth(2).locator("small")).to_contain_text("nur teilweise")
    assert "nur teilweise" not in rows.nth(1).locator("small").inner_text()          # genau 85 % zählt als voll
    checked = [rows.nth(i).locator("input").is_checked() for i in range(3)]
    assert checked == [True, True, False]
    expect(_dlg(pg).locator("#gfncnt")).to_have_text("2 von 3 gewählt")
    rows.nth(2).locator("input").check()
    expect(_dlg(pg).locator("#gfncnt")).to_have_text("3 von 3 gewählt")
    assert not pg.errors, pg.errors
