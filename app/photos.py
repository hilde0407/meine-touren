"""Fotoindex (EXIF), Zuordnung zu Touren, Vorschaubilder."""
import hashlib
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageOps

from . import config, ctx, db, jobs
from .gpxtools import TZ
from .jobs import log

EXTS = {".jpg", ".jpeg", ".png", ".webp"}
STRIP_SIZE = 300        # 3.51.0: Kantenlänge der Bilder im Foto-Streifen der Tourseite (Kästchen 104 px, scharf bis 3-fache Pixeldichte; dieselbe Größe wärmt warm_thumbs schon immer vor)
STRIP_N = 12
COVER_SIZE = STRIP_SIZE  # 3.52.0: Titelfoto je Tour in der Tourenliste (Kachel 88–120 px): dieselbe Größe wie der Foto-Streifen – nichts Neues zu erzeugen, oft schon vorhanden
try:
    import pillow_heif  # optional
    pillow_heif.register_heif_opener()
    EXTS |= {".heic", ".heif"}
except Exception:  # noqa
    pass


def _gps(exif):
    try:
        g = exif.get_ifd(0x8825)
        if not g or 2 not in g or 4 not in g:
            return None, None
        f = lambda v: float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
        la, lo = f(g[2]), f(g[4])
        if g.get(1) == "S": la = -la
        if g.get(3) == "W": lo = -lo
        return la, lo
    except Exception:  # noqa
        return None, None


def exif_fields(src):
    """(DateTimeOriginal-Text, Zeitzonen-Zusatz, lat, lng) aus Datei oder Datei-Objekt; alles None, wenn nicht lesbar."""
    try:
        with Image.open(src) as im:
            ex = im.getexif()
            sub = {}
            try:
                sub = ex.get_ifd(0x8769)
            except Exception:  # noqa
                pass
            raw = sub.get(36867) or sub.get(36868) or ex.get(306)
            lat, lng = _gps(ex)
            offs = (sub.get(36881) or sub.get(36880)) if raw else None
    except Exception:  # noqa
        return None, None, None, None
    return raw, offs, lat, lng


def read_meta(path):
    """(taken_ts_utc oder None, lat, lng)"""
    raw, offs, lat, lng = exif_fields(path)
    if raw is None and lat is None:
        return None, None, None
    return _raw_ts(raw, offs), lat, lng


def heic_supported():
    return ".heic" in EXTS


