"""Zusatzfunktionen: Backup, Notizen, Ziele, GPX-Export, Bestwerte."""
import io
import os
import re
import json
import shutil
import sqlite3
import tempfile
import threading
import uuid
import zipfile
from urllib.parse import quote
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse

from . import config, ctx, db, jobs, routes
from .jobs import log
from .gpxtools import TZ

router = APIRouter()


# ---------- Backup ----------
BACKUP_RESERVE = 50_000_000          # Mindestreserve (Byte), die nach dem Schreiben noch frei sein muss
BACKUP_LOCK = threading.RLock()      # 3.40.0: Sicherungen und Wiederherstellungen laufen in diesem Prozess nie gleichzeitig (wiederherstellung.py nimmt dieselbe Sperre)
BACKUP_LOCK_WAIT_S = 120
SICHERHEITSKOPIE_TAGE = 30              # 3.86.0: so lange bleibt die Sicherheitskopie „Vor Wiederherstellung“ (und damit „Rückgängig“) erhalten; die Rotation der Sicherungen zählt sie nicht mit
VOR_RESTORE = "vor-wiederherstellung"    # Kennung im Dateinamen der Sicherheitskopie, die vor einer Wiederherstellung angelegt wird


class BackupError(Exception):
    """Sicherung konnte nicht (vollständig und prüfbar) geschrieben werden; es bleibt keine halbe Datei zurück."""


def _backup_files():
    """Dateien, die zusätzlich zur Datenbank ins ZIP kommen: (Quelle, Name im ZIP)."""
    out = []
    if config.TRACK_DIR.exists():       # lokale Touren: Original-GPX gehören zum Datenbestand
        for g in sorted(list(config.TRACK_DIR.glob("*.gpx")) + list(config.TRACK_DIR.glob("*.hr.json")) + list(config.TRACK_DIR.glob("*.met.json")) + list(config.TRACK_DIR.glob("*.uhr.json"))):
            out.append((g, f"tracks/{g.name}"))
    dd = config.DB_PATH.parent / "devices"
    if dd.is_dir():                     # eigene Gerätefotos („Meine Geräte“)
        for g in sorted(dd.glob("*.jpg")):
            out.append((g, f"devices/{g.name}"))
    return out


def backup_size_estimate(strip_secrets=False):
    """Obere Schätzung der ZIP-Größe (unkomprimierte Summe aller Teile)."""
    n = 0
    for f in [config.DB_PATH] + ([config.SYSTEM_DB] if not strip_secrets else []) + ([g for g, _ in _backup_files()] if not strip_secrets else []):
        try:
            n += f.stat().st_size
        except OSError:
            pass
    return n


def _write_zip(fileobj, td, strip_secrets):
    tmp = Path(td) / "komoot_hub.sqlite"
    src = sqlite3.connect(str(config.DB_PATH))
    dst = sqlite3.connect(str(tmp))
    with dst:
        src.backup(dst)
    src.close()
    if strip_secrets:
        for k in config.SECRET_KEYS:
            dst.execute("UPDATE settings SET v='' WHERE k=?", (k,))
        dst.commit()
    dst.close()
    with zipfile.ZipFile(fileobj, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp, "komoot_hub.sqlite")
        u = ctx.uid()
        if u:
            z.writestr("UID.txt", u)
        if config.SYSTEM_DB.exists() and not strip_secrets:
            st = Path(td) / "system.sqlite"
            a = sqlite3.connect(str(config.SYSTEM_DB)); b = sqlite3.connect(str(st))
            with b:
                a.backup(b)
            a.close(); b.close()
            z.write(st, "system.sqlite")
        if not strip_secrets:
            for g, n in _backup_files():
                z.write(g, n)
        z.writestr("INFO.txt", f"Meine Touren Sicherung {datetime.now(TZ).isoformat()}\nWiederherstellen: deploy/restore.sh <datei.zip>\n")


def make_backup(dest_dir=None, strip_secrets=False, keep=14, kennung=""):
    """Konsistente Kopie der Datenbank als ZIP. Gibt Pfad (dest_dir) oder (Name, Bytes) zurück.
    Mit Zielordner: erst Platz prüfen, in eine .part-Datei schreiben, ZIP und eingebettete Datenbank prüfen, dann atomar umbenennen.
    Bei jedem Fehler wird die .part-Datei gelöscht und BackupError geworfen; bisherige Sicherungen bleiben unangetastet (keine Rotation).
    kennung (3.40.0): Zusatz im Dateinamen, z. B. „vor-wiederherstellung“; solche Dateien tragen auch die Sekunden im Namen (zwei in derselben Minute überschreiben sich nicht).
    keep=0: nichts Altes löschen. Läuft gerade eine Wiederherstellung, wird bis zu zwei Minuten gewartet."""
    if not BACKUP_LOCK.acquire(timeout=BACKUP_LOCK_WAIT_S):
        raise BackupError("Es läuft gerade eine andere Sicherung oder ein Zurückspielen.")
    try:
        return _make_backup(dest_dir, strip_secrets, keep, kennung)
    finally:
        BACKUP_LOCK.release()


