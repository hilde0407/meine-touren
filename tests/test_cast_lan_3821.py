"""3.82.1 – Fernseher über die Heimnetz-Adresse des Servers (app/cast.py): Auswahl der LAN-IP (Tailscale/Docker/virtuelle Netze ausgeschlossen, Standardroute bevorzugt),
Einstellung „cast_basis“ hat Vorrang, Port-Logik, /api/cast/urls liefert die Basis mit gültiger Signatur und CORS wie bisher, /api/cast/pruefen."""
import os
from urllib.parse import urlsplit

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_fotostreifen_351 import _tour, _client
from app import cast, db

SCHNITTSTELLEN = [("lo", "127.0.0.1"), ("docker0", "172.17.0.1"), ("br-1a2b3c", "172.20.0.1"), ("tailscale0", "100.101.102.103"), ("ts0", "100.64.0.9"),
                  ("veth1", "10.200.0.1"), ("ens18", "192.168.178.230"), ("eth1", "10.0.0.7"), ("wlan9", "169.254.3.4")]


def _netz(monkeypatch, schnittstellen=SCHNITTSTELLEN, route="192.168.178.230"):
    monkeypatch.setattr(cast, "_schnittstellen", lambda: list(schnittstellen))
    monkeypatch.setattr(cast, "_standardroute_ip", lambda: route)


def test_ist_lan_ip():
    for ip in ("10.0.0.1", "172.16.5.5", "172.31.255.1", "192.168.178.230"):
        assert cast.ist_lan_ip(ip), ip
    for ip in ("127.0.0.1", "100.64.0.1", "100.127.1.1", "172.17.0.2", "169.254.1.1", "8.8.8.8", "172.32.0.1", "::1", "fd00::1", "x", ""):
        assert not cast.ist_lan_ip(ip), ip


def test_lan_ip_auswahl(monkeypatch):
    _netz(monkeypatch)
    assert cast.lan_ip() == "192.168.178.230"                                                   # Standardroute
    _netz(monkeypatch, route="10.0.0.7")
    assert cast.lan_ip() == "10.0.0.7"                                                           # Standardroute gewinnt, auch gegen 192.168
    _netz(monkeypatch, route="100.101.102.103")                                                 # Standardroute über Tailscale (Exit-Node): nicht nehmen
    assert cast.lan_ip() == "192.168.178.230"
    _netz(monkeypatch, route=None)                                                               # ohne Route: 192.168 vor 10
    assert cast.lan_ip() == "192.168.178.230"
    _netz(monkeypatch, [("eth0", "10.1.1.1"), ("eth1", "172.16.0.5")], route=None)
    assert cast.lan_ip() == "10.1.1.1"
    _netz(monkeypatch, [("eth0", "172.16.0.5")], route=None)
    assert cast.lan_ip() == "172.16.0.5"
    # nur ausgeschlossene Netze: keine Adresse
    _netz(monkeypatch, [(n, ip) for n, ip in SCHNITTSTELLEN if n in ("lo", "docker0", "br-1a2b3c", "tailscale0", "ts0", "veth1", "wlan9")], route="172.17.0.1")
    assert cast.lan_ip() == ""
    _netz(monkeypatch, [], route=None)
    assert cast.lan_ip() == ""


def test_normiere_basis():
    n = cast.normiere_basis
    assert n("") == "" and n("   ") == "" and n(None) == ""
    assert n("http://192.168.178.230:8000") == "http://192.168.178.230:8000" and n("http://192.168.178.230:8000/") == "http://192.168.178.230:8000"
    assert n("192.168.1.5:8080") == "http://192.168.1.5:8080" and n("HTTPS://Nas.Local") == "https://nas.local" and n(" http://nas:80 ") == "http://nas:80"
    for bad in ("ftp://x", "http://u:p@192.168.1.2", "http://192.168.1.2/pfad", "http://192.168.1.2?x=1", "http://a b", "http://", "http://x:99999", "http://x:0", "javascript:alert(1)", "http://[::1"):
        assert n(bad) is None, bad


def test_port_logik(monkeypatch):
    class R:
        def __init__(self, server):
            self.scope = {"server": server}
    monkeypatch.delenv("PORT", raising=False)
    assert cast.listen_port(R(("127.0.0.1", 8123))) == 8123          # echter Listen-Port, nicht der der Adresszeile
    assert cast.listen_port(None) == 8080 and cast.listen_port(R(None)) == 8080
    monkeypatch.setenv("PORT", "9001")
    assert cast.listen_port(R(("127.0.0.1", 8123))) == 9001          # ausdrücklich gesetzt gewinnt
    monkeypatch.setenv("PORT", "abc")
    assert cast.listen_port(R(("0.0.0.0", 8123))) == 8123
    monkeypatch.setenv("PORT", "70000")
    assert cast.listen_port(R(None)) == 8080


