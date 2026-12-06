"""3.99.1 – GET /api/tours/{id}/guides: Treffer der Wanderführer für die ruhige Zeile der Tourseite (höchstens zwei, nur gelaufene Touren, ohne Buchtouren sofort leer)."""
import json
import math
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import config, db, routes

ROOT = Path(__file__).resolve().parent.parent


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _loop(lat0=48.0, lng0=11.0, r=0.01, n=120):
    return [(lat0 + r * math.sin(2 * math.pi * i / (n - 1)), lng0 + r * (1 - math.cos(2 * math.pi * i / (n - 1))), 500.0, i * 40000) for i in range(n)]


def _tour(tid, **kw):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES(?,?,?,?,?,?,?,?,?,'t','komoot')", (tid, "Meine Runde", "hike", 1750000000, 1750003600, 6000, 3600, 200, 200))
    routes.store(tid, _loop(**kw))


def _buch(book, title, **kw):
    db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, title, json.dumps([[a, b, c] for a, b, c, _ in _loop(**kw)]), 6.0, 200))


def test_ohne_buchtouren_leer():
    _tour("t1")
    r = _client().get("/api/tours/t1/guides")
    assert r.status_code == 200 and r.json() == {"guides": []}


def test_treffer_und_kein_treffer():
    _tour("t1"); _tour("t2", lat0=49.5, lng0=9.0)
    _buch("Rother Testland", "Gipfelrunde")
    c = _client()
    g = c.get("/api/tours/t1/guides").json()["guides"]
    assert len(g) == 1 and g[0]["book"] == "Rother Testland" and g[0]["title"] == "Gipfelrunde"
    assert g[0]["id"] == db.one("SELECT id FROM guide_tours")["id"] and g[0]["d"] == 0          # 3.102.0: Kennung der Buchtour und „hat Beschreibung/Bilder“ für den Link der Tourseite
    assert c.get("/api/tours/t2/guides").json() == {"guides": []}


def test_hoechstens_zwei_und_vergebener_name_zaehlt():
    _tour("t1")
    db.execute("UPDATE tours SET name='Gipfelrunde' WHERE id='t1'")        # Titel ist schon der Tourname: trotzdem zeigen
    for i, b in enumerate(("A-Buch", "B-Buch", "C-Buch")):
        _buch(b, "Gipfelrunde")
    g = _client().get("/api/tours/t1/guides").json()["guides"]
    assert len(g) == 2 and all(x["title"] == "Gipfelrunde" for x in g)


def test_unbekannte_und_geplante_tour_ohne_zeile():
    _buch("Buch", "Gipfelrunde")
    db.execute("INSERT INTO plans(name,sport,pts,km,ts) VALUES('Plan','hike',?,6.0,1750000000)", (json.dumps([[a, b, c] for a, b, c, _ in _loop()]),))
    pid = db.one("SELECT id FROM plans")["id"]
    c = _client()
    assert c.get("/api/tours/gibt-es-nicht/guides").status_code == 404
    assert c.get(f"/api/tours/{pid}/guides").status_code == 404        # ein Plan ist keine gelaufene Tour


def test_tour_ohne_strecke_leer():
    _buch("Buch", "Gipfelrunde")
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES('n0','Ohne','hike',1,2,3000,3600,1,1,'t','komoot')")
    assert _client().get("/api/tours/n0/guides").json() == {"guides": []}


def test_version_3991():
    assert config.VERSION.startswith("3.105.1 · Meine Touren")
    assert 'SL_APPV = "3.105.1"' in (ROOT / "app/static/js/54-ansichten.js").read_text(encoding="utf-8")
    assert '"mt-v237"' in (ROOT / "app/static/sw.js").read_text(encoding="utf-8")