def to_jpeg_bytes(data, max_side=None, quality=None):
    """Beliebiges Bild (auch HEIC, falls pillow-heif installiert ist) -> verkleinertes JPEG (ohne EXIF). Wirft ValueError, wenn unlesbar."""
    import io
    max_side = max_side or db.get_int("photo_max_side", 2200)
    quality = quality or db.get_int("photo_quality", 82)
    try:
        with Image.open(io.BytesIO(data)) as im:
            fmt = im.format
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((max_side, max_side), Image.LANCZOS)
            out = io.BytesIO()
            im.save(out, "JPEG", quality=quality, optimize=True)
    except Exception as e:  # noqa
        if data[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftypheim", b"ftyphevc") and not heic_supported():
            raise ValueError("HEIC-Fotos werden auf diesem Server nicht unterstützt (pip install pillow-heif)")
        raise ValueError("Kein gültiges Bild")
    return out.getvalue()


def shift_ids(ids, delta_s):
    """Aufnahmezeit ausgewählter Fotos um delta_s Sekunden verschieben (z. B. Zeitzone der Reise nachträglich korrigieren)."""
    ids = sorted({int(i) for i in ids or []})
    if not ids:
        raise ValueError("Keine Fotos gewählt")
    delta_s = int(delta_s)
    if abs(delta_s) > 400 * 86400:
        raise ValueError("Zeitversatz unplausibel groß")
    for i in range(0, len(ids), 500):
        part = ids[i:i + 500]
        db.execute(f"UPDATE photos SET taken_ts=taken_ts+?, offset_s=COALESCE(offset_s,0)+? WHERE id IN ({','.join('?' * len(part))})", (delta_s, delta_s, *part))
    assign_all()
    return {"shifted": len(ids), "delta_s": delta_s}


def _raw_ts(raw, offs=None):
    ts = None
    if raw:
        try:
            d = datetime.strptime(str(raw).strip()[:19], "%Y:%m:%d %H:%M:%S")
            off_cfg = db.get("camera_utc_offset_h")
            if offs and len(str(offs)) >= 6:
                s = str(offs)
                sign = -1 if s[0] == "-" else 1
                d = d.replace(tzinfo=timezone(sign * timedelta(hours=int(s[1:3]), minutes=int(s[4:6]))))
            elif off_cfg not in ("", None):
                d = d.replace(tzinfo=timezone(timedelta(hours=float(off_cfg))))
            else:
                d = d.replace(tzinfo=TZ)
            ts = int(d.timestamp())
        except ValueError:
            pass
    return ts


def fingerprint(src):
    """64-Bit-dHash des Bildinhalts (Pfad oder Bytes) als Hex – gleiche Bilder in anderer Größe/Datei ergeben (fast) denselben Wert."""
    import io
    try:
        with Image.open(io.BytesIO(src) if isinstance(src, (bytes, bytearray)) else src) as im:
            try:
                im.draft("L", (128, 128))
            except Exception:  # noqa
                pass
            im = ImageOps.exif_transpose(im).convert("L").resize((9, 8), Image.BILINEAR)
        px = im.tobytes()
        bits = 0
        for y in range(8):
            for x in range(8):
                bits = (bits << 1) | (px[y * 9 + x] > px[y * 9 + x + 1])
        return "%016x" % bits
    except Exception:  # noqa
        return None


def similar(a, b, tol=6):
    return bool(a and b) and bin(int(a, 16) ^ int(b, 16)).count("1") <= tol


def find_duplicate(ts, fp, own_path=None):
    """Gibt den Pfad eines bereits vorhandenen Fotos mit gleicher Aufnahmezeit und gleichem Bildinhalt zurück."""
    if ts is None or not fp:
        return None
    for r in db.query("SELECT path,fp FROM photos WHERE taken_ts BETWEEN ? AND ? AND fp IS NOT NULL AND COALESCE(dated,1)=1", (ts - 2, ts + 2)):
        if r["path"] != own_path and similar(fp, r["fp"]):
            return r["path"]
    return None


def _fill_fp():
    rows = db.query("SELECT id,path FROM photos WHERE fp IS NULL")
    upd = []
    for i, r in enumerate(rows, 1):
        upd.append((fingerprint(r["path"]) or "", r["id"]))      # "" = nicht lesbar, nicht erneut versuchen
        if i % 300 == 0:
            jobs.progress(f"Bildvergleich {i}/{len(rows)}")
            db.executemany("UPDATE photos SET fp=? WHERE id=?", upd); upd = []
    db.executemany("UPDATE photos SET fp=? WHERE id=?", upd)


def dedupe():
    """Entfernt doppelte Fotos (gleiche Aufnahmezeit + gleicher Bildinhalt); das ältere/zugeordnete bleibt."""
    rows = db.query("SELECT id,path,taken_ts,fp,COALESCE(manual,0) m,tour_id FROM photos WHERE COALESCE(dated,1)=1 AND fp IS NOT NULL AND fp!='' ORDER BY taken_ts,id")
    drop, keep = set(), []
    for r in rows:
        keep = [k for k in keep if r["taken_ts"] - k["taken_ts"] <= 2]
        twin = next((k for k in keep if similar(r["fp"], k["fp"])), None)
        if twin is None:
            keep.append(r); continue
        a, b = (twin, r) if (twin["m"], twin["id"] * -1) >= (r["m"], r["id"] * -1) else (r, twin)
        drop.add(b["id"]); paths = b["path"]
        if b is twin:
            keep = [k for k in keep if k["id"] != twin["id"]] + [r]
        try:
            lib = config.LIB_DIR.resolve()
            p = os.path.realpath(paths)
            if lib in __import__("pathlib").Path(p).parents and os.path.exists(p):
                os.remove(p)
        except Exception:  # noqa
            pass
    for i in range(0, len(drop), 500):
        db.executemany("DELETE FROM photos WHERE id=?", [(x,) for x in list(drop)[i:i + 500]])
    if drop:
        comments_aufraeumen()
        log(f"Fotos: {len(drop)} doppelte (gleiche Zeit und gleicher Bildinhalt) entfernt")
    return len(drop)


def only_tracked():
    return db.get("photo_only_tracked") not in ("0", "false", "nein")


def track_windows():
    """Zeitfenster aller Touren (mit Toleranz) – nur Fotos darin lassen sich einer Strecke zuordnen."""
    margin = db.get_int("photo_margin_min", 30) * 60
    return [(t["start_ts"] - margin, (t["end_ts"] or t["start_ts"]) + margin)
            for t in db.query("SELECT start_ts,end_ts FROM tours WHERE start_ts IS NOT NULL ORDER BY start_ts")]


def in_track(ts, wins):
    return ts is not None and any(a <= ts <= b for a, b in wins)


def scan(root=None):
    root = root or config.LIB_DIR
    if not root.exists():
        log(f"Fotoordner {root} nicht gefunden")
        return 0
    known = {r["path"]: (r["mtime"], r["size"]) for r in db.query("SELECT path,mtime,size FROM photos")}
    seen, n_new = set(), 0
    batch = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            if f.startswith(".") or os.path.splitext(f)[1].lower() not in EXTS:
                continue
            p = os.path.join(dp, f)
            seen.add(p)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if known.get(p) == (st.st_mtime, st.st_size):
                continue
            ts, la, lo = read_meta(p)
            dated = 1 if ts is not None else 0
            if ts is None:  # Rückfall: Änderungsdatum (unsicher – wird nicht automatisch einer Tour zugeordnet)
                ts = int(st.st_mtime)
            batch.append((p, st.st_mtime, st.st_size, ts, la, lo, dated))
            n_new += 1
            if len(batch) >= 200:
                _store(batch); batch = []
                jobs.progress(f"{len(seen)} Fotos gesichtet")
    _store(batch)
    _check_dated()
    _fill_fp()
    gone = [p for p in known if p not in seen]
    for i in range(0, len(gone), 500):
        db.executemany("DELETE FROM photos WHERE path=?", [(p,) for p in gone[i:i + 500]])
    if gone:
        comments_aufraeumen()
    log(f"Fotos: {len(seen)} im Ordner, {n_new} neu/geändert, {len(gone)} entfernt")
    dedupe()
    assign_all()
    return n_new


def _check_dated():
    """Einmalig für bereits eingelesene Fotos feststellen, ob die Aufnahmezeit aus den Bilddaten stammt."""
    rows = db.query("SELECT id,path FROM photos WHERE dated IS NULL")
    if not rows:
        return
    log(f"Fotos: prüfe bei {len(rows)} Fotos, ob eine Aufnahmezeit im Bild steht")
    upd = []
    for i, r in enumerate(rows, 1):
        ts = read_meta(r["path"])[0] if os.path.exists(r["path"]) else 1
        upd.append((1 if ts is not None else 0, r["id"]))
        if i % 500 == 0:
            jobs.progress(f"Aufnahmezeit prüfen {i}/{len(rows)}")
            db.executemany("UPDATE photos SET dated=? WHERE id=?", upd); upd = []
    db.executemany("UPDATE photos SET dated=? WHERE id=?", upd)


def _store(batch):
    batch = [b if len(b) > 6 else (*b, 1) for b in batch]
    if batch:
        db.executemany(
            "INSERT INTO photos(path,mtime,size,taken_ts,lat,lng,dated) VALUES(?,?,?,?,?,?,?) "
            "ON CONFLICT(path) DO UPDATE SET mtime=excluded.mtime,size=excluded.size,dated=excluded.dated,"
            "fp=NULL,taken_ts=excluded.taken_ts+COALESCE(offset_s,0),lat=excluded.lat,lng=excluded.lng,tour_id=CASE WHEN manual=1 THEN tour_id ELSE NULL END", batch)


ASSIGN_VERSION = "v2"
FAR_KM = 10.0                 # Foto mit GPS weiter als das von der Strecke entfernt: gehört nicht zu dieser Tour
_PC = {}


def track_pts(tid):
    """Streckenpunkte [(lat, lng, sekunden_seit_start oder None)] aus dem Cache der Touren (None = keine Strecke vorhanden)."""
    from . import routes
    f = routes.path_full(tid)
    try:
        m = f.stat().st_mtime
    except OSError:
        return None
    key = str(f)
    c = _PC.get(key)
    if c and c[0] == m:
        return c[1]
    pts = [(p[0], p[1], (p[3] / 1000.0) if len(p) > 3 and p[3] is not None else None) for p in (routes.load(tid) or [])]
    if len(_PC) > 500:
        _PC.clear()
    _PC[key] = (m, pts)
    return pts


def dist_to_track(la, lo, pts):
    """Kürzester Abstand (km) eines Punktes zur Strecke (Näherung über die gespeicherten Streckenpunkte)."""
    from math import cos, radians
    if not pts:
        return None
    k = cos(radians(la))
    best = min((p[0] - la) ** 2 + ((p[1] - lo) * k) ** 2 for p in pts)
    return best ** 0.5 * 111.32


def _assign_sig(margin, tours):
    import hashlib
    h = hashlib.md5(repr((ASSIGN_VERSION, margin, [(t["id"], t["start_ts"], t["end_ts"]) for t in tours])).encode()).hexdigest()
    r = db.one("SELECT COUNT(*) n, COALESCE(SUM(taken_ts),0) s, COALESCE(SUM(COALESCE(manual,0)),0) m, COALESCE(SUM(COALESCE(dated,1)),0) d, "
               "COALESCE(SUM(tour_id IS NOT NULL),0) a FROM photos")
    pr = db.one("SELECT COUNT(*) n FROM photo_pref")["n"]
    return f"{h}|{r['n']}|{r['s']}|{r['m']}|{r['d']}|{r['a']}|{pr}"


def pick_tour(ts, la, lo, cands):
    """Wählt aus mehreren in Frage kommenden Touren die passendste: zuerst nach Aufnahmeort (Abstand zur Strecke, falls das Foto
    GPS hat), dann nach Zeit (innerhalb der Aufzeichnung vor Toleranzbereich, kleinster Abstand, kürzere Tour).
    cands: [dict(id,start,end,dur)]. Gibt (tour_id oder None, abstand_km oder None) zurück."""
    sc = []
    for w in cands:
        gap = 0 if w["start"] <= ts <= w["end"] else min(abs(ts - w["start"]), abs(ts - w["end"]))
        d = None
        if la is not None and lo is not None:
            d = dist_to_track(la, lo, track_pts(w["id"]))
        sc.append((w, gap, d))
    known = [x for x in sc if x[2] is not None]
    pool = sc
    if len(known) >= 2:
        dm = min(x[2] for x in known)
        pool = [x for x in known if x[2] <= dm + 1.0]
    w, gap, d = min(pool, key=lambda x: (x[1], x[0]["dur"], x[0]["start"]))
    if d is not None and d > FAR_KM:
        return None, d
    return w["id"], d


def assign_all(force=False):
    """Fotos den Touren zuordnen: nach Aufnahmezeit (mit Toleranz vor/nach der Tour); bei mehreren möglichen Touren und
    Foto-GPS entscheidet der Abstand zur Strecke, ein Foto weit weg von der Strecke wird nicht zugeordnet. Ändert sich nichts
    (gleiche Touren, Fotos, Einstellungen), wird die teure Neuberechnung übersprungen."""
    margin = db.get_int("photo_margin_min", 30) * 60
    tours = db.query("SELECT id,start_ts,end_ts FROM tours WHERE start_ts IS NOT NULL ORDER BY start_ts")
    sig = _assign_sig(margin, tours)
    if not force and db.get("assign_sig") == sig:
        return
    wins = sorted(({"id": t["id"], "start": t["start_ts"], "end": (t["end_ts"] or t["start_ts"]),
                    "a": t["start_ts"] - margin, "b": (t["end_ts"] or t["start_ts"]) + margin,
                    "dur": (t["end_ts"] or t["start_ts"]) - t["start_ts"]} for t in tours), key=lambda w: w["a"])
    ph = db.query("SELECT id,taken_ts,lat,lng FROM photos WHERE COALESCE(manual,0)=0 AND COALESCE(dated,1)=1 ORDER BY taken_ts")
    upd, active, i, far = [], [], 0, 0
    for p in ph:
        ts = p["taken_ts"]
        while i < len(wins) and wins[i]["a"] <= ts:
            active.append(wins[i]); i += 1
        active = [w for w in active if w["b"] >= ts]
        if not active:
            continue
        tid, d = pick_tour(ts, p["lat"], p["lng"], active)
        if tid is None:
            far += 1
            continue
        upd.append((tid, p["id"]))
    old = {r["id"]: r["tour_id"] for r in db.query("SELECT id,tour_id FROM photos")}
    with db.cur() as c:       # alles in einer Transaktion: andere Anfragen sehen nie den Zwischenstand „nichts zugeordnet“
        c.execute("UPDATE photos SET tour_id=NULL WHERE COALESCE(manual,0)=0")
        c.executemany("UPDATE photos SET tour_id=? WHERE id=?", upd)
        c.execute("UPDATE photos SET tour_id=(SELECT tour_id FROM photo_pref WHERE photo_pref.path=photos.path) "
                  "WHERE COALESCE(manual,0)=0 AND path IN (SELECT path FROM photo_pref) AND (SELECT tour_id FROM photo_pref WHERE photo_pref.path=photos.path) IN (SELECT id FROM tours)")
    r = db.one("SELECT COUNT(*) n FROM photos WHERE tour_id IS NOT NULL")
    db.put("assign_sig", _assign_sig(margin, tours))
    changed = set()
    for x in db.query("SELECT id,tour_id FROM photos"):
        if old.get(x["id"], "-") != x["tour_id"]:
            changed |= {old.get(x["id"]), x["tour_id"]}
    warm_strip_bg(changed, metrics=len(changed - {None}) <= 5)     # 3.51.0: Foto-Streifen der betroffenen Touren vorab erzeugen
    log(f"Fotos: {r['n']} einer Tour zugeordnet" + (f", {far} wegen großer Entfernung zur Strecke nicht" if far else ""))


def gps_offset(points, pts, start, radius_km=0.25, max_h=14):
    """Zeitversatz zwischen Kamerauhr und Strecke aus dem Aufnahmeort bestimmen.
    points: [(taken_ts, lat, lng)] von Fotos mit GPS; pts: Streckenpunkte mit Zeit; start: Starttime der Tour (UTC-Sekunden).
    Jedes Foto 'stimmt' für alle Zeitpunkte, zu denen die Strecke in radius_km an seinem Ort vorbeikam; der Versatz mit den meisten
    Stimmen (Minutenraster) gewinnt. Gibt (delta_s, stimmen, fotos_mit_treffer) oder None zurück."""
    from math import cos, radians
    tp = [p for p in (pts or []) if p[2] is not None]
    if not tp or not points:
        return None
    if len(points) > 150:
        step = len(points) / 150
        points = [points[int(k * step)] for k in range(150)]
    votes, hit = {}, 0
    r2 = (radius_km / 111.32) ** 2
    for ts, la, lo in points:
        k = cos(radians(la)); mine = set()
        for p in tp:
            if (p[0] - la) ** 2 + ((p[1] - lo) * k) ** 2 <= r2:
                dl = (start + p[2]) - ts
                if abs(dl) <= max_h * 3600:
                    mine.add(int(round(dl / 60.0)))
        if mine:
            hit += 1
            for m in mine:
                votes[m] = votes.get(m, 0) + 1
    if not votes:
        return None
    sm = {m: sum(votes.get(m + j, 0) for j in range(-2, 3)) for m in votes}
    best = max(sm, key=lambda m: (sm[m], -abs(m)))
    near = [m for m in votes if abs(m - best) <= 2]
    centre = sum(m * votes[m] for m in near) / max(1, sum(votes[m] for m in near))
    return int(round(centre * 60)), min(sm[best], hit), hit


def suggest_offset(tour_id):
    """Passt die Kamerazeit der Fotos zu dieser Strecke? Vergleicht den Aufnahmeort der Fotos mit der Position der Strecke zur
    Aufnahmezeit. Ergebnis: {ok, delta_s, n, of, ids}."""
    t = db.one("SELECT id,start_ts,end_ts FROM tours WHERE id=?", (str(tour_id),))
    if not t:
        raise KeyError(tour_id)
    pts = track_pts(t["id"])
    if not pts or all(p[2] is None for p in pts):
        return {"ok": False, "reason": "Zu dieser Tour gibt es keine Strecke mit Zeitangaben."}
    end = t["end_ts"] or t["start_ts"]
    rows = db.query("SELECT id,taken_ts,lat,lng,tour_id,COALESCE(manual,0) m FROM photos WHERE lat IS NOT NULL AND lng IS NOT NULL AND COALESCE(dated,1)=1 "
                    "AND taken_ts BETWEEN ? AND ? AND (tour_id IS NULL OR tour_id=?) ORDER BY taken_ts", (t["start_ts"] - 14 * 3600, end + 14 * 3600, t["id"]))
    rows = [r for r in rows if not (r["m"] == 2)]
    if len(rows) < 3:
        return {"ok": False, "reason": "Zu wenige Fotos mit Aufnahmeort (mindestens 3) in der Nähe dieser Tour."}
    res = gps_offset([(r["taken_ts"], r["lat"], r["lng"]) for r in rows], pts, t["start_ts"])
    if not res:
        return {"ok": False, "reason": "Die Fotos wurden nicht in der Nähe der Strecke aufgenommen."}
    delta, n, hit = res
    if n < 3 or n < 0.5 * hit:
        return {"ok": False, "reason": "Kein eindeutiger Zeitversatz zu finden (die Fotos passen zu mehreren Zeitpunkten der Strecke)."}
    return {"ok": True, "delta_s": delta, "aligned": abs(delta) <= 120, "n": n, "of": len(rows), "ids": [r["id"] for r in rows]}


def clock_check(days=90, limit=30, min_s=600):
    """Touren der letzten Zeit, deren Foto-Zeiten nach dem Aufnahmeort um mehr als min_s von der Strecke abweichen (Kamerauhr falsch)."""
    import json
    try:
        ignore = set(json.loads(db.get("clock_ignore") or "[]"))
    except ValueError:
        ignore = set()
    since = int(time.time()) - days * 86400
    out = []
    tours = db.query("SELECT t.id,t.name,t.start_ts FROM tours t WHERE t.start_ts>=? AND (SELECT COUNT(*) FROM photos p WHERE p.lat IS NOT NULL AND p.taken_ts BETWEEN t.start_ts-50400 AND COALESCE(t.end_ts,t.start_ts)+50400)>=3 "
                     "ORDER BY t.start_ts DESC LIMIT ?", (since, limit))
    for t in tours:
        if t["id"] in ignore:
            continue
        try:
            r = suggest_offset(t["id"])
        except Exception:  # noqa
            continue
        if r.get("ok") and abs(r["delta_s"]) >= min_s:
            out.append({"tour_id": t["id"], "name": t["name"], "start_ts": t["start_ts"], "delta_s": r["delta_s"], "n": r["n"], "of": r["of"], "ids": r["ids"]})
    return out


def apply_offset(tour_id, delta_s, ids):
    """Zeitversatz auf die Fotos anwenden, die für den Abgleich genutzt wurden, plus Fotos dazwischen/daneben (Zeitraum ±30 Min.),
    und diese fest der Tour zuordnen."""
    t = db.one("SELECT id FROM tours WHERE id=?", (str(tour_id),))
    if not t:
        raise KeyError(tour_id)
    delta_s = int(delta_s)
    if abs(delta_s) > 14 * 3600 + 600:
        raise ValueError("Zeitversatz unplausibel groß")
    ids = [int(i) for i in ids or []]
    if not ids:
        raise ValueError("Keine Fotos")
    q = ",".join("?" * len(ids))
    r = db.one(f"SELECT MIN(taken_ts) a, MAX(taken_ts) b FROM photos WHERE id IN ({q})", ids)
    rows = db.query("SELECT id FROM photos WHERE taken_ts BETWEEN ? AND ? AND (tour_id IS NULL OR tour_id=? OR id IN (%s)) AND COALESCE(manual,0)!=2" % q,
                    (r["a"] - 1800, r["b"] + 1800, str(tour_id), *ids))
    tgt = sorted({x["id"] for x in rows} | set(ids))
    for i in range(0, len(tgt), 500):
        part = tgt[i:i + 500]
        db.execute(f"UPDATE photos SET taken_ts=taken_ts+?, offset_s=COALESCE(offset_s,0)+?, tour_id=?, manual=1 WHERE id IN ({','.join('?' * len(part))})",
                   (delta_s, delta_s, str(tour_id), *part))
    assign_all()
    return {"shifted": len(tgt), "delta_s": delta_s}


def delete_photos(ids):
    """Löscht Fotos aus der Bibliothek (nur die App-Kopie im Fotoordner – nie Originale) und merkt sie, damit sie beim nächsten
    Import nicht wieder auftauchen."""
    ids = [int(i) for i in ids]
    lib = config.LIB_DIR.resolve()
    n = files = 0
    for i in range(0, len(ids), 400):
        chunk = ids[i:i + 400]
        rows = db.query("SELECT id,path FROM photos WHERE id IN (%s)" % ",".join("?" * len(chunk)), tuple(chunk))
        for r in rows:
            try:
                f = os.path.realpath(r["path"])
                if lib in __import__("pathlib").Path(f).parents:
                    rel = os.path.splitext(os.path.relpath(f, lib))[0].replace(os.sep, "/")
                    db.execute("INSERT OR REPLACE INTO photo_deleted(rel,ts) VALUES(?,?)", (rel, int(time.time())))
                    if os.path.exists(f):
                        os.remove(f); files += 1
            except OSError:
                pass
            db.execute("DELETE FROM photo_pref WHERE path=?", (r["path"],))
            db.execute("DELETE FROM photo_comments WHERE photo_id=?", (r["id"],))
            db.execute("DELETE FROM photo_src WHERE photo_id=?", (r["id"],))         # 3.57.0: Herkunft aus dem Tagebuch
            db.execute("DELETE FROM photos WHERE id=?", (r["id"],))
            n += 1
    log(f"Fotos: {n} gelöscht")
    return n


def comments_aufraeumen():
    """Kommentare zu Fotos, die es nicht mehr gibt (3.93.0: beim Entfernen doppelter oder verschwundener Fotos blieben sie sonst übrig)."""
    db.execute("DELETE FROM photo_comments WHERE photo_id NOT IN (SELECT id FROM photos)")


def assign_manual(ids, tour_id, shift=False, minutes_after_start=0, scope="selected"):
    """Fotos fest einer Tour zuordnen. Optional: Zeitversatz aus dem ersten (frühesten) gewählten Foto bestimmen
    (Foto = Tourstart + Minuten) und auf selected / day (gleicher Aufnahmetag) / unassigned anwenden."""
    ids = [int(i) for i in ids]
    if not ids:
        raise ValueError("Keine Fotos gewählt")
    t = db.one("SELECT id,start_ts FROM tours WHERE id=?", (str(tour_id),))
    if not t:
        raise KeyError(tour_id)
    q = ",".join("?" * len(ids))
    first = db.one(f"SELECT id,taken_ts FROM photos WHERE id IN ({q}) ORDER BY taken_ts LIMIT 1", ids)
    if not first:
        raise KeyError("photo")
    offset, n_shift = 0, 0
    if shift:
        offset = int(t["start_ts"] + float(minutes_after_start) * 60 - first["taken_ts"])
        if scope == "day":
            from .gpxtools import TZ
            from datetime import datetime
            d = datetime.fromtimestamp(first["taken_ts"], tz=TZ).replace(hour=0, minute=0, second=0, microsecond=0)
            a = int(d.timestamp()); b = a + 86400
            rows = db.query("SELECT id FROM photos WHERE taken_ts>=? AND taken_ts<?", (a, b))
        elif scope == "unassigned":
            rows = db.query("SELECT id FROM photos WHERE tour_id IS NULL AND COALESCE(manual,0)=0")
        else:
            rows = []
        tgt = sorted({r["id"] for r in rows} | set(ids))
        n_shift = len(tgt)
        for i in range(0, len(tgt), 500):
            part = tgt[i:i + 500]
            db.execute(f"UPDATE photos SET taken_ts=taken_ts+?, offset_s=COALESCE(offset_s,0)+? WHERE id IN ({','.join('?' * len(part))})",
                       (offset, offset, *part))
    prev = {r["tour_id"] for r in db.query(f"SELECT DISTINCT tour_id FROM photos WHERE id IN ({q})", ids)}
    db.execute(f"UPDATE photos SET tour_id=?, manual=1 WHERE id IN ({q})", (str(tour_id), *ids))
    assign_all()
    warm_strip_bg(prev | {str(tour_id)}, metrics=True)
    return {"offset_s": offset, "shifted": n_shift, "assigned": len(ids)}


def shift_photos(tour_id, delta_s, scope="tour", reset=False):
    """Zeitverschiebung für die Fotos einer Tour („Perlenkette“): alle Fotos der Tour wandern um denselben Betrag,
    ihre Abstände zueinander bleiben. scope='day': zusätzlich alle anderen Fotos desselben Aufnahmetags
    (Kamerauhr ging für den ganzen Tag falsch). reset=True nimmt jede frühere Verschiebung dieser Fotos zurück."""
    t = db.one("SELECT id FROM tours WHERE id=?", (str(tour_id),))
    if not t:
        raise KeyError(tour_id)
    delta_s = int(delta_s)
    if abs(delta_s) > 400 * 86400:
        raise ValueError("Zeitversatz unplausibel groß")
    own = [r["id"] for r in db.query("SELECT id FROM photos WHERE tour_id=?", (str(tour_id),))]
    if not own:
        raise ValueError("Diese Tour hat keine Fotos")
    ids = set(own)
    if scope == "day":
        from datetime import datetime
        from .gpxtools import TZ
        q = ",".join("?" * len(own))
        for r in db.query(f"SELECT DISTINCT taken_ts FROM photos WHERE id IN ({q})", own):
            d = datetime.fromtimestamp(r["taken_ts"], tz=TZ).replace(hour=0, minute=0, second=0, microsecond=0)
            a = int(d.timestamp())
            ids |= {x["id"] for x in db.query("SELECT id FROM photos WHERE taken_ts>=? AND taken_ts<? AND (tour_id IS NULL OR tour_id=?)", (a, a + 86400, str(tour_id)))}
    ids = sorted(ids)
    for i in range(0, len(ids), 500):
        part = ids[i:i + 500]
        q = ",".join("?" * len(part))
        if reset:
            db.execute(f"UPDATE photos SET taken_ts=taken_ts-COALESCE(offset_s,0), offset_s=0 WHERE id IN ({q})", part)
        else:
            db.execute(f"UPDATE photos SET taken_ts=taken_ts+?, offset_s=COALESCE(offset_s,0)+? WHERE id IN ({q})", (delta_s, delta_s, *part))
    q = ",".join("?" * len(own))
    prev = {r["tour_id"] for r in db.query(f"SELECT DISTINCT tour_id FROM photos WHERE id IN ({q})", own)}
    db.execute(f"UPDATE photos SET tour_id=?, manual=1 WHERE id IN ({q})", (str(tour_id), *own))
    assign_all()
    warm_strip_bg(prev | {str(tour_id)}, metrics=True)
    return {"shifted": len(ids), "delta_s": 0 if reset else delta_s}


def unassign_manual(ids, reset_time=False, exclude=False):
    ids = [int(i) for i in ids]
    q = ",".join("?" * len(ids))
    prev = {r["tour_id"] for r in db.query(f"SELECT DISTINCT tour_id FROM photos WHERE id IN ({q})", ids)}
    if reset_time:
        db.execute(f"UPDATE photos SET taken_ts=taken_ts-COALESCE(offset_s,0), offset_s=0 WHERE id IN ({q})", ids)
    db.execute(f"UPDATE photos SET manual=?, tour_id=NULL WHERE id IN ({q})", (2 if exclude else 0, *ids))
    assign_all()
    warm_strip_bg(prev, metrics=True)


def thumb(photo_id, size):
    r = db.one("SELECT path,mtime FROM photos WHERE id=?", (photo_id,))
    if not r or not os.path.exists(r["path"]):
        return None
    key = hashlib.sha1(f"{r['path']}|{r['mtime']}|{size}".encode()).hexdigest()
    out = config.CACHE_DIR / "thumb" / key[:2] / f"{key}.jpg"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(r["path"]) as im:
            try:
                im.draft("RGB", (size * 2, size * 2))  # JPEG: schnelles Verkleinern beim Dekodieren
            except Exception:  # noqa
                pass
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((size, size), Image.LANCZOS)
            tmp = out.with_name(f"{out.stem}.{os.getpid()}-{threading.get_ident()}.tmp")    # 3.51.0: eigener Name je Thread (Hintergrund und Anfrage gleichzeitig)
            im.save(tmp, "JPEG", quality=82)
            tmp.replace(out)
    return out


def warm_thumbs(sizes=(STRIP_SIZE, 400, 500), stop=None):
    """Fehlende Vorschaubilder der Übersicht im Hintergrund erzeugen (gedrosselt), damit der erste Seitenaufruf nicht darauf wartet.
    3.51.0: zuerst die Foto-Streifen der Tourseiten (neueste Touren zuerst), dann alle übrigen Vorschaubilder.
    3.52.0: noch davor die Titelfotos der Tourenliste (ein Bild je Tour, neueste Touren zuerst).
    3.54.0: danach die großen Bilder des Kopfbereichs der Übersicht (warm_home, höchstens HOME_TOURS Bilder)."""
    import time as _t
    try:
        os.nice(10)                       # nur dieser Thread (Linux); Fehler anderswo ignorieren
    except Exception:  # noqa
        pass
    if warm_covers(stop) is None:
        return 0
    if warm_home(stop) is None:
        return 0
    for t in db.query("SELECT DISTINCT p.tour_id FROM photos p JOIN tours t ON t.id=p.tour_id ORDER BY t.start_ts DESC"):
        try:
            warm_strip(t["tour_id"])
        except Exception:  # noqa
            pass
        _t.sleep(0.01)
        if stop and stop():
            return 0
    n = 0
    for r in db.query("SELECT id FROM photos WHERE tour_id IS NOT NULL ORDER BY taken_ts DESC"):
        for sz in sizes:
            try:
                thumb(r["id"], sz)
            except Exception:  # noqa
                pass
        n += 1
        _t.sleep(0.03)
        if stop and stop():
            break
    return n


def ver(path, mtime, size):
    """3.51.0: Version eines Fotos für die Bildadresse (&v=…): ändert sich mit Benutzer, Datei (Pfad), Änderungszeit und Größe.
    Eine neue Datei, eine ersetzte oder anders bearbeitete Datei, ein anderer Server oder ein anderer Benutzer ergeben eine andere Adresse."""
    return hashlib.sha1(f"{ctx.uid() or ''}|{path}|{mtime}|{size}".encode()).hexdigest()[:12]


def ver_of(photo_id):
    r = db.one("SELECT path,mtime,size FROM photos WHERE id=?", (photo_id,))
    return ver(r["path"], r["mtime"], r["size"]) if r else None


def respond(request, path, immutable=False):
    """Bilddatei mit ETag ausliefern. Ohne Version in der Adresse fragt der Browser jedes Mal nach (304, wenn unverändert) –
    so zeigt er nie Bilder eines früheren Servers unter derselben Adresse. 3.51.0: Mit passender Version (immutable=True)
    darf er das Bild ein Jahr behalten, ohne nachzufragen; ändert sich die Datei, ändert sich die Adresse. Immer „private“
    (nur der Browser des angemeldeten Benutzers, nie ein gemeinsamer Zwischenspeicher)."""
    from fastapi.responses import FileResponse, Response
    st = os.stat(path)
    etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
    h = {"Cache-Control": "private, max-age=31536000, immutable" if immutable else "private, no-cache", "ETag": etag}
    if etag in (request.headers.get("if-none-match") or ""):
        return Response(status_code=304, headers=h)
    return FileResponse(path, media_type="image/jpeg", headers=h)


def compress(src, dst, max_side=None, quality=None):
    """Verkleinert ein Foto für die Bildschirmdarstellung (EXIF-Zeit/GPS bleiben erhalten)."""
    max_side = max_side or db.get_int("photo_max_side", 2200)
    quality = quality or db.get_int("photo_quality", 82)
    with Image.open(src) as im:
        try:
            im.draft("RGB", (max_side * 2, max_side * 2))
        except Exception:  # noqa
            pass
        ex = im.getexif()
        try:
            ex.get_ifd(0x8769); ex.get_ifd(0x8825)
        except Exception:  # noqa
            pass
        im = ImageOps.exif_transpose(im)
        ex[0x0112] = 1
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side), Image.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_suffix(".tmp")
        im.save(tmp, "JPEG", quality=quality, optimize=True, exif=ex.tobytes())
        os.utime(tmp, (os.stat(src).st_atime, os.stat(src).st_mtime))
        tmp.replace(dst)


