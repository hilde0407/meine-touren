"""Papierkorb für Touren („Zuletzt gelöscht“, 3.120.0).

Eine gelöschte Tour wird nicht mehr endgültig weggeräumt, sondern samt allem, was an ihr hängt, in den Tabellen `papierkorb` und `papierkorb_datei`
abgelegt (beides Teil der Datenbank, also in Sicherung, Zurückspielen, Export und Umzugspaket enthalten). „Wiederherstellen“ bringt den vorherigen Zustand
mit derselben Tour-Kennung zurück (das Tourentagebuch verknüpft über die Kennung). Nach 30 Tagen wird endgültig gelöscht (Wartungslauf, `aufraeumen`).

Was abgelegt wird
  * die Zeile der Tour und die Zeilen aller Tabellen, die bisher beim Löschen entfernt wurden (Schlagwörter, Notiz, Bewertung, Sicherheit, Gebiet, höchster Punkt,
    Höhenkorrektur, Wetter, eigene Sportart, Namen, Pisten, Ausrüstung, Wegpunkte, Videos, Portale, Quelle/Gerät/Zepp-Kennung/App, Gerätequalität, Datenpflege-Stand);
  * die Dateien: Original-GPX, Puls-/Messwert-/Uhr-Zusatzdateien und die Anzeige-Strecke (als Blob in `papierkorb_datei`, nicht als Datei im Datenordner).
Was nicht angefasst wird: Fotodateien und Vorschaubilder (bisher auch nie gelöscht), manuell zugeordnete Fotos (behalten ihre Kennung), Reisen und Ordner (verweisen
über die Kennung), Verlaufstabellen (Sammel-Läufe, Umbenennungsprotokoll), `ext_imports` (Garmin/Suunto/Datei: schon geprüft, wird nicht erneut geholt) und die
Zepp-Liste `workouts`. Automatisch zugeordnete Fotos werden beim Löschen und Wiederherstellen wie bisher neu zugeordnet (photos.assign_all).

Komoot-Touren: Beim Ablegen wird, wie bisher beim Löschen, ein Merker in `tour_hidden` (deleted=1) gesetzt, damit der Komoot-Abgleich sie nicht neu anlegt; beim
Wiederherstellen wird er entfernt, beim endgültigen Löschen bleibt er. Wer eine Tour „auch bei Komoot“ löscht, legt nichts ab (dort lässt sie sich nicht zurückholen).
"""
import base64
import json
import math
import time

from fastapi import APIRouter, HTTPException

from . import config, db, routes, tracks

router = APIRouter()

TAGE = 30
# Tabellen mit der Kennung in Spalte „id“ bzw. „tour_id“: genau die, die das Löschen bisher entfernt hat, dazu Zuordnungen, die in Zählungen eingehen würden
ID_TABELLEN = ("tour_tags", "tour_notes", "tour_geo", "tour_peak", "tour_names", "elev_fix", "weather", "tour_sport", "tour_rating", "tour_safety", "tour_pisten")
TID_TABELLEN = ("tour_gear", "quality_ack", "tour_uploads", "tour_wps", "tour_videos", "tour_source", "tour_device", "tour_zsrc", "tour_app", "device_quality",
                "datenpflege_scan", "datenpflege_hoehe", "datenpflege_still")


def ddl(conn):
    """Tabellen anlegen (db.migrate ruft das für jede geöffnete Datenbank auf; ältere Sicherungen bekommen sie beim Öffnen)."""
    conn.execute("CREATE TABLE IF NOT EXISTS papierkorb (id TEXT PRIMARY KEY, ts INTEGER, name TEXT, sport TEXT, start_ts INTEGER, dist_m REAL, up_m REAL, source TEXT, js TEXT, daten TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS papierkorb_datei (tid TEXT, art TEXT, data BLOB, PRIMARY KEY(tid, art))")


def _enc(o):
    if isinstance(o, (bytes, bytearray)):
        return {"__b64": base64.b64encode(bytes(o)).decode()}
    raise TypeError(str(type(o)))


def _dec(o):
    if isinstance(o, dict) and "__b64" in o:
        return base64.b64decode(o["__b64"])
    return o


