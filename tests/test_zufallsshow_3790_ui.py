"""3.79.0 – Zufalls-Diashow: Knopf im Baustein „Erinnerungen“ (Übersicht), Filter im Link, endlose Show ohne Wiederholung, Link zur Tour, Handy (390 px)."""
import os
import re
import urllib.parse
from pathlib import Path

from tests.test_erinnerungen_ui import T, app, browser, close, photos, put, ready  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401

ON_ID = "() => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m ? +m[1] : 0; }"


def _query(href):
    return urllib.parse.parse_qs(urllib.parse.urlsplit(href).query)


def test_knopf_immer_sichtbar_mit_filter(pw, app):
    """Auch im Modus „Beste“ gibt es neben „Diashow starten“ den Knopf „Zufalls-Diashow“; er übernimmt Sportart und Zeitraum, nie best/recent/day."""
    put(app, {"mode": "best", "n": 3, "sports": ["mtb"], "range": "all"})
    pg = browser(pw, app)
    a = pg.locator("#hmemsec a.erzufall")
    assert a.count() == 1 and a.is_visible() and a.inner_text() == "Zufalls-Diashow" and a.get_attribute("target") == "_blank"
    q = _query(a.get_attribute("href"))
    assert q.get("random") == ["1"] and q.get("sport") == ["mtb"] and not {"best", "recent", "day", "before"} & set(q), q
    assert pg.locator("#hmemsec a.erdia").inner_text() == "Diashow starten" and "best=60" in pg.locator("#hmemsec a.erdia").get_attribute("href")
    assert a.locator("svg").count() == 1                                                          # Symbol als SVG, nicht als Text
    if os.environ.get("TS_SHOTS"):
        Path(os.environ["TS_SHOTS"]).mkdir(parents=True, exist_ok=True)
        pg.locator("#hmemsec").screenshot(path=str(Path(os.environ["TS_SHOTS"]) / "zufallsshow-baustein-1280.png"))
    close(pg)
    put(app, {"mode": "random", "n": 6})                                                           # Vorgabe: ein einziger Knopf, Adresse wie bisher
    pg = browser(pw, app)
    assert pg.locator("#hmemsec a.erzufall").count() == 1 and pg.locator("#hmemsec a.erdia").count() == 1
    assert pg.locator("#hmemsec a.erdia").get_attribute("href") == "slideshow.html?random=1"
    close(pg)
    put(app, {"mode": "recent", "n": 3, "link": False})                                            # „Link Diashow“ aus: kein Knopf
    pg = browser(pw, app)
    assert pg.locator("#hmemsec a.erzufall").count() == 0
    close(pg)


def test_knopf_auf_dem_handy_ohne_ueberlauf(pw, app):
    put(app, {"mode": "day", "n": 3, "sports": ["hike"]})
    pg = browser(pw, app, width=390, height=900, wait=False)
    pg.wait_for_selector("#hmemsec a.erzufall", state="attached", timeout=T)
    pg.locator("#hmemsec").scroll_into_view_if_needed()
    a = pg.locator("#hmemsec a.erzufall")
    bx = a.bounding_box()
    assert bx["height"] >= 44 and bx["x"] >= 0 and bx["x"] + bx["width"] <= 390, bx
    sv = a.locator("svg").bounding_box()                                                            # Symbol und Text mittig
    assert abs((sv["y"] + sv["height"] / 2) - (bx["y"] + bx["height"] / 2)) <= 1.5
    assert pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") == 0
    if os.environ.get("TS_SHOTS"):
        Path(os.environ["TS_SHOTS"]).mkdir(parents=True, exist_ok=True)
        pg.locator("#hmemsec").screenshot(path=str(Path(os.environ["TS_SHOTS"]) / "zufallsshow-baustein-390.png"))
    close(pg)


