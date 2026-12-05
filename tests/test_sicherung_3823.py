"""3.82.3 – Sicherungsfehler: Knopf „Erneut sichern“ (Leiste, Verwaltung), Selbstheilung, Fehlertext, Versionsstellen."""
import os
import time
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_fotostreifen_351 import _tour, _client

ROOT = Path(__file__).resolve().parent.parent


def test_version_3823():
    from app import config
    assert config.VERSION.startswith("3.102.0 · Meine Touren")
    assert 'SL_APPV = "3.102.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v233"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.82.3.md").read_text(encoding="utf-8").startswith("# 3.82.3")
    assert "Version 3.82.3" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.82.3" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    h = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "chown" in h and "meine-touren.service.d" in h


def test_hinweis_mit_knopf_und_text():
    from app import db, extras
    _tour(n=1)
    db.put("backup_err", "x: Permission denied"); db.put("backup_err_ts", str(int(time.time())))
    for p in extras.newest_backup() and [extras.newest_backup()] or []:
        p.unlink()
    with _client() as c:
        w = [x for x in c.get("/api/health").json() if "Sicherung kann nicht" in x["text"]]
        assert len(w) == 1 and w[0]["action"] == "backup" and "Permission denied" in w[0]["text"]


def test_fehlertext_permission_denied():
    from app import extras
    t = extras.backup_fehler_text(PermissionError(13, "Permission denied"), "/var/backups/x")
    assert t.startswith("/var/backups/x: ") and "Permission denied" in t and "Besitzer des Ordners muss der Benutzer sein" in t
    assert "Besitzer" not in extras.backup_fehler_text(OSError("Platte voll"), "/a")


def test_selbstheilung_neuere_sicherung():
    from app import backup_check, config, ctx, db, extras
    _tour(n=1)
    d = config.backup_dirs(ctx.uid())[1]
    d.mkdir(parents=True, exist_ok=True)
    z = d / "meine-touren-2026-01-01.zip"
    z.write_bytes(b"PK")
    old = time.time() - 600
    os.utime(z, (old, old))
    db.put("backup_err", "alt"); db.put("backup_err_ts", str(int(time.time())))     # Fehler NEUER als die Sicherung: bleibt
    assert extras.backup_fehler() == "alt" and backup_check.status()["fehler"] == "alt"
    db.put("backup_err_ts", str(int(old) - 60))                                      # Sicherung neuer als der Fehler: erledigt, aufgeräumt
    assert extras.backup_fehler() == "" and backup_check.status()["fehler"] == ""
    assert not (db.get("backup_err") or "") and not (db.get("backup_err_ts") or "")
    with _client() as c:
        assert not [x for x in c.get("/api/health").json() if "Sicherung kann nicht" in x["text"]]


def test_mehrfachziel_nur_melden_wenn_keines_klappt(monkeypatch, tmp_path):
    from app import config, db, extras
    _tour(n=1)
    gut = tmp_path / "gut"
    monkeypatch.setattr(config, "backup_dirs", lambda uid=None: [tmp_path / "datei" / "nein", gut])
    (tmp_path / "datei").write_bytes(b"x")                                           # mkdir darunter scheitert
    assert extras.auto_backup(max_age_s=0) is not None
    assert extras.backup_fehler() == "" and (db.get("backup_err") or "") == ""
    for z in gut.glob("*.zip"):
        z.unlink()
    monkeypatch.setattr(config, "backup_dirs", lambda uid=None: [tmp_path / "datei" / "a", tmp_path / "datei" / "b"])
    assert extras.auto_backup(max_age_s=0) is None
    assert extras.backup_fehler() and "datei" in extras.backup_fehler()


def test_erneut_sichern_loescht_fehler(monkeypatch, tmp_path):
    from app import config, db
    _tour(n=1)
    monkeypatch.setattr(config, "backup_dirs", lambda uid=None: [tmp_path / "ok"])
    db.put("backup_err", "frueher kaputt"); db.put("backup_err_ts", str(int(time.time()) + 5))
    with _client() as c:
        assert c.post("/api/backup/now").json()["ok"] is True
        assert not [x for x in c.get("/api/health").json() if "Sicherung kann nicht" in x["text"]]
        assert c.get("/api/backup/status").json()["fehler"] == ""
