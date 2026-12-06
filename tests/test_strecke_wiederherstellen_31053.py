"""3.105.3: Fehlt einer lokalen Tour nur die Anzeige-Strecke (routes), die Original-GPX (tracks/<id>.gpx) aber ist da, wird die Strecke ohne Netz daraus aufgebaut:
Öffnen (coords), Export (gpx), Höhe korrigieren (elev.fix), Datenpflege (Zählung „Touren ohne gespeicherte Strecke“). Ursache des Fehlens: elev.reapply verwarf bei jedem Komoot-Abgleich
Korrektur und Anzeige-Strecke lokaler Touren."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh, gpx  # noqa: F401
from tests.test_messwerte import _client  # noqa: E402
from app import datenpflege, db, elev, jobs, routes, tracks  # noqa: E402


def _lokal(name="Workout--2021-12-05--16-10-17.gpx"):
    t, _ = tracks.adopt(gpx(name), name, name="Meine Runde")
    return t["id"]


def _ohne_zeile(c):
    return next(k for k in c.get("/api/datenpflege").json()["kategorien"] if k["id"] == "ohne_strecke")


def _komoot(tid="k1"):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, "Komoot-Tour", "hike", 1600000000, 1600003600, 5000, 3600, 100, 100, 48.0, 8.0, "tour_recorded", "komoot"))
    return tid


def test_load_or_restore_baut_aus_der_gpx_auf():
    tid = _lokal()
    routes.path_full(tid).unlink(); routes.path_small(tid).unlink()
    assert routes.load(tid) is None
    pts = routes.load_or_restore(tid)
    assert pts and len(pts) > 100 and routes.path_full(tid).exists() and routes.path_small(tid).exists()
    assert routes.load(tid) == pts
    assert routes.load_or_restore("gibt-es-nicht") is None


def test_coords_und_gpx_ohne_anzeige_strecke():
    c = _client()
    tid = _lokal()
    routes.path_full(tid).unlink(); routes.path_small(tid).unlink()
    r = c.get(f"/api/tours/{tid}/gpx")
    assert r.status_code == 200 and "<trkpt" in r.text and routes.path_full(tid).exists()      # vorher 404 „Strecke noch nicht geladen“
    routes.path_full(tid).unlink()
    r = c.get(f"/api/tours/{tid}/coords")
    assert r.status_code == 200 and len(r.json()) > 100 and routes.path_full(tid).exists()


def test_gpx_ohne_beides_sagt_es_ehrlich():
    c = _client()
    tid = _lokal()
    for p in (routes.path_full(tid), routes.path_small(tid), tracks.gpx_file(tid)):
        p.unlink()
    r = c.get(f"/api/tours/{tid}/gpx")
    assert r.status_code == 404 and "Original-GPX fehlen" in r.json()["detail"]
    k = _komoot()
    r = c.get(f"/api/tours/{k}/gpx")
    assert r.status_code == 404 and "Komoot" in r.json()["detail"]


def test_elev_fix_stellt_die_strecke_selbst_her(monkeypatch):
    tid = _lokal()
    routes.path_full(tid).unlink(); routes.path_small(tid).unlink()
    monkeypatch.setattr(elev, "terrain", lambda pts, **kw: [500.0 + i * 0.1 for i in range(len(pts))])
    r = elev.fix(tid)                                  # vorher RuntimeError „Keine Streckenpunkte vorhanden“
    assert r["up_m"] >= 0 and routes.path_full(tid).exists()
    assert db.one("SELECT 1 x FROM elev_fix WHERE id=?", (tid,))


def test_datenpflege_zaehlt_nur_ohne_gpx_und_stellt_still_her():
    c = _client()
    a = _lokal("Workout--2021-12-05--16-10-17.gpx")           # nur Anzeige-Strecke fehlt
    b = _lokal("Workout--2021-12-06--16-10-17.gpx")           # beides fehlt
    k = _komoot()                                             # Komoot ohne Strecke
    for p in (routes.path_full(a), routes.path_small(a), routes.path_full(b), routes.path_small(b), tracks.gpx_file(b)):
        p.unlink()
    z = _ohne_zeile(c)
    assert routes.path_full(a).exists()                        # still wiederhergestellt
    assert z["n"] == 2 and z["n_lokal"] == 1
    ids = {t["id"]: t for t in c.get("/api/datenpflege/liste/ohne_strecke").json()["touren"]}
    assert set(ids) == {b, k} and ids[b]["local"] is True and ids[k]["local"] is False
    assert any("1 Strecke aus der Original-GPX wiederhergestellt" in x for x in jobs._s()["log"])
    assert tracks.restore_missing_routes() == []               # nichts mehr zu tun
    assert _ohne_zeile(c)["n"] == 2


def test_datenpflege_komoot_unveraendert():
    c = _client()
    _komoot()
    z = _ohne_zeile(c)
    assert z["n"] == 1 and z["n_lokal"] == 0


def test_elev_reapply_laesst_lokale_touren_in_ruhe():
    tid = _lokal()
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts) VALUES(?,?,?,?,?,?)", (tid, 900, 900, 100, 100, 1))
    elev.reapply([])                                           # Komoots Liste kennt die lokale Tour nicht
    assert db.one("SELECT 1 x FROM elev_fix WHERE id=?", (tid,)) and routes.path_full(tid).exists()
    k = _komoot("k2")
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts) VALUES(?,?,?,?,?,?)", (k, 500, 500, 100, 100, 1))
    elev.reapply([{"id": k, "up_m": 777}])                     # Komoot hat selbst geändert: Korrektur verwerfen (unverändertes Verhalten)
    assert not db.one("SELECT 1 x FROM elev_fix WHERE id=?", (k,))
