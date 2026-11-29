"""3.76.6 – Versionsnotizen (die aktuellen Versionsstellen prüft test_version_3770) (Tournamen angleichen: alle passenden Touren)."""
from pathlib import Path

from tests.test_core import fresh  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent


def test_version_3766():
    assert (ROOT / "docs" / "versionen" / "3.76.6.md").read_text(encoding="utf-8").startswith("# 3.76.6")
    assert "3.76.6" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
