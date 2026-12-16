"""3.105.2 – Der allgemeine „3D-Flug“ heißt „3D-Strecke“ (Browser, Chromium; 390 px hell/dunkel, Deutsch, Englisch, Französisch, Spanisch; dazu 1280 px für die Knopfgrößen).
Geprüft: Knopf, Menüpunkt „Ansehen“ und Seite der 3D-Strecke tragen den neuen Namen (Text, Titel-Attribute, aria-label) und kein Wort „Flug“ (en flight, fr vol, es vuelo);
auf einer Gleitschirm-Tour ist die Karte „Flug“ der Haupteintrag und „3D-Strecke“ der kleine Zweitknopf (ghost sm); auf einer Wander-Tour gibt es keinen Flug-Eintrag.
Die Daten und Hilfen (Seed, Kachelnachbau, _page) kommen aus tests/test_gleitschirm_3105_ui.py."""
import re

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet, browser_zu
from tests.test_gleitschirm_3105_ui import NO_WEBGL, _page, app, pw  # noqa: F401  (Fixtures)

SPRACHEN = {
    #        3D-Strecke      Karte „Flug“   verbotenes Wort in der Allgemeinansicht        „über 2 Touren“
    "de": ("3D-Strecke", "Flug", re.compile(r"flug|flieg|flog", re.I), "3D-Strecke über 2 Touren"),
    "en": ("3D route", "Flight", re.compile(r"flight|\bfly|flying", re.I), "3D route over 2 tours"),
    "fr": ("Parcours 3D", "Vol", re.compile(r"\bvol\b|voler|survol", re.I), "Parcours 3D de 2 parcours"),
    "es": ("Ruta 3D", "Vuelo", re.compile(r"vuelo|volar|sobrevol", re.I), "Ruta 3D de 2 rutas"),
}
KOMBI = [(lang, scheme) for lang in SPRACHEN for scheme in ("light", "dark")]

# alle sichtbaren Texte und Attribute (title, aria-label) unterhalb eines Elements
TEXTE = """(sel) => { const r = document.querySelector(sel); const t = [r.textContent];
  for (const e of [r, ...r.querySelectorAll('*')]) for (const a of ['title', 'aria-label', 'placeholder']) if (e.getAttribute(a)) t.push(e.getAttribute(a));
  return t.join(' | '); }"""


def _tour_bereit(pg):
    pg.wait_for_selector("#e3d", state="attached", timeout=T)
    quiet(pg, 800)


@pytest.mark.parametrize("lang,scheme", KOMBI)
def test_wander_tour_knopf_menue_ohne_flug(pw, app, lang, scheme):  # noqa: F811
    name, _, verboten, _ = SPRACHEN[lang]
    pg = _page(pw, app, "h1", "", width=390, scheme=scheme, lang=lang)
    try:
        _tour_bereit(pg)
        expect(pg.locator("#e3d")).to_have_attribute("href", "#/flight/h1")        # alte Links und Route bleiben
        assert name in pg.locator("#e3d").text_content()
        assert not verboten.search(pg.evaluate(TEXTE, "#e3d")), pg.evaluate(TEXTE, "#e3d")
        # am Handy steht die Funktion im Menü „Ansehen“ (der Einzelknopf ist dort ausgeblendet)
        pg.click('.tk[data-g="view"]')
        eintrag = pg.locator('.tactl button[data-e="e3d"]')
        expect(eintrag).to_have_count(1)
        assert name in eintrag.locator("b").text_content()
        assert not verboten.search(eintrag.text_content()), eintrag.text_content()
        assert not verboten.search(pg.locator(".tactl").text_content()), pg.locator(".tactl").text_content()
        # keine Flug-Karte und kein Flug-Eintrag auf einer Wander-Tour
        assert pg.locator("#gsein").count() == 0 and pg.locator("#gsego").count() == 0
        assert pg.locator('a[href$="/flug"]').count() == 0
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        assert pg.errors == []
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("lang,scheme", KOMBI)
def test_seite_der_3d_strecke_ohne_flug(pw, app, lang, scheme):  # noqa: F811
    name, _, verboten, ueber = SPRACHEN[lang]
    pg = _page(pw, app, "h1", "", width=390, scheme=scheme, lang=lang, init=NO_WEBGL)      # ohne WebGL: Bedienfeld steht, Meldung statt Karte, deterministisch
    try:
        pg.goto(app["url"] + "/#/flight/h1")
        pg.wait_for_selector("#fl", timeout=T)
        expect(pg.locator("#fl")).to_have_attribute("aria-label", name)
        quiet(pg, 800)
        text = pg.evaluate(TEXTE, "#fl")
        assert not verboten.search(text), verboten.search(text).group(0) + " in: " + text
        for sel in ("#fin", "#fst", "#fz", "#frec"):                                          # Bedienung, Darstellung, Kamerahöhe, Video
            assert not verboten.search(pg.evaluate(TEXTE, sel)), (sel, pg.evaluate(TEXTE, sel))
        assert name.lower() in pg.locator("#fin").get_attribute("aria-label").lower() and name.lower() in pg.locator("#fst").get_attribute("aria-label").lower()
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        # mehrere Touren: Titelzeile
        pg.goto(app["url"] + "/#/flight/set:h1,f1")
        pg.wait_for_function("() => document.querySelector('.ft') && /2/.test(document.querySelector('.ft').textContent)", timeout=T)
        assert pg.locator(".ft").text_content().strip() == ueber, pg.locator(".ft").text_content()
        assert pg.errors == []
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("lang,scheme", KOMBI)
def test_gleitschirm_tour_flug_primaer_3d_strecke_sekundaer_390(pw, app, lang, scheme):  # noqa: F811
    name, flug, _, _ = SPRACHEN[lang]
    pg = _page(pw, app, "f1", "", width=390, scheme=scheme, lang=lang)
    try:
        pg.wait_for_selector("#gsein", timeout=T)
        _tour_bereit(pg)
        expect(pg.locator("#gseh")).to_have_text(flug)                                         # Karte „Flug“ = Haupteintrag
        assert "ghost" not in pg.locator("#gsego").get_attribute("class")
        expect(pg.locator("#gsego")).to_have_attribute("href", "#/tour/f1/flug")
        pg.click('.tk[data-g="view"]')                                                          # 3D-Strecke bleibt erreichbar (Menü „Ansehen“, kein neuer Eintrag)
        expect(pg.locator('.tactl button[data-e="e3d"] b')).to_have_text(name)
        assert pg.locator('.tactl button[data-e="e3d"]').count() == 1 and pg.locator('.tactl [data-e="gsego"]').count() == 1       # 3.115.0: „Flug“ ist ein eigener Eintrag, die 3D-Strecke bleibt einer
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
        assert pg.errors == []
    finally:
        browser_zu(pg)


