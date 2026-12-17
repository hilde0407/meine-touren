"""Update-Prüfung (GitHub) und Installation aus der Oberfläche.

Zwei Wege, je nach Installation:
* „service“ (Proxmox-Container / Server mit systemd): Die App läuft ohne Root-Rechte. Sie legt nur eine Anforderung
  (Versionsnummer) in <Datenordner>/update-request ab. Ein kleiner Systemdienst mit Root-Rechten (<name>-update.path)
  nimmt sie auf, lädt die Version selbst von GitHub, sichert die Daten und installiert (deploy/update.sh auto).
  Die App kann also keinen eigenen Programmcode einschleusen – sie nennt nur eine Versionsnummer.
* „local“ (Mac-Testversion, gestartet mit mac/Meine-Touren-lokal.command): Die App ersetzt ihre eigenen Programmdateien
  und lässt sich vom Startskript neu starten.
* „manual“: sonst bleibt der Hinweis mit dem Befehl für die Konsole.
"""
import hashlib
import hmac
import json
import logging
import os
import re
import shutil
import signal
import tarfile
import tempfile
import threading
import time
from pathlib import Path

import requests
from fastapi import APIRouter, HTTPException, Request

from . import auth, config, ctx, extras, health

_LOG = logging.getLogger("meine-touren")

router = APIRouter()
APP_ROOT = Path(__file__).resolve().parent.parent
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
KEEP = ("app", "mac", "windows", "deploy", "install", "ct", "requirements.txt", "README.md", "LICENSE")
MAX_DOWNLOAD = 150 * 1024 ** 2


def unit_path():
    return Path(f"/etc/systemd/system/{config.APP_NAME}-update.path")


def mode():
    if unit_path().exists() and os.access(config.DATA_DIR, os.W_OK):
        return "service"
    if os.environ.get("MT_SELF_UPDATE") == "1" and os.access(APP_ROOT, os.W_OK):
        return "local"
    return "manual"


def status_file():
    return config.DATA_DIR / "update-status"


def _vt(v):
    m = re.match(r"^\s*(\d+)\.(\d+)\.(\d+)", str(v or ""))
    return tuple(int(x) for x in m.groups()) if m else None