def _make_backup(dest_dir, strip_secrets, keep, kennung):
    name = f"meine-touren-{kennung}-{datetime.now(TZ):%Y-%m-%d_%H%M%S}.zip" if kennung else f"meine-touren-{datetime.now(TZ):%Y-%m-%d_%H%M}.zip"
    if dest_dir is None:
        buf = io.BytesIO()
        with tempfile.TemporaryDirectory() as td:
            _write_zip(buf, td, strip_secrets)
        return name, buf.getvalue()
    d = Path(dest_dir); d.mkdir(parents=True, exist_ok=True)
    for stale in d.glob("meine-touren-*.zip.part"):                    # Reste eines abgebrochenen Laufs (älter als 10 Minuten)
        try:
            if time.time() - stale.stat().st_mtime > 600:
                stale.unlink()
        except OSError:
            pass
    need = backup_size_estimate(strip_secrets) + BACKUP_RESERVE
    try:
        free = shutil.disk_usage(d).free
    except OSError:
        free = None
    if free is not None and free < need:
        raise BackupError(f"Zu wenig freier Speicher im Sicherungsordner: {free // 1_000_000} MB frei, mindestens {need // 1_000_000} MB nötig")
    p, n = d / name, 1
    while kennung and p.exists():                                       # zwei Sicherheitskopien in derselben Sekunde: die frühere nie überschreiben
        n += 1
        p = d / f"{name[:-4]}-{n}.zip"
    name = p.name
    part = d / (name + ".part")
    try:
        with tempfile.TemporaryDirectory() as td:
            with open(part, "wb") as fh:
                _write_zip(fh, td, strip_secrets)
                fh.flush()
                os.fsync(fh.fileno())
        from . import backup_check
        chk = backup_check.pruefe_zip(part, tief=False)
        if not chk["ok"]:
            raise BackupError("Die neue Sicherung hat die Prüfung nicht bestanden: " + chk["fehler"])
        part.chmod(0o600)
        os.replace(part, p)
    except BackupError:
        part.unlink(missing_ok=True)
        raise
    except Exception as e:  # noqa
        part.unlink(missing_ok=True)
        raise BackupError(f"{e.__class__.__name__}: {str(e)[:200]}") from e
    if keep:
        alle = list(d.glob("meine-touren-*.zip")) + list(d.glob("komoot-hub-*.zip"))
        for old in sorted([f for f in alle if VOR_RESTORE not in f.name], key=lambda f: f.stat().st_mtime)[:-keep]:
            old.unlink()
        for f in alle:                                                  # Sicherheitskopien vor einer Wiederherstellung: nicht mit der Rotation, sondern erst nach 30 Tagen
            try:
                if VOR_RESTORE in f.name and time.time() - f.stat().st_mtime > SICHERHEITSKOPIE_TAGE * 86400:
                    f.unlink()
            except OSError:
                pass
    return p


@router.post("/api/backup/now")
def api_backup_now():
    """Sofort eine Sicherung in den Sicherungsordner schreiben (für den Hinweis „noch keine Sicherung“)."""
    p = auto_backup(max_age_s=0)
    if not p:
        raise HTTPException(500, "Die Sicherung konnte nicht geschrieben werden: " + (backup_fehler() or db.get("backup_err") or "unbekannter Fehler"))
    return {"ok": True, "name": Path(str(p)).name}


@router.get("/api/backup")
def api_backup():
    name, data = make_backup(strip_secrets=True)
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


# ---------- Umzugspaket (komplette Sicherung für einen neuen Server) ----------
def _admin_only(request: Request):
    u = getattr(request.state, "user", None)
    if u and u["role"] != "admin":
        raise HTTPException(403, "Nur für Administratoren")


def _umzug_dir():
    return config.BACKUP_ROOT / "umzug"


@router.post("/api/backup/full")
def api_backup_full(request: Request):
    """Umzugspaket im Hintergrund erstellen (Datenbanken, Fotos, Strecken, Schlüssel – der gesamte Datenordner)."""
    _admin_only(request)
    from . import umzug
    def machen():
        with BACKUP_LOCK:               # nicht gleichzeitig mit einer Wiederherstellung (3.40.0)
            log(f"Umzugspaket: {umzug.make(config.DATA_DIR, _umzug_dir(), config.VERSION)}")
    if not jobs.start("Umzugspaket erstellen", machen):
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": True}


@router.get("/api/backup/full")
def api_backup_full_list(request: Request):
    _admin_only(request)
    d = _umzug_dir()
    return [{"name": f.name, "size": f.stat().st_size, "ts": int(f.stat().st_mtime)} for f in sorted(d.glob("meine-touren-umzug-*.zip"), reverse=True)] if d.is_dir() else []


@router.get("/api/backup/full/{name}")
def api_backup_full_get(name: str, request: Request):
    _admin_only(request)
    f = _umzug_dir() / Path(name).name
    if not re.fullmatch(r"meine-touren-umzug-[0-9_-]+\.zip", f.name) or not f.is_file():
        raise HTTPException(404)
    return FileResponse(f, media_type="application/zip", filename=f.name)


# ---------- Notizen ----------
@router.post("/api/tours/{tour_id}/note")
def api_note(tour_id: str, body: dict):
    """Notiz der Oberfläche (ersetzt). 3.57.0: bis 20 000 Zeichen (vorher 5000 – eine mit dem Tagebuch zusammengeführte Notiz wird so nie gekürzt)
    und mit Stempel „geändert am“ (tour_notes.ts), an dem der Abgleich mit dem Tagebuch erkennt, ob sich die Notiz am Server geändert hat."""
    from . import tagebuch_abgleich
    note = (body.get("note") or "").strip()[:tagebuch_abgleich.NOTIZ_MAX]
    if not db.one("SELECT 1 x FROM tours WHERE id=?", (tour_id,)):
        raise HTTPException(404, "Tour nicht gefunden")
    tagebuch_abgleich.notiz_set(tour_id, note)
    return {"ok": True}


# ---------- Ziele ----------
# Einzige Stelle, an der Ziele gepflegt werden (Statistik → Ziele; der Baustein „Ziele“ zeigt sie überall an). 3.45.0: period = year (Jahresziel, Feld „year“) | week (Wochenziel:
# gilt für jede Woche von Montag bis Sonntag, year = 0). Ältere Bausteine mit eigenem Ziel ziehen beim Öffnen der Datenbank hierher um (app/baustein_umzug.py).
METRICS = {"km", "up", "count", "hours"}


@router.get("/api/goals")
def api_goals():
    rows = db.query("SELECT * FROM goals ORDER BY year DESC, id")
    for r in rows:
        r["period"] = r.get("period") or "year"
    return rows


