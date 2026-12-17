"""3.120.0 Papierkorb für Touren („Zuletzt gelöscht“): Ablegen, Wiederherstellen mit derselben Kennung, 30 Tage, endgültig, Importe, Statistik, Sicherung, Betrachter, Quelltext."""
import json
import re
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh  # noqa: F401
from app import config, db, papierkorb, photos, routes, sync, tracks  # noqa

ROOT = Path(__file__).resolve().parent.parent
GPX = """<?xml version="1.0"?><gpx version="1.1" creator="t" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>T</name><type>hiking</type><trkseg>
<trkpt lat="47.0" lon="11.0"><ele>1000</ele><time>2024-05-01T08:00:00Z</time></trkpt><trkpt lat="47.001" lon="11.001"><ele>1010</ele><time>2024-05-01T08:05:00Z</time></trkpt>
<trkpt lat="47.003" lon="11.002"><ele>1030</ele><time>2024-05-01T08:15:00Z</time></trkpt><trkpt lat="47.005" lon="11.004"><ele>1050</ele><time>2024-05-01T08:30:00Z</time></trkpt>
<trkpt lat="47.007" lon="11.006"><ele>1040</ele><time>2024-05-01T08:45:00Z</time></trkpt><trkpt lat="47.009" lon="11.008"><ele>1020</ele><time>2024-05-01T09:00:00Z</time></trkpt>
<trkpt lat="47.011" lon="11.010"><ele>1000</ele><time>2024-05-01T09:15:00Z</time></trkpt></trkseg></trk></gpx>"""


def _komoot(i, ts=1700000000, name="Komoot-Tour"):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (i, name, "hike", ts, ts + 3600, 8000, 3600, 300, 300, 47.0, 11.0, "tour_recorded", "komoot"))


def _voll(tid):
    """Eine lokale Tour mit allem, was daran hängt."""
    t, _ = tracks.adopt(GPX, "x.gpx", ident=tid, src="zepp")
    db.execute("INSERT INTO tour_notes(id,note) VALUES(?,?)", (tid, "Notiz mit Umlaut äöü"))
    db.execute("INSERT INTO tour_rating(id,stars) VALUES(?,4)", (tid,))
    tracks.add_tag(tid, "Schnee")
    db.execute("INSERT INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,1)", (tid, "AT", "Tirol", "Kufstein", "Ort"))
    db.execute("INSERT OR REPLACE INTO tour_source(tour_id,src,name) VALUES(?,?,?)", (tid, "zepp", "Amazfit"))
    db.execute("INSERT INTO tour_zsrc(tour_id,zsrc) VALUES(?,?)", (tid, "run.46.huami.com"))
    db.execute("INSERT INTO tour_uploads(tour_id,portal,remote_id,status,msg,ts) VALUES(?,?,?,?,?,1)", (tid, "komoot", "777", "uploaded", "", ))
    db.execute("INSERT INTO tour_wps(tour_id,ts,lat,lng,note) VALUES(?,1,47.0,11.0,'Gipfel')", (tid,))
    db.execute("INSERT INTO tour_pisten(id,js,bbox,ts) VALUES(?,?,?,1)", (tid, "{}", "[]"))
    return t


def _zeilen(tid):
    """Alle Zeilen der abgelegten Tabellen als vergleichbare Form."""
    out = {}
    for tb in ("tours",) + papierkorb.ID_TABELLEN + papierkorb.TID_TABELLEN:
        try:
            col = "tour_id" if tb in papierkorb.TID_TABELLEN else "id"
            out[tb] = sorted(json.dumps(r, sort_keys=True) for r in db.query(f"SELECT * FROM {tb} WHERE {col}=?", (tid,)))
        except Exception:
            pass
    return {k: v for k, v in out.items() if v}


def test_ablegen_und_wiederherstellen_gleiche_kennung():
    _voll("z123")
    vor = _zeilen("z123")
    gpx0 = tracks.gpx_file("z123").read_bytes()
    assert tracks.gpx_file("z123").exists() and routes.path_full("z123").exists() and {"tours", "tour_notes", "tour_wps", "tour_source"} <= set(vor)
    r = papierkorb.ablegen("z123")
    assert r["id"] == "z123"
    assert not db.one("SELECT 1 x FROM tours WHERE id='z123'") and not _zeilen("z123")
    assert not tracks.gpx_file("z123").exists() and not routes.path_full("z123").exists()
    assert papierkorb.im_papierkorb("z123")
    papierkorb.wiederherstellen("z123")
    assert _zeilen("z123") == vor                                   # alles wieder da, auch Quelle/Zepp-Kennung/Portale/Wegpunkte
    assert tracks.gpx_file("z123").read_bytes() == gpx0 and routes.path_full("z123").exists()
    assert not papierkorb.im_papierkorb("z123")
    assert db.one("SELECT COUNT(*) n FROM papierkorb_datei")["n"] == 0


