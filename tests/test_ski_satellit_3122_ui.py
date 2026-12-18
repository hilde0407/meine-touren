"""3.122.0 Ski-Ansicht: Darstellung „Satellit“ als dritte Option (Schnee, Kartenbild, Satellit), wie in der Tagesübersicht (3.121.0).
Statisch: Option, Getter, Quelle, Sprachen, Leitfaden-Regel 72. Browser (Chromium, Attrappen-Kacheln, kein Netz): Wahl wird gespeichert, Stil sat, Quelle „© Esri, Maxar, Earthstar“,
Stufe/Texturgröße, Rückfall auf das Kartenbild mit ehrlicher Meldung (Umschalten und Start; gespeicherte Wahl bleibt), Quelle im Bildexport."""
import re
from pathlib import Path

import pytest

from tests.helpers_ui import quiet
from tests.test_ski_3108_ui import _bereit, _seite, _shot
from tests.test_ski_3110_ui import _zu  # noqa: F401
from tests.test_ski_3110_ui import app  # noqa: F401
from tests.test_gleitschirm_3105_ui import pw, webgl  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def _t(n):
    return (JS / n).read_text(encoding="utf-8")


def test_drei_looks_getter_speicherung_quelle():
    sk = _t("77-ski-ansicht.js")
    assert '<option value="schnee">Schnee</option><option value="karte">Kartenbild</option><option value="sat">Satellit</option>' in sk
    assert 'const skiLookWert = () => ["karte", "sat"].includes(gsLs("skilook")) ? gsLs("skilook") : "schnee"' in sk
    assert 'style: skiLookWert() === "sat" ? "sat" : "map"' in sk and 'gsLsSet("skilook", lk.value)' in sk
    assert "Das Satellitenbild ist nicht erreichbar. Es gilt das Kartenbild." in sk and "onStyleFail" in sk
    ex = _t("78-ski-export.js")
    assert "g.attribution()" in ex and "OpenStreetMap" in ex                      # Quelle des Bildes kommt aus dem Gelände (Esri bei Satellit)
    g = _t("71-gleitschirm-3d.js")
    assert 'attr: "© Esri, Maxar, Earthstar"' in g and 'bd && st === "sat" ? [16, 256, 19]' in g
    lf = (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    assert "72. **Satellit in der Tagesübersicht (ab 3.121.0" in lf and "Ski-Ansicht" in lf.split("72. **Satellit")[1].split("\n")[0]
    z = [x for x in _t("00-i18n-neu.js").splitlines() if x.startswith("Das Satellitenbild ist nicht erreichbar. Es gilt das Kartenbild. || ")]
    assert len(z) == 1 and len(z[0].split(" || ")) == 4


def _satwahl(pg):
    pg.select_option("#skilook", "sat")
    pg.wait_for_function("() => window.GS_STAGE.getStyle() === 'sat'", timeout=60000)
    quiet(pg, 1200)


def test_satellit_wahl_gespeichert_stil_quelle_aufloesung_export(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", attrappe="ski")
    try:
        _bereit(pg, "gelaende")
        assert pg.eval_on_selector_all("#skilook option", "o => o.map(e => e.value)") == ["schnee", "karte", "sat"]
        assert pg.evaluate("() => GS_STAGE.getStyle()") == "map" and "OpenStreetMap" in pg.text_content("#gsattr")
        assert pg.locator("#skilook").bounding_box()["height"] >= 40
        pg.tiles.clear()
        _satwahl(pg)
        assert pg.evaluate("() => GS_STAGE.getLook()") == "sat"
        assert pg.evaluate("() => localStorage.getItem('mt_gs_skilook')") == "sat"
        at = pg.text_content("#gsattr")
        assert "© Esri, Maxar, Earthstar" in at and "OpenStreetMap" not in at and "AWS Terrain Tiles" in at, at
        sat = [u for u in pg.tiles if "/tiles/sat/" in u]
        zs = [int(re.search(r"/tiles/sat/(\d+)/", u).group(1)) for u in sat]
        assert sat and max(zs) <= 19 and len(sat) <= 256 + 64, (max(zs), len(sat))
        zd, zt = pg.evaluate("() => [GS_STAGE.getMesh().inner.zd, GS_STAGE.getMesh().inner.ztex]")
        assert zd < zt <= 19 and zt == max(zs), (zd, zt, max(zs))
        assert pg.evaluate("() => GS_STAGE.texOk") is True
        _shot(pg, "ski-sat-1280-light.png", ziel="#gs3d")
        # Bildexport: Quelle Esri statt OpenStreetMap (Pistennamen nur bei geladenen Namen)
        fr = pg.evaluate("() => skiExportDaten('hoch').fussR")
        assert "Esri" in fr and "© OpenStreetMap" not in fr.replace("Pistennamen © OpenStreetMap-Mitwirkende (ODbL)", ""), fr
        c = pg.evaluate("() => { const c = skiExportBild('hoch', 1); return [c.width, c.height]; }")
        assert c[0] > 100 and c[1] > 100
        # zurück zum Kartenbild: Stil und Quelle folgen
        pg.select_option("#skilook", "karte")
        pg.wait_for_function("() => GS_STAGE.getStyle() === 'map'", timeout=60000)
        quiet(pg, 600)
        assert "OpenStreetMap" in pg.text_content("#gsattr") and pg.evaluate("() => GS_STAGE.getLook()") == "karte"
        assert "OpenStreetMap" in pg.evaluate("() => skiExportDaten('hoch').fussR")
        # Wahl bleibt beim erneuten Öffnen
        pg.select_option("#skilook", "sat")
        quiet(pg, 800)
        pg.reload()
        _bereit(pg, "gelaende")
        assert pg.evaluate("() => GS_STAGE.getStyle()") == "sat" and pg.locator("#skilook").input_value() == "sat"
        assert "Esri" in pg.text_content("#gsattr")
        # Marken und Spur bleiben bedienbar: eine Abfahrt wählen
        pg.click("#skiab-2")
        quiet(pg, 800)
        assert pg.evaluate("() => SKI.sel") >= 0
        _shot(pg, "ski-sat-abfahrt-1280-light.png", ziel="#gs3d")
        assert pg.errors == []
    finally:
        _zu(pg)


def test_satellit_nicht_erreichbar_faellt_auf_kartenbild_zurueck(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", attrappe="ski", sat=False)
    try:
        _bereit(pg, "gelaende")
        pg.select_option("#skilook", "sat")
        pg.wait_for_function("() => document.querySelector('#gsmsg') && /Satellitenbild/.test(document.querySelector('#gsmsg').textContent)", timeout=60000)
        quiet(pg, 600)
        assert "Es gilt das Kartenbild" in pg.text_content("#gsmsg")
        assert pg.locator("#skilook").input_value() == "karte" and pg.evaluate("() => GS_STAGE.getLook()") == "karte"
        assert pg.evaluate("() => GS_STAGE.getStyle()") == "map" and "OpenStreetMap" in pg.text_content("#gsattr")
        assert pg.evaluate("() => localStorage.getItem('mt_gs_skilook')") == "sat"       # gespeicherte Wahl bleibt
        assert pg.evaluate("() => GS_STAGE.isDead()") is False
        assert pg.errors == []
    finally:
        _zu(pg)


def test_start_mit_gespeichertem_satellit_ohne_bild_faellt_zurueck(pw, app, webgl):
    pg = _seite(pw, app, "s1", "/ski", attrappe="ski", sat=False, init="try { localStorage.setItem('mt_gs_skilook', 'sat'); } catch (e) {}")
    try:
        _bereit(pg, "gelaende")
        pg.wait_for_function("() => GS_STAGE.getStyle() === 'map'", timeout=60000)
        quiet(pg, 800)
        assert pg.locator("#skilook").input_value() == "karte"
        assert "Satellitenbild ist nicht erreichbar" in pg.text_content("#gsmsg")
        assert pg.errors == []
    finally:
        _zu(pg)
