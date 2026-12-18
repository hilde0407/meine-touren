"""Lokale Strecken: Hauptquelle für Karte und Tourdetail. Eigene Touren (aus Zepp-Export, GPX/TCX-Dateien) werden
als GPX im Benutzerordner abgelegt (tracks/<id>.gpx); jede Tour hat zusätzlich die Anzeige-Strecke (routes)."""
import re
import time
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from . import config, db, elev, gpxtools, routes
from .gpxtools import TZ


def gpx_file(tid):
    return config.TRACK_DIR / f"{tid}.gpx"


def hr_sidecar(tid):
    """Zusatzdatei mit dem Puls einer Tour: [[Sekunden seit Start, bpm], …] (für Touren ohne eigenes GPX, z. B. aus Komoot)."""
    return config.TRACK_DIR / f"{tid}.hr.json"


def hr_series(tid, text=None):
    """Puls einer Tour als [(unix_ts, bpm)] – aus der Zusatzdatei, sonst aus dem lokalen GPX (text = bereits gelesener GPX-Text)."""
    import json
    tid = str(tid)
    sc = hr_sidecar(tid)
    if text is None and sc.exists():
        try:
            data = json.loads(sc.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = []
        t = db.one("SELECT start_ts FROM tours WHERE id=?", (tid,))
        if len(data) >= 5 and t and t["start_ts"]:
            return [(t["start_ts"] + int(a), int(b)) for a, b in data]
    if text is None:
        f = gpx_file(tid)
        if not f.exists():
            return []
        text = f.read_text(encoding="utf-8", errors="ignore")
    if "gpxtpx:hr" not in text and "<hr>" not in text:
        return []
    out = []
    for la, lo, el, t, hr in gpxtools._points_gpx_hr(text)[1]:
        if hr:
            try:
                out.append((gpxtools.parse_time(t).timestamp(), hr))
            except ValueError:
                pass
    return out


def points_from_gpx(text):
    """[(lat, lng, alt, t_ms_seit_start)] aus GPX-Text."""
    typ, raw = gpxtools._points_gpx(text)
    flags = gpxtools.gap_flags(text)                         # 3.125.0: Lücken (entferntes Stück) -> fünfter Wert 1 am ersten Punkt des neuen Teilstücks
    if flags is not None and len(flags) != len(raw):
        flags = None
    pts, gap, carry = [], [], False
    for i, (la, lo, el, t) in enumerate(raw):
        g = bool(flags[i]) if flags else False
        if la == 0 and lo == 0:
            carry = carry or g
            continue
        pts.append((la, lo, el, gpxtools.parse_time(t)))
        gap.append(g or carry)
        carry = False
    if not pts:
        return []
    t0 = pts[0][3]
    out = []
    for (la, lo, el, t), g in zip(pts, gap):
        try:
            alt = float(el) if el not in ("", None) else None
        except ValueError:
            alt = None
        p = (la, lo, alt, int((t - t0).total_seconds() * 1000) if t and t0 else None)
        out.append(p + (1,) if g and out else p)
    return out


def gpx_for(tid):
    """GPX-Text einer Tour: Originaldatei, sonst aus den lokal gespeicherten Streckenpunkten aufgebaut."""
    tid = str(tid)
    f = gpx_file(tid)
    if f.exists():
        return f.read_text(encoding="utf-8")
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    pts = routes.load_or_restore(tid)
    if not t or not pts or len(pts) < 2:
        if t and t["source"] == "local":
            raise RuntimeError("Strecke und Original-GPX fehlen (Datei über Hochladen nachladen)")
        raise RuntimeError("Für diese Tour liegt keine Strecke lokal vor (zuerst Verwaltung → Touren holen → Komoot „Fehlende Strecken holen“ bzw. mit Komoot abgleichen)")
    start = t["start_ts"] or int(time.time())
    end = t["end_ts"] or start
    n = len(pts)
    fmt = lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = []
    for i, p in enumerate(pts):
        if routes.is_gap(p) and body:                        # 3.125.0: Lücke = neues <trkseg>
            body.append(f"</trkseg>{gpxtools.GAP_MARK}<trkseg>")
        ms = p[3] if len(p) > 3 and p[3] is not None else None
        ts = start + (ms / 1000 if ms is not None else (end - start) * i / max(1, n - 1))
        ele = f"<ele>{p[2]}</ele>" if p[2] is not None else ""
        body.append(f'<trkpt lat="{p[0]}" lon="{p[1]}">{ele}<time>{fmt(int(ts))}</time></trkpt>')
    name = escape(t["name"] or tid)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Meine Touren" xmlns="http://www.topografix.com/GPX/1/1">\n'
            f"<metadata><name>{name}</name><time>{fmt(start)}</time></metadata>\n"
            f"<trk><name>{name}</name><type>{t['sport'] or 'hike'}</type><trkseg>\n" + "\n".join(body) + "\n</trkseg></trk></gpx>\n")


def restore_missing_routes():
    """Lokale Touren, deren Anzeige-Strecke fehlt, die Original-GPX aber da ist: Anzeige-Strecke ohne Netz aus der GPX neu aufbauen (3.105.3; schreibt nur die abgeleitete Datei).
    -> Liste der wiederhergestellten Kennungen."""
    out = []
    for t in db.query("SELECT id FROM tours WHERE source='local'"):
        tid = t["id"]
        if routes.path_full(tid).exists() or not gpx_file(tid).exists():
            continue
        if routes.load_or_restore(tid):
            out.append(tid)
    return out