@router.post("/api/goals")
def api_goal_add(body: dict):
    period = body.get("period") or "year"
    if period not in ("year", "week"):
        raise HTTPException(400, "Zeitraum des Ziels: year oder week")
    try:
        year, target = (0 if period == "week" else int(body["year"])), float(body["target"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(400, "Jahr und Zielwert angeben")
    metric = body.get("metric", "km")
    if metric not in METRICS or not target > 0 or target > 1e7:
        raise HTTPException(400, "Ungültiges Ziel")
    from . import gpxtools, stat_gruppen
    sport = gpxtools.norm(body.get("sport") or "")[0]
    if sport.startswith(stat_gruppen.PREFIX) and not any(stat_gruppen.PREFIX + g["id"] == sport for g in stat_gruppen.load()):   # 3.59.0: Ziel für eine Statistik-Gruppe
        raise HTTPException(400, "Diese Statistik-Gruppe gibt es nicht (mehr)")
    db.execute("INSERT INTO goals(year,sport,metric,target,period) VALUES(?,?,?,?,?)", (year, sport, metric, target, period))   # 3.59.0: Schneeschuh bleibt Schneeschuh
    return {"ok": True}


@router.delete("/api/goals/{gid}")
def api_goal_del(gid: int):
    db.execute("DELETE FROM goals WHERE id=?", (gid,))
    return {"ok": True}


# ---------- GPX-Export ----------
def _esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def tour_gpx(t, pts):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<gpx version="1.1" creator="Meine Touren" xmlns="http://www.topografix.com/GPX/1/1">',
           f'<metadata><name>{_esc(t["name"])}</name></metadata>',
           f'<trk><name>{_esc(t["name"])}</name><trkseg>']
    for p in pts:
        ele = f"<ele>{p[2]}</ele>" if len(p) > 2 and p[2] is not None else ""
        tm = ""
        if len(p) > 3 and p[3] is not None and t["start_ts"]:
            tm = "<time>" + datetime.fromtimestamp(t["start_ts"] + p[3] / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "</time>"
        out.append(f'<trkpt lat="{p[0]}" lon="{p[1]}">{ele}{tm}</trkpt>')
    out.append("</trkseg></trk></gpx>")
    return "\n".join(out)


def _anhang(name):
    """Content-Disposition für beliebige Namen (3.133.2): Kopfzeilen erlauben nur Latin-1 – ASCII-Ersatz plus echter Name in filename*."""
    return "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (re.sub(r'[^\x20-\x7e]|["\\]', "_", name), quote(name))


@router.get("/api/tours/{tour_id}/gpx")
def api_gpx(tour_id: str):
    t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    pts = routes.load_or_restore(tour_id)          # 3.105.3: fehlt nur die Anzeige-Strecke, kommt sie aus der Original-GPX (lokale Tour)
    if not pts:
        raise HTTPException(404, "Strecke und Original-GPX fehlen (Datei über Hochladen nachladen)" if t["source"] == "local"
                            else "Strecke noch nicht geladen (Tour mit Komoot abgleichen)")
    fn = "".join(c if c.isalnum() or c in " -_" else "_" for c in t["name"]).strip() or tour_id
    from . import tracks
    text = tour_gpx(t, pts)
    hr = tracks.hr_series(tour_id)
    if hr:
        text = tracks.merge_hr(text, hr)[0]
    return Response(text, media_type="application/gpx+xml", headers={"Content-Disposition": _anhang(fn + ".gpx")})


# ---------- Bestwerte: höchste Punkte aus den gespeicherten Strecken ----------
_alt_cache = {}


@router.get("/api/records/altitude")
def api_altitude(limit: int = 10):
    res = []
    if routes.D.exists():
        for f in routes.D.glob("*.json"):
            if f.name.endswith(".s.json"):
                continue
            key = (f.name, f.stat().st_mtime)
            if key not in _alt_cache:
                try:
                    alts = [p[2] for p in json.loads(f.read_text()) if len(p) > 2 and p[2] is not None]
                except (ValueError, TypeError):
                    alts = []
                _alt_cache[key] = max(alts) if alts else None
            if _alt_cache[key] is not None:
                res.append({"id": f.stem, "alt": _alt_cache[key]})
    res.sort(key=lambda r: -r["alt"])
    return res[:limit]


# ---------- Kartenkacheln: Cache-Proxy (nur auf Abruf, kein Massen-Download) ----------
import os
import logging
import time

import requests
from fastapi.responses import FileResponse, RedirectResponse

TILE_UP = {
    "osm": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "topo": "https://tile.opentopomap.org/{z}/{x}/{y}.png",
    "sat": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    "dem": "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",     # 3.105.0: Höhenkacheln (Terrarium) für das Gelände der Flug-Ansicht
}
TILE_MAXZ = {"osm": 19, "topo": 17, "sat": 19, "dem": 15}     # 3.107.0: höchste Stufe je Anbieter (Terrarium-Höhenkacheln gibt es bis 15; der 3D-Flug braucht Karte/Satellit bis 18, Höhen bis 14); darüber 404, nie ein Abruf beim Anbieter
TILE_TTL = 14 * 86400
TILE_DIR = config.TILE_CACHE
UA = {"User-Agent": "MeineTouren/1.0 (privates Selbsthosting; https://github.com/hilde0407/meine-touren)"}


TILE_RATE = 1200           # Abrufe je Minute und Benutzer bzw. Adresse (großzügig: eine große Karte lädt 30–80 Kacheln auf einmal, das Gelände des 3D-Flugs etwa 250 beim Start und dann je Bodenbild bis zu 16)
TILE_DOWN_S = 30           # nach einem Fehler beim Anbieter wird er so lange nicht erneut angefragt (kurz gehalten: nie über 60 s)
_TILE_HITS: dict = {}
_TILE_DOWN: dict = {}
_TILE_LOCK = threading.Lock()


def _tile_limit(key, limit=None, now=None):
    """Gleitendes Fenster von 60 s. Gibt die Sekunden bis zum nächsten freien Abruf zurück oder 0, wenn der Abruf erlaubt ist."""
    now = time.time() if now is None else now
    limit = TILE_RATE if limit is None else limit
    with _TILE_LOCK:
        q = _TILE_HITS.setdefault(key, [])
        while q and q[0] <= now - 60:
            q.pop(0)
        if len(q) >= limit:
            return max(1, int(q[0] + 60 - now) + 1)
        q.append(now)
        if len(_TILE_HITS) > 2000:                          # Aufräumen: Schlüssel ohne aktuelle Abrufe vergessen
            for k in [k for k, v in _TILE_HITS.items() if not v or v[-1] <= now - 60]:
                _TILE_HITS.pop(k, None)
    return 0


# 3.112.1 (MT-07): Anonyme Abrufe (nur Freigabeseiten /s/… und /pub/… ohne Konto) sind enger begrenzt als angemeldete. Ohne angelegte Benutzer (Altbetrieb) gilt jeder Abruf als angemeldet.
TILE_RATE_ANON = 240       # Abrufe je Minute und Adresse (eine Freigabeseite lädt etwa 30–80 Kacheln)
TILE_FETCH_ANON = 60       # davon höchstens so viele Abrufe beim Anbieter je Minute und Adresse (Rest nur aus dem Zwischenspeicher)
TILE_FETCH_ANON_ALL = 600  # ... und insgesamt über alle anonymen Adressen
TILE_WRITE_PRUNE = 200_000_000   # nach so vielen neu geschriebenen Bytes wird der Zwischenspeicher gleich aufgeräumt (nicht erst täglich)
_TILE_WRITTEN = [0]
_TILE_PRUNING = threading.Lock()
_ANON_PAGES = ("/s/", "/pub/")


def _anonym(request):
    """True: kein Konto (Cookie ohne Sitzung) bei vorhandenen Benutzern."""
    from . import auth
    return not ctx.uid() and auth.users_exist()


def _von_freigabeseite(request):
    """Der Abruf kommt aus einer eigenen Freigabeseite (Referer mit gleichem Host und Pfad /s/… oder /pub/…). Der Kopf lässt sich von Programmen fälschen;
    er hält Fremde nicht auf, die Kontingente (TILE_FETCH_ANON …) begrenzen den Schaden."""
    from urllib.parse import urlsplit
    try:
        ref = urlsplit(request.headers.get("referer") or "")
        host = (request.headers.get("host") or "").lower()
        return bool(ref.netloc) and ref.netloc.lower() == host and ref.path.startswith(_ANON_PAGES)
    except ValueError:
        return False


def _tile_geschrieben(n):
    _TILE_WRITTEN[0] += n
    if _TILE_WRITTEN[0] >= TILE_WRITE_PRUNE and _TILE_PRUNING.acquire(blocking=False):
        _TILE_WRITTEN[0] = 0

        def _lauf():
            try:
                prune_tiles()
            finally:
                _TILE_PRUNING.release()
        threading.Thread(target=_lauf, daemon=True).start()


@router.get("/tiles/{style}/{z}/{x}/{y}")
def api_tile(style: str, z: int, x: int, y: int, request: Request):
    if style not in TILE_UP or not (0 <= z <= TILE_MAXZ.get(style, 0)) or x < 0 or y < 0 or x >= 2 ** z or y >= 2 ** z:
        raise HTTPException(404)
    anon = _anonym(request)
    ip = request.client.host if request.client else "-"
    wait = _tile_limit(("anon", ip) if anon else (ctx.uid() or ip), TILE_RATE_ANON if anon else TILE_RATE)
    if wait:
        return Response(status_code=429, content="Zu viele Kartenabrufe – bitte kurz warten.", media_type="text/plain; charset=utf-8", headers={"Retry-After": str(wait), "Cache-Control": "no-store"})
    f = TILE_DIR / style / str(z) / str(x) / f"{y}.png"
    fresh = f.exists() and time.time() - f.stat().st_mtime < TILE_TTL
    holen = config.TILE_FETCH and time.time() - _TILE_DOWN.get(style, 0) >= TILE_DOWN_S
    if holen and not fresh and anon:
        holen = (_von_freigabeseite(request) and _tile_limit(("anon-fetch", ip), TILE_FETCH_ANON) == 0
                 and _tile_limit(("anon-fetch-all",), TILE_FETCH_ANON_ALL) == 0)
        if not holen and not f.exists():
            return Response(status_code=403, content="Kartenabruf nur aus einer Freigabeseite oder nach Anmeldung.", media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-store"})
    if not fresh and holen:
        try:
            r = requests.get(TILE_UP[style].format(z=z, x=x, y=y), headers=UA, timeout=8)
            if r.status_code in (429, 500, 502, 503, 504):
                _TILE_DOWN[style] = time.time()               # Anbieter überlastet oder gestört: kurz in Ruhe lassen, nicht in Dauerschleife anfragen
            if r.status_code == 200 and r.content:
                f.parent.mkdir(parents=True, exist_ok=True)
                # eindeutiger Temp-Name: zwei gleichzeitige Abrufe derselben Kachel dürfen sich nicht die Datei wegnehmen
                tmp = f.with_name(f"{f.stem}.{uuid.uuid4().hex}.tmp")
                try:
                    tmp.write_bytes(r.content); tmp.replace(f)
                    _tile_geschrieben(len(r.content))
                except OSError:
                    if not f.exists():                # Windows verweigert das Ersetzen, wenn ein anderer Abruf gerade dieselbe Kachel schreibt – dann gewinnt dieser
                        raise
                finally:
                    tmp.unlink(missing_ok=True)       # nach Erfolg schon weg, bei Fehler keine Reste
                fresh = True
        except requests.RequestException:
            _TILE_DOWN[style] = time.time()
    if not f.exists():   # Server kommt nicht ins Internet: Browser direkt zum Kartenanbieter weiterleiten (nie lange zwischenspeichern, sonst bleibt der Fehler hängen)
        return RedirectResponse(TILE_UP[style].format(z=z, x=x, y=y), status_code=307, headers={"Cache-Control": "no-store"})
    ct = "image/jpeg" if style == "sat" else "image/png"
    return FileResponse(f, media_type=ct, headers={"Cache-Control": "public, max-age=86400" if fresh else "public, max-age=60"})   # veraltete Kachel (Anbieter nicht erreichbar): wird trotzdem geliefert, aber nur kurz gemerkt


def prune_tiles(max_bytes=1_500_000_000):
    if not TILE_DIR.exists():
        return 0
    files = [(p.stat().st_mtime, p.stat().st_size, p) for p in TILE_DIR.rglob("*.png") if p.is_file()]
    total, removed = sum(s for _, s, _ in files), 0
    for _, s, p in sorted(files, key=lambda t: t[0]):
        if total <= max_bytes:
            break
        p.unlink(missing_ok=True); total -= s; removed += 1
    return removed


# ---------- Wetter am Tourtag (Open-Meteo, kostenlos, ohne Schlüssel) ----------
WMO = {0: "klar", 1: "überwiegend klar", 2: "teils bewölkt", 3: "bedeckt", 45: "Nebel", 48: "Reifnebel", 51: "leichter Nieselregen", 53: "Nieselregen",
       55: "starker Nieselregen", 56: "gefrierender Nieselregen", 57: "gefrierender Nieselregen", 61: "leichter Regen", 63: "Regen", 65: "starker Regen",
       66: "gefrierender Regen", 67: "gefrierender Regen", 71: "leichter Schneefall", 73: "Schneefall", 75: "starker Schneefall", 77: "Schneegriesel",
       80: "leichte Schauer", 81: "Schauer", 82: "heftige Schauer", 85: "Schneeschauer", 86: "starke Schneeschauer", 95: "Gewitter", 96: "Gewitter mit Hagel", 99: "Gewitter mit Hagel"}


def fetch_weather(t):
    day = datetime.fromtimestamp(t["start_ts"], tz=TZ).date()
    end_day = datetime.fromtimestamp(t["end_ts"] or t["start_ts"], tz=TZ).date()
    old = (datetime.now(TZ).date() - day).days > 6
    url = "https://archive-api.open-meteo.com/v1/archive" if old else "https://api.open-meteo.com/v1/forecast"
    prm = {"latitude": t["lat"], "longitude": t["lng"], "start_date": day.isoformat(), "end_date": end_day.isoformat(), "timezone": "Europe/Berlin",
           "hourly": "temperature_2m,precipitation,weather_code,wind_speed_10m,snowfall,snow_depth"}
    prm["start_date"] = (day - timedelta(days=3)).isoformat()      # drei Tage davor: Neuschnee vor der Tour
    if not old:
        prm.pop("start_date"); prm.pop("end_date"); prm["past_days"] = 7; prm["forecast_days"] = 1
    r = requests.get(url, params=prm, headers=UA, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"Wetterdienst: HTTP {r.status_code}")
    h = r.json().get("hourly") or {}
    rows, snow72, depth = [], 0.0, []
    sf, sd = h.get("snowfall") or [], h.get("snow_depth") or []
    for i, tm in enumerate(h.get("time", [])):
        ts = int(datetime.fromisoformat(tm).replace(tzinfo=TZ).timestamp())
        if t["start_ts"] - 72 * 3600 < ts <= t["start_ts"]:
            snow72 += (sf[i] if i < len(sf) else None) or 0
        if t["start_ts"] - 3600 < ts < (t["end_ts"] or t["start_ts"]) + 1800:
            rows.append({"ts": ts, "t": h["temperature_2m"][i], "p": h["precipitation"][i], "c": h["weather_code"][i], "w": h["wind_speed_10m"][i],
                         "s": (sf[i] if i < len(sf) else None) or 0})
            if i < len(sd) and sd[i] is not None:
                depth.append(sd[i] * 100)                   # Meter -> cm
    if not rows:
        raise RuntimeError("Keine Wetterdaten für diesen Zeitraum")
    temps = [r["t"] for r in rows if r["t"] is not None]
    code = max((r["c"] for r in rows if r["c"] is not None), default=0)
    return {"tmin": min(temps), "tmax": max(temps), "precip": round(sum(r["p"] or 0 for r in rows), 1), "wind": max((r["w"] or 0) for r in rows),
            "code": code, "text": WMO.get(code, "–"), "hours": len(rows),
            "snowfall": round(sum(r["s"] for r in rows), 1), "snow72": round(snow72, 1), "snow_depth": round(max(depth)) if depth else None}


@router.get("/api/tours/{tour_id}/weather")
def api_weather(tour_id: str):
    t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
    if not t or t["lat"] is None:
        raise HTTPException(404, "Tour oder Startpunkt unbekannt")
    c = db.one("SELECT js,ts FROM weather WHERE id=?", (tour_id,))
    old = json.loads(c["js"]) if c else None
    if old and "snow72" in old and (time.time() - c["ts"] < 86400 * 30 or (time.time() - t["start_ts"]) > 10 * 86400):
        return old
    try:
        w = fetch_weather(t)
    except Exception as e:  # noqa
        if old:                                   # ältere Daten ohne Schneeangaben sind besser als nichts
            return old
        raise HTTPException(502, str(e))
    db.execute("INSERT OR REPLACE INTO weather(id,js,ts) VALUES(?,?,?)", (tour_id, json.dumps(w), int(time.time())))
    return w


# ---------- Namensvorschläge aus Kartendaten (Nominatim + Overpass, beide OpenStreetMap) ----------
_last_geo = [0.0]
import threading
_geo_lock = threading.Lock()
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://lz4.overpass-api.de/api/interpreter",
            "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.openstreetmap.fr/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
OVERPASS_UA = {"User-Agent": "MeineTouren/3.112 (privates Selbsthosting; +https://github.com/hilde0407/meine-touren)", "Accept": "application/json"}
_OV_WIEDER = (429, 502, 503, 504)
_ovlog = logging.getLogger("meine-touren.overpass")


def _host(u):
    h = u.split("//", 1)[-1].split("/", 1)[0]
    return h[len("overpass."):] if h.startswith("overpass.") and h != "overpass.private.coffee" else h


def overpass(q, timeout=12, runden=1, gesamt=None, pause=1.5):
    """Overpass-Abfrage mit Spiegeln. Rückgabe: Elemente. Fehler: RuntimeError("Overpass: <Ursache> (<Server>); …") mit der echten Ursache je Server.
    HTTP 429/502/503/504 und Abbrüche werden nach kurzer Pause beim nächsten Spiegel wiederholt (bis `runden`). HTTP 200 mit „remark“
    (runtime error / Zeitüberschreitung) und ohne Elemente gilt als Fehler, denn Overpass antwortet so bei Abbruch."""
    fehler, ende = [], (time.time() + gesamt if gesamt else None)
    for runde in range(max(1, runden)):
        wieder = False
        for u in OVERPASS:
            if ende and time.time() >= ende:
                break
            h = _host(u)
            try:
                r = requests.post(u, data={"data": q}, headers=OVERPASS_UA, timeout=timeout)
            except requests.RequestException as ex:
                fehler.append(f"{'Zeitüberschreitung' if isinstance(ex, requests.Timeout) else type(ex).__name__} ({h})")
                continue
            if r.status_code != 200:
                fehler.append(f"HTTP {r.status_code} ({h})")
                if r.status_code in _OV_WIEDER:
                    wieder = True
                    if runden > 1:
                        time.sleep(min(pause * (runde + 1), 4))
                continue
            try:
                js = r.json()
            except ValueError:
                kopf = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", r.text or "")).strip()[:50]      # 3.112.4: Anfang der Antwort in der Ursache (Fehlerseite, Sperre, XML …)
                fehler.append(f"keine JSON-Antwort ({h}{': ' + kopf if kopf else ''})")
                continue
            els = js.get("elements") or []
            rem = str(js.get("remark") or "").strip()
            if rem and not els:
                fehler.append(f"Abbruch: {rem[:60]} ({h})")
                wieder = True
                continue
            return els
        if not wieder or (ende and time.time() >= ende):
            break
    msg = "Overpass: " + ("; ".join(fehler) if fehler else "keine Antwort")
    _ovlog.warning(msg)
    raise RuntimeError(msg)


def _hav(a, b):
    from math import asin, cos, radians, sin, sqrt
    la, lb = radians(a[0]), radians(b[0]); dl, dn = lb - la, radians(b[1] - a[1])
    return 2 * 6371000 * asin(sqrt(sin(dl / 2) ** 2 + cos(la) * cos(lb) * sin(dn / 2) ** 2))


def place_name(lat, lng):
    """Ortsname (Dorf/Stadt/Ortsteil) zu einer Koordinate; Ergebnisse werden zwischengespeichert."""
    key = f"{lat:.3f},{lng:.3f}"
    with _geo_lock:                                  # Nominatim: höchstens 1 Anfrage pro Sekunde, auch bei parallelen Aufrufen
        c = db.one("SELECT name FROM geocache WHERE k=?", (key,))
        if c:
            return c["name"] or None
        wait = 1.1 - (time.time() - _last_geo[0])
        if wait > 0:
            time.sleep(wait)
        _last_geo[0] = time.time()
        r = requests.get("https://nominatim.openstreetmap.org/reverse", headers=UA, timeout=8,
                         params={"format": "jsonv2", "lat": lat, "lon": lng, "zoom": 14, "accept-language": "de", "addressdetails": 1})
        if r.status_code != 200:
            raise RuntimeError(f"Ortssuche: HTTP {r.status_code}")
        a = r.json().get("address") or {}
        name = next((a[k] for k in ("hamlet", "village", "suburb", "town", "city_district", "city", "municipality", "county") if a.get(k)), None)
        db.execute("INSERT OR REPLACE INTO geocache(k,name,ts) VALUES(?,?,?)", (key, name or "", int(time.time())))
        return name


_ov_down = [0.0]          # Zeitpunkt, bis zu dem Overpass als nicht erreichbar gilt (spart minutenlange Wartezeiten)


def nominatim_peaks(lat, lng, r=350):
    """Ausweichweg ohne Overpass: Gipfel in der Nähe über die Nominatim-Suche (höchstens 1 Anfrage pro Sekunde)."""
    dl, dn = 0.0065, 0.0095
    with _geo_lock:
        wait = 1.1 - (time.time() - _last_geo[0])
        if wait > 0:
            time.sleep(wait)
        _last_geo[0] = time.time()
        resp = requests.get("https://nominatim.openstreetmap.org/search", headers=UA, timeout=10, params={
            "q": "peak", "viewbox": f"{lng - dn},{lat + dl},{lng + dn},{lat - dl}", "bounded": 1, "format": "jsonv2", "limit": 10, "accept-language": "de"})
    if resp.status_code != 200:
        raise RuntimeError(f"Nominatim: HTTP {resp.status_code}")
    out = []
    for e in resp.json():
        if e.get("category") == "natural" and e.get("type") == "peak" and e.get("name"):
            out.append({"lat": float(e["lat"]), "lon": float(e["lon"]), "tags": {"name": e["name"]}})
    return out


def peak_name(lat, lng):
    key = f"peak:{lat:.3f},{lng:.3f}"
    c = db.one("SELECT name FROM geocache WHERE k=?", (key,))
    if c:
        return c["name"] or None
    q = f'[out:json][timeout:10];(node(around:350,{lat},{lng})["natural"~"peak|saddle"]["name"];node(around:350,{lat},{lng})["tourism"="alpine_hut"]["name"];);out;'
    els = None
    if time.time() > _ov_down[0]:
        try:
            els = overpass(q, 10)
        except RuntimeError:
            _ov_down[0] = time.time() + 600          # 10 Minuten lang nicht erneut versuchen
    if els is None:
        els = [e for e in nominatim_peaks(lat, lng) if _hav((lat, lng), (e["lat"], e["lon"])) <= 350]
    els.sort(key=lambda x: _hav((lat, lng), (x["lat"], x["lon"])))
    name = (els[0].get("tags") or {}).get("name") if els else None
    db.execute("INSERT OR REPLACE INTO geocache(k,name,ts) VALUES(?,?,?)", (key, name or "", int(time.time())))
    return name


TRAIL_BRANDS = re.compile(r"wisper|traumschleife|traumpfad|hiwwel|saar-?hunsr|rheinsteig|rheingau|soonwald|nahe|taunus|lahn|westerwald|premiumweg|steig|trail|schleife", re.I)
ROUTE_TYPES = {"bike": "bicycle|mtb", "walk": "hiking|foot|running"}
BIKE_SPORTS = {"touringbicycle", "e_touringbicycle", "racebike", "mtb"}


def _near(p, nodes, r):
    # grobe Vorauswahl über Gradabstand, dann exakt
    dl, dn = r / 111000.0, r / 75000.0
    return any(abs(p[0] - a) < dl and abs(p[1] - b) < dn and _hav(p, (a, b)) <= r for a, b in nodes)


def trail_names(t, pts, fetch=None):
    """Benannte Wander-/Radrouten (Wispertrails, Traumschleifen, Hiwweltouren …), denen die Tour folgt (OpenStreetMap-Routenrelationen)."""
    import hashlib
    if len(pts) < 5:
        return []
    n = min(40, max(8, len(pts) // 8))
    samp = [(pts[int(i * (len(pts) - 1) / (n - 1))][0], pts[int(i * (len(pts) - 1) / (n - 1))][1]) for i in range(n)]
    kind = ROUTE_TYPES["bike" if t["sport"] in BIKE_SPORTS else "walk"]
    key = "trail:" + hashlib.md5((kind + ",".join(f"{a:.4f},{b:.4f}" for a, b in samp)).encode()).hexdigest()
    c = db.one("SELECT name FROM geocache WHERE k=?", (key,))
    if c:
        return json.loads(c["name"] or "[]")
    poly = ",".join(f"{a:.5f},{b:.5f}" for a, b in samp)
    q = f'[out:json][timeout:12];rel(around:30,{poly})["route"~"^({kind})$"]["name"];out tags geom;'
    if fetch:
        els = fetch(q)
    else:
        els = overpass(q, 14)
    found = []
    for el in els:
        tags = el.get("tags") or {}
        nodes = [(g["lat"], g["lon"]) for m in el.get("members", []) if m.get("geometry") for g in m["geometry"]]
        if not nodes:
            continue
        cov = sum(1 for p in samp if _near(p, nodes, 60)) / len(samp)
        if cov < 0.6:
            continue
        name = tags["name"].strip()
        found.append((bool(TRAIL_BRANDS.search(name) or TRAIL_BRANDS.search(tags.get("network:name", "") + tags.get("operator", ""))), cov, name, tags.get("ref")))
    found.sort(key=lambda x: (not x[0], -x[1]))
    names = []
    for _, _, nm, ref in found:
        if nm not in names:
            names.append(nm)
    names = names[:3]
    db.execute("INSERT OR REPLACE INTO geocache(k,name,ts) VALUES(?,?,?)", (key, json.dumps(names, ensure_ascii=False), int(time.time())))
    return names


def name_suggestions(t, pts, part="all"):
    from . import sportnamen
    sp = sportnamen.wort(t["sport"])                  # 3.105.4: Vorgabename aus dem Katalog (gpxtools.CATALOG), keine zweite Liste
    if not pts:
        pts = [[t["lat"], t["lng"], None]] if t["lat"] is not None else []
    if not pts:
        raise RuntimeError("Keine Kartendaten vorhanden")
    start, end = pts[0], pts[-1]
    far = max(pts, key=lambda p: _hav(start, p))
    hi = max((p for p in pts if len(p) > 2 and p[2] is not None), key=lambda p: p[2], default=None)
    errs, out = [], []

    def safe(fn, *a):
        try:
            return fn(*a)
        except Exception as e:  # noqa
            errs.append(str(e)); return None
    loop = _hav(start, end) < max(500, 0.15 * (t["dist_m"] or 0))
    want_peak = part in ("all", "peak") and hi is not None and start[2] is not None and hi[2] - start[2] >= 150 and t["sport"] in ("hike", "mountaineering", "skitour", "snowshoe", "nordicwalking", "skialpin")

    def do_guides():
        from .wanderfuehrer import guide_matches
        return safe(guide_matches, pts) if part in ("all", "guides") else []

    def do_trails():
        return (safe(trail_names, t, pts) or []) if part in ("all", "trails") else []

    def do_places():
        a_ = safe(place_name, start[0], start[1])
        b_ = None if loop or part != "all" and part != "places" else safe(place_name, end[0], end[1])
        f_ = safe(place_name, far[0], far[1]) if (part in ("all", "places") and loop and _hav(start, far) > 2500) else None
        return a_, b_, f_

    def do_peak():
        return safe(peak_name, hi[0], hi[1]) if want_peak else None

    if part == "all":      # wie in den Tourdetails: Overpass (Wege, Gipfel, Wanderführer) und Nominatim (Orte) laufen gleichzeitig statt nacheinander
        import contextvars
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as ex:
            fs = [ex.submit(contextvars.copy_context().run, fn) for fn in (do_guides, do_trails, do_places, do_peak)]
            guides, trails, (a, b, f), pk = [x.result() for x in fs]
    else:
        guides = do_guides()
        if part == "guides":
            return [x for bk, ti in (guides or []) for x in ((f"{ti} ({bk})", ti) if bk else (ti,)) if x != t["name"]]
        trails = do_trails()
        a, b, f = do_places()
        pk = do_peak()
    for tn in trails:
        out.append(tn)
        if a and a.lower() not in tn.lower():
            out.append(f"{tn} bei {a}")
    if not loop and a and b and a != b:
        out.append(f"{sp} von {a} nach {b}")
    if pk:
        out.append(f"{sp} zum {pk}" if not a else f"{sp} {a} – {pk}")
    if a and part in ("all", "places"):
        out.append(f"{sp} bei {a}")
    if f and f != a and a:
        out.append(f"{sp} {a} – {f}")
    if loop and a and part in ("all", "places"):
        out.append(f"Runde um {a}" if t["sport"] in ("hike", "jogging", "nordicwalking") else f"{sp}-Runde {a}")
    out = [x for b, ti in (guides or []) for x in ((ti, f"{ti} ({b})") if b else (ti,))] + out
    seen, res = set(), []
    for s in out:
        if s not in seen and s != t["name"]:
            seen.add(s); res.append(s)
    if not res and errs:
        raise RuntimeError(errs[0])
    return res[:5]


@router.get("/api/tours/{tour_id}/name-suggestions")
def api_name_suggestions(tour_id: str, part: str = "all"):
    t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    try:
        return {"suggestions": name_suggestions(t, routes.load_or_restore(tour_id) or [], part)}
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))


# ---------- Höhenkorrektur ----------
@router.post("/api/tours/{tour_id}/elev-fix")
def api_elev_fix(tour_id: str):
    from . import elev
    try:
        return elev.fix(tour_id)
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")
    except elev.GelaendeGesperrt as e:                 # 3.106.0: Gleitschirm: die gemessene Flughöhe gilt
        raise HTTPException(409, str(e))
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))


