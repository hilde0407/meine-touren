"""3.94.1 Foto-Viewer: Kommentar standardmäßig nur als kleiner Knopf; Druck klappt auf und zu (Chromium, 390 px, hell/dunkel); Betrachter ohne Eingabe."""
import pytest

from tests.helpers_ui import T
from tests.test_erinnerungen_ui import app, browser, close, photos  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.test_fotokommentar_393_ui import _komm, _req, leer, aktuelle_id  # noqa: F401


def handy(pw, app, schema):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 760}, color_scheme=schema, has_touch=True, is_mobile=True, locale="de-DE")
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(f"{app}/#/dash")
    pg.wait_for_function("() => document.querySelectorAll('#hmemsec .erb img, #hmemsec .erg img').length > 0", timeout=T)
    pg.locator("#hmemsec .erg img").first.click()
    pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on') && !document.querySelector('#lbkt').disabled", timeout=T)
    return b, pg


def geo(pg):
    return pg.evaluate("""() => { const r = e => { const x = document.querySelector(e).getBoundingClientRect(); return {l: x.left, r: x.right, t: x.top, b: x.bottom, h: x.height}; };
        return {over: document.documentElement.scrollWidth - innerWidth, vw: innerWidth, k: r('#lbk'), b: r('#lbkb'), img: r('#lbi'), ta: r('#lbkt'),
                ta_vis: getComputedStyle(document.querySelector('#lbkt')).display !== 'none' && document.querySelector('#lbkbody').offsetHeight > 0}; }""")


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_standard_zu_knopf_oeffnet_und_schliesst(pw, app, schema):
    b, pg = handy(pw, app, schema)
    pid = aktuelle_id(pg)
    zu = geo(pg)
    btn = pg.locator("#lbkb")
    assert btn.get_attribute("aria-expanded") == "false" and not zu["ta_vis"] and not pg.locator("#lbkt").is_visible()      # standardmäßig zu
    assert zu["b"]["h"] >= 44 and zu["k"]["h"] <= 70 and zu["over"] == 0 and zu["k"]["l"] >= 0 and zu["k"]["r"] <= zu["vw"]
    assert btn.locator("svg").count() == 1 and btn.get_attribute("title") == "Kommentar anzeigen" and "Kommentar anzeigen" in btn.get_attribute("aria-label")
    assert pg.locator("#lbkp").inner_text() == "Kommentar hinzufügen"
    btn.click()                                                                                    # öffnen: Eingabe sichtbar und fokussiert
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'lbkt'", timeout=T)
    auf = geo(pg)
    assert btn.get_attribute("aria-expanded") == "true" and auf["ta_vis"] and pg.locator("#lbks").is_visible() and auf["over"] == 0
    assert auf["k"]["r"] <= auf["vw"] and auf["k"]["b"] <= 760 and auf["img"]["b"] <= auf["k"]["t"] and auf["k"]["h"] > zu["k"]["h"]
    pg.locator("#lbkt").fill("Nur ein Satz am Handy")
    btn.click()                                                                                    # zuklappen speichert und zeigt den Text einzeilig im Knopf
    pg.wait_for_function("() => document.querySelector('#lbkp').textContent === 'Nur ein Satz am Handy'", timeout=T)
    z2 = geo(pg)
    assert btn.get_attribute("aria-expanded") == "false" and not z2["ta_vis"] and z2["k"]["h"] == zu["k"]["h"] and z2["b"]["h"] == zu["b"]["h"]
    assert [k["text"] for k in _komm(app, pid)] == ["Nur ein Satz am Handy"]
    # Blättern in zugeklapptem Zustand: Rahmen bleibt gleich, kein Zähler bei einem Kommentar
    assert pg.locator("#lbkc").is_hidden()
    pg.locator('#lb [data-a="next"]').click()
    pg.wait_for_function("(a) => PH_LIST[LB_I].id !== a && !document.querySelector('#lbkt').disabled", arg=pid, timeout=T)
    assert geo(pg)["k"] == z2["k"] and pg.locator("#lbkp").inner_text() == "Kommentar hinzufügen"
    # Schließen und neu öffnen: wieder zu
    pg.keyboard.press("Escape")
    pg.locator("#hmemsec .erg img").first.click()
    pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on')", timeout=T)
    assert not pg.evaluate("() => document.querySelector('#lb').classList.contains('ko')") and not pg.errors, pg.errors
    b.close()


def test_betrachter_ohne_eingabe(pw, app):
    b, pg = handy(pw, app, "light")
    pid = aktuelle_id(pg)
    pg.keyboard.press("Escape")
    _req(app, f"/api/photos/{pid}/comments", "POST", {"text": "Erster"})
    _req(app, f"/api/photos/{pid}/comments", "POST", {"text": "Zweiter, neuester"})
    pg.evaluate("() => { ME.user = {role: 'viewer', name: 'Oma'}; }")
    pg.locator("#hmemsec .erg img").first.click()
    pg.wait_for_function("() => document.querySelector('#lbkp').textContent === 'Zweiter, neuester'", timeout=T)
    assert pg.locator("#lbkc").inner_text() == "2" and not pg.locator("#lbkt").is_visible()
    pg.locator("#lbkb").click()
    assert pg.locator("#lbkv").inner_text() == "Zweiter, neuester" and pg.locator("#lbkv").is_visible()
    assert not pg.locator("#lbkt").is_visible() and not pg.locator("#lbks").is_visible() and not pg.locator("#lbkd").is_visible()
    assert not pg.evaluate("() => document.activeElement && document.activeElement.id === 'lbkt'") and geo(pg)["over"] == 0
    pg.locator("#lbkb").click()
    assert not pg.locator("#lbkv").is_visible()
    b.close()


@pytest.mark.parametrize("lang,anz,hin", [("en", "Show comment", "Add a comment"), ("fr", "Afficher le commentaire", "Ajouter un commentaire"), ("es", "Mostrar comentario", "Añadir un comentario")])
def test_knopf_sprachen(pw, app, lang, anz, hin):
    pg = browser(pw, app, lang=lang)
    pg.locator("#hmemsec .erg img").first.click()
    pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on') && !document.querySelector('#lbkt').disabled", timeout=T)
    assert pg.locator("#lbkb").get_attribute("title") == anz and pg.locator("#lbkp").inner_text() == hin
    close(pg)
