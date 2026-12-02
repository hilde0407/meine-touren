"""3.91.0 „Diashow als Familien-Abend“ (Chromium, nachgebautes Cast-SDK): Schalter „Untertitel“ – nur mit Streamen, merkt sich die Einstellung, Adresse mit t=1 (signiert), Texte in vier Sprachen, 390 px, hell/dunkel."""
import re
from pathlib import Path

from tests.test_erinnerungen_ui import T, app, browser, close  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.test_cast_3810_ui import klick
from tests.test_cast_web_3830_ui import BASIS, log, seite, verbinden, warte

MIT = re.compile(r"^http://192\.168\.178\.230:8000/cast/(\d+)\.jpg\?u=&z=1920&e=\d+&t=1&s=[0-9a-f]{40}$")
OHNE = re.compile(r"^http://192\.168\.178\.230:8000/cast/(\d+)\.jpg\?u=&z=1920&e=\d+&s=[0-9a-f]{40}$")
ROOT = Path(__file__).resolve().parent.parent


def test_schalter_merken_und_adresse(pw, app):
    pg = seite(pw, app, fake="{ladeZeit: 50}")
    b = pg.locator("#bsub")
    assert b.is_visible() and b.get_attribute("aria-label") == "Untertitel" and b.get_attribute("title") == "Untertitel" and b.get_attribute("aria-pressed") == "false"
    assert b.evaluate("e => e.classList.contains('sbtn')") and pg.locator("#bsub svg path").count() == 1
    verbinden(pg)
    assert OHNE.match(warte(pg, "load", 1)[0][1])                                   # aus: Adresse wie bisher, ohne t
    klick(pg, "#bsub")
    assert b.get_attribute("aria-pressed") == "true" and pg.inner_text("#fsh") == "Untertitel an"
    l = warte(pg, "load", 2)
    assert MIT.match(l[-1][1]), l[-1][1]                                            # sofort neu gesendet, mit signiertem t=1
    pg.keyboard.press("ArrowRight")
    l = warte(pg, "load", 3)
    assert MIT.match(l[-1][1]) and pg.evaluate("() => localStorage.getItem('showSub')") == "1"
    posts = [x for x in pg.reqs if x.endswith("/api/cast/urls")]
    assert len(posts) >= 2
    # gemerkt: nach dem Neuladen an, erste Adresse nach dem Verbinden schon mit t=1
    pg.reload()
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent) && !!document.querySelector('.s.on')", timeout=T)
    assert pg.locator("#bsub").get_attribute("aria-pressed") == "true"
    n = len(log(pg, "load"))
    verbinden(pg)
    assert MIT.match(warte(pg, "load", n + 1)[-1][1])
    # ausschalten: wieder ohne t
    klick(pg, "#bsub")
    assert pg.locator("#bsub").get_attribute("aria-pressed") == "false" and pg.inner_text("#fsh") == "Untertitel aus"
    assert OHNE.match(warte(pg, "load", n + 2)[-1][1]) and pg.evaluate("() => localStorage.getItem('showSub')") == "0"
    assert not pg.errors
    close(pg)


def test_nur_mit_streamen_und_ohne_stoerung(pw, app):
    pg = seite(pw, app, init="Object.defineProperty(window, 'PresentationRequest', {value: undefined, configurable: true});")
    assert not pg.locator("#bsub").is_visible() and not pg.locator("#bcast").is_visible()
    close(pg)


def test_vier_sprachen(pw, app):
    for lang, ein, aus, titel in (("en", "Subtitles on", "Subtitles off", "Subtitles"), ("fr", "Sous-titres activés", "Sous-titres désactivés", "Sous-titres"), ("es", "Subtítulos activados", "Subtítulos desactivados", "Subtítulos")):
        pg = seite(pw, app, lang=lang)
        assert pg.locator("#bsub").get_attribute("aria-label") == titel and pg.locator("#bsub").get_attribute("title") == titel
        klick(pg, "#bsub")
        pg.wait_for_function("(t) => document.getElementById('fsh').textContent === t", arg=ein, timeout=T)
        klick(pg, "#bsub")
        pg.wait_for_function("(t) => document.getElementById('fsh').textContent === t", arg=aus, timeout=T)
        close(pg)
    i = (ROOT / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    for k in ("Untertitel", "Untertitel an", "Untertitel aus"):
        z = [l for l in i.splitlines() if l.startswith(k + " || ")]
        assert len(z) == 1 and len(z[0].split(" || ")) == 4, k


def test_handy_390_hell_dunkel(pw, app):
    pg = seite(pw, app, width=390, height=800)
    pg.mouse.move(100, 100)
    r = pg.evaluate("() => { const r = document.getElementById('bsub').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, r.top >= 0, r.bottom <= innerHeight, r.width, r.height]; }")
    assert r == [True, True, True, True, 48, 48]
    assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
    for scheme in ("dark", "light"):
        pg.emulate_media(color_scheme=scheme)
        farben = []
        for _ in range(2):
            farben.append(pg.evaluate("() => { const s = getComputedStyle(document.getElementById('bsub')); return [s.backgroundColor, s.color]; }"))
            klick(pg, "#bsub")
        assert farben[0] != farben[1]                                                # an und aus sind unterscheidbar
        assert "255, 255, 255" in farben[1][0] or "255, 255, 255" in farben[0][0]    # an: weißer Grund, schwarzes Symbol (wie der Cast-Knopf)
    close(pg)


def test_doku_391():
    assert 'id="bsub"' in (ROOT / "app" / "static" / "slideshow.html").read_text(encoding="utf-8")
    assert "untertitel:" in (ROOT / "app" / "static" / "js" / "00-sbtn.js").read_text(encoding="utf-8")
    h = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Untertitel auf dem Fernseher" in h and "ab 3.91.0" in h
    assert (ROOT / "docs" / "versionen" / "3.91.0.md").read_text(encoding="utf-8").startswith("# 3.91.0")
    assert "Version 3.91.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.91.0" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
