"""3.84.0: Ausreißer (Lage und Höhe) einheitlich erkennen, angleichen (entfernen oder interpolieren), Summen neu rechnen, Original wiederherstellen."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh  # noqa: F401
from app import db, tracks, trackfix as tf  # noqa

M_LAT = 1 / 110540.0          # Grad je Meter nach Norden


def line(n=40, dt=5, step_m=6.0, alt=lambda i: 1500.0):
    """Gerade Strecke nach Norden: Punkte [lat,lng,alt,t_ms], Abstand step_m alle dt Sekunden (6 m / 5 s = 4,3 km/h)."""
    return [[46.5 + i * step_m * M_LAT, 10.0, alt(i), i * dt * 1000] for i in range(n)]


def jump(p, m):
    p[0] += m * M_LAT


# ---------------------------------------------------------------- Lage: Erkennung
def test_single_point_out_and_back_is_spike():
    p = line()
    jump(p[10], 2000)                                   # 2 km Luftlinie weg, nächster Punkt 5 s später wieder auf der Spur
    assert tf.find_spikes(p, 25) == [10]


def test_two_km_in_a_few_seconds_run_of_points_returning():
    p = line(dt=2, step_m=2.5)
    for i in (12, 13, 14):
        jump(p[i], 2000)
    assert tf.find_spikes(p, 25) == [12, 13, 14]


def test_persistent_jump_is_no_outlier():
    """GPS-Verlust mit Weiterlaufen an anderer Stelle: alle Folgepunkte liegen dort – nichts wird gelöscht."""
    p = line()
    for i in range(10, 40):
        jump(p[i], 2000)
    assert tf.find_spikes(p, 25) == []


def test_return_only_after_more_than_look_points_is_no_outlier():
    p = line(n=60)
    for i in range(10, 10 + tf.LOOK + 3):
        jump(p[i], 2000)
    assert tf.find_spikes(p, 25) == []
    q = line(n=60)
    for i in range(10, 10 + tf.LOOK):                   # genau LOOK Punkte weg, dann zurück
        jump(q[i], 2000)
    assert tf.find_spikes(q, 25) == list(range(10, 10 + tf.LOOK))


def test_limit_depends_on_sport_kind():
    """~50 km/h über 10 s (139 m): zu Fuß unmöglich, mit dem Rad möglich."""
    def make():
        p = line(dt=10, step_m=10)
        jump(p[8], 139)
        return p
    assert tf.find_spikes(make(), tf.SPIKE_KMH["walk"]) == [8]
    assert tf.find_spikes(make(), tf.SPIKE_KMH["bike"]) == []
    assert tf.kind("hike") == "walk" and tf.kind("mtb") == "bike" and tf.kind("jogging") == "run"


def test_boundary_just_below_and_above_limit():
    """Tempo 24 km/h (Sprung ab Vorpunkt) bleibt, 26 km/h zählt – jeweils bei Rückkehr zur Spur."""
    def make(kmh):
        p = line(dt=10, step_m=10)
        jump(p[8], kmh / 3.6 * 10 - 10)                 # Abstand über 10 s ≈ kmh (der Folgepunkt kehrt zurück)
        return p
    assert tf.find_spikes(make(24), 25) == []
    assert tf.find_spikes(make(30), 25) == [8]


def test_small_noise_under_min_distance_is_ignored():
    p = line(dt=1, step_m=1.0)
    jump(p[10], 30)                                     # 30 m in 1 s = 108 km/h, aber unter SPIKE_MIN_M (GPS-Rauschen)
    assert tf.find_spikes(p, 25) == []


def test_start_point_outlier_found_end_point_not():
    p = line()
    jump(p[0], 3000)
    assert tf.find_spikes(p, 25) == [0]
    q = line()
    jump(q[-1], 3000)
    assert tf.find_spikes(q, 25) == []


def test_without_times_only_large_jumps():
    p = [[a, b, c, None] for a, b, c, _ in line()]
    jump(p[10], 200)
    assert tf.find_spikes(p, 25) == []
    jump(p[10], 1500)
    assert tf.find_spikes(p, 25) == [10]


def test_duplicate_timestamps_do_not_divide_by_zero():
    p = line()
    p[11][3] = p[10][3]
    jump(p[10], 2000)
    assert tf.find_spikes(p, 25) == [10]


def test_too_few_points():
    assert tf.find_spikes(line(n=2), 25) == []
    assert tf.find_alt_spikes(line(n=2), "walk") == []


# ---------------------------------------------------------------- Höhe
def test_altitude_spike_out_and_back():
    p = line()
    p[15][2] += 300
    assert tf.find_alt_spikes(p, "walk") == [15]


def test_altitude_persistent_step_is_no_outlier():
    p = line(alt=lambda i: 1500.0 if i < 20 else 1600.0)
    assert tf.find_alt_spikes(p, "walk") == []


def test_altitude_normal_climb_and_small_noise_ignored():
    p = line(alt=lambda i: 1500.0 + i * 2.5)            # 0,5 m/s
    p[10][2] += 20                                      # unter ALT_MIN_M
    assert tf.find_alt_spikes(p, "walk") == []


def test_altitude_limit_by_time_gap():
    """Große Höhenänderung nach langer Pause (Seilbahn) ist erlaubt, wenn die Zeit sie erklärt (bike: 12 m/s)."""
    p = line(dt=60, alt=lambda i: 1500.0)
    p[10][2] += 300                                     # 300 m in 60 s = 5 m/s: für Rad möglich, für Wanderer (5 m/s) an der Grenze → nicht darüber
    assert tf.find_alt_spikes(p, "bike") == []


def test_altitude_none_values_skipped():
    p = line()
    p[5][2] = None
    p[15][2] += 300
    assert tf.find_alt_spikes(p, "walk") == [15]


def test_altitude_without_times_needs_100_m():
    p = [[a, b, c, None] for a, b, c, _ in line()]
    p[15][2] += 80
    assert tf.find_alt_spikes(p, "walk") == []
    p[15][2] += 100
    assert tf.find_alt_spikes(p, "walk") == [15]


# ---------------------------------------------------------------- Angleichen
def test_interpolate_keeps_points_and_times_and_lies_on_line():
    p = line()
    jump(p[10], 2000)
    p[10][2] = 1800
    q = tf.interpolate(p, [10])
    assert len(q) == len(p) and [x[3] for x in q] == [x[3] for x in p]
    ref = line()
    assert abs(q[10][0] - ref[10][0]) < 1e-6 and abs(q[10][2] - 1500) < 0.1


def test_interpolate_alt_only_keeps_position():
    p = line()
    p[15][2] += 300
    q = tf.interpolate(p, [15], alt_only=True)
    assert q[15][0] == p[15][0] and abs(q[15][2] - 1500) < 0.1


def test_interpolate_run_at_start_uses_next_good_neighbour():
    p = line()
    jump(p[0], 3000)
    q = tf.interpolate(p, [0])
    assert abs(q[0][0] - p[1][0]) < 1e-6


def test_detect_modes_and_sums():
    p = line(n=60)
    jump(p[20], 2000)
    for i in (40, 41, 42):                              # ein einzelner Punkt würde schon die Glättung (Median 3) des Aufstiegs tilgen
        p[i][2] += 250
    r = tf.detect(p, "hike", "remove")
    assert r["pos"] == [20] and len(r["base"]) == 59 and len(r["alt"]) == 3
    i = tf.detect(p, "hike", "interpolate")
    assert len(i["base"]) == 60
    assert tf.asc(p)[0] > tf.asc(r["fixed"])[0] + 100          # der Höhenausreißer machte Aufstieg


def test_limit_table_is_shared_with_device_quality():
    from app import devquality
    for k, v in tf.SPIKE_KMH.items():
        assert abs(devquality.JUMP_MS[k] * 3.6 - v) < 1e-9
    assert tf.LIMITS["walk"][0] == tf.SPIKE_KMH["walk"] == 25


# ---------------------------------------------------------------- Ganze Tour
def _gpx(alt_spike=True, pos_spike=True):
    t0 = datetime(2026, 7, 5, 6, 0, tzinfo=timezone.utc)
    pts = []
    for i in range(400):
        lat = 46.5 + i * 0.00005 + (0.02 if pos_spike and i == 100 else 0)       # 2,2 km Sprung bei 5 s Abstand
        ele = 1500 + i * 0.2 + (400 if alt_spike and 200 <= i <= 202 else 0)
        t = (t0 + timedelta(seconds=5 * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        pts.append(f'<trkpt lat="{lat:.6f}" lon="10.000000"><ele>{ele}</ele><time>{t}</time></trkpt>')
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + "".join(pts) + "</trkseg></trk></gpx>"


def test_apply_remove_recalculates_sums_and_restore_returns_original():
    t, _ = tracks.adopt(_gpx(), "a1.gpx", name="Ausreißer A")
    tid = t["id"]
    d0 = db.one("SELECT dist_m,up_m,down_m FROM tours WHERE id=?", (tid,))
    a = tf.analyse(tid)
    assert a["n_spikes"] == 1 and a["n_alt"] == 3 and a["up_delta"] > 100
    r = tf.apply(tid, True, [])
    d1 = db.one("SELECT dist_m,up_m,down_m FROM tours WHERE id=?", (tid,))
    assert d1["dist_m"] < d0["dist_m"] * 0.5 and d1["up_m"] < d0["up_m"] - 100 and r["alt_fixed"] == 3
    assert len(tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))) == 399
    assert max(p[2] for p in tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))) < 1600
    assert tf.orig_gpx(tid).exists()                                        # Originaldatei bleibt
    fx = db.one("SELECT * FROM track_fix WHERE id=?", (tid,))
    assert fx["alt_n"] == 3 and fx["mode"] == "remove" and abs(fx["orig_up"] - d0["up_m"]) < 1e-6
    assert tf.restore(tid)
    d2 = db.one("SELECT dist_m,up_m,down_m FROM tours WHERE id=?", (tid,))
    assert abs(d2["dist_m"] - d0["dist_m"]) < 1 and abs(d2["up_m"] - d0["up_m"]) < 1e-6 and abs(d2["down_m"] - d0["down_m"]) < 1e-6
    assert len(tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))) == 400


def test_apply_interpolate_keeps_point_count():
    t, _ = tracks.adopt(_gpx(), "a2.gpx", name="Ausreißer B")
    tid = t["id"]
    d0 = db.one("SELECT dist_m FROM tours WHERE id=?", (tid,))["dist_m"]
    r = tf.apply(tid, True, [], mode="interpolate")
    assert r["mode"] == "interpolate" and r["removed"] == 1
    pts = tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))
    assert len(pts) == 400
    assert abs(pts[100][0] - (46.5 + 100 * 0.00005)) < 2e-5                  # Punkt liegt wieder auf der Linie
    assert db.one("SELECT dist_m FROM tours WHERE id=?", (tid,))["dist_m"] < d0 * 0.5
    assert tf.analyse(tid)["fixed"] is True


def test_apply_rejects_unknown_mode():
    t, _ = tracks.adopt(_gpx(), "a3.gpx", name="Ausreißer C")
    try:
        tf.apply(t["id"], True, [], mode="loeschen")
        assert False
    except ValueError:
        pass


def test_height_fix_has_priority_over_ascent_recalculation():
    t, _ = tracks.adopt(_gpx(pos_spike=False), "a4.gpx", name="Ausreißer D")
    tid = t["id"]
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts) VALUES(?,?,?,?,?,?)", (tid, 1.0, 1.0, 55.0, 12.0, 1))
    db.execute("UPDATE tours SET up_m=55, down_m=12 WHERE id=?", (tid,))
    tf.apply(tid, True, [])
    row = db.one("SELECT up_m,down_m FROM tours WHERE id=?", (tid,))
    assert row["up_m"] == 55 and row["down_m"] == 12
    tf.restore(tid)
    assert db.one("SELECT up_m FROM tours WHERE id=?", (tid,))["up_m"] == 55          # restore berührt die Höhenkorrektur nicht


def test_clean_track_has_no_outliers_and_endpoint():
    import app.more as more
    t, _ = tracks.adopt(_gpx(False, False), "a5.gpx", name="Sauber")
    o = more.api_ausreisser(t["id"])
    assert o["n"] == 0 and o["pos"] == [] and o["alt"] == [] and o["fixed"] is False
    t2, _ = tracks.adopt(_gpx(), "a6.gpx", name="Mit Ausreißern")
    o2 = more.api_ausreisser(t2["id"])
    assert o2["n_pos"] == 1 and o2["n_alt"] == 3 and len(o2["pos"]) == 1 and o2["alt"][0]["dh"] >= 300
    more.api_trackfix_apply(t2["id"], {"spikes": True, "mode": "interpolate"})
    o3 = more.api_ausreisser(t2["id"])
    assert o3["fixed"] is True and o3["applied"]["spikes"] == 1 and o3["applied"]["alt"] == 3


def test_diagnose_names_height_outliers():
    t, _ = tracks.adopt(_gpx(pos_spike=False), "a7.gpx", name="Nur Höhe")
    assert any("Höhen-Ausreißer" in x for x in tf.diagnose(t["id"]))
