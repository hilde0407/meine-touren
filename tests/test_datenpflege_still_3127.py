"""3.127.0 Datenpflege: „Nicht mehr anzeigen“ statt „Ausblenden“ bei „Unplausible Touren“. Die Tour bleibt sichtbar, ihre Fotos bleiben zugeordnet; sie zählt nicht mehr
(Zeile, Liste, „Alles Sinnvolle beheben“); dauerhaft (auch nach Änderung des Tracks); Rückweg „Wieder anzeigen“. Ausblenden einer Tour mit Fotos fragt zuerst (409), fest zugeordnete
Fotos bleiben, Einblenden holt alle zurück; Hinweis „n davon gehören zu ausgeblendeten Touren“. Künstliche Touren, kein Netz."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_messwerte import _client  # noqa: E402
from tests.test_datenpflege_fahrt_3126 import ENDE, _liste, _pruefen, _tour, _zeile, _beheben  # noqa: E402
from app import datenpflege as dp, db, trackfix  # noqa: E402


def _fotos(tid, n, manual=0):
    t = db.one("SELECT start_ts FROM tours WHERE id=?", (tid,))["start_ts"]
    for i in range(n):
        db.execute("INSERT INTO photos(path,taken_ts,tour_id,manual) VALUES(?,?,?,?)", (f"/x/{tid}_{manual}_{i}.jpg", t + 60 + i, tid, manual))


def _n_fotos(tid):
    return db.one("SELECT COUNT(*) n FROM photos WHERE tour_id=?", (tid,))["n"]


def test_nicht_mehr_anzeigen_zaehlt_nicht_mehr_tour_und_fotos_bleiben():
    c = _client()
    a = _tour("A", ENDE)
    b = _tour("B", ENDE)
    _fotos(a, 3)
    _pruefen(c)
    assert _zeile(c)["n"] == 2 and _zeile(c)["n_fahrt_fix"] == 2
    r = c.post(f"/api/datenpflege/still/{a}")
    assert r.status_code == 200 and r.json() == {"ok": True, "tour": a, "still": True}
    assert _zeile(c)["n"] == 1 and list(_liste(c)) == [b]                          # Zähler sinkt, Liste auch – sofort
    assert _zeile(c)["n_fahrt_fix"] == 1
    assert c.get("/api/datenpflege").json()["vorschlaege"] >= 1
    assert a in {t["id"] for t in c.get("/api/tours").json()}                       # Tour bleibt sichtbar
    assert _n_fotos(a) == 3 and db.one("SELECT COUNT(*) n FROM photos WHERE tour_id IS NULL")["n"] == 0
    assert c.get("/api/datenpflege").json()["werkzeuge"]["still"] == 1
    assert c.get("/api/datenpflege").json()["werkzeuge"]["ausgeblendet"] == 0
    assert [t["id"] for t in c.get("/api/datenpflege/still").json()["touren"]] == [a]
    # „Alles Sinnvolle beheben“ fasst die markierte Tour nicht an
    orig = db.one("SELECT dist_m FROM tours WHERE id=?", (a,))["dist_m"]
    _beheben(c)
    assert db.one("SELECT dist_m FROM tours WHERE id=?", (a,))["dist_m"] == orig and _zeile(c)["n"] == 0
    assert db.one("SELECT dist_m FROM tours WHERE id=?", (b,))["dist_m"] < orig


def test_dauerhaft_auch_nach_aenderung_des_tracks_und_rueckweg():
    c = _client()
    a = _tour("A", ENDE)
    _pruefen(c)
    assert c.post(f"/api/datenpflege/still/{a}").status_code == 200
    trackfix.apply(a, True, [0], remove_track=[0])                                  # Track geändert
    _pruefen(c)
    assert _zeile(c)["n"] == 0                                                      # dauerhaft: bleibt still
    assert c.delete(f"/api/datenpflege/still/{a}").json()["still"] is False         # Rückweg
    assert c.get("/api/datenpflege").json()["werkzeuge"]["still"] == 0
    assert c.delete(f"/api/datenpflege/still/{a}").status_code == 404
    assert c.post("/api/datenpflege/still/gibtesnicht").status_code == 404


def test_zurueck_nimmt_die_meldung_wieder_auf():
    c = _client()
    a = _tour("A", ENDE)
    _pruefen(c)
    c.post(f"/api/datenpflege/still/{a}")
    assert _zeile(c)["n"] == 0
    c.delete(f"/api/datenpflege/still/{a}")
    assert _zeile(c)["n"] == 1 and list(_liste(c)) == [a]


def test_ausblenden_mit_fotos_fragt_erst_feste_fotos_bleiben_einblenden_holt_zurueck():
    c = _client()
    a = _tour("A", ENDE)
    _fotos(a, 2, manual=0)
    _fotos(a, 1, manual=1)
    r = c.post(f"/api/tours/{a}/hide", json={"hide": True})
    assert r.status_code == 409 and r.json()["fotos"] == 2 and r.json()["rueckfrage"] and "verlieren die Zuordnung" in r.json()["detail"]
    assert a in {t["id"] for t in c.get("/api/tours").json()} and _n_fotos(a) == 3     # nichts geschehen
    assert c.post(f"/api/tours/{a}/hide", json={"hide": True, "bestaetigt": True}).status_code == 200
    assert a not in {t["id"] for t in c.get("/api/tours").json()}
    assert db.one("SELECT COUNT(*) n FROM photos WHERE tour_id IS NULL")["n"] == 2        # nur die automatisch zugeordneten
    assert db.one("SELECT COUNT(*) n FROM photos WHERE tour_id=? AND manual=1", (a,))["n"] == 1   # die fest zugeordneten bleiben
    assert _zeile(c, "fotos_ohne_tour")["n_ausgeblendet"] == 2                            # Hinweis: gehören zu ausgeblendeten Touren
    assert c.post(f"/api/tours/{a}/hide", json={"hide": False}).status_code == 200
    assert _n_fotos(a) == 3 and _zeile(c, "fotos_ohne_tour")["n"] == 0 and _zeile(c, "fotos_ohne_tour")["n_ausgeblendet"] == 0


def test_ausblenden_ohne_fotos_geht_ohne_rueckfrage():
    c = _client()
    a = _tour("A", ENDE)
    assert c.post(f"/api/tours/{a}/hide", json={"hide": True}).status_code == 200
    assert c.get("/api/datenpflege").json()["werkzeuge"]["ausgeblendet"] == 1
