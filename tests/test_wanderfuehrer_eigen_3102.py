"""3.102.0 – „Eigener Wanderführer“: aus den am besten bewerteten eigenen Touren einer Region und Sportart ein normales Buch.
Geprüft: Auswahllogik (Region als Gebiet/Land/Bundesland, Sportart auch als Statistik-Gruppe, Mindestbewertung, Sortierung Bewertung dann Datum, Touren ohne Strecke),
Anlegen (Buchtouren mit Verknüpfung, Beschreibung aus Notiz und Eckdaten in vier Sprachen, Bilder aus den Tourfotos, Ordner, Fortschritt „gewandert“), Aktualisieren
(neue Touren, nie löschen oder überschreiben, Abgewähltes nicht noch einmal), Foto-Auswahl, Export/Import-Runde (optionale Felder), Umbenennen und Löschen des Buchs."""
import json

import pytest
from PIL import Image

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client, _setup
from app import db, gebiete, routes, wanderfuehrer, wf_eigen

T0 = 1_700_000_000


@pytest.fixture
def cl(tmp_path):
    """Angemeldeter Besitzer; die Tests schreiben (wie die Anfragen) in dessen Datenbank (der erste Benutzer erbt die Altdaten)."""
    from app import ctx
    c = _client()
    _setup(c)
    tok = ctx._uid.set(ctx.first_uid)
    c.tmp = tmp_path
    yield c
    ctx._uid.reset(tok)


def _tour(tid, name, ts, stars=None, sport="hike", lat=49.3, lng=7.9, note=None, state=None, track=True, up=300, dur=7200, dist=9000, fotos=0, tmp=None):
    lat += (ord(tid[0]) - 97) * 0.02                                    # jede Tour hat ihre eigene Strecke (sonst erkennt der Abgleich dieselbe Strecke bei mehreren Touren)
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, name, sport, ts, ts + dur, dist, dur, up, up, lat, lng, "x", "komoot"))
    if stars:
        db.execute("INSERT INTO tour_rating(id,stars) VALUES(?,?)", (tid, stars))
    if note:
        db.execute("INSERT INTO tour_notes(id,note) VALUES(?,?)", (tid, note))
    if state:
        db.execute("INSERT INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,?)", (tid, state[0], state[1], "", "", 1))
    if track:
        routes.store(tid, [(lat + j * 0.0005, lng + j * 0.0004, 500 + j, j * 30000) for j in range(80)])
    for k in range(fotos):
        f = tmp / f"{tid}-{k}.jpg"
        Image.new("RGB", (900, 600), (20 + 30 * k, 90, 140)).save(f, "JPEG")
        db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,dated,rating) VALUES(?,?,?,?,?,1,?)", (str(f), 1.0, f.stat().st_size, ts + 60 * (k + 1), tid, 5 if k == 2 else None))


def _vorschlag(c, **kw):
    q = "&".join(f"{k}={v}" for k, v in kw.items())
    r = c.get("/api/guides/eigen/vorschlag?" + q)
    assert r.status_code == 200, r.text
    return r.json()


def _ids(v):
    return [x["tour"] for x in v["items"]]


# ---------- Auswahllogik ----------
def test_auswahl_region_sportart_bewertung_und_reihenfolge(cl):
    _tour("a", "Fünf alt", T0, 5)
    _tour("b", "Fünf neu", T0 + 5000, 5)
    _tour("c", "Vier", T0 + 9000, 4)
    _tour("d", "Drei", T0 + 9500, 3)
    _tour("e", "Rad", T0 + 9800, 5, sport="racebike")
    _tour("f", "Anderswo", T0 + 9900, 5, lat=47.0, lng=11.0)
    _tour("g", "Ohne Bewertung", T0 + 9950)
    v = _vorschlag(cl, region="g:pfaelzerwald", sports="hike", min=4)
    assert _ids(v) == ["b", "a", "c"]                                   # Bewertung absteigend, dann neueste zuerst; 3 Sterne, Rad, anderes Gebiet, ohne Bewertung draußen
    assert v["regionName"] == "Pfälzerwald" and v["total"] == 3 and v["min"] == 4
    assert _ids(_vorschlag(cl, region="g:pfaelzerwald", sports="hike", min=3)) == ["b", "a", "c", "d"]
    assert _ids(_vorschlag(cl, region="g:pfaelzerwald", min=5)) == ["e", "b", "a"]          # ohne Sportart: alle Sportarten
    assert set(_ids(_vorschlag(cl, min=5))) == {"a", "b", "e", "f"}                           # ohne Region: überall
    x = v["items"][0]
    assert x["name"] == "Fünf neu" and x["stars"] == 5 and x["km"] == 9.0 and x["up"] == 300 and x["dauer"] == 7200 and x["note"] is False