@pytest.mark.parametrize("lang", list(SPRACHEN))
def test_gleitschirm_tour_zweitweg_1280(pw, app, lang):  # noqa: F811
    name, flug, _, _ = SPRACHEN[lang]
    pg = _page(pw, app, "f1", "", width=1280, lang=lang)
    try:
        pg.wait_for_selector("#gsein", timeout=T)
        _tour_bereit(pg)
        klassen = pg.locator("#e3d").get_attribute("class").split()
        assert "ghost" in klassen and "sm" in klassen, klassen                                  # Zweitknopf: ghost sm
        assert name in pg.locator("#e3d").text_content()
        expect(pg.locator("#gseh")).to_have_text(flug)
        # Haupteintrag: die Karte „Flug“ mit großem Knopf; die 3D-Strecke ist der kleine Zweitweg (seit 3.106.0 sichtbar in der Karte; der ghost-sm-Knopf der Leiste steht hinter dem Menü „Ansehen“, wie bei allen Touren)
        assert pg.locator("#gsego").bounding_box()["height"] >= 44 and not pg.locator("#e3d").is_visible()
        pg.click('.tk[data-g="view"]')
        expect(pg.locator('.tactl button[data-e="e3d"] b')).to_have_text(name)
        assert pg.locator('.tactl button[data-e="e3d"]').count() == 1 and pg.locator('.tactl [data-e="gsego"] b').count() == 1     # 3.115.0: „Flug“ steht als eigener Eintrag im Menü „Ansehen“ (oberste Zeile)
        assert pg.locator('.tactl [data-e]').first.get_attribute('data-e') == 'gsego'
        assert pg.locator('a[href^="#/flight/"]').count() == 1 and pg.locator('#gs3dl').count() == 0      # 3.115.0: nur der Knopf der Aktionsleiste (hinter dem Menü); kein zweiter Knopf in der Karte „Flug“
        pg.click('.tactl button[data-e="e3d"]')
        pg.wait_for_selector("#fl", timeout=T)
        assert pg.url.endswith("#/flight/f1")
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_quelltext_ohne_altes_wort():
    """Die Knöpfe, Menüs und Bausteintitel im Quelltext tragen den neuen Namen; „3D-Flug“ steht nur noch in der Gleitschirm-Ansicht."""
    from pathlib import Path
    js = Path(__file__).resolve().parent.parent / "app" / "static" / "js"
    for datei in ("06-erweiterungen.js", "34-tourmenue.js", "41-startseite.js", "10-auswertung.js", "49-seitenlayout.js", "07-flug.js", "61-bausteine-reise.js"):
        src = (js / datei).read_text(encoding="utf-8")
        assert "3D-Flug" not in src, datei
        assert "Flughöhe" not in src and "Flug vereinfacht" not in src and "abfliegen" not in src, datei
    assert "3D-Strecke und Offline-Karte" in (js / "49-seitenlayout.js").read_text(encoding="utf-8")
    assert 'id: "flug"' in (js / "49-seitenlayout.js").read_text(encoding="utf-8") or '{id: "flug"' in (js / "49-seitenlayout.js").read_text(encoding="utf-8")   # gespeichert wird die ID
    assert "3D-Flug" in (js / "72-gleitschirm-ansicht.js").read_text(encoding="utf-8")
    neu = (js / "00-i18n-neu.js").read_text(encoding="utf-8")
    for zeile in ("3D-Strecke || 3D route || Parcours 3D || Ruta 3D", "3D-Strecke über alles || 3D route over everything || Parcours 3D de tout || Ruta 3D de todo",
                  "3D-Strecke und Offline-Karte || 3D route and offline map || Parcours 3D et carte hors ligne || Ruta 3D y mapa sin conexión"):
        assert zeile in neu, zeile
