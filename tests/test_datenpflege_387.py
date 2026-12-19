"""3.87.0 Datenpflege-Sammelseite (API): Zählungen ohne Strecken zu lesen, Strecken prüfen (gespeichert, nur bei Änderung neu), Vorschau, Beheben (Ausreißer, Höhe, Orte),
Abbruch, Protokoll, Rückgängig (nur was noch genau die Korrektur des Laufs ist), nie Löschen. Alle Daten sind konstruiert (Gelände = Formel, Ortssuche = Attrappe, kein Netz)."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_geraetequalitaet import dem, _line, _local, T0  # noqa: F401,E402
from tests.test_messwerte import _client  # noqa: E402
from app import datenpflege as dp, db, elev, jobs, routes, tracks, trackfix  # noqa: E402


def _wait():
    for _ in range(1200):
        if not jobs.get_state()["running"]:
            return
        time.sleep(0.05)
    raise AssertionError("Job läuft zu lange")


def _tour(tid, n=300, jump=None, dist=3000, up=None, start=None, geo=False):
    """Lokale Tour mit GPX und gespeicherter Strecke; jump = Index eines Ausreißers (5,5 km daneben)."""
    pts = _line(n, jump_at=jump)
    start = start or (T0 + int(tid[1:] or 0) * 100000 if tid[1:].isdigit() else T0)
    pts = [(la, lo, el, t - T0 + start) for la, lo, el, t in pts]
    _local(tid, pts, dist=dist, start=start)
    routes.store(tid, [(la, lo, el, (t - pts[0][3]) * 1000) for la, lo, el, t in pts])
    if geo:
        db.execute("UPDATE tours SET lat=?, lng=? WHERE id=?", (pts[0][0], pts[0][1], tid))
    if up is not None:
        db.execute("UPDATE tours SET up_m=? WHERE id=?", (up, tid))
    return pts


def _get(c, kat=None):
    j = c.get("/api/datenpflege").json()
    return j if kat is None else next(k for k in j["kategorien"] if k["id"] == kat)


def _pruefen(c):
    assert c.post("/api/datenpflege/pruefen").status_code == 200
    _wait()


def _beheben(c, kats=None):
    r = c.post("/api/datenpflege/beheben", json={"kategorien": kats} if kats else {})
    assert r.status_code == 200, r.text
    _wait()
    return r.json()["batch"]


def _tour_row(tid):
    return db.one("SELECT * FROM tours WHERE id=?", (tid,))


# ---------------------------------------------------------------- Zählungen
def test_zaehlung_liest_keine_strecke(monkeypatch):
    c = _client()
    _tour("t1", jump=100); _tour("t2")
    db.execute("UPDATE tours SET name='Tour 05.07.2026' WHERE id='t2'")
    db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,lat,lng) VALUES('a.jpg',1,1,1,NULL,NULL,NULL),('b.jpg',1,1,2,'t1',46.0,8.0)")

    def boom(*a, **k):
        raise AssertionError("Strecke gelesen")
    monkeypatch.setattr(trackfix, "_load", boom)
    monkeypatch.setattr(tracks, "points_from_gpx", boom)
    monkeypatch.setattr(routes, "load", boom)
    j = _get(c)
    z = {k["id"]: k["n"] for k in j["kategorien"]}
    assert z["namen"] == 1 and z["fotos_ohne_tour"] == 1 and z["fotos_ohne_ort"] == 1 and z["ohne_strecke"] == 0
    assert z["ausreisser"] == 0 and j["ungeprueft"] == 2 and j["zuletzt"] is None          # noch nie geprüft: ehrlich „nicht geprüft“, nicht „0 Ausreißer“
    assert [k["id"] for k in j["kategorien"] if k["fix"]] == ["ausreisser", "hoehe", "region"]


def test_pruefen_speichert_und_rechnet_nur_bei_aenderung_neu(monkeypatch):
    c = _client()
    _tour("t1", jump=100); _tour("t2")
    _pruefen(c)
    j = _get(c)
    assert next(k for k in j["kategorien"] if k["id"] == "ausreisser")["n"] == 1 and j["ungeprueft"] == 0 and j["zuletzt"] >= int(time.time()) - 5
    ls = c.get("/api/datenpflege/liste/ausreisser").json()
    assert [t["id"] for t in ls["touren"]] == ["t1"] and ls["touren"][0]["n"] == 1 and ls["n"] == 1
    calls = []
    real = trackfix.outliers
    monkeypatch.setattr(trackfix, "outliers", lambda tid: (calls.append(tid), real(tid))[1])
    _pruefen(c)
    assert calls == []                                                                     # nichts geändert: nichts neu gelesen
    time.sleep(1.1)
    tracks.gpx_file("t2").write_text(tracks.gpx_file("t2").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    _pruefen(c)
    assert calls == ["t2"]


def test_neue_tour_zaehlt_als_nicht_geprueft():
    c = _client()
    _tour("t1")
    _pruefen(c)
    _tour("t2", start=T0 + 999999)
    assert _get(c)["ungeprueft"] == 1


def test_listen_der_anderen_kategorien_und_unbekannte():
    c = _client()
    _tour("t1"); _tour("t2", start=T0 + 100)
    db.execute("UPDATE tours SET name='Tour 05.07.2026' WHERE id='t2'")
    ls = c.get("/api/datenpflege/liste/namen").json()
    assert [t["id"] for t in ls["touren"]] == ["t2"]
    assert c.get("/api/datenpflege/liste/fotos_ohne_tour").status_code == 404 and c.get("/api/datenpflege/liste/gibtsnicht").status_code == 404


# ---------------------------------------------------------------- 3.96.0: eine Seite, eine Zahl je Prüfung, Detailansichten
def test_3960_eine_zahl_je_pruefung_auch_fuer_die_alte_schnittstelle():
    c = _client()
    _tour("t1", start=T0 + 60); _tour("t2", start=T0 + 100)                   # gleiche Zeit, gleiche Länge: EIN Paar möglicher doppelter Touren
    _tour("t3", up=5000, start=T0 + 500000)                                   # auffällige Höhe (einfache Regel)
    _tour("t4", dist=200, start=T0 + 900000)                                  # Fehlaufzeichnung: unplausibel
    db.execute("UPDATE tours SET name='Tour 05.07.2026' WHERE id='t3'")
    j = _get(c)
    z = {k["id"]: k["n"] for k in j["kategorien"]}
    assert z["duplikate"] == 1 and z["hoehe"] == 1 and z["unplausibel"] == 1 and z["namen"] == 1          # doppelte Touren zählen als Paare (nicht 2 beteiligte Touren)
    assert j["vorschlaege"] == sum(k["n"] for k in j["kategorien"] if not k.get("info")) and j["touren"] == 4 and j["ohne_fotos"] == 4
    assert all(k["link"] is None for k in j["kategorien"] if k["liste"])      # kein Verweis mehr auf eine zweite Seite (#/check)
    assert j["werkzeuge"] == {"ausgeblendet": 0, "still": 0, "laeufe": 0}
    alt = c.get("/api/check").json()                                          # alte Clients: dieselben Erkennungen, dieselben Zahlen
    assert len(alt["duplicates"]) == z["duplikate"] and [t["id"] for t in alt["suspicious"]] == ["t3"] == [t["id"] for t in c.get("/api/datenpflege/liste/hoehe").json()["touren"]]
    assert len(alt["implausible"]) == z["unplausibel"] and len(alt["default_names"]) == z["namen"]
    assert alt["gaps"]["no_route"] == z["ohne_strecke"] and alt["gaps"]["no_region"] == z["region"] and alt["total"] == j["touren"] and alt["gaps"]["no_photos"] == j["ohne_fotos"]


def test_3960_hoehe_der_uhren_zaehlt_auch_in_der_alten_schnittstelle(monkeypatch):
    """Vor 3.96.0 kannte /api/check nur die einfache Regel; jetzt gilt überall die Erkennung der Datenpflege (einfache Regel plus offene Höhen-Auffälligkeiten der Uhren)."""
    c = _client()
    _tour("t1"); _tour("t2", start=T0 + 500000)
    monkeypatch.setattr(dp, "hoehe_lage", lambda tours=None: {"behebbar": ["t2"], "nicht": [], "geprueft": []})
    assert [t["id"] for t in c.get("/api/check").json()["suspicious"]] == ["t2"]
    assert _get(c, "hoehe")["n"] == 1


def test_3960_detailansichten_liefern_was_die_einzelaktionen_brauchen():
    c = _client()
    _tour("t1", start=T0 + 60); _tour("t2", start=T0 + 100)
    _tour("t4", dist=200, start=T0 + 900000)
    db.execute("UPDATE tours SET name='Tour 05.07.2026' WHERE id='t4'")
    d = c.get("/api/datenpflege/liste/duplikate").json()
    assert d["n"] == 1 and len(d["paare"]) == 1 and {d["paare"][0]["a"]["id"], d["paare"][0]["b"]["id"]} == {"t1", "t2"}
    assert all(set(x) >= {"id", "name", "ts", "km", "local", "on_komoot"} for x in (d["paare"][0]["a"], d["paare"][0]["b"]))
    u = c.get("/api/datenpflege/liste/unplausibel").json()
    assert u["n"] == 1 and u["touren"][0]["id"] == "t4" and "Fehlaufzeichnung" in u["touren"][0]["why"]
    assert set(u["touren"][0]) >= {"name", "sport", "ts", "km", "why", "suggest", "local", "on_komoot", "diag"} and isinstance(u["touren"][0]["diag"], list)
    n = c.get("/api/datenpflege/liste/namen").json()
    assert [(t["id"], t["sport"]) for t in n["touren"]] == [("t4", "hike")]
    # Ausblenden: aus der Liste, im Werkzeug „Ausgeblendete Touren“; wieder einblenden stellt den Stand her
    assert c.post("/api/tours/t4/hide", json={"hide": True}).status_code == 200
    j = _get(c)
    assert _get(c, "unplausibel")["n"] == 0 and j["werkzeuge"]["ausgeblendet"] == 1 and j["touren"] == 2
    aus = c.get("/api/datenpflege/ausgeblendet").json()["touren"]
    assert [(t["id"], t["name"], t["km"]) for t in aus] == [("t4", "Tour 05.07.2026", 0.2)]
    assert c.post("/api/tours/t4/hide", json={"hide": False}).status_code == 200
    assert _get(c, "unplausibel")["n"] == 1 and c.get("/api/datenpflege/ausgeblendet").json()["touren"] == []
    # eine nur hier gelöschte Komoot-Tour ist keine ausgeblendete Tour
    db.execute("INSERT INTO tour_hidden(id,js,ts) VALUES('k9', ?, 1)", ('{"name": "Weg", "deleted": 1}',))
    assert c.get("/api/datenpflege/ausgeblendet").json()["touren"] == [] and _get(c)["werkzeuge"]["ausgeblendet"] == 0


def test_3960_alle_hoehen_korrigieren_als_auftrag_nur_fuer_die_hoehe(dem):
    """„Alle n korrigieren“ in der Detailansicht der Höhe: derselbe Auftrag wie „Alles Sinnvolle beheben“, nur für eine Kategorie (Protokoll, rückgängig)."""
    c = _client()
    _tour("t1", jump=100); _tour("t2", up=5000, start=T0 + 500000)
    _pruefen(c)
    assert _get(c, "ausreisser")["n"] == 1 and _get(c, "hoehe")["n"] == 1
    b = _beheben(c, ["hoehe"])
    assert _get(c, "hoehe")["n"] == 0 and _get(c, "ausreisser")["n"] == 1    # die Ausreißer bleiben unberührt
    p = _get(c)["protokoll"][0]
    assert p["batch"] == b and p["hoehe"] == 1 and p["ausreisser"] == 0 and p["kann_zurueck"]
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": b}).json()["zurueck"] == 1
    assert _get(c, "hoehe")["n"] == 1


# ---------------------------------------------------------------- Beheben
def test_beheben_ausreisser_vorschau_protokoll_und_rueckgaengig():
    c = _client()
    _tour("t1", jump=100); _tour("t2", jump=150, start=T0 + 100000); _tour("t3", start=T0 + 200000)
    _pruefen(c)
    v = c.get("/api/datenpflege/vorschau").json()
    assert v["massnahmen"] == [{"id": "ausreisser", "n": 2, "jetzt": 2, "rest": 0, "netz": False, "rueckgaengig": True}] and v["ungeprueft"] == 0
    vor = {t: dict(_tour_row(t)) for t in ("t1", "t2", "t3")}
    ntour = db.one("SELECT COUNT(*) n FROM tours")["n"]
    batch = _beheben(c)
    assert _get(c, "ausreisser")["n"] == 0
    for t in ("t1", "t2"):
        assert db.one("SELECT 1 x FROM track_fix WHERE id=?", (t,)) and trackfix.orig_gpx(t).exists()      # Original bleibt
        assert _tour_row(t)["dist_m"] < vor[t]["dist_m"]
    assert _tour_row("t3") == vor["t3"] and db.one("SELECT COUNT(*) n FROM tours")["n"] == ntour             # unauffällige Tour unberührt, nichts gelöscht
    p = _get(c)["protokoll"][0]
    assert p["batch"] == batch and p["angepasst"] == 2 and p["ausreisser"] == 2 and p["kann_zurueck"] and not p["abgebrochen"]
    assert any("2 Touren angepasst" in ln for ln in jobs.snapshot()["log"])
    r = c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json()
    assert r == {"zurueck": 2, "geaendert": 0}
    for t in ("t1", "t2"):
        assert not db.one("SELECT 1 x FROM track_fix WHERE id=?", (t,)) and _tour_row(t)["dist_m"] == vor[t]["dist_m"] and _tour_row(t)["up_m"] == vor[t]["up_m"]
    assert _get(c, "ausreisser")["n"] == 2 and not _get(c)["protokoll"][0]["kann_zurueck"]               # Prüfergebnis gilt wieder, ohne neu zu lesen
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).status_code == 404


def test_rueckgaengig_laesst_von_hand_geaenderte_unberuehrt():
    c = _client()
    _tour("t1", jump=100); _tour("t2", jump=150, start=T0 + 100000)
    _pruefen(c)
    batch = _beheben(c)
    assert c.post("/api/tours/t1/trackfix-restore").json() == {"ok": True}                                 # von Hand zurückgenommen
    r = c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json()
    assert r == {"zurueck": 1, "geaendert": 1}
    assert not db.one("SELECT 1 x FROM track_fix WHERE id='t2'")


def test_beheben_hoehe_mit_geländemodell_und_rueckgaengig(dem):
    c = _client()
    _tour("t1", dist=5000, up=2000); _tour("t2", start=T0 + 100000)
    j = _get(c)
    assert next(k for k in j["kategorien"] if k["id"] == "hoehe")["n"] == 1                                # aus Spalten, ohne Strecke
    v = c.get("/api/datenpflege/vorschau").json()["massnahmen"]
    assert v[0]["id"] == "hoehe" and v[0]["netz"] and v[0]["rueckgaengig"]
    batch = _beheben(c)
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t1'") and _tour_row("t1")["up_m"] != 2000 and _get(c, "hoehe")["n"] == 0
    assert c.get("/api/datenpflege").json()["protokoll"][0]["hoehe"] == 1
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json()["zurueck"] == 1
    assert _tour_row("t1")["up_m"] == 2000 and not db.one("SELECT 1 x FROM elev_fix WHERE id='t1'")


def test_beides_an_einer_tour_wird_in_richtiger_reihenfolge_zurueckgenommen(dem):
    c = _client()
    _tour("t1", jump=100, dist=5000, up=2000)
    _pruefen(c)
    vor = dict(_tour_row("t1"))
    batch = _beheben(c)
    assert db.one("SELECT 1 x FROM track_fix WHERE id='t1'") and db.one("SELECT 1 x FROM elev_fix WHERE id='t1'")
    assert c.get("/api/datenpflege").json()["protokoll"][0]["angepasst"] == 1                              # eine Tour, zwei Maßnahmen
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json() == {"zurueck": 2, "geaendert": 0}
    now = _tour_row("t1")
    assert (now["dist_m"], now["up_m"], now["down_m"]) == (vor["dist_m"], vor["up_m"], vor["down_m"])


def test_beheben_orte_ohne_netz_mit_attrappe(monkeypatch):
    c = _client()
    for i in range(3):
        _tour(f"t{i}", start=T0 + i * 100000, geo=True)
    monkeypatch.setattr(dp, "_FETCH", lambda la, lo: {"country": "Deutschland", "state": "Bayern", "county": "X", "place": "Y"})
    echt = time.sleep
    monkeypatch.setattr(time, "sleep", lambda s: echt(min(s, 0.01)))                  # die Pause von 1,1 s je Ortsanfrage entfällt
    monkeypatch.setattr(dp, "CAP_REGION", 2)
    assert _get(c, "region")["n"] == 3
    v = c.get("/api/datenpflege/vorschau").json()["massnahmen"][0]
    assert (v["id"], v["n"], v["jetzt"], v["rest"], v["rueckgaengig"]) == ("region", 3, 2, 1, False)
    _beheben(c)
    assert _get(c, "region")["n"] == 1
    p = _get(c)["protokoll"][0]
    assert p["region"] == 2 and p["rest"] == 1 and p["angepasst"] == 0                                    # Orte ergänzen ändert keine Tour-Werte
    _beheben(c)
    assert _get(c, "region")["n"] == 0


def test_abbruch_haelt_nach_dem_aktuellen_schritt_an(monkeypatch):
    c = _client()
    for i in range(4):
        _tour(f"t{i}", jump=100, start=T0 + i * 100000)
    _pruefen(c)
    real = trackfix.apply

    def apply_und_abbrechen(*a, **k):
        r = real(*a, **k)
        assert jobs.request_cancel()
        return r
    monkeypatch.setattr(trackfix, "apply", apply_und_abbrechen)
    batch = _beheben(c)
    p = _get(c)["protokoll"][0]
    assert p["batch"] == batch and p["abgebrochen"] and p["ausreisser"] == 1 and p["angepasst"] == 1
    assert _get(c, "ausreisser")["n"] == 3                                                               # der Rest bleibt offen
    monkeypatch.setattr(trackfix, "apply", real)
    _beheben(c)
    assert _get(c, "ausreisser")["n"] == 0


def test_abbrechen_ohne_laufenden_job_und_fremder_job():
    c = _client()
    assert c.post("/api/datenpflege/abbrechen").json() == {"abbruch": False}


def test_pruefen_laesst_sich_abbrechen(monkeypatch):
    c = _client()
    for i in range(3):
        _tour(f"t{i}", start=T0 + i * 100000)
    real = trackfix.outliers

    def langsam(tid):
        r = real(tid)
        jobs.request_cancel()
        return r
    monkeypatch.setattr(trackfix, "outliers", langsam)
    _pruefen(c)
    j = _get(c)
    assert j["ungeprueft"] == 2 and j["zuletzt"] is None                                                  # abgebrochen: kein „zuletzt geprüft“, Rest bleibt offen


def test_nichts_zu_beheben_und_zweiter_job_wird_abgelehnt():
    c = _client()
    _tour("t1")
    assert c.post("/api/datenpflege/beheben", json={}).status_code == 400
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["duplikate", "gibtsnicht"]}).status_code == 400   # nur behebbare Kategorien, nie Löschen
    jobs.start("anderer Job", lambda: time.sleep(0.5))
    assert c.post("/api/datenpflege/pruefen").status_code == 409
    _wait()


def test_protokoll_behaelt_nur_die_letzten_20_laeufe(monkeypatch):
    c = _client()
    _tour("t1", jump=100)
    _pruefen(c)
    for i in range(22):
        dp._protokoll_add({"batch": f"b{i}", "ts": i, "angepasst": 0, "ausreisser": 0, "hoehe": 0, "region": 0, "uebersprungen": 0, "fehler": 0, "rest": 0, "abgebrochen": False})
    import json
    assert len(json.loads(db.get("datenpflege_protokoll"))) == 20 and len(_get(c)["protokoll"]) == 10