def test_auswahl_mehrere_sportarten_und_statistik_gruppe(cl):
    _tour("a", "Wandern", T0, 5)
    _tour("b", "Rad", T0 + 1, 5, sport="racebike")
    _tour("c", "Bergtour", T0 + 2, 5, sport="mountaineering")
    assert set(_ids(_vorschlag(cl, sports="hike,racebike"))) == {"a", "b"}
    db.put("stat_gruppen", json.dumps([{"id": "fuss", "name": "Zu Fuß", "sports": ["hike", "mountaineering"]}]))
    assert set(_ids(_vorschlag(cl, sports="sgrp:fuss"))) == {"a", "c"}           # eine Gruppe gilt als ihre Sportarten


def test_auswahl_land_und_bundesland(cl):
    _tour("a", "Saar", T0, 5, lat=49.4, lng=6.9, state=("Deutschland", "Saarland"))
    _tour("b", "Bayern", T0 + 1, 5, lat=47.6, lng=11.1, state=("Deutschland", "Bayern"))
    _tour("c", "Tirol", T0 + 2, 5, lat=47.2, lng=11.4, state=("Österreich", "Tirol"))
    assert _ids(_vorschlag(cl, region="s|Deutschland|Saarland")) == ["a"]
    assert set(_ids(_vorschlag(cl, region="c|Deutschland"))) == {"a", "b"}
    assert _vorschlag(cl, region="c|Deutschland")["regionName"] == "Deutschland"
    assert _vorschlag(cl, region="s|Deutschland|Saarland")["regionName"] == "Saarland"


def test_auswahl_ohne_strecke_wird_gezaehlt_und_nicht_vorgeschlagen(cl):
    _tour("a", "Mit", T0, 5)
    _tour("b", "Ohne", T0 + 1, 5, track=False)
    v = _vorschlag(cl, min=4)
    assert _ids(v) == ["a"] and v["ohneStrecke"] == 1


def test_auswahl_pruefung_der_eingaben(cl):
    assert cl.get("/api/guides/eigen/vorschlag?region=x%3Cscript%3E").status_code == 400
    assert cl.get("/api/guides/eigen/vorschlag?sports=ha%20ke").status_code == 400
    assert cl.get("/api/guides/eigen/vorschlag?region=c%7C").status_code == 400
    assert _vorschlag(cl, min=99)["min"] == 5 and _vorschlag(cl, min=0)["min"] == 1          # Sterne werden auf 1 bis 5 begrenzt
    assert _vorschlag(cl, region="g:gibtesnicht")["items"] == []


# ---------- Beschreibung ----------
def test_beschreibung_eckdaten_und_notiz_in_vier_sprachen(cl):
    _tour("a", "Runde", T0, 4, note="Schöner Rundweg mit Aussicht.", up=412, dur=9000, dist=12340)
    c = wf_eigen.kandidaten("", (), 4)[0][0]
    de = wf_eigen.beschreibung(c, "de")
    assert de.startswith("Strecke: 12,3 km | Aufstieg: 412 m | Dauer: 2:30 h | Bewertung: 4 von 5 Sternen | Datum: ")
    assert de.endswith("\n\nSchöner Rundweg mit Aussicht.")
    assert wf_eigen.beschreibung(c, "en").startswith("Distance: 12.3 km | Ascent: 412 m | Duration: 2:30 h | Rating: 4 of 5 stars | Date: 20")
    assert wf_eigen.beschreibung(c, "fr").startswith("Distance: 12,3 km | Dénivelé positif: 412 m | Durée: 2:30 h | Note: 4 étoiles sur 5")
    assert wf_eigen.beschreibung(c, "es").startswith("Distancia: 12,3 km | Desnivel positivo: 412 m | Duración: 2:30 h | Valoración: 4 de 5 estrellas")
    assert wf_eigen.beschreibung(c, "xx") == de                                               # unbekannte Sprache: Deutsch
    c2 = dict(c, up=None, dauer=0, stars=None)
    assert wf_eigen.beschreibung(c2, "de").split("\n")[0].startswith("Strecke: 12,3 km | Datum: ")       # fehlende Werte fallen weg


