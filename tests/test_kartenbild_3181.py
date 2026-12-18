"""3.118.1 Kartenbild: die Gelände-Auswahl „Darstellung“ in Ski und Tagesübersicht heißt „Kartenbild“ (Kennung karte bleibt), in allen vier Sprachen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def _t(n):
    return (JS / n).read_text(encoding="utf-8")


def test_gelaendewahl_heisst_kartenbild_kennung_bleibt():
    ski, wa = _t("77-ski-ansicht.js"), _t("81-wander-ansicht.js")
    assert '<option value="schnee">Schnee</option><option value="karte">Kartenbild</option>' in ski
    assert '["karte", "Kartenbild"]' in wa and '["sommer", "Sommer"]' in wa and '["schnee", "Winter"]' in wa
    assert '<option value="karte">Karte</option>' not in ski and '["karte", "Karte"]' not in wa
    assert '["karte", "sat"].includes(gsLs("skilook"))' in ski                 # gespeicherter Wert unverändert (ab 3.122.0 auch sat)


def test_karte_bleibt_fuer_kartenart_und_seite():
    assert '<option value="map">Karte</option><option value="sat">Satellit</option>' in _t("72-gleitschirm-ansicht.js")
    assert 'sec("map", "map", "Karte"' in _t("77-ski-ansicht.js")


def test_kartenbild_in_vier_sprachen():
    z = [x for x in _t("00-i18n-neu.js").splitlines() if x.startswith("Kartenbild || ")]
    assert z == ["Kartenbild || Map image || Image de carte || Imagen de mapa"]


def test_leitfaden_regel_66():
    t = (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    assert "66. **Kartenbild (ab 3.118.1" in t and "„Map image“" in t