@router.post("/api/tours/{tour_id}/elev-zepp")
def api_elev_zepp(tour_id: str):
    """Höhe aus der barometrischen Uhr-Höhe (Zepp) übernehmen; Wiederherstellen läuft über elev-restore."""
    from . import elev
    try:
        return elev.zepp_fix(tour_id)
    except KeyError:
        raise HTTPException(404, "Tour nicht gefunden")
    except elev.ZeppFixError as e:
        raise HTTPException(422, str(e))
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))


@router.post("/api/tours/{tour_id}/elev-restore")
def api_elev_restore(tour_id: str):
    from . import elev
    return {"ok": elev.restore(tour_id)}


# ---------- Regionen der Touren (Land, Bundesland, Landkreis, Ort) ----------
def region_of(lat, lng):
    r = requests.get("https://nominatim.openstreetmap.org/reverse", headers=UA, timeout=10,
                     params={"format": "jsonv2", "lat": lat, "lon": lng, "zoom": 12, "accept-language": "de", "addressdetails": 1})
    if r.status_code != 200:
        raise RuntimeError(f"Ortssuche: HTTP {r.status_code}")
    a = r.json().get("address") or {}
    place = next((a[k] for k in ("village", "town", "city", "municipality", "suburb", "hamlet") if a.get(k)), None)
    return {"country": a.get("country"), "state": a.get("state") or a.get("region") or a.get("province"),
            "county": a.get("county") or a.get("state_district"), "place": place}