def test_komoot_tour_merker_und_wiederherstellen():
    _komoot("k1")
    db.execute("INSERT INTO tour_tags(id,tag) VALUES('k1','Gipfel')")
    papierkorb.ablegen("k1")
    h = db.one("SELECT js FROM tour_hidden WHERE id='k1'")
    assert h and json.loads(h["js"]).get("deleted") == 1             # Abgleich legt sie nicht neu an
    class K:
        def tours(self):
            return [{"id": "k1", "name": "x", "sport": "hike", "start_ts": 1700000000, "end_ts": 1700003600, "dist_m": 8000, "dur_s": 3600, "up_m": 1, "down_m": 1, "lat": 47, "lng": 11, "status": "tour_recorded"}]
    sync.refresh_tours(K())
    assert not db.one("SELECT 1 x FROM tours WHERE id='k1'")
    papierkorb.wiederherstellen("k1")
    assert db.one("SELECT name FROM tours WHERE id='k1'")["name"] == "Komoot-Tour"
    assert db.one("SELECT tag FROM tour_tags WHERE id='k1'")["tag"] == "Gipfel"
    assert not db.one("SELECT 1 x FROM tour_hidden WHERE id='k1'")
    sync.refresh_tours(K())
    assert db.one("SELECT 1 x FROM tours WHERE id='k1'")


def test_von_hand_ausgeblendet_bleibt_beim_wiederherstellen():
    _komoot("k2")
    papierkorb.ablegen("k2")
    db.execute("UPDATE tour_hidden SET js=? WHERE id='k2'", (json.dumps({"id": "k2", "name": "x"}),))      # (künstlich) kein „deleted“
    papierkorb.wiederherstellen("k2")
    assert db.one("SELECT 1 x FROM tour_hidden WHERE id='k2'")


def test_zaehlt_nirgends_und_caches(fresh):
    from fastapi.testclient import TestClient
    from app import main
    c = TestClient(main.app)
    _komoot("a1", 1700000000); _komoot("a2", 1700100000)
    db.execute("INSERT INTO tour_tags(id,tag) VALUES('a1','Eis')")
    s0 = c.get("/api/stats").json()
    n0 = len(c.get("/api/tours").json())
    assert c.post("/api/tours/a1/delete", json={}).json()["papierkorb"] is True
    assert len(c.get("/api/tours").json()) == n0 - 1
    assert "Eis" not in json.dumps(c.get("/api/tags").json())
    s1 = c.get("/api/stats").json()
    assert s1 != s0
    assert c.post("/api/papierkorb/a1/wiederherstellen").json()["ok"]
    assert len(c.get("/api/tours").json()) == n0
    assert c.get("/api/stats").json() == s0
    assert "Eis" in json.dumps(c.get("/api/tags").json())


def test_api_liste_endgueltig_leeren_und_30_tage(fresh):
    from fastapi.testclient import TestClient
    from app import main
    c = TestClient(main.app)
    for i in "abc":
        _komoot(i, 1700000000 + ord(i))
    c.post("/api/papierkorb/ablegen", json={"ids": ["a", "b", "c"]})
    l = c.get("/api/papierkorb").json()
    assert l["n"] == 3 and l["tage"] == 30 and all(t["rest_tage"] == 30 for t in l["touren"]) and {"name", "start_ts", "sport", "geloescht", "km"} <= set(l["touren"][0])
    assert c.post("/api/papierkorb/a/loeschen").json()["ok"] and c.get("/api/papierkorb").json()["n"] == 2
    assert c.post("/api/papierkorb/a/loeschen").status_code == 404
    db.execute("UPDATE papierkorb SET ts=? WHERE id='b'", (int(time.time()) - 29 * 86400,))
    assert [t["rest_tage"] for t in c.get("/api/papierkorb").json()["touren"] if t["id"] == "b"] == [1]
    db.execute("UPDATE papierkorb SET ts=? WHERE id='b'", (int(time.time()) - 31 * 86400,))
    assert c.get("/api/papierkorb").json()["n"] == 1                 # nach 30 Tagen endgültig weg (auch ohne Wartungslauf beim Öffnen)
    assert db.one("SELECT 1 x FROM tour_hidden WHERE id='b'")        # Komoot-Merker bleibt: kommt nicht zurück
    assert c.post("/api/papierkorb/leeren").json()["n"] == 1 and c.get("/api/papierkorb").json()["n"] == 0
    db.execute("INSERT INTO papierkorb(id,ts,js,daten) VALUES('x',1,'{}','{}')")
    assert papierkorb.aufraeumen() == 1


