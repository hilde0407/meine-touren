"""3.133.0 – Strecke einer Buchtour für die 3D-Karte (auch mit „Nur ansehen“)."""
from tests.test_core import fresh  # noqa: F401
from tests.test_wanderfuehrer_region_3119 import _book, _client  # noqa: F401
from app import db


def test_spur_einer_buchtour(fresh):
    _book("Testbuch", n=1, lat=47.0, lon=11.0)
    gid = db.one("SELECT id FROM guide_tours WHERE book='Testbuch'")["id"]
    with _client() as c:
        d = c.get(f"/api/guides/tour/{gid}/spur").json()
        assert d["title"] and len(d["pts"]) > 1 and len(d["pts"][0]) == 2
        assert c.get("/api/guides/tour/999999/spur").status_code == 404


def test_spur_fuer_betrachter_freigegeben():
    from app import main
    assert main.VIEWER_GET.match("/api/guides/tour/5/spur")
    assert not main.VIEWER_GET.match("/api/guides/tour/5/anders")