def _tabellen(c):
    return {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}


def _spalten(c, tb):
    return [r[1] for r in c.execute(f"PRAGMA table_info({tb})").fetchall()]


def _dateien(tid):
    """art -> Pfad der Dateien dieser Tour (Original, Zusatzdateien, Anzeige-Strecke)."""
    from . import metrics, uhrtraining
    return {"gpx": tracks.gpx_file(tid), "hr": tracks.hr_sidecar(tid), "met": metrics.sidecar(tid), "uhr": uhrtraining.sidecar(tid),
            "route": routes.path_full(tid), "route_s": routes.path_small(tid)}


def im_papierkorb(tid):
    return bool(db.one("SELECT 1 x FROM papierkorb WHERE id=?", (str(tid),)))


def kandidaten():
    """Touren im Papierkorb in der Form der Doppelten-Prüfung (id, start_ts, dist_m, dur_s, source) – Importe legen sie nicht neu an."""
    out = []
    for r in db.query("SELECT id, js FROM papierkorb"):
        try:
            t = json.loads(r["js"])
        except ValueError:
            continue
        out.append({"id": r["id"], "start_ts": t.get("start_ts"), "dist_m": t.get("dist_m"), "dur_s": t.get("dur_s"), "source": t.get("source"), "papierkorb": True})
    return out


def _blobs(pfade):
    blobs = {}
    for art, p in pfade.items():
        try:
            if p.exists():
                blobs[art] = p.read_bytes()
        except OSError:
            pass
    return blobs


def ablegen_in(c, tid, blobs, ohne_komoot_zeile=False):
    """Der Datenbankteil von `ablegen` auf einem offenen Cursor (3.123.0: damit „Zusammenführen“ Übernahme und Ablegen in EINER Transaktion erledigt). -> Zeile der Tour. 404 wenn es sie nicht gibt."""
    row = c.execute("SELECT * FROM tours WHERE id=?", (tid,)).fetchone()
    if not row:
        raise HTTPException(404, "Tour nicht gefunden")
    t = dict(row)
    tabs = _tabellen(c)
    daten = {}
    for tb in ID_TABELLEN + TID_TABELLEN:
        if tb not in tabs:
            continue
        col = "tour_id" if tb in TID_TABELLEN else "id"
        rows = [dict(r) for r in c.execute(f"SELECT * FROM {tb} WHERE {col}=?", (tid,)).fetchall()]
        if tb == "tour_uploads" and ohne_komoot_zeile:
            rows = [r for r in rows if r.get("portal") != "komoot"]
        if rows:
            daten[tb] = rows
    c.execute("INSERT OR REPLACE INTO papierkorb(id,ts,name,sport,start_ts,dist_m,up_m,source,js,daten) VALUES(?,?,?,?,?,?,?,?,?,?)",
              (tid, int(time.time()), t.get("name"), t.get("sport"), t.get("start_ts"), t.get("dist_m"), t.get("up_m"), t.get("source") or "komoot",
               json.dumps(t, default=_enc), json.dumps(daten, default=_enc)))
    c.execute("DELETE FROM papierkorb_datei WHERE tid=?", (tid,))
    for art, data in blobs.items():
        c.execute("INSERT INTO papierkorb_datei(tid,art,data) VALUES(?,?,?)", (tid, art, data))
    if (t.get("source") or "komoot") != "local":          # Komoot-Tour: beim nächsten Abgleich nicht wieder anlegen (wie bisher)
        c.execute("INSERT OR REPLACE INTO tour_hidden(id,js,ts) VALUES(?,?,?)", (tid, json.dumps({**t, "deleted": 1}), int(time.time())))
    c.execute("DELETE FROM tours WHERE id=?", (tid,))
    for tb in ID_TABELLEN + TID_TABELLEN:
        if tb in tabs:
            c.execute(f"DELETE FROM {tb} WHERE {'tour_id' if tb in TID_TABELLEN else 'id'}=?", (tid,))
    c.execute("UPDATE photos SET tour_id=NULL WHERE tour_id=? AND COALESCE(manual,0)=0", (tid,))
    return t


