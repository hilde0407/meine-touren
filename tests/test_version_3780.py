"""3.78.0 – Versionsstellen und Versionsnotizen (Tournamen angleichen: „(gekürzt)“ für Teiltouren)."""
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def test_version_3780():
    assert (ROOT / "docs" / "versionen" / "3.78.0.md").read_text(encoding="utf-8").startswith("# 3.78.0")
    assert "3.78.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
