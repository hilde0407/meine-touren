"""Prüfen/Aufräumen, Orte & Gipfel, Wanderführer-Fortschritt, Gesundheitscheck."""
import json
import threading
import re
import shutil
import os
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from . import bewegung, config, db, elev, extras, gpxtools, jobs, memo, routes

router = APIRouter()
DEFAULT_NAME = re.compile(r"\d{2}\.\d{2}\.\d{4}")
HIKE = ("hike", "mountaineering", "skitour", "snowshoe", "nordicwalking", "skialpin")


def _hav(a, b):
    return extras._hav(a, b)


def _ende(t):
    e = t.get("end_ts")
    if e and e > t["start_ts"]:
        return e
    d = t.get("dur_s") or 0
    return t["start_ts"] + d if d else None


def _ueberlappen(a, b):
    """Doppelte sind dieselbe Aktivität zweimal aufgezeichnet: die Zeiträume liegen (zum großen Teil) übereinander.
    Ohne Endzeit/Dauer bleibt es beim bisherigen Maß (Start nahe beieinander)."""
    ea, eb = _ende(a), _ende(b)
    if not ea or not eb:
        return True
    gemeinsam = min(ea, eb) - max(a["start_ts"], b["start_ts"])
    kuerzer = min(ea - a["start_ts"], eb - b["start_ts"])
    return gemeinsam > 0 and gemeinsam >= 0.5 * kuerzer


def duplicates(tours):
    ts = sorted([t for t in tours if t["start_ts"]], key=lambda t: t["start_ts"])
    out = []
    for i, a in enumerate(ts):
        for b in ts[i + 1:]:
            if b["start_ts"] - a["start_ts"] > 6 * 3600:
                break
            da, db_ = a["dist_m"] or 0, b["dist_m"] or 0
            if not da or not db_ or abs(da - db_) / max(da, db_) > 0.15:
                continue
            near = a["lat"] is not None and b["lat"] is not None and _hav((a["lat"], a["lng"]), (b["lat"], b["lng"])) < 400
            if not _ueberlappen(a, b):
                continue                                  # 3.105.6: nacheinander gemachte Touren (z. B. mehrere Gleitschirmflüge vom selben Startplatz am Tag) sind keine Doppelten
            if near or abs(b["start_ts"] - a["start_ts"]) < 900:
                out.append({"a": a["id"], "b": b["id"], "a_local": a.get("source") == "local", "b_local": b.get("source") == "local"})
    return out


WALK = ("hike", "nordicwalking", "snowshoe", "mountaineering", "walk")
SPORT_OK = set(gpxtools.LABEL)                       # 3.59.0: alle Aktivitäten des Katalogs (app/gpxtools.py), Schneeschuh ist wieder eigene Sportart


def implausible(tours, diag=True):
    """Fehlaufzeichnungen (fast keine Strecke/Dauer) und Tempo, das nicht zur Sportart passt (z. B. „Wandern“ mit 20 km/h)."""
    out = []
    bewegung.fill(tours)                                                # 3.115.1: Tempo = Strecke durch Bewegungszeit (Rückfall: Dauer)
    for t in tours:
        t = dict(t, sport=gpxtools.norm(t["sport"])[0])                 # 3.60.0: entfernte Aktivitäten wie ihre Rückfall-Aktivität (Gassigehen = Spazieren)
        d, s = t["dist_m"] or 0, t["dur_s"] or 0
        v = (bewegung.tempo_kmh(t) or 0) if s else 0
        why, sug = None, None
        if d < 300 or (s and s < 180):
            why = f"Fehlaufzeichnung? nur {d:.0f}\u00a0m" + (f" in {s // 60:.0f} min" if s else "")
        elif t["sport"] in WALK and v > 8:
            why, sug = f"{v:.1f}\u00a0km/h – zu schnell für {t['sport'] == 'hike' and 'Wandern' or 'diese Sportart'}", "jogging" if v <= 16 else "touringbicycle"   # 3.50.0: bis 16 km/h eher ein Lauf
        elif t["sport"] in ("jogging", "trailrun") and v > 22:
            why, sug = f"{v:.1f}\u00a0km/h – zu schnell zum Laufen", "touringbicycle"
        elif t["sport"] in ("touringbicycle", "racebike", "mtb", "mtb_easy", "bikepacking") and 0 < v < 4 and d > 2000:
            why, sug = f"{v:.1f}\u00a0km/h – sehr langsam für Rad", "hike"
        if why:
            why = re.sub(r"(\d)\.(\d)", r"\1,\2", why)
            from . import trackfix
            out.append({"diag": trackfix.diagnose(t["id"]) if diag else None, "id": t["id"], "name": t["name"], "sport": t["sport"], "start_ts": t["start_ts"], "km": round(d / 1000, 2),
                        "kmh": round(v, 1), "why": why, "suggest": sug, "local": t.get("source") == "local",
                        "on_komoot": t.get("source") != "local" or bool(db.one("SELECT 1 x FROM tour_uploads WHERE tour_id=? AND portal='komoot' AND remote_id!=''", (t["id"],)))})
    return out


