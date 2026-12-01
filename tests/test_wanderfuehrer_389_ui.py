"""3.89.0 – Wanderführer-Fortschritt (Browser, Chromium; Bücher wie in test_wanderfuehrer_353_ui): „dieses Jahr gewandert: n“ im Buchkopf, Jahresübersicht
„Buchtouren geschafft“ (eingeklappt), Reihenfolge „Entfernung“ (Standort nur auf Tippen, nichts gespeichert oder gesendet, Rückfall Heimatort), 390 px hell/dunkel."""
import json
from datetime import datetime

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T  # noqa: E402
from tests.test_wanderfuehrer_353_ui import B1, B2, B3, B4, app, pw, _card, _ctx, _open, _page, _shots  # noqa: E402,F401

GEO_ZAEHLER = "window.__geo = 0; if (navigator.geolocation) { const o = navigator.geolocation.getCurrentPosition.bind(navigator.geolocation); navigator.geolocation.getCurrentPosition = (...a) => { window.__geo++; return o(...a); }; }"


def _progress(app):
    import urllib.request
    return json.load(urllib.request.urlopen(app["url"] + "/api/guides/progress"))


def test_dieses_jahr_im_buchkopf_und_jahresuebersicht(pw, app):
    jahr = str(datetime.now().year)
    gp = {b["book"]: b for b in _progress(app)}
    ctx = _ctx(pw)
    pg = _page(ctx)
    _open(pg, app)
    for book in (B1, B2, B4):
        n = gp[book]["jahre"].get(jahr, 0)
        z = _card(pg, book)
        if n:
            expect(z.locator(".gfj")).to_have_text(f"dieses Jahr gewandert: {n}")
        else:
            assert z.locator(".gfj").count() == 0
    assert _card(pg, B3).locator(".gfj").count() == 0                           # Buch ohne gewanderte Buchtour: keine Zeile
    assert _card(pg, B3).locator(".gfn").inner_text() == "0 von 80 gewandert"   # die vorhandene Kopfzeile bleibt der einzige Zähler
    j = pg.locator("details.gfjy")
    assert j.count() == 1 and j.get_attribute("open") is None                   # eingeklappt
    expect(j.locator("summary b")).to_have_text("Buchtouren geschafft")
    expect(j.locator("summary .gfjs")).to_have_text("49 Buchtouren")           # 30 + 12 + 0 + 5 + 2 wie die Kopfzeilen
    j.locator("summary").click()
    zeilen = [t.split() for t in j.locator(".rows .r").all_inner_texts()]
    summe = {}
    for b in gp.values():
        for y, n in b["jahre"].items():
            summe[y] = summe.get(y, 0) + n
    assert {y: int(n) for y, n in zeilen} == summe and sum(summe.values()) == 49
    assert [y for y, _ in zeilen] == sorted(summe, reverse=True)
    assert not pg.errors, pg.errors
    ctx.browser_.close()


def test_jahresuebersicht_mehrere_jahre_390_ohne_waagerechten_lauf(pw, app):
    for scheme in ("light", "dark"):
        ctx = _ctx(pw, 390, scheme)
        pg = _page(ctx)

        def umbauen(route):
            r = route.fetch()
            d = r.json()
            d[0]["jahre"] = {str(y): 40 - i for i, y in enumerate(range(2026, 2012, -1))}
            route.fulfill(response=r, body=json.dumps(d))
        pg.route("**/api/guides/progress", umbauen)
        _open(pg, app)
        j = pg.locator("details.gfjy")
        j.locator("summary").click()
        assert j.locator(".rows .r").count() >= 14
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        r = j.evaluate("e => { const b = e.getBoundingClientRect(); return [b.left, b.right, innerWidth]; }")
        assert r[0] >= 0 and r[1] <= r[2] + 1
        for sel in (".gfz", ".gfjy summary"):
            assert pg.locator(sel).first.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
        _shots(pg, f"wf-jahre-390-{scheme}.png", j)
        assert not pg.errors, pg.errors
        ctx.browser_.close()