def ablegen_danach(pfade):
    """Nach dem Schreiben der Datenbank: Dateien der abgelegten Tour entfernen (fehlende stören nicht), Zwischenspeicher leeren, Fotos neu zuordnen."""
    for p in pfade.values():
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        from . import uhrtraining
        uhrtraining.reset_cache()
    except Exception:  # noqa
        pass
    from . import photos
    photos.assign_all()


def ablegen(tid, ohne_komoot_zeile=False):
    """Tour in den Papierkorb legen: Zeilen und Dateien sichern, dann aus allen Tabellen und Ordnern entfernen. Ausnahme HTTPException 404."""
    tid = str(tid)
    pfade = _dateien(tid)
    blobs = _blobs(pfade)
    with db.cur() as c:
        t = ablegen_in(c, tid, blobs, ohne_komoot_zeile)
    ablegen_danach(pfade)
    return {"id": tid, "name": t.get("name")}


def ablegen_viele(ids, ohne_komoot_zeile=False):
    out, fehler = [], []
    for i in dict.fromkeys(str(x) for x in ids):
        try:
            out.append(ablegen(i, ohne_komoot_zeile))
        except HTTPException as e:
            fehler.append({"id": i, "fehler": e.detail})
    return {"ok": True, "ids": [o["id"] for o in out], "n": len(out), "fehler": fehler}


def wiederherstellen(tid):
    """Tour mit allen Zeilen und Dateien zurückholen (dieselbe Kennung). 404 wenn nicht im Papierkorb, 409 wenn es die Kennung schon gibt."""
    tid = str(tid)
    pk = db.one("SELECT * FROM papierkorb WHERE id=?", (tid,))
    if not pk:
        raise HTTPException(404, "Nicht im Papierkorb")
    if db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)):
        raise HTTPException(409, "Es gibt schon eine Tour mit dieser Kennung")
    t = json.loads(pk["js"], object_hook=_dec)
    daten = json.loads(pk["daten"] or "{}", object_hook=_dec)
    dateien = {r["art"]: r["data"] for r in db.query("SELECT art,data FROM papierkorb_datei WHERE tid=?", (tid,))}
    pfade = _dateien(tid)
    neu = []                                                  # Dateien, die es vorher nicht gab (bei einem Fehler wieder entfernen)
    try:
        for art, data in dateien.items():
            p = pfade.get(art)
            if p is None:
                continue
            if not p.exists():
                neu.append(p)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data if isinstance(data, (bytes, bytearray)) else bytes(data))
        with db.cur() as c:
            tabs = _tabellen(c)

            def ein(tb, r):
                cols = [k for k in r if k in _spalten(c, tb)]
                c.execute(f"INSERT OR REPLACE INTO {tb}({','.join(cols)}) VALUES({','.join('?' * len(cols))})", tuple(r[k] for k in cols))
            ein("tours", t)
            for tb, rows in daten.items():
                if tb in tabs:
                    for r in rows:
                        ein(tb, r)
            h = c.execute("SELECT js FROM tour_hidden WHERE id=?", (tid,)).fetchone()
            if h:
                try:
                    if json.loads(h[0]).get("deleted"):       # nur den Merker „gelöscht“, nie ein von Hand Ausgeblendetes
                        c.execute("DELETE FROM tour_hidden WHERE id=?", (tid,))
                except ValueError:
                    pass
            c.execute("DELETE FROM papierkorb WHERE id=?", (tid,))
            c.execute("DELETE FROM papierkorb_datei WHERE tid=?", (tid,))
    except Exception:
        for p in neu:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    try:
        from . import uhrtraining
        uhrtraining.reset_cache()
    except Exception:  # noqa
        pass
    from . import photos
    photos.assign_all()
    return {"id": tid, "name": t.get("name")}


def wiederherstellen_viele(ids):
    out, fehler = [], []
    for i in dict.fromkeys(str(x) for x in ids):
        try:
            out.append(wiederherstellen(i)["id"])
        except HTTPException as e:
            fehler.append({"id": i, "fehler": e.detail})
    return {"ok": True, "ids": out, "n": len(out), "fehler": fehler}


