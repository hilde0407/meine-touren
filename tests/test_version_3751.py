"""3.75.1 – Versionsstellen und Versionsnotizen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3751():
    assert (ROOT / "docs" / "versionen" / "3.75.1.md").read_text(encoding="utf-8").startswith("# 3.75.1")
    assert "3.75.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.7" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
