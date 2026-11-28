"""3.74.0 – Versionsstellen und Versionsnotizen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3730():
    notes = (ROOT / "docs" / "versionen" / "3.74.0.md").read_text(encoding="utf-8")
    assert notes.startswith("# 3.74.0") and "Komoot" in notes and "Ordner" in notes
    assert "3.74.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    hb = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Version 3.7" in hb and "Tournamen angleichen" in hb
    assert "3.74.0" in (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
