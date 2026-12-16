"""Zustand der Installation, doppelte Tournamen, Hinweis auf neue Version."""
import json
import shutil
import time
from datetime import datetime

import requests
from fastapi import APIRouter

from . import config, ctx, db, extras, routes

router = APIRouter()
_upd = {"ts": 0, "data": None}
REPO = "hilde0407/meine-touren"


def _ver(s):
    out = []
    for x in str(s).split(" ")[0].lstrip("v").split("."):
        try:
            out.append(int(x))
        except ValueError:
            out.append(0)
    return out


def duplicate_names():
    """Touren, die am selben Tag oder in derselben Woche exakt gleich heißen (z. B. zwei Mal „Tag 6“)."""
    rows = db.query("SELECT id,name,start_ts,source FROM tours WHERE name IS NOT NULL AND name!='' AND start_ts IS NOT NULL ORDER BY start_ts")
    by = {}
    for r in rows:
        by.setdefault(r["name"].strip().lower(), []).append(r)
    out = []
    for k, rs in by.items():
        grp = [r for r in rs if any(abs(r["start_ts"] - o["start_ts"]) < 7 * 86400 and r["id"] != o["id"] for o in rs)]
        if grp:
            out.append({"name": grp[0]["name"], "tours": [{"id": r["id"], "date": datetime.fromtimestamp(r["start_ts"]).strftime("%d.%m.%Y"), "source": r["source"]} for r in grp]})
    return out


def health():
    checks = []

    def add(name, ok, detail, hint=""):
        checks.append({"name": name, "ok": ok, "detail": detail, "hint": hint})

    em = db.get("komoot_email") and db.get("komoot_password")
    add("Komoot-Zugang", bool(em), "gespeichert" if em else "fehlt", "" if em else "Verwaltung → Touren holen → Komoot: E-Mail und Passwort eintragen")
    nb = extras.newest_backup()
    age = (time.time() - nb.stat().st_mtime) / 3600 if nb else None
    add("Letzte Sicherung", age is not None and age < config.BACKUP_WARN_S / 3600, f"vor {age:.0f} h" if age is not None else "noch keines",
        "" if age is not None and age < config.BACKUP_WARN_S / 3600 else "Verwaltung → Sicherung & Zugang → Sicherung: jetzt sichern")
    p = config.DB_PATH
    size = p.stat().st_size / 1e6 if p.exists() else 0
    add("Datenbank", True, f"{size:.0f} MB")
    try:
        du = shutil.disk_usage(config.DATA_DIR if config.DATA_DIR.exists() else config.DATA_DIR.parent)
        free = du.free / 1e9
        add("Freier Speicher", free > 2, f"{free:.1f}".replace(".", ",") + " GB frei", "" if free > 2 else "Weniger als 2 GB frei – Platz schaffen")
    except OSError:
        pass
    try:
        from . import speicher
        sm = speicher.status()
        if sm["rss_mb"] is not None:
            lim = sm["limit_mb"]
            gb = f"{lim / 1024:.1f}".replace(".", ",") + " GB"
            txt = f"{sm['rss_mb']:.0f} MB" + (f" ({sm['anteil'] * 100:.0f} % von {gb})" if lim else "")
            add("Arbeitsspeicher der App", not sm["warn"], txt,
                "" if not sm["warn"] else "Mehr als 75 % des Speichers belegt – „Statistiken vorrechnen“ ausschalten oder dem Server mehr Arbeitsspeicher geben (mehr Swap hilft nicht)")
    except Exception:  # noqa
        pass
    n = db.one("SELECT COUNT(*) n FROM tours")["n"]
    from . import tracks
    no_route = sum(1 for t in db.query("SELECT id FROM tours") if not routes.path_full(t["id"]).exists() and not tracks.gpx_file(t["id"]).exists())     # 3.105.3: mit Original-GPX fehlt nichts
    add("Touren ohne gespeicherte Strecke", no_route == 0, f"{no_route} von {n}", "" if no_route == 0 else "Verwaltung → Touren holen → Komoot „Fehlende Strecken holen“")
    # „Fotos ohne Tour“ steht seit 3.87.0 in der Datenpflege (darunter); hier war es nur eine Anzeige ohne Bewertung
    err = extras.backup_fehler()
    if err:
        add("Sicherungsfehler", False, err[:120], "Sicherungsordner prüfen")
    return {"checks": checks, "ok": all(c["ok"] for c in checks), "duplicates": [], "version": config.VERSION, "vorrechnen": db.get("vorrechnen") != "0"}


def update_check():
    """Neueste Version laut GitHub (Zwischenspeicher: 6 Stunden, bei Fehlern 30 Minuten)."""
    if _upd["data"] is not None and time.time() - _upd["ts"] < _upd.get("ttl", 6 * 3600):
        return _upd["data"]
    res = {"current": config.VERSION.split(" ")[0], "latest": None, "url": f"https://github.com/{REPO}/releases/latest", "newer": False,
           "notes": "", "published": "", "checked": int(time.time()), "ok": False}
    ttl = 30 * 60
    try:
        r = requests.get(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=8, headers={"Accept": "application/vnd.github+json"})
        if r.status_code == 200:
            j = r.json()
            res["latest"] = j.get("tag_name", "").lstrip("v")
            res["url"] = j.get("html_url") or res["url"]
            res["notes"] = (j.get("body") or "")[:1500]
            res["published"] = (j.get("published_at") or "")[:10]
            res["newer"] = _ver(res["latest"]) > _ver(res["current"])
            res["ok"] = True
            ttl = 6 * 3600
        else:
            res["error"] = f"GitHub antwortet mit Status {r.status_code}" + (" (Anfragelimit erreicht)" if r.status_code in (403, 429) else "")
    except Exception as e:  # noqa
        res["error"] = f"{type(e).__name__}: {str(e)[:90]}"          # z. B. keine Verbindung / DNS / Zeitüberschreitung
    _upd.update(ts=time.time(), data=res, ttl=ttl)
    return res


@router.get("/api/zustand")
def api_health():
    return health()
