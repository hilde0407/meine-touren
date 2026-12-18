"""3.124.0: Track korrigieren – eine Fahrt (Auto, Bus) auch aus dem Track entfernen (GPX-Datei, Karte), nicht nur aus der Wertung.
Alles mit künstlichen Daten: Wanderung mit 5-s-Takt, Autofahrt in der Mitte (rund 9 km in 11 Minuten), Höhe, Puls."""
import math, sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh  # noqa: F401
from app import db, tracks, trackfix, routes  # noqa

N, A0, A1 = 600, 250, 380            # Punkte; Fahrt von Punkt A0 bis A1 (130 Takte à 5 s = 650 s)


def _gpx(zeit=True, hr=True, fahrt=True, tag=5):
    t0 = datetime(2026, 7, tag, 6, 0, tzinfo=timezone.utc)
    ns = ' xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtensionv1"' if hr else ""
    lon, out = 10.0, []
    for i in range(N):
        lon += 0.0000783 if not (fahrt and A0 <= i < A1) else 0.00091          # 1,2 m/s bzw. rund 14 m/s
        ele = 1500 + 0.05 * i + (22 * ((i % 16) / 16) if fahrt and A0 <= i < A1 else 0)     # in der Fahrt: Sägezahn (Rauschen) mit viel Aufstieg
        tm = f"<time>{(t0 + timedelta(seconds=5 * i)).strftime('%Y-%m-%dT%H:%M:%SZ')}</time>" if zeit else ""
        ex = f"<extensions><gpxtpx:TrackPointExtension><gpxtpx:hr>{100 + (i % 20)}</gpxtpx:hr></gpxtpx:TrackPointExtension></extensions>" if hr else ""
        out.append(f'<trkpt lat="46.500000" lon="{lon:.6f}"><ele>{ele:.1f}</ele>{tm}{ex}</trkpt>')
    return f'<?xml version="1.0"?><gpx version="1.1"{ns} xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(out) + "</trkseg></trk></gpx>"


_TAG = [0]


def _tour(name, **kw):
    _TAG[0] += 1                                           # jede Tour an einem eigenen Tag (die Tour-Nummer stammt aus dem Start)
    t, _ = tracks.adopt(_gpx(tag=1 + _TAG[0], **kw), name + ".gpx", name=name)
    return t["id"]


def _row(tid):
    return db.one("SELECT dist_m,dur_s,up_m,down_m,start_ts,end_ts FROM tours WHERE id=?", (tid,))


def _gpx_pts(tid):
    return tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))


def _fahrt_m(pts, f):
    return sum(trackfix.hav(pts[x], pts[x + 1]) for x in range(f["i0"], f["i1"]))


def test_fahrt_wird_erkannt_und_hat_aufstiegswirkung():
    tid = _tour("Erkennung")
    a = trackfix.analyse(tid)
    assert len(a["fast"]) == 1 and a["fast"][0]["m"] > 8000
    assert a["fast"][0]["up_d"] > 20                       # Aufstieg der Fahrt-Höhen (Sägezahn)


def test_fahrt_aus_track_entfernt_ohne_doppelabzug():
    a_id, b_id = _tour("NurWertung"), _tour("WertungUndTrack")
    o = _row(a_id)
    f = trackfix.analyse(a_id)["fast"][0]
    fahrt_m = _fahrt_m(trackfix._load(a_id), f)
    trackfix.apply(a_id, True, [0])                        # wie bisher: nur aus der Wertung
    r = trackfix.apply(b_id, True, [0], remove_track=[0])
    ra, rb = _row(a_id), _row(b_id)
    assert len(_gpx_pts(a_id)) == N                        # alle Punkte bleiben
    inner = f["i1"] - f["i0"] - 1
    assert len(_gpx_pts(b_id)) == N - inner and len(routes.load(b_id)) == N - inner
    assert r["track_removed"] == 1 and r["excluded"] == 1
    assert abs(ra["dist_m"] - rb["dist_m"]) < 0.5          # Länge und Dauer: gleich, die Verbindungslinie zählt nicht mit
    assert ra["dur_s"] == rb["dur_s"] == o["dur_s"] - f["s"]
    assert abs(rb["dist_m"] - (o["dist_m"] - fahrt_m)) < 0.5
    gehen = sum(trackfix.hav(p, q) for p, q in zip(_gpx_pts(b_id)[:f["i0"] + 1], _gpx_pts(b_id)[1:f["i0"] + 1])) + \
        sum(trackfix.hav(p, q) for p, q in zip(_gpx_pts(b_id)[f["i0"] + 1:], _gpx_pts(b_id)[f["i0"] + 2:]))
    assert abs(rb["dist_m"] - gehen) < 0.03 * rb["dist_m"]  # unabhängig nachgerechnet: nur der gelaufene Teil
    verb = trackfix.hav(_gpx_pts(b_id)[f["i0"]], _gpx_pts(b_id)[f["i0"] + 1])
    assert verb > 8000                                     # die gerade Verbindungslinie ist da (aber nicht in der Länge)


