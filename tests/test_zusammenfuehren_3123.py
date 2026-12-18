"""3.123.0 Doppelte Touren zusammenführen („Behalten und Übernehmen“): Übernahme je Datentyp, nichts Vorhandenes überschrieben, eine Transaktion (Fehler = alles wie vorher),
Papierkorb und Wiederherstellen, Betrachter 403, Zahlen der Vorschau = Ergebnis."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh  # noqa: F401
from app import db, papierkorb, tracks, zusammenfuehren  # noqa

ROOT = Path(__file__).resolve().parent.parent
from tests.test_papierkorb_3120 import GPX  # noqa: E402


def _tour(i, name):
    tracks.adopt(GPX, "x.gpx", ident=i, name=name, src="zepp")


def _foto(path, tid, manual, ts=1714550000):
    return db.execute("INSERT INTO photos(path,mtime,size,taken_ts,lat,lng,tour_id,manual) VALUES(?,?,?,?,?,?,?,?)", (path, 1, 1, ts, 47.0, 11.0, tid, manual))


def _paar():
    _tour("keep", "Handy-Tour")
    _tour("alt", "Uhr-Tour")


def _viel():
    """Die abgelegte Tour 'alt' hat von allem etwas, 'keep' nur wenig."""
    _paar()
    db.execute("INSERT INTO tour_notes(id,note) VALUES('alt','Notiz der Uhr')")
    f1, f2 = _foto("/p/a1.jpg", "alt", 1), _foto("/p/a2.jpg", "alt", 1)
    _foto("/p/a3.jpg", "alt", 0)
    db.execute("INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,1,'Max','schön')", (f1,))
    db.execute("INSERT INTO photo_src(photo_id,sha1,ref,name,src,ts) VALUES(?,?,?,?,?,1)", (f2, "abc", "r1", "a2.jpg", "tagebuch"))
    db.execute("INSERT INTO tour_videos(tour_id,path,size,sha1,ref,name,src,ts) VALUES('alt','/v/x.mp4',5,'s','vr','x','tagebuch',1)")
    db.execute("INSERT INTO tour_wps(tour_id,ts,lat,lng,note) VALUES('alt',1,47.0,11.0,'Gipfel')")
    tracks.add_tag("alt", "Schnee"); tracks.add_tag("alt", "Familie"); tracks.add_tag("keep", "Familie")
    db.execute("INSERT INTO tour_rating(id,stars) VALUES('alt',4)")
    db.execute("INSERT INTO tour_safety(id,level,grp,gear,note) VALUES('alt',2,'3','LVS','x')")
    db.execute("INSERT INTO tour_gear(tour_id,gear_id) VALUES('alt',7)")
    db.execute("INSERT INTO plans(name,sport,pts,km,tour_id,status,guide_id) VALUES('Buch','hike','[]',5,'alt','gegangen',3)")
    db.execute("INSERT INTO shares(token,tour_id,photos,trim,ts) VALUES('tok','alt',1,0,1)")
    db.execute("INSERT INTO trip_custom(id,name,start,end,tours,created) VALUES('r1','Reise','2024-05-01','2024-05-02',?,1)", (json.dumps(["alt", "x9"]),))
    db.execute("INSERT INTO photo_pref(path,tour_id) VALUES('/p/a3.jpg','alt')")
    return f1, f2


def test_vorschau_und_uebernahme_je_datentyp(fresh):
    f1, f2 = _viel()
    v = zusammenfuehren.api_vorschau("keep", "alt")
    assert v["notiz"] == "uebernommen" and v["fotos"] == 2 and v["fotos_auto"] == 1 and v["kommentare"] == 1 and v["videos"] == 1 and v["wegpunkte"] == 1
    assert v["tags"] == 1 and v["tag_namen"] == ["Schnee"] and v["bewertung"] and v["sicherheit"] and v["ausruestung"] == 1
    assert v["planungen"] == 1 and v["freigaben"] == 1 and v["reisen"] == 1 and v["tagebuch"] is True
    assert db.one("SELECT 1 x FROM tours WHERE id='alt'")                      # Vorschau ändert nichts
    r = zusammenfuehren.api_zusammenfuehren("keep", {"von": "alt"})
    assert r["papierkorb"] and {k: r[k] for k in ("fotos", "videos", "wegpunkte", "tags", "planungen", "freigaben", "reisen")} == \
        {k: v[k] for k in ("fotos", "videos", "wegpunkte", "tags", "planungen", "freigaben", "reisen")}
    assert not db.one("SELECT 1 x FROM tours WHERE id='alt'") and papierkorb.im_papierkorb("alt")
    assert db.one("SELECT note FROM tour_notes WHERE id='keep'")["note"] == "Notiz der Uhr"
    assert {x["id"] for x in db.query("SELECT id FROM photos WHERE tour_id='keep' AND manual=1")} == {f1, f2}
    assert db.one("SELECT COUNT(*) n FROM photo_comments WHERE photo_id=?", (f1,))["n"] == 1 and db.one("SELECT 1 x FROM photo_src WHERE photo_id=?", (f2,))
    assert db.one("SELECT COUNT(*) n FROM tour_videos WHERE tour_id='keep'")["n"] == 1 and db.one("SELECT COUNT(*) n FROM tour_wps WHERE tour_id='keep'")["n"] == 1
    assert sorted(x["tag"] for x in db.query("SELECT tag FROM tour_tags WHERE id='keep'")) == ["Familie", "Schnee"]
    assert db.one("SELECT stars FROM tour_rating WHERE id='keep'")["stars"] == 4 and db.one("SELECT level FROM tour_safety WHERE id='keep'")["level"] == 2
    assert db.one("SELECT gear_id FROM tour_gear WHERE tour_id='keep'")["gear_id"] == 7
    assert db.one("SELECT tour_id FROM plans")["tour_id"] == "keep" and db.one("SELECT tour_id FROM shares")["tour_id"] == "keep"
    assert json.loads(db.one("SELECT tours FROM trip_custom")["tours"]) == ["keep", "x9"]
    assert db.one("SELECT tour_id FROM photo_pref")["tour_id"] == "keep"
    assert not db.one("SELECT 1 x FROM photos WHERE tour_id='alt'")


def test_nichts_vorhandenes_ueberschrieben(fresh):
    _viel()
    db.execute("INSERT INTO tour_rating(id,stars) VALUES('keep',2)")
    db.execute("INSERT INTO tour_safety(id,level,grp,gear,note) VALUES('keep',1,'1','a','b')")
    db.execute("INSERT INTO tour_gear(tour_id,gear_id) VALUES('keep',9)")
    db.execute("INSERT INTO tour_notes(id,note,ts) VALUES('keep','Eigene Notiz',5)")
    v = zusammenfuehren.api_vorschau("keep", "alt")
    assert v["notiz"] == "angehaengt" and not v["bewertung"] and not v["sicherheit"] and v["ausruestung"] == 0
    zusammenfuehren.api_zusammenfuehren("keep", {"von": "alt"})
    n = db.one("SELECT note,ts FROM tour_notes WHERE id='keep'")
    assert n["note"].startswith("Eigene Notiz\n\n———") and "Uhr-Tour" in n["note"] and n["note"].endswith("Notiz der Uhr") and n["ts"] > 5
    assert db.one("SELECT stars FROM tour_rating WHERE id='keep'")["stars"] == 2 and db.one("SELECT level FROM tour_safety WHERE id='keep'")["level"] == 1
    assert [x["gear_id"] for x in db.query("SELECT gear_id FROM tour_gear WHERE tour_id='keep'")] == [9]


def test_notiz_schon_enthalten_und_zu_lang(fresh):
    _paar()
    db.execute("INSERT INTO tour_notes(id,note) VALUES('keep','Hallo Welt, mehr')"); db.execute("INSERT INTO tour_notes(id,note) VALUES('alt','Hallo Welt')")
    assert zusammenfuehren.api_vorschau("keep", "alt")["notiz"] == "enthalten"
    db.execute("UPDATE tour_notes SET note=? WHERE id='keep'", ("k" * 15000,)); db.execute("UPDATE tour_notes SET note=? WHERE id='alt'", ("a" * 8000,))
    with pytest.raises(Exception) as e:
        zusammenfuehren.api_zusammenfuehren("keep", {"von": "alt"})
    assert getattr(e.value, "status_code", 0) == 413
    assert db.one("SELECT 1 x FROM tours WHERE id='alt'") and not papierkorb.im_papierkorb("alt")


def test_fehler_rollt_alles_zurueck(fresh, monkeypatch):
    _viel()
    vorher = {t: db.query(f"SELECT * FROM {t} ORDER BY 1,2") for t in ("tour_notes", "photos", "tour_tags", "plans", "shares", "tour_videos", "tour_wps", "tour_rating", "tours")}

    def kaputt(*a, **k):
        raise RuntimeError("Absturz mitten drin")
    monkeypatch.setattr(zusammenfuehren, "_reisen_umhaengen", kaputt)          # läuft nach den meisten Übernahmen
    with pytest.raises(RuntimeError):
        zusammenfuehren.api_zusammenfuehren("keep", {"von": "alt"})
    assert vorher == {t: db.query(f"SELECT * FROM {t} ORDER BY 1,2") for t in vorher}
    assert not papierkorb.im_papierkorb("alt") and tracks.gpx_file("alt").exists()
    monkeypatch.undo()
    monkeypatch.setattr(papierkorb, "ablegen_in", kaputt)                      # Fehler beim Ablegen: auch die Übernahme davor entfällt
    with pytest.raises(RuntimeError):
        zusammenfuehren.api_zusammenfuehren("keep", {"von": "alt"})
    assert vorher == {t: db.query(f"SELECT * FROM {t} ORDER BY 1,2") for t in vorher}


def test_papierkorb_und_wiederherstellen(fresh):
    _viel()
    zusammenfuehren.api_zusammenfuehren("keep", {"von": "alt"})
    assert [t["id"] for t in papierkorb.liste()["touren"]] == ["alt"] and not tracks.gpx_file("alt").exists()
    papierkorb.wiederherstellen("alt")
    assert db.one("SELECT 1 x FROM tours WHERE id='alt'") and tracks.gpx_file("alt").exists()
    assert db.one("SELECT note FROM tour_notes WHERE id='alt'")["note"] == "Notiz der Uhr"       # die Tour selbst ist wieder vollständig, soweit nicht umgehängt
    assert db.one("SELECT note FROM tour_notes WHERE id='keep'")["note"] == "Notiz der Uhr"         # Übernommenes bleibt auf der bleibenden Tour
    assert db.one("SELECT COUNT(*) n FROM photos WHERE tour_id='keep' AND manual=1")["n"] == 2
    assert db.one("SELECT COUNT(*) n FROM tour_videos WHERE tour_id='alt'")["n"] == 0


def test_ungueltige_paare(fresh):
    _paar()
    from fastapi import HTTPException
    for k, v in (("keep", "keep"), ("keep", ""), ("keep", "gibtsnicht"), ("gibtsnicht", "alt")):
        with pytest.raises(HTTPException) as e:
            zusammenfuehren.api_zusammenfuehren(k, {"von": v})
        assert e.value.status_code in (400, 404)
    assert db.one("SELECT 1 x FROM tours WHERE id='alt'")


def test_betrachter_403_besitzer_darf(fresh):
    from fastapi.testclient import TestClient
    from app import main
    _paar()
    with TestClient(main.app) as c:
        c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"})
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        v = TestClient(main.app)
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        assert v.post("/api/tours/keep/zusammenfuehren", json={"von": "alt"}).status_code == 403
        assert v.get("/api/tours/keep/zusammenfuehren?von=alt").status_code == 403
        assert any(t["id"] == "alt" for t in c.get("/api/tours").json())          # Besitzer: Tour noch da
        assert c.get("/api/tours/keep/zusammenfuehren?von=alt").json()["ok"] is True
        r = c.post("/api/tours/keep/zusammenfuehren", json={"von": "alt"})
        assert r.status_code == 200 and r.json()["papierkorb"] is True and c.get("/api/papierkorb").json()["n"] == 1
