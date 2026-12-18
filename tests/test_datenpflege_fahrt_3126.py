"""3.126.0 Datenpflege: Fahrt am Track (Auto, Bus) wird in „Unplausible Touren“ gefunden (eine Zeile, keine neue Zahl), „Fahrt abschneiden“ je Tour, „Alles Sinnvolle beheben“ nur für
eindeutige Fahrten am Ende/Anfang (nie in der Mitte), Rückgängig, schon korrigierte/ausgeblendete Touren, Sportarten mit hohem Tempo, Cache-Kennung.
Alles mit künstlichen Touren: Wanderung im 5-s-Takt (1,2 m/s), Autofahrt (rund 14 m/s = 50 km/h), Parkplatz (Stillstand); kein Netz, keine echten Daten."""
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_messwerte import _client  # noqa: E402
from app import datenpflege as dp, db, jobs, routes, tracks, trackfix  # noqa: E402

STEP = {"w": 0.0000783, "d": 0.00091, "p": 0.0, "r": 0.00036, "s": 0.0014, "t": 0.0016}      # Länge je 5 s: Gehen 6 m, Auto ~70 m, Stillstand, Rad ~28 m (20 km/h), schnell ~107 m (77 km/h)
_TAG = [0]


def _gpx(spec, typ="hiking", day=1):
    t0 = datetime(2026, 8, day, 6, 0, tzinfo=timezone.utc)
    lon, i, out = 10.0, 0, []
    for kind, n in spec:
        for k in range(n):
            la = 46.5
            if kind == "j":                                   # einzelner Ausreißer (weit daneben, danach zurück)
                la = 46.55
            else:
                lon += STEP[kind]
            tm = (t0 + timedelta(seconds=5 * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
            ele = 1500 + 0.05 * i + (22 * ((i % 16) / 16) if kind in ("d", "s") else 0.5 * ((k % 7) / 7))
            out.append(f'<trkpt lat="{la:.6f}" lon="{lon:.6f}"><ele>{ele:.1f}</ele><time>{tm}</time></trkpt>')
            i += 1
    return f'<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>{typ}</type><trkseg>' + "".join(out) + "</trkseg></trk></gpx>"


def _tour(name, spec, sport=None, typ="hiking"):
    _TAG[0] += 1
    t, _ = tracks.adopt(_gpx(spec, typ, day=_TAG[0] % 27 + 1), name + ".gpx", name=name)
    if sport:
        db.execute("UPDATE tours SET sport=? WHERE id=?", (sport, t["id"]))
    return t["id"]


def _wait():
    for _ in range(1200):
        if not jobs.get_state()["running"]:
            return
        time.sleep(0.05)
    raise AssertionError("Job läuft zu lange")


def _pruefen(c):
    assert c.post("/api/datenpflege/pruefen").status_code == 200
    _wait()


def _beheben(c, kats=None):
    r = c.post("/api/datenpflege/beheben", json={"kategorien": kats} if kats else {})
    assert r.status_code == 200, r.text
    _wait()
    return r.json()["batch"]


def _zeile(c, kat="unplausibel"):
    return next(k for k in c.get("/api/datenpflege").json()["kategorien"] if k["id"] == kat)


def _liste(c):
    return {t["id"]: t for t in c.get("/api/datenpflege/liste/unplausibel").json()["touren"]}


ENDE = [("w", 2000), ("d", 60), ("p", 20)]            # 12 km gewandert, 4,2 km Auto, Parkplatz: Gesamttempo ~6 km/h (nicht „zu schnell für Wandern“)
MITTE = [("w", 1000), ("d", 60), ("w", 1000)]


def test_fahrt_am_ende_wird_gefunden_gekuerzt_und_zurueckgenommen():
    c = _client()
    a = _tour("Ende", ENDE)
    b = _tour("Ohne", [("w", 2000)])
    assert _zeile(c)["n"] == 0
    _pruefen(c)
    z = _zeile(c)
    assert z["n"] == 1 and z["n_fahrt"] == 1 and z["n_fahrt_fix"] == 1 and z["fix"] is True        # dieselbe Zeile, dieselbe Zahl: keine neue Kennzahl
    assert [k["id"] for k in c.get("/api/datenpflege").json()["kategorien"]].count("unplausibel") == 1
    t = _liste(c)
    assert list(t) == [a] and t[a]["why"] is None
    f = t[a]["fahrt"]
    row = db.one("SELECT * FROM tours WHERE id=?", (a,))
    assert f["art"] == "ende" and f["kuerzen"] is True and f["weitere"] == 0
    assert 3900 <= f["m"] <= 4600 and 45 <= f["avg"] <= 55                                      # echte Rechnung: 60 Punkte à ~70 m, ~50 km/h
    assert abs(f["ts"] - (row["start_ts"] + 2000 * 5)) <= 15                                       # Beginn der Fahrt (Uhrzeit)
    assert 3.5 <= f["wert"] <= 5.0                                                                  # Tempo der Tour ohne die Fahrt (Gehen 4,3 km/h)
    v = c.get("/api/datenpflege/vorschau").json()
    assert v["massnahmen"][0]["id"] == "fahrt" and v["massnahmen"][0]["n"] == 1
    vor = dict(row)
    batch = _beheben(c)
    n = db.one("SELECT * FROM tours WHERE id=?", (a,))
    assert db.one("SELECT 1 x FROM track_fix WHERE id=?", (a,)) and trackfix.orig_gpx(a).exists()  # Original bleibt
    assert abs(n["dist_m"] - 12000) < 600 and n["dur_s"] < vor["dur_s"] - 200
    pts = tracks.points_from_gpx(tracks.gpx_file(a).read_text(encoding="utf-8"))
    assert sum(trackfix.hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) < 12600           # danach nur noch Weg der Wanderung (< 300 m Rest wie 3.125.0)
    assert _zeile(c)["n"] == 0 and _zeile(c)["fix"] is False and _liste(c) == {}                 # Zahl sinkt
    assert db.one("SELECT dist_m FROM tours WHERE id=?", (b,))["dist_m"] > 11000                 # andere Tour unberührt
    p = c.get("/api/datenpflege").json()["protokoll"][0]
    assert p["batch"] == batch and p["angepasst"] == 1 and p["fahrt"] == 1 and p["kann_zurueck"]
    assert any("Fahrt abgeschnitten" in ln for ln in jobs.snapshot()["log"]) and any("1 Touren angepasst" in ln and "Fahrten 1" in ln for ln in jobs.snapshot()["log"])
    r = c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json()
    assert r == {"zurueck": 1, "geaendert": 0}
    assert not db.one("SELECT 1 x FROM track_fix WHERE id=?", (a,)) and db.one("SELECT dist_m FROM tours WHERE id=?", (a,))["dist_m"] == vor["dist_m"]
    assert _zeile(c)["n"] == 1 and list(_liste(c)) == [a]                                         # Prüfergebnis gilt wieder (ohne neu zu lesen)


def test_wiederherstellen_von_hand_und_rueckgaengig_laesst_unberuehrt():
    c = _client()
    a = _tour("Ende", ENDE)
    _pruefen(c)
    batch = _beheben(c)
    assert c.post(f"/api/tours/{a}/trackfix-restore").json() == {"ok": True}
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json() == {"zurueck": 0, "geaendert": 1}


def test_fahrt_am_anfang_wird_gefunden_und_gekuerzt():
    c = _client()
    a = _tour("Anfang", [("d", 60), ("p", 10), ("w", 2000)])
    _pruefen(c)
    f = _liste(c)[a]["fahrt"]
    assert f["art"] == "anfang" and f["kuerzen"] is True
    _beheben(c)
    n = db.one("SELECT dist_m FROM tours WHERE id=?", (a,))
    assert abs(n["dist_m"] - 12000) < 600 and _zeile(c)["n"] == 0


def test_fahrt_in_der_mitte_wird_gefunden_aber_nie_automatisch_gekuerzt():
    c = _client()
    m = _tour("Mitte", MITTE)
    e = _tour("Ende", ENDE)
    _pruefen(c)
    z = _zeile(c)
    assert z["n"] == 2 and z["n_fahrt"] == 2 and z["n_fahrt_fix"] == 1                              # beide zu entscheiden, nur eine eindeutig
    t = _liste(c)
    assert t[m]["fahrt"]["art"] == "mitte" and t[m]["fahrt"]["kuerzen"] is False
    assert t[e]["fahrt"]["art"] == "ende" and t[e]["fahrt"]["kuerzen"] is True
    assert c.post(f"/api/datenpflege/fahrt/{m}/abschneiden").status_code == 409                    # Einzelaktion: in der Mitte nicht
    vor = dict(db.one("SELECT * FROM tours WHERE id=?", (m,)))
    _beheben(c)
    assert not db.one("SELECT 1 x FROM track_fix WHERE id=?", (m,)) and db.one("SELECT * FROM tours WHERE id=?", (m,)) == vor
    assert db.one("SELECT 1 x FROM track_fix WHERE id=?", (e,))
    z = _zeile(c)
    assert z["n"] == 1 and z["n_fahrt"] == 1 and z["n_fahrt_fix"] == 0 and z["fix"] is False       # die Mitte bleibt eine Entscheidung des Nutzers
    assert "fahrt" not in [m["id"] for m in c.get("/api/datenpflege/vorschau").json()["massnahmen"]]
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["fahrt"]}).status_code == 400
    # Entscheiden im Dialog (Lücke): danach ist sie korrigiert und wird nicht mehr gemeldet
    a = c.get(f"/api/tours/{m}/trackfix").json()
    assert a["fast"][0]["trim"] is None
    trackfix.apply(m, True, [0], remove_track=[0])
    assert _zeile(c)["n"] == 0


