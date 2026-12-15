"""3.112.2 – Pistennamen: Overpass-Abruf robust und mit Ursache. Attrappen für 200 ok, 429, 504, 200 mit remark, leer, Zeitüberschreitung (Server)
und die Auslese der Fehlerantwort im Browser (js/77-ski-ansicht.js: skiOsmUrsache)."""
import json
import re
import subprocess
from pathlib import Path

import pytest
import requests

from tests.test_core import fresh  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent


class Antw:
    def __init__(self, code=200, js=None, text=""):
        self.status_code, self._js, self.text = code, js, text

    def json(self):
        if self._js is None:
            raise ValueError("kein JSON")
        return self._js


def _attrappe(monkeypatch, folge):
    """folge: Liste von Antworten oder Ausnahmen, der Reihe nach je Aufruf (die letzte wiederholt sich)."""
    from app import extras
    aufrufe = []

    def post(u, data=None, headers=None, timeout=None):
        aufrufe.append((u, headers, timeout, data))
        a = folge[min(len(aufrufe) - 1, len(folge) - 1)]
        if isinstance(a, Exception):
            raise a
        return a
    monkeypatch.setattr(extras.requests, "post", post)
    monkeypatch.setattr(extras.time, "sleep", lambda s: None)
    return aufrufe


EL = [{"type": "way", "id": 1, "tags": {"piste:type": "downhill"}, "geometry": [{"lat": 47, "lon": 11}, {"lat": 47.1, "lon": 11}]}]


def test_overpass_ok_und_kopfzeilen(monkeypatch):
    from app import extras
    a = _attrappe(monkeypatch, [Antw(200, {"elements": EL})])
    assert extras.overpass("q") == EL and len(a) == 1
    assert "github.com" in a[0][1]["User-Agent"] and a[0][1]["Accept"] == "application/json"


def test_overpass_429_dann_naechster_spiegel_ok(monkeypatch):
    from app import extras
    a = _attrappe(monkeypatch, [Antw(429), Antw(200, {"elements": EL})])
    assert extras.overpass("q", runden=2) == EL and len(a) == 2 and a[0][0] != a[1][0]


def test_overpass_alle_fehler_nennen_ursache(monkeypatch):
    from app import extras
    _attrappe(monkeypatch, [Antw(429), Antw(504), requests.Timeout(), requests.exceptions.SSLError("x")])
    with pytest.raises(RuntimeError) as ex:
        extras.overpass("q", 5)
    m = str(ex.value)
    assert m.startswith("Overpass: ") and "HTTP 429 (overpass-api.de)" in m and "HTTP 504 (lz4.overpass-api.de)" in m
    assert "Zeitüberschreitung (overpass.private.coffee)" in m and "SSLError (kumi.systems)" in m


def test_overpass_remark_ohne_elemente_ist_fehler(monkeypatch):
    from app import extras
    a = _attrappe(monkeypatch, [Antw(200, {"elements": [], "remark": "runtime error: Query timed out in \"query\" at line 1"}), Antw(200, {"elements": EL})])
    assert extras.overpass("q", runden=1) == EL and len(a) == 2          # nächster Spiegel statt leerem Ergebnis
    _attrappe(monkeypatch, [Antw(200, {"elements": [], "remark": "runtime error: Query run out of memory"})])
    with pytest.raises(RuntimeError) as ex:
        extras.overpass("q")
    assert "Abbruch: runtime error: Query run out of memory" in str(ex.value)


def test_overpass_leer_ohne_remark_ist_ergebnis(monkeypatch):
    from app import extras
    _attrappe(monkeypatch, [Antw(200, {"elements": []})])
    assert extras.overpass("q") == []


def test_overpass_kein_json(monkeypatch):
    from app import extras
    _attrappe(monkeypatch, [Antw(200, None, "<html>")])
    with pytest.raises(RuntimeError) as ex:
        extras.overpass("q")
    assert "keine JSON-Antwort" in str(ex.value)


def test_anfrage_schlank_und_timeout():
    from app import pisten
    q = pisten.anfrage(47, 11, 47.1, 11.1)
    assert "[timeout:25]" in q and "relation" not in q and "(47.00000,11.00000,47.10000,11.10000)" in q and "out tags geom" in q


# ---- Server: Antwort an den Browser
@pytest.fixture(autouse=True)
def _ruhe():
    from app import pisten
    pisten._AUS[0] = 0
    pisten._LETZT[0] = ""
    yield
    pisten._AUS[0] = 0


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _tour(tid="sk9"):
    from app import db
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,9000,2400,900,900,47.0,11.0,'t','local')", (tid, "Skitag", "skialpin", 1800000000, 1800002400))


Q = "/api/tours/sk9/ski-pisten?s=46.99&w=10.98&n=47.05&e=11.05"


