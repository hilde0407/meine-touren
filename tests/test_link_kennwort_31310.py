"""3.131.0: freiwilliges Kennwort für geteilte Links – ohne richtiges Kennwort weder Seite noch Daten noch Fotos."""
from tests.test_core import fresh  # noqa: F401
from tests.test_komoot_privat_358 import _client, _gpx


def test_link_mit_kennwort():
    with _client() as c:
        assert c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"}).status_code == 200
        tid = c.post("/api/record/upload", json={"gpx": _gpx(), "name": "Gipfeltour", "sport": "hike"}).json()["id"]
        tok = c.post(f"/api/tours/{tid}/share", json={"days": 7}).json()["token"]
        g = _client()
        assert g.get(f"/api/public/{tok}").status_code == 200
        assert c.patch(f"/api/share/{tok}", json={"password": "abc"}).status_code == 400
        r = c.patch(f"/api/share/{tok}", json={"password": "Gipfel-77"})
        assert r.status_code == 200 and r.json()["pw"]
        zeile = [x for x in c.get("/api/shares").json() if x["token"] == tok][0]
        assert zeile["pw"] and "scrypt" not in str(zeile)
        for pfad in (f"/api/public/{tok}", f"/api/public/{tok}/comments", f"/pub/{tok}/photo/1"):
            assert g.get(pfad).status_code == 401, pfad
        seite = g.get(f"/s/{tok}")
        assert seite.status_code == 401 and 'name="kennwort"' in seite.text and "Gipfeltour" not in seite.text
        assert g.post(f"/s/{tok}", data={"kennwort": "falsch"}, follow_redirects=False).status_code == 401
        r = g.post(f"/s/{tok}", data={"kennwort": "Gipfel-77"}, follow_redirects=False)
        assert r.status_code == 303 and "httponly" in r.headers["set-cookie"].lower()
        assert g.get(f"/api/public/{tok}").json()["name"] == "Gipfeltour"
        c.patch(f"/api/share/{tok}", json={"password": "neues-77"})          # neues Kennwort: alte Anmeldung gilt nicht mehr
        assert g.get(f"/api/public/{tok}").status_code == 401
        fremd = _client()
        codes = [fremd.post(f"/s/{tok}", data={"kennwort": "x"}).status_code for _ in range(7)]
        assert codes[-1] == 429
        c.patch(f"/api/share/{tok}", json={"password": ""})
        assert _client().get(f"/api/public/{tok}").status_code == 200
