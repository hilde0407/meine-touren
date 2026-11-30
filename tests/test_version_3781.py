"""3.78.1 – Versionsstellen und Versionsnotizen (Tests stabilisiert, Start-Navigation repariert)."""
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def test_version_3781():
    assert (ROOT / "docs" / "versionen" / "3.78.1.md").read_text(encoding="utf-8").startswith("# 3.78.1")
    assert "3.78.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.78.1" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
