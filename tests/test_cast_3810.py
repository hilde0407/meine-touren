"""3.81.0 – „Auf Fernseher streamen“ (Server): signierte, zeitlich begrenzte Foto-Adressen für den Chromecast (app/cast.py): Signatur gültig / abgelaufen / manipuliert,
nur Foto-Vorschaubilder, verborgene Fotos nie, nur angemeldet erzeugbar, CORS nur auf diesen Antworten, 1920 px lange Kante; dazu Versionsstellen."""
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_fotostreifen_351 import _tour, _client
from app import cast, config, db

ROOT = Path(__file__).resolve().parent.parent


def test_version_3810():
    assert config.VERSION.startswith("3.105.0 · Meine Touren")
    assert 'SL_APPV = "3.105.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v236"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.81.0.md").read_text(encoding="utf-8").startswith("# 3.81.0")
    assert "3.81.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.81.0" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "3.81.0" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")


def _teile(u):
    p = urlsplit(u)
    return p.path, {k: v[0] for k, v in parse_qs(p.query, keep_blank_values=True).items()}


def test_sign_verify_einheit():
    u, exp = cast.sign("max", 7, now=1000)
    path, q = _teile(u)
    assert path == "/cast/7.jpg" and q["u"] == "max" and q["z"] == "1920" and int(q["e"]) == exp == 1000 + 6 * 3600
    assert cast.verify("max", 7, q["z"], q["e"], q["s"], now=1000 + 100)
    assert cast.verify("max", 7, q["z"], q["e"], q["s"], now=exp)                       # bis zum Ablauf gültig
    assert not cast.verify("max", 7, q["z"], q["e"], q["s"], now=exp + 1)               # abgelaufen
    assert not cast.verify("eva", 7, q["z"], q["e"], q["s"], now=1000)                  # anderer Benutzer
    assert not cast.verify("max", 8, q["z"], q["e"], q["s"], now=1000)                  # andere Foto-Nummer
    assert not cast.verify("max", 7, "3000", q["e"], q["s"], now=1000)                  # andere Größe
    assert not cast.verify("max", 7, q["z"], str(exp + 99999), q["s"], now=1000)        # Ablauf verlängert
    assert not cast.verify("max", 7, q["z"], q["e"], q["s"][:-1] + ("0" if q["s"][-1] != "0" else "1"), now=1000)
    assert not cast.verify("max", 7, q["z"], q["e"], "", now=1000) and not cast.verify("max", "x", q["z"], q["e"], q["s"])
    assert not cast.verify("max", 7, "10", q["e"], q["s"], now=1000)                    # Größe außerhalb des Bereichs
    assert "|" not in q["s"] and len(q["s"]) == 40
    assert cast.sign(None, 7, now=1000)[0] != u                                          # Altbetrieb ohne Benutzer: leere Kennung
    assert _teile(cast.sign("max", 7, size=99999, now=1)[0])[1]["z"] == "3000" and _teile(cast.sign("max", 7, size=1, now=1)[0])[1]["z"] == "320"