def test_server_502_nennt_ursache_und_neu_ignoriert_ruhe(fresh, monkeypatch):
    from app import pisten
    _tour()
    a = _attrappe(monkeypatch, [Antw(429), Antw(504), requests.Timeout(), Antw(503)])
    c = _client()
    r = c.get(Q)
    assert r.status_code == 502 and r.json()["detail"].startswith("Overpass: HTTP 429 (overpass-api.de)") and "Zeitüberschreitung" in r.json()["detail"]
    n1 = len(a)
    r2 = c.get(Q)                                               # innerhalb der Ruhe: kein neuer Abruf, aber dieselbe Ursache
    assert r2.status_code == 502 and len(a) == n1 and "HTTP 429" in r2.json()["detail"] and "Pause nach Fehler" in r2.json()["detail"]
    r3 = c.get(Q + "&neu=1")                                    # „Neu laden“ ignoriert die Ruhe
    assert len(a) > n1
    assert pisten.RUHE_S == 20


def test_server_leeres_ergebnis_nur_kurz_gemerkt(fresh, monkeypatch):
    import time
    from app import db
    _tour()
    _attrappe(monkeypatch, [Antw(200, {"elements": []})])
    j = _client().get(Q).json()
    assert j["ways"] == []
    ts = db.one("SELECT ts FROM tour_pisten WHERE id='sk9'")["ts"]
    assert time.time() - ts > 80 * 86400                        # läuft in etwa einem Tag ab, nicht erst nach 90


def test_server_remark_wird_nicht_gespeichert(fresh, monkeypatch):
    from app import db
    _tour()
    _attrappe(monkeypatch, [Antw(200, {"elements": [], "remark": "runtime error: timed out"})])
    r = _client().get(Q)
    assert r.status_code == 502 and "Abbruch" in r.json()["detail"]
    assert db.one("SELECT COUNT(*) n FROM tour_pisten")["n"] == 0


def test_server_erfolg_nach_429(fresh, monkeypatch):
    _tour()
    _attrappe(monkeypatch, [Antw(429), Antw(200, {"elements": EL})])
    j = _client().get(Q).json()
    assert len(j["ways"]) == 1 and j["gespeichert"] is False


# ---- Browser: Ursache aus der Fehlerantwort
def _ursache(status, body):
    js = (ROOT / "app/static/js/77-ski-ansicht.js").read_text(encoding="utf-8")
    m = re.search(r"async function skiOsmUrsache\(r\) \{.*?\n\}\n", js, re.S)
    assert m
    code = m.group(0) + "\n(async () => { const r = {status: %d, text: async () => %s}; process.stdout.write(await skiOsmUrsache(r)); })();" % (status, json.dumps(body))
    return subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout


def test_browser_liest_ursache():
    assert _ursache(502, json.dumps({"detail": "Overpass: HTTP 429 (overpass-api.de); Zeitüberschreitung (kumi.systems)"})) == "HTTP 502: Overpass: HTTP 429 (overpass-api.de); Zeitüberschreitung (kumi.systems)"
    assert _ursache(400, json.dumps({"detail": "Ausschnitt zu groß"})) == "HTTP 400: Ausschnitt zu groß"
    assert _ursache(502, "<html>Bad Gateway</html>") == "HTTP 502"
    assert _ursache(401, json.dumps({"detail": "Bitte anmelden"})) == "Nicht angemeldet (HTTP 401)"
    assert _ursache(422, json.dumps({"detail": [{"msg": "value is not a valid float"}]})) == "HTTP 422: value is not a valid float"
    assert "skiosmu" in (ROOT / "app/static/js/77-ski-ansicht.js").read_text(encoding="utf-8")


def test_server_ssl_fehler_bleibt_sichtbar(fresh, monkeypatch):
    """Vorher machte app/fehler.py daraus „Ortssuche nicht erreichbar (kein Internet?)“ und verbarg die Ursache."""
    _tour()
    _attrappe(monkeypatch, [requests.exceptions.SSLError("CERTIFICATE_VERIFY_FAILED")])
    d = _client().get(Q).json()["detail"]
    assert "SSLError (overpass-api.de)" in d and "kein Internet" not in d


def test_keine_json_antwort_zeigt_antwortanfang(monkeypatch):
    from app import extras
    """3.112.4: bei einer Antwort ohne JSON steht der Anfang der Antwort (ohne Markup) in der Ursache."""
    class R:
        status_code = 200
        text = "<html><body><h1>Too busy</h1> try later</body></html>"
        def json(self): raise ValueError("x")
    monkeypatch.setattr(extras.requests, "post", lambda *a, **k: R())
    with pytest.raises(RuntimeError) as ex:
        extras.overpass("q")
    assert "keine JSON-Antwort" in str(ex.value) and "Too busy try later" in str(ex.value) and "<" not in str(ex.value)
