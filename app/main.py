import asyncio
import base64
import contextvars
import hashlib
import html
import os
import re
import hmac
import json
import threading
import time
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import grenzen, speicher, dl, fehler, auth, gear, puls, health, pdfgen, gpxtools, plan, uipw, config, ctx, db, devices, elev, extras, jobs, more, more2, photos, portals, routes, stats, sync, tracks, updater, users_api, security, wps, wanderfuehrer, wf_beschreibung, wf_eigen, wf_region, wf_meine, wf_vorschlag, flug, pisten, selbsttest, wiederholungen, gipfel, begleiter, zepp, metrics, mydevices, devquality, devbatch, uhrdiag, uhrtraining, belastung, steigung, bewegung, aehnliche, layout, bausteine_daten, hinweise, kennzahl, suche, fotofilter, backup_check, wiederherstellung, gebiete, fitness, tourrueckblick, sport_umzug, tagebuch_abgleich, komoot_paket, stat_gruppen, aktivitaeten, vorwaermen, cast, datenpflege, fernbedienung, papierkorb, zusammenfuehren
from .gpxtools import TZ

STATIC = Path(__file__).parent / "static"
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_app):
    startup()
    yield


app = FastAPI(title="Meine Touren", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.exception_handler(StarletteHTTPException)
async def _http_fehler(request: Request, exc: StarletteHTTPException):
    """3.71.0 (M-06): Meldungen mit technischen Ausnahmen („HTTPSConnectionPool …“) werden lesbar (app/fehler.py); alles andere bleibt, wie es ist."""
    d = exc.detail
    if isinstance(d, str):
        n = fehler.lesbar(d)
        if n != d:
            fehler.melden(f"{request.method} {request.url.path} -> {exc.status_code}", d)
            d = n
    return JSONResponse({"detail": d}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


@app.exception_handler(Exception)
async def _unbehandelt(request: Request, exc: Exception):
    """Unbehandelte Ausnahme: lesbare Meldung statt „Internal Server Error“ (die Einzelheiten stehen im Protokoll)."""
    fehler.melden(f"{request.method} {request.url.path} -> 500", repr(exc))
    return JSONResponse({"detail": "Unerwarteter Fehler im Server. Bitte noch einmal versuchen."}, status_code=500)


_EXT = "https://tile.openstreetmap.org https://tile.opentopomap.org https://server.arcgisonline.com https://s3.amazonaws.com"
# Für die Hauptoberfläche: nur eigene Skripte (kein Inline-JavaScript), Kacheln/Höhendaten nur von den bekannten Kartenservern.
# 3.136.0: Kacheln der eigenen Wanderkarte (static/js/86-wanderkarte.js): nur Bilder, nur diese Anbieter
_WANDER = "https://tile.thunderforest.com https://api.maptiler.com https://data.geopf.fr"
CSP_APP = ("default-src 'self'; script-src 'self' blob:; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
           f"img-src 'self' data: blob: {_EXT} {_WANDER}; connect-src 'self' {_EXT}; font-src 'self' data:; media-src 'self' blob:; "
           "object-src 'none'; base-uri 'self'; form-action 'self'; frame-src 'none'; frame-ancestors 'none'")      # 3.113.1: kein <iframe> in der Oberfläche (weder eigener noch fremder), niemand bettet die Seiten ein
# 3.83.0: NUR die Diashow darf das Google-Cast-Sender-Skript laden (Streamen im Browser; wird erst beim Tippen auf den Cast-Knopf eingefügt). Sonst nichts erweitert.
CAST_SDK_QUELLE = "https://www.gstatic.com"
# Die Diashow behält die bisherige Regel für Frames (frame-src folgt default-src 'self'), weil das Cast-Skript ohne Gerät/Browser-Test nicht geprüft ist, ob es einen Frame braucht.
CSP_SLIDESHOW = CSP_APP.replace("script-src 'self' blob:;", f"script-src 'self' blob: {CAST_SDK_QUELLE};", 1).replace(" frame-src 'none';", "", 1)


@app.middleware("http")
async def no_stale_static(request: Request, call_next):
    r = await call_next(request)
    p = request.url.path
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("X-Frame-Options", "DENY")
    r.headers.setdefault("Referrer-Policy", "same-origin")
    if p in ("/", "/index.html", "/share.html", "/rueckblick.html", "/show.html", "/slideshow.html", "/reset.html", "/fernbedienung.html") or p.startswith(("/s/", "/reset/")):
        r.headers.setdefault("Content-Security-Policy", CSP_SLIDESHOW if p == "/slideshow.html" else CSP_APP)
    if "cache-control" not in r.headers and _VER_Q.match(request.url.query or "") and (p.startswith(("/js/", "/vendor/")) or p == "/style.css"):
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable"     # 3.27.0: Dateien mit Versionsstempel (?v=…) ändern ihre Adresse, sobald sich etwas ändert – kein Nachfragen bei jedem Aufruf
    if not p.startswith(("/photo/", "/pic/", "/api/")) and "cache-control" not in r.headers:
        r.headers["Cache-Control"] = "no-cache"      # Browser prüft bei jedem Aufruf auf neue Programmdateien
    return r


_VER_Q = re.compile(r"^v=[0-9a-f]{8,40}$")
_VER_ATTR = re.compile(r'((?:src|href)="(?:js/[^"?]+\.js|vendor/[^"?]+\.(?:js|css)|style\.css))"')


def _static_build():
    """Stempel für die Programmdateien: ändert sich mit der Version und mit jeder geänderten Datei (Name, Größe, Änderungszeit)."""
    h = hashlib.sha1(config.VERSION.encode())
    for sub in ("js", "vendor"):
        try:
            with os.scandir(STATIC / sub) as it:
                for e in sorted(it, key=lambda e: e.name):
                    if e.is_file():
                        st = e.stat()
                        h.update(f"{sub}/{e.name}:{st.st_size}:{st.st_mtime_ns}".encode())
        except OSError:
            pass
    try:
        st = (STATIC / "style.css").stat()
        h.update(f"style.css:{st.st_size}:{st.st_mtime_ns}".encode())
    except OSError:
        pass
    return h.hexdigest()[:16]


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/index.html", methods=["GET", "HEAD"], include_in_schema=False)
def index_page(request: Request):
    """Startseite mit Versionsstempel an den Skript- und Stilverweisen (3.27.0): Browser holen die rund 65 Programmdateien nur noch bei einer neuen Version, nicht bei jedem Aufruf."""
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    v = _static_build()
    page = _VER_ATTR.sub(lambda m: m.group(1) + "?v=" + v + '"', page)
    etag = '"' + hashlib.sha1(page.encode()).hexdigest()[:20] + '"'
    h = {"ETag": etag, "Cache-Control": "no-cache"}
    if etag in (request.headers.get("if-none-match") or ""):
        return Response(status_code=304, headers=h)
    return HTMLResponse(page, headers=h)


VIEWER_GET = re.compile(
    r"^(/api/(me|version|tour-covers|routes|photos|photos/\d+/comments|photo-info|collection/coords|trips|gebiete/eigene|stats|workouts|places|repeats|tags|newground|goals|live|settings|layout/[a-z-]+|bausteine/[a-z]+|hr/stats|stats/belastung|stats/gruppen|aktivitaeten/favoriten|stats/tempo|stats/gehzeit|my-devices|my-devices/\d+/photo|devices/quality|devices/\d+/quality/tours|devices/\d+/uhr-felder(?:\.json)?"
    r"|guides/progress|guides/cover|guides/export|guides/search|guides/bookinfo|guides/bild/\d+|guides/tour/\d+/(?:info|meine|spur)|guides/einkehr|guides/vorschlaege|guides/folders|dl/[^/]+|tours|tours/[^/]+|tours/[^/]+/(coords|best-photos|weather|gpx|hr|metrics|uhr-felder|uhr-training|tempo|aehnliche|plan|rueckblick|komoot-paket|flug-gpx|ski-gpx|ski-pisten|wps|tagebuch|tagebuch/(?:photo|video)/\d+)|tagebuch/uebersicht|trips/[^/]+|records/altitude|weather/stats)"
    r"|/photo/[^/]+|/pic/[^/]+|/tiles/.+)$")
# Ohne Anmeldung nur diese Pfade – exakt verglichen (ein Präfix würde auch /api/me/2fa/… oder /api/zepp-token/test öffnen).
# /api/reset/<Token> (Passwort-Link) ist der einzige offene Unterpfad.
OPEN_API = frozenset(("/api/version", "/api/me", "/api/login", "/api/login/2fa", "/api/logout", "/api/setup", "/api/zepp-token", "/api/forgot", "/api/reset"))


def _open_api(path):
    return path in OPEN_API or path.startswith("/api/reset/")
PROTECTED = ("/api/", "/photo/", "/sphoto/", "/pic/", "/spic/")


@app.middleware("http")
async def auth_mw(request: Request, call_next):
    path = request.url.path
    request.state.user = None
    public = path.startswith(more2.PUBLIC_PREFIXES) or path in ("/share.html", "/fernbedienung.html") or path.startswith("/f/")
    if not auth.users_exist():
        # Altbetrieb ohne Benutzer: wie bisher, optional mit einem gemeinsamen Passwort (UI_PASSWORD)
        if uipw.is_set() and not public:
            ok = False
            h = request.headers.get("authorization", "")
            if h.lower().startswith("basic "):
                try:
                    _, _, p = base64.b64decode(h[6:]).decode().partition(":")
                    ok = uipw.check(p)
                except Exception:  # noqa
                    ok = False
            if not ok:
                return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Meine Touren"'})
        return await call_next(request)
    u = auth.session_user(request.cookies.get(auth.COOKIE))
    if u and u["role"] == "viewer":
        # Betrachter: sieht die Daten eines Benutzers, darf aber nichts ändern und nur Touren, Fotos und Standort abrufen
        owner = auth.viewer_owner(u["uid"])
        if not owner or not auth.q1("SELECT 1 x FROM users WHERE uid=? AND active=1", (owner,)):
            return JSONResponse({"detail": "Dieser Zugang ist keinem Benutzer zugeordnet"}, status_code=403)
        request.state.user = u
        if path.startswith(("/api/", "/photo/", "/pic/", "/tiles/")) and path != "/api/login":
            ok = (request.method in ("GET", "HEAD") and bool(VIEWER_GET.match(path))) or path in ("/api/logout", "/api/me", "/api/dl") or path.startswith("/api/public/fernbedienung/")
            ok = ok or (request.method == "POST" and path == "/api/cast/urls")      # 3.128.2: Foto-Adressen für den Fernseher (nur lesend, nur Fotos, die der Betrachter ohnehin sieht)
            if not ok:
                return JSONResponse({"detail": "Dieser Zugang darf nur ansehen"}, status_code=403)
        ctx._uid.set(owner)
    elif u:
        request.state.user = u
        ctx._uid.set(u["uid"])
    elif path.startswith(PROTECTED) and not _open_api(path) and not public:
        return JSONResponse({"detail": "Bitte anmelden"}, status_code=401)
    return await call_next(request)


app.add_middleware(grenzen.GrenzenMiddleware)     # 3.112.5 (MT-11): Größengrenzen für Anfragekörper, ganz außen (nach allen übrigen Schichten angefügt)


def startup():
    wiederherstellung.aufraeumen(alles=True)     # Reste einer abgebrochenen Wiederherstellung (temporärer Bereich im Datenordner)
    auth.load_first()
    for u in auth.active_uids():
        with ctx.as_user(u):
            db.init()
            config.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
            config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
            config.INBOX_DIR.mkdir(parents=True, exist_ok=True)
    if os.environ.get("MT_DEMO") == "1":              # Demo-Modus: Beispieldaten anlegen, falls noch leer
        from . import demo
        for u in auth.active_uids():
            with ctx.as_user(u):
                demo.seed()
    if os.environ.get("MT_NO_SCHEDULER") != "1":      # Tests: kein Hintergrundplaner (würde nach 60 s Sicherungen anlegen)
        threading.Thread(target=scheduler, daemon=True).start()
        threading.Thread(target=_warm_all, daemon=True).start()


def _user_tick(tick, now, last_day):
    if tick % 5 == 0:                      # alle 5 Minuten: neue Fotos im Eingangsordner?
        newest = sync.inbox_newest()
        if newest and str(newest) != (db.get("inbox_seen") or "") and time.time() - newest > 90:
            if jobs.start("Fotos aus Eingang", sync.import_inbox):
                db.put("inbox_seen", str(newest))
    if (tick == 2 or tick % 360 == 5) and db.get("update_check") != "0":      # alle 6 Stunden: neue Version auf GitHub?
        health.update_check()
    if tick == 1:                          # neue Programmversion: gleich eine Sicherung anlegen
        extras.backup_on_update()
    if tick % 10 == 1:                     # fehlt eine Sicherung der letzten 23 Stunden, selbst eine anlegen
        extras.auto_backup()
    if tick % 60 == 40 or tick == 3:       # 3.120.0: Papierkorb: was länger als 30 Tage drin liegt, endgültig löschen
        papierkorb.aufraeumen()
    if tick % 60 == 20:                    # stündlich: Warnungen per Webhook melden (nur wenn eingerichtet)
        more2.notify_check()
    if db.get("auto_sync") == "1" and now.hour == db.get_int("auto_sync_hour", 3) and last_day != now.date():
        if jobs.start("Tägliche Aktualisierung", sync.refresh_all):
            return now.date()
    return last_day


def _warm_all():
    """Nach dem Start (und dann alle 3 Stunden) Vorschaubilder und Wiederholungs-Auswertung vorbereiten."""
    time.sleep(20)
    while True:
        for u in auth.active_uids():
            try:
                with ctx.as_user(u):
                    if not vorwaermen.aktiv():          # 3.81.2: MT_NO_WARM=1 oder „Statistiken vorrechnen“ aus
                        continue
                    vorwaermen.warm_now()               # 3.80.0: Tempo, Puls, höchste Punkte, Neuland, Wiederholungen, Wanderführer-Abgleich (je mit eigenem Zwischenspeicher)
                    if not speicher.knapp():            # 3.81.2: Vorschaubilder nur bei ausreichend freiem Speicher
                        photos.warm_thumbs()
            except Exception:  # noqa
                pass
        time.sleep(3 * 3600)


def scheduler():
    last_day, tick = {}, 0
    while True:
        time.sleep(60)
        tick += 1
        now = datetime.now(TZ)
        for u in auth.active_uids():
            try:
                with ctx.as_user(u):
                    last_day[u] = _user_tick(tick, now, last_day.get(u))
            except Exception as e:  # noqa
                with ctx.as_user(u):
                    jobs.log(f"Zeitplaner: {e}")
        try:
            if tick % 1440 == 7:
                extras.prune_tiles()
            if tick % 1440 == 11:
                auth.q("DELETE FROM sessions WHERE exp<?", (int(time.time()),))
        except Exception:  # noqa
            pass


# ---------- Einstellungen ----------
@app.get("/api/settings")
def get_settings(request: Request):
    u = getattr(request.state, "user", None)
    if u and u["role"] == "viewer":
        return {"pdf_photos": db.get("pdf_photos"), "pdf_photo_n": db.get("pdf_photo_n"), "plan_enabled": "0"}
    out = {}
    for k in config.DEFAULTS:
        v = db.get(k)
        out[k] = ("***" if v else "") if k in config.SECRET_KEYS else v
    return out


ADMIN_ONLY_SETTINGS = ("notify_url", "brouter_url", "plan_mode", "cast_basis")        # Adressen, die der Server selbst abruft


@app.post("/api/settings")
async def set_settings(request: Request):
    data = await request.json()
    me = getattr(request.state, "user", None)
    for k, v in data.items():
        if k not in config.DEFAULTS:
            continue
        if k in ADMIN_ONLY_SETTINGS and me and me["role"] != "admin":      # 3.106.1: Webhook-Adresse (Server ruft sie auf) nur Administratoren; 3.112.1 (MT-03/MT-09): auch Routing- und Cast-Adresse
            continue
        if k in config.SECRET_KEYS and v == "***":
            continue
        db.put(k, v)
    return {"ok": True}


# ---------- Zepp-Token ----------
def _token_page(msg, ok):
    color = "#2f6b4f" if ok else "#c0392b"
    return HTMLResponse(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Zepp-Token</title><body style="font:16px system-ui;max-width:560px;margin:12vh auto;padding:0 16px">
<h2 style="color:{color}">{html.escape(str(msg))}</h2><p><a href="/#cfg">Zurück zu Meine Touren</a></p></body>""")


@app.post("/api/zepp-token")
async def zepp_token_form(request: Request):
    """Wird vom Lesezeichen (Bookmarklet) per Formular aufgerufen oder per JSON/Formular von der Oberfläche."""
    ct = request.headers.get("content-type", "")
    if "json" in ct:
        form = await request.json()
    else:
        form = await request.form()
    if auth.users_exist() and not request.state.user:
        # Lesezeichen kommt von einer fremden Seite (ohne Anmelde-Cookie): Benutzerschlüssel prüfen
        u, k = str(form.get("u", "")), str(form.get("k", ""))
        # u erst gegen Format und Benutzertabelle prüfen, bevor irgendeine Datenbank geöffnet wird (db.get legt sonst Ordner/Datei an)
        good = False
        if re.fullmatch(r"[a-z0-9_-]{1,30}", u) and auth.q1("SELECT 1 x FROM users WHERE uid=? AND active=1", (u,)):
            with ctx.as_user(u):
                good = bool(k) and hmac.compare_digest(db.get("zepp_key") or "x", k)
        if not good:
            return _token_page("Das Lesezeichen ist ungültig oder abgelaufen – bitte in der Verwaltung neu anlegen.", False)
        ctx._uid.set(u)
    token = str(form.get("token", "")).strip()
    if len(token) < 40:
        return _token_page("Kein gültiges Token empfangen.", False)
    db.put("zepp_token", token); db.put("zepp_token_ts", str(int(time.time())))
    try:
        host, n = zepp.ZeppApi(token, db.get("zepp_host")).ping()
        return _token_page(f"Token gespeichert und geprüft ✓ (Server {host})", True)
    except Exception as e:  # noqa
        return _token_page(f"Token gespeichert, aber die Prüfung schlug fehl: {e}", False)


@app.get("/api/zepp-key")
def zepp_key(request: Request):
    """Schlüssel für das Zepp-Lesezeichen (je Benutzer)."""
    k = db.get("zepp_key")
    if not k:
        import secrets
        k = secrets.token_urlsafe(18); db.put("zepp_key", k)
    return {"u": ctx.uid() or "", "k": k}


@app.post("/api/zepp-token/test")
def zepp_token_test():
    token = db.get("zepp_token")
    if not token:
        raise HTTPException(400, "Kein Token gespeichert")
    try:
        host, n = zepp.ZeppApi(token, db.get("zepp_host")).ping()
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))
    return {"ok": True, "host": host}


# ---------- Dashboard / Touren ----------
@app.get("/api/stats")
def api_stats():
    return stats.compute()


@app.get("/api/tours")
def api_tours(year: int = 0, q: str = "", limit: int = 20000):
    rows = db.query(
        "SELECT t.*, (SELECT COUNT(*) FROM photos p WHERE p.tour_id=t.id) AS photos, (SELECT note FROM tour_notes n WHERE n.id=t.id) AS note, (SELECT stars FROM tour_rating r WHERE r.id=t.id) AS stars, (SELECT orig_up FROM elev_fix e WHERE e.id=t.id) AS fix_up, (SELECT src FROM elev_fix e WHERE e.id=t.id) AS fix_src, (SELECT group_concat(tag, '|') FROM tour_tags x WHERE x.id=t.id) AS tags, g.country AS g_country, g.state AS g_state, g.county AS g_county, g.place AS g_place FROM tours t LEFT JOIN tour_geo g ON g.id=t.id "
        "WHERE t.start_ts IS NOT NULL ORDER BY t.start_ts DESC LIMIT ?", (limit,))
    out = []
    hr_ids = puls.tours_with_hr()
    try:
        asg = mydevices.assignments()
    except Exception:  # noqa
        asg = {}
    for t in rows:
        t["has_hr"] = t["id"] in hr_ids
        a = asg.get(t["id"])
        t["dev"] = a[0]["name"] if a and a[0] else None
        d = datetime.fromtimestamp(t["start_ts"], tz=TZ)
        if year and d.year != year:
            continue
        if q and not suche.smatch(t["name"] or "", q):
            continue
        t["date"] = d.isoformat()
        t["sport_de"] = stats.SPORT_DE.get(t["sport"], t["sport"])
        out.append(t)
    bewegung.fill(out, budget_s=2.0)      # 3.115.1: Bewegungszeit (mv_s) für das Ø Tempo; nur aus dem Zwischenspeicher, wenig Neuberechnung (Rest beim Vorwärmen)
    if out:
        more.warm_repeats()               # Wiederholungs-Auswertung schon vorrechnen, während die Seite lädt
        more.warm_guides()                # 3.76.5: ebenso der Wanderführer-Abgleich (auch nach einer Synchronisation, die die Liste neu lädt)
        vorwaermen.warm_stats()           # 3.80.0: und die übrigen Auswertungen der Statistikseiten (nur bei geändertem Datenstand)
    return out


@app.post("/api/tours/{tour_id}/rename")
def api_rename(tour_id: str, body: dict):
    try:
        k, msg = sync.rename_tour(tour_id, body.get("name", ""), bool(body.get("komoot")))
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, "komoot": k, "warning": msg}


@app.post("/api/tours/{tour_id}/sync")
def api_sync_tour(tour_id: str):
    try:
        return sync.sync_tour(tour_id)
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))


@app.get("/api/tours/{tour_id}/coords")
def api_coords(tour_id: str):
    data = routes.load_or_restore(tour_id)     # lokale Tour: fehlende Anzeige-Strecke aus der gespeicherten Original-GPX wiederherstellen
    if data is None:
        row = db.one("SELECT source FROM tours WHERE id=?", (tour_id,))
        if not row:
            raise HTTPException(404, "Tour nicht gefunden")
        if row["source"] == "local":
            raise HTTPException(404, "Keine Streckenpunkte")
        if not (db.get("komoot_email") and db.get("komoot_password")):
            raise HTTPException(404, "Strecke nicht lokal vorhanden und kein Komoot-Zugang eingetragen")
        items = None
        for fresh in (False, True):          # beim zweiten Versuch neu bei Komoot anmelden
            try:
                items = sync._komoot(fresh).coordinates(tour_id)
                break
            except Exception as e:  # noqa
                err = e
        if items is None:
            raise HTTPException(502, str(err))
        if not items:
            raise HTTPException(404, "Keine Streckenpunkte")
        data = routes.store(tour_id, items)
    return data


@app.post("/api/ui-password")
def api_ui_password(body: dict, request: Request):
    """Gemeinsames Oberflächenpasswort setzen, ändern oder (leer) aufheben. Nur im Betrieb ohne Benutzerverwaltung."""
    if auth.users_exist():
        raise HTTPException(409, "Mit Benutzerverwaltung melden sich Benutzer mit ihrem eigenen Passwort an.")
    pw = str(body.get("password") or "")
    if pw and len(pw) < 6:
        raise HTTPException(400, "Das Passwort braucht mindestens 6 Zeichen")
    try:
        uipw.set_password(pw)
    except PermissionError as e:
        raise HTTPException(409, str(e))
    return {"ok": True, "protected": uipw.is_set()}


@app.get("/api/version")
def api_version():
    return {"version": config.VERSION}


@app.get("/api/status")
def api_status():
    n = len(list(routes.D.glob("*.s.json"))) if routes.D.exists() else 0
    return {"tours": db.one("SELECT COUNT(*) n FROM tours")["n"], "local_tours": db.one("SELECT COUNT(*) n FROM tours WHERE source='local'")["n"], "routes": n, "protected": uipw.is_set(), "ui_pw_env": uipw.env_set(), "users": auth.users_exist(), "version": config.VERSION,
            "zepp": {"state": db.get("zepp_state") or "", "checked": db.get("zepp_checked") or "", "token_ts": db.get("zepp_token_ts") or ""},
            "inbox": str(config.INBOX_DIR), "app_name": config.APP_NAME, "backup_dir": str(config.BACKUP_ROOT)}


@app.get("/api/routes")
def api_routes(request: Request):
    """Vereinfachte Linien aller zwischengespeicherten Touren für die Gesamtkarte (mit ETag: bei unveränderten Daten 304)."""
    body, etag = routes.overview_bytes()
    h = {"ETag": etag, "Cache-Control": "private, no-cache"}
    if etag in (request.headers.get("if-none-match") or ""):
        return Response(status_code=304, headers=h)
    return Response(body, media_type="application/json", headers=h)


@app.get("/api/diag/coords")
def api_diag_coords():
    """Prüft, ob Komoot Streckenpunkte liefert (für die Fehlersuche)."""
    # 3.137.1: nur Touren, die von Komoot stammen – nur lokale kennt Komoot nicht (404). Ist die neueste dort inzwischen gelöscht, zählt die nächste.
    ts = db.query("SELECT id FROM tours WHERE COALESCE(source,'komoot')!='local' ORDER BY start_ts DESC LIMIT 3")
    if not ts:
        raise HTTPException(400, "Noch keine Touren geladen")
    k = sync._komoot()
    fehler = None
    for t in ts:
        try:
            return {"tour": t["id"], "punkte": len(k.coordinates(t["id"]))}
        except Exception as e:  # noqa
            fehler = e
            if "HTTP 404" not in str(e):
                break
    raise HTTPException(502, str(fehler))


# ---------- Workouts / Jobs ----------
@app.get("/api/workouts")
def api_workouts():
    rows = db.query("SELECT * FROM workouts ORDER BY start_ts DESC")
    for r in rows:
        r["date"] = datetime.fromtimestamp(r["start_ts"], tz=TZ).isoformat()
        r["uploads"] = {k: v["status"] for k, v in portals.status_of(f"z{r['trackid']}").items()}
    return rows


@app.post("/api/workouts/adopt")
def api_workouts_adopt(body: dict):
    """Gewählte Zepp-Trainings lokal als Tour übernehmen (kein Upload)."""
    out = []
    for t in body.get("trackids", []):
        try:
            out.append(sync.adopt_workout(int(t)))
        except Exception as e:  # noqa
            raise HTTPException(400, str(e))
    photos.assign_all()
    return {"tours": out}


JOBS = {
    "refresh": ("Komoot aktualisieren", lambda dry: sync.refresh_all()),
    "tours": ("Komoot-Touren laden", lambda dry: (sync.refresh_tours(), photos.assign_all())),
    "routes": ("Fehlende Strecken holen", lambda dry: routes.fetch_missing(sync._komoot())),
    "geo": ("Regionen bestimmen", lambda dry: extras.geo_fill()),
    "peaks": ("Gipfel bestimmen", lambda dry: more.peaks_fill()),
    "weather": ("Wetter laden", lambda dry: more2.weather_fill()),
    "photos": ("Fotos indizieren", lambda dry: photos.scan()),
    "photo-import": ("Fotos übernehmen", lambda dry: (photos.import_from(), photos.scan())),
    "elev-local": ("Aufstieg lokaler Touren neu berechnen", lambda dry: elev.recompute_local()),
    "hr-backfill": ("Puls für Zepp-Touren nachladen", lambda dry: puls.backfill_hr()),
    "met-backfill": ("Messwerte der Geräte nachladen", lambda dry: metrics.backfill()),
    "dev-match": ("Touren den Zepp-Uhren zuordnen", lambda dry: mydevices.match_all()),
    "dev-quality": ("Genauigkeit der Uhren auswerten", lambda dry: devquality.run()),
    "dev-quality-fix": (devbatch.LABEL, lambda dry: devbatch.run()),
    "uhr-alle": ("Uhr-Daten aller Touren holen", lambda dry: uhrtraining.load_all(dry=dry)),
    "elev-zepp": ("Höhe korrigieren (aus der Uhr)", lambda dry: elev.zepp_fix_all()),
    "export": ("Zepp-Import (ohne Upload)", lambda dry: sync.export_zepp_lauf()),
    "garmin-import": ("Garmin-Import", lambda dry: devices.garmin_sync_lauf()),         # 3.31.0: Import-Knopf je nach Uhr (Übersicht); die Verwaltung nutzt weiter POST /api/garmin/sync
    "suunto-import": ("Suunto-Import", lambda dry: devices.suunto_sync_lauf()),
}


@app.post("/api/jobs/{name}")
def api_job(name: str, dry_run: bool = False):
    if name not in JOBS:
        raise HTTPException(404)
    label, fn = JOBS[name]
    if not jobs.start(label, fn, dry_run):
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": label}


@app.get("/api/zepp-status")
def api_zepp_status():
    """Übersicht-Baustein „Zepp-Import“ (3.30.0): ist ein Zugang eingerichtet, und wie ging der letzte Lauf aus? Nur für angemeldete Benutzer, nie für Betrachter (nicht in VIEWER_GET)."""
    return {"konfiguriert": sync.zepp_konfiguriert(), "letzter": sync.zepp_letzter_lauf()}


@app.post("/api/zepp-upload")
async def api_zepp_upload(request: Request):
    """Lädt ausdrücklich gewählte Zepp-Trainings zu Komoot hoch."""
    d = await request.json()
    ids = [int(x) for x in d.get("trackids", [])]
    if not ids:
        raise HTTPException(400, "Nichts ausgewählt")
    dry = bool(d.get("dry_run"))
    ps = [p for p in d.get("portals", ["komoot"] if not d.get("local_only") else []) if p in portals.PORTALS]
    label = "Übernehmen" if not ps else "Upload zu " + ", ".join(portals.PORTALS[p] for p in ps)
    if not jobs.start(label + (" (Probelauf)" if dry else ""), lambda: sync.upload_selected(ids, dry, ps, local_only=not ps)):
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": len(ids)}


@app.get("/api/jobs")
def api_jobs():
    return jobs.snapshot()


IMPORT_FILE_MAX = grenzen.IMPORT_FILE_MAX
IMPORT_TOTAL_MAX = grenzen.IMPORT_TOTAL_MAX


@app.post("/api/import-files")
async def api_import_files(files: list[UploadFile] = File(...), dry_run: bool = False, portals_: str = Query("", alias="portals")):
    items, total = [], 0
    for f in files:                                        # 3.112.1/3.112.5 (MT-11): Größengrenze je Datei und insgesamt, gelesen in Stücken (die ganze Anfrage prüft zuvor grenzen.GrenzenMiddleware)
        buf = bytearray()
        while True:
            chunk = await f.read(1 << 20)
            if not chunk:
                break
            buf += chunk
            total += len(chunk)
            if len(buf) > IMPORT_FILE_MAX:
                raise HTTPException(413, grenzen.zu_gross_text("Datei-Import", IMPORT_FILE_MAX, zusatz=" je Datei"))
            if total > IMPORT_TOTAL_MAX:
                raise HTTPException(413, grenzen.zu_gross_text("Datei-Import", IMPORT_TOTAL_MAX))
        items.append((f.filename, bytes(buf).decode("utf-8", "replace"), f.filename))
    ps = tuple(p for p in portals_.split(",") if p in portals.PORTALS)
    if not jobs.start("Datei-Import", lambda: sync.import_items(items, ps, dry_run)):
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": len(items)}


# ---------- Teilen-Ziel (Android: „Teilen mit Meine Touren“) ----------
SHARE_ACT = (".gpx", ".fit", ".tcx", ".zip", ".gz")
SHARE_IMG = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp")
SHARE_MAX = 300 * 1024 * 1024


@app.post("/api/share-target")
async def api_share_target(files: list[UploadFile] = File(default=[])):
    """Nimmt Dateien an, die per Android-Teilen-Menü gesendet wurden: Tourendateien werden sofort übernommen, Fotos
    kommen in den Eingangsordner und werden im Hintergrund zugeordnet. Danach Weiterleitung zur Ergebnisseite."""
    import re as _re
    act_dir, img_dir = config.INBOX_DIR / "touren", config.INBOX_DIR / "teilen"
    n_act = n_img = n_bad = total = 0
    for f in files:
        name = _re.sub(r"[^\w.\- ]+", "_", (f.filename or "datei").replace("\\", "/").split("/")[-1])[:120] or "datei"
        ext = Path(name).suffix.lower()
        dest = act_dir if ext in SHARE_ACT else img_dir if ext in SHARE_IMG else None
        if dest is None:
            n_bad += 1
            continue
        dest.mkdir(parents=True, exist_ok=True)
        target = dest / name
        if target.exists():
            target = dest / f"{int(time.time())}_{name}"
        size = 0
        with open(target, "wb") as out:
            while True:
                chunk = await f.read(1 << 20)
                if not chunk:
                    break
                size += len(chunk)
                total += len(chunk)
                if total > SHARE_MAX:
                    out.close()
                    target.unlink(missing_ok=True)
                    raise HTTPException(413, "Zu viele Daten auf einmal")
                out.write(chunk)
        if ext in SHARE_ACT:
            n_act += 1
        else:
            n_img += 1
    imported = dup = 0
    if n_act:
        root = act_dir
        paths = [p for p in root.iterdir() if p.is_file() and p.suffix.lower() in SHARE_ACT]
        res = await asyncio.get_running_loop().run_in_executor(None, contextvars.copy_context().run, lambda: _share_import(paths))
        imported, dup = res
    if n_img:
        jobs.start("Geteilte Fotos", sync.import_inbox)
    q = f"?t={imported}&d={dup}&a={n_act}&p={n_img}&x={n_bad}"
    return RedirectResponse("/#/shared" + q, status_code=303)


@app.post("/api/rec-photos")
async def api_rec_photos(request: Request, files: list[UploadFile] = File(default=[])):
    """Fotos, die in der Android-App während einer Aufzeichnung aufgenommen wurden (mit Aufnahmezeit und GPS im EXIF)."""
    import re as _re
    img_dir = config.INBOX_DIR / "teilen"
    img_dir.mkdir(parents=True, exist_ok=True)
    saved, total = 0, 0
    for f in files:
        name = _re.sub(r"[^\w.\- ]+", "_", (f.filename or "foto.jpg").replace("\\", "/").split("/")[-1])[:120] or "foto.jpg"
        if Path(name).suffix.lower() not in SHARE_IMG:
            continue
        target = img_dir / name
        if target.exists():
            target = img_dir / f"{int(time.time())}_{name}"
        with open(target, "wb") as out:
            while True:
                chunk = await f.read(1 << 20)
                if not chunk:
                    break
                total += len(chunk)
                if total > SHARE_MAX:
                    out.close()
                    target.unlink(missing_ok=True)
                    raise HTTPException(413, "Zu viele Daten auf einmal")
                out.write(chunk)
        photos.add_offset(target, request.headers.get("x-utc-offset"))
        saved += 1
    if saved:
        jobs.start("Fotos der Aufzeichnung", sync.import_inbox)
    return {"saved": saved}


@app.post("/api/record/upload")
async def api_record_upload(request: Request):
    """Aufzeichnung aus der Android-App: JSON {gpx, name, sport, device}. Legt eine lokale Tour an (doppelte werden erkannt).
    device (ab App 3.49.0, optional): {install_id, hersteller, modell, android, app_version} – meldet das Handy beim ersten Upload als Aufzeichnungsgerät an
    (mydevices.register_app) und ordnet ihm die Tour zu. Fehlende oder ungültige Angaben stören den Upload nie (dann wie bisher ohne Gerät)."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    gpx = str(d.get("gpx") or "")
    if "<trkpt" not in gpx or len(gpx) > 60 * 1024 * 1024:
        raise HTTPException(400, "Keine GPS-Punkte")
    name = (str(d.get("name") or "").strip() or None)
    sport = str(d.get("sport") or "").strip() or None
    try:
        _sp = db.get("default_sport") or "hike"
        c = await asyncio.get_running_loop().run_in_executor(None, contextvars.copy_context().run, lambda: gpxtools.convert(gpx, "rec.gpx", _sp))
    except gpxtools.NoGps:
        raise HTTPException(400, "Keine GPS-Punkte")
    tid = f"g{c['start_ts']}"
    if db.one("SELECT 1 FROM tours WHERE id=?", (tid,)):
        return {"id": tid, "dup": True}
    if not gpxtools.known(sport):             # 3.59.0: alle Aktivitäten des Katalogs; „snowshoe“ bleibt Schneeschuh
        sport = None
    t, _ = await asyncio.get_running_loop().run_in_executor(None, contextvars.copy_context().run, lambda: tracks.adopt(gpx, "rec.gpx", name=name, sport=sport, src="phone"))
    try:
        wps.save(t["id"], wps.from_gpx(gpx))
    except Exception:  # noqa
        pass
    dev, dev_new = None, False
    try:
        dev, dev_new = mydevices.register_app(d.get("device"))
        mydevices.note_app_tour(t["id"], dev)
    except Exception:  # noqa
        dev = None                                                     # die Aufzeichnung ist gespeichert; das Gerät ist nur Beiwerk
    try:
        photos.assign_all()
        wait = config.INBOX_DIR / "teilen"
        if wait.is_dir() and any(wait.iterdir()):
            jobs.start("Fotos der Aufzeichnung", sync.import_inbox)        # Fotos aus der App, die noch im Eingang liegen
    except Exception:  # noqa
        pass
    km_txt = f"{(t['dist_m'] or 0) / 1000:.1f}".replace(".", ",")
    more2.notify_event(f"Neue Tour gespeichert: {t['name']} ({km_txt}\u00a0km, Aufstieg {round(t['up_m'] or 0)}\u00a0m)", "Neue Tour")
    return {"id": t["id"], "dup": False, "device": {"id": dev["id"], "name": dev["name"], "new": dev_new} if dev else None}


@app.post("/api/record/rescue")
async def api_record_rescue(request: Request):
    """Admin: App-Aufzeichnungen, die vor 2.3.2 versehentlich im Altbestand (ohne Benutzer) gelandet sind, in den eigenen Bestand übernehmen."""
    u = getattr(request.state, "user", None)
    if u and u["role"] != "admin":
        raise HTTPException(403, "Nur für Administratoren")
    legacy = config.user_dir(None) / "tracks"
    found, done = 0, []
    uid = ctx.uid()
    if uid and legacy.is_dir():
        for f in sorted(legacy.glob("g*.gpx")):
            if time.time() - f.stat().st_mtime > 30 * 86400:
                continue
            tid = f.stem
            if db.one("SELECT 1 FROM tours WHERE id=?", (tid,)):
                continue
            found += 1
            try:
                t, _ = tracks.adopt(f.read_text(encoding="utf-8"), "rec.gpx", ident=tid, src="phone")
                done.append({"id": t["id"], "name": t["name"], "km": round((t["dist_m"] or 0) / 1000, 1), "date": t["start_ts"]})
            except Exception:  # noqa
                pass
        try:
            photos.assign_all()
        except Exception:  # noqa
            pass
    return {"found": found, "imported": done}


def _share_import(paths):
    from . import devices
    tot = devices.import_paths(paths)
    done = config.INBOX_DIR / "touren" / "erledigt"
    done.mkdir(parents=True, exist_ok=True)
    for p in paths:
        try:
            p.replace(done / p.name)
        except OSError:
            pass
    try:
        photos.assign_all()
    except Exception:  # noqa
        pass
    if tot["imported"]:
        more2.notify_event(f"{tot['imported']} Tour{'en' if tot['imported'] != 1 else ''} per Teilen-Menü übernommen.", "Neue Tour")
    return tot["imported"], tot["dup"]


# ---------- Fotos ----------
def _photos_located(limit, year=0):
    rows = db.query("SELECT p.id,p.taken_ts,p.tour_id,p.lat,p.lng,p.manual,p.offset_s,t.name AS tour_name,t.start_ts AS t0 FROM photos p LEFT JOIN tours t ON t.id=p.tour_id "
                    "WHERE COALESCE(p.manual,0)!=2 ORDER BY p.taken_ts DESC LIMIT ?", (max(1, min(limit, 60000)),))
    out, cache = [], {}
    for r in rows:
        if year and datetime.fromtimestamp(r["taken_ts"] or 0, tz=TZ).year != year:
            continue
        if r["lat"] is not None and r["lng"] is not None:
            out.append({**{k: r[k] for k in ("id", "taken_ts", "tour_id", "lat", "lng", "tour_name")}, "est": 0})
            continue
        if not r["tour_id"] or r["t0"] is None or r["taken_ts"] is None:
            continue
        pts = cache.get(r["tour_id"])
        if pts is None:
            pts = cache[r["tour_id"]] = [p for p in (photos.track_pts(r["tour_id"]) or []) if p[2] is not None]
        if len(pts) < 2:
            continue
        sec = r["taken_ts"] - r["t0"]
        if sec <= pts[0][2]:
            a = pts[0]
        elif sec >= pts[-1][2]:
            a = pts[-1]
        else:
            lo, hi = 0, len(pts) - 1
            while hi - lo > 1:
                m = (lo + hi) // 2
                lo, hi = (m, hi) if pts[m][2] <= sec else (lo, m)
            u = (sec - pts[lo][2]) / ((pts[hi][2] - pts[lo][2]) or 1)
            a = (pts[lo][0] + (pts[hi][0] - pts[lo][0]) * u, pts[lo][1] + (pts[hi][1] - pts[lo][1]) * u)
        out.append({**{k: r[k] for k in ("id", "taken_ts", "tour_id", "tour_name")}, "lat": round(a[0], 5), "lng": round(a[1], 5), "est": 1})
    return out


@app.get("/api/photos")
def api_photos(tour_id: str = "", year: int = 0, random: bool = False, recent: bool = False, limit: int = 500, unassigned: bool = False, gps: bool = False, est: bool = False,
               sport: str = "", date_from: str = "", date_to: str = "", day: str = "", before: int = 0, best: bool = False, strip: int = 0, gebiet: str = ""):
    """Fotos. 3.32.0: zusätzlich sport (kommagetrennt), date_from/date_to (JJJJ-MM-TT), day (MM-TT) mit before (Jahr) und best (die besten Fotos), alles geprüft in fotofilter.py.
    3.51.0: jede Zeile hat „v“ (Version für die Bildadresse /pic/<id>?size=…&v=…, damit der Browser das Bild behalten darf); mit tour_id und strip=n
    tragen die Fotos des Foto-Streifens (die besten n, schnell gewählt) „s“: 1."""
    limit = max(1, min(limit, fotofilter.MAX_LIMIT))
    extra = fotofilter.build(sport, date_from, date_to, day, before)
    if extra is None:
        return []
    where, args = ["1=1"] + extra[0], list(extra[1])
    if gps and est:        # Fotos ohne eigenen Aufnahmeort: Position über die Uhrzeit auf der Strecke der Tour berechnen (est=1)
        return _photos_located(limit, year)
    if gps:
        where.append("p.lat IS NOT NULL AND p.lng IS NOT NULL")
    if tour_id:
        where.append("p.tour_id=?"); args.append(tour_id)
    if gebiet:                      # 3.65.0: Fotos der Touren, die im Gebiet starten (eingebaut oder eigen; gleiche Zuordnung wie im Browser)
        ids = gebiete.tour_ids(gebiet)
        if not ids:
            return []
        where.append("p.tour_id IN (SELECT value FROM json_each(?))"); args.append(json.dumps(ids))
    if unassigned:
        where.append("p.tour_id IS NULL")
    if year:
        a = int(datetime(year, 1, 1, tzinfo=TZ).timestamp()); b = int(datetime(year + 1, 1, 1, tzinfo=TZ).timestamp())
        where.append("p.taken_ts>=? AND p.taken_ts<?"); args += [a, b]
    if best:
        return fotofilter.best(where, args, limit)
    order = "RANDOM()" if random else "p.taken_ts DESC" if recent else "p.taken_ts"
    rows = db.query(f"SELECT p.id,p.taken_ts,p.tour_id,p.lat,p.lng,p.manual,p.offset_s,t.name AS tour_name,p.path,p.mtime,p.size FROM photos p LEFT JOIN tours t ON t.id=p.tour_id WHERE {' AND '.join(where)} ORDER BY {order} LIMIT ?", (*args, limit))
    pick = set(photos.strip_ids(tour_id, max(1, min(strip, 24)), bg=True)) if tour_id and strip > 0 else ()
    for r in rows:
        r["v"] = photos.ver(r.pop("path"), r.pop("mtime"), r.pop("size"))     # Dateipfad verlässt den Server nicht
        if r["id"] in pick:
            r["s"] = 1
    return rows


@app.post("/api/photo-assign")
def api_photo_assign(body: dict):
    try:
        return photos.assign_manual(body.get("ids", []), body.get("tour_id"), bool(body.get("shift")),
                                    body.get("minutes", 0), body.get("scope", "selected"))
    except KeyError:
        raise HTTPException(404, "Tour oder Foto nicht gefunden")
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/photo-shift")
def api_photo_shift(body: dict):
    try:
        return photos.shift_photos(body.get("tour_id"), body.get("delta_s", 0), body.get("scope", "tour"), bool(body.get("reset")))
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e))


@app.post("/api/photo-shift-ids")
def api_photo_shift_ids(body: dict):
    try:
        return photos.shift_ids(body.get("ids"), body.get("delta_s", 0))
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e))