@router.post("/api/tours/{tour_id}/sport")
def api_set_sport(tour_id: str, body: dict):
    sp = str(body.get("sport") or "")
    if sp not in SPORT_OK:
        raise HTTPException(400, "Unbekannte Sportart")
    if not db.one("SELECT 1 x FROM tours WHERE id=?", (tour_id,)):
        raise HTTPException(404, "Tour nicht gefunden")
    msg = ""
    if body.get("komoot"):                # auch bei Komoot ändern (Komoot-Tour selbst bzw. hochgeladene Kopie einer lokalen Tour)
        from . import portals, sync
        t = db.one("SELECT source FROM tours WHERE id=?", (tour_id,))
        kid = tour_id if t["source"] != "local" else (portals.status_of(tour_id).get("komoot") or {}).get("remote_id")
        if kid:
            try:
                sync._komoot().set_sport(kid, portals.KOMOOT_SPORT.get(sp, sp)); msg = "auch bei Komoot geändert"      # 3.59.0: Aktivitäten ohne Komoot-Kennung ähnlich abbilden
            except Exception as e:  # noqa
                raise HTTPException(502, str(e))
        else:
            msg = "bei Komoot nicht vorhanden – nur hier geändert"
    from . import sport_umzug
    sp, name = sport_umzug.set_sport_name(tour_id, sp)          # 3.59.0: „snowshoe“ bleibt Schneeschuh; 3.105.4: der Standardname einer lokalen Tour folgt der Sportart
    return {"ok": True, "komoot": msg, "sport": sp, "name": name}


def _fixerr(tour_id, e):
    if isinstance(e, KeyError):
        if db.one("SELECT 1 x FROM tour_hidden WHERE id=?", (tour_id,)):
            raise HTTPException(409, "Die Tour ist ausgeblendet – bitte zuerst wieder einblenden: Verwaltung → Daten & Pflege → Werkzeuge → Ausgeblendete Touren.")
        raise HTTPException(404, "Tour nicht gefunden")
    raise HTTPException(422, str(e))


@router.get("/api/tours/{tour_id}/trackfix")
def api_trackfix(tour_id: str):
    """Auffälligkeiten im GPS-Track: Ausreißer und zu schnelle Abschnitte."""
    from . import trackfix
    try:
        return trackfix.analyse(tour_id)
    except Exception as e:  # noqa
        _fixerr(tour_id, e)


@router.get("/api/tours/{tour_id}/ausreisser")
def api_ausreisser(tour_id: str):
    """Leicht: Stellen mit Ausreißern (Lage, Höhe) für die Tourseite; verändert nichts."""
    from . import trackfix
    try:
        return trackfix.outliers(tour_id)
    except Exception as e:  # noqa
        _fixerr(tour_id, e)


@router.post("/api/tours/{tour_id}/trackfix")
def api_trackfix_apply(tour_id: str, body: dict):
    from . import trackfix
    try:
        return trackfix.apply(tour_id, bool(body.get("spikes", True)), body.get("exclude") or [], bool(body.get("smooth", False)), body.get("dur_s"), body.get("start_ts"), bool(body.get("anchors")), str(body.get("mode") or "remove"), body.get("remove_track") or [], body.get("cuts") or [])
    except Exception as e:  # noqa
        _fixerr(tour_id, e)


@router.post("/api/tours/{tour_id}/trackfix-restore")
def api_trackfix_restore(tour_id: str):
    from . import trackfix
    return {"ok": trackfix.restore(tour_id)}


@router.post("/api/series/rename")
def api_series_rename(body: dict):
    """Mehrtagestour benennen: items = [{id, n}], name = Reihenname, word = „Tag“/„Etappe“ … → „Name – Tag N“ für jede Tour."""
    name = re.sub(r"\s+", " ", str(body.get("name") or "")).strip()
    word = re.sub(r"\s+", " ", str(body.get("word") or "Tag")).strip()[:20] or "Tag"
    items = body.get("items") or []
    if not name or len(name) > 120 or not items or len(items) > 60:
        raise HTTPException(400, "Name und mindestens eine Tour nötig")
    done = 0
    for it in items:
        tid, n = str(it.get("id")), int(it.get("n") or 0)
        if n < 1 or not db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)):
            continue
        new = f"{name} – {word} {n}"
        old = db.one("SELECT name FROM tours WHERE id=?", (tid,))["name"]
        db.execute("UPDATE tours SET name=? WHERE id=?", (new, tid))
        db.execute("INSERT OR REPLACE INTO tour_names(id,name,orig) VALUES(?,?,COALESCE((SELECT orig FROM tour_names WHERE id=?),?))", (tid, new, tid, old))
        done += 1
    return {"ok": True, "renamed": done}


