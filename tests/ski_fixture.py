"""Künstliche Skitage für die Tests der Ski-Ansicht (3.108.0): 1 Hz, Start 09:00 UTC am 16.01.2027. Ein Baukasten (Tag) fährt Abschnitte nacheinander ab und merkt sich die Sollwerte
(Strecke, Gefälle, Höhenverlust, Geschwindigkeit) jedes Abschnitts; die Tests vergleichen die Auswertung (js/75-ski-rechnung.js) damit. Optional Rauschen (GPS-Zittern in Lage und Höhe,
mit festem Startwert, also wiederholbar), Lücken ohne Punkte und GPX im Stil der Uhren (Garmin/Amazfit: Erweiterung mit Puls und Geschwindigkeit).
Echte Skitage mit echten Uhren sind hier nicht geprüft."""
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime(2027, 1, 16, 9, 0, 0, tzinfo=timezone.utc)
RAD = math.pi / 180
R = 6371000.0


class Tag:
    def __init__(self, lat=47.0, lon=11.0, alt=1500.0, rausch_lage=0.0, rausch_hoehe=0.0, seed=1, kurs=70.0, start=START):
        self.lat, self.lon, self.alt, self.kurs = lat, lon, alt, kurs
        self.t = 0
        self.start = start
        self.pts = []
        self.soll = []
        self.rl, self.rh = rausch_lage, rausch_hoehe
        self.rnd = random.Random(seed)
        self.v = 0.0
        self._punkt()

    # ---- Grundbausteine ----
    def _punkt(self, ohne=False):
        la, lo, h = self.lat, self.lon, self.alt
        if self.rl:
            la += self.rnd.gauss(0, self.rl) / (R * RAD)
            lo += self.rnd.gauss(0, self.rl) / (R * RAD * math.cos(self.lat * RAD))
        if self.rh:
            h += self.rnd.gauss(0, self.rh)
        if not ohne:
            self.pts.append({"s": self.t, "lat": la, "lon": lo, "alt": h, "v": self.v})

    def _schritt(self, d, dalt, seit=1, lateral=0.0, emit=True):
        """d Meter horizontal in Fahrtrichtung (plus quer: lateral), dalt Meter Höhe, seit Sekunden."""
        b = self.kurs * RAD
        dx = d * math.sin(b) + lateral * math.cos(b)
        dy = d * math.cos(b) - lateral * math.sin(b)
        self.lat += dy / (R * RAD)
        self.lon += dx / (R * RAD * math.cos(self.lat * RAD))
        self.alt += dalt
        self.t += seit
        self.v = math.hypot(d, lateral) / seit if seit else 0.0
        if emit:
            self._punkt()

    def stand(self, sek, soll=None):
        a0 = self.alt
        for _ in range(int(sek)):
            self._schritt(0, 0)
        self.v = 0.0
        self.soll.append({"art": soll or "pause", "dauer": sek, "strecke": 0.0, "verlust": 0.0, "hoehe0": a0})

    def luecke(self, sek, laenge=0.0, dalt=0.0):
        """sek Sekunden ohne Punkte (kein Empfang, Uhr pausiert), dabei laenge Meter weiter und dalt Meter höher."""
        self._schritt(laenge, dalt, seit=sek, emit=False)
        self.v = laenge / sek if sek else 0

    def bewege(self, laenge, gef, v, anlauf=False, auslauf=False, kurven=0.0, art=None, halt=None):
        """laenge Meter horizontal mit gef Prozent Gefälle (negativ = bergauf) bei v m/s; anlauf/auslauf: 4 s Beschleunigen bzw. Bremsen; kurven: Querversatz (m) der Schwünge (Wellenlänge 60 m)."""
        steps = []
        if anlauf:
            steps += [v * f for f in (0.25, 0.5, 0.75, 1.0)]
        rest_aus = sum(v * f for f in (1.0, 0.75, 0.5, 0.25)) if auslauf else 0.0
        rest = laenge - sum(steps) - rest_aus
        n = max(0, int(rest // v))
        steps += [v] * n
        steps.append(max(0.0, rest - n * v))
        if auslauf:
            steps += [v * f for f in (0.75, 0.5, 0.25)] + [v * 0.25]
        # Längen anpassen, damit die Summe stimmt
        s = sum(steps)
        steps = [x * laenge / s for x in steps] if s else steps
        x = 0.0
        q_alt = 0.0
        for d in steps:
            x += d
            q = kurven * math.sin(2 * math.pi * x / 60.0) if kurven else 0.0
            self._schritt(d, -d * gef / 100.0, lateral=q - q_alt)
            q_alt = q
        return laenge

    def abfahrt(self, laenge, gef, v, kurven=0.0, teile=None):
        """Abfahrt: bei teile eine Liste [(laenge, gef), …] statt eines gleichmäßigen Gefälles (z. B. kurzer Gegenanstieg mit negativem Gefälle)."""
        a0, la0, lo0 = self.alt, self.lat, self.lon
        teile = teile or [(laenge, gef)]
        gesamt = sum(l for l, _ in teile)
        for k, (l, g) in enumerate(teile):
            self.bewege(l, g, v, anlauf=(k == 0), auslauf=(k == len(teile) - 1), kurven=kurven)
        self.v = 0.0
        self.soll.append({"art": "abfahrt", "strecke": gesamt, "verlust": a0 - self.alt, "gefaelle": (a0 - self.alt) / gesamt * 100, "v": v, "hoehe0": a0, "hoehe1": self.alt})

    def lift(self, laenge, gewinn, v, halt_nach=None, halt=0):
        """Lift: laenge Meter horizontal, gewinn Meter höher, v m/s; optional nach halt_nach Metern ein Halt von halt Sekunden (Lift steht)."""
        a0 = self.alt
        g = -gewinn / laenge * 100.0
        if halt_nach:
            self.bewege(halt_nach, g, v, anlauf=True)
            for _ in range(int(halt)):
                self._schritt(0, 0)
            self.bewege(laenge - halt_nach, g, v, auslauf=True)
        else:
            self.bewege(laenge, g, v, anlauf=True, auslauf=True)
        self.v = 0.0
        self.soll.append({"art": "lift", "strecke": laenge, "gewinn": self.alt - a0, "v": v, "halt": halt})

    # ---- Ausgabe ----
    def punkte(self):
        return [(p["s"], p["lat"], p["lon"], p["alt"], p["v"]) for p in self.pts]

    def gpx(self, **kw):
        return gpx(self.pts, start=self.start, **kw)


def muster_tag(**kw):
    """Ein Skitag mit drei Abfahrten: Gondel, Pause, Abfahrt 1 (22 %), kurze Pause, Sessellift mit Halt, Abfahrt 2 (30 % mit kurzem Gegenanstieg), Mittagspause 10 min, Seilbahn,
    Abfahrt 3 (45 %), Schluss."""
    d = Tag(**kw)
    d.stand(60)
    d.lift(1600, 400, 5.2)
    d.stand(90)
    d.abfahrt(1800, 22, 11.0)
    d.stand(45)
    d.lift(1000, 250, 2.6, halt_nach=500, halt=100)
    d.abfahrt(0, 0, 9.0, teile=[(700, 30), (100, -8), (700, 30)])
    d.stand(600)
    d.lift(2500, 600, 9.5)
    d.abfahrt(800, 45, 7.0)
    d.stand(60)
    return d


def langer_tag(zyklen=12, **kw):
    """Acht Stunden mit viel Rauschen und Schwüngen: je Zyklus Gondel, Abfahrt (22 %), Sessellift mit Halt, Abfahrt (30 %), 5 min Pause."""
    kw = {"rausch_lage": 3.0, "rausch_hoehe": 4.0, "seed": 3, **kw}
    d = Tag(**kw)
    for _ in range(zyklen):
        d.stand(60)
        d.lift(1600, 400, 5.2)
        d.stand(90)
        d.abfahrt(1800, 22, 11.0, kurven=6)
        d.stand(45)
        d.lift(1000, 250, 2.6, halt_nach=500, halt=100)
        d.abfahrt(1500, 30, 9.0, kurven=8)
        d.stand(300)
    return d


def grober_tag(zyklen=18, schritt=14, **kw):
    """3.108.1: Skitag wie von einer Uhr mit grober Abtastung (etwa alle 14 s, rund 1500 Punkte), lange Lifte (3 km, 700 m) und lange Abfahrten mit Schwüngen; gibt (Tag, Punkte alle `schritt` Sekunden) zurück."""
    kw = {"rausch_lage": 2.0, "rausch_hoehe": 2.0, "seed": 5, "alt": 1400.0, "kurs": 40.0, **kw}
    d = Tag(**kw)
    for k in range(zyklen):
        d.kurs = 40.0 + (k % 3) * 6                                           # Lift bergauf, Abfahrt auf einer anderen Piste zurück (der Tag bleibt im selben Skigebiet)
        d.stand(40)
        d.lift(3000, 690, 4.0, halt_nach=1500, halt=40)
        d.stand(30)
        d.kurs = 220.0 + (k % 3) * 6
        d.abfahrt(3000, 23, 10.0, kurven=8)
    d.stand(30)
    return d, d.pts[::schritt]


def gpx(pts, start=START, name="Skitag (synthetisch)", stil="garmin", zeit=True, hoehe=True, mit_erw=True, typ="alpine_skiing"):
    """GPX-Text. stil: "garmin" (gpxtpx: Puls und Geschwindigkeit), "zepp" (ns3:, Puls) oder "schlicht" (nur Lage, Höhe, Zeit)."""
    ns = {"garmin": "gpxtpx", "zepp": "ns3", "schlicht": ""}[stil]
    kopf = '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Meine Touren Test" xmlns="http://www.topografix.com/GPX/1/1"'
    if ns:
        kopf += f' xmlns:{ns}="http://www.garmin.com/xmlschemas/TrackPointExtension/v1"'
    z = [kopf + ">", f"<trk><name>{name}</name><type>{typ}</type><trkseg>"]
    for i, p in enumerate(pts):
        ele = f"<ele>{p['alt']:.1f}</ele>" if hoehe else ""
        tm = f"<time>{(start + timedelta(seconds=p['s'])).strftime('%Y-%m-%dT%H:%M:%SZ')}</time>" if zeit else ""
        erw = ""
        if ns and mit_erw:
            hr = 95 + (i * 7) % 60
            sp = f"<{ns}:speed>{p['v']:.2f}</{ns}:speed>" if stil == "garmin" else ""
            erw = f"<extensions><{ns}:TrackPointExtension><{ns}:hr>{hr}</{ns}:hr>{sp}</{ns}:TrackPointExtension></extensions>"
        z.append(f'<trkpt lat="{p["lat"]:.6f}" lon="{p["lon"]:.6f}">{ele}{tm}{erw}</trkpt>')
    z.append("</trkseg></trk></gpx>")
    return "\n".join(z) + "\n"


def weg(pts):
    """Wahre Weglänge der erzeugten Punkte in Metern (zum Vergleich)."""
    s = 0.0
    for a, b in zip(pts, pts[1:]):
        dy = (b["lat"] - a["lat"]) * R * RAD
        dx = (b["lon"] - a["lon"]) * R * RAD * math.cos(a["lat"] * RAD)
        s += math.hypot(dx, dy)
    return s


if __name__ == "__main__":
    ziel = Path(__file__).with_name("ski_synthetisch.gpx")
    ziel.write_text(muster_tag(rausch_lage=1.5, rausch_hoehe=1.0).gpx(), encoding="utf-8")
    print(ziel, ziel.stat().st_size, "Bytes")