def test_zeitstempel_bleiben_zeitluecke_bleibt():
    tid = _tour("Zeit")
    f = trackfix.analyse(tid)["fast"][0]
    orig = _gpx_pts(tid)
    trackfix.apply(tid, True, [0], remove_track=[0])
    neu = _gpx_pts(tid)
    assert neu[0][3] == orig[0][3] == 0 and neu[-1][3] == orig[-1][3]
    assert neu[f["i0"] + 1][3] - neu[f["i0"]][3] == orig[f["i1"]][3] - orig[f["i0"]][3] >= 600000
    ro = routes.load(tid)
    assert ro[-1][3] == orig[-1][3]
    # kein Punkt zwischen Einstieg und Ausstieg
    lons = [p[1] for p in neu]
    assert not any(orig[f["i0"]][1] + 1e-6 < x < orig[f["i1"]][1] - 1e-6 for x in lons)


def test_aufstieg_aus_verbleibendem_track_und_restore():
    tid = _tour("Aufstieg")
    o = _row(tid)
    orig_text = tracks.gpx_file(tid).read_text(encoding="utf-8")
    pts = trackfix._load(tid)
    f = trackfix.analyse(tid)["fast"][0]
    trackfix.apply(tid, True, [0])                         # nur Wertung: Aufstieg bleibt
    assert _row(tid)["up_m"] == o["up_m"]
    trackfix.restore(tid)
    u0 = trackfix.asc(pts)[0]
    trackfix.apply(tid, True, [0], remove_track=[0])
    r = _row(tid)
    u1 = trackfix.asc(trackfix.cut_track(pts, [f]))[0]
    assert u0 - u1 > 20 and r["up_m"] < o["up_m"]
    assert abs(r["up_m"] - (o["up_m"] - (u0 - u1))) < 0.5   # gleiche Rechnung vorher/nachher
    fx = db.one("SELECT * FROM track_fix WHERE id=?", (tid,))
    assert fx["rm_n"] == 1 and abs(fx["up"] - r["up_m"]) < 0.01
    assert trackfix.analyse(tid)["applied"]["rm"] == 1
    assert trackfix.restore(tid)
    b = _row(tid)
    assert b["dist_m"] == o["dist_m"] and b["dur_s"] == o["dur_s"] and b["up_m"] == o["up_m"] and b["down_m"] == o["down_m"]
    assert tracks.gpx_file(tid).read_text(encoding="utf-8") == orig_text and len(routes.load(tid)) == N


def test_hoehenkorrektur_hat_vorrang():
    tid = _tour("Hoehe")
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts) VALUES(?,?,?,?,?,?)", (tid, 1, 1, 77, 66, 1))
    db.execute("UPDATE tours SET up_m=77,down_m=66 WHERE id=?", (tid,))
    trackfix.apply(tid, True, [0], remove_track=[0])
    r = _row(tid)
    assert r["up_m"] == 77 and r["down_m"] == 66
    assert db.one("SELECT up FROM track_fix WHERE id=?", (tid,))["up"] is None


def test_remove_track_nur_fuer_gewaehlte_fahrten():
    tid = _tour("Nichtgewaehlt")
    trackfix.apply(tid, True, [], remove_track=[0])        # nicht aus der Wertung genommen -> auch nicht aus dem Track
    assert len(_gpx_pts(tid)) == N and db.one("SELECT rm_n,excluded FROM track_fix WHERE id=?", (tid,))["rm_n"] == 0


