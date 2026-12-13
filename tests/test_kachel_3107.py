"""3.107.0 – Kachel-Proxy /tiles/<anbieter>/z/x/y für den 3D-Flug: höchste Stufe je Anbieter (Höhen 15, Karte und Satellit bis 18/19), ungültige Werte -> 4xx ohne Abruf beim Anbieter,
nur feste Hosts, Zwischenspeicher wie bisher (zweiter Abruf ohne Anbieter)."""
import sys
from pathlib import Path
from urllib.parse import urlparse

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_kachel_proxy import _R, _client, _setup  # noqa: E402

HOSTS = {"tile.openstreetmap.org", "tile.opentopomap.org", "server.arcgisonline.com", "s3.amazonaws.com"}


@pytest.fixture
def calls(monkeypatch, tmp_path):
    extras = _setup(monkeypatch, tmp_path)
    monkeypatch.setattr(extras, "TILE_RATE", 10000)
    got = []

    def get(url, **k):
        got.append(url)
        return _R(200, b"\x89PNG-" + url.encode())
    monkeypatch.setattr(extras.requests, "get", get)
    return got, extras, tmp_path


@pytest.mark.parametrize("stil,z,ok", [("dem", 14, True), ("dem", 15, True), ("dem", 16, False), ("dem", 18, False), ("osm", 17, True), ("osm", 18, True), ("osm", 19, True), ("osm", 20, False),
                                       ("sat", 17, True), ("sat", 18, True), ("sat", 19, True), ("sat", 20, False), ("topo", 17, True), ("topo", 18, False), ("osm", 0, True)])
def test_zoomgrenzen_je_anbieter(calls, stil, z, ok):
    got, extras, _ = calls
    x = y = min(2 ** z - 1, 3)
    with _client() as c:
        r = c.get(f"/tiles/{stil}/{z}/{x}/{y}")
    assert (r.status_code == 200) == ok, (stil, z, r.status_code)
    assert (len(got) == 1) == ok                                                       # ungültige Stufe: nie ein Abruf beim Anbieter
    if ok:
        assert urlparse(got[0]).hostname in HOSTS
        assert (stil == "sat") == (r.headers["content-type"] == "image/jpeg")


@pytest.mark.parametrize("pfad", ["/tiles/osm/17/131072/5", "/tiles/osm/17/5/131072", "/tiles/osm/17/-1/5", "/tiles/osm/17/5/-1", "/tiles/osm/-1/0/0", "/tiles/osm/18/262144/0", "/tiles/dem/15/32768/0",
                                  "/tiles/osm/17/abc/5", "/tiles/osm/17/5/1.5", "/tiles/osm/x/1/1", "/tiles/xyz/5/1/1", "/tiles/..%2Fetc/5/1/1", "/tiles/osm/99999999999999999999/1/1", "/tiles/osm/5/99999999999999999999/1",
                                  "/tiles/OSM/5/1/1", "/tiles/osm%00/5/1/1", "/tiles/sat/19/524288/0"])
def test_ungueltige_werte_4xx_ohne_abruf(calls, pfad):
    got, _, _ = calls
    with _client() as c:
        r = c.get(pfad, follow_redirects=False)
    assert 400 <= r.status_code < 500, (pfad, r.status_code)
    assert got == []


def test_hoechste_zulaessige_kachelnummer_geht_und_nur_feste_hosts(calls):
    got, _, _ = calls
    with _client() as c:
        for stil, z in (("osm", 18), ("sat", 18), ("dem", 14), ("topo", 15)):
            n = 2 ** z - 1
            assert c.get(f"/tiles/{stil}/{z}/{n}/{n}").status_code == 200
            assert c.get(f"/tiles/{stil}/{z}/{n + 1}/0").status_code == 404
    assert len(got) == 4 and {urlparse(u).hostname for u in got} <= HOSTS and all(u.startswith("https://") for u in got)


def test_zwischenspeicher_zweiter_abruf_ohne_anbieter_auch_bei_stufe_18(calls):
    got, extras, tmp = calls
    with _client() as c:
        a = c.get("/tiles/sat/18/139000/90800")
        b = c.get("/tiles/sat/18/139000/90800")
        d = c.get("/tiles/dem/14/8700/5700")
    assert a.status_code == b.status_code == d.status_code == 200 and a.content == b.content
    assert len(got) == 2 and "max-age=86400" in b.headers["cache-control"]
    assert (tmp / "tiles" / "sat" / "18" / "139000" / "90800.png").exists()


def test_abrufgrenze_fuer_das_gelaende_reicht_fuer_den_start(monkeypatch, tmp_path):
    from app import extras
    # Gelände: ~250 Kacheln beim Start, dazu Stilwechsel (~210) und Bodenbilder: 1200 je Minute (nicht 600)
    assert extras.TILE_RATE >= 1000 and extras.TILE_MAXZ == {"osm": 19, "topo": 17, "sat": 19, "dem": 15}
