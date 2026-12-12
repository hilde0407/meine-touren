"""3.81.3 – Versionsstellen (Geräteauswahl der Diashow-Übertragung öffnet sich wieder)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3813():
    from app import config
    assert config.VERSION.startswith("3.106.0 · Meine Touren")
    assert 'SL_APPV = "3.106.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v245"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.81.3.md").read_text(encoding="utf-8").startswith("# 3.81.3")
    assert "Version 3.81.3" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.81.3" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
