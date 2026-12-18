"""Doppelte Touren zusammenführen („Behalten und Übernehmen“, 3.123.0).

Dieselbe Wanderung zweimal aufgezeichnet (z. B. Handy und Uhr): Man wählt die Tour, die BLEIBT (`keep`). Die andere (`von`) wird mit ihren Inhalten
zusammengeführt und danach in den Papierkorb „Zuletzt gelöscht“ gelegt (30 Tage, wiederherstellbar). Alles in EINER Transaktion: bei einem Fehler bleibt alles, wie es war.

Übernommen wird nur, was auf der bleibenden Tour fehlt oder sich ergänzen lässt – nie wird Vorhandenes still überschrieben:
  * Notiz: hat nur die abgelegte eine, wird sie übernommen; haben beide eine, wird sie mit Trennzeile angehängt (steht sie schon vollständig drin, geschieht nichts);
  * Fotos: fest (manuell) zugeordnete Fotos werden umgehängt und bleiben fest zugeordnet (samt Kommentaren und Tagebuch-Herkunft, die an den Fotos hängen);
    automatisch zugeordnete Fotos ordnen sich nach der Zeit selbst neu (wie überall), die Wahl „beim Import gewählte Tour“ zeigt danach auf die bleibende Tour;
  * Videos (Tourentagebuch) und Wegpunkte mit Notiz werden umgehängt;
  * Schlagwörter (= Alben) werden vereinigt; Bewertung, Sicherheitsangaben und Ausrüstung nur, wenn die bleibende Tour dazu nichts hat;
  * Planungen (und damit die Verknüpfung zur Buchtour des Wanderführers), Freigabe-Links und selbst erstellte Reisen zeigen danach auf die bleibende Tour.
Bewusst NICHT übernommen: Name, Sportart, Gerät/Quelle, Wetter, Gebiet, höchster Punkt, Höhenkorrektur, Pisten, Komoot-/Portal-Hochladungen und Datenpflege-Stände
(das sind Eigenschaften der Aufzeichnung selbst; die abgelegte Tour behält sie im Papierkorb). Die Kennung der abgelegten Tour bleibt dem Tourentagebuch unbekannt, sobald sie
dort nicht mehr vorkommt – wer dort mit der Handy-Tour verbunden ist, behält besser diese.
Wird die abgelegte Tour wiederhergestellt, bleibt das Übernommene auf der bleibenden Tour (umgehängte Fotos, Videos, Wegpunkte gehören dann nur dieser).
"""
import json
import time

from fastapi import APIRouter, HTTPException

from . import db, papierkorb
from .tagebuch_abgleich import NOTIZ_MAX

router = APIRouter()


def _tour(c, tid):
    r = c.execute("SELECT id,name,source FROM tours WHERE id=?", (str(tid),)).fetchone()
    if not r:
        raise HTTPException(404, "Tour nicht gefunden")
    return dict(r)


def _n(c, sql, a=()):
    return c.execute(sql, a).fetchone()[0] or 0


def _notiz(c, keep, von, name):
    """-> (Zustand, neuer Text oder None). Zustand: keine | uebernommen | angehaengt | enthalten."""
    k = c.execute("SELECT note FROM tour_notes WHERE id=?", (keep,)).fetchone()
    s = c.execute("SELECT note FROM tour_notes WHERE id=?", (von,)).fetchone()
    kt, st = ((k[0] if k else "") or "").strip(), ((s[0] if s else "") or "").strip()
    if not st:
        return "keine", None
    if not kt:
        return "uebernommen", st
    if st == kt or st in kt:
        return "enthalten", None
    return "angehaengt", f"{kt}\n\n——— Zusammengeführt aus „{name}“ ———\n{st}"


def _lage(c, keep, von):
    kt, st = _tour(c, keep), _tour(c, von)
    z, text = _notiz(c, keep, von, st["name"] or von)
    fest = [r[0] for r in c.execute("SELECT id FROM photos WHERE tour_id=? AND COALESCE(manual,0)=1 ORDER BY id", (von,))]
    q = ",".join("?" * len(fest))
    komm = _n(c, f"SELECT COUNT(*) FROM photo_comments WHERE photo_id IN ({q})", fest) if fest else 0
    tags = [r[0] for r in c.execute("SELECT tag FROM tour_tags WHERE id=? AND tag NOT IN (SELECT tag FROM tour_tags WHERE id=?) ORDER BY tag", (von, keep))]
    gear = _n(c, "SELECT COUNT(*) FROM tour_gear WHERE tour_id=?", (von,)) if not _n(c, "SELECT COUNT(*) FROM tour_gear WHERE tour_id=?", (keep,)) else 0
    reisen = []
    for i, js in c.execute("SELECT id,tours FROM trip_custom").fetchall():
        try:
            if von in (json.loads(js or "[]") or []):
                reisen.append(i)
        except ValueError:
            pass
    tagebuch = bool(fest and _n(c, f"SELECT COUNT(*) FROM photo_src WHERE photo_id IN ({q})", fest)) or bool(_n(c, "SELECT COUNT(*) FROM tour_videos WHERE tour_id=?", (von,))) \
        or bool(_n(c, "SELECT COUNT(*) FROM tour_app WHERE tour_id=?", (von,)))
    return {
        "keep": {"id": kt["id"], "name": kt["name"]}, "von": {"id": st["id"], "name": st["name"]},
        "notiz": z, "text": text, "fotos_ids": fest, "fotos": len(fest), "fotos_auto": _n(c, "SELECT COUNT(*) FROM photos WHERE tour_id=? AND COALESCE(manual,0)=0", (von,)),
        "kommentare": komm, "videos": _n(c, "SELECT COUNT(*) FROM tour_videos WHERE tour_id=?", (von,)),
        "wegpunkte": _n(c, "SELECT COUNT(*) FROM tour_wps WHERE tour_id=?", (von,)),
        "tags": tags,
        "bewertung": bool(_n(c, "SELECT COUNT(*) FROM tour_rating WHERE id=?", (von,))) and not _n(c, "SELECT COUNT(*) FROM tour_rating WHERE id=?", (keep,)),
        "sicherheit": bool(_n(c, "SELECT COUNT(*) FROM tour_safety WHERE id=?", (von,))) and not _n(c, "SELECT COUNT(*) FROM tour_safety WHERE id=?", (keep,)),
        "ausruestung": gear,
        "planungen": _n(c, "SELECT COUNT(*) FROM plans WHERE tour_id=?", (von,)),
        "freigaben": _n(c, "SELECT COUNT(*) FROM shares WHERE tour_id=?", (von,)),
        "reisen": len(reisen), "reisen_ids": reisen,
        "tagebuch": tagebuch,
    }