def test_adressen_erzeugen_und_ausliefern():
    from PIL import Image
    ids = _tour(n=4)
    for i in ids:                                                                        # Quelle größer als 1920: der Fernseher bekommt 1920 px lange Kante
        pass
    big = Path(db.one("SELECT path FROM photos WHERE id=?", (ids[0],))["path"])
    Image.new("RGB", (4000, 3000), (10, 120, 60)).save(big)
    db.execute("UPDATE photos SET mtime=mtime+5 WHERE id=?", (ids[0],))
    db.execute("UPDATE photos SET manual=2 WHERE id=?", (ids[3],))                       # verborgen/abgelehnt
    with _client() as c:
        r = c.post("/api/cast/urls", json={"ids": [ids[0], ids[1], ids[3], 99999, ids[0]]})
        assert r.status_code == 200
        j = r.json()
        assert set(j["urls"]) == {str(ids[0]), str(ids[1])} and j["ttl"] == 6 * 3600 and abs(j["exp"] - (time.time() + 6 * 3600)) < 30   # nicht: verborgenes, unbekanntes
        u = j["urls"][str(ids[0])]
        assert u.startswith(f"/cast/{ids[0]}.jpg?")
        g = c.get(u)
        assert g.status_code == 200 and g.headers["content-type"] == "image/jpeg"
        assert g.headers["access-control-allow-origin"] == "*" and g.headers["cross-origin-resource-policy"] == "cross-origin"
        assert g.headers["cache-control"].startswith("private, max-age=")
        im = Image.open(__import__("io").BytesIO(g.content))
        assert max(im.size) == 1920 and im.size == (1920, 1440)
        h = c.head(u)
        assert h.status_code == 200 and h.headers["access-control-allow-origin"] == "*"
        # Vorabfrage (CORS-Preflight)
        o = c.options(u, headers={"Origin": "https://www.gstatic.com", "Access-Control-Request-Method": "GET"})
        assert o.status_code in (200, 204) and o.headers["access-control-allow-origin"] == "*" and "GET" in o.headers["access-control-allow-methods"]
        # manipuliert
        path, q = _teile(u)
        for bad in ({"z": "3000"}, {"e": str(int(q["e"]) + 3600)}, {"u": "eva"}, {"s": "0" * 40}):
            qq = {**q, **bad}
            assert c.get(path, params=qq).status_code == 403
        assert c.get(f"/cast/{ids[1]}.jpg?" + u.split("?", 1)[1]).status_code == 403            # Signatur eines anderen Fotos
        assert c.get(path).status_code in (403, 422)                                              # ohne Signatur
        # abgelaufen
        alt, _ = cast.sign(None, ids[0], now=time.time() - 7 * 3600)
        assert c.get(alt).status_code == 403
        # verborgenes Foto: selbst mit gültiger Signatur nie
        sig, _ = cast.sign(None, ids[3])
        assert c.get(sig).status_code == 404
        assert c.get(cast.sign(None, 99999)[0]).status_code == 404
        # nur Fotos: andere Namen unter /cast/ liefern nichts
        for n in ("evil.gpx", "../../etc/passwd", "1.png", "x.jpg", ".jpg"):
            assert c.get(f"/cast/{n}?u=&z=1920&e=1&s=x").status_code in (403, 404, 422)
        # Eingaben
        for body in ({}, {"ids": []}, {"ids": ["1"]}, {"ids": [True]}, {"ids": list(range(1, 202))}, {"ids": [1], "size": "x"}, [1]):
            assert c.post("/api/cast/urls", json=body).status_code == 400, body
        assert c.post("/api/cast/urls", content=b"kein json").status_code == 400


def test_ohne_anmeldung_nicht_erzeugen_und_cors_nur_hier():
    from fastapi.testclient import TestClient
    from app import main
    ids = _tour(n=2)
    with TestClient(main.app) as c:
        assert c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"}).status_code == 200
        r = c.post("/api/cast/urls", json={"ids": ids})
        assert r.status_code == 200
        urls = r.json()["urls"]
        assert len(urls) == 2
        u = urls[str(ids[0])]
        assert _teile(u)[1]["u"]                                                                  # Benutzerkennung ist Teil der Signatur
        anon = TestClient(main.app)                                                               # Chromecast: keine Anmeldung
        assert anon.post("/api/cast/urls", json={"ids": ids}).status_code in (401, 403)
        g = anon.get(u)
        assert g.status_code == 200 and g.headers["access-control-allow-origin"] == "*"
        assert anon.get(f"/pic/{ids[0]}?size=300").status_code in (401, 403)                      # die normalen Bildwege bleiben geschützt
        assert "access-control-allow-origin" not in c.get(f"/pic/{ids[0]}?size=300").headers
        assert "access-control-allow-origin" not in c.get("/api/photo-info").headers
        assert anon.get(f"/photo/{ids[0]}").status_code in (401, 403)
        assert anon.get(_teile(u)[0], params={**_teile(u)[1], "u": "eva"}).status_code == 403
        # Betrachter darf keine Adressen erzeugen (nur lesen)
        c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"})
        v = TestClient(main.app)
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        assert v.post("/api/cast/urls", json={"ids": ids}).status_code == 403
        # abgeschalteter Benutzer: Adresse sofort ungültig
        db_ = __import__("app.auth", fromlist=["q"])
        uid = _teile(u)[1]["u"]
        db_.q("UPDATE users SET active=0 WHERE uid=?", (uid,))
        assert anon.get(u).status_code == 403


def test_ohne_benutzerverwaltung_altbetrieb():
    ids = _tour(n=2)
    with _client() as c:
        u = c.post("/api/cast/urls", json={"ids": ids}).json()["urls"][str(ids[0])]
        assert _teile(u)[1]["u"] == ""
        assert c.get(u).status_code == 200
        assert c.get(_teile(u)[0], params={**_teile(u)[1], "u": "max"}).status_code == 403
