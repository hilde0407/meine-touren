"""3.106.0 – Gleitschirm: keine Höhenkorrektur aus dem Geländemodell (Server). Die Flughöhe (Barometer/GPS) ist der Messwert; das Geländemodell beschreibt den Boden unter dem Flug.
Gesperrt: elev.fix, POST /api/tours/<id>/elev-fix (409 mit Grund), Sammel-Korrektur der Genauigkeit der Uhren (Auswahl, Vorschau, Geräte-Flag), Datenpflege (Einzelversuch).
Erlaubt bleiben die Höhe aus der Uhr (Messwert) und das Wiederherstellen einer früheren Korrektur. Gelände = Formel (kein Netz)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_geraetequalitaet import dem  # noqa: F401,E402
from tests.test_hoehe_sammel import _seed, _wait  # noqa: E402
from tests.test_messwerte import _client  # noqa: E402
from tests.test_datenpflege_387 import _tour, _tour_row  # noqa: E402
from app import datenpflege as dp, db, devquality, elev, routes  # noqa: E402

GRUND_TEIL = "Bei Gleitschirmflügen gilt die gemessene Flughöhe"


@pytest.fixture
def gelaende(monkeypatch):
    """Einzelkorrektur ohne Netz: elev.terrain bindet seine Kachelfunktion beim Definieren, darum die ganze Funktion ersetzen (Höhe = Welle)."""
    import math
    calls = []
    monkeypatch.setattr(elev, "terrain", lambda pts, **kw: (calls.append(len(pts)), [900 + 40 * math.sin(i / 7.0) for i in range(len(pts))])[1])
    return calls


def _flug(tid, **kw):
    pts = _tour(tid, **kw)
    db.execute("UPDATE tours SET sport='paraglide' WHERE id=?", (tid,))
    return pts


def test_api_elev_fix_antwortet_fuer_gleitschirm_mit_409_und_grund(dem, gelaende):
    c = _client()
    _flug("t1")
    _tour("t2")                                                         # Wanderung: geht wie bisher
    vorher = routes.path_full("t1").read_text()
    r = c.post("/api/tours/t1/elev-fix")
    assert r.status_code == 409 and r.json()["detail"] == elev.GELAENDE_GESPERRT and r.json()["detail"].startswith(GRUND_TEIL)
    assert "Geländemodell" in r.json()["detail"] and "Uhr" in r.json()["detail"]                 # sagt, was stattdessen geht
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t1'") is None and routes.path_full("t1").read_text() == vorher    # nichts geändert
    assert not elev.orig_path("t1").exists() and gelaende == []                                    # nicht einmal Gelände abgefragt
    ok = c.post("/api/tours/t2/elev-fix")
    assert gelaende, 'Wanderung: Gelände abgefragt'
    assert ok.status_code == 200 and ok.json()["up_m"] >= 0 and db.one("SELECT 1 x FROM elev_fix WHERE id='t2'")
    with pytest.raises(elev.GelaendeGesperrt):
        elev.fix("t1")


def test_auch_eine_liste_mit_gleitschirm_und_unbekannte_tour(dem):
    c = _client()
    _tour("t3")
    db.execute("UPDATE tours SET sport='paraglide,hike' WHERE id='t3'")
    assert elev.ohne_gelaende("hike,paraglide") and elev.ohne_gelaende("paraglide") and not elev.ohne_gelaende("hike") and not elev.ohne_gelaende(None)
    assert c.post("/api/tours/t3/elev-fix").status_code == 409                                    # Liste mit Gleitschirm: wie die Flug-Ansicht (gsIstFlug) ein Flug
    assert c.post("/api/tours/gibt-es-nicht/elev-fix").status_code == 404


def test_frueher_korrigierter_flug_laesst_sich_wiederherstellen(dem, gelaende):
    c = _client()
    _tour("t1")
    assert c.post("/api/tours/t1/elev-fix").status_code == 200                                  # als Wanderung korrigiert (Altbestand)
    korrigiert = _tour_row("t1")["up_m"]
    db.execute("UPDATE tours SET sport='paraglide' WHERE id='t1'")
    assert c.post("/api/tours/t1/elev-fix").status_code == 409                                  # erneut berechnen: gesperrt
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t1'") and _tour_row("t1")["up_m"] == korrigiert
    assert c.post("/api/tours/t1/elev-restore").json() == {"ok": True}                           # Original wiederherstellen: erlaubt
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t1'") is None and _tour_row("t1")["up_m"] != korrigiert


def test_hoehe_aus_der_uhr_bleibt_erlaubt():
    from tests.test_puls import _zepp_tour, _ZApi
    _zepp_tour()
    db.execute("UPDATE tours SET sport='paraglide' WHERE id='k55'")
    r = elev.zepp_fix("k55", _ZApi())                                                            # Messwert der barometrischen Uhr, kein Gelände
    assert r["orig_up"] == 900.0 and db.one("SELECT src FROM elev_fix WHERE id='k55'")["src"] == "zepp"


def test_geraete_flag_wird_fuer_gleitschirm_nicht_mehr_vorgeschlagen(dem, monkeypatch):
    _tour("t1", dist=10000, up=300)
    _tour("t2", dist=10000, up=300)
    db.execute("UPDATE tours SET sport='paraglide' WHERE id='t1'")
    row = lambda tid: {"tour_id": tid, "h_state": "ok", "up_dev": 900.0, "up_dem": 300.0, "h_src": None, "dist_plausible": 1, "dist_ratio": 1.0, "dist_dev_m": 10000,
                       "dist_tour_m": 10000, "gps_jumps": 0, "gps_gap_pct": 0, "hr_bad_pct": 0, "device_id": 1}
    assert [f["kind"] for f in devquality.open_flags(row("t2"), False, False)] == ["height"]       # Wanderung: Höhenfehler wie bisher
    assert devquality.open_flags(row("t1"), False, False) == []                                    # Gleitschirm: kein Vorschlag
    assert [x["action"] for x in devquality._suggestions("t1", devquality.open_flags(row("t1"), False, False), "zepp", False)] == []
    monkeypatch.setattr(devquality, "_current_rows", lambda: ({1: [row("t1")]}, {}, {}))
    assert dp.hoehe_lage() == {"behebbar": [], "nicht": [], "geprueft": []}


def test_sammel_korrektur_nimmt_keine_gleitschirmfluege(dem):
    c, d = _seed(dem)
    vor = c.get(f"/api/devices/{d}/quality/fix-preview").json()
    ids = [t["id"] for t in vor["tours"]]
    assert len(ids) >= 3
    fl = ids[:2]
    db.execute("UPDATE tours SET sport='paraglide' WHERE id IN (?,?)", fl)
    nach = c.get(f"/api/devices/{d}/quality/fix-preview").json()
    assert [t["id"] for t in nach["tours"]] == ids[2:] and nach["total"] == vor["total"] - 2           # Vorschau ohne Flüge
    r = c.post(f"/api/devices/{d}/quality/fix", json={"method": "dem", "tours": ids})
    assert r.status_code == 200 and r.json()["n"] == len(ids) - 2 and r.json()["ignored"] == 2
    _wait()
    assert {x["id"] for x in db.query("SELECT id FROM elev_fix")} == set(ids[2:])
    for tid in fl:
        assert db.one("SELECT up_m FROM tours WHERE id=?", (tid,))["up_m"] == 100                    # unberührt
    dv = [x for x in c.get("/api/devices/quality").json()["devices"] if x["id"] == d][0]
    assert dv["flagged_height"] == 0                                                              # nichts Offenes mehr, die Flüge zählen nicht
    assert c.post(f"/api/devices/{d}/quality/fix", json={"method": "dem", "tours": fl}).status_code == 400


def test_sammel_job_ueberspringt_einen_flug_als_absicherung(dem):
    """Selbst wenn ein Flug in der Anforderung steht (Sportart zwischen Start und Lauf geändert): der Lauf lässt ihn aus, ohne Fehler und ohne Abbruch."""
    from app import ctx, devbatch, jobs
    c, d = _seed(dem)
    ids = [t["id"] for t in c.get(f"/api/devices/{d}/quality/fix-preview").json()["tours"]]
    devbatch._REQ[ctx.uid() or ""] = {"batch": "b3106", "device": d, "method": "dem", "tours": ids[:2]}
    db.execute("UPDATE tours SET sport='paraglide' WHERE id=?", (ids[0],))
    r = devbatch.run(tile_max=500)
    assert not r.get("aborted") and db.one("SELECT 1 x FROM elev_fix WHERE id=?", (ids[0],)) is None and db.one("SELECT 1 x FROM elev_fix WHERE id=?", (ids[1],))
    assert db.one("SELECT up_m FROM tours WHERE id=?", (ids[0],))["up_m"] == 100
    assert any("bei Gleitschirmflügen gilt die gemessene Flughöhe" in ln for ln in jobs.snapshot()["log"])


def test_datenpflege_einzelversuch_fuer_gleitschirm_409(dem):
    c = _client()
    _flug("t1", dist=5000, up=2000)
    r = c.post("/api/datenpflege/hoehe/t1/versuchen")
    assert r.status_code == 409 and r.json()["detail"] == elev.GELAENDE_GESPERRT
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t1'") is None and dem == []
