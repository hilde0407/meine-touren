"""3.90.1 Reiter „Daten & Pflege“ in der Verwaltung (Chromium): Reiter an der richtigen Stelle, Karte „Datenpflege“ darin (nicht mehr im Zustand), im Zustand nur die Zeile mit Link,
alte Adressen führen weiter, Browser-Zurück stimmt; 390 px und 1280 px, hell/dunkel, Deutsch/Englisch/Französisch/Spanisch, ohne waagerechten Lauf, Tippflächen ab 44 px."""
import pytest
from tests.helpers_ui import settled, ms
from tests.test_datenpflege_387_ui import DE, app  # noqa: F401
from tests.test_wiederherstellung_340_ui import SCAN, _contrast, _im_fenster, _no_hscroll, _page, _shot, expect, pw  # noqa: F401

TL = ms(20000)
NAMEN = {"de": "Daten & Pflege", "en": "Data & care"}
ZEILE = {"de": "Vorschl", "en": "suggestion"}


def _tabs(pg):
    return pg.evaluate("() => [...document.querySelectorAll('#atabs button')].map(b => [b.dataset.t, b.textContent.trim()])")


@pytest.mark.parametrize("width,scheme,lang,tag", [(390, "dark", "de", "390-dunkel"), (390, "light", "en", "390-hell-en"), (1280, "light", "de", "1280-hell"), (1280, "dark", "en", "1280-dunkel-en")])
def test_reiter_inhalt_und_link(pw, app, width, scheme, lang, tag):
    en = lang == "en"
    pg = _page(pw, app, width=width, height=844 if width == 390 else 1000, scheme=scheme, lang=lang)
    try:
        pg.goto(app["url"] + "#/admin")
        expect(pg.locator("#atabs button")).to_have_count(7, timeout=TL)          # 3.99.0: sieben Reiter
        ids = [t[0] for t in _tabs(pg)]
        assert ids[-3:] == ["handy", "pflege", "sicher"], ids                 # vor „Sicherung & Zugang“
        assert dict(_tabs(pg))["pflege"] == NAMEN[lang]
        # Tippfläche des Reiters
        assert pg.evaluate("() => document.querySelector('#atabs [data-t=pflege]').getBoundingClientRect().height >= 44")
        # Allgemein: im Zustand nur die Zeile, nicht die Karte
        expect(pg.locator("#hlt .dpfkurz")).to_be_visible(timeout=TL)
        assert pg.locator("#hlt #dpf, #hlt .dpfr").count() == 0
        expect(pg.locator("#hlt .dpfkurz")).to_contain_text(ZEILE[lang])
        expect(pg.locator("#hlt .dpfkurz")).to_contain_text("Data care:" if en else "Datenpflege:")
        assert pg.evaluate("() => document.querySelector('#hlt .dpfkurz a').getBoundingClientRect().height >= 44")
        assert pg.locator("#dpfp").evaluate("e => !!e.closest('.atab[data-t=pflege]')")
        assert _contrast(pg, "#hlt .dpfkurz span") >= 4.5
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#hlt .dpfkurz")
        _shot(pg, f"3901-allgemein-{tag}.png")
        # Link → Reiter „Daten & Pflege“ (Karte erscheint, Adresse stimmt)
        pg.click("#hlt .dpfkurz a")
        expect(pg.locator('.atab[data-t="pflege"]')).to_be_visible(timeout=TL)
        expect(pg.locator('.atab[data-t="allgemein"]')).to_be_hidden()
        expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
        assert pg.evaluate("() => location.hash") == "#/admin?tab=pflege"
        assert pg.locator("#atabs button.on").get_attribute("data-t") == "pflege"
        assert pg.locator("#dpfp > h2").inner_text() == ("Data care" if en else "Datenpflege")
        settled(pg)
        assert _no_hscroll(pg) and _im_fenster(pg, "#dpfp")
        assert pg.evaluate("() => document.querySelector('#atabs button.on').getBoundingClientRect().right <= document.querySelector('#atabs').getBoundingClientRect().right + 1")
        assert pg.evaluate("() => [...document.querySelectorAll('#dpf .btn')].every(b => b.getBoundingClientRect().height >= 43.5)")
        for sel in ("#dpfp > h2", ".dpfr .dpft", ".dpfr .dpfe"):
            assert _contrast(pg, sel) >= 4.5, (sel, _contrast(pg, sel))
        _shot(pg, f"3901-pflege-{tag}.png")
        if en:
            assert pg.evaluate(SCAN, ["#dpfp", DE]) == []
            assert pg.evaluate(SCAN, ["#hlt .dpfkurz", DE]) == []
        # Zurück: wieder Allgemein
        pg.go_back()
        expect(pg.locator('.atab[data-t="allgemein"]')).to_be_visible(timeout=TL)
        expect(pg.locator('.atab[data-t="pflege"]')).to_be_hidden()
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("hash_", ["#/admin?tab=pflege", "#/admin?tab=datenpflege", "#/admin?tab=daten"])
def test_adressen_fuehren_zum_reiter(pw, app, hash_):
    pg = _page(pw, app)
    try:
        pg.goto(app["url"] + hash_)
        expect(pg.locator('.atab[data-t="pflege"]')).to_be_visible(timeout=TL)
        expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
        assert pg.evaluate("() => location.hash") == "#/admin?tab=pflege"
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_alte_adresse_allgemein_zeigt_zeile_statt_karte_und_verweise(pw, app):
    pg = _page(pw, app)
    try:
        pg.goto(app["url"] + "#/admin?tab=allgemein")
        expect(pg.locator("#hlt .dpfkurz a")).to_have_attribute("href", "#/admin?tab=pflege", timeout=TL)
        pg.goto(app["url"] + "#/check")                                              # 3.96.0: die Seite „Prüfen & Aufräumen“ ist im Reiter aufgegangen, die alte Adresse führt dorthin
        expect(pg.locator('.atab[data-t="pflege"]')).to_be_visible(timeout=TL)
        expect(pg.locator("#dpf .dpfr")).to_have_count(9, timeout=TL)
        assert pg.evaluate("() => location.hash") == "#/admin?tab=pflege"
        assert "Allgemein → Zustand" not in pg.inner_text("#main") and "Prüfen & Aufräumen" not in pg.inner_text("#main")
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("lang", ["fr", "es"])
def test_reitername_franzoesisch_spanisch(pw, app, lang):
    import tests.test_verwaltung_reiter_3381_ui as v
    pg = v._admin(pw, app["url"], lang)
    try:
        namen = dict(_tabs(pg))
        assert namen["pflege"] == {"fr": "Données et entretien", "es": "Datos y mantenimiento"}[lang], namen
    finally:
        pg.browser_.close()