def test_erneut_anwenden_ohne_entfernen_stellt_track_wieder_her():
    tid = _tour("Erneut")
    trackfix.apply(tid, True, [0], remove_track=[0])
    assert len(_gpx_pts(tid)) < N
    trackfix.apply(tid, True, [0])                         # Wahl geändert: Seilbahn-Art (nur Wertung); es wird vom Original ausgegangen
    assert len(_gpx_pts(tid)) == N and db.one("SELECT rm_n FROM track_fix WHERE id=?", (tid,))["rm_n"] == 0


def test_puls_bleibt_ausserhalb_und_kommt_beim_erneuten_anwenden_zurueck():
    tid = _tour("Puls")
    n_hr0 = len(tracks.hr_series(tid))
    assert n_hr0 == N
    trackfix.apply(tid, True, [0], remove_track=[0])
    f = trackfix.analyse(tid)["fast"][0]
    hr = tracks.hr_series(tid)
    assert len(hr) == N - (f["i1"] - f["i0"] - 1)          # jeder verbleibende Punkt hat seinen Puls
    trackfix.apply(tid, True, [0])                         # Fahrt wieder im Track: Puls auch dort wieder da (aus der Originaldatei)
    assert len(tracks.hr_series(tid)) == N


def test_tour_ohne_zeitstempel_bleibt_unveraendert():
    tid = "z4712"                                          # Komoot-Strecke ohne Zeitstempel
    pts = [(46.5, 10.0 + 0.0001 * i, 1500.0 + (i % 7), None) for i in range(N)]
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,source) VALUES(?,?,?,?,?,?,?,?,?,'komoot')",
               (tid, "OhneZeit", "hike", 1783231200, 1783234800, 4600.0, 3600, 10.0, 10.0))
    routes.store(tid, pts)
    a = trackfix.analyse(tid)
    assert a["fast"] == [] and a["has_time"] is False
    trackfix.apply(tid, True, [0], remove_track=[0])
    assert len(routes.load(tid)) == N and _row(tid)["dur_s"] == 3600


def test_komoot_abgleich_behaelt_aufstieg_der_bereinigten_strecke():
    tid = "z4711"
    pts = [tuple(p) for p in tracks.points_from_gpx(_gpx(hr=False))]
    t0 = int(datetime(2026, 7, 5, 6, 0, tzinfo=timezone.utc).timestamp())
    dist = sum(trackfix.hav(pts[i], pts[i + 1]) for i in range(N - 1))
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,source) VALUES(?,?,?,?,?,?,?,?,?,'komoot')",
               (tid, "Komoot", "hike", t0, t0 + 5 * (N - 1), dist, 5 * (N - 1), trackfix.asc(pts)[0], trackfix.asc(pts)[1]))
    routes.store(tid, pts)
    o = _row(tid)
    r = trackfix.apply(tid, True, [0], remove_track=[0])
    assert len(routes.load(tid)) < N
    gut = _row(tid)
    db.execute("UPDATE tours SET dist_m=?,dur_s=?,up_m=?,down_m=? WHERE id=?", (o["dist_m"], o["dur_s"], o["up_m"], o["down_m"], tid))     # Komoot-Liste neu geladen
    trackfix.reapply([{"id": tid, "dist_m": o["dist_m"], "dur_s": o["dur_s"]}])
    n = _row(tid)
    assert abs(n["dist_m"] - gut["dist_m"]) < 0.01 and n["dur_s"] == gut["dur_s"] and abs(n["up_m"] - gut["up_m"]) < 0.01 < o["up_m"] - gut["up_m"]
    assert trackfix.restore(tid) and len(routes.load(tid)) == N


def test_migration_alte_tabelle():
    import sqlite3
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(db.SCHEMA)
    c.execute("DROP TABLE track_fix")
    c.execute("CREATE TABLE track_fix (id TEXT PRIMARY KEY, orig_dist REAL, orig_dur REAL, dist REAL, dur REAL, removed INTEGER, excluded INTEGER, ts INTEGER)")
    c.execute("INSERT INTO track_fix(id,orig_dist,dist) VALUES('alt',10,5)")
    c.commit()
    db.migrate(c)
    cols = {r["name"] for r in c.execute("PRAGMA table_info(track_fix)")}
    assert {"rm_n", "up", "down", "alt_n", "orig_up"} <= cols
    assert c.execute("SELECT rm_n,up FROM track_fix WHERE id='alt'").fetchone()["rm_n"] is None
