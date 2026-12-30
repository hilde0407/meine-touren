"""3.133.1 – GPX-Download einer Tour mit Nicht-Latein-Namen (vorher HTTP 500: Kopfzeilen erlauben nur Latin-1)."""
from urllib.parse import unquote

import pytest

from tests.test_core import fresh  # noqa: F401
from tests.test_wanderfuehrer_region_3119 import _client
from app import db, extras, routes


@pytest.mark.parametrize("name", ["Wanderung bei Μυστράς", "Прогулка 東京", "Jöchl – Runde „Süd“"])
def test_gpx_mit_fremden_zeichen(fresh, monkeypatch, name):
    db.execute("INSERT INTO tours(id, name, start_ts, source) VALUES('g1', ?, 1665216000, 'local')", (name,))
    monkeypatch.setattr(routes, "load_or_restore", lambda tid: [[37.07, 22.37, 300, 0], [37.08, 22.38, 320, 60000]])
    with _client() as c:
        r = c.get("/api/tours/g1/gpx")
    assert r.status_code == 200 and name.split()[0] in r.text
    cd = r.headers["content-disposition"]
    assert cd.startswith('attachment; filename="') and cd.isascii()
    assert unquote(cd.split("filename*=UTF-8''")[1]).startswith(name.split()[0])


def test_umbenennen_ohne_komoot_tour_meldet_keinen_fehlschlag(fresh):
    """3.133.1 – Tour ohne Komoot-Herkunft: kein Grund, keine Meldung „bei Komoot nicht geklappt“."""
    db.execute("INSERT INTO tours(id, name, start_ts, source) VALUES('g2', 'Alt', 1665216000, 'local')")
    with _client() as c:
        r = c.post("/api/tours/g2/rename", json={"name": "Neu", "komoot": True}).json()
    assert r["ok"] and not r["komoot"] and r["warning"] == ""
    st = __import__("pathlib").Path(__file__).resolve().parent.parent / "app" / "static" / "js"
    assert "!x.komoot && x.warning" in (st / "09-pruefen.js").read_text(encoding="utf-8")
    assert "!r.komoot && r.warning" in (st / "03-tour.js").read_text(encoding="utf-8")