def import_from(root=None, dst_root=None):
    """Kopiert Fotos aus dem Originalordner komprimiert in die App-Bibliothek (nur neue/geänderte)."""
    root = root or config.PHOTOS_DIR
    dst_root = dst_root or config.LIB_DIR
    if not root.exists():
        raise RuntimeError(f"Quellordner {root} nicht gefunden. Server: SMB-Freigabe eingebunden? Mac-Version: Ordner mit der Umgebungsvariable MT_FOTOS angeben, oder in der Verwaltung „Ordner auswählen und hochladen …“ benutzen.")
    done = skipped = failed = notrack = 0
    wins = track_windows() if only_tracked() else None
    gone = {r["rel"] for r in db.query("SELECT rel FROM photo_deleted")}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in sorted(fn):
            if f.startswith(".") or os.path.splitext(f)[1].lower() not in EXTS:
                continue
            src = os.path.join(dp, f)
            rel = os.path.relpath(src, root)
            dst = dst_root / (os.path.splitext(rel)[0] + ".jpg")
            if os.path.splitext(rel)[0].replace(os.sep, "/") in gone:
                skipped += 1; continue
            try:
                if dst.exists() and dst.stat().st_mtime >= os.stat(src).st_mtime - 2:
                    skipped += 1; continue
                if wins is not None and not in_track(read_meta(src)[0], wins):
                    notrack += 1; continue      # keine GPS-Strecke zu diesem Foto -> nicht übernehmen
                compress(src, dst)
                done += 1
            except Exception as e:  # noqa
                failed += 1
                if failed <= 5:
                    log(f"  {rel}: {e}")
            if (done + skipped + failed) % 50 == 0:
                jobs.progress(f"{done} übernommen, {skipped} vorhanden, {failed} Fehler")
    log(f"Fotos übernommen: {done} neu, {skipped} schon vorhanden, {notrack} ohne passende Strecke übersprungen, {failed} Fehler")
    return done