def test_gemischt_mitte_und_ende_an_einer_tour_wird_nicht_automatisch_gekuerzt():
    c = _client()
    a = _tour("Beide", [("w", 1000), ("d", 60), ("w", 1000), ("d", 60), ("p", 10)])
    _pruefen(c)
    f = _liste(c)[a]["fahrt"]
    assert f["art"] == "ende" and f["weitere"] == 1 and f["kuerzen"] is False                       # nicht alle eindeutig: der Sammelknopf lässt sie in Ruhe
    assert _zeile(c)["fix"] is False


def test_sportarten_mit_hohem_tempo_werden_nicht_gemeldet():
    c = _client()
    _tour("Rad", [("r", 1500)], sport="touringbicycle", typ="biking")                                # 20 km/h am Stück: kein Auto
    _tour("Ski", [("w", 1000), ("s", 80)], sport="alpine_ski", typ="skiing")                          # schnell, aber Ski
    _tour("Gleitschirm", [("w", 300), ("s", 80)], sport="paragliding", typ="paragliding")
    _tour("Wandern", [("w", 2000)])
    _pruefen(c)
    assert _zeile(c)["n"] == 0
    assert trackfix.kind("alpine_ski") == "other" and trackfix.kind("paragliding") == "other"
    r = _tour("Rad mit Auto", [("r", 1500), ("t", 60), ("p", 10)], sport="touringbicycle", typ="biking")     # 88 km/h >= 1,7 x 50: Fahrt auch bei Radtouren (77 km/h wäre nur ein schneller Abschnitt)
    _pruefen(c)
    assert _liste(c)[r]["fahrt"]["art"] == "ende"


