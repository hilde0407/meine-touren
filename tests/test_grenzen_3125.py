"""3.112.5 – Sicherheitsbericht 2026-12, MT-11: Größengrenzen für /api/import-files, /api/photo-upload, /api/photo-meta, JSON-Körper und /api/dl
(app/grenzen.py). Jede Grenze wird mit kleinen Testwerten ausgelöst (die echten Grenzen stehen als Konstanten, Prüfung der Werte in test_konstanten)."""
import asyncio
import threading
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import grenzen  # noqa: E402

MB = grenzen.MB


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _gpx(n=12):
    pts = "".join(f'<trkpt lat="{49 + i / 1000}" lon="{8 + i / 1000}"><ele>500</ele><time>2026-05-01T09:{i // 60:02d}:{i % 60:02d}Z</time></trkpt>' for i in range(n))
    return f'<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>t</name><trkseg>{pts}</trkseg></trk></gpx>'


def _jpeg():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (8, 8), (200, 10, 10)).save(b, "JPEG")
    return b.getvalue()


def test_konstanten():
    assert grenzen.IMPORT_FILE_MAX == 100 * MB and grenzen.IMPORT_TOTAL_MAX == 300 * MB
    assert grenzen.FOTO_MAX == 100 * MB and grenzen.JSON_MAX == 16 * MB
    assert grenzen.DL_MAX == 300 * MB and grenzen.DL_TOTAL_MAX == 400 * MB and grenzen.DL_USER_MAX < grenzen.DL_TOTAL_MAX
    assert grenzen.JSON_GROSS["/api/record/upload"] > 60 * MB          # GPX bis 60 MB steckt als Text im JSON
    assert grenzen.JSON_GROSS["/api/guides"] >= 60 * MB
    from app import wanderfuehrer
    assert grenzen.JSON_GROSS["/api/guides/import"] > wanderfuehrer.IMPORT_MAX_BYTES      # die Datei-Grenze des Handlers (80 MB) bleibt die maßgebliche
    assert grenzen.zu_gross_text("Datei-Import", 300 * MB) == "Datei-Import nicht möglich: Datei zu groß (höchstens 300 MB)"
    assert grenzen.zu_gross_text("X", 100 * MB, zusatz=" je Datei").endswith("(höchstens 100 MB je Datei)")


def test_regeln_je_pfad():
    r = grenzen.regel_fuer
    assert r("POST", "/api/import-files", "multipart/form-data; boundary=x")[0] == grenzen.IMPORT_TOTAL_MAX + grenzen.FORM_OVERHEAD
    assert r("POST", "/api/photo-upload", "multipart/form-data")[0] == grenzen.FOTO_MAX + grenzen.FORM_OVERHEAD
    assert r("POST", "/api/photo-meta", "multipart/form-data")[0] == grenzen.FOTO_MAX + grenzen.FORM_OVERHEAD
    assert r("POST", "/api/clock-check/ignore", "application/json")[0] == grenzen.JSON_MAX
    assert r("POST", "/api/photo-plan", "application/json")[0] == grenzen.JSON_GROSS["/api/photo-plan"]
    assert r("GET", "/api/tours") is None and r("HEAD", "/api/tours") is None
    assert r("POST", "/api/dl") is None and r("POST", "/api/restore/upload") is None          # eigene, streng prüfende Pfade
    assert r("POST", "/api/guides/zip", "multipart/form-data") is None
    assert r("POST", "/api/share-target", "multipart/form-data") is None                      # Mehrteil ohne Regel: Grenze im Handler
    assert r("POST", "/login", "application/json") is None                                    # nur /api/


# ---------- Content-Length: abgelehnt, ohne ein Byte zu lesen ----------
def _asgi(pfad, headers, app, empfang):
    gesendet = []

    async def send(m):
        gesendet.append(m)
    scope = {"type": "http", "method": "POST", "path": pfad, "headers": [(k.encode(), v.encode()) for k, v in headers.items()]}
    # in einem eigenen Thread mit eigener Ereignisschleife: im CI läuft im Hauptthread schon eine (andere Plugins/Tests), asyncio.run() wäre dort verboten
    fehler = []

    def lauf():
        try:
            asyncio.run(grenzen.GrenzenMiddleware(app)(scope, empfang, send))
        except BaseException as e:  # noqa: BLE001
            fehler.append(e)
    t = threading.Thread(target=lauf)
    t.start()
    t.join()
    if fehler:
        raise fehler[0]
    return gesendet


