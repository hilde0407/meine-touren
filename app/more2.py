"""Tags/Alben, Reisen, Sammlungen, Offline-Kacheln, Wetter- und Neuland-Auswertung, Teilen, Benachrichtigung."""
import hmac
import hashlib
from urllib.parse import parse_qs
from pathlib import Path
import json
import math
import re
import secrets
import statistics
import threading
import time
from datetime import datetime
from math import cos, floor, radians

import requests
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from . import auth, config, ctx, db, diashow_link, extras, freigabe_inhalt, gebiete, jobs, memo, more, photos, routes, rueckblick, stats
from .gpxtools import TZ

router = APIRouter()


def _ids(s):
    return [x for x in (s or "").split(",") if x][:400]


# ---------- Tags / Alben ----------
def cover_photo(tour_ids):
    """Titelfoto für eine Sammlung: das mittlere Foto (nach Aufnahmezeit) aus den zugehörigen Touren."""
    if not tour_ids:
        return None
    ph = db.query("SELECT id FROM photos WHERE tour_id IN (%s) ORDER BY taken_ts, id" % ",".join("?" * len(tour_ids)), tuple(tour_ids))
    return ph[len(ph) // 2]["id"] if ph else None


def _with_cover(r, tour_ids):
    """3.54.0: Titelfoto „photo“ und seine Bildversion „photo_v“ (für /pic/<id>?size=…&v=…; nie der Dateipfad)."""
    from . import photos
    r["photo"] = cover_photo(tour_ids)
    r["photo_v"] = photos.ver_of(r["photo"]) if r["photo"] else None
    return r


@router.get("/api/tags")
def api_tags():
    rows = db.query("SELECT x.tag AS tag, COUNT(*) AS n, ROUND(SUM(t.dist_m)/1000.0,0) AS km FROM tour_tags x JOIN tours t ON t.id=x.id GROUP BY x.tag ORDER BY n DESC, tag")
    for r in rows:
        _with_cover(r, [x["id"] for x in db.query("SELECT id FROM tour_tags WHERE tag=?", (r["tag"],))])
    return rows


@router.post("/api/tours/{tour_id}/tags")
async def api_set_tags(tour_id: str, request: Request):
    tags = []
    for x in (await request.json()).get("tags") or []:
        x = str(x).replace("|", " ").strip()[:40]
        if x and x not in tags:
            tags.append(x)
    with db.cur() as c:
        c.execute("DELETE FROM tour_tags WHERE id=?", (tour_id,))
        c.executemany("INSERT OR IGNORE INTO tour_tags(id,tag) VALUES(?,?)", [(tour_id, x) for x in tags[:20]])
    return {"tags": tags}


# ---------- Reisen ----------
def home_places(tours):
    """Orte, an denen man sich allgemein aufhält (Zuhause, Zweitwohnsitz, Stammgebiet): Gebiete von etwa 30 km, in denen sehr viele Touren
    über viele verschiedene Monate gestartet wurden. Touren dort zählen nie als Reise. Ein Urlaubsort, den man nur jährlich besucht, fällt nicht darunter."""
    try:                                                  # Heimatort von Hand eingetragen (Verwaltung): gilt statt der automatischen Erkennung
        la, lo = float(db.get("home_lat")), float(db.get("home_lng"))
        if -90 <= la <= 90 and -180 <= lo <= 180 and (la or lo):
            return [(la, lo)]
    except (TypeError, ValueError):
        pass
    pts = [(t["lat"], t["lng"], datetime.fromtimestamp(t["start_ts"], tz=TZ).strftime("%Y-%m")) for t in tours]
    cl = []                                              # [lat, lng, n, Monate]
    for la, lo, mo in pts:
        for c in cl:
            if extras._hav((c[0], c[1]), (la, lo)) <= 30000:
                c[0] += (la - c[0]) / (c[2] + 1); c[1] += (lo - c[1]) / (c[2] + 1); c[2] += 1; c[3].add(mo)
                break
        else:
            cl.append([la, lo, 1, {mo}])
    need = max(8, len(pts) // 10)
    homes = [(c[0], c[1]) for c in cl if c[2] >= need and len(c[3]) >= 8]
    if not homes:                                        # wenige Daten: wie bisher der mittlere Startort
        homes = [(statistics.median(p[0] for p in pts), statistics.median(p[1] for p in pts))]
    return homes


def build_trips():
    tours = db.query("SELECT t.*, g.state AS g_state, g.country AS g_country, g.place AS g_place, g.county AS g_county FROM tours t LEFT JOIN tour_geo g ON g.id=t.id "
                     "WHERE t.start_ts IS NOT NULL AND t.lat IS NOT NULL ORDER BY t.start_ts")
    if len(tours) < 3:
        return []
    homes = home_places(tours)
    far = lambda t: min(extras._hav(h, (t["lat"], t["lng"])) for h in homes) > 60000
    groups, cur = [], []
    day = lambda t: datetime.fromtimestamp(t["start_ts"], tz=TZ).date()
    MAXGAP, NEAR = 7, 150000          # Pausentage ohne Tour innerhalb einer Reise; „gleiches Reiseziel“ = höchstens 150 km entfernt
    for t in tours:
        if not far(t):                # eine Tour zu Hause beendet die laufende Reise
            if cur:
                groups.append(cur); cur = []
            continue
        if cur:
            gap = (day(t) - day(cur[-1])).days
            close = min(extras._hav((c["lat"], c["lng"]), (t["lat"], t["lng"])) for c in cur) <= NEAR
            if gap > 1 and not (gap <= MAXGAP and close):
                groups.append(cur); cur = []
        cur.append(t)
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        days = {day(t) for t in g}
        if len(days) < 2:             # Tagesausflüge (auch mit mehreren Aufzeichnungen) sind keine Reise
            continue
        regs = [t["g_state"] or t["g_country"] or t["g_place"] for t in g if t["g_state"] or t["g_country"] or t["g_place"]]
        reg = max(set(regs), key=regs.count) if regs else "Reise"
        geb = gebiete.trip_gebiet(g)      # 3.64.0: lieber das genaueste passende Gebiet („La Gomera“, „Lungau“) als Bundesland/Land („Kanarische Inseln“, „Salzburg“)
        if geb:
            reg = geb["name"]
        d0, d1 = min(days), max(days)
        out.append({"id": g[0]["id"], "region": reg, "area": geb["id"] if geb else None, "country": next((t["g_country"] for t in g if t["g_country"]), None), "start": d0.isoformat(), "end": d1.isoformat(),
                    "days": (d1 - d0).days + 1, "tours": [t["id"] for t in g], "km": round(sum(t["dist_m"] or 0 for t in g) / 1000, 1),
                    "up_m": round(sum(t["up_m"] or 0 for t in g)), "h": round(sum(t["dur_s"] or 0 for t in g) / 3600, 1)})
    _unique_names(out, {t["id"]: t for t in tours})
    return sorted(out, key=lambda x: x["start"], reverse=True)


TRIP_MIN_DAYS = 4      # ab so vielen Kalendertagen zählt eine Auswärtsserie als Reise (Einstellung „trip_min_days“)
MONTHS = ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sep.", "Okt.", "Nov.", "Dez."]


def _unique_names(trips, by_id):
    """Mehrere Reisen im selben Bundesland hießen alle gleich (z. B. „Hessen“): erst mit dem häufigsten Ort/Landkreis, dann mit dem Monat unterscheiden.
    Reisen bis 3 Tage gelten als Kurzreisen (Feld „short“)."""
    from collections import Counter
    for t in trips:
        t["short"] = t["days"] <= 3
        t["base_region"] = t["region"]
    for name, n in Counter(t["region"] for t in trips).items():
        if n < 2:
            continue
        same = [t for t in trips if t["region"] == name]
        for t in same:
            places = [by_id[i].get("g_place") or by_id[i].get("g_county") for i in t["tours"] if by_id.get(i)]
            places = [p for p in places if p]
            if places:
                t["region"] = f"{name} – {Counter(places).most_common(1)[0][0]}"
    for nm, m in Counter(t["region"] for t in trips).items():     # nur einmal, nachdem alle Orte ergänzt sind (sonst hängt der Monat mehrfach an)
        if m < 2:
            continue
        for t in [x for x in trips if x["region"] == nm]:
            d = datetime.fromisoformat(t["start"])
            t["region"] = f"{nm} ({MONTHS[d.month - 1]} {d.year})"


def _apply_trip_edits(trips):
    """Eigene Namen und Zeiträume über die automatisch erkannten Reisen legen (Schlüssel = ID der ersten Tour der erkannten Reise)."""
    ed = {r["id"]: r for r in db.query("SELECT * FROM trip_edit")}
    if not ed:
        return trips
    day = lambda t: datetime.fromtimestamp(t["start_ts"], tz=TZ).date().isoformat()
    allt = None
    for t in trips:
        e = ed.get(t["id"])
        t["auto_region"], t["auto_start"], t["auto_end"] = t["region"], t["start"], t["end"]
        if not e:
            continue
        t["edited"] = True
        if e["name"]:
            t["region"], t["country"] = e["name"], None
        if (e["start"] and e["start"] != t["start"]) or (e["end"] and e["end"] != t["end"]):
            d0, d1 = e["start"] or t["start"], e["end"] or t["end"]
            if allt is None:
                allt = db.query("SELECT id, start_ts, dist_m, up_m, dur_s FROM tours WHERE start_ts IS NOT NULL ORDER BY start_ts")
            g = [x for x in allt if d0 <= day(x) <= d1]
            if g:
                days = {day(x) for x in g}
                t.update(start=min(days), end=max(days), days=(datetime.fromisoformat(max(days)) - datetime.fromisoformat(min(days))).days + 1,
                         tours=[x["id"] for x in g], km=round(sum(x["dist_m"] or 0 for x in g) / 1000, 1),
                         up_m=round(sum(x["up_m"] or 0 for x in g)), h=round(sum(x["dur_s"] or 0 for x in g) / 3600, 1))
    return sorted(trips, key=lambda x: x["start"], reverse=True)


# ---------- Eigene Reisen (3.63.0) ----------
# Tabelle trip_custom(id, name, start, end, tours, created): tours = JSON-Liste der gewählten Touren; leer = alle Touren von start bis end. Eigene Reisen haben Vorrang:
# eine Tour gehört zu höchstens einer Reise, sie verschwindet aus den automatisch erkannten Reisen (die Kennung der erkannten Reise bleibt, damit Name, Zeitraum und „entfernt“ gelten);
# wird die eigene Reise gelöscht, ist die Tour wieder in der erkannten Reise. Eigene Reisen unterliegen weder der Mindestzahl an Tagen noch dem Entfernen (sie werden gelöscht).
CUSTOM_PREFIX = "eigen-"
MAX_CUSTOM_TOURS = 2000


def _day(t):
    return datetime.fromtimestamp(t["start_ts"], tz=TZ).date().isoformat()


def _trip_stats(g):
    """Felder einer Reise aus ihren Touren (Zeilen mit id, start_ts, dist_m, up_m, dur_s)."""
    days = {_day(x) for x in g}
    d0, d1 = min(days), max(days)
    return {"start": d0, "end": d1, "days": (datetime.fromisoformat(d1) - datetime.fromisoformat(d0)).days + 1, "tours": [x["id"] for x in g], "km": round(sum(x["dist_m"] or 0 for x in g) / 1000, 1),
            "up_m": round(sum(x["up_m"] or 0 for x in g)), "h": round(sum(x["dur_s"] or 0 for x in g) / 3600, 1)}


def _tours_rows(ids=None):
    if ids is None:
        return db.query("SELECT id, name, start_ts, dist_m, up_m, dur_s FROM tours WHERE start_ts IS NOT NULL ORDER BY start_ts")
    ids = list(ids)
    return db.query("SELECT id, name, start_ts, dist_m, up_m, dur_s FROM tours WHERE start_ts IS NOT NULL AND id IN (%s) ORDER BY start_ts" % ",".join("?" * len(ids)), tuple(ids)) if ids else []


def custom_trips():
    """Alle eigenen Reisen als Reise-Einträge (Touren, die es nicht mehr gibt, fallen weg; ohne Touren erscheint die Reise nicht)."""
    out = []
    for r in db.query("SELECT * FROM trip_custom ORDER BY created, id"):
        try:
            ids = json.loads(r["tours"] or "[]")
        except ValueError:
            ids = []
        if ids:
            g = _tours_rows(ids)
        else:
            g = [x for x in _tours_rows() if (not r["start"] or _day(x) >= r["start"]) and (not r["end"] or _day(x) <= r["end"])]
        if not g:
            continue
        out.append({"id": r["id"], "region": r["name"], "base_region": r["name"], "country": None, "short": False, "custom": True, "sel": bool(ids), "range_start": r["start"] or "", "range_end": r["end"] or "", **_trip_stats(g)})
    return out


def _apply_custom(trips):
    """Eigene Reisen über die erkannten legen (Vorrang bei den enthaltenen Touren, keine Doppelungen) und alles nach Beginn sortieren."""
    own = custom_trips()
    if not own:
        return trips
    taken = {i for c in own for i in c["tours"]}
    out = []
    for t in trips:
        if not taken.intersection(t["tours"]):
            out.append(t)
            continue
        rest = [i for i in t["tours"] if i not in taken]
        g = _tours_rows(rest)
        if not g:
            continue
        t.update(_trip_stats(g))
        t["trimmed"] = True
        out.append(t)
    return sorted(out + own, key=lambda x: x["start"], reverse=True)


def all_trips():
    """Alle Reisen (erkannte mit eigenen Namen/Zeiträumen, dazu die eigenen) – eine Quelle für Liste, Reise-Seite, Suche, PDF und Zählung."""
    return _apply_custom(_apply_trip_edits(build_trips()))


def _date(d, what):
    d = (d or "").strip()
    if d:
        try:
            datetime.fromisoformat(d)
        except ValueError:
            raise HTTPException(400, "Datum bitte als JJJJ-MM-TT angeben")
    return d


def _custom_clean(body, own_id=None):
    name = re.sub(r"\s+", " ", str(body.get("name") or "")).strip()[:120]
    if not name:
        raise HTTPException(400, "Bitte einen Namen für die Reise eingeben")
    d0, d1 = _date(body.get("start"), "start"), _date(body.get("end"), "end")
    if d0 and d1 and d0 > d1:
        raise HTTPException(400, "Das Ende liegt vor dem Beginn")
    ids = body.get("tours") or []
    if not isinstance(ids, list) or len(ids) > MAX_CUSTOM_TOURS:
        raise HTTPException(400, "„tours“ muss eine Liste von Touren sein")
    ids = list(dict.fromkeys(str(i) for i in ids))
    if ids:
        have = {r["id"] for r in _tours_rows(ids)}
        if len(have) != len(ids):
            raise HTTPException(400, "Eine der gewählten Touren gibt es nicht (mehr)")
        g = _tours_rows(ids)
    elif d0 and d1:
        g = [x for x in _tours_rows() if d0 <= _day(x) <= d1]
    else:
        raise HTTPException(400, "Bitte Touren wählen oder einen Zeitraum angeben")
    if not g:
        raise HTTPException(400, "In diesem Zeitraum gibt es keine Touren")
    mine = {x["id"] for x in g}
    for c in custom_trips():
        if c["id"] != own_id and mine.intersection(c["tours"]):
            t = next(x for x in g if x["id"] in c["tours"])
            raise HTTPException(400, f"Die Tour „{t['name']}“ gehört schon zur Reise „{c['region']}“")
    return name, d0, d1, ids


@router.post("/api/trips")
def api_trip_create(body: dict):
    """Eigene Reise anlegen: {name, tours: [Tour-IDs]} und/oder {start, end}; ohne Touren gehören alle Touren des Zeitraums dazu."""
    name, d0, d1, ids = _custom_clean(body)
    tid = CUSTOM_PREFIX + secrets.token_hex(4)
    db.execute("INSERT INTO trip_custom(id,name,start,end,tours,created) VALUES(?,?,?,?,?,?)", (tid, name, d0, d1, json.dumps(ids), int(time.time())))
    return {"ok": True, "id": tid}


@router.delete("/api/trips/{trip_id}")
def api_trip_delete(trip_id: str):
    """Eigene Reise löschen. Die Touren bleiben unverändert (sie gehören danach wieder zur erkannten Reise, falls es eine gibt)."""
    if not db.one("SELECT 1 x FROM trip_custom WHERE id=?", (trip_id,)):
        raise HTTPException(404, "Eigene Reise nicht gefunden")
    db.execute("DELETE FROM trip_custom WHERE id=?", (trip_id,))
    return {"ok": True}


@router.post("/api/trips/{trip_id}/edit")
def api_trip_edit(trip_id: str, body: dict):
    """Name und/oder Zeitraum einer Reise ändern. Leer lassen = automatische Werte; alles leer = zurücksetzen.
    Eigene Reise: Name (Pflicht), Zeitraum und Touren neu setzen. Der Name einer erkannten Reise bleibt nie leer (Rückfall auf den automatischen Namen); eine Reise, die nur durch ihre Bearbeitung
    sichtbar ist (unter der Mindestzahl an Tagen), bleibt es auch nach dem Zurücksetzen."""
    if db.one("SELECT 1 x FROM trip_custom WHERE id=?", (trip_id,)):
        name, d0, d1, ids = _custom_clean(body, trip_id)
        db.execute("UPDATE trip_custom SET name=?, start=?, end=?, tours=? WHERE id=?", (name, d0, d1, json.dumps(ids), trip_id))
        return {"ok": True}
    if not any(t["id"] == trip_id for t in build_trips()):
        raise HTTPException(404, "Reise nicht gefunden")
    name = (body.get("name") or "").strip()[:120]
    d0, d1 = (body.get("start") or "").strip(), (body.get("end") or "").strip()
    for d in (d0, d1):
        if d:
            try:
                datetime.fromisoformat(d)
            except ValueError:
                raise HTTPException(400, "Datum bitte als JJJJ-MM-TT angeben")
    if d0 and d1 and d0 > d1:
        raise HTTPException(400, "Das Ende liegt vor dem Beginn")
    auto = next(t for t in build_trips() if t["id"] == trip_id)
    if name == auto["region"]:
        name = ""
    if d0 == auto["start"]:
        d0 = ""
    if d1 == auto["end"]:
        d1 = ""
    keep = False
    if not (name or d0 or d1) and auto["days"] < max(2, db.get_int("trip_min_days", TRIP_MIN_DAYS)):
        name, keep = auto["region"], True                          # sonst verschwände die Reise, die nur durch ihren eigenen Namen in der Liste stand
    if name or d0 or d1:
        db.execute("INSERT OR REPLACE INTO trip_edit(id,name,start,end) VALUES(?,?,?,?)", (trip_id, name, d0, d1))
    else:
        db.execute("DELETE FROM trip_edit WHERE id=?", (trip_id,))
    return {"ok": True, "bleibt": keep}


@router.post("/api/trips/{trip_id}/hide")
def api_trip_hide(trip_id: str, body: dict):
    """Eine erkannte Reise aus der Liste entfernen (hide=true) oder wiederherstellen (hide=false). Touren bleiben unverändert."""
    if db.one("SELECT 1 x FROM trip_custom WHERE id=?", (trip_id,)):
        raise HTTPException(400, "Eine eigene Reise wird gelöscht, nicht entfernt")
    if not any(t["id"] == trip_id for t in build_trips()):
        raise HTTPException(404, "Reise nicht gefunden")
    if body.get("hide", True):
        db.execute("INSERT OR IGNORE INTO trip_hidden(id) VALUES(?)", (trip_id,))
    else:
        db.execute("DELETE FROM trip_hidden WHERE id=?", (trip_id,))
    return {"ok": True}


@router.get("/api/trips")
def api_trips(hidden: int = 0):
    hid = {r["id"] for r in db.query("SELECT id FROM trip_hidden")}
    mind = max(2, db.get_int("trip_min_days", TRIP_MIN_DAYS))
    # Nur echte Reisen: kürzere Ausflüge (z. B. Wochenende) bleiben draußen, außer man hat die Reise selbst bearbeitet oder eine eigene Reise hat ihr Touren genommen (trimmed: sie war eine Reise und bleibt es); eigene Reisen sind immer dabei
    out = [t for t in all_trips() if t.get("custom") or ((t["id"] in hid) == bool(hidden) and (t["days"] >= mind or t.get("edited") or t.get("trimmed")))]
    if hidden:
        out = [t for t in out if not t.get("custom")]
    for t in out:
        _with_cover(t, t["tours"])
    return out


@router.get("/api/collection/coords")
def api_collection_coords(ids: str):
    ts = db.query("SELECT id FROM tours WHERE id IN (%s) ORDER BY start_ts" % ",".join("?" * len(_ids(ids))), tuple(_ids(ids))) if _ids(ids) else []
    pts = []
    for t in ts:
        pts += [p for p in (routes.load(t["id"]) or []) if p and p[0] is not None and p[1] is not None]
    step = max(1, len(pts) // 3000)
    return pts[::step]


# ---------- Offline-Kacheln für eine Sammlung (bewusst klein gehalten: Nutzungsbedingungen der Kartenserver) ----------
def plan_tiles(ids, zs=(11, 12, 13, 14), cap=1500):
    from math import log, pi, tan
    tiles = set()
    for tid in ids:
        for p in routes.load(tid) or []:
            if p[0] is None:
                continue
            for z in zs:
                n = 2 ** z
                x = int((p[1] + 180) / 360 * n); y = int((1 - log(tan(radians(p[0])) + 1 / cos(radians(p[0]))) / pi) / 2 * n)
                tiles.add((z, x, y))
    return sorted(tiles, key=lambda t: (t[0], t[1], t[2]))[:cap] if len(tiles) <= cap else sorted(tiles, key=lambda t: (-abs(t[0] - 12), t[0]))[:cap]


def prefetch(ids):
    todo = [t for t in plan_tiles(ids) if not (extras.TILE_DIR / "osm" / str(t[0]) / str(t[1]) / f"{t[2]}.png").exists()]
    jobs.log(f"Offline-Karte: {len(todo)} Kacheln")
    ok = 0
    for i, (z, x, y) in enumerate(todo, 1):
        jobs.progress(f"Kacheln {i}/{len(todo)}")
        try:
            r = requests.get(extras.TILE_UP["osm"].format(z=z, x=x, y=y), headers=extras.UA, timeout=10)
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}")
            f = extras.TILE_DIR / "osm" / str(z) / str(x) / f"{y}.png"
            f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(r.content); ok += 1
        except Exception as e:  # noqa
            jobs.log(f"  Kacheln: {e} – Abbruch"); break
        time.sleep(1.0)
    jobs.log(f"Offline-Karte: {ok} Kacheln gespeichert")


@router.get("/api/tiles/plan")
def api_tiles_plan(ids: str):
    ids = _ids(ids)
    total = len(plan_tiles(ids)); todo = len([t for t in plan_tiles(ids) if not (extras.TILE_DIR / "osm" / str(t[0]) / str(t[1]) / f"{t[2]}.png").exists()])
    return {"total": total, "missing": todo}


@router.post("/api/tiles/prefetch")
async def api_tiles_prefetch(request: Request):
    ids = _ids(",".join((await request.json()).get("ids") or []))
    if not jobs.start("Offline-Karte laden", prefetch, ids):
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": True}


# ---------- Wetter-Auswertung ----------
@router.get("/api/weather/stats")
def api_weather_stats():
    rows = db.query("SELECT w.id, w.js, t.start_ts, t.sport, t.name FROM weather w JOIN tours t ON t.id=w.id")
    out = []
    for r in rows:
        try:
            w = json.loads(r["js"])
            out.append({"id": r["id"], "name": r["name"], "start_ts": r["start_ts"], "sport": r["sport"], "tmin": w["tmin"], "tmax": w["tmax"], "precip": w["precip"], "wind": w["wind"], "code": w["code"], "text": w["text"]})
        except Exception:  # noqa
            pass
    return {"rows": out, "missing": db.one("SELECT COUNT(*) n FROM tours WHERE lat IS NOT NULL AND id NOT IN (SELECT id FROM weather)")["n"]}


def weather_fill(limit=None):
    todo = db.query("SELECT * FROM tours WHERE lat IS NOT NULL AND start_ts IS NOT NULL AND id NOT IN (SELECT id FROM weather) ORDER BY start_ts DESC")
    if limit:
        todo = todo[:limit]
    ok = 0
    for i, t in enumerate(todo, 1):
        jobs.progress(f"Wetter {i}/{len(todo)}")
        try:
            w = extras.fetch_weather(t)
        except Exception as e:  # noqa
            jobs.log(f"  Wetter: {e}"); 
            if "HTTP 429" in str(e):
                break
            continue
        db.execute("INSERT OR REPLACE INTO weather(id,js,ts) VALUES(?,?,?)", (t["id"], json.dumps(w), int(time.time())))
        ok += 1
        time.sleep(0.4)
    jobs.log(f"Wetter: {ok} geladen")
    return ok


# ---------- Neuland: welcher Anteil der Strecke war neu? ----------
_NG = {"key": None, "val": None}


NEWGROUND_MAX_JUMP_M = 100_000          # 3.81.2: längere Sprünge zwischen zwei Punkten zählen nicht als gegangener Weg


def newground():
    tours = db.query("SELECT id,start_ts,dist_m FROM tours WHERE start_ts IS NOT NULL ORDER BY start_ts")
    files = sum(1 for _ in routes.D.glob("*.json")) if routes.D.exists() else 0
    key = (len(tours), files, tours[-1]["id"] if tours else None)
    if _NG["key"] == key:
        return _NG["val"]
    # seen_d = Rasterzellen früherer Touren samt der 8 Nachbarzellen (Treffer = „war schon in der Nähe“); Zelle (cy, cx) als eine Zahl, das ist schneller als ein Tupel
    seen_d, res = set(), {}
    from math import asin, sqrt, sin
    M = 1 << 22
    nb = (-M - 1, -M, -M + 1, -1, 0, 1, M - 1, M, M + 1)
    for t in tours:
        pts = [p for p in (routes.load(t["id"]) or []) if p and p[0] is not None]
        if len(pts) < 3:
            continue
        mine, total, new = set(), 0.0, 0.0
        for a, b in zip(pts, pts[1:]):
            la0, lb0 = radians(a[0]), radians(b[0]); dl, dn = lb0 - la0, radians(b[1] - a[1])
            c0 = cos(la0)
            d = 2 * 6371000 * asin(sqrt(sin(dl / 2) ** 2 + c0 * cos(lb0) * sin(dn / 2) ** 2))      # wie extras._hav
            if d <= 0 or d > NEWGROUND_MAX_JUMP_M:
                continue                                     # 3.81.2: Sprung über > 100 km = GPS-Ausreißer (kein gegangener Weg); er füllte sonst Hunderttausende Rasterzellen im Speicher
            n = max(1, int(d / 30)); seg = d / n
            for i in range(n):
                if i == 0:                                   # Anfangspunkt des Abschnitts: Breite und Kosinus sind schon bekannt
                    cy, cx = floor(a[0] / 0.0004), floor(a[1] / (0.0004 / max(0.2, c0)))
                else:
                    la, lo = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                    cy, cx = floor(la / 0.0004), floor(lo / (0.0004 / max(0.2, cos(radians(la)))))
                total += seg
                k = cy * M + cx
                if k not in seen_d:
                    new += seg
                mine.add(k)
        seen_d.update([k + o for k in mine for o in nb])          # 3.80.0: ein Aufruf statt neun je Zelle (gleiche Menge)
        if total > 0:
            res[t["id"]] = {"new_km": round(new / 1000, 2), "km": round(total / 1000, 2), "pct": round(100 * new / total)}
    years = {}
    for t in tours:
        r = res.get(t["id"])
        if r:
            y = str(datetime.fromtimestamp(t["start_ts"], tz=TZ).year)
            d = years.setdefault(y, {"new_km": 0, "km": 0}); d["new_km"] += r["new_km"]; d["km"] += r["km"]
    val = {"tours": res, "years": {y: {"new_km": round(v["new_km"], 1), "km": round(v["km"], 1)} for y, v in sorted(years.items())}}
    _NG["key"], _NG["val"] = key, val
    return val


@router.get("/api/newground")
@memo.cached
def api_newground():
    return newground()


# ---------- Teilen ----------
def _trim(pts, meters=300):
    if len(pts) < 10:
        return pts
    s, e = pts[0], pts[-1]
    out = [p for p in pts if extras._hav((s[0], s[1]), (p[0], p[1])) > meters and extras._hav((e[0], e[1]), (p[0], p[1])) > meters]
    return out if len(out) > 5 else pts[len(pts) // 4: -len(pts) // 4]


@router.post("/api/tours/{tour_id}/share")
async def api_share(tour_id: str, request: Request):
    if not db.one("SELECT 1 FROM tours WHERE id=?", (tour_id,)):
        raise HTTPException(404)
    d = await request.json()
    token = secrets.token_urlsafe(12)
    days = int(d.get("days") or 0)
    best = max(0, min(int(d.get("best") or 0), 100))
    now = int(time.time())
    blocks = None
    if d.get("blocks") is not None:                  # 3.25.0: gewählte Inhalte (Tourlink); ohne Angabe gilt der bisherige Umfang
        if d.get("show"):
            raise HTTPException(400, "Diashow-Links haben feste Inhalte")
        blocks = freigabe_inhalt.normalize(d.get("blocks"))
    photos_v = 2 if d.get("show") else ((1 if "fotos" in blocks else 0) if blocks is not None else (1 if d.get("photos") else 0))
    db.execute("INSERT INTO shares(token,tour_id,photos,trim,ts,exp,views,best,comments,blocks) VALUES(?,?,?,?,?,?,0,?,?,?)",
               (token, tour_id, photos_v, 0 if d.get("trim") is False else 1, now,
                now + days * 86400 if 0 < days <= 3650 else None, best, 1 if d.get("show") and d.get("comments") else 0, ",".join(blocks) if blocks else None))
    auth.q("INSERT OR REPLACE INTO share_index(token,uid) VALUES(?,?)", (token, ctx.uid() or ""))
    return {"token": token, "url": f"/s/{token}"}   # photos=2: Diashow-Link (Fotos + Karte, ohne Konto)


@router.post("/api/rueckblick/share")
async def api_rueckblick_share(request: Request):
    """3.26.0: Jahresrückblick (optional nur eine Sportart) als Link ohne Konto teilen; blocks = kennzahlen, rekorde, heatmap, fotos."""
    d = await request.json()
    year, sport = rueckblick.check(d.get("year"), d.get("sport") or "")
    blocks = rueckblick.normalize(d.get("blocks"))
    try:
        days = int(d.get("days") or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, "Ungültige Laufzeit")
    if days < 0 or days > 3650:
        raise HTTPException(400, "Ungültige Laufzeit")
    if "fotos" in blocks:
        rueckblick.best_photos(year, sport, measure=True)
    token = secrets.token_urlsafe(12)
    now = int(time.time())
    db.execute("INSERT INTO shares(token,tour_id,photos,trim,ts,exp,views,best,comments,blocks) VALUES(?,?,?,0,?,?,0,0,0,?)",
               (token, rueckblick.ref(year, sport), 1 if "fotos" in blocks else 0, now, now + days * 86400 if days else None, ",".join(blocks)))
    auth.q("INSERT OR REPLACE INTO share_index(token,uid) VALUES(?,?)", (token, ctx.uid() or ""))
    return {"token": token, "url": f"/s/{token}", "title": rueckblick.title(year, sport)}


@router.post("/api/diashow/share")
async def api_diashow_share(request: Request):
    """3.29.0: Diashow eines Jahres (year, optional sport) oder aller Jahre (year fehlt/0) als Link ohne Konto; days (Standard 1 = 24 Stunden), best = höchstens so viele beste Fotos."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    if not isinstance(d, dict):
        raise HTTPException(400, "Ungültige Daten")
    rng = None
    if d.get("from") or d.get("to"):                          # 3.61.5: Zeitraum (JJJJ-MM-TT, z. B. die Reise): from, to; ohne Sportart
        if d.get("year") or d.get("sport"):
            raise HTTPException(400, "Zeitraum und Jahr oder Sportart gehen nicht zusammen")
        von, bis, best = diashow_link.check_range(d.get("from"), d.get("to"), d.get("best"))
        year, sport, rng = 0, "", (von, bis)
    else:
        year, sport, best = diashow_link.check(d.get("year"), d.get("sport") or "", d.get("best"))
    try:
        days = int(d.get("days") if d.get("days") is not None else 1)
    except (TypeError, ValueError):
        raise HTTPException(400, "Ungültige Laufzeit")
    if days < 0 or days > 3650:
        raise HTTPException(400, "Ungültige Laufzeit")
    diashow_link.photo_list(year, sport, best, measure=True, rng=rng)
    token = secrets.token_urlsafe(12)
    now = int(time.time())
    db.execute("INSERT INTO shares(token,tour_id,photos,trim,ts,exp,views,best,comments,blocks,names) VALUES(?,?,2,0,?,?,0,?,0,NULL,1)",
               (token, diashow_link.range_ref(*rng) if rng else diashow_link.ref(year, sport), now, now + days * 86400 if days else None, best))
    auth.q("INSERT OR REPLACE INTO share_index(token,uid) VALUES(?,?)", (token, ctx.uid() or ""))
    return {"token": token, "url": f"/s/{token}", "title": diashow_link.title(year, sport, rng)}


@router.get("/api/tours/{tour_id}/shares")
def api_shares(tour_id: str):
    return _with_blocks(db.query("SELECT token,photos,trim,ts,exp,views,best,comments,blocks FROM shares WHERE tour_id=? ORDER BY ts DESC", (tour_id,)))


def _with_blocks(rows):
    """blocks = wirksame Inhalte (Liste, bei Diashows None), custom = Auswahl wurde ausdrücklich gespeichert."""
    out = []
    for r in rows:
        r = dict(r)
        raw = r.pop("blocks", None)
        if diashow_link.is_ds(r.get("tour_id")):             # 3.29.0: Diashow-Link für ein Jahr / alle Jahre
            y, sp, rg = diashow_link.spec(r["tour_id"])
            r.update(kind="diashow", year=y, sport=sp, sport_name=stats.SPORT_DE.get(sp, sp) if sp else "", range_from=rg[0] if rg else "", range_to=rg[1] if rg else "", name=diashow_link.title(y, sp, rg), tour_id=None, blocks=None, custom=False, comments=0)
            out.append(r)
            continue
        if rueckblick.is_rb(r.get("tour_id")):             # 3.26.0: Jahresrückblick-Link
            y, sp = rueckblick.parse(r["tour_id"])
            r.update(kind="rueckblick", year=y, sport=sp, name=rueckblick.title(y, sp), tour_id=None, blocks=rueckblick.effective(raw), custom=True)
            out.append(r)
            continue
        r["blocks"] = freigabe_inhalt.effective({"photos": r["photos"], "blocks": raw})
        r["custom"] = raw is not None
        out.append(r)
    return out


@router.delete("/api/share/{token}")
def api_share_del(token: str):
    db.execute("DELETE FROM shares WHERE token=?", (token,))
    auth.q("DELETE FROM share_index WHERE token=? AND uid=?", (token, ctx.uid() or ""))
    return {"ok": True}


@router.get("/api/shares")
def api_shares_all():
    """Alle freigegebenen Links (Touren und Diashows) des angemeldeten Benutzers mit Tourname, Laufzeit und Aufrufen."""
    return _with_blocks(db.query("SELECT s.token,s.tour_id,s.photos,s.trim,s.ts,s.exp,s.views,s.best,s.comments,s.blocks,s.names,s.pw IS NOT NULL AS pw,t.name,t.sport,t.start_ts "
                                 "FROM shares s LEFT JOIN tours t ON t.id=s.tour_id ORDER BY s.ts DESC"))


@router.patch("/api/share/{token}")
async def api_share_patch(token: str, request: Request):
    """Laufzeit ändern (days: 0 = unbegrenzt, sonst ab jetzt) und bei Diashows Kommentare erlauben/sperren."""
    cur = db.one("SELECT photos,tour_id FROM shares WHERE token=?", (token,))
    if not cur:
        raise HTTPException(404)
    d = await request.json()
    if "blocks" in d:                                # 3.25.0: Auswahl nachträglich ändern (nur Tourlinks)
        if cur["photos"] == 2:
            raise HTTPException(400, "Diashow-Links haben feste Inhalte")
        bl = (rueckblick if rueckblick.is_rb(cur["tour_id"]) else freigabe_inhalt).normalize(d.get("blocks"))      # 3.26.0: Rückblick-Links haben eigene Bausteine
        db.execute("UPDATE shares SET blocks=?, photos=? WHERE token=?", (",".join(bl), 1 if "fotos" in bl else 0, token))
    if "days" in d:
        days = int(d.get("days") or 0)
        if days < 0 or days > 3650:
            raise HTTPException(400, "Ungültige Laufzeit")
        db.execute("UPDATE shares SET exp=? WHERE token=?", (int(time.time()) + days * 86400 if days else None, token))
    if "password" in d:                              # 3.131.0: Kennwort setzen ("" = entfernen)
        pw = d.get("password")
        if not isinstance(pw, str) or (pw and not 4 <= len(pw) <= 100):
            raise HTTPException(400, "Das Kennwort braucht 4 bis 100 Zeichen")
        db.execute("UPDATE shares SET pw=? WHERE token=?", (auth_hash(pw) if pw else None, token))
    if "comments" in d:
        db.execute("UPDATE shares SET comments=? WHERE token=? AND photos=2 AND tour_id NOT LIKE 'ds:%'", (1 if d.get("comments") else 0, token))
    r = db.one("SELECT token,tour_id,exp,comments,photos,blocks,pw IS NOT NULL AS pw FROM shares WHERE token=?", (token,))
    return _with_blocks([r])[0] | {"token": token}


@router.post("/api/shares/purge-expired")
def api_shares_purge():
    """Alle abgelaufenen Links entfernen."""
    rows = db.query("SELECT token FROM shares WHERE exp IS NOT NULL AND exp<?", (int(time.time()),))
    for r in rows:
        db.execute("DELETE FROM shares WHERE token=?", (r["token"],))
        auth.q("DELETE FROM share_index WHERE token=? AND uid=?", (r["token"], ctx.uid() or ""))
    return {"removed": len(rows)}


class ShareGone(HTTPException):
    """Link nicht (mehr) gültig; exp = Ablaufzeit, wenn er abgelaufen ist."""
    def __init__(self, exp=None):
        super().__init__(410 if exp else 404, "Link abgelaufen" if exp else "Link nicht (mehr) gültig")
        self.exp = exp


_GONE = {
    "de": ("Dieser Link ist abgelaufen", "Die Freigabe war bis zum <b>{d}</b> gültig. Danach sind die Fotos nicht mehr abrufbar.",
           "Bitte die Person, die dir den Link geschickt hat, dir einen neuen Link zu senden.",
           "Dieser Link ist nicht (mehr) gültig", "Die Freigabe wurde vom Absender zurückgezogen – oder der Link wurde beim Kopieren abgeschnitten.",
           "Prüfe bitte, ob du den ganzen Link verwendet hast. Sonst bitte um einen neuen Link."),
    "en": ("This link has expired", "The share was valid until <b>{d}</b>. After that the photos can no longer be viewed.",
           "Please ask the person who sent you the link to send you a new one.",
           "This link is no longer valid", "The sender has withdrawn the share – or the link was cut off when it was copied.",
           "Please check that you used the whole link. Otherwise, ask for a new link."),
    "fr": ("Ce lien a expiré", "Le partage était valable jusqu’au <b>{d}</b>. Passé cette date, les photos ne sont plus accessibles.",
           "Demandez à la personne qui vous a envoyé le lien de vous en envoyer un nouveau.",
           "Ce lien n’est plus valable", "L’expéditeur a retiré le partage – ou le lien a été tronqué lors de la copie.",
           "Vérifiez que vous avez utilisé le lien en entier. Sinon, demandez un nouveau lien."),
    "es": ("Este enlace ha caducado", "El enlace era válido hasta el <b>{d}</b>. Después ya no se pueden ver las fotos.",
           "Pide a la persona que te envió el enlace que te mande uno nuevo.",
           "Este enlace ya no es válido", "El remitente ha retirado el enlace o este se cortó al copiarlo.",
           "Comprueba que has usado el enlace completo. Si no, pide uno nuevo."),
}


def _req_lang(request=None):
    """Sprache aus dem Accept-Language-Header der Anfrage (de/en/fr/es, sonst Englisch)."""
    try:
        al = (request.headers.get("accept-language") or "de").lower()
    except Exception:
        return "de"
    for part in al.split(","):
        c = part.strip()[:2]
        if c in _GONE:
            return c
    return "en"


def gone_page(exp=None, request=None):
    import html as _h
    lang = _req_lang(request)
    t = _GONE[lang]
    if exp:
        d = datetime.fromtimestamp(exp, tz=TZ).strftime("%d.%m.%Y")
        icon, title = "⏳", t[0]
        text, tip = t[1].format(d=_h.escape(d)), t[2]
    else:
        icon, title = "🔗", t[3]
        text, tip = t[4], t[5]
    page = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{title}</title><style>:root{{--bg:#eef2ee;--ink:#10282a;--mut:#5d716f;--card:#fff;--acc:#f2c230}}@media(prefers-color-scheme:dark){{:root{{--bg:#0d1b1c;--ink:#e6efec;--mut:#9db3ae;--card:#142a2b}}}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
.box{{background:var(--card);border-radius:14px;padding:32px 26px;max-width:440px;text-align:center;box-shadow:0 4px 24px #0002}}.ic{{font-size:54px;line-height:1}}h1{{font-size:22px;margin:14px 0 10px}}p{{margin:8px 0}}.mut{{color:var(--mut);font-size:15px}}
.brand{{margin-top:22px;font-size:13px;letter-spacing:.05em;color:var(--mut);border-top:1px solid #8884;padding-top:14px}}</style></head>
<body><div class="box"><div class="ic">{icon}</div><h1>{title}</h1><p>{text}</p><p class="mut">{tip}</p><div class="brand">MEINE TOUREN</div></div></body></html>"""
    return HTMLResponse(page, status_code=410 if exp else 404, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


_HOST_RE = re.compile(r"(?:[A-Za-z0-9](?:[A-Za-z0-9.\-]{0,251}[A-Za-z0-9])?|\[[0-9A-Fa-f:.]{2,45}\])(?::[0-9]{1,5})?")


def _og_host(*kandidaten):
    """Host für die Bildadresse in og:image (3.112.1, MT-14): nur gültige Rechnernamen mit Port; sonst ''. Der erste gültige Wert gilt (X-Forwarded-Host vor Host)."""
    for k in kandidaten:
        k = (k or "").split(",")[0].strip()
        if k and _HOST_RE.fullmatch(k):
            return k
    return ""


def auth_hash(pw):
    from . import auth
    return auth.hash_pw(pw)


def _pw_cookie(token, stored):
    """Cookie-Wert nach richtigem Kennwort: aus dem gespeicherten Hash abgeleitet (nur der Server kennt ihn); ein neues Kennwort macht ihn ungültig."""
    return hashlib.sha256(f"{stored}|{token}".encode()).hexdigest()


def _share(token, request=None, ohne_kennwort=False):
    from . import auth
    idx = auth.q1("SELECT uid FROM share_index WHERE token=?", (token,))
    if idx:
        ctx._uid.set(idx["uid"] or None)          # ab hier arbeitet die Anfrage mit den Daten des Besitzers
    elif auth.users_exist():
        raise ShareGone()
    s = db.one("SELECT * FROM shares WHERE token=?", (token,))
    if not s:
        raise ShareGone()
    if s["exp"] and s["exp"] < time.time():
        raise ShareGone(s["exp"])
    if s["pw"] and not ohne_kennwort and not (request is not None and hmac.compare_digest(request.cookies.get("sl_" + token, ""), _pw_cookie(token, s["pw"]))):
        raise HTTPException(401, "Kennwort erforderlich")
    return s


_PW = {"de": ("Kennwort erforderlich", "Dieser Link ist mit einem Kennwort geschützt.", "Kennwort", "Öffnen", "Das Kennwort stimmt nicht.", "Zu viele Versuche. Bitte eine Minute warten."),
       "en": ("Password required", "This link is protected by a password.", "Password", "Open", "Wrong password.", "Too many attempts. Please wait a minute."),
       "fr": ("Mot de passe requis", "Ce lien est protégé par un mot de passe.", "Mot de passe", "Ouvrir", "Mot de passe incorrect.", "Trop d’essais. Attendez une minute."),
       "es": ("Se requiere contraseña", "Este enlace está protegido con contraseña.", "Contraseña", "Abrir", "Contraseña incorrecta.", "Demasiados intentos. Espera un minuto.")}
_PW_FEHL = {}


def pw_page(request, fehler=0, status=401):
    lang = _req_lang(request)
    t = _PW[lang]
    msg = f'<p class="f" role="alert">{t[fehler]}</p>' if fehler else ""
    page = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{t[0]}</title><style>:root{{--bg:#eef2ee;--ink:#10282a;--card:#fff;--acc:#f2c230}}@media(prefers-color-scheme:dark){{:root{{--bg:#0d1b1c;--ink:#e6efec;--card:#142a2b}}}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
form{{background:var(--card);border-radius:14px;padding:28px 24px;width:100%;max-width:380px;box-shadow:0 4px 24px #0002}}h1{{font-size:21px;margin:0 0 8px}}input,button{{width:100%;font:inherit;padding:12px;border-radius:8px;border:1px solid #8886;margin-top:12px}}button{{background:var(--acc);color:#10282a;border:0;font-weight:600}}.f{{color:#c0392b}}</style></head>
<body><form method="post"><h1>{t[0]}</h1><p>{t[1]}</p>{msg}<input type="password" name="kennwort" aria-label="{t[2]}" placeholder="{t[2]}" required autofocus autocomplete="current-password"><button>{t[3]}</button></form></body></html>"""
    return HTMLResponse(page, status_code=status, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.post("/s/{token}")
async def share_password(token: str, request: Request):
    try:
        s = _share(token, request, ohne_kennwort=True)
    except ShareGone as g:
        return gone_page(g.exp, request)
    if not s["pw"]:
        return RedirectResponse(f"/s/{token}", status_code=303)
    now = time.time()
    fehl = [x for x in _PW_FEHL.get(token, []) if now - x < 60]
    if len(fehl) >= 5:
        return pw_page(request, 5, 429)
    pw = (parse_qs((await request.body())[:2000].decode("utf-8", "replace")).get("kennwort") or [""])[0]
    from . import auth
    if not auth.check_pw(pw, s["pw"]):
        _PW_FEHL[token] = fehl + [now]
        return pw_page(request, 4)
    r = RedirectResponse(f"/s/{token}", status_code=303)
    https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    r.set_cookie("sl_" + token, _pw_cookie(token, s["pw"]), max_age=30 * 86400, httponly=True, samesite="lax", secure=https, path="/")
    return r


@router.get("/s/{token}")
def share_page(token: str, request: Request):
    try:
        s = _share(token, request, ohne_kennwort=True)
    except ShareGone as g:
        return gone_page(g.exp, request)
    hdr = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
    if s["pw"] and not hmac.compare_digest(request.cookies.get("sl_" + token, ""), _pw_cookie(token, s["pw"])):
        return pw_page(request)                    # 3.131.0: ohne Kennwort weder Seite noch Vorschau
    if s["photos"] == 2:                           # Diashow: Seite mit Vorschau-Angaben (WhatsApp zeigt Titel + erstes Foto)
        import html as _h
        if diashow_link.is_ds(s["tour_id"]):                  # 3.29.0: Jahres-/Gesamt-Diashow: Titel und erstes Foto der Liste
            y, sp, rg = diashow_link.spec(s["tour_id"])
            t, lst = {"name": diashow_link.title(y, sp, rg)}, diashow_link.photo_list(y, sp, s["best"] or 0, rng=rg)
            ph = {"id": lst[0]["id"]} if lst else None
        else:
            t = db.one("SELECT name,start_ts,dist_m FROM tours WHERE id=?", (s["tour_id"],)) or {}
            ph = db.one("SELECT id FROM photos WHERE tour_id=? AND manual!=2 ORDER BY taken_ts LIMIT 1", (s["tour_id"],))
        title = _h.escape(t["name"] if t else "Diashow")
        meta = (f'<meta property="og:type" content="website"><meta property="og:title" content="{title}">'
                f'<meta property="og:description" content="Diashow ansehen – ohne Anmeldung">')
        if ph:
            host = _og_host(request.headers.get("x-forwarded-host"), request.headers.get("host"))
            proto = request.headers.get("x-forwarded-proto") or ("https" if host.endswith(".ts.net") else request.url.scheme)
            proto = proto if proto in ("http", "https") else "https"
            meta += f'<meta property="og:image" content="{_h.escape(proto + "://" + host, quote=True)}/pub/{_h.escape(token, quote=True)}/photo/{_h.escape(str(ph["id"]), quote=True)}?size=600">'
        page = (Path(__file__).parent / "static" / "show.html").read_text(encoding="utf-8").replace("<!--META-->", meta).replace("<title>Diashow</title>", f"<title>{title}</title>")
        return HTMLResponse(page, headers=hdr)
    page = "rueckblick.html" if rueckblick.is_rb(s["tour_id"]) else "share.html"          # 3.26.0: Jahresrückblick hat eine eigene öffentliche Seite
    return FileResponse(Path(__file__).parent / "static" / page, media_type="text/html", headers=hdr)


@router.get("/api/public/{token}")
def api_public(token: str, request: Request):
    s = _share(token, request)
    if diashow_link.is_ds(s["tour_id"]):             # 3.29.0: Jahres-/Gesamt-Diashow – nur Fotoliste und Titel
        db.execute("UPDATE shares SET views=COALESCE(views,0)+1 WHERE token=?", (token,))
        return diashow_link.public(s)
    if rueckblick.is_rb(s["tour_id"]):               # 3.26.0: Jahresrückblick – nur gewählte Bausteine, keine Strecken
        db.execute("UPDATE shares SET views=COALESCE(views,0)+1 WHERE token=?", (token,))
        return rueckblick.public(s)
    t = db.one("SELECT * FROM tours WHERE id=?", (s["tour_id"],))
    all_pts = [p for p in (routes.load(t["id"]) or []) if p and p[0] is not None]
    pts = _trim(all_pts) if s["trim"] else all_pts
    ph = db.query("SELECT id,taken_ts FROM photos WHERE tour_id=? AND manual!=2 ORDER BY taken_ts LIMIT 300", (t["id"],)) if s["photos"] else []
    if s["photos"] == 2 and s["best"] and len(ph) > s["best"]:
        keep = {p["id"] for p in photos.best_of_tour(t["id"], s["best"])[0]}
        ph = [p for p in ph if p["id"] in keep]
    if s["photos"] == 2:
        db.execute("UPDATE shares SET views=COALESCE(views,0)+1 WHERE token=?", (token,))
    if s["photos"] != 2 and s["blocks"] is not None:       # 3.25.0: gewählte Inhalte – nur Gewähltes verlässt den Server
        return freigabe_inhalt.public(s, t, pts, all_pts, ph)
    return {"name": t["name"], "sport": t["sport"], "date": datetime.fromtimestamp(t["start_ts"], tz=TZ).isoformat(), "km": round((t["dist_m"] or 0) / 1000, 1),
            "up_m": round(t["up_m"] or 0), "down_m": round(t["down_m"] or 0), "h": round((t["dur_s"] or 0) / 3600, 1),
            "coords": [[round(p[0], 5), round(p[1], 5), p[2]] + ([None, 1] if routes.is_gap(p) else []) for p in routes.down(pts, 800)], "photos": [p["id"] for p in ph], "photo_t": [datetime.fromtimestamp(p["taken_ts"], tz=TZ).strftime("%H:%M") if p["taken_ts"] else "" for p in ph], "show": s["photos"] == 2,
            **({"blocks": freigabe_inhalt.effective(s)} if s["photos"] != 2 else {})}


@router.get("/pub/{token}/photo/{pid}")
def public_photo(token: str, pid: int, request: Request, size: int = 1400):
    s = _share(token, request)
    if diashow_link.is_ds(s["tour_id"]):             # 3.29.0: nur Fotos der ausgelieferten Liste
        if not diashow_link.photo_allowed(s, pid):
            raise HTTPException(404)
        p = photos.thumb(pid, max(120, min(size, 2000)))
        if not p:
            raise HTTPException(404)
        return FileResponse(p, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
    if rueckblick.is_rb(s["tour_id"]):
        if not rueckblick.photo_allowed(s, pid):
            raise HTTPException(404)
        p = photos.thumb(pid, max(120, min(size, 2000)))
        if not p:
            raise HTTPException(404)
        return FileResponse(p, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
    if not s["photos"] or not db.one("SELECT 1 FROM photos WHERE id=? AND tour_id=? AND manual!=2", (pid, s["tour_id"])):
        raise HTTPException(404)
    p = photos.thumb(pid, max(120, min(size, 2000)))
    if not p:
        raise HTTPException(404)
    return FileResponse(p, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


_CMT_RATE = {}


@router.get("/api/public/{token}/comments")
def api_public_comments(token: str, request: Request):
    """Kommentare zu den Fotos einer Diashow (nur wenn der Besitzer sie beim Teilen erlaubt hat)."""
    s = _share(token, request)
    if s["photos"] != 2 or not s["comments"] or diashow_link.is_ds(s["tour_id"]):
        return {"enabled": False, "comments": {}}
    out = {}
    for r in db.query("SELECT c.photo_id,c.ts,c.author,c.text FROM photo_comments c JOIN photos p ON p.id=c.photo_id WHERE p.tour_id=? ORDER BY c.ts,c.id", (s["tour_id"],)):
        out.setdefault(str(r["photo_id"]), []).append({"ts": r["ts"], "author": r["author"], "text": r["text"]})
    return {"enabled": True, "comments": out}


@router.post("/api/public/{token}/comments")
async def api_public_comment_add(token: str, request: Request):
    """Besucher kommentiert ein Foto der geteilten Diashow (ohne Konto; begrenzt auf wenige Kommentare pro Minute)."""
    s = _share(token, request)
    if s["photos"] != 2 or not s["comments"] or diashow_link.is_ds(s["tour_id"]):
        raise HTTPException(403, "Kommentare sind für diesen Link nicht erlaubt")
    try:
        d = await request.json()
        pid = int(d.get("photo_id"))
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    text = " ".join(str(d.get("text") or "").split())[:500]
    author = " ".join(str(d.get("author") or "").split())[:40] or "Gast"
    if not text:
        raise HTTPException(400, "Bitte einen Kommentar eingeben")
    if not db.one("SELECT 1 FROM photos WHERE id=? AND tour_id=? AND manual!=2", (pid, s["tour_id"])):
        raise HTTPException(404, "Tour oder Foto nicht gefunden")
    now = time.time()
    hits = [x for x in _CMT_RATE.get(token, []) if now - x < 60]
    if len(hits) >= 5:
        raise HTTPException(429, "Zu viele Kommentare – bitte kurz warten")
    _CMT_RATE[token] = hits + [now]
    if db.one("SELECT COUNT(*) n FROM photo_comments WHERE photo_id=?", (pid,))["n"] >= 200:
        raise HTTPException(400, "Zu viele Daten auf einmal")
    db.execute("INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,?,?,?)", (pid, int(now), author + " (Gast)", text))
    return {"ok": True, "ts": int(now), "author": author + " (Gast)", "text": text}


PUBLIC_PREFIXES = ("/s/", "/api/public/", "/pub/", "/vendor/", "/tiles/", "/reset/", "/cast/")      # 3.81.0: /cast/ = signierte Fotoadressen für den Chromecast (app/cast.py)


# ---------- Benachrichtigung (freier Webhook, standardmäßig aus) ----------
def notify_send(text, title="Meine Touren"):
    url = (db.get("notify_url") or "").strip()
    if not url.startswith(("http://", "https://")):
        raise RuntimeError("Keine gültige Webhook-Adresse eingetragen")
    r = requests.post(url, data=text.encode("utf-8"), headers={"Title": title, "Content-Type": "text/plain; charset=utf-8"}, timeout=10)
    if r.status_code >= 300:
        raise RuntimeError(f"Webhook: HTTP {r.status_code}")


def notify_event(text, title="Meine Touren"):
    """Ereignis-Meldung (neue Tour o. ä.): still, im Hintergrund, nur wenn Webhook eingerichtet und nicht abgeschaltet."""
    import threading
    try:
        if not (db.get("notify_url") or "").strip() or db.get("notify_events") == "0":
            return
    except Exception:  # noqa
        return
    import contextvars
    def run():
        try:
            notify_send(text, title)
        except Exception:  # noqa
            pass
    threading.Thread(target=contextvars.copy_context().run, args=(run,), daemon=True).start()


def notify_check():
    if not (db.get("notify_url") or "").strip():
        return False
    w = [x["text"] for x in more.api_health()]
    if db.get("update_check") != "0":
        from . import health
        u = health.update_check()
        if u.get("newer"):
            w.append(f"Neue Version {u['latest']} von Meine Touren verfügbar (installiert: {u['current']}) – Verwaltung → Allgemein → Updates.")
    h = hashlib.md5("|".join(w).encode()).hexdigest() if w else ""
    if h == (db.get("notify_last") or ""):
        return False
    notify_send("\n".join(w) if w else "Alles wieder in Ordnung.")
    db.put("notify_last", h)
    return True


@router.post("/api/notify/test")
def api_notify_test():
    try:
        notify_send("Testnachricht von Meine Touren")
        return {"ok": True}
    except Exception as e:  # noqa
        raise HTTPException(502, str(e))


# ---------- Live-Standort (für Betrachter und die Karte) ----------
LIVE_MAX_AGE = 24 * 3600


@router.post("/api/live")
async def api_live_set(request: Request):
    """Aktuelle Position des Besitzers ablegen. source=rec (Aufzeichnung der App) oder manual (Knopf auf der Karte)."""
    d = await request.json()
    mode = db.get("live_mode") or "off"
    src = "rec" if d.get("source") == "rec" else "manual"
    if mode == "off":
        raise HTTPException(403, "Die Standort-Freigabe ist ausgeschaltet (Verwaltung → Handy & App → Standort teilen)")
    try:
        lat, lon = float(d["lat"]), float(d["lon"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(400, "Position fehlt")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(400, "Ungültige Position")
    acc = d.get("acc")
    u = getattr(request.state, "user", None)
    db.put("live_pos", json.dumps({"lat": lat, "lon": lon, "acc": round(float(acc)) if isinstance(acc, (int, float)) and not isinstance(acc, bool) and math.isfinite(acc) and abs(acc) < 1e7 else None, "ts": int(time.time()),
                                   "src": src, "name": (u or {}).get("name") or ""}))
    return {"ok": True}


@router.get("/api/live")
def api_live_get():
    if (db.get("live_mode") or "off") == "off":
        return {}
    try:
        p = json.loads(db.get("live_pos") or "{}")
    except ValueError:
        return {}
    if not p or time.time() - p.get("ts", 0) > LIVE_MAX_AGE:
        return {}
    p["age_s"] = int(time.time() - p["ts"])
    return p


@router.delete("/api/live")
def api_live_clear():
    db.put("live_pos", "")
    return {"ok": True}
