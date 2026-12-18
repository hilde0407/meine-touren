"""3.125.0: Track korrigieren – Lücke statt Verbindungslinie, Kürzen am Ende/Anfang (vergessene Aufzeichnung nach der Wanderung) und „Stück entfernen“.
Alles mit künstlichen Daten: Wanderung im 5-s-Takt (1,2 m/s), Autofahrt (rund 14 m/s), Parkplatz (Stillstand), Höhe, Puls."""
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh  # noqa: F401
from app import db, tracks, trackfix, routes, gpxtools, pdfgen  # noqa

GAP = gpxtools.GAP_MARK
_TAG = [20]


def _gpx(walk=400, drive=0, park=0, drive_first=0, tag=1, hr=True):
    """walk Wanderpunkte; davor drive_first Fahrpunkte (Anfahrt, dann Stillstand 5 Punkte), danach drive Fahrpunkte und park Stillstandspunkte."""
    t0 = datetime(2026, 8, tag, 6, 0, tzinfo=timezone.utc)
    ns = ' xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtensionv1"'
    lon, i, out = 10.0, 0, []

    def pt(step, ele):
        nonlocal lon, i
        lon += step
        tm = (t0 + timedelta(seconds=5 * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ex = f"<extensions><gpxtpx:TrackPointExtension><gpxtpx:hr>{100 + (i % 20)}</gpxtpx:hr></gpxtpx:TrackPointExtension></extensions>" if hr else ""
        out.append(f'<trkpt lat="46.500000" lon="{lon:.6f}"><ele>{ele:.1f}</ele><time>{tm}</time>{ex}</trkpt>')
        i += 1
    for _ in range(drive_first):
        pt(0.00091, 800 + (i % 16) * 1.5)
    for _ in range(5 if drive_first else 0):
        pt(0.0, 1500)
    for k in range(walk):
        pt(0.0000783, 1500 + 0.05 * k + 0.5 * ((k % 7) / 7))
    for k in range(drive):
        pt(0.00091, 1500 + 22 * ((k % 16) / 16))             # Sägezahn = viel Pseudo-Aufstieg
    for _ in range(park):
        pt(0.0, 900)
    return f'<?xml version="1.0"?><gpx version="1.1"{ns if hr else ""} xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(out) + "</trkseg></trk></gpx>"


def _tour(name, **kw):
    _TAG[0] += 1
    t, _ = tracks.adopt(_gpx(tag=_TAG[0] % 27 + 1, **kw), name + ".gpx", name=name)
    return t["id"]


def _row(tid):
    return db.one("SELECT dist_m,dur_s,up_m,down_m,start_ts,end_ts FROM tours WHERE id=?", (tid,))


def _pts(tid):
    return tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))


def _len(pts):
    return sum(trackfix.hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1) if not routes.is_gap(pts[i + 1]))


# ---------------- Normalfall: Wanderung + Autofahrt + Parkplatz am Ende ----------------
def test_fahrt_am_ende_wird_gekuerzt_ohne_luecke():
    tid = _tour("Ende", walk=400, drive=110, park=60)
    o = _row(tid)
    a = trackfix.analyse(tid)
    f = a["fast"][0]
    assert f["trim"] == "end" and a["cut"]["n"] == 570
    assert f["s_rm"] > f["s"] and f["m_rm"] >= f["m"]          # der Parkplatz-Stillstand danach gehört dazu
    orig_pts = trackfix._load(tid)
    walk_m = _len(orig_pts[:401])
    r = trackfix.apply(tid, True, [0], remove_track=[0])
    assert r["gaps"] == 0 and r["dropped"] > 100
    g = tracks.gpx_file(tid).read_text(encoding="utf-8")
    assert GAP not in g and g.count("<trkseg>") == 1 and g.count("</trkseg>") == 1
    new = _pts(tid)
    assert len(new) == f["o0"] + 1 and abs(new[-1][1] - orig_pts[f["o0"]][1]) < 1e-5     # letztes trkpt = letzter gelaufener Punkt
    ro = routes.load(tid)
    assert len(ro) == len(new) and not any(routes.is_gap(p) for p in ro) and abs(ro[-1][1] - new[-1][1]) < 1e-5
    n = _row(tid)
    assert abs(n["dist_m"] - walk_m) < 0.03 * walk_m                                       # nur die gelaufene Strecke
    assert abs(n["dur_s"] - (o["dur_s"] - f["s_rm"])) < 1.5
    assert n["end_ts"] == o["start_ts"] + new[-1][3] // 1000 and n["end_ts"] < o["end_ts"]  # Tourende = letzter gelaufener Punkt
    assert n["start_ts"] == o["start_ts"]
    assert n["up_m"] < o["up_m"] - 50                                                       # der Sägezahn der Fahrt fällt weg
    assert len(tracks.hr_series(tid)) == len(new)                                           # Puls der übrigen Punkte bleibt
    assert trackfix.restore(tid)
    b = _row(tid)
    assert b["end_ts"] == o["end_ts"] and b["dist_m"] == o["dist_m"] and b["dur_s"] == o["dur_s"] and len(routes.load(tid)) == 570