def status():
    """Zustand des letzten Updates. 3.120.1: eine Fehlermeldung zu einer Version, die inzwischen installiert ist (oder älter), verschwindet von selbst."""
    try:
        st = json.loads(status_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if isinstance(st, dict) and st.get("state") == "error":
        a, b = _vt(st.get("version")), _vt(config.VERSION)
        if a and b and a <= b:
            return {}
    return st if isinstance(st, dict) else {}


BUSY_STATES = ("requested", "running", "restart")
BUSY_SECONDS = 15 * 60


def busy():
    """3.120.1: läuft gerade ein Update (angefordert, läuft, Neustart; nicht älter als 15 Minuten)? Ein zweites Auslösen wird dann abgefangen."""
    st = status()
    return st.get("state") in BUSY_STATES and time.time() - int(st.get("ts") or 0) < BUSY_SECONDS


def _set_status(state, version, message=""):
    try:
        status_file().write_text(json.dumps({"state": state, "version": version, "message": message, "ts": int(time.time())}), encoding="utf-8")
    except OSError:
        pass


def info(force=False):
    if force:
        health._upd.update(ts=0, data=None)
    u = dict(health.update_check())
    m = mode()
    u.update(mode=m, can_install=bool(u.get("newer")) and m in ("service", "local"),
             command=("docker compose pull && docker compose up -d" if os.environ.get("MT_DOCKER") == "1" else f"{config.APP_NAME}-update github"), status=status(), enabled=(db_get("update_check") != "0"))
    return u


def db_get(k):
    from . import db
    return db.get(k)


_BACKUP_FAILS = []


def backup_failures():
    """Benutzer, deren Sicherung vor dem letzten Update-Anstoß nicht gelang (Liste von Texten)."""
    return list(_BACKUP_FAILS)


def backup_all():
    """Vor dem Update für jeden aktiven Benutzer eine frische Sicherung anlegen. Gibt die Zahl der gelungenen zurück;
    Fehlschläge werden nicht verschluckt, sondern protokolliert und über backup_failures() gemeldet."""
    n = 0
    _BACKUP_FAILS.clear()
    for u in auth.active_uids():
        with ctx.as_user(u):
            try:
                if extras.auto_backup(max_age_s=0):
                    n += 1
                else:
                    from . import db
                    _BACKUP_FAILS.append(f"{u or 'Hauptbenutzer'}: {db.get('backup_err') or 'unbekannter Fehler'}")
            except Exception as e:  # noqa
                _BACKUP_FAILS.append(f"{u or 'Hauptbenutzer'}: {e}")
    for f in _BACKUP_FAILS:
        _LOG.warning("Sicherung vor dem Update nicht möglich: %s", f)
    return n


def _safe_extract(tf, dest):
    base = Path(dest).resolve()
    for m in tf.getmembers():
        target = (base / m.name).resolve()
        if base not in target.parents and target != base:
            raise ValueError("Unsicherer Pfad im Archiv")
        if m.issym() or m.islnk() or m.isdev():
            raise ValueError("Unerlaubter Eintrag im Archiv")
    try:
        tf.extractall(dest, filter="data")
    except TypeError:                        # ältere Python-Fassungen ohne filter=; die Prüfung oben hat bereits alles Unsichere abgelehnt
        tf.extractall(dest)


def asset_names(version):
    """Dateinamen der Veröffentlichung v<version>: das Archiv und die Prüfsummen-Liste (vom Workflow „Veröffentlichen“ angehängt)."""
    return f"meine-touren-{version}.tar.gz", "SHA256SUMS"


def expected_sha256(sums_text, name):
    """SHA-256 (hex) der Datei name aus einer Liste im Format von sha256sum; None, wenn nicht aufgeführt oder ungültig."""
    for line in (sums_text or "").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            return parts[0].lower()
    return None


def install_local(version):
    """Programmdateien durch die Version aus GitHub ersetzen; Neustart übernimmt das Startskript.
    3.112.1 (MT-08): Das Archiv der Veröffentlichung wird nur entpackt, wenn seine SHA-256 mit der Liste SHA256SUMS derselben Veröffentlichung übereinstimmt.
    Fehlt die Liste, bricht das Update ab (Ausnahme nur mit MT_UPDATE_UNVERIFIED=1, dann mit dem Archiv des Tags wie früher)."""
    name, sums = asset_names(version)
    base = f"https://github.com/{health.REPO}/releases/download/v{version}/"
    url, sums_url = base + name, base + sums
    _set_status("running", version, "Lade Version von GitHub …")
    soll = None
    with requests.get(sums_url, stream=True, timeout=30) as r:
        if r.status_code == 200:
            soll = expected_sha256(b"".join(c for _, c in zip(range(2), r.iter_content(1 << 15))).decode("utf-8", "replace"), name)
        elif r.status_code != 404:
            raise RuntimeError(f"Prüfsummen nicht abrufbar (HTTP {r.status_code})")
    if soll is None:
        if os.environ.get("MT_UPDATE_UNVERIFIED") != "1":
            raise RuntimeError(f"Zu v{version} gibt es keine Prüfsumme (SHA256SUMS fehlt oder nennt {name} nicht) – Update aus Sicherheitsgründen abgebrochen")
        url = f"https://github.com/{health.REPO}/archive/refs/tags/v{version}.tar.gz"
    with tempfile.TemporaryDirectory() as td:
        arc = Path(td) / "x.tar.gz"
        h = hashlib.sha256()
        with requests.get(url, stream=True, timeout=60) as r:
            if r.status_code != 200:
                raise RuntimeError(f"Download fehlgeschlagen (HTTP {r.status_code})")
            size = 0
            with open(arc, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    size += len(chunk)
                    if size > MAX_DOWNLOAD:
                        raise RuntimeError("Download zu groß")
                    h.update(chunk)
                    f.write(chunk)
        if soll is not None and not hmac.compare_digest(h.hexdigest(), soll):
            raise RuntimeError("Prüfsumme des heruntergeladenen Archivs stimmt nicht – Update abgebrochen")
        src = Path(td) / "src"
        src.mkdir()
        with tarfile.open(arc) as tf:
            _safe_extract(tf, src)
        roots = [p for p in src.iterdir() if p.is_dir()]
        root = roots[0] if len(roots) == 1 else src
        cfg = root / "app" / "config.py"
        if not (root / "app" / "main.py").exists() or not cfg.exists():
            raise RuntimeError("Das Archiv enthält keine Meine-Touren-Version")
        m = re.search(r'VERSION = "([^"]*)"', cfg.read_text(encoding="utf-8"))
        if not m or m.group(1).split(" ")[0] != version:
            raise RuntimeError("Die Versionsnummer im Archiv passt nicht zur angeforderten Version")
        old = APP_ROOT / ".vorher" / config.VERSION.split(" ")[0]
        shutil.rmtree(old, ignore_errors=True)
        old.mkdir(parents=True)
        for name in KEEP:
            cur, new = APP_ROOT / name, root / name
            if not new.exists():
                continue
            if cur.exists():
                shutil.move(str(cur), str(old / name))
            if new.is_dir():
                shutil.copytree(new, cur, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(new, cur)
    _set_status("restart", version, "Neustart …")


def restart_soon():
    (config.DATA_DIR / ".neustart").write_text("1")
    threading.Timer(1.5, lambda: os.kill(os.getpid(), signal.SIGTERM)).start()


@router.get("/api/update-check")
def api_update(force: bool = False, request: Request = None):
    """Nie ein Serverfehler (3.81.1): bei jeder Ausnahme {ok:false, error, current}, damit die Karte „Updates“ den Grund zeigen und erneut prüfen kann."""
    try:
        return info(force)
    except Exception as e:  # noqa
        _LOG.warning("Update-Prüfung fehlgeschlagen: %s", e)
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:90]}", "current": config.VERSION.split(" ")[0], "latest": None, "newer": False,
                "can_install": False, "url": f"https://github.com/{health.REPO}/releases/latest", "notes": "", "published": "", "checked": int(time.time()),
                "mode": "manual", "command": f"{config.APP_NAME}-update github", "status": {}, "enabled": True}


