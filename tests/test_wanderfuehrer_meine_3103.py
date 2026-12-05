"""3.103.0 – Wanderführer: eigene Bewertung und Notiz je Buchtour, Buch und Tour im Vergleich (Soll-Ist), Einkehr-Liste.
Geprüft: eigene Felder ohne Verknüpfung (Speichern, Grenzen, Fortschrittsliste, Suche), Verknüpfung (Tour gilt, eigene Felder bleiben unberührt), Austauschformat
(optionale Felder meineSterne/meineNotiz, Export/Import-Runde, Import füllt nur Leeres, alte Dateien weiter lesbar), Lesen der Buchwerte (nur Eindeutiges), Abweichung in %,
Einkehr-Abschnitte (mehrere Bücher, Platzhalter fallen weg), Betrachter schreibt nicht."""
import json

import pytest

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client, _datei, _line, _packe, _post, _setup
from app import db, routes, wf_meine

T0 = 1_700_000_000


@pytest.fixture
def cl(tmp_path):
    from app import ctx
    c = _client()
    _setup(c)
    tok = ctx._uid.set(ctx.first_uid)
    yield c
    ctx._uid.reset(tok)


def _buch(book="Testbuch", titel=("Alpha", "Beta"), texte=None, lat=47.5):
    ids = []
    for i, t in enumerate(titel):
        txt = (texte or {}).get(t)
        ids.append(db.execute("INSERT INTO guide_tours(book,title,pts,km,up,beschr,beschr_orig,beschr_edit) VALUES(?,?,?,?,?,?,?,0)",
                              (book, t, json.dumps(_line(lat + i * 0.05, 11.0, 80)), 8.0, 250, txt, txt)))
    return ids


def _tour(tid, lat, name="Gelaufen", dist=9000, up=310, dur=9000, stars=None, note=None):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, name, "hike", T0, T0 + dur, dist, dur, up, up, lat, 11.0, "x", "komoot"))
    routes.store(tid, [(lat + j * 0.0005, 11.0 + j * 0.0004, 500 + j, j * 30000) for j in range(80)])
    if stars:
        db.execute("INSERT INTO tour_rating(id,stars) VALUES(?,?)", (tid, stars))
    if note:
        db.execute("INSERT INTO tour_notes(id,note) VALUES(?,?)", (tid, note))


def _prog(c):
    return {t["title"]: t for b in c.get("/api/guides/progress").json() for t in b["tours"]}


# ---------- Buchwerte aus dem Text ----------
def test_buchwerte_nur_eindeutiges():
    hiw = "Länge: 8,0 km | Aufstieg: 137 m | Abstieg: 135 m\n\nHINWEISE\n- Länge laut Website 8,04 km, ca. 2:15 h.\n\nBROSCHÜRE\nNr.: 7 | Weglänge 8,1 km | Gehzeit 2 Std. 15 Min. | An-/Abstieg 81 m"
    assert wf_meine.buchwerte(hiw) == {"km": 8.0, "up": 137.0, "dauer": 8100}          # Website, Broschüre und GPX liegen innerhalb von 6 % beieinander; „An-/Abstieg“ ist keine Aufstiegsangabe
    saar = "Länge: 11,2 km | Gehzeit: k. A. | Aufstieg: 363 m\nLänge: 10,7 km\nGehzeit: ca. 4 Stunden\nBroschüre: Länge 10,7 km | Laufzeit 4 h |\nHöhenmeter 363 m"
    assert wf_meine.buchwerte(saar) == {"km": 11.2, "up": 363.0, "dauer": 14400}
    assert wf_meine.buchwerte("Länge: 8 km\nSpäter: Länge: 15 km") == {"km": None, "up": None, "dauer": None}   # widersprüchlich = nicht sicher
    assert wf_meine.buchwerte("Gehzeit: 3.30 Std.")["dauer"] is None                                           # 3.30 kann 3,3 h oder 3:30 h heißen
    assert wf_meine.buchwerte("Gehzeit 3,5 h")["dauer"] == 12600
    assert wf_meine.buchwerte("Dauer: 45 min")["dauer"] == 2700
    assert wf_meine.buchwerte("Dauer: 1:60 h")["dauer"] is None
    assert wf_meine.buchwerte("Die Länge der Tour ist lang. Aufstieg steil. Dauer unbekannt.") == {"km": None, "up": None, "dauer": None}
    assert wf_meine.buchwerte("Länge: 0,1 km")["km"] is None and wf_meine.buchwerte("") == {"km": None, "up": None, "dauer": None}
    assert wf_meine.buchwerte("Höhenmeter: 1.250 m")["up"] == 1250.0