def test_fahrt_nur_wertung_bleibt_im_track_ohne_kuerzen():
    tid = _tour("EndeWertung", walk=400, drive=110, park=60)
    o = _row(tid)
    trackfix.apply(tid, True, [0])                                                          # Seilbahn-Art: nur Wertung
    n = _row(tid)
    assert len(_pts(tid)) == 570 and n["end_ts"] == o["end_ts"] and n["dist_m"] < o["dist_m"]


def test_fahrt_am_anfang_wird_gekuerzt_start_verschiebt_sich():
    tid = _tour("Anfang", walk=300, drive_first=100, park=0)
    o = _row(tid)
    a = trackfix.analyse(tid)
    f = a["fast"][0]
    assert f["trim"] == "start"
    r = trackfix.apply(tid, True, [0], remove_track=[0])
    new = _pts(tid)
    assert r["gaps"] == 0 and GAP not in tracks.gpx_file(tid).read_text(encoding="utf-8")
    assert new[0][3] == 0 and len(new) == 405 - f["o1"]           # beginnt am Ausstieg aus der Fahrt
    n = _row(tid)
    assert n["start_ts"] == o["start_ts"] + f["o1"] * 5 and n["end_ts"] == o["end_ts"]
    assert abs(n["dur_s"] - (o["dur_s"] - f["s_rm"])) < 1.5
    assert abs(n["end_ts"] - n["start_ts"] - new[-1][3] / 1000) < 1.5
    assert trackfix.restore(tid)
    assert _row(tid)["start_ts"] == o["start_ts"] and len(routes.load(tid)) == 405


# ---------------- Fahrt in der Mitte: Lücke ----------------
def test_luecke_in_der_mitte_gpx_routes_export_und_rechnung(monkeypatch):
    t0 = datetime(2026, 8, 3, 6, 0, tzinfo=timezone.utc)
    lon, out = 10.0, []
    for i in range(600):
        lon += 0.00091 if 250 <= i < 380 else 0.0000783
        out.append(f'<trkpt lat="46.5" lon="{lon:.6f}"><ele>{1500 + 22 * ((i % 16) / 16 if 250 <= i < 380 else 0):.1f}</ele><time>{(t0 + timedelta(seconds=5 * i)).strftime("%Y-%m-%dT%H:%M:%SZ")}</time></trkpt>')
    txt = '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>' + "".join(out) + "</trkseg></trk></gpx>"
    t, _ = tracks.adopt(txt, "mitte.gpx", name="Mitte")
    tid = t["id"]
    o = _row(tid)
    f = trackfix.analyse(tid)["fast"][0]
    assert f["trim"] is None
    orig = trackfix._load(tid)
    fahrt_m = sum(trackfix.hav(orig[x], orig[x + 1]) for x in range(f["i0"], f["i1"]))
    trackfix.apply(tid, True, [0], remove_track=[0])
    g = tracks.gpx_file(tid).read_text(encoding="utf-8")
    assert g.count("<trkseg>") == 2 and g.count("</trkseg>") == 2 and g.count(GAP) == 1          # zwei Teilstücke, GPX-Standard
    new = _pts(tid)
    assert sum(1 for p in new if routes.is_gap(p)) == 1 and routes.is_gap(new[f["i0"] + 1])
    ro = routes.load(tid)
    assert sum(1 for p in ro if routes.is_gap(p)) == 1 and len(routes.segments(ro)) == 2
    assert len(tracks.gpx_for(tid).split("<trkseg>")) == 3                                      # Export: zwei trkseg
    n = _row(tid)
    assert abs(n["dist_m"] - (o["dist_m"] - fahrt_m)) < 0.5 and n["dur_s"] == o["dur_s"] - f["s"]
    assert _len(new) < _len(orig) - 8000                                                        # die Verbindungslinie zählt nirgends
    assert trackfix.asc(new)[0] <= trackfix.asc(trackfix.cut_track(orig, [f]))[0] + 0.01
    # neu laden aus der GPX (fehlende Anzeige-Strecke) behält die Lücke
    routes.path_full(tid).unlink()
    assert sum(1 for p in routes.load_or_restore(tid) if routes.is_gap(p)) == 1
    # Karte (PDF): zwei Linien, keine Verbindung
    ln = pdfgen._lines(routes.load(tid), "#000")
    assert len(ln) == 2 and sum(len(x[0]) for x in ln) == len(routes.load(tid))
    prof, hl = pdfgen._profile(routes.load(tid), 400)
    assert prof is not None
    from app import config
    monkeypatch.setattr(config, "TILE_FETCH", False)
    img = pdfgen.map_image(ln, 400, 300)
    assert img.size == (400, 300)
    assert trackfix.restore(tid) and routes.segments(routes.load(tid)).__len__() == 1


