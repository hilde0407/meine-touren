"""3.127.2: Ein Nur-ansehen-Zugang (Betrachter) darf die Seiten „Tagesübersicht“, „Flug“ und „Ski“ öffnen: Sie laden die Strecke über flug-gpx / ski-gpx / ski-pisten und
die Wegpunkte über wps (reine Lesepfade). Schreibzugriffe bleiben gesperrt."""
import pytest

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_komoot_privat_358 import _client, _gpx


@pytest.mark.parametrize("pfad", ["flug-gpx", "ski-gpx", "ski-pisten", "wps"])
def test_regex_lesepfade(pfad):
    from app import main
    assert main.VIEWER_GET.match(f"/api/tours/g1/{pfad}")


def test_betrachter_sieht_tagesuebersicht_daten_aber_aendert_nichts():
    with _client() as c:
        assert c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"}).status_code == 200
        tid = c.post("/api/record/upload", json={"gpx": _gpx(), "name": "Gipfeltour", "sport": "hike"}).json()["id"]
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        v = _client()
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        for pfad in ("flug-gpx", "ski-gpx", "ski-pisten", "wps"):
            r = v.get(f"/api/tours/{tid}/{pfad}")
            assert r.status_code != 403, (pfad, r.status_code, r.text[:100])
        r = v.get(f"/api/tours/{tid}/flug-gpx")
        assert r.status_code == 200 and "<trkpt" in r.text
        # Schreiben bleibt verboten (auch auf denselben Pfaden)
        assert v.post(f"/api/tours/{tid}/wps", json={}).status_code == 403
        assert v.delete(f"/api/tours/{tid}/wps").status_code == 403
        assert v.post(f"/api/tours/{tid}/safety", json={"level": 1}).status_code == 403
        # Nicht freigegeben bleiben zum Beispiel Datenpflege und Sicherheitsangaben
        assert v.get("/api/datenpflege").status_code == 403
        assert v.get(f"/api/tours/{tid}/safety").status_code == 403


def test_betrachter_bekommt_foto_adressen_fuer_den_fernseher():
    """3.128.2: „Auf Fernseher streamen“ holt die Adressen per POST /api/cast/urls; das muss auch mit „nur ansehen“ gehen, andere POSTs nicht."""
    with _client() as c:
        assert c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"}).status_code == 200
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        v = _client()
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        r = v.post("/api/cast/urls", json={"ids": [1]})
        assert r.status_code == 200, r.text
        assert "urls" in r.json()
        assert v.post("/api/cast/urls/x", json={}).status_code == 403
        assert v.get("/api/cast/pruefen").status_code == 403