# ---------- Anlegen ----------
def _anlegen(c, tours, **kw):
    body = {"name": "Beste Wandern – Pfälzerwald", "region": "g:pfaelzerwald", "sports": ["hike"], "min": 4, "tours": tours, **kw}
    return c.post("/api/guides/eigen", json=body)


def test_anlegen_normales_buch_mit_verknuepfung_text_bildern_ordner(cl):
    _tour("a", "Hauptrunde", T0, 5, note="Meine Notiz.", fotos=8, tmp=cl.tmp)
    _tour("b", "Nebenrunde", T0 + 9000, 4, fotos=0, tmp=cl.tmp)
    _tour("c", "Abgewählt", T0 + 9500, 4)
    r = _anlegen(cl, ["a", "b"], ordner="Eigene")
    assert r.status_code == 200, r.text
    j = r.json()
    assert j == {"ok": True, "book": "Beste Wandern – Pfälzerwald", "touren": 2, "beschreibungen": 2, "bilder": 6}
    rows = db.query("SELECT id,title,tour_id,km,up,beschr,beschr_orig,beschr_edit,pts FROM guide_tours ORDER BY id")
    assert [x["title"] for x in rows] == ["Hauptrunde", "Nebenrunde"]                         # Reihenfolge = Bewertung
    assert [x["tour_id"] for x in rows] == ["a", "b"]
    a = rows[0]
    assert a["km"] == 9.0 and a["up"] == 300 and a["beschr"] == a["beschr_orig"] and a["beschr_edit"] == 0
    assert a["beschr"].startswith("Strecke: 9,0 km | Aufstieg: 300 m") and a["beschr"].endswith("Meine Notiz.")
    assert len(json.loads(a["pts"])) == 80
    imgs = db.query("SELECT photo_id FROM guide_images WHERE gid=? ORDER BY pos", (a["id"],))
    assert len(imgs) == 6 and len({i["photo_id"] for i in imgs}) == 6
    bestes = db.one("SELECT id FROM photos WHERE tour_id='a' AND rating=5")["id"]
    assert imgs[0]["photo_id"] == bestes                                                      # das bestbewertete Foto ist das Titelbild
    assert db.query("SELECT COUNT(*) n FROM guide_images WHERE gid=?", (rows[1]["id"],))[0]["n"] == 0
    # normales Buch: Fortschritt, Ordner, Auswahlkriterien
    prog = {b["key"]: b for b in cl.get("/api/guides/progress").json()}
    b = prog["Beste Wandern – Pfälzerwald"]
    assert b["total"] == 2 and b["done"] == 2 and b["folder"] == "Eigene" and b["eigen"] == {"region": "g:pfaelzerwald", "regionName": "Pfälzerwald", "sports": ["hike"], "min": 4}
    assert {x["tour"] for x in b["tours"]} == {"a", "b"} and b["tours"][0]["nb"] == 6
    assert cl.get("/api/guides/eigen/auswahl?book=Beste%20Wandern%20%E2%80%93%20Pf%C3%A4lzerwald").json() == {
        "region": "g:pfaelzerwald", "regionName": "Pfälzerwald", "sports": ["hike"], "min": 4, "ts": db.one("SELECT ts FROM guide_auswahl")["ts"]}
    assert "Eigene" in cl.get("/api/guides/folders").json()["folders"]
    # Beschreibung und Bilder wie bei importierten Büchern: bearbeiten, „von dir geändert“
    info = cl.get(f"/api/guides/tour/{a['id']}/info").json()
    assert info["geaendert"] is False and len(info["bilder"]) == 6 and "Meine Notiz." in info["text"]
    e = cl.post(f"/api/guides/tour/{a['id']}/beschreibung", json={"text": "Neu geschrieben"}).json()
    assert e["geaendert"] is True and e["importiert"] is True