def test_alte_daten_ohne_luecke_unveraendert():
    tid = _tour("Alt", walk=300)
    ro = routes.load(tid)
    assert all(len(p) == 4 for p in ro) and len(routes.segments(ro)) == 1
    g = tracks.gpx_file(tid).read_text(encoding="utf-8")
    assert GAP not in g and all(len(p) == 4 for p in tracks.points_from_gpx(g))
    # Fremde GPX mit mehreren trkseg (z. B. Uhr mit Pause) bleibt unverändert: kein Gedanke an eine Lücke
    fremd = g.replace("</trkseg>", "</trkseg><trkseg>", 1).replace("<time>2026", "<time>2026", 1)
    mid = fremd.index("<trkpt", len(fremd) // 2)
    fremd = fremd[:mid] + "</trkseg><trkseg>" + fremd[mid:]
    assert all(len(p) == 4 for p in tracks.points_from_gpx(fremd))
    s = routes.store("zz1", [(46.5, 10.0 + i * 1e-4, 1500.0, i * 1000) for i in range(50)])
    assert all(len(p) == 4 for p in s) and all(len(p) == 2 for p in [list(x) for x in __import__("json").loads(routes.path_small("zz1").read_text())])


# ---------------- Eigene Stücke ----------------
def test_eigenes_stueck_ende_kuerzen_und_mehrere_stuecke_neu_aus_dem_original():
    tid = _tour("Eigen", walk=400)
    o = _row(tid)
    a = trackfix.analyse(tid)
    assert a["cuts"] == [] and a["cut"]["n"] == 400 and a["cut"]["idx"][0] == 0 and a["cut"]["idx"][-1] == 399
    orig = trackfix._load(tid)
    r = trackfix.apply(tid, True, [], cuts=[[301, 399]])                                       # Ende
    n1 = _row(tid)
    assert r["gaps"] == 0 and len(_pts(tid)) == 301 and GAP not in tracks.gpx_file(tid).read_text(encoding="utf-8")
    cut1 = sum(trackfix.hav(orig[x], orig[x + 1]) for x in range(300, 399))
    assert abs(n1["dist_m"] - (o["dist_m"] - cut1)) < 0.5 and abs(n1["dur_s"] - (o["dur_s"] - 99 * 5)) < 1.5
    assert n1["end_ts"] == o["start_ts"] + 300 * 5
    assert trackfix.analyse(tid)["cuts"] == [[301, 399]] and trackfix.analyse(tid)["applied"]["cuts"] == 1
    # zweites Stück in der Mitte, erstes bleibt (alles vom Original neu)
    r = trackfix.apply(tid, True, [], cuts=[[301, 399], [100, 149]])
    n2 = _row(tid)
    assert r["gaps"] == 1 and len(_pts(tid)) == 301 - 50
    mid = sum(trackfix.hav(orig[x], orig[x + 1]) for x in range(99, 150))
    assert abs(n2["dist_m"] - (o["dist_m"] - cut1 - mid)) < 0.5 and abs(n2["dur_s"] - (o["dur_s"] - 99 * 5 - 51 * 5)) < 1.5
    # Anfang kürzen: Start verschiebt sich
    trackfix.apply(tid, True, [], cuts=[[0, 49]])
    n3 = _row(tid)
    assert n3["start_ts"] == o["start_ts"] + 50 * 5 and len(_pts(tid)) == 350 and _pts(tid)[0][3] == 0
    assert abs(n3["dur_s"] - (o["dur_s"] - 50 * 5)) < 1.5 and n3["end_ts"] == o["end_ts"]
    assert trackfix.restore(tid)
    b = _row(tid)
    assert b["dist_m"] == o["dist_m"] and b["dur_s"] == o["dur_s"] and b["start_ts"] == o["start_ts"] and b["end_ts"] == o["end_ts"]
    assert len(routes.load(tid)) == 400 and trackfix.analyse(tid)["cuts"] == []


def test_eigenes_stueck_ueberschneidet_fahrt_ohne_doppelabzug():
    tid = _tour("Doppelt", walk=400, drive=110, park=60)
    o = _row(tid)
    f = trackfix.analyse(tid)["fast"][0]
    trackfix.apply(tid, True, [0], remove_track=[0], cuts=[[f["o0"] + 1 + 20, 569]])           # Stück liegt in der Fahrt/Parkplatz
    a = _row(tid)
    trackfix.restore(tid)
    trackfix.apply(tid, True, [0], remove_track=[0])
    b = _row(tid)
    assert abs(a["dist_m"] - b["dist_m"]) < 0.5 and abs(a["dur_s"] - b["dur_s"]) < 1.5          # gleiches Ergebnis wie ohne eigenes Stück
    trackfix.restore(tid)
    assert _row(tid)["dur_s"] == o["dur_s"]


def test_hoehenkorrektur_vorrang_und_ungueltige_stuecke():
    tid = _tour("Vorrang", walk=300)
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts) VALUES(?,?,?,?,?,?)", (tid, 1, 1, 77, 66, 1))
    db.execute("UPDATE tours SET up_m=77,down_m=66 WHERE id=?", (tid,))
    trackfix.apply(tid, True, [], cuts=[[200, 299]])
    assert _row(tid)["up_m"] == 77 and _row(tid)["down_m"] == 66
    import pytest
    for bad in ([[5, 2]], [[0, 300]], [[-1, 3]], [["a", 3]], [[0, 299]], [[0, 150], [152, 299]]):
        with pytest.raises((ValueError, RuntimeError)):
            trackfix.apply(tid, True, [], cuts=bad)


