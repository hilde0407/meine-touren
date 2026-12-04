"""3.92.0 „Fernbedienung am Handy“ (Server): signierter, kurzlebiger Code, feste Befehlsliste, Long-Polling, Zustand fürs Handy, Zugriffsschutz (Anmeldung, Benutzer, Betrachter), Drosselung, Ablauf."""
import threading
import time
from pathlib import Path

import pytest

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_fotostreifen_351 import _client
from app import config, fernbedienung as fb

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def leer():
    fb._S.clear(); fb._zaehler.clear()
    yield
    fb._S.clear(); fb._zaehler.clear()


def _neu(c):
    r = c.post("/api/fernbedienung/sitzung")
    assert r.status_code == 200, r.text
    return r.json()


def _handy(code, befehl, c=None):
    from fastapi.testclient import TestClient
    from app import main
    c = c or TestClient(main.app)
    return c.post("/api/public/fernbedienung/befehl", json={"code": code, "befehl": befehl})


def test_version_392():
    assert config.VERSION.startswith("3.101.0 · Meine Touren")
    assert 'const V = "mt-v232"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert 'SL_APPV = "3.101.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")


def test_code_signiert_und_kurzlebig():
    now = 1_800_000_000
    sid = "abcdefghjk"
    code = fb.neuer_code(sid, now + 100)
    assert fb.pruefe_code(code, now) == (sid, now + 100)
    assert fb.pruefe_code(code, now + 101) is None                                   # abgelaufen
    s, e, m = code.split("-")
    assert fb.pruefe_code(f"{s}-{fb._b36(now + 99999)}-{m}", now) is None             # Ablauf verlängert -> Signatur passt nicht
    assert fb.pruefe_code(f"abcdefghjm-{e}-{m}", now) is None                         # andere Sitzung
    assert fb.pruefe_code(f"{s}-{e}-{'0' * len(m)}", now) is None
    for schlecht in ("", "x", None, 5, "a-b", "ABCDEFGHJK-1-2", "abcdefghjk-zz-" + m + "-extra", "../../etc/passwd", "a" * 80, "abcdefghjk-" + "-" + m):
        assert fb.pruefe_code(schlecht, now) is None
    assert 6 * 3600 == fb.TTL_S and fb.LEERLAUF_S <= 20 * 60


def test_ablauf_ueber_http_und_beenden():
    with _client() as c:
        j = _neu(c)
        assert j["ttl"] == fb.TTL_S and j["pfad"] == "/f/" + j["code"] and j["exp"] - int(time.time()) in range(fb.TTL_S - 5, fb.TTL_S + 1)
        assert _handy(j["code"], "naechstes", c).status_code == 200
        # 15 Minuten ohne Handy-Aktivität -> abgelaufen (410), Zustand meldet es dem Handy einmal
        fb._S[j["code"].split("-")[0]]["aktiv"] -= fb.LEERLAUF_S + 5
        assert c.get("/api/public/fernbedienung/zustand", params={"code": j["code"]}).json()["ende"] == "abgelaufen"
        assert _handy(j["code"], "naechstes", c).status_code == 410
        # nach dem Nachlauf ist die Sitzung ganz weg: 410, kein Fehlerbild
        for s in fb._S.values():
            s["ende_ts"] -= fb.NACHLAUF_S + 5
        assert c.get("/api/public/fernbedienung/zustand", params={"code": j["code"]}).status_code == 410
        # Diashow beendet: sofort ungültig
        k = _neu(c)
        assert c.post("/api/fernbedienung/beenden", json={"code": k["code"]}).status_code == 200
        r = _handy(k["code"], "pause", c)
        assert r.status_code == 410 and r.json()["detail"] == "Fernbedienung beendet"
        assert c.get("/api/public/fernbedienung/zustand", params={"code": k["code"]}).json()["ende"] == "getrennt"


def test_befehle_feste_liste_und_validierung():
    with _client() as c:
        j = _neu(c)
        for b in ("naechstes", "vorheriges", "pause", "abspielen", "untertitel_an", "untertitel_aus"):
            r = _handy(j["code"], b, c)
            assert r.status_code == 200 and r.json()["ok"], b
            fb._zaehler.clear()
        for schlecht in ("", "weiter ", "NAECHSTES", "rm -rf", "delete", "../pause", None, 1, ["pause"], {"a": 1}):
            r = c.post("/api/public/fernbedienung/befehl", json={"code": j["code"], "befehl": schlecht})
            assert r.status_code == 400, schlecht
        assert c.post("/api/public/fernbedienung/befehl", content=b"kein json").status_code == 400
        assert c.post("/api/public/fernbedienung/befehl", json=[1]).status_code == 400
        assert c.post("/api/public/fernbedienung/befehl", json={"befehl": "pause"}).status_code == 404            # ohne Code
        assert c.post("/api/public/fernbedienung/befehl", json={"code": "abcdefghjk-1-abcdef123456", "befehl": "pause"}).status_code == 404
        assert set(fb.BEFEHLE) == {"naechstes", "vorheriges", "pause", "abspielen", "untertitel_an", "untertitel_aus", "beenden"}


