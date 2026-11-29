"""3.76.0 – Buchtour als geplante Tour übernehmen (Server): nutzt die vorhandene Planung (Tabelle plans, Herkunft „Wanderführer“); Strecke, Titel, Länge, Aufstieg, Herkunft
mit Buch und Nummer; nie doppelt; gewanderte nur „trotzdem“; Entfernen = verworfen; Export-Datei unverändert; Rechte; Migration."""
import json
import time

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import db, routes


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _buch(book="Rother Taunus", n=3, lat=50.0):
    ids = []
    for i in range(n):
        pts = [[round(lat + i * 0.02 + j * 0.0005, 5), round(8.0 + j * 0.0004, 5)] for j in range(60)]
        ids.append(db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, f"{i + 14} – Runde {i}", json.dumps(pts), 5.5 + i, 300 + i)))
    return ids


def _gewandert(lat=50.0, i=0):
    now = int(time.time())
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status) VALUES(?,?,?,?,?,?,?,?)", ("w1", "Meine Runde", "hike", now - 86400, now - 82800, 5500, 3600, "x"))
    routes.store("w1", [(lat + i * 0.02 + j * 0.0005, 8.0 + j * 0.0004 + 0.0002, 500, j) for j in range(60)])


def test_buchtour_wird_geplante_tour_mit_strecke_und_herkunft():
    a, b, c_ = _buch()
    with _client() as c:
        r = c.post("/api/guides/plan", json={"ids": [a]}).json()
        assert [x["id"] for x in r["angelegt"]] == [a] and not r["schon"] and not r["gewandert"]
        pid = r["angelegt"][0]["plan"]
        p = c.get(f"/api/plans/{pid}").json()
        assert p["name"] == "14 – Runde 0" and p["status"] == "geplant" and p["sport"] == "hike"
        assert len(p["pts"]) == 60 and abs(p["km"] - 5.5) < 1e-6 and p["up"] == 300
        assert p["quelle"] == "fuehrer" and p["quelle_text"] == "Rother Taunus Nr. 14" and "Rother Taunus" in p["note"] and p["guide_id"] == a
        assert any(x["id"] == pid for x in c.get("/api/plans").json())              # erscheint in der Liste der geplanten Touren
        g = {t["id"]: t for bk in c.get("/api/guides/progress").json() for t in bk["tours"]}
        assert g[a]["plan"] == pid and g[b]["plan"] is None
        ex = json.dumps(c.get("/api/guides/export").json())
        assert '"plan"' not in ex and "geplant" not in ex                             # Export-Datei für das Tagebuch bleibt unverändert


def test_nie_doppelt_gewandert_trotzdem_und_entfernen():
    a, b, c_ = _buch()
    _gewandert()
    with _client() as c:
        r1 = c.post("/api/guides/plan", json={"ids": [a, b]}).json()
        assert r1["gewandert"] == [a] and [x["id"] for x in r1["angelegt"]] == [b]      # a ist gewandert (Strecke von „w1“)
        r2 = c.post("/api/guides/plan", json={"ids": [b]}).json()
        assert r2["angelegt"] == [] and r2["schon"][0]["id"] == b and r2["schon"][0]["plan"] == r1["angelegt"][0]["plan"]
        assert db.one("SELECT COUNT(*) n FROM plans")["n"] == 1
        r3 = c.post("/api/guides/plan", json={"ids": [a], "trotzdem": True}).json()
        assert [x["id"] for x in r3["angelegt"]] == [a] and db.one("SELECT COUNT(*) n FROM plans")["n"] == 2
        # Entfernen: Plan wird „verworfen“ (nicht gelöscht), Buchtour zeigt nicht mehr „geplant“; erneutes Planen nimmt denselben Plan wieder auf
        pid = r1["angelegt"][0]["plan"]
        db.execute("UPDATE plans SET note=? WHERE id=?", ("meine Notiz", pid))
        assert c.post("/api/guides/plan/remove", json={"ids": [b]}).json() == {"entfernt": 1}
        assert db.one("SELECT status FROM plans WHERE id=?", (pid,))["status"] == "verworfen"
        g = {t["id"]: t for bk in c.get("/api/guides/progress").json() for t in bk["tours"]}
        assert g[b]["plan"] is None
        r4 = c.post("/api/guides/plan", json={"ids": [b]}).json()
        assert r4["angelegt"][0]["plan"] == pid and db.one("SELECT note, status FROM plans WHERE id=?", (pid,)) == {"note": "meine Notiz", "status": "geplant"}
        assert db.one("SELECT COUNT(*) n FROM plans")["n"] == 2
        # gegangene Planung zählt als schon geplant, nicht neu
        c.post(f"/api/plans/{pid}/status", json={"status": "gegangen"})
        assert c.post("/api/guides/plan", json={"ids": [b]}).json()["schon"][0]["status"] == "gegangen"


def test_eingabe_rechte_und_ausgeschaltete_planung():
    a, *_ = _buch()
    with _client() as c:
        assert c.post("/api/guides/plan", json={"ids": []}).status_code == 400
        assert c.post("/api/guides/plan", json={"ids": ["x"]}).status_code == 400
        assert c.post("/api/guides/plan", json={"ids": [99999]}).json()["fehlt"] == [99999]
        db.put("plan_enabled", "0")
        r = c.post("/api/guides/plan", json={"ids": [a]})
        assert r.status_code == 403 and "ausgeschaltet" in r.json()["detail"]
        assert c.get("/api/guides/folders").json()["plan"] is False
        db.put("plan_enabled", "1")
        assert c.get("/api/guides/folders").json()["plan"] is True


def test_viewer_darf_nicht_planen():
    from app import main
    assert not main.VIEWER_GET.match("/api/guides/plan")           # nur GET-Pfade stehen für Betrachter offen; POST ist ohnehin gesperrt


def test_migration_guide_id_spalte_idempotent():
    from app import db as d
    d.close_all()
    d.init()
    d.init()
    assert "guide_id" in {r["name"] for r in db.query("PRAGMA table_info(plans)")}
