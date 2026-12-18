"""3.121.0 Tagesübersicht (Touren): Darstellung „Satellit“ als vierte Option (Sommer, Winter, Kartenbild, Satellit).
Statisch: Reihenfolge, Quelle, Sprachen, Leitfaden-Regel 72, Server-Stufe. Browser (Chromium, Attrappen-Kacheln, kein Netz):
Wahl wird gespeichert, Stil sat, Quelle „© Esri, Maxar, Earthstar“, Stufe/Texturgröße, Rückfall auf das Kartenbild mit ehrlicher Meldung (Umschalten und Start)."""
import re
from pathlib import Path

import pytest

from tests.helpers_ui import quiet
from tests.test_ski_3108_ui import _shot
from tests.test_gleitschirm_3105_ui import pw, webgl  # noqa: F401
from tests.test_wander_3112_ui import _bereit, _seite_w, _zu, app  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def _t(n):
    return (JS / n).read_text(encoding="utf-8")


def test_vier_looks_in_reihenfolge_und_speicherung_wie_die_anderen():
    wa = _t("81-wander-ansicht.js")
    m = re.search(r"const WA_LOOKS = \[(.*?)\];", wa, re.S).group(1)
    assert re.findall(r'\["(\w+)", "([^"]+)"\]', m) == [("sommer", "Sommer"), ("schnee", "Winter"), ("karte", "Kartenbild"), ("sat", "Satellit")]
    assert 'gsLsSet("wanderlook", lk.value)' in wa and 'WA_LOOKS.some(l => l[0] === g)' in wa
    assert "esc(" not in m and "innerHTML = " in wa                        # Optionen kommen nur aus der festen Liste
    assert "onclick=" not in wa.split("function waBedienung")[0].split("const waLookHtml")[1][:400]


def test_quelle_esri_und_stufen_im_gelaende():
    g = _t("71-gleitschirm-3d.js")
    assert 'attr: "© Esri, Maxar, Earthstar"' in g and 'attr: "© OpenStreetMap"' in g
    assert 'const texPar = st => (bd && st === "sat" ? [16, 256, 19] : [16, 144, 18])' in g       # Flug unverändert
    assert 'l !== "sat"' in g


def test_server_stufe_19_und_vier_sprachen_regel_72():
    ex = (ROOT / "app" / "extras.py").read_text(encoding="utf-8")
    assert '"sat": 19' in ex
    neu = _t("00-i18n-neu.js")
    z = [x for x in neu.splitlines() if x.startswith("Das Satellitenbild ist nicht erreichbar. Es gilt das Kartenbild. || ")]
    assert len(z) == 1 and len(z[0].split(" || ")) == 4
    for n, w in (("00-i18n-data.js", "Satellit|Satélite"), ("00-i18n.js", "Satellit|Satellite")):
        assert w in _t(n)
    lf = (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    assert "72. **Satellit in der Tagesübersicht (ab 3.121.0" in lf


def _satwahl(pg):
    pg.select_option("#walook", "sat")
    pg.wait_for_function("() => window.GS_STAGE.getStyle() === 'sat'", timeout=60000)
    quiet(pg, 1200)


def test_satellit_wahl_gespeichert_stil_quelle_aufloesung(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", attrappe=True)
    try:
        _bereit(pg, "gelaende")
        assert pg.evaluate("() => GS_STAGE.getStyle()") == "map" and "OpenStreetMap" in pg.text_content("#gsattr")
        assert pg.eval_on_selector_all("#walook option", "o => o.map(e => e.value)") == ["sommer", "schnee", "karte", "sat"]
        assert pg.locator("#walook").bounding_box()["height"] >= 44
        pg.tiles.clear()
        _satwahl(pg)
        assert pg.evaluate("() => GS_STAGE.getLook()") == "sat" and pg.evaluate("() => WA.look") == "sat"
        assert pg.evaluate("() => localStorage.getItem('mt_gs_wanderlook')") == "sat"
        at = pg.text_content("#gsattr")
        assert "© Esri, Maxar, Earthstar" in at and "OpenStreetMap" not in at, at
        sat = [u for u in pg.tiles if "/tiles/sat/" in u]
        zs = [int(re.search(r"/tiles/sat/(\d+)/", u).group(1)) for u in sat]
        assert sat and 12 <= max(zs) <= 19 and len(sat) <= 256 + 64, (max(zs), len(sat))   # große Tour: Stufe durch 16 Kacheln je Seite begrenzt
        zt = pg.evaluate("() => GS_STAGE.getMesh().inner.ztex")
        zd = pg.evaluate("() => GS_STAGE.getMesh().inner.zd")
        assert zd < zt <= 19 and zt == max(zs), (zd, zt, max(zs))
        assert pg.evaluate("() => GS_STAGE.texOk") is True
        _shot(pg, "wa-sat-1280-light.png", ziel="#gs3d")
        assert pg.errors == []
        # zurück zum Kartenbild: Stil und Quelle folgen, Sommer: Karte
        pg.select_option("#walook", "karte")
        pg.wait_for_function("() => GS_STAGE.getStyle() === 'map'", timeout=60000)
        quiet(pg, 600)
        assert "OpenStreetMap" in pg.text_content("#gsattr") and pg.evaluate("() => GS_STAGE.getLook()") == "karte"
        # Wahl bleibt beim erneuten Öffnen
        pg.select_option("#walook", "sat")
        quiet(pg, 800)
        pg.reload()
        _bereit(pg, "gelaende")
        assert pg.evaluate("() => GS_STAGE.getStyle()") == "sat" and pg.locator("#walook").input_value() == "sat"
        assert "Esri" in pg.text_content("#gsattr")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_satellit_nicht_erreichbar_faellt_auf_kartenbild_zurueck(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", attrappe=True, sat=False)
    try:
        _bereit(pg, "gelaende")
        pg.select_option("#walook", "sat")
        pg.wait_for_function("() => document.querySelector('#gsmsg') && /Satellitenbild/.test(document.querySelector('#gsmsg').textContent)", timeout=60000)
        quiet(pg, 600)
        assert "Es gilt das Kartenbild" in pg.text_content("#gsmsg")
        assert pg.locator("#walook").input_value() == "karte" and pg.evaluate("() => GS_STAGE.getLook()") == "karte"
        assert pg.evaluate("() => GS_STAGE.getStyle()") == "map" and "OpenStreetMap" in pg.text_content("#gsattr")
        assert pg.evaluate("() => GS_STAGE.isDead()") is False
        assert pg.errors == []
    finally:
        _zu(pg)


def test_start_mit_gespeichertem_satellit_ohne_bild_faellt_zurueck(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", attrappe=True, sat=False, init="try { localStorage.setItem('mt_gs_wanderlook', 'sat'); } catch (e) {}")
    try:
        _bereit(pg, "gelaende")
        pg.wait_for_function("() => GS_STAGE.getStyle() === 'map'", timeout=60000)
        quiet(pg, 800)
        assert pg.locator("#walook").input_value() == "karte"
        assert "Satellitenbild ist nicht erreichbar" in pg.text_content("#gsmsg")
        assert pg.errors == []
    finally:
        _zu(pg)
