"""Gleitschirmflüge (3.105.0): die Strecke eines Flugs in voller Auflösung für die Flug-Ansicht (#/tour/<id>/flug).

GET /api/tours/{id}/flug-gpx   GPX-Text der Tour mit Zeit und Höhe je Punkt, ohne Glättung. Bei lokal gespeicherten Touren (GPX-, FIT-, Zepp-Import) ist es die Originaldatei
                               (jeder Aufzeichnungspunkt), sonst – z. B. bei Komoot – die gespeicherte Strecke (höchstens 1500 Punkte). Zeit steht nur bei Punkten, deren Zeitabstand
                               wirklich gespeichert ist; es wird nie eine gleichmäßige Zeit erfunden (anders als beim GPX-Export): ohne Zeit meldet die Ansicht „Keine Flugdaten“.
                               Kopfzeile X-Flug-Quelle: original | gespeichert. Die Auswertung (Thermiken, Gleitzahl …) rechnet der Browser (js/70-gleitschirm-rechnung.js).

3.108.0: GET /api/tours/{id}/ski-gpx liefert dieselbe Strecke für die Ski-Ansicht (Ski alpin, js/75-ski-rechnung.js); sie prüft die Sportart (400 bei einer anderen), die Antwort von flug-gpx bleibt unverändert.

Warum eine eigene Adresse: GET /api/tours/{id}/gpx (Export, App „Flugbuch“) liefert die gespeicherte Strecke in höchstens 1500 Punkten; das bleibt unverändert.
Es gibt keine neue Tabelle und keinen Zwischenspeicher."""
import re
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from . import db, gpxtools, routes, tracks
from .extras import _esc

router = APIRouter()


def _aus_strecke(t, pts):
    """GPX aus der gespeicherten Strecke [(lat, lng, alt, t_ms seit Start)]: Zeit nur, wenn jeder Punkt einen Zeitabstand hat."""
    mit_zeit = bool(t["start_ts"]) and all(len(p) > 3 and p[3] is not None for p in pts)
    z = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="Meine Touren" xmlns="http://www.topografix.com/GPX/1/1">',
         f'<trk><name>{_esc(t["name"])}</name><trkseg>']
    for p in pts:
        ele = f"<ele>{p[2]}</ele>" if len(p) > 2 and p[2] is not None else ""
        tm = ""
        if mit_zeit:
            tm = "<time>" + datetime.fromtimestamp(t["start_ts"] + p[3] / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "</time>"
        z.append(f'<trkpt lat="{p[0]}" lon="{p[1]}">{ele}{tm}</trkpt>')
    z.append("</trkseg></trk></gpx>")
    return "\n".join(z) + "\n"


def _gpx_antwort(tour_id, kopf, sport=None, fehler=""):
    """Gemeinsamer Teil beider Adressen: die Strecke der Tour in voller Auflösung. sport: Sportart-Schlüssel, den die Tour (auch in einer Liste) haben muss; kopf: Name der Quellen-Kopfzeile."""
    t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    if sport and not _hat_sport(t, sport):
        raise HTTPException(400, fehler)
    f = tracks.gpx_file(tour_id)
    if f.exists():
        text, quelle = f.read_text(encoding="utf-8"), "original"
    else:
        pts = routes.load_or_restore(tour_id)
        if not pts or len(pts) < 2:
            raise HTTPException(404, "Für diese Tour liegt keine Strecke lokal vor")
        text, quelle = _aus_strecke(t, pts), "gespeichert"
    return Response(text, media_type="application/gpx+xml", headers={kopf: quelle, "Cache-Control": "private, no-cache"})


def _hat_sport(t, sport):
    """Steht die Sportart in der Sportart-Angabe der Tour (auch in einer Liste „hike,skialpin“)?"""
    return any(gpxtools.norm(x.strip())[0] == sport for x in re.split(r"[,;|+]", t["sport"] or "") if x.strip())


@router.get("/api/tours/{tour_id}/flug-gpx")
def api_flug_gpx(tour_id: str):
    return _gpx_antwort(tour_id, "X-Flug-Quelle")


@router.get("/api/tours/{tour_id}/ski-gpx")
def api_ski_gpx(tour_id: str):
    """3.108.0: dieselbe Strecke für die Ski-Ansicht (#/tour/<id>/ski); nur für Touren mit der Sportart Ski alpin (sonst 400). Kopfzeile X-Ski-Quelle: original | gespeichert."""
    return _gpx_antwort(tour_id, "X-Ski-Quelle", "skialpin", "Die Ski-Ansicht gibt es nur für Touren mit der Sportart Ski alpin.")