@router.post("/api/tours/{tour_id}/hide")
def api_hide(tour_id: str, body: dict):
    """Tour aus allen Ansichten und Statistiken ausblenden (Daten bleiben erhalten) bzw. wieder einblenden. Fotos der Tour verlieren beim Ausblenden die Zuordnung (fest
    zugeordnete, manual=1, bleiben; Einblenden holt alle zurück): hat die Tour Fotos, antwortet der Server zuerst 409 mit "fotos" und fragt; "bestaetigt": true blendet trotzdem aus.
    Für „Gemeldete Touren loswerden“ gibt es in der Datenpflege „Nicht mehr anzeigen“ (app/datenpflege.py, still_setzen) – das berührt Tour und Fotos nicht."""
    if body.get("hide", True):
        t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
        if not t:
            raise HTTPException(404, "Tour nicht gefunden")
        n = db.one("SELECT COUNT(*) n FROM photos WHERE tour_id=? AND COALESCE(manual,0)=0", (tour_id,))["n"]          # 3.127.0: Rückfrage, wenn Fotos die Zuordnung verlieren (409; mit "bestaetigt": true weiter)
        if n and not body.get("bestaetigt"):
            return JSONResponse({"detail": f"{n} Fotos dieser Tour verlieren die Zuordnung (sie bleiben im Archiv). Trotzdem ausblenden?", "rueckfrage": True, "fotos": n}, status_code=409)
        db.execute("INSERT OR REPLACE INTO tour_hidden(id,js,ts) VALUES(?,?,?)", (tour_id, json.dumps(t), int(time.time())))
        db.execute("DELETE FROM tours WHERE id=?", (tour_id,))
        db.execute("UPDATE photos SET tour_id=NULL WHERE tour_id=? AND COALESCE(manual,0)=0", (tour_id,))
    else:
        r = db.one("SELECT js FROM tour_hidden WHERE id=?", (tour_id,))
        if not r:
            raise HTTPException(404, "Nicht ausgeblendet")
        t = json.loads(r["js"])
        cols = [c for c in t if c in {x["name"] for x in db.query("PRAGMA table_info(tours)")}]
        db.execute(f"INSERT OR REPLACE INTO tours({','.join(cols)}) VALUES({','.join('?' * len(cols))})", tuple(t[c] for c in cols))
        db.execute("DELETE FROM tour_hidden WHERE id=?", (tour_id,))
    from . import photos
    photos.assign_all()
    return {"ok": True}


def delete_tour(tid, on_komoot=False):
    """Tour löschen (3.120.0: in den Papierkorb „Zuletzt gelöscht“, 30 Tage, jederzeit wiederherstellbar; app/papierkorb.py).
    on_komoot: auch die zugehörige Komoot-Tour endgültig löschen. Eine Komoot-Tour, die bei Komoot gelöscht wird, lässt sich nicht zurückholen und kommt deshalb nicht in den
    Papierkorb (endgültig, wie bisher). Eine Komoot-Tour, die nur hier gelöscht wird, wird gemerkt, damit sie beim nächsten Abgleich nicht wieder kommt."""
    from . import papierkorb, photos, portals, sync, tracks
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    local = t.get("source") == "local"
    up = portals.status_of(tid).get("komoot") or {}
    kid = (up.get("remote_id") if local else tid) or ""
    msg = ""
    gone = False
    if on_komoot and kid:
        gone = sync._komoot().delete(kid)
        msg = "bei Komoot gelöscht" if gone else "bei Komoot nicht (mehr) vorhanden"
    if not local and on_komoot and kid:
        endgueltig_loeschen(tid, t)
        photos.assign_all()
        return {"ok": True, "komoot": msg, "papierkorb": False, "id": tid}
    papierkorb.ablegen(tid, ohne_komoot_zeile=bool(on_komoot and kid))
    return {"ok": True, "komoot": msg, "papierkorb": True, "id": tid}


def endgueltig_loeschen(tid, t):
    """Wie das Löschen bis 3.119: nichts wird aufgehoben (nur für Komoot-Touren, die auch bei Komoot gelöscht wurden)."""
    from . import photos
    for tb in ("tours", "tour_tags", "tour_notes", "tour_geo", "tour_peak", "tour_names", "elev_fix", "weather", "tour_sport", "tour_rating", "tour_safety", "tour_pisten"):
        db.execute(f"DELETE FROM {tb} WHERE id=?", (tid,))
    db.execute("DELETE FROM tour_gear WHERE tour_id=?", (tid,))
    db.execute("DELETE FROM quality_ack WHERE tour_id=?", (tid,))
    db.execute("DELETE FROM tour_uploads WHERE tour_id=?", (tid,))
    db.execute("UPDATE photos SET tour_id=NULL WHERE tour_id=? AND COALESCE(manual,0)=0", (tid,))
    for p in (routes.path_full(tid), routes.path_small(tid)):
        p.unlink(missing_ok=True)