def test_wiederherstellen_konflikt_und_mehrere(fresh):
    from fastapi.testclient import TestClient
    from app import main
    c = TestClient(main.app)
    _komoot("m1"); _komoot("m2", 1700200000)
    r = c.post("/api/papierkorb/ablegen", json={"ids": ["m1", "m2", "gibt-es-nicht"]}).json()
    assert r["n"] == 2 and len(r["fehler"]) == 1
    _komoot("m1")
    assert c.post("/api/papierkorb/m1/wiederherstellen").status_code == 409
    assert c.post("/api/papierkorb/wiederherstellen", json={"ids": ["m2"]}).json()["n"] == 1
    assert c.post("/api/papierkorb/nix/wiederherstellen").status_code == 404


def test_loeschen_wege_gehen_in_den_papierkorb(fresh):
    from fastapi.testclient import TestClient
    from app import main
    c = TestClient(main.app)
    _voll("g1"); _voll("g2")
    assert c.delete("/api/tours/g1").json()["papierkorb"] is True            # lokale Tour (alter Weg DELETE)
    assert c.post("/api/tours/g2/delete", json={"komoot": False}).json()["papierkorb"] is True
    assert {t["id"] for t in c.get("/api/papierkorb").json()["touren"]} == {"g1", "g2"}
    assert c.delete("/api/tours/g1").status_code == 400


def test_auch_bei_komoot_loescht_endgueltig(fresh, monkeypatch):
    from fastapi.testclient import TestClient
    from app import main
    gel = []
    class K:
        def delete(self, i): gel.append(i); return True
    monkeypatch.setattr(sync, "_komoot", lambda *a, **k: K())
    c = TestClient(main.app)
    _komoot("kk")
    assert c.post("/api/tours/kk/delete", json={"komoot": True}).json()["papierkorb"] is False and gel == ["kk"]
    assert not papierkorb.im_papierkorb("kk")
    _voll("gl")
    assert c.post("/api/tours/gl/delete", json={"komoot": True}).json()["papierkorb"] is True and gel == ["kk", "777"]    # lokale Kopie lässt sich zurückholen, die bei Komoot nicht
    papierkorb.wiederherstellen("gl")
    assert not db.query("SELECT * FROM tour_uploads WHERE tour_id='gl' AND portal='komoot'")


def test_import_legt_papierkorb_tour_nicht_neu_an(fresh):
    t, c = tracks.adopt(GPX, "x.gpx")
    tid = t["id"]
    papierkorb.ablegen(tid)
    res = sync.import_items([("l", GPX, "x.gpx")], ())
    assert res == [("l", "skipped_dup", tid)] and not db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)) and papierkorb.im_papierkorb(tid)
    # ausdrücklich gewähltes Zepp-Training: wird neu geholt, der alte Papierkorb-Eintrag entfällt
    res = sync.import_items([("l", GPX, "x.gpx")], (), ausdruecklich=True)
    assert res[0][1] == "imported" and db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)) and not papierkorb.im_papierkorb(tid)


