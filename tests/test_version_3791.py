"""3.79.1 – Versionsstellen und Versionsnotizen (Bedienknöpfe der Diashow einheitlich und schlicht)."""
from pathlib import Path

from tests.test_core import fresh  # noqa: F401
from app import config

ROOT = Path(__file__).resolve().parent.parent


def test_version_3791():
    assert config.VERSION.startswith("3.79.1 · Meine Touren")
    assert 'SL_APPV = "3.79.1"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v185"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.79.1.md").read_text(encoding="utf-8").startswith("# 3.79.1")
    assert "3.79.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.79.1" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "3.79.1" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
