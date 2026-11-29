"""3.76.1 – Versionsnotizen (die aktuellen Versionsstellen prüft test_version_3762)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3761():
    assert (ROOT / "docs" / "versionen" / "3.76.1.md").read_text(encoding="utf-8").startswith("# 3.76.1")
    assert "3.76.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    hb = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Auswahlblatt" in hb
    assert "Auswahlblatt" in (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