def test_abweichung_in_prozent():
    assert wf_meine.abweichung(8.2, 9.0) == 10 and wf_meine.abweichung(250, 310) == 24 and wf_meine.abweichung(10, 9) == -10 and wf_meine.abweichung(10, 10) == 0
    assert wf_meine.abweichung(None, 9) is None and wf_meine.abweichung(0, 9) is None and wf_meine.abweichung(5, None) is None


# ---------- eigene Bewertung und Notiz ohne Verknüpfung ----------
def test_eigene_felder_ohne_verknuepfung(cl):
    a, b = _buch()
    assert cl.get(f"/api/guides/tour/{a}/meine").json() == {"id": a, "tour": None, "tourName": "", "sterne": 0, "notiz": "", "max": 1000}
    r = _post(cl, f"/api/guides/tour/{a}/meine", {"stars": 4, "note": "Parkplatz  früh voll\r\n\r\n\r\nBus 7 fährt"})
    assert r.status_code == 200 and r.json()["sterne"] == 4 and r.json()["notiz"] == "Parkplatz  früh voll\n\nBus 7 fährt"
    p = _prog(cl)
    assert p["Alpha"]["ms"] == 4 and p["Alpha"]["mn"] == 1 and p["Beta"]["ms"] == 0 and p["Beta"]["mn"] == 0
    # nur ein Feld ändern: das andere bleibt
    assert _post(cl, f"/api/guides/tour/{a}/meine", {"stars": 0}).json()["notiz"].startswith("Parkplatz")
    assert _post(cl, f"/api/guides/tour/{a}/meine", {"note": ""}).json() == {"id": a, "tour": None, "tourName": "", "sterne": 0, "notiz": "", "max": 1000}
    assert db.one("SELECT my_stars,my_note FROM guide_tours WHERE id=?", (a,)) == {"my_stars": None, "my_note": None}
    # Grenzen
    for bad in (6, -1, "x"):
        assert _post(cl, f"/api/guides/tour/{a}/meine", {"stars": bad}).status_code == 400
    assert _post(cl, f"/api/guides/tour/{a}/meine", {"note": "x" * 1001}).status_code == 413
    assert _post(cl, f"/api/guides/tour/{a}/meine", {"note": 5}).status_code == 400
    assert _post(cl, "/api/guides/tour/99999/meine", {"stars": 3}).status_code == 404
    assert cl.get("/api/guides/tour/99999/meine").status_code == 404


def test_buchtext_bleibt_getrennt(cl):
    a, _b = _buch(texte={"Alpha": "Länge: 8 km\n\nTIPPS\n- Aussicht"})
    _post(cl, f"/api/guides/tour/{a}/meine", {"stars": 5, "note": "Meine Notiz"})
    inf = cl.get(f"/api/guides/tour/{a}/info").json()
    assert "Meine Notiz" not in inf["text"] and inf["geaendert"] is False and inf["sollIst"] == []        # nicht verknüpft: kein Vergleich
    assert db.one("SELECT beschr FROM guide_tours WHERE id=?", (a,))["beschr"].startswith("Länge: 8 km")


def test_suche_findet_notiz_eigene_und_der_tour(cl):
    a, b = _buch(texte={"Alpha": "Schöne Aussicht am Gipfel"})
    _post(cl, f"/api/guides/tour/{b}/meine", {"note": "Parkplatz früh voll"})
    r = cl.get("/api/guides/search?q=parkplatz").json()
    assert r["ids"] == [b] and r["notiz"] == [b] and r["beschr"] == []
    r = cl.get("/api/guides/search?q=Aussicht").json()
    assert r["ids"] == [a] and r["beschr"] == [a] and r["notiz"] == []
    assert cl.get("/api/guides/search?q=p").json() == {"ids": [], "beschr": [], "notiz": []}
    # Notiz einer verknüpften Tour wird gefunden (nicht die versteckte eigene)
    _tour("t1", 47.5, note="Brunnen am Wegrand")
    db.execute("UPDATE guide_tours SET tour_id='t1' WHERE id=?", (a,))
    db.execute("UPDATE guide_tours SET my_note='Versteckt' WHERE id=?", (a,))
    assert cl.get("/api/guides/search?q=brunnen").json()["notiz"] == [a]
    assert cl.get("/api/guides/search?q=versteckt").json()["notiz"] == []


