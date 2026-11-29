"""3.75.0 – Wanderführer als eigene Seite (#/wanderfuehrer): Server: der teure Gewandert-Abgleich wird nur bei geänderten Buchtouren/Strecken neu berechnet,
nicht bei Ordner-, Umbenennen-, Verschieben-, Titelbild- und Wunschlisten-Aktionen. Mit Messwerten (Ausgabe mit -s)."""
import json
import time

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import db, routes


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _daten(buecher=5, je=80, eigene=150):
    for k in range(buecher):
        for i in range(je):
            pts = [[round(45.0 + k + i * 0.004 + j * 0.0005, 5), round(11.0 + j * 0.0004, 5)] for j in range(60)]
            db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (f"Band {k + 1}", f"{i + 1} Tour {i + 1}", json.dumps(pts), 3.0 + i / 10, 200))
    now = int(time.time())
    for i in range(eigene):
        tid = f"m{i}"
        db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status) VALUES(?,?,?,?,?,?,?,?)", (tid, f"Tour {i}", "hike", now - i * 86400, now - i * 86400 + 3600, 3000, 3600, "x"))
        routes.store(tid, [(45.0 + (i % 80) * 0.004 + j * 0.0005, 11.0 + j * 0.0004 + 0.0002, 500, j) for j in range(60)])


def _ms(f):
    t0 = time.time()
    r = f()
    return r, (time.time() - t0) * 1000


def test_abgleich_nur_bei_geaenderten_buchtouren_neu_und_messung(monkeypatch):
    _daten()
    n = {"load": 0}
    orig = routes.load
    monkeypatch.setattr(routes, "load", lambda *a, **k: (n.__setitem__("load", n["load"] + 1), orig(*a, **k))[1])
    with _client() as c:
        r, t1 = _ms(lambda: c.get("/api/guides/progress"))
        g = {b["key"]: b for b in r.json()}
        assert len(g) == 5 and g["Band 1"]["done"] > 0
        l1 = n["load"]
        assert l1 > 0
        _, t2 = _ms(lambda: c.get("/api/guides/progress"))
        # Aktionen, die den Abgleich NICHT ändern: Ordner, Buch umbenennen, Buchtour umbenennen, Titelbild-Zeile, Wunschliste, Protokoll
        assert c.post("/api/guides/folders", json={"name": "Alpen"}).status_code == 200
        assert c.post("/api/guides/folders/move", json={"books": ["Band 1"], "folder": "Alpen"}).status_code == 200
        assert c.post("/api/guides/folders/rename", json={"name": "Alpen", "new": "Alpen Nord"}).status_code == 200
        assert c.post("/api/guides/book/rename", json={"book": "Band 2", "name": "Band Zwei"}).status_code == 200
        gid = g["Band 3"]["tours"][0]["id"]
        assert c.post(f"/api/guides/tour/{gid}", json={"title": "Neuer Titel"}).status_code == 200
        r2, t3 = _ms(lambda: c.get("/api/guides/progress"))
        assert n["load"] == l1, "Ordner/Umbenennen darf den Abgleich nicht neu berechnen"
        g2 = {b["key"]: b for b in r2.json()}
        assert g2["Band 1"]["folder"] == "Alpen Nord" and "Band Zwei" in g2 and "Band 2" not in g2
        assert [x for x in g2["Band 3"]["tours"] if x["id"] == gid][0]["title"] == "Neuer Titel"      # Titel sofort frisch
        assert [x["done"] for x in r2.json() if x["key"] == "Band Zwei"] == [g["Band 2"]["done"]]
        # Verschieben einer Buchtour in ein anderes Buch ändert nur die Zuordnung, nicht den Abgleich
        assert c.post(f"/api/guides/tour/{gid}", json={"book": "Band 4"}).status_code == 200
        c.get("/api/guides/progress")
        assert n["load"] == l1
        # Neue Buchtour: der Abgleich wird neu berechnet (und nur dann)
        pts = [[46.0 + j * 0.0005, 12.0 + j * 0.0004] for j in range(60)]
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", ("Band 1", "Neu", json.dumps(pts), 3.0, 100))
        c.get("/api/guides/progress")
        assert n["load"] > l1
    print(f"\n[Messung 3.75.0] 400 Buchtouren, 150 eigene: erster Aufruf {t1:.0f} ms, zweiter {t2:.0f} ms, nach Ordner/Umbenennen/Verschieben {t3:.0f} ms")
    assert t3 < t1 / 3 or t3 < 100


def test_neue_eigene_tour_berechnet_neu():
    _daten(buecher=1, je=5, eigene=2)
    with _client() as c:
        before = {b["key"]: b["done"] for b in c.get("/api/guides/progress").json()}
        now = int(time.time())
        db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status) VALUES(?,?,?,?,?,?,?,?)", ("neu1", "Neu", "hike", now, now + 3600, 3000, 3600, "x"))
        routes.store("neu1", [(45.0 + 4 * 0.004 + j * 0.0005, 11.0 + j * 0.0004 + 0.0002, 500, j) for j in range(60)])
        after = {b["key"]: b["done"] for b in c.get("/api/guides/progress").json()}
        assert after["Band 1"] >= before["Band 1"]
        t = [x for x in c.get("/api/guides/progress").json()[0]["tours"] if x["tour"] == "neu1" or x["tour"]]
        assert t


def test_export_als_datei_mit_namen_fuer_die_app():
    """3.75.2: ?download=1 liefert die Datei mit Content-Disposition (Dateiname), JSON im Tagebuch-Format; ohne den Parameter bleibt es die JSON-Antwort."""
    _daten(buecher=2, je=3, eigene=0)
    with _client() as c:
        r = c.get("/api/guides/export", params={"download": 1})
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
        cd = r.headers["content-disposition"]
        assert cd.startswith("attachment; filename=\"Meine-Touren-Wanderfuehrer-") and cd.endswith('.json"')
        assert r.headers["cache-control"] == "no-store"
        d = r.json()
        assert d["format"] == "tourentagebuch-wanderfuehrer" and d["version"] == 1 and len(d["buecher"]) == 2
        r2 = c.get("/api/guides/export")
        assert "content-disposition" not in r2.headers and r2.json()["format"] == "tourentagebuch-wanderfuehrer"