def test_diashow_zufall_endlos_ohne_wiederholung(pw, app):
    total = len(photos(app, limit=1500))
    assert total >= 8
    pg = browser(pw, app, width=1280, height=800, wait=False)
    pg.goto(f"{app}/slideshow.html?random=1&sec=15")
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent) && !!document.querySelector('.s.on')", timeout=T)
    seen = [pg.evaluate(ON_ID)]
    for _ in range(2 * total - 1):                                                                  # zwei volle Durchgänge, per Tastatur
        prev = seen[-1]
        pg.keyboard.press("ArrowRight")
        pg.wait_for_function("p => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m && +m[1] !== p; }", arg=prev, timeout=T)
        seen.append(pg.evaluate(ON_ID))
    assert len(set(seen[:total])) == total, seen[:total]                                            # erster Durchgang: jedes Foto genau einmal
    assert len(set(seen[total:])) == total and seen[total] != seen[total - 1]                      # zweiter Durchgang: neu gemischt, nicht dasselbe Foto zweimal hintereinander
    pg.keyboard.press("ArrowLeft")                                                                  # zurück
    pg.wait_for_function("p => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m && +m[1] !== p; }", arg=seen[-1], timeout=T)
    assert pg.evaluate(ON_ID) == seen[-2]
    # Tourname mit Link zur Tour und Datum
    a = pg.locator("#cap b a")
    assert a.count() == 1 and re.match(r"^/#/tour/.+", a.get_attribute("href")) and a.get_attribute("target") == "_blank"
    assert re.search(r"\d{4}", pg.inner_text("#cap"))
    close(pg)


def test_diashow_zufall_filter_und_handy(pw, app):
    n = len(photos(app, sport="mtb", limit=1500))
    assert 0 < n < len(photos(app, limit=1500))
    pg = browser(pw, app, width=390, height=800, wait=False, touch=True)
    pg.goto(f"{app}/slideshow.html?random=1&sport=mtb&sec=15")
    pg.wait_for_function("() => /\\(1\\/\\d+\\)/.test(document.querySelector('#cap').textContent)", timeout=T)
    assert f"(1/{n})" in pg.inner_text("#cap")                                                      # nur die Fotos der Sportart
    assert pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") == 0
    bx = pg.evaluate("() => { const r = document.querySelector('#ctl').getBoundingClientRect(); return [r.left, r.right]; }")
    assert bx[0] >= 0 and bx[1] <= 390, bx                                                          # Bedienleiste passt auf 390 px
    assert pg.evaluate("() => document.querySelector('#bshr').style.display") == "none"            # Zufall: kein Teilen-Link
    assert pg.evaluate("() => ['bprv','bnxt','bpp','bfs','bx'].every(i => { const b = document.getElementById(i), s = b.querySelector('svg'); if (!s) return false; const r = b.getBoundingClientRect(), q = s.getBoundingClientRect(); return Math.abs(q.left + q.width / 2 - r.left - r.width / 2) <= 1 && Math.abs(q.top + q.height / 2 - r.top - r.height / 2) <= 1; })")   # Symbole SVG und mittig
    pg.keyboard.press("Space")
    assert pg.evaluate("() => document.querySelector('#bpp path').getAttribute('d')").startswith("M8 5")                                  # Pause: Symbol wechselt auf „Weiter“
    pg.keyboard.press("Space")
    first = pg.evaluate(ON_ID)
    pg.touchscreen.tap(360, 400)                                                                    # rechtes Drittel: weiter
    pg.wait_for_function("p => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m && +m[1] !== p; }", arg=first, timeout=T)
    assert f"(2/{n})" in pg.inner_text("#cap")
    if os.environ.get("TS_SHOTS"):
        Path(os.environ["TS_SHOTS"]).mkdir(parents=True, exist_ok=True)
        pg.touchscreen.tap(195, 400); pg.wait_for_timeout(500)
        pg.screenshot(path=str(Path(os.environ["TS_SHOTS"]) / "zufallsshow-diashow-390.png"))
    close(pg)
