"""Gleitschirmflüge (3.105.0): die Strecke eines Flugs in voller Auflösung für die Flug-Ansicht (#/tour/<id>/flug).

GET /api/tours/{id}/flug-gpx   GPX-Text der Tour mit Zeit und Höhe je Punkt, ohne Glättung. Bei lokal gespeicherten Touren (GPX-, FIT-, Zepp-Import) ist es die Originaldatei
                               (jeder Aufzeichnungspunkt), sonst – z. B. bei Komoot – die gespeicherte Strecke (höchstens 1500 Punkte). Zeit steht nur bei Punkten, deren Zeitabstand
                               wirklich gespeichert ist; es wird nie eine gleichmäßige Zeit erfunden (anders als beim GPX-Export): ohne Zeit meldet die Ansicht „Keine Flugdaten“.
                               Kopfzeile X-Flug-Quelle: original | gespeichert. Die Auswertung (Thermiken, Gleitzahl …) rechnet der Browser (js/70-gleitschirm-rechnung.js).

Warum eine eigene Adresse: GET /api/tours/{id}/gpx (Export, App „Flugbuch“) liefert die gespeicherte Strecke in höchstens 1500 Punkten; das bleibt unverändert.
Es gibt keine neue Tabelle und keinen Zwischenspeicher."""
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from . import db, routes, tracks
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


@router.get("/api/tours/{tour_id}/flug-gpx")
def api_flug_gpx(tour_id: str):
    t = db.one("SELECT * FROM tours WHERE id=?", (tour_id,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    f = tracks.gpx_file(tour_id)
    if f.exists():
        text, quelle = f.read_text(encoding="utf-8"), "original"
    else:
        pts = routes.load_or_restore(tour_id)
        if not pts or len(pts) < 2:
            raise HTTPException(404, "Für diese Tour liegt keine Strecke lokal vor")
        text, quelle = _aus_strecke(t, pts), "gespeichert"
    return Response(text, media_type="application/gpx+xml", headers={"X-Flug-Quelle": quelle, "Cache-Control": "private, no-cache"})
