"""3.76.6 – Versionsstellen und Versionsnotizen (Tournamen angleichen: alle passenden Touren)."""
from pathlib import Path

from tests.test_core import fresh  # noqa: F401
from app import config

ROOT = Path(__file__).resolve().parent.parent


def test_version_3766():
    assert config.VERSION.startswith("3.76.6 · Meine Touren")
    assert 'SL_APPV = "3.76.6"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v178"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.76.6.md").read_text(encoding="utf-8").startswith("# 3.76.6")
    assert "3.76.6" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.76.6" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