@app.post("/api/photo-unassign")
def api_photo_unassign(body: dict):
    if not body.get("ids"):
        raise HTTPException(400, "Keine Fotos gewählt")
    photos.unassign_manual(body["ids"], bool(body.get("reset_time")), bool(body.get("exclude")))
    return {"ok": True}


@app.post("/api/photo-delete")
def api_photo_delete(body: dict):
    ids = body.get("ids") or []
    if not ids:
        raise HTTPException(400, "Keine Fotos gewählt")
    return {"ok": True, "deleted": photos.delete_photos(ids)}


@app.get("/api/photo-library")
def photo_library(split: int = 0):
    """Relative Pfade (ohne Endung) aller Bilder der Bibliothek – damit der Browser Vorhandenes überspringt (auch gelöschte)."""
    root = config.LIB_DIR
    have = [p.relative_to(root).with_suffix("").as_posix() for p in root.rglob("*.jpg")] if root.exists() else []
    gone = [r["rel"] for r in db.query("SELECT rel FROM photo_deleted")]
    if split:
        return {"have": have, "deleted": gone}
    return have + gone


@app.post("/api/photo-upload")
async def photo_upload(file: UploadFile = File(...), rel: str = Form(...), taken: str = Form(""), mtime: int = Form(0),
                       tour: str = Form(""), shift_s: int = Form(0), lat: str = Form(""), lng: str = Form(""), force: str = Form(""), offset: str = Form(""), raw_mode: str = Form("")):
    """Nimmt ein im Browser verkleinertes Foto an und schreibt die Aufnahmezeit als EXIF hinein."""
    parts = [p for p in rel.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    if not parts:
        raise HTTPException(400, "Ungültiger Pfad")
    dst = (config.LIB_DIR.joinpath(*parts)).with_suffix(".jpg")
    if config.LIB_DIR.resolve() not in dst.resolve().parents:
        raise HTTPException(400, "Ungültiger Pfad")
    import re as _re
    offset = offset if _re.match(r"^[+-]\d\d:\d\d$", offset or "") else ""
    ts = photos._raw_ts(taken, offset or None)
    if shift_s and ts is not None:      # Zeitverschiebung (Kamera nicht auf Ortszeit): Aufnahmezeit korrigieren
        ts += shift_s
        zone = photos.timezone(photos.timedelta(seconds=(1 if offset[0] == "+" else -1) * (int(offset[1:3]) * 3600 + int(offset[4:6]) * 60))) if offset else photos.TZ
        taken = datetime.fromtimestamp(ts, zone).strftime("%Y:%m:%d %H:%M:%S")
    if not tour and not force and photos.only_tracked() and not photos.in_track(ts, photos.track_windows()):
        return {"ok": True, "skipped": True}     # keine GPS-Strecke zu diesem Foto
    raw = await grenzen.lies_begrenzt(file, grenzen.FOTO_MAX, "Foto-Upload", lambda t: HTTPException(413, t))     # 3.112.5 (MT-11)
    if raw_mode:                      # Original (HEIC, großes JPEG …): der Server verkleinert
        try:
            raw = photos.to_jpeg_bytes(raw)
        except ValueError as e:
            raise HTTPException(415, str(e))
    elif raw[:2] != b"\xff\xd8":
        raise HTTPException(415, "Kein gültiges JPEG")
    dup = photos.find_duplicate(ts, photos.fingerprint(raw), str(dst))
    if dup:
        return {"ok": True, "skipped": True, "duplicate": True}      # dasselbe Bild ist schon in der Bibliothek
    try:
        la, lo = (float(lat), float(lng)) if lat != "" and lng != "" else (None, None)
    except ValueError:
        la = lo = None
    data = photos.with_exif_time(raw, taken, la, lo, offset or None)
    rel_key = "/".join(parts); rel_key = rel_key.rsplit(".", 1)[0] if "." in parts[-1] and parts[-1].lower().endswith(".jpg") else rel_key
    db.execute("DELETE FROM photo_deleted WHERE rel=?", (rel_key,))      # bewusst erneut hochgeladen: nicht mehr als gelöscht merken
    if tour:
        db.execute("INSERT INTO photo_pref(path,tour_id) VALUES(?,?) ON CONFLICT(path) DO UPDATE SET tour_id=excluded.tour_id", (str(dst), tour))
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    tmp.write_bytes(data)
    if mtime:
        os.utime(tmp, (mtime, mtime))
    tmp.replace(dst)
    return {"ok": True}


@app.post("/api/photo-meta")
async def photo_meta(file: UploadFile = File(...)):
    """Aufnahmezeit, Zeitzonen-Zusatz und Aufnahmeort aus einem Bild lesen (für HEIC, die der Browser nicht selbst lesen kann)."""
    import io
    raw, offs, la, lo = photos.exif_fields(io.BytesIO(await grenzen.lies_begrenzt(file, grenzen.FOTO_MAX, "Foto-Auslesen", lambda t: HTTPException(413, t))))     # 3.112.5 (MT-11)
    if raw is None and la is None:
        return {"ok": False}
    t = str(raw).strip()[:19] if raw else ""
    return {"ok": True, "t": t, "o": str(offs) if offs else "", "lat": la, "lng": lo}


@app.post("/api/photo-plan")
def photo_plan(body: dict):
    """Vor dem Import: je Aufnahmetag passende Tour(en) und Vorschläge bei Unklarheit (Zeitverschiebung, Aufnahmeort)."""
    return {"only": photos.only_tracked(), "days": photos.plan(body.get("items") or [], body.get("tour") or None)}


@app.get("/api/photo-offset")
def photo_offset(tour_id: str):
    """Passen die Foto-Zeiten zur Strecke? Aus dem Aufnahmeort der Fotos wird ein Zeitversatz der Kamerauhr vorgeschlagen."""
    try:
        return photos.suggest_offset(tour_id)
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")


@app.post("/api/photo-offset")
def photo_offset_apply(body: dict):
    try:
        return photos.apply_offset(body.get("tour_id"), body.get("delta_s", 0), body.get("ids"))
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e))