def test_anlegen_fortschritt_auch_ohne_streckenabgleich(cl):
    _tour("a", "Eine", T0, 5)
    assert _anlegen(cl, ["a"]).status_code == 200
    gid = db.one("SELECT id FROM guide_tours")["id"]
    db.execute("UPDATE guide_tours SET pts=? WHERE id=?", (json.dumps([[10.0, 10.0], [10.1, 10.1], [10.2, 10.2]]), gid))      # Strecke passt nicht mehr: die Verknüpfung zählt
    b = cl.get("/api/guides/progress").json()[0]
    assert b["done"] == 1 and b["tours"][0]["tour"] == "a"
    db.execute("DELETE FROM tours WHERE id='a'")
    assert cl.get("/api/guides/progress").json()[0]["done"] == 0                              # die Tour gibt es nicht mehr


def test_anlegen_fehler_und_grenzen(cl):
    _tour("a", "Eine", T0, 5)
    _tour("z", "Falsches Gebiet", T0 + 1, 5, lat=47.0, lng=11.0)
    assert _anlegen(cl, []).status_code == 400
    assert _anlegen(cl, ["gibtesnicht"]).status_code == 400
    _tour("y", "Ohne Strecke", T0 + 2, 5, track=False)
    assert _anlegen(cl, ["y"]).status_code == 400                                             # ohne Strecke gibt es keine Buchtour
    assert db.one("SELECT COUNT(*) n FROM guide_tours")["n"] == 0
    assert _anlegen(cl, ["a"], name="  ").status_code == 400
    assert _anlegen(cl, ["a"], region="Quatsch").status_code == 400
    assert _anlegen(cl, ["a"], ordner="Ohne Ordner").status_code == 400
    assert _anlegen(cl, ["a"]).status_code == 200
    r = _anlegen(cl, ["a"], name="beste wandern – pfälzerwald")
    assert r.status_code == 409 and "gibt es schon" in r.json()["detail"]                    # Name ohne Rücksicht auf Groß-/Kleinschreibung
    assert db.one("SELECT COUNT(*) n FROM guide_tours")["n"] == 1 and db.one("SELECT COUNT(*) n FROM guide_auswahl")["n"] == 1


def test_anlegen_ohne_notiz_ohne_fotos_ohne_ordner(cl):
    _tour("a", "Schlicht", T0, 4)
    j = _anlegen(cl, ["a"]).json()
    assert j["touren"] == 1 and j["bilder"] == 0 and j["beschreibungen"] == 1
    g = db.one("SELECT beschr FROM guide_tours")
    assert "\n" not in g["beschr"] and g["beschr"].startswith("Strecke: 9,0 km")
    assert not db.query("SELECT 1 FROM guide_book_folder")


def test_anlegen_unlesbares_foto_stoppt_nicht(cl):
    _tour("a", "Eine", T0, 5, fotos=3, tmp=cl.tmp)
    (cl.tmp / "a-0.jpg").write_bytes(b"kein bild")
    j = _anlegen(cl, ["a"]).json()
    assert j["touren"] == 1 and j["bilder"] == 2


# ---------- Aktualisieren ----------
def test_aktualisieren_neue_touren_nie_loeschen_nie_ueberschreiben(cl):
    _tour("a", "Alt A", T0, 5, fotos=2, tmp=cl.tmp)
    _tour("b", "Alt B", T0 + 100, 4)
    _tour("c", "Abgewählt", T0 + 200, 4)
    _anlegen(cl, ["a", "b"])
    buch = "Beste Wandern – Pfälzerwald"
    gid = db.one("SELECT id FROM guide_tours WHERE tour_id='a'")["id"]
    cl.post(f"/api/guides/tour/{gid}/beschreibung", json={"text": "Mein eigener Text"})
    n = cl.get("/api/guides/eigen/neu", params={"book": buch}).json()
    assert n["items"] == [] and n["total"] == 0                                               # „Abgewählt“ wurde beim Anlegen schon vorgeschlagen: nicht noch einmal
    _tour("d", "Neu D", T0 + 5000, 5, note="Neu notiert", fotos=1, tmp=cl.tmp)
    _tour("e", "Zu schlecht", T0 + 5001, 3)
    _tour("f", "Neu F", T0 + 5002, 4)
    n = cl.get("/api/guides/eigen/neu", params={"book": buch}).json()
    assert [x["tour"] for x in n["items"]] == ["d", "f"] and n["min"] == 4 and n["regionName"] == "Pfälzerwald"
    r = cl.post("/api/guides/eigen/hinzu", json={"book": buch, "tours": ["d", "c"], "lang": "en"})        # „c“ gehört nicht zu den neuen? doch: es passt – wird mit aufgenommen, wenn gewählt
    assert r.status_code == 200
    assert r.json()["touren"] == 2
    titles = [x["title"] for x in db.query("SELECT title FROM guide_tours ORDER BY id")]
    assert titles == ["Alt A", "Alt B", "Neu D", "Abgewählt"]
    assert db.one("SELECT beschr FROM guide_tours WHERE id=?", (gid,))["beschr"] == "Mein eigener Text"      # nichts überschrieben
    d = db.one("SELECT beschr FROM guide_tours WHERE tour_id='d'")["beschr"]
    assert d.startswith("Distance: 9.0 km") and d.endswith("Neu notiert")
    assert cl.get("/api/guides/eigen/neu", params={"book": buch}).json()["items"] == []        # auch „Neu F“ (abgewählt) wird nicht noch einmal gefragt
    # nichts gelöscht, nichts doppelt
    again = cl.post("/api/guides/eigen/hinzu", json={"book": buch, "tours": ["d", "f"]}).json()
    assert again["touren"] == 1                                                                 # „d“ ist schon im Buch
    assert db.one("SELECT COUNT(*) n FROM guide_tours")["n"] == 5