def _zahlen(l):
    """Antwort ohne die internen Listen."""
    return {k: v for k, v in l.items() if k not in ("fotos_ids", "reisen_ids", "text")} | {"tags": len(l["tags"])} | {"tag_namen": l["tags"][:20]}


def _reisen_umhaengen(c, keep, von, ids):
    for i in ids:
        r = c.execute("SELECT tours FROM trip_custom WHERE id=?", (i,)).fetchone()
        lst = json.loads(r[0] or "[]")
        neu = []
        for x in lst:
            x = keep if x == von else x
            if x not in neu:
                neu.append(x)
        c.execute("UPDATE trip_custom SET tours=? WHERE id=?", (json.dumps(neu), i))


def _anwenden(c, keep, von, l):
    if l["notiz"] in ("uebernommen", "angehaengt"):
        old = c.execute("SELECT ts FROM tour_notes WHERE id=?", (keep,)).fetchone()
        ts = int(time.time() * 1000)
        if old and old[0] and ts <= old[0]:
            ts = old[0] + 1                                   # Stempel ändert sich mit jeder Änderung (Abgleich mit dem Tagebuch)
        c.execute("INSERT OR REPLACE INTO tour_notes(id,note,ts) VALUES(?,?,?)", (keep, l["text"], ts))
    if l["fotos_ids"]:
        q = ",".join("?" * len(l["fotos_ids"]))
        c.execute(f"UPDATE photos SET tour_id=? WHERE id IN ({q})", (keep, *l["fotos_ids"]))      # manual bleibt 1
    c.execute("UPDATE photo_pref SET tour_id=? WHERE tour_id=?", (keep, von))
    c.execute("UPDATE tour_videos SET tour_id=? WHERE tour_id=?", (keep, von))
    c.execute("UPDATE tour_wps SET tour_id=? WHERE tour_id=?", (keep, von))
    c.execute("INSERT OR IGNORE INTO tour_tags(id,tag) SELECT ?,tag FROM tour_tags WHERE id=?", (keep, von))
    if l["bewertung"]:
        c.execute("INSERT INTO tour_rating(id,stars) SELECT ?,stars FROM tour_rating WHERE id=?", (keep, von))
    if l["sicherheit"]:
        c.execute("INSERT INTO tour_safety(id,level,grp,gear,note) SELECT ?,level,grp,gear,note FROM tour_safety WHERE id=?", (keep, von))
    if l["ausruestung"]:
        c.execute("INSERT OR IGNORE INTO tour_gear(tour_id,gear_id) SELECT ?,gear_id FROM tour_gear WHERE tour_id=?", (keep, von))
    c.execute("UPDATE plans SET tour_id=? WHERE tour_id=?", (keep, von))
    c.execute("UPDATE shares SET tour_id=? WHERE tour_id=?", (keep, von))
    _reisen_umhaengen(c, keep, von, l["reisen_ids"])


def _pruefen(keep, von):
    keep, von = str(keep or ""), str(von or "")
    if not keep or not von or keep == von:
        raise HTTPException(400, "Zwei verschiedene Touren nötig")
    return keep, von


@router.get("/api/tours/{keep}/zusammenfuehren")
def api_vorschau(keep: str, von: str = ""):
    """Was würde übernommen? Nur Zahlen, nichts wird geändert. (Nicht in VIEWER_GET: Betrachter bekommen 403.)"""
    keep, von = _pruefen(keep, von)
    with db.cur() as c:
        l = _lage(c, keep, von)
    return {"ok": True, **_zahlen(l)}


@router.post("/api/tours/{keep}/zusammenfuehren")
def api_zusammenfuehren(keep: str, body: dict):
    """Übernehmen und die andere Tour in den Papierkorb legen – eine Transaktion. {von: Kennung der abzulegenden Tour}."""
    keep, von = _pruefen(keep, (body or {}).get("von"))
    pfade = papierkorb._dateien(von)
    blobs = papierkorb._blobs(pfade)
    with db.cur() as c:
        l = _lage(c, keep, von)
        if l["text"] is not None and len(l["text"]) > NOTIZ_MAX:
            raise HTTPException(413, f"Zusammengeführt wäre die Notiz zu lang (höchstens {NOTIZ_MAX} Zeichen). Bitte eine der Notizen vorher kürzen.")
        _anwenden(c, keep, von, l)
        papierkorb.ablegen_in(c, von, blobs)                    # derselbe Cursor: Übernahme und Ablegen gelten zusammen oder gar nicht
    papierkorb.ablegen_danach(pfade)
    return {"ok": True, "id": von, "keep": keep, "papierkorb": True, **_zahlen(l)}