def geo_fill(dry=False, limit=None, fetch=None, step=None):
    """Tourstartpunkte einer Region zuordnen (1 Anfrage/s, nur für Touren ohne Eintrag)."""
    from . import jobs
    fetch = fetch or region_of
    todo = db.query("SELECT id,lat,lng FROM tours WHERE lat IS NOT NULL AND lng IS NOT NULL AND id NOT IN (SELECT id FROM tour_geo) ORDER BY start_ts DESC")
    if limit:
        todo = todo[:limit]
    jobs.log(f"Regionen: {len(todo)} Touren ohne Region")
    ok = 0
    for i, t in enumerate(todo, 1):
        if jobs.cancelled():                              # 3.87.0: „Lauf abbrechen“ der Datenpflege
            jobs.log("  Regionen: abgebrochen"); break
        jobs.progress(f"Regionen {i}/{len(todo)}")
        if step:
            step(i, len(todo))
        try:
            g = fetch(t["lat"], t["lng"])
        except Exception as e:  # noqa
            jobs.log(f"  Regionen: {e} – Abbruch, nächster Versuch später"); break
        db.execute("INSERT OR REPLACE INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,?)",
                   (t["id"], g.get("country"), g.get("state"), g.get("county"), g.get("place"), int(time.time())))
        ok += 1
        time.sleep(1.1)
    jobs.log(f"Regionen: {ok} zugeordnet")
    return ok