def endgueltig(tid):
    """Eine Tour des Papierkorbs endgültig löschen (Zeilen und Dateien im Papierkorb). Der Komoot-Merker bleibt, damit die Tour nicht zurückkommt."""
    tid = str(tid)
    if not db.one("SELECT 1 x FROM papierkorb WHERE id=?", (tid,)):
        raise HTTPException(404, "Nicht im Papierkorb")
    with db.cur() as c:
        c.execute("DELETE FROM papierkorb WHERE id=?", (tid,))
        c.execute("DELETE FROM papierkorb_datei WHERE tid=?", (tid,))
    return {"id": tid}


def verdraengen(tid):
    """Eine neu angelegte Tour trägt die Kennung einer Tour im Papierkorb (z. B. Zepp-Training bewusst neu geholt): der alte Eintrag entfällt, ohne die Daten der neuen Tour anzufassen."""
    tid = str(tid)
    if db.one("SELECT 1 x FROM papierkorb WHERE id=?", (tid,)):
        with db.cur() as c:
            c.execute("DELETE FROM papierkorb WHERE id=?", (tid,))
            c.execute("DELETE FROM papierkorb_datei WHERE tid=?", (tid,))
        return True
    return False


def leeren():
    ids = [r["id"] for r in db.query("SELECT id FROM papierkorb")]
    with db.cur() as c:
        c.execute("DELETE FROM papierkorb")
        c.execute("DELETE FROM papierkorb_datei")
    return {"n": len(ids), "ids": ids}


def aufraeumen(jetzt=None):
    """Alles, was länger als 30 Tage im Papierkorb liegt, endgültig löschen (Wartungslauf, auch beim Öffnen der Liste). -> Anzahl."""
    grenze = int(jetzt or time.time()) - TAGE * 86400
    alt = [r["id"] for r in db.query("SELECT id FROM papierkorb WHERE ts<?", (grenze,))]
    if alt:
        with db.cur() as c:
            for i in alt:
                c.execute("DELETE FROM papierkorb WHERE id=?", (i,))
                c.execute("DELETE FROM papierkorb_datei WHERE tid=?", (i,))
    return len(alt)


def liste(jetzt=None):
    jetzt = int(jetzt or time.time())
    aufraeumen(jetzt)
    out = []
    for r in db.query("SELECT id,ts,name,sport,start_ts,dist_m,up_m,source FROM papierkorb ORDER BY ts DESC, id"):
        rest = math.ceil((r["ts"] + TAGE * 86400 - jetzt) / 86400)
        out.append({"id": r["id"], "name": r["name"] or r["id"], "sport": r["sport"], "start_ts": r["start_ts"], "km": round((r["dist_m"] or 0) / 1000, 1),
                    "up_m": r["up_m"], "geloescht": r["ts"], "rest_tage": max(0, rest), "lokal": r["source"] == "local"})
    return {"tage": TAGE, "touren": out, "n": len(out)}


def ids():
    return {r["id"] for r in db.query("SELECT id FROM papierkorb")}


@router.get("/api/papierkorb")
def api_liste():
    return liste()


@router.post("/api/papierkorb/ablegen")
def api_ablegen(body: dict):
    """Mehrere Touren auf einmal in den Papierkorb (nur hier, nie bei Komoot)."""
    lst = body.get("ids") or []
    if not isinstance(lst, list) or not lst or len(lst) > 500:
        raise HTTPException(400, "Keine Touren gewählt")
    return ablegen_viele(lst)


@router.post("/api/papierkorb/wiederherstellen")
def api_wiederherstellen_viele(body: dict):
    lst = body.get("ids") or []
    if not isinstance(lst, list) or not lst or len(lst) > 500:
        raise HTTPException(400, "Keine Touren gewählt")
    return wiederherstellen_viele(lst)


@router.post("/api/papierkorb/{tid}/wiederherstellen")
def api_wiederherstellen(tid: str):
    return {"ok": True, **wiederherstellen(tid)}


@router.post("/api/papierkorb/{tid}/loeschen")
def api_loeschen(tid: str):
    return {"ok": True, **endgueltig(tid)}


@router.post("/api/papierkorb/leeren")
def api_leeren():
    return {"ok": True, **leeren()}
