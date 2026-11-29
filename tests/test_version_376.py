"""3.76.0 – Versionsnotizen (die aktuellen Versionsstellen prüft test_version_3761)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3760():
    assert (ROOT / "docs" / "versionen" / "3.76.0.md").read_text(encoding="utf-8").startswith("# 3.76.0")
    assert "3.76.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Als Planung übernehmen" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