@router.get("/api/update/status")
def api_update_status():
    return {"status": status(), "version": config.VERSION}


@router.post("/api/update/install")
def api_update_install(body: dict, request: Request):
    u = getattr(request.state, "user", None)
    if auth.users_exist() and (not u or u["role"] != "admin"):
        raise HTTPException(403, "Nur für Administratoren")
    ver = str(body.get("version") or "").lstrip("v")
    if not VERSION_RE.match(ver):
        raise HTTPException(400, "Ungültige Versionsnummer")
    if busy():
        raise HTTPException(409, "Ein Update läuft bereits – bitte warten.")
    cur = info(force=True)
    if not cur.get("newer") or cur.get("latest") != ver:
        raise HTTPException(409, "Diese Version ist nicht die neueste auf GitHub – bitte die Seite neu laden.")
    m = cur["mode"]
    if m == "manual":
        raise HTTPException(400, f"Automatische Installation ist hier nicht eingerichtet. Zum Aktualisieren ausführen: {cur['command']}")
    n = backup_all()
    if m == "service":
        _set_status("requested", ver, "Update angefordert …")
        (config.DATA_DIR / "update-request").write_text(ver, encoding="utf-8")
        return {"ok": True, "mode": m, "backups": n, "backup_fehler": backup_failures()}
    try:
        install_local(ver)
    except Exception as e:  # noqa
        _set_status("error", ver, str(e)[:300])
        raise HTTPException(502, f"Update nicht möglich: {e}")
    restart_soon()
    return {"ok": True, "mode": m, "backups": n, "backup_fehler": backup_failures()}