def test_spikes_und_eigenes_stueck_zusammen():
    """Die Marke wandert durch die Ausreißer-Korrektur: ein entfernter Ausreißer vor dem Stück verschiebt es nicht."""
    txt = _gpx(walk=300, hr=False)
    # Ausreißer bei Punkt 20: weit weg (Lage)
    i = txt.index("<trkpt", 20 * 100)
    pts = txt.split("<trkpt")
    k = 21
    pts[k] = pts[k].replace('lat="46.500000"', 'lat="46.560000"', 1)
    txt = "<trkpt".join(pts)
    t, _ = tracks.adopt(txt, "sp.gpx", name="Spike")
    tid = t["id"]
    orig = trackfix._load(tid)
    r = trackfix.apply(tid, True, [], cuts=[[150, 199]])
    assert r["removed"] == 1
    new = _pts(tid)
    assert len(new) == 300 - 1 - 50 and sum(1 for p in new if routes.is_gap(p)) == 1
    gap = next(i for i, p in enumerate(new) if routes.is_gap(p))
    assert abs(new[gap - 1][1] - orig[149][1]) < 1e-5 and abs(new[gap][1] - orig[200][1]) < 1e-5


def test_betrachter_darf_nichts_und_api_nimmt_cuts():
    from fastapi.testclient import TestClient
    from app import main
    tid = _tour("Api", walk=300)
    with TestClient(main.app) as c:
        c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"})
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        v = TestClient(main.app)
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        assert v.post(f"/api/tours/{tid}/trackfix", json={"cuts": [[200, 299]]}).status_code == 403
        assert len(c.get(f"/api/tours/{tid}/coords").json()) == 300
        r = c.post(f"/api/tours/{tid}/trackfix", json={"spikes": False, "cuts": [[200, 299]]})
        assert r.status_code == 200 and r.json()["cuts"] == 1 and len(c.get(f"/api/tours/{tid}/coords").json()) == 200
        a = c.get(f"/api/tours/{tid}/trackfix").json()
        assert a["cuts"] == [[200, 299]] and a["fixed"] is True
        assert c.post(f"/api/tours/{tid}/trackfix", json={"cuts": [[0, 300]]}).status_code in (400, 422)


def test_migration_cuts_spalte():
    import sqlite3
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(db.SCHEMA)
    c.execute("DROP TABLE track_fix")
    c.execute("CREATE TABLE track_fix (id TEXT PRIMARY KEY, orig_dist REAL, orig_dur REAL, dist REAL, dur REAL, removed INTEGER, excluded INTEGER, ts INTEGER)")
    c.execute("INSERT INTO track_fix(id,orig_dist,dist) VALUES('alt',10,5)")
    db.migrate(c)
    assert "cuts" in {r["name"] for r in c.execute("PRAGMA table_info(track_fix)")}
    assert trackfix._saved_cuts(c.execute("SELECT * FROM track_fix").fetchone()) == []