def test_diashow_holt_befehle_ab_in_reihenfolge():
    with _client() as c:
        j = _neu(c); code = j["code"]
        for b in ("naechstes", "naechstes", "pause", "untertitel_an"):
            _handy(code, b, c)
        r = c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 0, "warte": 0}).json()
        assert [x["befehl"] for x in r["befehle"]] == ["naechstes", "naechstes", "pause", "untertitel_an"] and [x["n"] for x in r["befehle"]] == [1, 2, 3, 4]
        assert r["ende"] == "" and r["handy"] is True
        r = c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 3, "warte": 0}).json()
        assert [x["befehl"] for x in r["befehle"]] == ["untertitel_an"]                      # quittierte (nach) kommen nicht noch einmal
        assert c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 4, "warte": 0}).json()["befehle"] == []
        # „Beenden“ am Handy: die Diashow bekommt den Befehl noch, danach ist der Code aus
        _handy(code, "beenden", c)
        r = c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 4, "warte": 0}).json()
        assert [x["befehl"] for x in r["befehle"]] == ["beenden"] and r["ende"] == "beendet"
        r = _handy(code, "naechstes", c)
        assert r.status_code == 410 and r.json()["detail"] == "Streamen beendet"


def test_long_polling_wartet_und_wird_geweckt():
    with _client() as c:
        code = _neu(c)["code"]
        t0 = time.time()
        r = c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 0, "warte": 1}).json()
        assert r["befehle"] == [] and 0.8 <= time.time() - t0 < 4
        threading.Timer(0.5, lambda: _handy(code, "naechstes", c)).start()
        t0 = time.time()
        r = c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 0, "warte": 10}).json()
        assert [x["befehl"] for x in r["befehle"]] == ["naechstes"] and time.time() - t0 < 5          # nicht die vollen 10 s


def test_zustand_fuers_handy_nur_das_noetige():
    with _client() as c:
        code = _neu(c)["code"]
        z = {"code": code, "pause": True, "untertitel": False, "nr": 5, "von": 120}
        assert c.post("/api/fernbedienung/zustand", json=z).status_code == 200
        r = c.get("/api/public/fernbedienung/zustand", params={"code": code})
        assert r.status_code == 200 and r.json() == {"pause": True, "untertitel": False, "nr": 5, "von": 120, "ende": ""}      # keine Namen, Orte, Fotos
        for k, v in (("pause", "ja"), ("untertitel", 1), ("nr", "5"), ("nr", -1), ("von", 10 ** 7), ("nr", True), ("von", None)):
            assert c.post("/api/fernbedienung/zustand", json={**z, k: v}).status_code == 400, (k, v)
        assert c.post("/api/fernbedienung/zustand", content=b"x").status_code == 400
        assert c.post("/api/fernbedienung/zustand", json={**z, "code": "nein"}).status_code == 404
        assert c.get("/api/public/fernbedienung/zustand", params={"code": code}).json()["nr"] == 5                           # ungültige Meldungen ändern nichts