def test_schon_korrigierte_und_ausgeblendete_touren_werden_nicht_erneut_gemeldet():
    c = _client()
    a = _tour("A", ENDE)
    b = _tour("B", ENDE)
    d = _tour("C", ENDE)
    _pruefen(c)
    assert _zeile(c)["n"] == 3
    trackfix.apply(a, True, [0], remove_track=[0])                                                   # im Dialog korrigiert (Fahrt herausgerechnet)
    assert c.post(f"/api/tours/{b}/hide", json={"hide": True}).status_code == 200                  # ausgeblendet
    assert list(_liste(c)) == [d] and _zeile(c)["n"] == 1                                            # sofort, auch ohne neue Prüfung
    _pruefen(c)
    assert list(_liste(c)) == [d]
    assert trackfix.fahrten(a) == []                                                                 # eine korrigierte Tour liefert keine Fahrt mehr


def test_einzelaktion_fahrt_abschneiden_mit_protokoll_und_rueckgaengig():
    c = _client()
    a = _tour("Ende", ENDE)
    _pruefen(c)
    r = c.post(f"/api/datenpflege/fahrt/{a}/abschneiden")
    assert r.status_code == 200 and r.json()["ok"] and 3.9 <= r.json()["km"] <= 4.6
    assert _zeile(c)["n"] == 0
    p = c.get("/api/datenpflege").json()["protokoll"][0]
    assert p["batch"] == r.json()["batch"] and p["fahrt"] == 1 and p["angepasst"] == 1 and p["kann_zurueck"]
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": p["batch"]}).json() == {"zurueck": 1, "geaendert": 0}
    assert _zeile(c)["n"] == 1
    assert c.post("/api/datenpflege/fahrt/gibtesnicht/abschneiden").status_code == 404
    assert c.post(f"/api/datenpflege/fahrt/{_tour('Nix', [('w', 2000)])}/abschneiden").status_code == 409     # keine Fahrt: nichts zu kürzen


