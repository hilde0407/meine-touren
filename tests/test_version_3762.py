"""3.76.2 – Versionsnotizen (die aktuellen Versionsstellen prüft test_version_3763)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3762():
    assert (ROOT / "docs" / "versionen" / "3.76.2.md").read_text(encoding="utf-8").startswith("# 3.76.2")
    assert "3.76.2" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