@app.get("/api/clock-check")
def clock_check():
    """Touren, bei denen die Kamerauhr nach dem Aufnahmeort der Fotos falsch gegangen sein muss (Vorschlag zum Korrigieren)."""
    return photos.clock_check()


@app.post("/api/clock-check/ignore")
def clock_check_ignore(body: dict):
    import json as _j
    try:
        cur = set(_j.loads(db.get("clock_ignore") or "[]"))
    except ValueError:
        cur = set()
    cur.add(str(body.get("tour_id")))
    db.put("clock_ignore", _j.dumps(sorted(cur)))
    return {"ok": True}


@app.get("/api/photo-windows")
def photo_windows():
    """Zeitfenster der Touren (Sekunden, UTC) – der Browser lädt nur Fotos hoch, die hineinfallen."""
    return {"only": photos.only_tracked(), "windows": photos.track_windows()}


@app.get("/api/photo-info")
def photo_info():
    r = db.one("SELECT COUNT(*) n, SUM(tour_id IS NOT NULL) a, MIN(taken_ts) mi, MAX(taken_ts) ma FROM photos")
    years = db.query("SELECT DISTINCT CAST(strftime('%Y', taken_ts, 'unixepoch') AS INT) y FROM photos ORDER BY y DESC")
    undated = db.one("SELECT COUNT(*) n FROM photos WHERE dated=0")["n"]
    ycount = db.query("SELECT CAST(strftime('%Y', taken_ts, 'unixepoch') AS INT) y, COUNT(*) n FROM photos GROUP BY y")
    return {"count": r["n"], "assigned": r["a"] or 0, "undated": undated, "years": [y["y"] for y in years], "year_counts": {str(y["y"]): y["n"] for y in ycount},
            "folder_exists": config.PHOTOS_DIR.exists(), "heic": photos.heic_supported(), "lib_dir": str(config.LIB_DIR), "source_dir": str(config.PHOTOS_DIR), "slideshow_seconds": db.get_int("slideshow_seconds", 6), "tz": config.TZ_NAME}