def test_fahrt_und_ausreisser_an_einer_tour_zusammen_behoben():
    c = _client()
    a = _tour("Beides", [("w", 800), ("j", 1), ("w", 800), ("d", 60), ("p", 10)])
    _pruefen(c)
    assert c.get("/api/datenpflege/liste/ausreisser").json()["n"] == 1 and _zeile(c)["n"] == 1
    v = c.get("/api/datenpflege/vorschau").json()["massnahmen"]
    assert [m["id"] for m in v][:2] == ["fahrt", "ausreisser"]
    batch = _beheben(c, ["fahrt", "ausreisser"])
    p = c.get("/api/datenpflege").json()["protokoll"][0]
    assert p["angepasst"] == 1 and p["fahrt"] == 1 and not p["ausreisser"]                          # ein Schritt: die Tour wurde nicht doppelt angefasst
    assert _zeile(c)["n"] == 0 and _zeile(c, "ausreisser")["n"] == 0
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json()["zurueck"] == 1
    assert _zeile(c)["n"] == 1 and _zeile(c, "ausreisser")["n"] == 1                                 # beides gilt wieder


def test_zaehlung_liest_keine_strecke(monkeypatch):
    c = _client()
    _tour("Ende", ENDE)
    _pruefen(c)

    def boom(*a, **k):
        raise AssertionError("Strecke gelesen")
    monkeypatch.setattr(trackfix, "_load", boom)
    monkeypatch.setattr(tracks, "points_from_gpx", boom)
    monkeypatch.setattr(routes, "load", boom)
    assert _zeile(c)["n"] == 1 and c.get("/api/datenpflege/vorschau").json()["massnahmen"][0]["id"] == "fahrt"


def test_cache_kennung_enthaelt_die_regeln_der_fahrt_erkennung(monkeypatch):
    c = _client()
    a = _tour("Ende", ENDE)
    _pruefen(c)
    assert _zeile(c)["n"] == 1
    calls = []
    real = trackfix.fahrten
    monkeypatch.setattr(trackfix, "fahrten", lambda tid, *x: (calls.append(tid), real(tid, *x))[1])
    _pruefen(c)
    assert calls == []                                                                               # nichts geändert: nichts neu gelesen
    s0 = dp._limits_sig()
    monkeypatch.setitem(trackfix.LIMITS, "walk", (25, 80))                                           # Dauertempo für Wandern höher: die Autofahrt (50 km/h) zählt nicht mehr
    assert dp._limits_sig() != s0
    _pruefen(c)
    assert calls == [a] and _zeile(c)["n"] == 0
    monkeypatch.undo()
    s1 = dp._limits_sig()
    monkeypatch.setattr(trackfix, "FAHRT_REGEL", "fahrt2:anders")                                    # Regel der Erkennung geändert (z. B. PARK_M): neu prüfen
    assert dp._limits_sig() != s1


def test_alte_prueftabelle_bekommt_die_spalte_fahrt():
    db.execute("DROP TABLE IF EXISTS datenpflege_scan")
    db.execute("CREATE TABLE datenpflege_scan (tour_id TEXT PRIMARY KEY, sig TEXT, n_pos INTEGER, n_alt INTEGER, ts INTEGER)")
    dp.ensure()
    assert "fahrt" in {r["name"] for r in db.query("PRAGMA table_info(datenpflege_scan)")}
    dp.ensure()                                                                                      # ein zweites Mal: nichts passiert


def test_fahrt_kuerzen_laesst_zu_wenig_rest_in_ruhe():
    _client()
    t = _tour("Nur Fahrt", [("w", 40), ("d", 100), ("p", 10)])                                      # fast nur Fahrt: kürzen würde die Tour fast leeren
    fl = trackfix.fahrten(t)
    assert fl and fl[0]["eindeutig"] is False and trackfix.fahrt_kuerzen(t) is None