def test_aktualisieren_erkennt_vorhandene_buchtour_auch_ohne_verknuepfung(cl):
    _tour("a", "Gleicher Titel", T0, 5)
    _anlegen(cl, ["a"], name="Importiertes Buch")
    db.execute("UPDATE guide_tours SET tour_id=NULL")                                          # z. B. aus einer Datei importiert: nur Titel und Länge verbinden
    db.execute("DELETE FROM guide_auswahl")
    db.execute("INSERT INTO guide_auswahl(book,region,region_name,sports,min_stars,ts,gesehen) VALUES('Importiertes Buch','g:pfaelzerwald','Pfälzerwald','[\"hike\"]',4,1,'[]')")
    _tour("b", "Anderer Titel", T0 + 1, 5)
    n = cl.get("/api/guides/eigen/neu", params={"book": "Importiertes Buch"}).json()
    assert [x["tour"] for x in n["items"]] == ["b"]


def test_aktualisieren_ohne_kriterien_404(cl):
    db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES('Rother','1 A',?,3,100)", (json.dumps([[48, 11], [48.001, 11.001], [48.002, 11.002]]),))
    assert cl.get("/api/guides/eigen/neu?book=Rother").status_code == 404
    assert cl.get("/api/guides/eigen/auswahl?book=Rother").status_code == 404
    assert cl.post("/api/guides/eigen/hinzu", json={"book": "Rother", "tours": ["x"]}).status_code == 404


# ---------- Fotos der Tour ----------
def test_foto_auswahl_dialog_api(cl):
    _tour("a", "Eine", T0, 5, fotos=9, tmp=cl.tmp)
    _tour("b", "Andere", T0 + 1, 5, fotos=1, tmp=cl.tmp)
    _anlegen(cl, ["a", "b"])
    gid = db.one("SELECT id FROM guide_tours WHERE tour_id='a'")["id"]
    f = cl.get(f"/api/guides/tour/{gid}/fotos").json()
    assert f["verknuepft"] is True and f["max"] == 6 and len(f["fotos"]) == 9
    assert sum(1 for x in f["fotos"] if x["schon"]) == 6 and all(x["v"] for x in f["fotos"])
    frei = [x["id"] for x in f["fotos"] if not x["schon"]]
    # voll: ein siebtes Bild geht nicht, nichts wird verändert
    r = cl.post(f"/api/guides/tour/{gid}/bilder/fotos", json={"ids": frei[:1]})
    assert r.status_code == 409 and "6" in r.json()["detail"]
    # eines entfernen, dann ein anderes aus der Tour wählen
    bid = cl.get(f"/api/guides/tour/{gid}/info").json()["bilder"][2]["id"]
    assert cl.delete(f"/api/guides/bild/{bid}").status_code == 200
    r = cl.post(f"/api/guides/tour/{gid}/bilder/fotos", json={"ids": frei[:1]})
    assert r.status_code == 200 and len(r.json()["bilder"]) == 6
    # ein Foto einer anderen Tour wird abgelehnt
    fremd = db.one("SELECT id FROM photos WHERE tour_id='b'")["id"]
    assert cl.post(f"/api/guides/tour/{gid}/bilder/fotos", json={"ids": [fremd]}).status_code == 400
    assert cl.post(f"/api/guides/tour/{gid}/bilder/fotos", json={"ids": []}).status_code == 400
    # eine Buchtour ohne Verknüpfung hat keinen Foto-Dialog
    db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES('Rother','1 A',?,3,100)", (json.dumps([[48, 11], [48.001, 11.001], [48.002, 11.002]]),))
    g2 = db.one("SELECT id FROM guide_tours WHERE book='Rother'")["id"]
    assert cl.get(f"/api/guides/tour/{g2}/fotos").json() == {"fotos": [], "verknuepft": False, "max": 6}
    assert cl.post(f"/api/guides/tour/{g2}/bilder/fotos", json={"ids": [1]}).status_code == 400
    assert cl.get("/api/guides/tour/99999/fotos").status_code == 404


