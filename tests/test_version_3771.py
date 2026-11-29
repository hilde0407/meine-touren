"""3.77.1 – Versionsstellen und Versionsnotizen (Wiederholungs-Badge nennt ausgeblendete Touren)."""
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def test_version_3771():
    assert (ROOT / "docs" / "versionen" / "3.77.1.md").read_text(encoding="utf-8").startswith("# 3.77.1")
    assert "3.77.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