def test_basis_einstellung_vorrang(monkeypatch):
    _netz(monkeypatch)
    monkeypatch.delenv("PORT", raising=False)
    class R:
        scope = {"server": ("0.0.0.0", 8000)}
    assert cast.basis(R()) == {"basis": "http://192.168.178.230:8000", "quelle": "auto", "nur_lokal": False}
    db.put("cast_basis", "http://tv-server.local:8081/")
    assert cast.basis(R())["basis"] == "http://tv-server.local:8081" and cast.basis(R())["quelle"] == "einstellung"
    db.put("cast_basis", "kaputt://x y")                                                         # ungültig: automatisch, aber als „ungueltig“ gemeldet
    b = cast.basis(R())
    assert b["basis"] == "http://192.168.178.230:8000" and b["quelle"] == "ungueltig"
    _netz(monkeypatch, [], route=None)
    assert cast.basis(R()) == {"basis": "", "quelle": "ungueltig", "nur_lokal": False}
    db.put("cast_basis", "")
    assert cast.basis(R())["quelle"] == "keine" and cast.basis(R())["basis"] == ""
    class L:
        scope = {"server": ("127.0.0.1", 8080)}
    assert cast.basis(L())["nur_lokal"] is True


def test_urls_mit_heimnetz_basis(monkeypatch):
    _netz(monkeypatch)
    monkeypatch.delenv("PORT", raising=False)
    ids = _tour(n=2)
    with _client() as c:
        j = c.post("/api/cast/urls", json={"ids": ids}).json()
        assert j["basis"].startswith("http://192.168.178.230:") and j["basis_quelle"] == "auto"
        u = j["urls"][str(ids[0])]
        assert u.startswith(f"/cast/{ids[0]}.jpg?")                                              # Adressen bleiben relativ; die Seite setzt die Basis davor
        assert c.get(u).status_code == 200 and c.get(u).headers["access-control-allow-origin"] == "*"          # Signatur gültig, CORS wie bisher
        assert "access-control-allow-origin" not in c.get("/api/settings").headers
        c.post("/api/settings", json={"cast_basis": "http://tv-server.local:8000"})
        j = c.post("/api/cast/urls", json={"ids": ids}).json()
        assert j["basis"] == "http://tv-server.local:8000" and j["basis_quelle"] == "einstellung"
        assert c.get("/api/settings").json()["cast_basis"] == "http://tv-server.local:8000"
        _netz(monkeypatch, [], route=None)
        c.post("/api/settings", json={"cast_basis": ""})
        j = c.post("/api/cast/urls", json={"ids": ids}).json()
        assert j["basis"] == "" and j["basis_quelle"] == "keine" and len(j["urls"]) == 2          # Adressen trotzdem; die Seite meldet die fehlende Basis


def test_pruefen(monkeypatch):
    _netz(monkeypatch)
    ids = _tour(n=1)  # noqa: F841
    antworten = {}

    class Antwort:
        status = 200

    def fake(req, timeout=0):
        antworten["url"] = req.full_url
        import urllib.error
        if antworten.get("fehler") == "http":
            raise urllib.error.HTTPError(req.full_url, 403, "x", {}, None)
        if antworten.get("fehler"):
            raise OSError("keine Verbindung")
        return Antwort()
    monkeypatch.setattr(cast, "_offen", fake)       # 3.112.1: ohne Weiterleitungen (cast._offen)
    with _client() as c:
        r = c.get("/api/cast/pruefen").json()
        assert r["basis"].startswith("http://192.168.178.230:") and r["erreichbar"] is True and r["status"] == 200 and r["hinweis"] == ""
        assert antworten["url"] == r["basis"] + "/cast/0.jpg"                                    # nur dieser feste Pfad wird angefragt
        antworten["fehler"] = "http"                                                             # 403 = der Server antwortet
        assert c.get("/api/cast/pruefen").json()["erreichbar"] is True
        antworten["fehler"] = "netz"
        r = c.get("/api/cast/pruefen").json()
        assert r["erreichbar"] is False and r["status"] == 0 and r["hinweis"] == "keine-antwort"
        _netz(monkeypatch, [], route=None)
        r = c.get("/api/cast/pruefen").json()
        assert r["basis"] == "" and r["erreichbar"] is None and r["hinweis"] == "keine-adresse"