def test_foto_dialog_schon_dabei_verschwindet_mit_dem_bild(cl):
    _tour("a", "Eine", T0, 5, fotos=3, tmp=cl.tmp)
    _anlegen(cl, ["a"])
    gid = db.one("SELECT id FROM guide_tours")["id"]
    assert all(x["schon"] for x in cl.get(f"/api/guides/tour/{gid}/fotos").json()["fotos"])
    bid = cl.get(f"/api/guides/tour/{gid}/info").json()["bilder"][0]["id"]
    cl.delete(f"/api/guides/bild/{bid}")
    assert sum(1 for x in cl.get(f"/api/guides/tour/{gid}/fotos").json()["fotos"] if not x["schon"]) == 1


# ---------- Austausch ----------
def test_export_import_runde_mit_auswahl_beschreibung_bildern(cl, tmp_path):
    _tour("a", "Hauptrunde", T0, 5, note="Meine Notiz.", fotos=3, tmp=cl.tmp)
    _tour("b", "Nebenrunde", T0 + 9000, 4)
    _anlegen(cl, ["a", "b"], ordner="Eigene")
    d = cl.get("/api/guides/export?bilder=1").json()
    assert d["format"] == "tourentagebuch-wanderfuehrer" and d["version"] == 1
    b = d["buecher"][0]
    assert b["auswahl"]["region"] == "g:pfaelzerwald" and b["auswahl"]["regionName"] == "Pfälzerwald" and b["auswahl"]["sports"] == ["hike"] and b["auswahl"]["minSterne"] == 4
    assert len(b["auswahl"]["erstellt"]) == 10 and b["ordner"] == "Eigene"
    t = b["touren"][0]
    assert t["beschreibung"].endswith("Meine Notiz.") and len(t["bilder"]) == 3 and "gewandert" in t
    # in eine frische Datenbank importieren
    db.close_all()
    import shutil
    from app import config
    shutil.rmtree(config.DATA_DIR, ignore_errors=True)
    db.close_all()
    db.init()
    from app import auth
    auth.reset()
    c2 = _client()
    _setup(c2)
    from app import ctx
    ctx._uid.set(ctx.first_uid)
    raw = json.dumps(d)
    pv = c2.post("/api/guides/import/preview", content=raw)
    assert pv.status_code == 200 and pv.json()["neueBuecher"] == 1
    assert c2.post("/api/guides/import", content=raw).status_code == 200
    a = c2.get("/api/guides/eigen/auswahl", params={"book": b["name"]}).json()
    assert a["region"] == "g:pfaelzerwald" and a["sports"] == ["hike"] and a["min"] == 4 and a["regionName"] == "Pfälzerwald"
    g = db.one("SELECT id,beschr,beschr_edit,tour_id FROM guide_tours WHERE title='Hauptrunde'")
    assert g["beschr"].endswith("Meine Notiz.") and g["beschr_edit"] == 0 and g["tour_id"] is None
    assert len(c2.get(f"/api/guides/tour/{g['id']}/info").json()["bilder"]) == 3
    assert c2.get("/api/guides/progress").json()[0]["eigen"]["min"] == 4
    # ein zweiter Import überschreibt die Kriterien eines vorhandenen Buchs nie
    db.execute("UPDATE guide_auswahl SET min_stars=5")
    d["buecher"][0]["auswahl"]["minSterne"] = 2
    assert c2.post("/api/guides/import", content=json.dumps(d)).status_code == 200
    assert db.one("SELECT min_stars FROM guide_auswahl")["min_stars"] == 5
    # Aktualisieren funktioniert nach dem Import (Titel und Länge verbinden, ohne Verknüpfung)
    assert c2.get("/api/guides/eigen/neu", params={"book": b["name"]}).status_code == 200