@router.post("/api/tours/{tour_id}/delete")
def api_delete_tour(tour_id: str, body: dict):
    try:
        return delete_tour(tour_id, bool(body.get("komoot")))
    except HTTPException:
        raise
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))


@router.get("/api/check")
def api_check():
    """Alte Seite „Prüfen & Aufräumen“ (bis 3.95): bleibt für alte Clients. Die Oberfläche nutzt seit 3.96.0 nur /api/datenpflege (eine Seite, eine Zahl je Prüfung)."""
    tours = db.query("SELECT t.*, (SELECT COUNT(*) FROM photos p WHERE p.tour_id=t.id) AS photos, "
                     "(SELECT 1 FROM tour_geo g WHERE g.id=t.id) AS has_geo, (SELECT 1 FROM elev_fix e WHERE e.id=t.id) AS fixed FROM tours t ORDER BY start_ts DESC")
    brief = lambda t: {"id": t["id"], "name": t["name"], "sport": t["sport"], "start_ts": t["start_ts"], "km": round((t["dist_m"] or 0) / 1000, 1), "up_m": t["up_m"]}
    from . import datenpflege                      # 3.96.0: eine Erkennung je Sache – die Höhe kommt aus der Datenpflege (einfache Regel plus offene Höhen-Auffälligkeiten der Uhren)
    hl = datenpflege.hoehe_lage(tours)             # 3.105.1: auch die nicht automatisch behebbaren (mit Grund unter Daten & Pflege), nicht die als geprüft markierten
    hoehe = set(hl["behebbar"]) | {i for i, _g, _d in hl["nicht"]}
    return {
        "total": len(tours),
        "duplicates": duplicates(tours),
        "default_names": [brief(t) for t in tours if DEFAULT_NAME.search(t["name"] or "")],
        "suspicious": [brief(t) for t in tours if t["id"] in hoehe],
        "implausible": implausible(tours),
        "hidden": [{"id": r["id"], **{k: v for k, v in json.loads(r["js"]).items() if k in ("name", "sport", "start_ts", "dist_m")}} for r in db.query("SELECT id,js FROM tour_hidden ORDER BY ts DESC") if not json.loads(r["js"]).get("deleted")],
        "gaps": {"no_route": sum(1 for t in tours if not routes.path_full(t["id"]).exists() and not Path(config.TRACK_DIR, f"{t['id']}.gpx").exists()),
                 "no_region": sum(1 for t in tours if not t["has_geo"] and t["lat"] is not None),
                 "no_photos": sum(1 for t in tours if not t["photos"]),
                 "no_distance": sum(1 for t in tours if not t["dist_m"])},
    }


# ---------- Wanderführer-Fortschritt ----------
@router.get("/api/guides/progress")
def api_guides_progress_get():
    """3.89.0: je Buch zusätzlich „jahre“ ({Jahr: neu gewanderte Buchtouren}, wanderfuehrer.jahre_zaehlen).
    3.53.0: je Buch zusätzlich „key“ (gespeicherter Buchname, für das Titelbild), „cover“ (Bildversion oder null) und je Tour Länge, Aufstieg und
    Startpunkt (für Sortierung und die Karte der offenen Touren). Die Titelbilder kommen außerhalb des Zwischenspeichers dazu (billige Abfrage)."""
    from . import wanderfuehrer
    cv = wanderfuehrer.cover_versions()
    fo = wanderfuehrer.book_folders()               # 3.74.0: Ordner je Buch (außerhalb des Zwischenspeichers, billige Abfrage)
    gp = wanderfuehrer.geplant_je_buchtour()          # 3.76.0: je Buchtour der Plan (Status „geplant“), nur lokal in Meine Touren (nicht in der Export-Datei)
    bi = {r["book"] for r in db.query("SELECT book FROM guide_bookinfo WHERE TRIM(COALESCE(text,''))<>''")}
    ei = {r["book"]: {"region": r["region"] or "", "regionName": r["region_name"] or "", "sports": json.loads(r["sports"] or "[]"), "min": r["min_stars"] or 4}
          for r in db.query("SELECT book,region,region_name,sports,min_stars FROM guide_auswahl")}      # 3.102.0: Bücher mit Auswahlkriterien (eigener Wanderführer): „Neue Touren hinzufügen …“
    from . import wf_sperre
    hand = wf_sperre.liste()
    return [{**b, "locked": wf_sperre.gesperrt(b["key"], hand), "info": b["key"] in bi, "eigen": ei.get(b["key"]), "cover": cv.get(b["key"]), "folder": fo.get(b["key"]), "jahre": wanderfuehrer.jahre_zaehlen(b["tours"]), "tours": [{**x, "plan": gp.get(x["id"])} for x in b["tours"]]} for b in api_guides_progress()]