def backup_fehler_text(e, ort=""):
    """Grund einer fehlgeschlagenen Sicherung (3.82.3). Bei „Permission denied“ kommt ein erklärender Satz dazu; der Originalgrund bleibt sichtbar."""
    t = f"{ort}: {e}" if ort else str(e)
    if "permission denied" in t.lower() or isinstance(e, PermissionError):
        t += " – Der Dienst darf nicht in den Sicherungsordner schreiben. Besitzer des Ordners muss der Benutzer sein, unter dem die App läuft (Handbuch → Betrieb)."
    return t


def backup_fehler():
    """Gemerkter Sicherungsfehler des Benutzers (3.82.3, Selbstheilung): Ist irgendeine Sicherung (in irgendeinem Zielordner) neuer als der Zeitpunkt des Fehlers,
    gilt er als erledigt; er wird dann aufgeräumt und als leerer Text zurückgegeben."""
    err = (db.get("backup_err") or "").strip()
    if not err:
        return ""
    try:
        ts = int(db.get("backup_err_ts") or 0)
    except (TypeError, ValueError):
        ts = 0
    nb = newest_backup()
    if ts and nb is not None and nb.stat().st_mtime > ts:
        db.put("backup_err", ""); db.put("backup_err_ts", "")
        return ""
    return err


