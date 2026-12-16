"""3.75.3: Dateien, die die Seite selbst erzeugt (Ansicht, GPX der Planung, Video), für die Android-App abholbar machen.

Die App lädt Downloads über den Android-DownloadManager von einer echten Serveradresse (mit Sitzungs-Cookie); eine blob:-Adresse aus der Seite kann er nicht lesen
(„Download fehlgeschlagen“). Die Seite legt die Datei deshalb kurz hier ab (POST /api/dl) und lädt sie über GET /api/dl/<Marke> mit Content-Disposition.
Die Datei liegt nur im Arbeitsspeicher, höchstens 10 Minuten, pro Benutzer getrennt, die Marke ist zufällig (und der Abruf verlangt die Anmeldung)."""
import re
import secrets
import threading
import time
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from . import ctx, grenzen

router = APIRouter()
MAX_BYTES = grenzen.DL_MAX                  # 3.112.5 (MT-11): Grenzen stehen gesammelt in app/grenzen.py
MAX_TOTAL = grenzen.DL_TOTAL_MAX
MAX_USER = grenzen.DL_USER_MAX              # je Benutzer (auch Betrachter dürfen /api/dl benutzen): sie verdrängen höchstens ihre eigenen Dateien
TTL = 600
MIMES = {"application/json", "application/gpx+xml", "video/mp4", "video/webm", "text/plain", "application/zip", "text/csv"}
_S = {}
_L = threading.Lock()


def _name(n):
    n = re.sub(r"[\x00-\x1f\\/:*?\"<>|]+", "_", str(n or "")).strip(" .")[:120]
    return n or "datei"


_KEINER = object()          # „kein Benutzer angegeben“ (ohne Konten ist die Benutzerkennung selbst None und zählt als ein Benutzer)


def _aufraeumen(neu=0, uid=_KEINER):
    now = time.time()
    for k in [k for k, v in _S.items() if now - v[0] > TTL]:
        _S.pop(k, None)
    while uid is not _KEINER and any(v[1] == uid for v in _S.values()) and sum(len(v[4]) for v in _S.values() if v[1] == uid) + neu > MAX_USER:
        _S.pop(min((k for k, v in _S.items() if v[1] == uid), key=lambda k: _S[k][0]), None)
    while _S and sum(len(v[4]) for v in _S.values()) + neu > MAX_TOTAL:
        _S.pop(min(_S, key=lambda k: _S[k][0]), None)


@router.post("/api/dl")
async def api_dl_put(request: Request, name: str = "datei", mime: str = "application/octet-stream"):
    zu_gross = HTTPException(413, grenzen.zu_gross_text("Speichern", MAX_BYTES))
    cl = request.headers.get("content-length") or ""
    if cl.isdigit() and int(cl) > MAX_BYTES:
        raise zu_gross
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > MAX_BYTES:
            raise zu_gross
    if not buf:
        raise HTTPException(400, "Die Datei ist leer")
    mime = mime.split(";")[0].strip().lower()
    mime = mime if mime in MIMES else "application/octet-stream"
    n = _name(name)
    tok = secrets.token_urlsafe(24)
    with _L:
        _aufraeumen(len(buf), ctx._uid.get())
        _S[tok] = (time.time(), ctx._uid.get(), n, mime, bytes(buf))
    return {"url": "/api/dl/" + tok, "name": n}


@router.get("/api/dl/{tok}")
def api_dl_get(tok: str):
    with _L:
        _aufraeumen()
        v = _S.get(tok)
    if not v or v[1] != ctx._uid.get():
        raise HTTPException(404, "Die Datei ist nicht mehr da (nach 10 Minuten verworfen). Bitte noch einmal speichern.")
    _, _, n, mime, data = v
    return Response(data, media_type=mime, headers={"Content-Disposition": "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (re.sub(r'[^\x20-\x7e]', '_', n), quote(n)), "Cache-Control": "no-store"})
