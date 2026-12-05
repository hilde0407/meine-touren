"""3.81.1 – /api/update-check liefert nie einen Serverfehler (GitHub-Fehler, Zeitüberschreitung, Anfragelimit, unerwartete Ausnahme) und Versionsstellen."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from app import config, health, updater  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


class _Antwort:
    def __init__(self, code, js=None):
        self.status_code, self._js = code, js or {}

    def json(self):
        return self._js


def _github(monkeypatch, verhalten):
    health._upd.update(ts=0, data=None)
    monkeypatch.setattr(health.requests, "get", verhalten)


def test_version_3811():
    assert config.VERSION.startswith("3.104.0 · Meine Touren")
    assert 'SL_APPV = "3.104.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v235"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.81.1.md").read_text(encoding="utf-8").startswith("# 3.81.1")
    assert "Version 3.81.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.81.1" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    assert "Neue Version prüfen" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")


def _raise(exc):
    def f(*a, **k):
        raise exc
    return f


@pytest.mark.parametrize("fehler,text", [
    (_raise(TimeoutError("Zeit abgelaufen")), "TimeoutError"),
    (_raise(ConnectionError("keine Verbindung")), "ConnectionError"),
    (lambda *a, **k: _Antwort(403), "Anfragelimit"),
    (lambda *a, **k: _Antwort(500), "500"),
])
def test_github_fehler_ergeben_ok_false(monkeypatch, fresh, fehler, text):
    _github(monkeypatch, fehler)
    with _client() as c:
        r = c.get("/api/update-check?force=1")
        assert r.status_code == 200
        j = r.json()
        assert j["ok"] is False and text in j["error"] and j["current"] and j["newer"] is False
        assert j["can_install"] is False and j["mode"] in ("service", "local", "manual")


def test_github_fehler_wiederholbar(monkeypatch, fresh):
    _github(monkeypatch, _raise(ConnectionError("aus")))
    with _client() as c:
        assert c.get("/api/update-check").json()["ok"] is False
        # nach einem Fehler gilt der Zwischenspeicher 30 Minuten – „force“ (Knopf) fragt trotzdem neu
        monkeypatch.setattr(health.requests, "get", lambda *a, **k: _Antwort(200, {"tag_name": "v9.9.9", "html_url": "u", "body": "n", "published_at": "2026-01-01T00:00:00Z"}))
        j = c.get("/api/update-check?force=1").json()
        assert j["ok"] is True and j["latest"] == "9.9.9" and j["newer"] is True


def test_unerwartete_ausnahme_ist_kein_500(monkeypatch, fresh):
    monkeypatch.setattr(updater, "info", _raise(RuntimeError("kaputt")))
    with _client() as c:
        r = c.get("/api/update-check")
        assert r.status_code == 200
        j = r.json()
        assert j["ok"] is False and "RuntimeError" in j["error"] and j["current"] == config.VERSION.split(" ")[0]
        assert j["latest"] is None and j["newer"] is False and j["can_install"] is False


def test_ausnahme_in_modus_und_status(monkeypatch, fresh):
    monkeypatch.setattr(updater, "mode", _raise(OSError("Platte")))
    _github(monkeypatch, _raise(ConnectionError("aus")))
    with _client() as c:
        r = c.get("/api/update-check")
        assert r.status_code == 200 and r.json()["ok"] is False and "OSError" in r.json()["error"]