def test_entfernung_standort_nur_auf_tippen_nichts_gesendet(pw, app):
    ctx = _ctx(pw, 390)
    ctx.grant_permissions(["geolocation"])
    ctx.set_geolocation({"latitude": 46.6, "longitude": 12.5})                  # Startpunkt der Buchtour 41 in Buch 4 (offen)
    ctx.add_init_script(GEO_ZAEHLER)
    anfragen = []
    ctx.on("request", lambda r: anfragen.append((r.url, r.post_data or "")))
    pg = _page(ctx)
    _open(pg, app)
    c = _card(pg, B4)
    c.locator("summary").click()
    expect(c.locator(".gfrows .r").first).to_be_visible(timeout=T)
    assert pg.evaluate("window.__geo") == 0                                    # nie automatisch
    opts = pg.locator("#gfo option").all_inner_texts()
    assert opts[-1] == "Entfernung" and "Entfernung" in opts
    pg.select_option("#gfo", "zuletzt")
    pg.select_option("#gfo", "laenge")
    assert pg.evaluate("window.__geo") == 0
    pg.select_option("#gfo", "entfernung")
    expect(pg.locator("#gfmsg")).to_have_text("Entfernung vom Standort deines Geräts (wird nicht gespeichert)", timeout=T)
    assert pg.evaluate("window.__geo") == 1
    erste = c.locator(".gfrows .r").first
    expect(erste.locator(".gfdist")).to_contain_text("entfernt")
    assert erste.inner_text().startswith("41 ")                                 # die nächste offene Buchtour steht oben
    assert erste.get_attribute("class").find("done") < 0
    zeilen = c.locator(".gfrows .r")
    dist = [float(t.replace(",", ".").split("km")[0].split()[-1]) for t in c.locator(".gfdist").all_inner_texts()]
    offen = [zeilen.nth(i).get_attribute("class").find("done") < 0 for i in range(zeilen.count())]
    assert offen == sorted(offen, reverse=True)                                 # offene zuerst, dann gewanderte
    k = offen.index(False) if False in offen else len(offen)
    assert dist[:k] == sorted(dist[:k])                                         # je Gruppe nach Entfernung
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert "wo=entfernung" in pg.evaluate("location.hash")
    assert not [u for u, b in anfragen if "46.6" in u or "12.5" in u or "46.6" in b or "46.59" in b]       # Standort nie gesendet
    assert "46.6" not in json.dumps(pg.evaluate("Object.assign({}, localStorage)"))                          # und nie gespeichert
    assert not [1 for u, b in anfragen if "/api/settings" in u and b]
    # geteilter Link holt keinen Standort
    pg.goto(app["url"] + "/#/wanderfuehrer?wo=entfernung")
    pg.reload()
    pg.wait_for_selector("#gfl details.gfb", timeout=T)
    assert pg.evaluate("window.__geo") == 0 and pg.locator("#gfo").input_value() == ""
    assert not pg.errors, pg.errors
    ctx.browser_.close()


def test_entfernung_ohne_standort_heimatort_oder_meldung(pw, app):
    ctx = _ctx(pw, 390, "dark")
    ctx.add_init_script("navigator.geolocation.getCurrentPosition = (ok, err) => err({code: 1});")
    pg = _page(ctx)
    _open(pg, app)
    pg.select_option("#gfo", "entfernung")
    m = pg.locator("#gfmsg")
    expect(m).to_contain_text("Entfernung nicht möglich: Der Standort ist nicht erlaubt.", timeout=T)
    expect(m).to_contain_text("Verwaltung → Allgemein → Heimatort und Puls")
    assert pg.locator("#gfo").input_value() == ""                              # Auswahl springt zurück
    pg.evaluate("""() => fetch('/api/settings', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({home_name: 'Testheim', home_lat: '45.0', home_lng: '12.5'})})""")
    pg.select_option("#gfo", "entfernung")
    expect(m).to_have_text("Entfernung vom Heimatort „Testheim“, der Standort des Geräts fehlt", timeout=T)
    c = _card(pg, B4)
    c.locator("summary").click()
    expect(c.locator(".gfrows .r").first.locator(".gfdist")).to_be_visible(timeout=T)
    assert c.locator(".gfrows .r").first.inner_text().startswith("6 ")          # Buchtour 6 (erste offene) liegt am Heimatort (45,2 Breite)
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    _shots(pg, "wf-entfernung-390-dark.png", c)
    pg.evaluate("() => fetch('/api/settings', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({home_name: '', home_lat: '', home_lng: ''})})")
    assert not pg.errors, pg.errors
    ctx.browser_.close()


@pytest.mark.parametrize("lang,txt", [("en", "Distance"), ("fr", "Distance"), ("es", "Distancia")])
def test_sprachen(pw, app, lang, txt):
    ctx = _ctx(pw, 390, "light", lang)
    pg = _page(ctx)
    _open(pg, app)
    assert pg.locator("#gfo option").last.inner_text() == txt
    assert pg.locator("details.gfjy summary b").inner_text() == {"en": "Guide tours completed", "fr": "Parcours du livre accomplis", "es": "Rutas del libro completadas"}[lang]
    assert "dieses Jahr" not in pg.locator("#gfl").inner_text()
    ctx.browser_.close()
