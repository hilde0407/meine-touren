"""Synthetische Flugspur für die Tests der Gleitschirm-Ansicht (3.105.0): 1 Hz, Start 09:00 UTC, 30 s Stand, Gleiten, Thermik 1 (rechts, ~+2 m/s), Gleiten,
Thermik 2 (rechts, ~+1,5 m/s), Gleiten, Landung. Dazu ein gleichmäßiger Wind von 3 m/s nach Osten (Abdrift der Kreise). Erwartung siehe tests/test_gleitschirm_3105.py.
Dieselbe Bauart wie die Simulation in tests/run.js der Android-App „Flugbuch“ (dort ohne Wind). Mit `python tests/flug_fixture.py` wird tests/flug_synthetisch.gpx neu geschrieben."""
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime(2026, 7, 4, 9, 0, 0, tzinfo=timezone.utc)
WIND_OST = 3.0          # m/s nach Osten


def spur(wind=WIND_OST, takt=1):
    """[(Sekunden, lat, lon, Höhe)] – jede Sekunde ein Punkt (takt > 1 lässt Punkte weg)."""
    lat, lon, alt, hdg, t = 47.0, 11.0, 1800.0, 90.0, 0
    out = []

    def stand(n):
        nonlocal t
        for _ in range(n):
            t += 1
            out.append((t, lat, lon, alt))

    def schritt(v, sink, turn):
        nonlocal lat, lon, alt, hdg, t
        hdg = (hdg + turn + 360) % 360
        r = math.pi / 180
        lat += v * math.cos(hdg * r) / 111320
        lon += (v * math.sin(hdg * r) + wind) / (111320 * math.cos(lat * r))
        alt += sink
        t += 1
        out.append((t, lat, lon, alt))

    stand(30)
    for _ in range(60):
        schritt(10, -1.0, 0)
    for _ in range(120):
        schritt(9, 2.0, 9)           # Thermik 1: 9 °/s rechts
    for _ in range(90):
        schritt(10, -1.0, 0)
    for _ in range(100):
        schritt(9, 1.5, 9)           # Thermik 2
    for _ in range(80):
        schritt(10, -1.1, 0)
    stand(40)
    return [p for p in out if p[0] % takt == 0] if takt > 1 else out


def gpx(punkte=None, name="Testflug (synthetisch)", zeit=True, hoehe=True):
    punkte = punkte or spur()
    z = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="Meine Touren Test" xmlns="http://www.topografix.com/GPX/1/1">',
         f"<trk><name>{name}</name><type>paraglide</type><trkseg>"]
    for s, la, lo, h in punkte:
        ele = f"<ele>{h:.1f}</ele>" if hoehe else ""
        tm = f"<time>{(START + timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%SZ')}</time>" if zeit else ""
        z.append(f'<trkpt lat="{la:.6f}" lon="{lo:.6f}">{ele}{tm}</trkpt>')
    z.append("</trkseg></trk></gpx>")
    return "\n".join(z) + "\n"


if __name__ == "__main__":
    ziel = Path(__file__).with_name("flug_synthetisch.gpx")
    ziel.write_text(gpx(), encoding="utf-8")
    print(ziel, ziel.stat().st_size, "Bytes")