def _antwort(gesendet):
    start = next(m for m in gesendet if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in gesendet if m["type"] == "http.response.body")
    return start["status"], json.loads(body)["detail"]


@pytest.mark.parametrize("pfad,ct,laenge,erwartet", [
    ("/api/import-files", "multipart/form-data; boundary=x", grenzen.IMPORT_TOTAL_MAX + grenzen.FORM_OVERHEAD + 1, "Datei-Import nicht möglich: Datei zu groß (höchstens 300 MB)"),
    ("/api/photo-upload", "multipart/form-data; boundary=x", grenzen.FOTO_MAX + grenzen.FORM_OVERHEAD + 1, "Foto-Upload nicht möglich: Datei zu groß (höchstens 100 MB)"),
    ("/api/photo-meta", "multipart/form-data; boundary=x", grenzen.FOTO_MAX + grenzen.FORM_OVERHEAD + 1, "Foto-Auslesen nicht möglich: Datei zu groß (höchstens 100 MB)"),
    ("/api/clock-check/ignore", "application/json", grenzen.JSON_MAX + 1, "Anfrage nicht möglich: Daten zu groß (höchstens 16 MB)"),
    ("/api/gear", "application/json", 5 * 1024 ** 3, "Anfrage nicht möglich: Daten zu groß (höchstens 16 MB)"),
])
def test_content_length_ohne_lesen(pfad, ct, laenge, erwartet):
    aufgerufen = []

    async def app(scope, receive, send):
        aufgerufen.append("app")

    async def empfang():
        aufgerufen.append("receive")
        return {"type": "http.request", "body": b"", "more_body": False}
    g = _asgi(pfad, {"content-type": ct, "content-length": str(laenge)}, app, empfang)
    assert _antwort(g) == (413, erwartet)
    assert aufgerufen == []                                  # weder die Anwendung noch ein Byte des Körpers


