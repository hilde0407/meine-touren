"""3.137.1: „Komoot-Test“ prüft nur Komoot-Touren (nur lokale kennt Komoot nicht) und überspringt dort gelöschte (404)."""
import pytest
from fastapi import HTTPException

from app import main


class _K:
    def __init__(self):
        self.gefragt = []

    def coordinates(self, tid):
        self.gefragt.append(tid)
        if tid == "weg":
            raise RuntimeError("Streckenpunkte laden: HTTP 404")
        return [(1, 2, 3, 0)] * 5


def test_nur_komoot_touren(monkeypatch):
    k, sql = _K(), []
    monkeypatch.setattr(main.db, "query", lambda q, *a: sql.append(q) or [{"id": "weg"}, {"id": "da"}])
    monkeypatch.setattr(main.sync, "_komoot", lambda: k)
    assert main.api_diag_coords() == {"tour": "da", "punkte": 5}
    assert "!='local'" in sql[0] and k.gefragt == ["weg", "da"]


def test_andere_fehler_werden_gemeldet(monkeypatch):
    class K:
        def coordinates(self, tid):
            raise RuntimeError("Streckenpunkte laden: HTTP 500")
    monkeypatch.setattr(main.db, "query", lambda q, *a: [{"id": "a"}, {"id": "b"}])
    monkeypatch.setattr(main.sync, "_komoot", lambda: K())
    with pytest.raises(HTTPException) as e:
        main.api_diag_coords()
    assert "HTTP 500" in e.value.detail
