"""3.75.0 – Versionsstellen (Version, Cache, Ansichtsformat) und Versionsnotizen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3750():
    notes = (ROOT / "docs" / "versionen" / "3.75.0.md").read_text(encoding="utf-8")
    assert notes.startswith("# 3.75.0") and "wanderfuehrer" in notes and "Statistik" in notes
    assert "3.75.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    hb = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Version 3.7" in hb and "eigene Seite" in hb
    assert "3.75.0" in (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