def test_kurz_unter_der_grenze_geht_durch():
    seen = []

    async def app(scope, receive, send):
        seen.append((await receive())["type"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def empfang():
        return {"type": "http.request", "body": b"x", "more_body": False}
    g = _asgi("/api/clock-check/ignore", {"content-type": "application/json", "content-length": str(grenzen.JSON_MAX)}, app, empfang)
    assert seen == ["http.request"] and g[0]["status"] == 200


# ---------- ohne Content-Length (chunked): beim Lesen gezählt, Antwort des Handlers ersetzt ----------
@pytest.mark.parametrize("verhalten", ["antwortet", "fehler", "liest_alles"])
def test_chunked_wird_beim_lesen_gestoppt(monkeypatch, verhalten):
    monkeypatch.setattr(grenzen, "JSON_MAX", 3 * 1024)
    gelesen = []

    async def app(scope, receive, send):
        while True:
            m = await receive()
            if m["type"] == "http.disconnect":
                break
            gelesen.append(len(m["body"]))
            if not m.get("more_body"):
                break
        if verhalten == "fehler":
            raise RuntimeError("Handler schluckt den Abbruch nicht")
        await send({"type": "http.response.start", "status": 400 if verhalten == "antwortet" else 200, "headers": []})
        await send({"type": "http.response.body", "body": b"Ungueltige Daten"})
    teile = [{"type": "http.request", "body": b"a" * 1024, "more_body": True}] * 10 + [{"type": "http.request", "body": b"", "more_body": False}]
    it = iter(teile)

    async def empfang():
        return next(it)
    g = _asgi("/api/clock-check/ignore", {"content-type": "application/json"}, app, empfang)
    assert _antwort(g) == (413, "Anfrage nicht möglich: Daten zu groß (höchstens 1 MB)")      # kleinster Anzeigewert: aufgerundet auf 1 MB
    assert sum(gelesen) <= 3 * 1024                       # der Handler bekam nie mehr als die Grenze
    assert sum(1 for m in g if m["type"] == "http.response.start") == 1


# ---------- /api/import-files ----------
def test_import_files_gesamt(monkeypatch):
    monkeypatch.setitem(grenzen.REGELN, ("POST", "/api/import-files"), (4000, "Datei-Import"))
    with _client() as c:
        r = c.post("/api/import-files", files=[("files", ("a.gpx", _gpx(60).encode(), "application/gpx+xml"))])
        assert r.status_code == 413 and r.json()["detail"].startswith("Datei-Import nicht möglich: Datei zu groß (höchstens ")


def test_import_files_je_datei_und_summe(monkeypatch):
    from app import main
    monkeypatch.setattr(main, "IMPORT_FILE_MAX", 1500)
    monkeypatch.setattr(main, "IMPORT_TOTAL_MAX", 2500)
    g = _gpx(16).encode()
    assert 1500 < len(g) < 2000
    with _client() as c:
        r = c.post("/api/import-files", files=[("files", ("a.gpx", g, "application/gpx+xml"))])
        assert r.status_code == 413 and r.json()["detail"] == "Datei-Import nicht möglich: Datei zu groß (höchstens 1 MB je Datei)"
        monkeypatch.setattr(main, "IMPORT_FILE_MAX", 10_000)
        r = c.post("/api/import-files", files=[("files", ("a.gpx", g, "application/gpx+xml")), ("files", ("b.gpx", g, "application/gpx+xml")), ("files", ("c.gpx", g, "application/gpx+xml"))])
        assert r.status_code == 413 and r.json()["detail"] == "Datei-Import nicht möglich: Datei zu groß (höchstens 1 MB)"


def test_import_files_normal_geht(monkeypatch):
    from app import main, jobs
    monkeypatch.setattr(jobs, "start", lambda label, fn: True)
    with _client() as c:
        r = c.post("/api/import-files", files=[("files", ("a.gpx", _gpx().encode(), "application/gpx+xml"))])
        assert r.status_code == 200 and r.json() == {"started": 1}


# ---------- Fotos ----------
def test_photo_upload_ganze_anfrage(monkeypatch):
    monkeypatch.setitem(grenzen.REGELN, ("POST", "/api/photo-upload"), (3000, "Foto-Upload"))
    with _client() as c:
        r = c.post("/api/photo-upload", data={"rel": "a/b", "tour": "x"}, files={"file": ("a.jpg", b"\xff\xd8" + b"0" * 5000, "image/jpeg")})
        assert r.status_code == 413 and r.json()["detail"].startswith("Foto-Upload nicht möglich: Datei zu groß")


def test_photo_upload_im_handler_gelesen_begrenzt(monkeypatch):
    monkeypatch.setattr(grenzen, "FOTO_MAX", 2000)               # nur der Handler (die Anfrage selbst bleibt unter der Regel)
    with _client() as c:
        r = c.post("/api/photo-upload", data={"rel": "a/b", "tour": "x"}, files={"file": ("a.jpg", b"\xff\xd8" + b"0" * 5000, "image/jpeg")})
        assert r.status_code == 413 and r.json()["detail"] == "Foto-Upload nicht möglich: Datei zu groß (höchstens 1 MB)"
        assert c.post("/api/photo-upload", data={"rel": "a/b", "tour": "x"}, files={"file": ("a.jpg", b"GIF89a", "image/jpeg")}).status_code == 415       # kleine Datei: normale Prüfung


def test_photo_upload_normal_geht():
    with _client() as c:
        r = c.post("/api/photo-upload", data={"rel": "grenze/a", "tour": "x"}, files={"file": ("a.jpg", _jpeg(), "image/jpeg")})
        assert r.status_code == 200 and r.json()["ok"] is True


def test_photo_meta(monkeypatch):
    with _client() as c:
        assert c.post("/api/photo-meta", files={"file": ("a.jpg", _jpeg(), "image/jpeg")}).json() == {"ok": False}
        monkeypatch.setitem(grenzen.REGELN, ("POST", "/api/photo-meta"), (3000, "Foto-Auslesen"))
        r = c.post("/api/photo-meta", files={"file": ("a.jpg", b"0" * 5000, "image/jpeg")})
        assert r.status_code == 413 and r.json()["detail"].startswith("Foto-Auslesen nicht möglich: Datei zu groß")
        monkeypatch.undo()
        monkeypatch.setattr(grenzen, "FOTO_MAX", 2000)
        r = c.post("/api/photo-meta", files={"file": ("a.jpg", b"0" * 5000, "image/jpeg")})
        assert r.status_code == 413 and r.json()["detail"] == "Foto-Auslesen nicht möglich: Datei zu groß (höchstens 1 MB)"


# ---------- JSON-Körper ----------
def test_json_koerper(monkeypatch):
    monkeypatch.setattr(grenzen, "JSON_MAX", 2000)
    with _client() as c:
        assert c.post("/api/clock-check/ignore", json={"tour_id": "t1"}).status_code == 200
        r = c.post("/api/clock-check/ignore", json={"tour_id": "x" * 5000})
        assert r.status_code == 413 and r.json()["detail"] == "Anfrage nicht möglich: Daten zu groß (höchstens 1 MB)"
        # größere Pfade haben eigene Grenzen
        monkeypatch.setitem(grenzen.JSON_GROSS, "/api/photo-plan", 20000)
        assert c.post("/api/photo-plan", json={"items": []}).status_code == 200
        assert c.post("/api/photo-plan", content=json.dumps({"items": [], "x": "y" * 5000}), headers={"content-type": "application/json"}).status_code == 200
        assert c.post("/api/photo-plan", content=json.dumps({"items": [], "x": "y" * 30000}), headers={"content-type": "application/json"}).status_code == 413
        assert c.get("/api/version").status_code == 200           # GET unberührt


def test_json_ein_megabyte_geht():
    with _client() as c:
        r = c.post("/api/clock-check/ignore", json={"tour_id": "x" * (1024 * 1024)})
        assert r.status_code == 200


def test_guides_gross_erlaubt(monkeypatch):
    monkeypatch.setattr(grenzen, "JSON_MAX", 2000)
    with _client() as c:
        g = _gpx(60)
        assert len(g) > 2000
        r = c.post("/api/guides", json={"book": "Buch", "items": [{"name": "t.gpx", "gpx": g}]})
        assert r.status_code == 200 and r.json()["added"] == 1


# ---------- /api/dl ----------
def test_dl_meldung_und_benutzergrenze(monkeypatch):
    from app import dl
    h = {"content-type": "application/octet-stream"}
    with _client() as c:
        monkeypatch.setattr(dl, "MAX_BYTES", 10)
        r = c.post("/api/dl", params={"name": "x"}, content=b"x" * 11, headers=h)
        assert r.status_code == 413 and r.json()["detail"] == "Speichern nicht möglich: Datei zu groß (höchstens 1 MB)"
        monkeypatch.setattr(dl, "MAX_BYTES", 300 * MB)
        monkeypatch.setattr(dl, "MAX_USER", 10)
        a = c.post("/api/dl", params={"name": "a"}, content=b"123456", headers=h).json()["url"]
        b = c.post("/api/dl", params={"name": "b"}, content=b"123456", headers=h).json()["url"]
        assert c.get(a).status_code == 404 and c.get(b).status_code == 200          # der Benutzer verdrängt seine eigene ältere Datei


def test_dl_fremde_dateien_bleiben(monkeypatch):
    """Die Benutzergrenze verdrängt nur Dateien desselben Benutzers (nicht die anderer)."""
    import time
    from app import dl
    monkeypatch.setattr(dl, "MAX_USER", 10)
    dl._S.clear()
    dl._S["fremd"] = (time.time(), "anderer", "f", "text/plain", b"123456789")
    with dl._L:
        dl._aufraeumen(8, "ich")
    assert "fremd" in dl._S
    dl._S.clear()