# ---------- mit Verknüpfung gilt die Tour ----------
def test_verknuepfte_tour_gilt_und_eigene_felder_bleiben(cl):
    a, b = _buch()
    _tour("t1", 47.5, name="Alpha gelaufen", stars=3, note="Notiz der Tour")        # Strecke deckt Buchtour „Alpha“ ab (Abgleich)
    db.execute("UPDATE guide_tours SET my_stars=2, my_note='eigene' WHERE id=?", (a,))
    m = cl.get(f"/api/guides/tour/{a}/meine").json()
    assert m["tour"] == "t1" and m["tourName"] == "Alpha gelaufen" and m["sterne"] == 3 and m["notiz"] == "Notiz der Tour" and m["max"] > 1000
    p = _prog(cl)["Alpha"]
    assert p["tour"] == "t1" and p["ms"] == 3 and p["mn"] == 1
    r = _post(cl, f"/api/guides/tour/{a}/meine", {"stars": 5, "note": "Neu in der Tour"}).json()
    assert r["sterne"] == 5 and r["notiz"] == "Neu in der Tour"
    assert db.one("SELECT stars FROM tour_rating WHERE id='t1'")["stars"] == 5
    assert db.one("SELECT note FROM tour_notes WHERE id='t1'")["note"] == "Neu in der Tour"
    assert db.one("SELECT my_stars,my_note FROM guide_tours WHERE id=?", (a,)) == {"my_stars": 2, "my_note": "eigene"}      # unverändert gespeichert
    _post(cl, f"/api/guides/tour/{a}/meine", {"stars": 0, "note": ""})
    assert db.one("SELECT 1 x FROM tour_rating WHERE id='t1'") is None and db.one("SELECT 1 x FROM tour_notes WHERE id='t1'") is None
    assert _prog(cl)["Alpha"]["ms"] == 0 and _prog(cl)["Alpha"]["mn"] == 0                                                # Tour ohne Bewertung: die Zeile zeigt keine (nicht die versteckte eigene)
    # die zweite Buchtour hat keine Tour und behält ihre eigenen Felder
    _post(cl, f"/api/guides/tour/{b}/meine", {"stars": 1})
    assert _prog(cl)["Beta"]["ms"] == 1


def test_eigener_wanderfuehrer_rueckfall_ueber_tour_id(cl):
    a, _b = _buch()
    _tour("zz", 10.0, name="Ganz woanders", stars=4)
    db.execute("UPDATE guide_tours SET tour_id='zz' WHERE id=?", (a,))
    assert cl.get(f"/api/guides/tour/{a}/meine").json()["tour"] == "zz" and _prog(cl)["Alpha"]["ms"] == 4


# ---------- Soll-Ist ----------
def test_soll_ist_nur_mit_tour_und_sicheren_werten(cl):
    txt = "01 – Alpha\nLänge: 8,2 km | Aufstieg: 250 m\nGehzeit: 2:30 h\n\nTIPPS\n- nett"
    a, b = _buch(texte={"Alpha": txt, "Beta": "Länge: 8 km\nLänge: 20 km"})
    assert cl.get(f"/api/guides/tour/{a}/info").json()["sollIst"] == []              # noch nicht gelaufen
    _tour("t1", 47.5)                                                                # 9,0 km, 310 m, 2:30 h
    si = cl.get(f"/api/guides/tour/{a}/info").json()["sollIst"]
    assert si == [{"k": "km", "buch": 8.2, "echt": 9.0, "abw": 10}, {"k": "up", "buch": 250.0, "echt": 310, "abw": 24}, {"k": "dauer", "buch": 9000, "echt": 9000, "abw": 0}]
    _tour("t2", 47.55, name="Beta gelaufen")
    assert cl.get(f"/api/guides/tour/{b}/info").json()["sollIst"] == []              # widersprüchliche Angabe: nichts zeigen
    # nur Anzeige: nichts an Tour, Buchtour oder Beschreibung geändert
    assert db.one("SELECT dist_m,up_m,dur_s FROM tours WHERE id='t1'") == {"dist_m": 9000, "up_m": 310, "dur_s": 9000}
    assert db.one("SELECT beschr,my_stars FROM guide_tours WHERE id=?", (a,)) == {"beschr": txt, "my_stars": None}