def adopt(text, filename="", prefix="g", ident=None, name=None, sport=None, tours=None, src=None):
    """GPX/TCX als lokale Tour anlegen. Gibt die Tour (dict) zurück."""
    c = gpxtools.convert(text, filename, db.get("default_sport") or "hike")
    c["gpx"] = elev.clean_gpx(c["gpx"])[0]
    tid = str(ident or f"{prefix}{c['start_ts']}")
    from . import papierkorb
    papierkorb.verdraengen(tid)                     # 3.120.0: bewusst neu angelegt (Datei, Zepp, Aufzeichnung): der alte Papierkorb-Eintrag gleicher Kennung entfällt
    items = points_from_gpx(c["gpx"])
    alts = [p[2] for p in items if p[2] is not None]
    up = down = 0.0
    if len(alts) > 5:
        up, down = elev.ascent(elev.smooth(alts, 3, 3))
    config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
    gpx_file(tid).write_text(c["gpx"], encoding="utf-8")
    routes.store(tid, items)
    nm = name or c["name"]
    if not name and sport:                          # 3.105.4: Standardname mit dem Wort der Sportart des Aufrufers (Aufzeichnung, Gerät), nicht der der GPX-Datei
        from . import sportnamen
        nm = sportnamen.neuer_name(nm, c["sport"], gpxtools.norm(sport)[0]) or nm
    tags = list(c.get("tags") or [])
    if sport:                                       # Sportart des Aufrufers (Aufzeichnung, Gerät): zusammengelegte Kennungen umsetzen (3.50.0)
        sport, tag = gpxtools.norm(sport)
        if tag and tag not in tags:
            tags.append(tag)
    db.execute("INSERT OR REPLACE INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) "
               "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, nm, sport or c["sport"], c["start_ts"], c["end_ts"], c["dist_m"], c["end_ts"] - c["start_ts"], up, down,
                items[0][0], items[0][1], "tour_recorded", "local"))
    for tag in tags:
        add_tag(tid, tag)
    try:
        from . import metrics
        metrics.store_from_text(tid, text, filename, t0=c["start_ts"], src=src, sport=sport or c["sport"])      # Messwerte des Geräts (Zusatzdatei); Fehler stören den Import nie
    except Exception:  # noqa
        pass
    return db.one("SELECT * FROM tours WHERE id=?", (tid,)), c


def add_tag(tid, tag):
    """Schlagwort ergänzen, wenn die Tour es noch nicht hat (z. B. „Schneeschuh“ beim Zusammenlegen der Sportart, 3.50.0)."""
    if tag:
        db.execute("INSERT OR IGNORE INTO tour_tags(id,tag) VALUES(?,?)", (str(tid), str(tag)[:40]))


def delete_local(tid):
    t = db.one("SELECT source FROM tours WHERE id=?", (str(tid),))
    if not t or t["source"] != "local":
        raise ValueError("Nur lokale Touren können hier gelöscht werden")
    for tb in ("tours", "tour_tags", "tour_notes", "tour_geo", "tour_peak", "tour_names", "elev_fix", "tour_uploads", "weather", "tour_rating", "tour_safety", "tour_wps", "quality_ack", "tour_pisten"):
        col = "tour_id" if tb in ("tour_uploads", "tour_wps", "quality_ack") else "id"
        db.execute(f"DELETE FROM {tb} WHERE {col}=?", (str(tid),))
    db.execute("UPDATE photos SET tour_id=NULL WHERE tour_id=? AND COALESCE(manual,0)=0", (str(tid),))
    for p in (gpx_file(tid), hr_sidecar(tid), routes.path_full(tid), routes.path_small(tid)):
        p.unlink(missing_ok=True)
    from . import metrics, uhrtraining
    metrics.forget(tid)
    uhrtraining.forget(tid)


def merge_hr(text, hrpts, max_gap=30):
    """Puls (Liste (unix_ts, bpm), aufsteigend) in die Trackpunkte einer GPX-Datei eintragen, wo noch keiner steht. -> (Text, Anzahl)."""
    from bisect import bisect_left
    ts = [p[0] for p in hrpts]
    n = 0

    def one(m):
        nonlocal n
        attr, inner = m[2], m[3]
        tm = re.search(r"<time>([^<]*)</time>", inner)
        if not tm or "<gpxtpx:hr>" in inner or not ts:
            return text[m[0]:m[1]]
        try:
            t = gpxtools.parse_time(tm.group(1)).timestamp()
        except ValueError:
            return text[m[0]:m[1]]
        i = bisect_left(ts, t)
        c = [j for j in (i - 1, i) if 0 <= j < len(ts)]
        j = min(c, key=lambda j: abs(ts[j] - t))
        if abs(ts[j] - t) > max_gap:
            return text[m[0]:m[1]]
        n += 1
        ext = f"<extensions><gpxtpx:TrackPointExtension><gpxtpx:hr>{hrpts[j][1]}</gpxtpx:hr></gpxtpx:TrackPointExtension></extensions>"
        return f"<trkpt{attr}>{inner}{ext}</trkpt>"

    teile, pos = [], 0                       # 3.112.1: lineares Lesen statt Regex (MT-01)
    for a, e, attr, inner in gpxtools.iter_blocks(text, "trkpt"):
        teile.append(text[pos:a])
        teile.append(one((a, e, attr, inner)))
        pos = e
    teile.append(text[pos:])
    out = "".join(teile)
    if n and "xmlns:gpxtpx" not in out:
        out = out.replace("<gpx ", '<gpx xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1" ', 1)
    return out, n
