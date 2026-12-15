"""3.111.0 – Namen und Pistenfarben für die Ski-Ansicht aus OpenStreetMap (Overpass).

GET /api/tours/{id}/ski-pisten?s=&w=&n=&e=[&neu=1]   Pisten (piste:type=downhill) und Lifte (aerialway) im Rechteck (Süd, West, Nord, Ost in Grad) um den Skitag.
    Antwort {v, quelle, lizenz, bbox, ts, gespeichert, ways: [{k: "piste" | "lift", id, n (Name), r (Nummer), d (piste:difficulty), a (aerialway), g: [[lat, lon], …]}]}.
    Das Ergebnis liegt je Tour in der Tabelle tour_pisten (Teil der Datenbank und der Sicherung): ohne Netz oder bei Störung des Dienstes wird das Gespeicherte geliefert (gespeichert: true),
    sonst 502 – die Seite fällt dann still auf „Abfahrt 5“ / „L1“ zurück. Die Zuordnung zu den Abfahrten rechnet der Browser (js/75-ski-rechnung.js).
    Es geht nur das Rechteck zum Dienst, nie etwas über den Benutzer oder die Tour. Overpass über extras.overpass (zwei Server, kurze Wartezeit); nach einem Fehler 60 s Ruhe (keine Dauerschleife).
    Daten © OpenStreetMap-Mitwirkende (ODbL)."""
import json
import threading
import time

from fastapi import APIRouter, HTTPException

from . import config, db, extras
from .flug import _hat_sport

router = APIRouter()

MAX_GRAD = 0.4                 # größte Kantenlänge des Rechtecks in Grad (etwa 44 km); ein Skitag liegt weit darunter
MAX_WEGE = 4000
GUELTIG_S = 90 * 86400
RUHE_S = 60
_LIFTE = "chair_lift|gondola|cable_car|mixed_lift|drag_lift|t-bar|j-bar|platter|rope_tow|magic_carpet|funicular"
_SPERRE = threading.Lock()
_AUS = [0.0]


def _overpass(q, timeout=20):
    """Eigene Hülle, damit Tests den Dienst ersetzen können."""
    return extras.overpass(q, timeout)


def anfrage(s, w, n, e):
    box = f"({s:.5f},{w:.5f},{n:.5f},{e:.5f})"
    return f'[out:json][timeout:25];(way["piste:type"="downhill"]{box};way["aerialway"~"^({_LIFTE})$"]{box};);out tags geom {MAX_WEGE};'


def reduziere(elemente):
    """Overpass-Elemente → knappe Liste der Wege (Name, Nummer, Schwierigkeit, Liftart, Punkte auf 5 Stellen)."""
    out = []
    for el in elemente or []:
        if el.get("type") != "way" or not el.get("geometry") or len(el["geometry"]) < 2:
            continue
        t = el.get("tags") or {}
        lift = bool(t.get("aerialway"))
        g = [[round(p["lat"], 5), round(p["lon"], 5)] for p in el["geometry"] if "lat" in p and "lon" in p]
        if len(g) < 2:
            continue
        if not lift and (t.get("area") == "yes" or (g[0] == g[-1] and len(g) > 3 and t.get("area") != "no")):
            continue                                         # Fläche (Umriss einer Pistenfläche), keine Linie
        w = {"k": "lift" if lift else "piste", "id": el.get("id"), "g": g}
        n = (t.get("piste:name") or t.get("name") or "").strip() if not lift else (t.get("name") or "").strip()
        r = (t.get("piste:ref") or t.get("ref") or "").strip()
        if n:
            w["n"] = n[:80]
        if r:
            w["r"] = r[:20]
        if lift:
            w["a"] = t["aerialway"]
        elif t.get("piste:difficulty"):
            w["d"] = t["piste:difficulty"]
        out.append(w)
    return out[:MAX_WEGE]


def _bbox(s, w, n, e):
    if not all(-90 <= x <= 90 for x in (s, n)) or not all(-180 <= x <= 180 for x in (w, e)) or not (s < n and w < e):
        raise HTTPException(400, "Ungültiger Ausschnitt")
    if n - s > MAX_GRAD or e - w > MAX_GRAD:
        raise HTTPException(400, "Ausschnitt zu groß")
    return [round(s, 5), round(w, 5), round(n, 5), round(e, 5)]


def _deckt(alt, neu):
    return alt[0] <= neu[0] + 1e-4 and alt[1] <= neu[1] + 1e-4 and alt[2] >= neu[2] - 1e-4 and alt[3] >= neu[3] - 1e-4


def _antwort(js, box, ts, gespeichert):
    return {"v": 1, "quelle": "OpenStreetMap", "lizenz": "ODbL", "bbox": box, "ts": ts, "gespeichert": gespeichert, "ways": js}


@router.get("/api/tours/{tour_id}/ski-pisten")
def api_ski_pisten(tour_id: str, s: float, w: float, n: float, e: float, neu: int = 0):
    t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    if not _hat_sport(t, "skialpin"):
        raise HTTPException(400, "Die Ski-Ansicht gibt es nur für Touren mit der Sportart Ski alpin.")
    box = _bbox(s, w, n, e)
    c = db.one("SELECT js,bbox,ts FROM tour_pisten WHERE id=?", (tour_id,))
    alt = None
    if c:
        try:
            alt = (json.loads(c["js"]), json.loads(c["bbox"]), c["ts"])
        except (ValueError, TypeError):
            alt = None
    if alt and not neu and _deckt(alt[1], box) and time.time() - alt[2] < GUELTIG_S:
        return _antwort(alt[0], alt[1], alt[2], True)
    fehler = "Der Kartendienst ist nicht erreichbar."
    if config.TILE_FETCH and time.time() - _AUS[0] >= RUHE_S:
        with _SPERRE:
            try:
                wege = reduziere(_overpass(anfrage(*box)))
                ts = int(time.time())
                db.execute("INSERT OR REPLACE INTO tour_pisten(id,js,bbox,ts) VALUES(?,?,?,?)", (tour_id, json.dumps(wege, separators=(",", ":")), json.dumps(box), ts))
                return _antwort(wege, box, ts, False)
            except Exception as ex:  # noqa: BLE001  (jeder Fehler des Dienstes: Ruhe, dann Rückfall)
                _AUS[0] = time.time()
                fehler = f"Der Kartendienst ist nicht erreichbar ({type(ex).__name__})."
    if alt:
        return _antwort(alt[0], alt[1], alt[2], True)       # veraltet oder kleineres Rechteck, aber besser als nichts
    raise HTTPException(502, fehler)