def test_soll_ist_nicht_im_eigenen_wanderfuehrer(cl):
    txt = "Strecke: 8,2 km\nAufstieg: 250 m"
    a, _b = _buch(texte={"Alpha": txt})
    _tour("t1", 47.5)
    db.execute("UPDATE guide_tours SET tour_id='t1' WHERE id=?", (a,))
    assert cl.get(f"/api/guides/tour/{a}/info").json()["sollIst"] == []              # der Text nennt hier die eigenen Werte
    db.execute("UPDATE guide_tours SET tour_id=NULL WHERE id=?", (a,))
    assert len(cl.get(f"/api/guides/tour/{a}/info").json()["sollIst"]) == 2
    db.execute("INSERT INTO guide_auswahl(book,region,region_name,sports,min_stars,ts,gesehen) VALUES('Testbuch','','','[]',4,1,'[]')")
    assert cl.get(f"/api/guides/tour/{a}/info").json()["sollIst"] == []              # Buch mit Auswahlkriterien = Buch aus eigenen Touren


# ---------- Einkehr ----------
def test_einkehr_liste_ueber_alle_buecher(cl):
    t1 = "Länge: 8 km\n\nEINKEHR UND RAST LAUT WEBSITE\n- Waldwirt\n- Weinstube\n\nEINKEHR UND VINOTHEKEN (laut Broschüre)\n- Böhm, Tel. 123\n\nTIPPS\n- Rastplätze mit Aussicht"
    t2 = "EINKEHR / GASTGEBER AM WEG (laut Broschüre)\n- Gasthaus Rebstock, Hirzenach\n\nQUELLEN\nEinkehr: egal"
    t3 = "TIPPS\n- Einkehr: keine genannt.\n\nEINKEHR UND RAST\n- Einkehr: nicht angegeben."
    _buch("Buch A", ("Eins",), {"Eins": t1})
    _buch("Buch B", ("Zwei", "Drei", "Vier"), {"Zwei": t2, "Drei": t3, "Vier": None}, lat=48.5)
    cl.post("/api/guides/folders/move", json={"books": ["Buch B"], "folder": "Rhein"})
    e = cl.get("/api/guides/einkehr").json()["eintraege"]
    assert [(x["book"], x["title"]) for x in e] == [("Buch A", "Eins"), ("Buch B", "Zwei")]          # „Drei“ hat nur Platzhalter, „Vier“ keinen Text
    assert e[0]["ordner"] == "" and e[1]["ordner"] == "Rhein"
    assert [a["titel"] for a in e[0]["abschnitte"]] == ["Einkehr und Rast laut Website", "Einkehr und Vinotheken (laut Broschüre)"]
    assert e[0]["abschnitte"][0]["text"] == "- Waldwirt\n- Weinstube" and "Rastplätze" not in json.dumps(e)         # nur Abschnitte „Einkehr …“, nicht „Tipps“
    assert e[1]["abschnitte"][0]["text"] == "- Gasthaus Rebstock, Hirzenach" and len(e[1]["abschnitte"]) == 1      # „Quellen“ zählt nicht


def test_einkehr_liste_leer(cl):
    assert cl.get("/api/guides/einkehr").json() == {"eintraege": []}


# ---------- Austauschformat ----------
def _datei_mit(book, touren):
    return _datei([{"id": "abc123", "name": book, "touren": [dict({"id": f"t{i}", "ord": i, "title": t, "km": 3.0 + i, "up": 300, "f": "", "pts": _packe(_line(47.5 + i * 0.03, 9.0))}, **extra)
                                                           for i, (t, extra) in enumerate(touren)]}])


def test_export_import_runde_und_nur_leeres(cl):
    a, b = _buch()
    _post(cl, f"/api/guides/tour/{a}/meine", {"stars": 4, "note": "Parkplatz früh voll"})
    d = cl.get("/api/guides/export").json()
    t = {x["title"]: x for x in d["buecher"][0]["touren"]}
    assert t["Alpha"]["meineSterne"] == 4 and t["Alpha"]["meineNotiz"] == "Parkplatz früh voll"
    assert "meineSterne" not in t["Beta"] and "meineNotiz" not in t["Beta"] and d["version"] == 1                # optionale Felder, Version bleibt 1
    # in eine leere Datenbank importieren: Felder kommen mit
    db.execute("DELETE FROM guide_tours")
    r = _post(cl, "/api/guides/import", d).json()
    assert r["meine"] == 1 and r["neueBuecher"] == 1
    p = _prog(cl)
    assert p["Alpha"]["ms"] == 4 and p["Alpha"]["mn"] == 1 and p["Beta"]["ms"] == 0
    # noch einmal: nichts Neues, nichts überschrieben
    _post(cl, f"/api/guides/tour/{p['Alpha']['id']}/meine", {"stars": 2, "note": "anders"})
    assert _post(cl, "/api/guides/import/preview", d).json()["meine"] == 0
    r = _post(cl, "/api/guides/import", d).json()
    assert r["meine"] == 0
    m = cl.get(f"/api/guides/tour/{p['Alpha']['id']}/meine").json()
    assert m["sterne"] == 2 and m["notiz"] == "anders"


