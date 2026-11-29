"""3.76.6 – Tournamen angleichen: ALLE passenden eigenen Touren einer Buchtour werden vorgeschlagen (mit Abdeckung und Anzahl); die schnelle Erst-Treffer-Antwort der Seite bleibt."""
import json
import time
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client
from app import db, routes

ROOT = Path(__file__).resolve().parent.parent


def _line(lat, lon, n=60):
    return [[round(lat + j * 0.0005, 5), round(lon + j * 0.0004, 5)] for j in range(n)]


def _tour(tid, name, ts, lat, lon, n=60):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status,source) VALUES(?,?,?,?,?,?,?,?,?)", (tid, name, "hike", ts, ts + 3600, 3000, 3600, "x", "local"))
    routes.store(tid, [(lat + j * 0.0005, lon + j * 0.0004 + 0.0002, 500, j) for j in range(n)])


def _aufbau():
    for i in range(2):
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", ("Rother Test", f"Buchtour {'AB'[i]}", json.dumps(_line(47.5 + i * 0.05, 11.0)), 3.0, 100))
    now = int(time.time())
    for k in range(3):                                          # drei volle Läufe der Buchtour A
        _tour(f"a{k}", f"Lauf {k}", now - 86400 * (10 - k), 47.5, 11.0)
    _tour("teil", "Nur ein Stück", now - 86400 * 20, 47.5, 11.0, n=45)      # deckt 75 % der Buchtour A ab (über der Schwelle 70 %, unter 85 %)
    _tour("b1", "Lauf B", now - 86400, 47.55, 11.0)                          # Buchtour B
    _tour("weit", "Woanders", now - 86400 * 30, 50.0, 8.0)                  # passt zu keiner


def test_alle_passenden_touren_im_vorschlag_progress_bleibt_erst_treffer():
    from app import more
    _aufbau()
    with _client() as c:
        d = c.get("/api/guides/rename-suggestions").json()
        by = {x["tour"]: x for x in d["items"]}
        assert set(by) == {"a0", "a1", "a2", "teil", "b1"}                 # alle passenden, die weit entfernte nicht
        assert all(by[t]["title"] == "Buchtour A" and by[t]["anzahl"] == 4 for t in ("a0", "a1", "a2", "teil"))
        assert by["b1"]["title"] == "Buchtour B" and by["b1"]["anzahl"] == 1
        assert all(by[t]["abdeckung"] >= 95 for t in ("a0", "a1", "a2", "b1"))
        assert 70 <= by["teil"]["abdeckung"] < 85
        assert [x["tour"] for x in d["items"]][-1] == "teil"               # neueste zuerst: die älteste zuletzt
        # schnelle Antwort der Seite: je Buchtour nur der neueste Treffer
        g = {t["title"]: t for b in c.get("/api/guides/progress").json() for t in b["tours"]}
        assert g["Buchtour A"]["tour"] == "a2" and g["Buchtour B"]["tour"] == "b1"
    alle = more._guide_match_alle()
    assert [x[0] for x in alle[1][0]] == ["a2", "a1", "a0", "teil"]
    assert more._guide_match()[1][0][0] == "a2" and len(more._guide_match()[1][0]) == 2   # Erst-Treffer (Tour-ID, Zeitstempel)


def test_umbenennen_aller_treffer_und_gleicher_name_ohne_vorschlag():
    _aufbau()
    db.execute("UPDATE tours SET name='buchtour a' WHERE id='a0'")
    with _client() as c:
        ids = {x["tour"] for x in c.get("/api/guides/rename-suggestions").json()["items"]}
        assert "a0" not in ids and {"a1", "a2", "teil", "b1"} <= ids
        r = c.post("/api/guides/rename-tours", json={"items": [{"tour": t, "name": "Buchtour A"} for t in ("a1", "a2")]}).json()
        assert r["umbenannt"] == 2