def test_zepp_adopt_auto_und_bewusst(fresh, tmp_path):
    p = tmp_path / "w.gpx"; p.write_text(GPX, encoding="utf-8")
    db.execute("INSERT INTO workouts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (555, 1714550400, 1714554000, 6, "hike", 2000, 900, str(p), "new", None, "", 1))
    assert sync.adopt_workout(555) == "z555"
    papierkorb.ablegen("z555")
    db.execute("UPDATE workouts SET status='new' WHERE trackid=555")
    assert sync.adopt_workout(555, auto=True) == "z555" and not db.one("SELECT 1 x FROM tours WHERE id='z555'")     # automatisch: nicht wieder anlegen
    assert db.one("SELECT status FROM workouts WHERE trackid=555")["status"] == "dup"
    db.execute("UPDATE workouts SET status='new' WHERE trackid=555")
    assert sync.adopt_workout(555) == "z555" and db.one("SELECT 1 x FROM tours WHERE id='z555'") and not papierkorb.im_papierkorb("z555")   # bewusst: neu geholt


def test_fotos_bleiben(fresh):
    _komoot("f1", 1700000000)
    db.execute("INSERT INTO photos(path,taken_ts,dated) VALUES('/p/a.jpg',1700000100,1)")
    photos.assign_all()
    assert db.one("SELECT tour_id FROM photos")["tour_id"] == "f1"
    papierkorb.ablegen("f1")
    assert db.one("SELECT tour_id, path FROM photos")["tour_id"] is None and db.one("SELECT 1 x FROM photos")      # Zeile bleibt
    papierkorb.wiederherstellen("f1")
    assert db.one("SELECT tour_id FROM photos")["tour_id"] == "f1"


def test_sicherung_enthaelt_papierkorb_und_alte_sicherung_laedt(fresh, tmp_path):
    import sqlite3
    _voll("s1"); papierkorb.ablegen("s1")
    kopie = tmp_path / "k.sqlite"
    with db.cur() as cur:
        pass
    src = sqlite3.connect(str(config.DB_PATH)); dst = sqlite3.connect(str(kopie)); src.backup(dst); src.close()
    assert dst.execute("SELECT COUNT(*) FROM papierkorb").fetchone()[0] == 1 and dst.execute("SELECT COUNT(*) FROM papierkorb_datei").fetchone()[0] >= 2
    dst.execute("DROP TABLE papierkorb"); dst.execute("DROP TABLE papierkorb_datei"); dst.commit(); dst.close()      # Sicherung von vor 3.120
    db._open(kopie)                                                   # Öffnen legt die Tabellen additiv an
    c2 = sqlite3.connect(str(kopie))
    assert c2.execute("SELECT COUNT(*) FROM papierkorb").fetchone()[0] == 0
    c2.close(); db.close(kopie)


def test_betrachter_darf_nicht():
    from app import main
    assert not main.VIEWER_GET.match("/api/papierkorb")               # nur Ansehen: Papierkorb nie sichtbar, Schreiben ohnehin gesperrt
    assert not main.VIEWER_GET.match("/api/papierkorb/a/wiederherstellen")


def test_quelltext_knopf_und_texte():
    js = (ROOT / "app/static/js/68-wiederherstellen.js").read_text(encoding="utf-8")
    assert "Vorschau und Zurückspielen …" in js and "Sicherung prüfen …" not in js
    neu = (ROOT / "app/static/js/00-i18n-neu.js").read_text(encoding="utf-8")
    for z in ("Zuletzt gelöscht ||", "Vorschau und Zurückspielen … ||", "Tour gelöscht ||", "Rückgängig ||"):
        assert z in neu
    assert "Sicherung prüfen … ||" not in neu
    assert "Zuletzt gelöscht" in (ROOT / "docs/LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")


def test_betrachter_loescht_nie_und_sieht_den_papierkorb_nicht(fresh):
    from fastapi.testclient import TestClient
    from app import main
    tracks.adopt(GPX, "g.gpx", name="Gipfeltour", ident="g1")
    with TestClient(main.app) as c:
        c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"})
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        v = TestClient(main.app)
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        assert v.delete("/api/tours/g1").status_code == 403 and v.post("/api/tours/g1/delete", json={}).status_code == 403
        assert v.get("/api/papierkorb").status_code == 403
        for u in ("/api/papierkorb/ablegen", "/api/papierkorb/wiederherstellen", "/api/papierkorb/g1/wiederherstellen", "/api/papierkorb/g1/loeschen", "/api/papierkorb/leeren"):
            assert v.post(u, json={"ids": ["g1"]}).status_code == 403, u
        assert any(t["id"] == "g1" for t in c.get("/api/tours").json())     # Besitzer: Tour noch da
        assert c.post("/api/tours/g1/delete", json={}).json()["papierkorb"] is True and c.get("/api/papierkorb").json()["n"] == 1      # Besitzer darf, wie bisher
