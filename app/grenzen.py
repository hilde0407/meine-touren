"""3.112.5 (Sicherheitsbericht MT-11): Größengrenzen für Anfragekörper.

Eine reine ASGI-Schicht (ganz außen) prüft den Anfragekörper, bevor Starlette ihn ganz einliest oder auf die Platte schreibt:
erst der Kopf Content-Length (abgelehnt, ohne ein Byte zu lesen), dann – bei Körpern ohne Länge (chunked) – die gezählte Menge beim Lesen.
Zu groß: HTTP 413 mit {"detail": "<Vorgang> nicht möglich: Datei zu groß (höchstens N MB)"}.

Gelten: Datei-Uploads mit eigener Grenze (REGELN), alle übrigen Körper, die nicht Mehrteil-Uploads sind (JSON), mit JSON_MAX bzw. einer größeren Grenze
je Pfad (JSON_GROSS). Ausgenommen sind Pfade mit eigener, strengerer Prüfung (EIGENE_PRUEFUNG: Sicherung hochladen, /api/dl, ZIP/Cover der Wanderführer)
und Mehrteil-Uploads ohne Regel (Tagebuch-Fotos/-Videos, Teilen-Ziel, Aufzeichnungsfotos, Gerätefotos: haben eigene Grenzen im Handler).
Alle Grenzen sind hier als Konstanten gesammelt und großzügig für normale Nutzung (Handyfotos/-videos, GPX-Sammlungen, Sicherungen)."""
MB = 1024 * 1024

IMPORT_FILE_MAX = 100 * MB          # /api/import-files: je Datei
IMPORT_TOTAL_MAX = 300 * MB         # /api/import-files: alle Dateien einer Anfrage
FOTO_MAX = 100 * MB                 # /api/photo-upload und /api/photo-meta: ein Foto (Original vom Handy, auch HEIC/RAW-Export)
DL_MAX = 300 * MB                   # /api/dl: eine Datei (Ansicht, GPX der Planung, Video)
DL_TOTAL_MAX = 400 * MB             # /api/dl: alle abholbereiten Dateien zusammen
DL_USER_MAX = 350 * MB              # /api/dl: je Benutzer (ein Betrachter kann den Speicher nicht für alle füllen)
JSON_MAX = 16 * MB                  # alle übrigen Körper (JSON, Einstellungen, Listen)
FORM_OVERHEAD = 2 * MB              # Mehrteil-Körper: Feldnamen, Grenzen und Textfelder neben der Datei

# JSON-Pfade mit größeren Körpern (Strecken als Text im JSON)
JSON_GROSS = {
    "/api/record/upload": 70 * MB,       # Aufzeichnung aus der App: GPX bis 60 MB als Text
    "/api/guides": 100 * MB,             # Wanderführer: mehrere GPX-Dateien als Text
    "/api/photo-plan": 32 * MB,          # Foto-Import: eine Zeile je Foto (bis 60000)
    "/api/guides/import": 90 * MB,       # Export-Datei der Wanderführer (eigene Grenze im Handler: 80 MB)
    "/api/guides/import/preview": 90 * MB,
}
# Pfade, die ihre Grenze selbst und streng prüfen (stückweise auf die Platte bzw. mit eigener Meldung)
EIGENE_PRUEFUNG = {"/api/restore/upload", "/api/dl", "/api/guides/zip", "/api/guides/cover"}

# Regeln für Dateien: (Methode, Pfad) -> (Grenze der ganzen Anfrage, Vorgang)
REGELN = {
    ("POST", "/api/import-files"): (IMPORT_TOTAL_MAX + FORM_OVERHEAD, "Datei-Import"),
    ("POST", "/api/photo-upload"): (FOTO_MAX + FORM_OVERHEAD, "Foto-Upload"),
    ("POST", "/api/photo-meta"): (FOTO_MAX + FORM_OVERHEAD, "Foto-Auslesen"),
}
METHODEN = {"POST", "PUT", "PATCH", "DELETE"}


def mb(n):
    return max(1, -(-int(n) // MB))


def zu_gross_text(vorgang, grenze, art="Datei", zusatz=""):
    """Einheitliche Meldung: „<Vorgang> nicht möglich: Datei zu groß (höchstens N MB)“."""
    return f"{vorgang} nicht möglich: {art} zu groß (höchstens {mb(grenze)} MB{zusatz})"


def regel_fuer(methode, pfad, inhaltstyp=""):
    """(Grenze in Bytes, Vorgang, Art) für diese Anfrage oder None (keine Prüfung hier)."""
    p = pfad.rstrip("/") or "/"
    r = REGELN.get((methode, p))
    if r:
        return r[0], r[1], "Datei"
    if methode not in METHODEN or not p.startswith("/api/") or p in EIGENE_PRUEFUNG:
        return None
    if "multipart/form-data" in (inhaltstyp or "").lower():
        return None
    return JSON_GROSS.get(p, JSON_MAX), "Anfrage", "Daten"


async def lies_begrenzt(datei, grenze, vorgang, ausnahme):
    """Eine hochgeladene Datei in Stücken lesen, ohne mehr als `grenze` Bytes im Speicher zu halten; darüber `ausnahme(text)` auslösen."""
    buf = bytearray()
    while True:
        stueck = await datei.read(1 << 20)
        if not stueck:
            return bytes(buf)
        buf += stueck
        if len(buf) > grenze:
            raise ausnahme(zu_gross_text(vorgang, grenze))


class GrenzenMiddleware:
    """Siehe Moduldoku. Reine ASGI-Schicht, damit der Körper nie ungeprüft gepuffert wird."""

    def __init__(self, app):
        self.app = app

    @staticmethod
    async def _antwort(send, text):
        import json
        body = json.dumps({"detail": text}, ensure_ascii=False).encode("utf-8")
        await send({"type": "http.response.start", "status": 413, "headers": [(b"content-type", b"application/json; charset=utf-8"), (b"content-length", str(len(body)).encode()), (b"connection", b"close")]})
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        kopf = {k: v for k, v in scope.get("headers", [])}
        r = regel_fuer(scope.get("method", ""), scope.get("path", ""), kopf.get(b"content-type", b"").decode("latin-1"))
        if r is None:
            return await self.app(scope, receive, send)
        grenze, vorgang, art = r
        text = zu_gross_text(vorgang, grenze - (FORM_OVERHEAD if art == "Datei" else 0), art)
        laenge = kopf.get(b"content-length", b"").strip()
        if laenge.isdigit() and int(laenge) > grenze:
            return await self._antwort(send, text)
        st = {"n": 0, "zu": False, "start": False}

        async def recv():
            if st["zu"]:
                return {"type": "http.disconnect"}
            m = await receive()
            if m["type"] == "http.request":
                st["n"] += len(m.get("body", b""))
                if st["n"] > grenze:
                    st["zu"] = True
                    return {"type": "http.disconnect"}
            return m

        async def snd(m):
            if st["zu"]:                                    # der Handler sieht einen abgebrochenen Körper; seine Antwort ersetzen wir
                if not st["start"]:
                    st["start"] = True
                    await self._antwort(send, text)
                return
            if m["type"] == "http.response.start":
                st["start"] = True
            await send(m)

        try:
            await self.app(scope, recv, snd)
        except Exception:
            if not st["zu"]:
                raise
        if st["zu"] and not st["start"]:
            await self._antwort(send, text)