@app.get("/pic/{photo_id}")
@app.get("/photo/{photo_id}")
def photo(photo_id: int, request: Request, size: int = 1600, v: str = ""):
    size = max(120, min(size, 3000))
    p = photos.thumb(photo_id, size)
    if not p:
        raise HTTPException(404)
    # Ohne Version immer beim Server nachfragen (ETag → 304): verhindert, dass der Browser Bilder eines früheren Servers unter derselben Adresse anzeigt.
    # 3.51.0: mit der aktuellen Version (&v=…, aus /api/photos) darf der Browser das Bild behalten; eine veraltete Version wird wie „ohne“ behandelt.
    return photos.respond(request, p, immutable=bool(v) and v == photos.ver_of(photo_id))


app.include_router(extras.router)
app.include_router(flug.router)                     # 3.105.0: Flug-GPX in voller Auflösung (Gleitschirm-Ansicht)
app.include_router(pisten.router)                   # 3.111.0: Pistennamen und Lifte aus OpenStreetMap für die Ski-Ansicht
app.include_router(cast.router)
app.include_router(fernbedienung.router)
app.include_router(tagebuch_abgleich.router)
app.include_router(komoot_paket.router)
app.include_router(backup_check.router)
app.include_router(wiederherstellung.router)
app.include_router(gebiete.router)
app.include_router(wf_meine.router)                 # 3.103.0: eigene Bewertung/Notiz, Einkehr-Liste (feste Pfade vor /api/guides/{gid})
app.include_router(wf_vorschlag.router)             # 3.104.0: Vorschläge (reine Berechnung)
app.include_router(wf_region.router)                # 3.119.0: Nach Region ordnen (feste Pfade vor /api/guides/{gid})
app.include_router(wf_eigen.router)                 # 3.102.0: Eigener Wanderführer (feste Pfade vor /api/guides/{gid})
app.include_router(wf_beschreibung.router)          # 3.101.0: vor wanderfuehrer (feste Pfade vor /api/guides/{gid})
app.include_router(wanderfuehrer.router)
app.include_router(dl.router)
app.include_router(selbsttest.router)
app.include_router(wiederholungen.router)
app.include_router(gipfel.router)
app.include_router(puls.router)
app.include_router(metrics.router)
app.include_router(mydevices.router)
app.include_router(devquality.router)
app.include_router(devbatch.router)
app.include_router(datenpflege.router)
app.include_router(uhrdiag.router)
app.include_router(uhrtraining.router)
app.include_router(belastung.router)
app.include_router(aehnliche.router)
app.include_router(tourrueckblick.router)
app.include_router(layout.router)
app.include_router(stat_gruppen.router)
app.include_router(aktivitaeten.router)
app.include_router(bausteine_daten.router)
app.include_router(fitness.router)
app.include_router(kennzahl.router)
app.include_router(hinweise.router)
app.include_router(steigung.router)
app.include_router(papierkorb.router)              # 3.120.0: Papierkorb („Zuletzt gelöscht“)
app.include_router(zusammenfuehren.router)            # 3.123.0: doppelte Touren zusammenführen
app.include_router(more.router)
app.include_router(sport_umzug.router)
app.include_router(more2.router)
app.include_router(gear.router)
app.include_router(plan.router)
app.include_router(plan.tour_router)
app.include_router(pdfgen.router)
app.include_router(users_api.router)
app.include_router(security.router)
app.include_router(portals.router)
app.include_router(health.router)
app.include_router(wps.router)
app.include_router(begleiter.router)
app.include_router(devices.router)
app.include_router(updater.router)
app.mount("/", StaticFiles(directory=str(STATIC), html=True), name="static")
