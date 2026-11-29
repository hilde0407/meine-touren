"""3.75.3 – Dateien speichern in der Android-App: POST /api/dl legt eine von der Seite erzeugte Datei kurz ab, GET /api/dl/<Marke> liefert sie mit Dateinamen
(Content-Disposition); keine blob:-Downloads mehr außerhalb von saveFile (js/01-grundlagen.js)."""
import re
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)

ROOT = Path(__file__).resolve().parent.parent


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def test_ablegen_und_abholen_mit_dateiname():
    with _client() as c:
        r = c.post("/api/dl", params={"name": "ansicht-stats-mein ü.json", "mime": "application/json"}, content=b'{"a": 1}', headers={"content-type": "application/octet-stream"})
        assert r.status_code == 200 and r.json()["url"].startswith("/api/dl/")
        g = c.get(r.json()["url"])
        assert g.status_code == 200 and g.content == b'{"a": 1}' and g.headers["content-type"].startswith("application/json")
        cd = g.headers["content-disposition"]
        assert cd.startswith('attachment; filename="ansicht-stats-mein _.json"') and "filename*=UTF-8''ansicht-stats-mein%20%C3%BC.json" in cd
        assert g.headers["cache-control"] == "no-store"
        assert c.get("/api/dl/gibtesnicht").status_code == 404


def test_name_mime_leer_und_groesse():
    from app import dl
    with _client() as c:
        h = {"content-type": "application/octet-stream"}
        r = c.post("/api/dl", params={"name": "../../etc/pass\\wd", "mime": "text/html"}, content=b"x", headers=h).json()
        assert "/" not in r["name"] and "\\" not in r["name"]
        assert c.get(r["url"]).headers["content-type"].startswith("application/octet-stream")      # unbekannter Typ (HTML) wird nie als HTML ausgeliefert
        assert c.post("/api/dl", params={"name": "x"}, content=b"", headers=h).status_code == 400
        old = dl.MAX_BYTES
        dl.MAX_BYTES = 10
        try:
            assert c.post("/api/dl", params={"name": "x"}, content=b"x" * 11, headers=h).status_code == 413
        finally:
            dl.MAX_BYTES = old


def test_ablauf_und_gesamtgrenze():
    from app import dl
    with _client() as c:
        h = {"content-type": "application/octet-stream"}
        u = c.post("/api/dl", params={"name": "a"}, content=b"abc", headers=h).json()["url"]
        tok = u.rsplit("/", 1)[1]
        dl._S[tok] = (dl._S[tok][0] - dl.TTL - 5,) + dl._S[tok][1:]
        assert c.get(u).status_code == 404                      # nach 10 Minuten verworfen
        old = dl.MAX_TOTAL
        dl.MAX_TOTAL = 5
        try:
            a = c.post("/api/dl", params={"name": "a"}, content=b"1234", headers=h).json()["url"]
            c.post("/api/dl", params={"name": "b"}, content=b"5678", headers=h)
            assert c.get(a).status_code == 404                  # Älteres wird verdrängt
        finally:
            dl.MAX_TOTAL = old


def test_rechte_betrachter_darf_ablegen_und_abholen_nicht_ohne_anmeldung():
    from app import main
    assert main.VIEWER_GET.match("/api/dl/abc_DEF-123")
    assert not main.VIEWER_GET.match("/api/dl")


def test_keine_blob_downloads_ausser_saveFile():
    """Jeder Download aus der Seite läuft über saveFile()/saveUrl() (in der App über eine echte Serveradresse)."""
    for f in sorted((ROOT / "app" / "static" / "js").glob("*.js")):
        if f.name in ("01-grundlagen.js", "44-geraete.js"):                        # 44: Bildvorschau, kein Download
            continue
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"createObjectURL\(", t), f.name
        assert not re.search(r"\.download\s*=", t), f.name
    g = (ROOT / "app" / "static" / "js" / "01-grundlagen.js").read_text(encoding="utf-8")
    assert "async function saveFile(" in g and "function saveUrl(" in g
