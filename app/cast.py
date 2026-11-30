"""3.81.0 „Auf Fernseher streamen“ (Chromecast): zeitlich begrenzte, signierte Foto-Adressen für den Empfänger.

Der Chromecast lädt die Bilder selbst vom Server und hat dabei keine Anmeldung. Darum gibt es zwei Dinge:
  POST /api/cast/urls      (nur angemeldet) liefert für Foto-Nummern Adressen der Form /cast/<Nr>.jpg?u=<Benutzer>&z=<Kantenlänge>&e=<Ablauf>&s=<Signatur>
  GET  /cast/<Nr>.jpg      prüft die Signatur (HMAC-SHA256 mit einem aus dem Server-Geheimnis abgeleiteten Schlüssel) und den Ablauf und liefert das Vorschaubild
Die Signatur deckt Benutzer, Foto-Nummer, Größe und Ablauf ab: nichts davon lässt sich ändern. Ausgeliefert werden nur Foto-Vorschaubilder (nie Originale, GPX, Daten);
verborgene und abgelehnte Fotos (manual = 2) nie. Gültigkeit 6 Stunden. Nur diese Antworten tragen Access-Control-Allow-Origin: * (der Empfänger verlangt CORS für Medien).
Wer die Adresse kennt, kann dieses eine Bild bis zum Ablauf sehen – wie bei einem Freigabe-Link; die Adresse erscheint nie in Listen oder Protokollen der App.
"""
import hashlib
import hmac
import time

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from . import auth, ctx, db, photos, secret

router = APIRouter()
TTL_S = 6 * 3600
SIZE = 1920                  # Kantenlänge für den Fernseher (Full HD); vorhandene Vorschau-Funktion photos.thumb
SIZE_MIN, SIZE_MAX = 320, 3000
MAX_IDS = 200
CORS = {"Access-Control-Allow-Origin": "*", "Cross-Origin-Resource-Policy": "cross-origin"}


def _mac(uid, pid, size, exp):
    key = hmac.new(secret._key(), b"mt-cast-v1", hashlib.sha256).digest()      # eigener Schlüssel: nie derselbe wie für die Zugangsdaten
    return hmac.new(key, f"{uid or ''}|{int(pid)}|{int(size)}|{int(exp)}".encode(), hashlib.sha256).hexdigest()[:40]


def sign(uid, pid, size=SIZE, now=None, ttl=TTL_S):
    """Relative Adresse (ohne Server) für ein Foto; gültig ttl Sekunden."""
    size = max(SIZE_MIN, min(int(size), SIZE_MAX))
    exp = int(now if now is not None else time.time()) + int(ttl)
    q = f"u={uid or ''}&z={size}&e={exp}&s={_mac(uid, pid, size, exp)}"
    return f"/cast/{int(pid)}.jpg?{q}", exp


def verify(uid, pid, size, exp, sig, now=None):
    """True nur bei unveränderten Angaben und nicht abgelaufen."""
    try:
        size, exp, pid = int(size), int(exp), int(pid)
    except (TypeError, ValueError):
        return False
    if not isinstance(sig, str) or not isinstance(uid, str) or not SIZE_MIN <= size <= SIZE_MAX:
        return False
    if not hmac.compare_digest(sig, _mac(uid, pid, size, exp)):
        return False
    return exp >= (now if now is not None else time.time())


@router.post("/api/cast/urls")
async def api_cast_urls(request: Request):
    """Signierte Adressen für die Fotos einer Diashow: {ids: [Foto-Nummern], size?} -> {urls: {Nr: Adresse}, exp, ttl}. Nur Fotos des angemeldeten Benutzers, ohne verborgene."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    ids = d.get("ids") if isinstance(d, dict) else None
    if not isinstance(ids, list) or not ids or len(ids) > MAX_IDS or any(not isinstance(i, int) or isinstance(i, bool) or i < 1 for i in ids):
        raise HTTPException(400, f"ids: 1 bis {MAX_IDS} Foto-Nummern")
    size = d.get("size", SIZE)
    if not isinstance(size, int) or isinstance(size, bool):
        raise HTTPException(400, "size muss eine Zahl sein")
    ids = list(dict.fromkeys(ids))
    ok = {r["id"] for r in db.query(f"SELECT id FROM photos WHERE id IN ({','.join('?' * len(ids))}) AND COALESCE(manual,0)!=2", tuple(ids))}
    uid = ctx.uid()
    urls, exp = {}, 0
    for i in ids:
        if i in ok:
            urls[str(i)], exp = sign(uid, i, size)
    return {"urls": urls, "exp": exp, "ttl": TTL_S}


@router.options("/cast/{name}")
def cast_options(name: str):
    return Response(status_code=204, headers={**CORS, "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS", "Access-Control-Allow-Headers": "*", "Access-Control-Max-Age": "86400"})


@router.api_route("/cast/{name}", methods=["GET", "HEAD"])
def cast_photo(name: str, request: Request, u: str = "", z: int = SIZE, e: int = 0, s: str = ""):
    stem = name[:-4] if name.endswith(".jpg") else ""
    if not stem.isdigit() or len(stem) > 12:
        return JSONResponse({"detail": "Nicht gefunden"}, status_code=404, headers=CORS)
    pid = int(stem)
    if not verify(u, pid, z, e, s):
        return JSONResponse({"detail": "Adresse ungültig oder abgelaufen"}, status_code=403, headers={**CORS, "Cache-Control": "no-store"})
    if auth.users_exist():
        if u not in auth.active_uids():
            return JSONResponse({"detail": "Adresse ungültig oder abgelaufen"}, status_code=403, headers={**CORS, "Cache-Control": "no-store"})
        ctx._uid.set(u)
    elif u:
        return JSONResponse({"detail": "Adresse ungültig oder abgelaufen"}, status_code=403, headers={**CORS, "Cache-Control": "no-store"})
    if not db.one("SELECT 1 x FROM photos WHERE id=? AND COALESCE(manual,0)!=2", (pid,)):
        return JSONResponse({"detail": "Nicht gefunden"}, status_code=404, headers=CORS)
    p = photos.thumb(pid, z)
    if not p:
        return JSONResponse({"detail": "Nicht gefunden"}, status_code=404, headers=CORS)
    left = max(0, int(e) - int(time.time()))
    return FileResponse(p, media_type="image/jpeg", headers={**CORS, "Cache-Control": f"private, max-age={min(3600, left)}"})
