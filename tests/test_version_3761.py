"""3.76.1 – Versionsstellen und Versionsnotizen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3761():
    from app import config
    assert config.VERSION.startswith("3.76.1 · Meine Touren")
    assert 'SL_APPV = "3.76.1"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v173"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.76.1.md").read_text(encoding="utf-8").startswith("# 3.76.1")
    assert "3.76.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    hb = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Version 3.76.1" in hb and "Auswahlblatt" in hb
    assert "Auswahlblatt" in (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
