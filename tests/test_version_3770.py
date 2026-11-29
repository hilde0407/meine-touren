"""3.77.0 – Versionsnotizen (Tourenliste: Wiederholungen gebündelt); die Versionsstellen prüft jeweils die neueste Versionsdatei."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_version_3770():
    assert (ROOT / "docs" / "versionen" / "3.77.0.md").read_text(encoding="utf-8").startswith("# 3.77.0")
    assert "3.77.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
