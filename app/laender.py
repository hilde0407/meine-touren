"""Länderbestimmung aus Koordinaten, offline (3.90.0). Keine Anfrage an einen Dienst, keine Datenbank; nur die eingebaute Datei `laender_europa.json`.

Datenquelle: Natural Earth 1:10m „Admin 0 – Countries“ (Public Domain, https://www.naturalearthdata.com/), für Europa auf ca. 150 m vereinfacht (Skript `scripts/gen_laender.py`).
Die Grenzen sind VEREINFACHT und für einen Hinweis auf dem Blatt gedacht, nicht für Rechts- oder Zollfragen. Seen und Meer: Die Datei kennt Seegrenzen nur dort, wo Natural Earth sie zieht
(z. B. Bodensee: keine verlässliche Zuordnung; dort gilt die Nähe-Regel unten).

Ergebnis von `pruefen(lat, lon)`: {"laender": [ISO, …], "sicher": bool}.
* Liegt der Punkt in genau einem Land und mehr als `GRENZE_KM` (2 km) von jeder Landgrenze zu einem anderen Land entfernt: ein Land, sicher.
* Liegt er näher als 2 km an der Grenze zu einem anderen Land: BEIDE Länder, nicht sicher (keine Zuordnung erzwingen).
* Liegt er im Meer: leer, wenn kein Land näher als 2 km ist; sonst die Küstenländer, nicht sicher.
`iso(lat, lon)` liefert nur ein sicheres Land, sonst None. `laender_entlang(punkte, hoechstens=3)` sammelt die berührten Länder in der Reihenfolge der Punkte."""
import json
import math
from pathlib import Path

GRENZE_KM = 2.0
_DATEI = Path(__file__).with_name("laender_europa.json")
_KM_GRAD = 111.195
_cache = {}


def _laden():
    if "d" in _cache:
        return _cache["d"]
    out = {}
    try:
        roh = json.loads(_DATEI.read_text(encoding="utf-8"))["laender"]
    except (OSError, ValueError, KeyError):
        roh = {}
    for iso, polys in roh.items():
        flaechen = []
        for rings in polys:
            dekod = []
            for d in rings:
                la = lo = 0
                pts = []
                for i in range(0, len(d), 2):
                    la += d[i]
                    lo += d[i + 1]
                    pts.append((la / 1e4, lo / 1e4))
                dekod.append(pts)
            lats = [p[0] for p in dekod[0]]
            lons = [p[1] for p in dekod[0]]
            flaechen.append((min(lats), min(lons), max(lats), max(lons), dekod))
        out[iso] = flaechen
    _cache["d"] = out
    return out


def _im_ring(lat, lon, ring):
    inn = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inn = not inn
        j = i
    return inn


def _abstand_km(lat, lon, ring, grenze):
    """Kleinster Abstand (km) vom Punkt zu den Strecken des Rings; bricht ab, sobald er unter `grenze` liegt oder nichts näher als `grenze` sein kann (grobe Vorprüfung je Strecke)."""
    kx = _KM_GRAD * math.cos(math.radians(lat))
    best = 1e9
    px, py = lon * kx, lat * _KM_GRAD
    ax, ay = ring[0][1] * kx, ring[0][0] * _KM_GRAD
    for k in range(1, len(ring)):
        bx, by = ring[k][1] * kx, ring[k][0] * _KM_GRAD
        if not ((ax < px - best and bx < px - best) or (ax > px + best and bx > px + best) or (ay < py - best and by < py - best) or (ay > py + best and by > py + best)):
            dx, dy = bx - ax, by - ay
            n = dx * dx + dy * dy
            t = 0.0 if n == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / n))
            d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if d < best:
                best = d
                if best < grenze:
                    return best
        ax, ay = bx, by
    return best


def pruefen(lat, lon, grenze_km=GRENZE_KM):
    """{"laender": [ISO, …], "sicher": bool}, siehe Modulkopf. Ungültige Koordinaten: leer, nicht sicher."""
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return {"laender": [], "sicher": False}
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return {"laender": [], "sicher": False}
    rand = grenze_km / _KM_GRAD + 0.01
    randx = rand / max(math.cos(math.radians(lat)), 0.05)
    drin, nah = [], []
    for iso, flaechen in _laden().items():
        for (la0, lo0, la1, lo1, ringe) in flaechen:
            if not (la0 - rand <= lat <= la1 + rand and lo0 - randx <= lon <= lo1 + randx):
                continue
            innen = _im_ring(lat, lon, ringe[0]) and not any(_im_ring(lat, lon, h) for h in ringe[1:])
            if innen:
                if iso not in drin:
                    drin.append(iso)
            if any(_abstand_km(lat, lon, r, grenze_km) < grenze_km for r in ringe):
                if iso not in nah:
                    nah.append(iso)
    laender = sorted(set(drin) | set(nah))
    sicher = len(drin) == 1 and len(laender) == 1
    return {"laender": laender, "sicher": sicher}


def iso(lat, lon):
    """ISO-Kürzel, nur wenn das Land sicher ist (siehe `pruefen`), sonst None."""
    r = pruefen(lat, lon)
    return r["laender"][0] if r["sicher"] else None


def laender_entlang(punkte, hoechstens=3):
    """Berührte Länder (ISO) in der Reihenfolge der Punkte (lat, lon), ohne Doppelte, höchstens `hoechstens`. Nahe der Grenze zählen beide Länder (siehe `pruefen`)."""
    out = []
    for p in punkte:
        for c in pruefen(p[0], p[1])["laender"]:
            if c not in out:
                out.append(c)
                if len(out) >= hoechstens:
                    return out
    return out