def _hav(a, b, c, d):
    from math import asin, cos, radians, sin, sqrt
    p = radians(c - a); q = radians(d - b)
    h = sin(p / 2) ** 2 + cos(radians(a)) * cos(radians(c)) * sin(q / 2) ** 2
    return 12742 * asin(sqrt(h))


def plan(items, only_tour=None):
    """Prüft vor dem Import je Aufnahmetag, welche Tour zu den Fotos passt.
    items: [{k, t:'JJJJ:MM:TT hh:mm:ss', lat?, lng?}] -> Tage mit Status 'ok' (eindeutig) oder 'ask' (nicht eindeutig) und Vorschlägen.
    Vorschläge: nach Uhrzeit, mit ganzstündiger Zeitverschiebung (Kamera nicht auf Ortszeit) und mit minutengenauer Verschiebung,
    die aus dem Aufnahmeort der Fotos berechnet wird (Kamerauhr falsch gestellt). only_tour: alle Fotos zu genau dieser Tour."""
    from datetime import datetime
    m = db.get_int("photo_margin_min", 30) * 60
    tours = db.query("SELECT id,name,start_ts,end_ts,lat,lng,dist_m FROM tours WHERE start_ts IS NOT NULL")
    if only_tour:
        tours = [t for t in tours if t["id"] == str(only_tour)]
    days = {}
    for it in items:
        ts = _raw_ts(it.get("t"), it.get("o") or None)
        if ts is not None:
            days.setdefault(it["t"][:10].replace(":", "-"), []).append((it, ts))
    by_id = {t["id"]: t for t in tours}
    out = []
    for day, lst in sorted(days.items()):
        gps = [(ts, i["lat"], i["lng"]) for i, ts in lst if i.get("lat") is not None and i.get("lng") is not None]
        sample = gps[::max(1, len(gps) // 30)] if gps else []

        def dist(t, _c={}):
            if t["id"] in _c:
                return _c[t["id"]]
            d = None
            pts = track_pts(t["id"]) if sample else None
            if pts:
                ds = sorted(dist_to_track(la, lo, pts) for _, la, lo in sample)
                d = ds[len(ds) // 2]
            elif sample and t["lat"] is not None and t["lng"] is not None:
                ds = sorted(_hav(la, lo, t["lat"], t["lng"]) for _, la, lo in sample)
                d = ds[len(ds) // 2]
            _c[t["id"]] = d
            return d

        def match(shift):
            cnt, overlap = {}, 0
            for _, ts in lst:
                hit = [t for t in tours if t["start_ts"] - m <= ts + shift <= (t["end_ts"] or t["start_ts"]) + m]
                overlap += len(hit) > 1
                for t in hit:
                    cnt[t["id"]] = cnt.get(t["id"], 0) + 1
            return cnt, overlap
        base, overlap = match(0)
        far = bool(base) and bool(sample) and all((dist(by_id[i]) or 0) > FAR_KM for i in base)
        row = {"day": day, "n": len(lst), "keys": [i["k"] for i, _ in lst], "matched": sum(base.values()), "status": "ok", "options": [], "gps": len(gps),
               "names": [by_id[i]["name"] for i in base], "tour_ids": sorted(base, key=lambda i: -base[i])}
        row["single"] = len(base) == 1
        if not only_tour and base and not overlap and not far and row["matched"] >= max(1, 0.6 * len(lst)):
            out.append(row); continue
        row["status"] = "ask"
        row["reason"] = ("alle Fotos dieses Tages zu dieser Tour" if only_tour else
                         "überlappende Touren" if overlap else "Aufnahmeort passt nicht zur Tour" if far else
                         f"{len(lst) - row['matched']} von {len(lst)} Fotos liegen außerhalb der Aufzeichnung" if base else "keine Tour zur Aufnahmezeit")
        cands = {}

        def add(t, shift_s, n, extra=None, score=0.0):
            dk = dist(t)
            if dk is not None and dk > 300:
                score -= 5
            o = {"tour": t["id"], "name": t["name"], "start": datetime.fromtimestamp(t["start_ts"], TZ).strftime("%d.%m.%Y %H:%M"),
                 "km": round((t["dist_m"] or 0) / 1000, 1), "shift_s": int(shift_s), "shift_h": round(shift_s / 3600, 2) if shift_s % 3600 else int(shift_s // 3600),
                 "matched": n, "dist_km": round(dk, 1) if dk is not None else None, "score": score - (dk / 50 if dk is not None else 0)}
            o.update(extra or {})
            cands[(t["id"], int(shift_s))] = o
        for h in range(-12, 13):
            cnt, _ = match(h * 3600)
            for tid, n in cnt.items():
                add(by_id[tid], h * 3600, n, score=n / len(lst) * 10 - abs(h) * 0.05)
        d0 = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=TZ).timestamp()
        for t in tours:
            near_day = only_tour or d0 - 3 * 3600 <= t["start_ts"] < d0 + 27 * 3600
            if near_day and (t["id"], 0) not in cands:      # Tour am selben Tag, Fotos aber vor Start/nach Ende (Uhr zu spät gestartet o. ä.)
                gaps = [max(t["start_ts"] - ts, ts - (t["end_ts"] or t["start_ts"]), 0) for _, ts in lst]
                add(t, 0, sum(g == 0 for g in gaps), {"gap_min": round(min(gaps) / 60)}, 4 - min(gaps) / 3600)
            if gps and (only_tour or d0 - 14 * 3600 <= t["start_ts"] < d0 + 38 * 3600):      # Kamerauhr falsch: Zeitversatz aus dem Aufnahmeort
                res = gps_offset(gps, track_pts(t["id"]), t["start_ts"])
                if res and res[1] >= max(2, 0.5 * res[2]) and abs(res[0]) > 120:
                    dl = res[0]
                    n = sum(t["start_ts"] - m <= ts + dl <= (t["end_ts"] or t["start_ts"]) + m for _, ts in lst)
                    add(t, dl, n, {"by_gps": True, "gps_n": res[1]}, 12 + res[1] / max(1, res[2]))
        opts = sorted(cands.values(), key=lambda x: -x["score"])
        row["options"] = opts[:4]
        if not any(o["shift_s"] == 0 for o in row["options"]):          # ohne Zeitverschiebung immer mindestens eine Möglichkeit anbieten
            z = next((o for o in opts if o["shift_s"] == 0), None)
            if z:
                row["options"].append(z)
        out.append(row)
    return out


def with_exif_time(jpeg, taken, lat=None, lng=None, offset=None):
    """Fügt einem (vom Browser erzeugten) JPEG die Aufnahmezeit 'JJJJ:MM:TT hh:mm:ss' als EXIF hinzu."""
    import io
    import re
    import struct
    if not re.match(r"^\d{4}:\d\d:\d\d \d\d:\d\d:\d\d$", taken or "") or jpeg[:2] != b"\xff\xd8":
        return jpeg
    ex = Image.Exif()
    ex[0x0132] = taken                     # DateTime
    ex.get_ifd(0x8769)[0x9003] = taken     # DateTimeOriginal
    if offset and re.match(r"^[+-]\d\d:\d\d$", offset):
        ex.get_ifd(0x8769)[0x9011] = offset      # OffsetTimeOriginal: ohne ihn wäre die Kamerazeit nur als Ortszeit der App lesbar
        ex.get_ifd(0x8769)[0x9010] = offset
    if lat is not None and lng is not None:
        def dms(v):
            v = abs(v); d = int(v); mi = int((v - d) * 60)
            return (float(d), float(mi), round(((v - d) * 60 - mi) * 60, 3))
        g = ex.get_ifd(0x8825)
        g[1] = "N" if lat >= 0 else "S"; g[2] = dms(lat); g[3] = "E" if lng >= 0 else "W"; g[4] = dms(lng)
    payload = ex.tobytes()
    if not payload.startswith(b"Exif\x00\x00"):
        payload = b"Exif\x00\x00" + payload
    return jpeg[:2] + b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload + jpeg[2:]


def add_offset(path, offset):
    """Trägt die Zeitzone der Aufnahme („+01:00“) in die EXIF-Daten ein, wenn das Foto keine hat. Die Android-App schickt sie mit:
    ohne sie würde die Kamerazeit als Ortszeit des Servers gedeutet und ein Foto aus einer anderen Zeitzone fiele aus der Tour."""
    if not offset or not re.match(r"^[+-]\d\d:\d\d$", offset):
        return False
    try:
        with Image.open(path) as im:
            if im.format != "JPEG":
                return False
            ex = im.getexif()
            sub = ex.get_ifd(0x8769)
            if not (sub.get(0x9003) or ex.get(0x0132)) or sub.get(0x9011) or sub.get(0x9010):
                return False
            sub[0x9011] = offset
            sub[0x9010] = offset
            im.load()
            im.save(str(path) + ".tmp", "JPEG", exif=ex.tobytes(), quality=95)
        os.replace(str(path) + ".tmp", path)
        return True
    except Exception as e:  # noqa
        log(f"Zeitzone für {path}: {e}")
        try:
            os.remove(str(path) + ".tmp")
        except OSError:
            pass
        return False


# ---------- Automatische Fotoauswahl (beste Fotos einer Tour) ----------
_RATING_RES = (re.compile(rb'xmp:Rating\s*=\s*"(-?\d)"'), re.compile(rb"<xmp:Rating>\s*(-?\d)\s*</xmp:Rating>"))


def _rating_in(data):
    for rx in _RATING_RES:
        m = rx.search(data)
        if m:
            return max(-1, min(5, int(m.group(1))))
    return None


def read_rating(path):
    """Sternebewertung 0–5 (-1 = abgelehnt): Begleitdatei .xmp (Lightroom) oder eingebettetes XMP/EXIF; None = keine Angabe."""
    base = os.path.splitext(path)[0]
    for side in (base + ".xmp", base + ".XMP", path + ".xmp"):
        try:
            with open(side, "rb") as f:
                r = _rating_in(f.read(200000))
            if r is not None:
                return r
        except OSError:
            pass
    try:
        with open(path, "rb") as f:
            r = _rating_in(f.read(262144))      # XMP steht bei JPEG im Kopfbereich
        if r is not None:
            return r
        with Image.open(path) as im:
            v = im.getexif().get(0x4746)          # EXIF „Rating“
            if isinstance(v, int) and 0 <= v <= 5:
                return v
    except Exception:  # noqa
        pass
    return None


def sharpness(path):
    """Schärfemaß: Varianz des Kantenbilds eines verkleinerten Graubilds (größer = schärfer)."""
    from PIL import ImageFilter, ImageStat
    with Image.open(path) as im:
        try:
            im.draft("L", (1000, 1000))
        except Exception:  # noqa
            pass
        im = ImageOps.exif_transpose(im).convert("L")
        im.thumbnail((640, 640), Image.BILINEAR)
        return float(ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).var[0])


def ensure_metrics(rows, budget_s=40):
    """Fehlende Bewertung/Schärfe berechnen und speichern (zeitlich begrenzt)."""
    t0 = time.time()
    for r in rows:
        if r.get("rating") is not None and r.get("sharp") is not None:
            continue
        if time.time() - t0 > budget_s:
            break
        try:
            if not os.path.exists(r["path"]):
                continue
            rt = r["rating"] if r.get("rating") is not None else (read_rating(r["path"]) or 0)
            sh = r["sharp"] if r.get("sharp") is not None else sharpness(r["path"])
            db.execute("UPDATE photos SET rating=?, sharp=? WHERE id=?", (rt, sh, r["id"]))
            r["rating"], r["sharp"] = rt, sh
        except Exception:  # noqa
            continue


def pick_best(rows, n=10):
    """Aus Fotos (dicts mit taken_ts, rating, sharp) die besten n wählen: abgelehnte und unscharfe aussortieren,
    Sterne zuerst, dann Schärfe, möglichst gleichmäßig über die Tour verteilt. Ergebnis zeitlich sortiert."""
    rows = [r for r in rows if (r.get("rating") if r.get("rating") is not None else 0) >= 0]
    if len(rows) <= n:
        return sorted(rows, key=lambda r: r["taken_ts"])
    sh = sorted(r["sharp"] for r in rows if r.get("sharp") is not None)
    if len(sh) >= 5:
        med, hi = sh[len(sh) // 2], sh[int(len(sh) * 0.95) - 1]
        keep = [r for r in rows if r.get("sharp") is None or r["sharp"] >= 0.35 * med]
        rows = keep if len(keep) >= n else rows
    else:
        hi = max(sh) if sh else 1.0
    hi = max(hi, 1e-6)
    score = lambda r: (r.get("rating") or 0) * 1000 + min(r.get("sharp") or 0, hi) / hi * 500
    ts = [r["taken_ts"] for r in rows]
    gap = max(60, (max(ts) - min(ts)) / (2.5 * n))
    chosen = []
    for r in sorted(rows, key=score, reverse=True):
        if len(chosen) >= n:
            break
        if all(abs(r["taken_ts"] - c["taken_ts"]) >= gap for c in chosen):
            chosen.append(r)
    for r in sorted(rows, key=score, reverse=True):      # Rest auffüllen, falls der Mindestabstand zu streng war
        if len(chosen) >= n:
            break
        if r not in chosen:
            chosen.append(r)
    return sorted(chosen, key=lambda r: r["taken_ts"])


_STRIP_LOCK = threading.Lock()
_STRIP_Q = {}           # Benutzer -> {tour_id: mit Bewertung/Schärfe nachrechnen}
_STRIP_RUN = set()


def strip_ids(tour_id, n=STRIP_N, bg=False):
    """Die besten n Fotos einer Tour für den Foto-Streifen – schnell: nur mit schon bekannter Bewertung/Schärfe (pick_best, sonst
    gleichmäßig über die Tour verteilt). Fehlen Werte, rechnet sie (bg=True) ein Hintergrund-Thread nach; beim nächsten Aufruf zählen sie."""
    rows = db.query("SELECT id,taken_ts,rating,sharp FROM photos WHERE tour_id=? AND COALESCE(manual,0)!=2 ORDER BY taken_ts", (str(tour_id),))
    b = max(1, (len(rows) - 1).bit_length())
    rev = lambda i: int(format(i, f"0{b}b")[::-1], 2)
    rows = [rows[i] for i in sorted(range(len(rows)), key=rev)]     # gleich gute Fotos: Reihenfolge Mitte, Viertel, Achtel … – pick_best nimmt bei Gleichstand die ersten
    ids = [r["id"] for r in pick_best(rows, n)]
    if bg and any(r["rating"] is None or r["sharp"] is None for r in rows):
        warm_strip_bg([tour_id], metrics=True)        # die Bilder selbst erzeugt die Anfrage des Browsers gleich (parallel), hier nur Bewertung/Schärfe
    return ids


def warm_strip(tour_id, metrics=False):
    """Vorschaubilder des Foto-Streifens einer Tour erzeugen; mit metrics=True vorher fehlende Bewertung/Schärfe berechnen (bestimmt die Auswahl).
    3.52.0: zuerst das Titelfoto der Tourenliste (nach den Werten gewählt)."""
    if metrics:
        rows = db.query("SELECT id,path,rating,sharp FROM photos WHERE tour_id=? AND COALESCE(manual,0)!=2", (str(tour_id),))
        if any(r["rating"] is None or r["sharp"] is None for r in rows):
            ensure_metrics(rows, budget_s=120)
    c = cover_of(tour_id)
    if c:
        thumb(c, COVER_SIZE)
    for i in strip_ids(tour_id):
        thumb(i, STRIP_SIZE)


# ---------- 3.52.0: Titelfoto je Tour (Tourenliste) ----------
def cover_pick(rows):
    """Ein Titelfoto aus den Fotos einer Tour (dicts mit id, rating, sharp; zeitlich sortiert, ohne ausgeschlossene).
    Stabil: dieselben Fotos ergeben immer dasselbe Bild. Abgelehnte Fotos (Bewertung < 0) nur, wenn es keine anderen gibt; mit eigener
    Bewertung (Sterne) das bestbewertete; sonst das Foto aus der Mitte der Tour, das nicht als unscharf bekannt ist (Schärfe wie bei
    „Beste Fotos“, nur wenn für mindestens 5 Fotos bekannt). Bei Gleichstand das der Tourmitte nächste, dann das frühere.
    Fehlende Werte zählen als „unbekannt“ (nicht abgelehnt, nicht unscharf): die Wahl wartet nie auf eine Berechnung."""
    if not rows:
        return None
    n = len(rows)
    idx = list(range(n))
    ok = [i for i in idx if (rows[i].get("rating") or 0) >= 0] or idx
    best = max((rows[i].get("rating") or 0) for i in ok)
    if best > 0:
        ok = [i for i in ok if (rows[i].get("rating") or 0) == best]
    else:
        sh = sorted(rows[i]["sharp"] for i in ok if rows[i].get("sharp") is not None)
        if len(sh) >= 5:
            lim = 0.35 * sh[len(sh) // 2]
            ok = [i for i in ok if rows[i].get("sharp") is None or rows[i]["sharp"] >= lim] or ok
    mid = (n - 1) / 2
    return rows[min(ok, key=lambda i: (abs(i - mid), i))]


def cover_of(tour_id):
    rows = db.query("SELECT id,rating,sharp FROM photos WHERE tour_id=? AND COALESCE(manual,0)!=2 ORDER BY taken_ts,id", (str(tour_id),))
    r = cover_pick(rows)
    return r["id"] if r else None


def covers():
    """Titelfotos aller Touren mit einem Aufruf: {tour_id: {"id": Foto, "n": Anzahl Fotos, "v": Bildversion}} (ohne Dateipfad).
    Ein Datenbankdurchgang über die Fotos; die Bildversion nur für das gewählte Foto."""
    by = {}
    for r in db.query("SELECT id,tour_id,rating,sharp,path,mtime,size FROM photos WHERE tour_id IS NOT NULL AND COALESCE(manual,0)!=2 ORDER BY tour_id,taken_ts,id"):
        by.setdefault(r["tour_id"], []).append(r)
    out, miss = {}, []
    for t, rows in by.items():
        c = cover_pick(rows)
        out[t] = {"id": c["id"], "n": len(rows), "v": ver(c["path"], c["mtime"], c["size"])}
        if any(r["rating"] is None or r["sharp"] is None for r in rows):
            miss.append(t)
    if miss:
        _cover_metrics_bg(miss)
    return out


_COVER_ASKED = set()     # (Benutzer, Tour): fehlende Werte schon einmal nachgefordert (eine unlesbare Datei nicht bei jedem Aufruf erneut)


def _cover_metrics_bg(tids):
    """Fehlende Bewertung/Schärfe der Touren im Hintergrund nachrechnen (über den Foto-Streifen-Thread, neueste Touren zuerst);
    beim nächsten Aufruf der Liste zählen sie – die Liste wartet nie darauf."""
    u = ctx.uid()
    new = [t for t in tids if (u, t) not in _COVER_ASKED]
    if not new or os.environ.get("MT_NO_WARM") == "1":
        return
    _COVER_ASKED.update((u, t) for t in new)
    st = {r["id"]: r["start_ts"] or 0 for r in db.query("SELECT id,start_ts FROM tours")}
    warm_strip_bg(sorted(new, key=lambda t: st.get(t, 0)), metrics=True)    # die Warteschlange nimmt die zuletzt eingereihte Tour zuerst


def warm_covers(stop=None):
    """Vorschaubilder der Titelfotos (COVER_SIZE) erzeugen, neueste Touren zuerst, gedrosselt. None = abgebrochen."""
    import time as _t
    n = 0
    for t in db.query("SELECT DISTINCT p.tour_id FROM photos p JOIN tours t ON t.id=p.tour_id ORDER BY t.start_ts DESC"):
        try:
            c = cover_of(t["tour_id"])
            if c:
                thumb(c, COVER_SIZE)
                n += 1
        except Exception:  # noqa
            pass
        _t.sleep(0.01)
        if stop and stop():
            return None
    return n


HOME_SIZE = 1200        # 3.54.0: Hauptbild des Kopfbereichs der Übersicht (js/41-startseite.js HL_PX); die kleinen Bilder dort haben STRIP_SIZE
HOME_TOURS = 8          # so viele letzte Touren blättert der Kopfbereich durch


def warm_home(stop=None):
    """3.54.0: das große Bild des Kopfbereichs der Übersicht (erstes Foto der Tour, wie /api/photos?tour_id=…&limit=4) für die letzten HOME_TOURS Touren vorab erzeugen,
    gedrosselt; die kleinen Bilder daneben (STRIP_SIZE) entstehen mit den übrigen Vorschaubildern. None = abgebrochen."""
    import time as _t
    n = 0
    for t in db.query("SELECT id FROM tours ORDER BY start_ts DESC LIMIT ?", (HOME_TOURS,)):
        r = db.one("SELECT id FROM photos WHERE tour_id=? ORDER BY taken_ts LIMIT 1", (t["id"],))
        if r:
            try:
                thumb(r["id"], HOME_SIZE)
                n += 1
            except Exception:  # noqa
                pass
        _t.sleep(0.03)
        if stop and stop():
            return None
    return n


def warm_strip_bg(tour_ids, metrics=False):
    """warm_strip im Hintergrund (ein Thread je Benutzer, niedrige Priorität); Aufrufe während der Arbeit landen in der Warteschlange."""
    tids = list(dict.fromkeys(str(t) for t in tour_ids or () if t))       # 3.52.0: Reihenfolge behalten (zuletzt eingereiht = zuerst bearbeitet)
    if not tids or os.environ.get("MT_NO_WARM") == "1":
        return
    u = ctx.uid()
    with _STRIP_LOCK:
        q = _STRIP_Q.setdefault(u, {})
        for t in tids:
            q[t] = q.get(t, False) or metrics
        if u in _STRIP_RUN:
            return
        _STRIP_RUN.add(u)
    threading.Thread(target=_strip_worker, args=(u,), daemon=True, name="mt-strip").start()


def _strip_worker(u):
    try:
        os.nice(10)
    except Exception:  # noqa
        pass
    while True:
        with _STRIP_LOCK:
            q = _STRIP_Q.get(u)
            if not q:
                _STRIP_Q.pop(u, None)
                _STRIP_RUN.discard(u)
                return
            tid, m = q.popitem()
        try:
            with ctx.as_user(u):
                warm_strip(tid, m)
        except Exception:  # noqa
            pass


def best_of_tour(tour_id, n=10):
    rows = db.query("SELECT id,taken_ts,tour_id,lat,lng,path,mtime,size,rating,sharp FROM photos WHERE tour_id=? AND COALESCE(manual,0)!=2 ORDER BY taken_ts", (tour_id,))
    ensure_metrics(rows)
    out = pick_best(rows, n)
    return [{**{k: r[k] for k in ("id", "taken_ts", "tour_id", "lat", "lng", "rating", "sharp")}, "v": ver(r["path"], r["mtime"], r["size"])} for r in out], len(rows)    # 3.54.0: mit Bildversion