def _match_sig():
    """3.75.0: Signatur nur für das, was den Gewandert-Abgleich ändert (Buchtouren und eigene Touren samt Strecken), nicht „irgendeine Änderung an der Datenbank“:
    Ordner, Umbenennen, Titelbilder, Protokoll, Wunschliste und Namen von Touren berechnen den teuren Abgleich nicht neu."""
    g = db.one("SELECT COUNT(*) n, COALESCE(MAX(id),0) m, TOTAL(id) s, TOTAL(km) k, TOTAL(LENGTH(pts)) l FROM guide_tours")
    t = db.one("SELECT COUNT(*) n, TOTAL(start_ts) s, TOTAL(dist_m) d, TOTAL(end_ts) e FROM tours")
    f = db.one("SELECT COUNT(*) n, TOTAL(ts) s FROM track_fix")
    try:
        c = (config.CACHE_DIR / "coords").stat().st_mtime_ns
    except OSError:
        c = None
    try:
        i = config.DB_PATH.stat().st_ino                    # eine neu angelegte Datenbank (Wiederherstellung, Tests) teilt keinen alten Abgleich
    except OSError:
        i = None
    return (tuple(g.values()), tuple(t.values()), tuple(f.values()), c, i)


def _outline_of(p):
    """Umriss (Rahmen jedes 10. Punkts), 40 gleichmäßige Stichproben und Rahmen aller Punkte einer Strecke – die Werte, die der Abgleich braucht."""
    n = min(40, len(p))
    samp = [(p[int(i * (len(p) - 1) / max(1, n - 1))][0], p[int(i * (len(p) - 1) / max(1, n - 1))][1]) for i in range(n)]
    la, lo = [x[0] for x in p], [x[1] for x in p]
    return [min(la[::10]), max(la[::10]), min(lo[::10]), max(lo[::10])], samp, [min(la), max(la), min(lo), max(lo)]


def _outline_file():
    return config.CACHE_DIR / "guide_outlines.json"


def _outlines_read():
    try:
        d = json.loads(_outline_file().read_text())
        return d["t"] if d.get("v") == 2 else {}
    except Exception:  # noqa
        return {}


def _outlines_write(d):
    try:
        f = _outline_file()
        tmp = f.with_name(f.name + ".tmp")
        tmp.write_text(json.dumps({"v": 2, "t": d}))
        tmp.replace(f)
    except Exception:  # noqa
        pass


