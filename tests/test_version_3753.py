"""3.75.3 – Versionsstellen und Versionsnotizen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3753():
    from app import config
    assert config.VERSION.startswith("3.75.3 · Meine Touren")
    assert 'SL_APPV = "3.75.3"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v171"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.75.3.md").read_text(encoding="utf-8").startswith("# 3.75.3")
    assert "3.75.3" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.75.3" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
