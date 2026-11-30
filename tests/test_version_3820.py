"""3.82.0 – Karte „Schneeschuh-Touren“ aus Prüfen & Aufräumen entfernt: Versionsstellen, Quelltexte ohne die Karte, Endpunkte weg."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def test_version_3820():
    from app import config
    assert config.VERSION.startswith("3.82.0 · Meine Touren")
    assert 'SL_APPV = "3.82.0"' in (JS / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v191"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.82.0.md").read_text(encoding="utf-8").startswith("# 3.82.0")
    assert "Version 3.82.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.82.0" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")


def test_karte_schneeschuh_touren_ist_entfernt():
    for f in JS.glob("*.js"):
        t = f.read_text(encoding="utf-8")
        assert "snall" not in t and "snback" not in t and 'id="schnee"' not in t and "/api/schneeschuh" not in t, f.name
    assert "Schneeschuh-Touren als Schneeschuh führen" not in (JS / "00-i18n-neu.js").read_text(encoding="utf-8")
    py = (ROOT / "app" / "sport_umzug.py").read_text(encoding="utf-8")
    assert '"/api/schneeschuh' not in py and "snow_convert" not in py.split('"""', 2)[2]
    assert "/api/sport-umzug/laufen" in py and "def set_sport" in py and "FLAG_SNOW" in py       # bleibt: Läufe von der Uhr, Sportart setzen, Schutz-Merker
    hb = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "„Schneeschuh-Touren als Schneeschuh führen“" not in hb and "Statistik-Gruppe" in hb