def test_import_fuellt_vorhandene_buchtour_nur_wo_leer(cl):
    _buch("Testbuch", ("Alpha", "Beta"))
    a = db.one("SELECT id FROM guide_tours WHERE title='Alpha'")["id"]
    b = db.one("SELECT id FROM guide_tours WHERE title='Beta'")["id"]
    db.execute("UPDATE guide_tours SET my_stars=3 WHERE id=?", (b,))
    d = _datei([{"id": "x", "name": "Testbuch", "touren": [
        {"id": "t0", "ord": 0, "title": "Alpha", "km": 8.0, "up": 250, "f": "", "pts": _packe(_line(47.5, 11.0, 80)), "meineSterne": 5, "meineNotiz": "Aus Datei"},
        {"id": "t1", "ord": 1, "title": "Beta", "km": 8.0, "up": 250, "f": "", "pts": _packe(_line(47.55, 11.0, 80)), "meineSterne": 1, "meineNotiz": "Beta-Notiz"}]}])
    pv = _post(cl, "/api/guides/import/preview", d).json()
    assert pv["meine"] == 2 and pv["schon"] == 2
    _post(cl, "/api/guides/import", d)
    assert db.one("SELECT my_stars,my_note FROM guide_tours WHERE id=?", (a,)) == {"my_stars": 5, "my_note": "Aus Datei"}
    assert db.one("SELECT my_stars,my_note FROM guide_tours WHERE id=?", (b,)) == {"my_stars": 3, "my_note": "Beta-Notiz"}      # Sterne vorhanden: bleiben; Notiz war leer: gefüllt
    # eine zweite Runde ändert nichts mehr
    assert _post(cl, "/api/guides/import/preview", d).json()["meine"] == 0


def test_import_ungueltige_und_fehlende_felder(cl):
    d = _datei_mit("Neu", [("Eins", {"meineSterne": 9, "meineNotiz": 5}), ("Zwei", {"meineSterne": "4", "meineNotiz": "  \n "}), ("Drei", {"meineSterne": True}), ("Vier", {}), ("Fünf", {"meineSterne": 2, "meineNotiz": "x" * 5000})])
    r = _post(cl, "/api/guides/import", d).json()
    assert r["neueBuecher"] == 1 and r["meine"] == 1 and r["defekt"] == 0
    rows = {x["title"]: x for x in db.query("SELECT title,my_stars,my_note FROM guide_tours")}
    assert all(rows[t]["my_stars"] is None and rows[t]["my_note"] is None for t in ("Eins", "Zwei", "Drei", "Vier"))
    assert rows["Fünf"]["my_stars"] == 2 and len(rows["Fünf"]["my_note"]) == wf_meine.NOTIZ_MAX


def test_alte_datei_ohne_felder_bleibt_lesbar(cl):
    d = _datei_mit("Alt", [("Eins", {}), ("Zwei", {})])
    r = _post(cl, "/api/guides/import", d).json()
    assert r["neueBuecher"] == 1 and r["meine"] == 0
    assert all(x["ms"] == 0 and x["mn"] == 0 for x in _prog(cl).values())


# ---------- Rechte, Migration ----------
def test_betrachter_darf_lesen_nicht_schreiben(cl):
    a, _b = _buch()
    cl.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"})
    from tests.test_wanderfuehrer_373 import _client as neu
    v = neu()
    assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
    assert v.get("/api/guides/einkehr").status_code == 200
    assert v.get(f"/api/guides/tour/{a}/meine").status_code == 200
    assert v.post(f"/api/guides/tour/{a}/meine", json={"stars": 5}).status_code == 403


def test_spalten_vorhanden_alte_datenbank_wird_ergaenzt():
    cols = {r["name"] for r in db.query("PRAGMA table_info(guide_tours)")}
    assert {"my_stars", "my_note", "beschr"} <= cols