def _match_berechne(alle):
    """alle=False: {Buchtour-ID: (eigene Tour-ID, Zeitstempel) oder None, Startpunkt}: der teure Teil, nur bei geänderten Strecken neu.
    3.76.6 alle=True: {Buchtour-ID: [(eigene Tour-ID, Zeitstempel, Abdeckung der Buchtour in %), …] (neueste zuerst), Startpunkt}; gleiche Schwellen und Vorfilter.
    3.76.5: Umriss und Stichprobe je eigener Tour stehen dauerhaft im Zwischenspeicher (guide_outlines.json, gültig solange die Streckendatei unverändert ist),
    die ganze Strecke wird nur für Touren geladen, deren Umriss zu einer Buchtour passt; _covered prüft nur Segmente in Reichweite. Ergebnis unverändert."""
    from . import wanderfuehrer
    gs = db.query("SELECT id,pts FROM guide_tours ORDER BY book,id")
    out = {}
    if not gs:
        return out
    old = _outlines_read()
    new, mine, changed = {}, [], False
    for t in db.query("SELECT id,start_ts FROM tours ORDER BY start_ts DESC"):
        f = routes.path_full(t["id"])
        try:
            st = f.stat(); key = [st.st_mtime_ns, st.st_size]
        except OSError:
            continue
        e = old.get(t["id"])
        if not e or e[0] != key:
            changed = True
            p = routes.load(t["id"])
            e = [key, *_outline_of(p)] if p and len(p) > 5 else [key, None, None, None]
        new[t["id"]] = e
        if e[1] is not None:
            mine.append((t["id"], t["start_ts"], e[1], e[2], e[3]))
    if changed or len(new) != len(old):
        _outlines_write(new)
    paths = {}                                           # nur bei Bedarf geladen: (Punktliste, Breitenindex)

    def path(tid):
        if tid not in paths:
            pl = [(x[0], x[1]) for x in routes.load(tid)]
            paths[tid] = (pl, wanderfuehrer._lat_index(pl) if len(pl) > 64 else None)
        return paths[tid]
    for g in gs:
        line = json.loads(g["pts"]); step = max(1, len(line) // 40)
        la, lo = [p[0] for p in line], [p[1] for p in line]
        a0, a1, o0, o1 = min(la) - 0.02, max(la) + 0.02, min(lo) - 0.03, max(lo) + 0.03
        done = [] if alle else None
        ls = line[::step]
        for tid, ts, bb, samp, fb in mine:
            if a0 > bb[1] or a1 < bb[0] or o0 > bb[3] or o1 < bb[2]:
                continue
            if sum(1 for s_ in ls if fb[0] - 0.0100001 <= s_[0] <= fb[1] + 0.0100001 and fb[2] - 0.0150001 <= s_[1] <= fb[3] + 0.0150001) / max(1, len(ls)) < 0.7:
                continue                                 # zu viele Stichproben liegen außerhalb des Rahmens der ganzen Strecke: _covered könnte nie 0,7 erreichen
            pl, ix = path(tid)
            cv = extras._covered(ls, pl, 120, ix)
            if cv >= 0.7 and extras._covered(samp, line, 80) >= 0.4:
                if not alle:
                    done = (tid, ts); break
                done.append((tid, ts, round(cv * 100)))
        out[g["id"]] = (done, line[0] if line else None)
    return out


@memo.cached(sig=_match_sig)
def _guide_match():
    """Schnelle Variante (Seite, Fortschritt): je Buchtour nur der erste (neueste) Treffer."""
    return _match_berechne(False)


@memo.cached(sig=_match_sig)
def _guide_match_alle():
    """3.76.6: je Buchtour ALLE passenden eigenen Touren samt Abdeckung (nur für „Tournamen angleichen“, lazy)."""
    return _match_berechne(True)


def api_guides_progress():
    """Fortschritt je Buch. Der Abgleich kommt aus _guide_match() (zwischengespeichert, nur bei geänderten Buchtouren/Strecken neu); Titel, Buchnamen, Längen
    werden jedes Mal frisch gelesen (billig), damit Umbenennen und Verschieben sofort stimmen."""
    gs = db.query("SELECT id,book,title,km,up,tour_id,(beschr IS NOT NULL AND beschr<>'') d,(SELECT COUNT(*) FROM guide_images i WHERE i.gid=guide_tours.id) nb,my_stars,my_note FROM guide_tours ORDER BY book,id")
    if not gs:
        return []
    m = _guide_match()
    eig = {r["id"]: r["start_ts"] for r in db.query("SELECT id,start_ts FROM tours WHERE id IN (SELECT tour_id FROM guide_tours WHERE tour_id IS NOT NULL)")}      # 3.102.0: Buchtouren eines eigenen Wanderführers kennen ihre Tour
    books = {}
    erg = {}
    for g in gs:
        done, s = m.get(g["id"], (None, None))
        if not done and g["tour_id"] in eig:
            done = (g["tour_id"], eig[g["tour_id"]])          # 3.102.0: eigene Tour als Rückfall, wenn der Streckenabgleich (z. B. bei einer sehr verdünnten Strecke) nichts findet
        erg[g["id"]] = (done, s)
    from . import wf_meine
    mw = wf_meine.werte_je_buchtour([(g["id"], g["my_stars"], g["my_note"], erg[g["id"]][0][0] if erg[g["id"]][0] else None) for g in gs])     # 3.103.0: Sterne und „hat Notiz“ (mit Tour: die der Tour, sonst die eigenen der Buchtour)
    for g in gs:
        done, s = erg[g["id"]]
        books.setdefault(g["book"] or "", []).append({"id": g["id"], "title": g["title"], "tour": done[0] if done else None, "ts": done[1] if done else None,
                                                     "km": round(g["km"], 1) if g["km"] is not None else None, "up": round(g["up"]) if g["up"] is not None else None,
                                                     "s": s, "d": g["d"], "nb": g["nb"], "ms": mw[g["id"]][0], "mn": 1 if mw[g["id"]][1] else 0})        # 3.101.0: d = hat eine Beschreibung, nb = Zahl der Bilder; 3.103.0: ms = Sterne, mn = hat Notiz
    return [{"book": b or "(ohne Buch)", "key": b, "total": len(v), "done": sum(1 for x in v if x["tour"]), "tours": v} for b, v in books.items()]


_GUIDE_WARM = {}


def warm_guides():
    """3.76.5: Wanderführer-Abgleich im Hintergrund vorberechnen (nach dem Start, beim Laden der Tourenliste), damit die Seite beim Öffnen fertig ist.
    Höchstens ein Faden je Benutzer; Fehler werden verschluckt; ohne Buchtouren kostet es nur eine Abfrage."""
    from . import ctx
    uid = ctx.uid()

    def run():
        try:
            from . import vorwaermen
            with vorwaermen._SERIAL, ctx.as_user(uid):      # 3.81.2: nie zwei große Auswertungen gleichzeitig
                if not vorwaermen.erlaubt():              # aus oder Speicher knapp: erst beim Öffnen der Seite rechnen
                    return
                api_guides_progress()
        except Exception:  # noqa
            pass
    old = _GUIDE_WARM.get(uid)
    if old is not None and old.is_alive():
        return
    _GUIDE_WARM[uid] = th = threading.Thread(target=run, daemon=True)
    th.start()


# ---------- Unbenutzte Fotos (keiner Tour zugeordnet) aufräumen ----------
def _unused_where(years):
    w, a = "tour_id IS NULL", []
    ys = [int(y) for y in (years or [])]
    if ys:
        w += " AND CAST(strftime('%Y', taken_ts, 'unixepoch') AS INT) IN (" + ",".join("?" * len(ys)) + ")"
        a += ys
    return w, tuple(a)


@router.get("/api/photos-unused")
def api_photos_unused():
    rows = db.query("SELECT CAST(strftime('%Y', taken_ts, 'unixepoch') AS INT) y, COUNT(*) n, COALESCE(SUM(size),0) b FROM photos WHERE tour_id IS NULL GROUP BY y ORDER BY y DESC")
    sample = [r["id"] for r in db.query("SELECT id FROM photos WHERE tour_id IS NULL ORDER BY RANDOM() LIMIT 12")]
    return {"count": sum(r["n"] for r in rows), "bytes": sum(r["b"] for r in rows), "years": rows, "sample": sample}


@router.post("/api/photos-unused/delete")
def api_photos_unused_delete(body: dict):
    """Löscht Fotos ohne Tour (nur die Kopien der Bibliothek, nie Originale). `years` leer = alle Jahre.
    Die Auswahl wird erst jetzt neu bestimmt: inzwischen zugeordnete Fotos bleiben erhalten."""
    from . import photos
    years = body.get("years") or []
    if not years and not body.get("all"):
        raise HTTPException(400, "Bitte Jahre wählen oder „alle“ bestätigen")
    w, a = _unused_where(years)
    ids = [r["id"] for r in db.query(f"SELECT id FROM photos WHERE {w}", a)]
    return {"ok": True, "deleted": photos.delete_photos(ids) if ids else 0}


# ---------- Titelfoto je Tour ----------
@router.get("/api/tour-covers")
def api_tour_covers():
    """Titelfoto je Tour für die Tourenliste und die Mehrtagestouren: {tour_id: {"id": Foto-ID, "n": Anzahl Fotos, "v": Bildversion}}.
    3.52.0: stabile Wahl (Sterne, sonst Tourmitte ohne unscharfe/abgelehnte, photos.cover_pick) und Version für /pic/<id>?size=…&v=…
    (der Browser darf das Bild behalten). Nie der Dateipfad. Fehlende Bewertung/Schärfe wartet nicht: sie wird im Hintergrund nachgerechnet."""
    from . import photos
    return photos.covers()


# ---------- Beste Fotos ----------
@router.get("/api/tours/{tour_id}/best-photos")
def api_best_photos(tour_id: str, n: int = 10):
    from . import photos
    best, total = photos.best_of_tour(tour_id, max(1, min(n, 60)))
    return {"photos": best, "total": total, "rated": sum(1 for p in best if (p.get("rating") or 0) > 0)}


# ---------- Wunschliste ----------
@router.get("/api/wishlist")
def api_wishlist():
    done = {}
    for b in api_guides_progress():
        for x in b["tours"]:
            done[x["id"]] = x
    rows = db.query("SELECT g.id,g.book,g.title,g.km,g.up,g.pts,w.ts AS wish, w.season FROM guide_tours g LEFT JOIN wishlist w ON w.gid=g.id ORDER BY g.book,g.title")
    out = []
    for r in rows:
        km = r["km"]
        if km is None:
            pts = json.loads(r["pts"])
            km = extras.guide_stats("<x/>", pts)[0]
            db.execute("UPDATE guide_tours SET km=? WHERE id=?", (km, r["id"]))
        d = done.get(r["id"]) or {}
        out.append({"id": r["id"], "book": r["book"] or "", "title": r["title"], "km": km, "up": r["up"], "wish": 1 if r["wish"] else 0, "season": r["season"] or "", "tour": d.get("tour"), "ts": d.get("ts")})
    return out


@router.post("/api/wishlist")
def api_wishlist_set(body: dict):
    gid = int(body.get("id"))
    if not db.one("SELECT 1 FROM guide_tours WHERE id=?", (gid,)):
        raise HTTPException(404, "Tour nicht gefunden")
    if "season" in body and db.one("SELECT 1 FROM wishlist WHERE gid=?", (gid,)):      # nur die Jahreszeit ändern
        sea = body.get("season") if body.get("season") in ("sommer", "winter") else ""
        db.execute("UPDATE wishlist SET season=? WHERE gid=?", (sea, gid))
    elif body.get("on", True):
        sea = body.get("season") if body.get("season") in ("sommer", "winter") else ""
        db.execute("INSERT OR REPLACE INTO wishlist(gid,ts,season) VALUES(?,?,?)", (gid, int(time.time()), sea))
    else:
        db.execute("DELETE FROM wishlist WHERE gid=?", (gid,))
    return {"ok": True}


# ---------- Gesundheitscheck (ohne Netzwerk) ----------
@router.get("/api/health")
def api_health():
    w = []
    if os.environ.get("MT_DEMO") == "1":
        w.append({"level": "info", "text": "Demo-Modus: Alle Touren und Fotos hier sind Beispieldaten."})
    # 3.71.0: kein Hinweis „Noch keine Touren“ mehr in der Leiste – die leeren Seiten zeigen ihn selbst (gemeinsame Karte emptyTours, 01-grundlagen.js)
    z = db.get("zepp_state") or ""
    if z.startswith("fail"):
        w.append({"level": "warn", "text": "Zepp-Token ist abgelaufen oder ungültig (Verwaltung → Touren holen → Zepp-Import)."})
    st = jobs.get_state()
    if st.get("ok") is False and st.get("finished") and time.time() - st["finished"] < 3 * 86400:
        w.append({"level": "warn", "text": f"Letzter Job „{st.get('running') or 'unbekannt'}“ ist fehlgeschlagen (Verwaltung → Allgemein → Protokoll)."})
    nb = extras.newest_backup()
    err = extras.backup_fehler()
    if err:
        w.append({"level": "warn", "text": f"Die Sicherung kann nicht geschrieben werden: {err}", "action": "backup", "retry": True})
    elif nb is None:
        w.append({"level": "warn", "text": "Es gibt noch keine Sicherung – das erste wird automatisch angelegt (nachts), oder jetzt sofort:", "action": "backup"})
    elif time.time() - nb.stat().st_mtime > config.BACKUP_WARN_S:
        w.append({"level": "warn", "text": "Die letzte Sicherung ist älter als 36 Stunden.", "action": "backup"})
    try:
        free = shutil.disk_usage(config.DATA_DIR).free
        if free < 1_000_000_000:
            w.append({"level": "warn", "text": f"Nur noch {free // 1_000_000} MB Speicherplatz frei."})
    except OSError:
        pass
    return w


# ---------- Tagebuch: Bewertung · Sicherheitsnotiz ----------
@router.post("/api/tours/{tour_id}/rating")
def api_rating(tour_id: str, body: dict):
    if not db.one("SELECT 1 x FROM tours WHERE id=?", (tour_id,)):
        raise HTTPException(404, "Tour nicht gefunden")
    try:
        n = int(body.get("stars") or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, "Ungültige Bewertung")
    if not 0 <= n <= 5:
        raise HTTPException(400, "Bewertung von 1 bis 5 Sternen")
    if n:
        db.execute("INSERT OR REPLACE INTO tour_rating(id,stars) VALUES(?,?)", (tour_id, n))
    else:
        db.execute("DELETE FROM tour_rating WHERE id=?", (tour_id,))
    return {"ok": True}


SAFETY_GEAR = ("lvs", "sonde", "schaufel", "helm", "airbag", "erste-hilfe", "biwaksack", "stirnlampe")


@router.get("/api/tours/{tour_id}/safety")
def api_safety_get(tour_id: str):
    r = db.one("SELECT level,grp,gear,note FROM tour_safety WHERE id=?", (tour_id,))
    if not r:
        return {"level": None, "grp": "", "gear": [], "note": "", "set": False}
    return {"level": r["level"], "grp": r["grp"] or "", "gear": [g for g in (r["gear"] or "").split(",") if g], "note": r["note"] or "", "set": True}


@router.post("/api/tours/{tour_id}/safety")
def api_safety_set(tour_id: str, body: dict):
    if not db.one("SELECT 1 x FROM tours WHERE id=?", (tour_id,)):
        raise HTTPException(404, "Tour nicht gefunden")
    lv = body.get("level")
    lv = int(lv) if lv not in (None, "", 0, "0") else None
    if lv is not None and not 1 <= lv <= 5:
        raise HTTPException(400, "Lawinenwarnstufe von 1 bis 5")
    gear = ",".join(g for g in (body.get("gear") or []) if g in SAFETY_GEAR)
    grp, note = str(body.get("grp") or "").strip()[:200], str(body.get("note") or "").strip()[:1000]
    if lv is None and not (gear or grp or note):
        db.execute("DELETE FROM tour_safety WHERE id=?", (tour_id,))
    else:
        db.execute("INSERT OR REPLACE INTO tour_safety(id,level,grp,gear,note) VALUES(?,?,?,?,?)", (tour_id, lv, grp, gear, note))
    return {"ok": True}


# ---------- Wiederholungen: ausgelagert nach wiederholungen.py, hier nur noch die gewohnten Namen ----------
def __getattr__(name):
    if name in ("api_repeats", "warm_repeats", "_repeats_sig", "_pline", "_cover", "_WARM"):
        from . import wiederholungen
        return getattr(wiederholungen, name)
    if name in ("peaks_fill", "peaks_pending", "_peak_candidates", "api_places"):
        from . import gipfel
        return getattr(gipfel, name)
    raise AttributeError(name)