def test_import_ungueltige_auswahl_wird_ignoriert_das_buch_kommt(cl):
    pts = {"la": [4800000, 100, 100], "lo": [1100000, 100, 100]}
    for a in ({"region": "<b>", "sports": ["hike"], "minSterne": 4}, "kaputt", {"region": "g:x", "sports": ["a b", 3], "minSterne": 99}):
        db.execute("DELETE FROM guide_tours"); db.execute("DELETE FROM guide_auswahl")
        d = {"format": "tourentagebuch-wanderfuehrer", "version": 1, "buecher": [{"name": "B", "auswahl": a, "touren": [{"title": "T", "km": 1.0, "pts": pts}]}]}
        assert cl.post("/api/guides/import", content=json.dumps(d)).status_code == 200
        assert db.one("SELECT COUNT(*) n FROM guide_tours")["n"] == 1
        r = db.one("SELECT region,sports,min_stars FROM guide_auswahl")
        if isinstance(a, dict) and a["region"] == "g:x":
            assert r["region"] == "g:x" and json.loads(r["sports"]) == [] and r["min_stars"] == 4        # ungültige Teile fallen auf die Vorgaben
        else:
            assert r is None


def test_buch_umbenennen_und_loeschen_nimmt_die_kriterien_mit(cl):
    _tour("a", "Eine", T0, 5)
    _anlegen(cl, ["a"])
    buch = "Beste Wandern – Pfälzerwald"
    assert cl.post("/api/guides/book/rename", json={"book": buch, "name": "Mein Buch"}).status_code == 200
    assert db.one("SELECT book FROM guide_auswahl")["book"] == "Mein Buch"
    assert cl.get("/api/guides/eigen/neu", params={"book": "Mein Buch"}).status_code == 200
    assert cl.delete("/api/guides/" + "book:Mein Buch").status_code == 200
    assert db.one("SELECT COUNT(*) n FROM guide_auswahl")["n"] == 0


def test_betrachter_darf_nicht_anlegen(cl):
    from app import main
    assert not main.VIEWER_GET.match("/api/guides/eigen/vorschlag")
    assert not main.VIEWER_GET.match("/api/guides/eigen/neu")
    assert not main.VIEWER_GET.match("/api/guides/tour/3/fotos")


# ---------- weitere Touren hinzufügen ----------
def test_weitere_touren_ausserhalb_der_kriterien_und_suche(cl):
    _tour("a", "Hauptrunde", T0, 5)
    _tour("w", "Schwache Runde", T0 + 1, 2, sport="racebike", lat=47.0, lng=11.0)
    _tour("n", "Unbewertet", T0 + 2)
    _tour("y", "Runde ohne Strecke", T0 + 3, 5, track=False)
    s = cl.get("/api/guides/eigen/suche", params={"q": "runde"}).json()["items"]
    assert [x["tour"] for x in s] == ["a", "w"]                                               # Name enthält „runde“, mit Strecke, beste Bewertung zuerst
    assert [x["tour"] for x in cl.get("/api/guides/eigen/suche").json()["items"]] == ["a", "w", "n"]
    assert cl.get("/api/guides/eigen/suche", params={"q": "RUNDE", "limit": 1}).json()["items"][0]["tour"] == "a"
    assert [x["tour"] for x in cl.get("/api/guides/eigen/suche", params={"q": "unbew"}).json()["items"]] == ["n"]
    r = _anlegen(cl, ["n", "w", "a", "n"])
    assert r.status_code == 200 and r.json()["touren"] == 3
    assert [x["title"] for x in db.query("SELECT title FROM guide_tours ORDER BY id")] == ["Hauptrunde", "Schwache Runde", "Unbewertet"]
    assert "Bewertung" not in db.one("SELECT beschr FROM guide_tours WHERE tour_id='n'")["beschr"]       # ohne Bewertung keine Bewertungszeile