def test_kurzlink_leitet_um():
    with _client() as c:
        code = _neu(c)["code"]
        r = c.get("/f/" + code, follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"] == "/fernbedienung.html#" + code and r.headers["cache-control"] == "no-store"
        assert c.get("/f/ABC%20../x", follow_redirects=False).status_code == 404 and c.get("/f/zu", follow_redirects=False).status_code == 404
        h = c.get("/fernbedienung.html")
        assert h.status_code == 200 and "script-src 'self' blob:;" in h.headers["content-security-policy"] and "gstatic" not in h.headers["content-security-policy"]
        assert 'id="fpp"' in h.text and "<script>" not in h.text.replace("<script src", "")


def test_drosselung():
    t = 1000.0
    assert all(fb.drosseln("x", 3, 10, now=t + i) for i in range(3)) and not fb.drosseln("x", 3, 10, now=t + 5)
    assert fb.drosseln("x", 3, 10, now=t + 11)                                                      # Fenster gleitet weiter
    with _client() as c:
        code = _neu(c)["code"]
        antw = []
        for _ in range(25):
            antw.append(_handy(code, "naechstes", c).status_code)
        assert antw[:fb.MAX_OFFEN] == [200] * fb.MAX_OFFEN and 429 in antw[fb.MAX_OFFEN:]          # moderat: 20 in 10 s, dann 429
        fb._zaehler.clear()
        c.get("/api/fernbedienung/befehle", params={"code": code, "nach": 99, "warte": 0})        # quittiert alles
        assert _handy(code, "pause", c).status_code == 200                                          # danach wieder Platz
        # geratene Codes: nach 30 Fehlversuchen je Adresse 429 (auch für gültig aussehende Fälschungen)
        fb._zaehler.clear()
        fake = "abcdefghjk-" + fb._b36(int(time.time()) + 5000) + "-000000000000"
        st = [_handy(fake, "pause", c).status_code for _ in range(32)]
        assert st[0] == 404 and st[-1] == 429
        assert c.get("/api/public/fernbedienung/zustand", params={"code": fake}).status_code == 429
        assert c.post("/api/fernbedienung/sitzung").status_code == 200                              # angemeldete Wege bleiben davon unberührt


def test_sitzungen_begrenzt_je_benutzer():
    with _client() as c:
        codes = [_neu(c)["code"] for _ in range(fb.MAX_JE_BENUTZER + 1)]
        aktiv = [x for x in codes if c.get("/api/public/fernbedienung/zustand", params={"code": x}).json()["ende"] == ""]
        assert len(aktiv) == fb.MAX_JE_BENUTZER and codes[0] not in aktiv                            # die älteste weicht
        assert c.get("/api/public/fernbedienung/zustand", params={"code": codes[0]}).json()["ende"] == "ersetzt"


def test_zugriffsschutz_mit_benutzern():
    from fastapi.testclient import TestClient
    from app import main, auth
    with TestClient(main.app) as c:
        assert c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"}).status_code == 200
        anon = TestClient(main.app)
        assert anon.post("/api/fernbedienung/sitzung").status_code in (401, 403)                      # Sitzung anlegen: nur angemeldet
        j = _neu(c); code = j["code"]
        assert anon.get("/api/fernbedienung/befehle", params={"code": code, "warte": 0}).status_code in (401, 403)
        assert anon.post("/api/fernbedienung/zustand", json={"code": code, "pause": False, "untertitel": False, "nr": 1, "von": 2}).status_code in (401, 403)
        assert anon.post("/api/fernbedienung/beenden", json={"code": code}).status_code in (401, 403)
        # Handy ohne Anmeldung: nur Befehl und Zustand
        assert _handy(code, "naechstes", anon).status_code == 200
        assert anon.get("/api/public/fernbedienung/zustand", params={"code": code}).status_code == 200
        assert anon.get("/fernbedienung.html").status_code == 200 and anon.get("/f/" + code, follow_redirects=False).status_code == 302
        assert anon.get("/api/photo-info").status_code in (401, 403) and anon.get("/api/tours").status_code in (401, 403)   # der Code öffnet nichts anderes
        # Betrachter am Handy darf steuern (der Code ist die Berechtigung), aber selbst keine Sitzung anlegen
        c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"})
        v = TestClient(main.app)
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        assert _handy(code, "pause", v).status_code == 200
        assert v.post("/api/fernbedienung/sitzung").status_code == 403
        # ein anderer Benutzer kann die Sitzung nicht abholen, ändern oder beenden
        c.post("/api/users", json={"name": "Eva", "email": "eva@example.com", "password": "evas-pass123", "role": "user"})
        e = TestClient(main.app)
        assert e.post("/api/login", json={"name": "eva", "password": "evas-pass123"}).status_code == 200
        assert e.get("/api/fernbedienung/befehle", params={"code": code, "warte": 0}).status_code == 403
        assert e.post("/api/fernbedienung/zustand", json={"code": code, "pause": False, "untertitel": False, "nr": 1, "von": 2}).status_code == 403
        assert e.post("/api/fernbedienung/beenden", json={"code": code}).status_code == 200
        assert _handy(code, "pause", anon).status_code == 200                                         # …ohne Wirkung: Sitzung läuft weiter
        # abgeschalteter Benutzer: Code sofort ungültig
        uid = fb._S[code.split("-")[0]]["uid"]
        auth.q("UPDATE users SET active=0 WHERE uid=?", (uid,))
        assert _handy(code, "pause", anon).status_code == 410


def test_doku_392():
    h = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Mit Handy steuern" in h and "ab 3.92.0" in h
    assert (ROOT / "docs" / "versionen" / "3.92.0.md").read_text(encoding="utf-8").startswith("# 3.92.0")
    assert "Version 3.92.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.92.0" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    assert "Mit Handy steuern" in (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    sw = (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert "|fernbedienung" in sw and "public" in sw            # Antworten der Fernbedienung nie im Service-Worker-Speicher