def newest_backup():
    fs = [p for d in config.backup_dirs(ctx.uid()) if d.exists() for p in d.glob("*.zip") if VOR_RESTORE not in p.name]      # 3.86.0: eine Sicherheitskopie vor dem Zurückspielen ersetzt keine regelmäßige Sicherung
    return max(fs, key=lambda p: p.stat().st_mtime) if fs else None


def backup_on_update():
    """Beim ersten Start einer neuen Programmversion sofort eine Sicherung anlegen (Rückweg bei Problemen)."""
    if db.get("last_version") == config.VERSION:
        return None
    nb = newest_backup()
    p = None
    if db.one("SELECT 1 x FROM tours LIMIT 1") and not (nb and time.time() - nb.stat().st_mtime < 600):
        p = auto_backup(max_age_s=0)
    db.put("last_version", config.VERSION)
    return p


def auto_backup(max_age_s=23 * 3600):
    """Sicherung selbst erstellen, falls die letzte älter ist (unabhängig vom Cron-Eintrag).
    Schlägt jede Zielstelle fehl, wird der Grund gemerkt (backup_err, backup_err_ts) und protokolliert; die alten Sicherungen bleiben unberührt."""
    nb = newest_backup()
    if nb and time.time() - nb.stat().st_mtime < max_age_s:
        return None
    err = None
    for d in config.backup_dirs(ctx.uid()):
        try:
            d.mkdir(parents=True, exist_ok=True)
            p = make_backup(str(d), keep=14)
            db.put("backup_err", "")
            db.put("backup_err_ts", "")
            return p
        except Exception as e:  # noqa
            err = backup_fehler_text(e, str(d))
    db.put("backup_err", err or "unbekannt")
    db.put("backup_err_ts", str(int(time.time())))
    log(f"Letzte Sicherung fehlgeschlagen: {err or 'unbekannt'}")
    return None


# ---------- Wanderführer: ausgelagert nach wanderfuehrer.py, hier nur noch die gewohnten Namen ----------
def __getattr__(name):
    """Ausgelagerte Funktionen bleiben unter ihrem gewohnten Namen erreichbar."""
    if name in ("_guide_parse", "guide_stats", "guide_matches", "_seg_dist", "_covered", "GUIDE_DIR"):
        from . import wanderfuehrer
        return getattr(wanderfuehrer, name)
    if name == "api_selftest":
        from . import selbsttest
        return selbsttest.api_selftest
    raise AttributeError(name)
