"""3.76.4 – Versionsnotizen (die aktuellen Versionsstellen prüft test_version_3765)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3764():
    assert (ROOT / "docs" / "versionen" / "3.76.4.md").read_text(encoding="utf-8").startswith("# 3.76.4")
    assert "3.76.4" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
