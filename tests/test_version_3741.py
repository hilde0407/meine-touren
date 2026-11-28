"""3.74.1 – Versionsnotizen."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3741_notizen():
    assert (ROOT / "docs" / "versionen" / "3.74.1.md").read_text(encoding="utf-8").startswith("# 3.74.1")
    assert "3.74.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
