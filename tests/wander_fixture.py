"""Künstliche Touren für die Tests der Tagesübersicht (3.112.0): Wanderung mit Gipfel und Pausen, Radtour mit Pass, Mehrtagestour (drei Tage), Rundweg ohne Pause, Hin-und-zurück-Tour.
Ein Baukasten (Tour) geht Abschnitte nacheinander ab (gehen: Strecke, Höhe, Geschwindigkeit; halt: Stand mit GPS-Zittern; luecke: Zeit ohne Punkte) und merkt sich die Sollwerte
(Strecke, Aufstieg, Abstieg, Dauer je Abschnitt). Rauschen (Lage und Höhe) mit festem Startwert, also wiederholbar. Echte Touren mit echten Uhren sind hier nicht geprüft; ein echter Track lässt sich
in den Tests mit MT_WANDER_GPX=<Datei> zusätzlich prüfen (die Datei gehört nie ins Repository)."""
import math
import random
from datetime import datetime, timedelta, timezone

RAD = math.pi / 180
R = 6371000.0


class Tour:
    def __init__(self, lat=47.5, lon=11.8, alt=800.0, kurs=45.0, start=None, dt=2, rausch_lage=1.2, rausch_hoehe=0.8, seed=7, kurve=0.35):
        self.lat, self.lon, self.alt, self.kurs = lat, lon, alt, kurs
        self.start = start or datetime(2026, 7, 11, 7, 30, 0, tzinfo=timezone.utc)
        self.t = 0
        self.dt = dt
        self.pts = []
        self.soll = []
        self.rl, self.rh = rausch_lage, rausch_hoehe
        self.rnd = random.Random(seed)
        self.kurve = kurve                  # Grad Kursschwankung je Schritt (Serpentinen, Wege sind nie gerade)
        self.phase = 0.0
        self.v = 0.0
        self._punkt()

    def _punkt(self):
        la, lo, h = self.lat, self.lon, self.alt
        if self.rl:
            la += self.rnd.gauss(0, self.rl) / (R * RAD)
            lo += self.rnd.gauss(0, self.rl) / (R * RAD * math.cos(self.lat * RAD))
        if self.rh:
            h += self.rnd.gauss(0, self.rh)
        self.pts.append({"s": self.t, "lat": la, "lon": lo, "alt": h, "v": self.v})

    def _schritt(self, d, dalt, seit, emit=True):
        b = self.kurs * RAD
        self.lat += d * math.cos(b) / (R * RAD)
        self.lon += d * math.sin(b) / (R * RAD * math.cos(self.lat * RAD))
        self.alt += dalt
        self.t += seit
        self.v = d / seit if seit else 0.0
        if emit:
            self._punkt()

    def gehe(self, strecke, dhoehe, v, kurs=None, art="gehen", schwank=0.12):
        """strecke Meter (horizontal) mit mittlerer Geschwindigkeit v (m/s), dabei dhoehe Meter höher (negativ: tiefer). kurs: neue Richtung in Grad (None: beibehalten)."""
        if kurs is not None:
            self.kurs = kurs
        n = max(2, int(round(strecke / (v * self.dt))))
        a0, s0, t0 = self.alt, 0.0, self.t
        for k in range(n):
            vv = v * (1 + schwank * math.sin(k / 9.0 + self.phase) + self.rnd.gauss(0, 0.04))
            vv = max(0.2, vv)
            d = strecke / n
            self.phase += 0.01
            self.kurs += self.kurve * math.sin(k / 6.0 + self.phase * 3) + self.rnd.gauss(0, 0.15)
            self._schritt(d, dhoehe / n, d / vv if vv else self.dt)
            s0 += d
        self.soll.append({"art": art, "strecke": strecke, "dhoehe": dhoehe, "dauer": self.t - t0, "hoehe0": a0, "hoehe1": self.alt})

    def halt(self, sek, art="halt"):
        a0, t0 = self.alt, self.t
        for _ in range(max(1, int(sek / self.dt))):
            self._schritt(0, 0, self.dt)
        self.v = 0.0
        self.soll.append({"art": art, "strecke": 0.0, "dhoehe": 0.0, "dauer": self.t - t0, "hoehe0": a0, "hoehe1": self.alt})

    def luecke(self, sek, strecke=0.0, dhoehe=0.0, art="luecke"):
        """sek Sekunden ohne Punkte (Uhr aus), dabei strecke Meter weiter."""
        t0 = self.t
        self._schritt(strecke, dhoehe, sek, emit=False)
        self.soll.append({"art": art, "strecke": strecke, "dhoehe": dhoehe, "dauer": self.t - t0})

    def gpx(self, mit_v=False, name="Testtour"):
        z = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="Test" xmlns="http://www.topografix.com/GPX/1/1" xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1"><trk><name>%s</name><trkseg>' % name]
        for p in self.pts:
            tm = (self.start + timedelta(seconds=p["s"])).strftime("%Y-%m-%dT%H:%M:%SZ")
            ext = f"<extensions><gpxtpx:TrackPointExtension><gpxtpx:speed>{p['v']:.2f}</gpxtpx:speed></gpxtpx:TrackPointExtension></extensions>" if mit_v else ""
            z.append(f'<trkpt lat="{p["lat"]:.7f}" lon="{p["lon"]:.7f}"><ele>{p["alt"]:.1f}</ele><time>{tm}</time>{ext}</trkpt>')
        z.append("</trkseg></trk></gpx>")
        return "\n".join(z) + "\n"

    def stuetzen(self):
        """[(lat, lon, alt, ms seit Start)] wie die gespeicherte Strecke einer Tour."""
        return [(p["lat"], p["lon"], p["alt"], p["s"] * 1000) for p in self.pts]


def wanderung(**kw):
    """Tageswanderung: Parkplatz (900 m) – Aufstieg 2 h 20 min durch Wald und Serpentinen auf den Gipfel (2 010 m, 6,8 km, +1 110 m), 20 min Gipfelrast, Abstieg 1 h 20 min zur Hütte (1 380 m, 3,4 km),
    35 min Einkehr, Rest talwärts zurück zum Parkplatz (4,1 km, −480 m) mit Fotohalt von 50 s. 2 s Takt. Erwartung: 3 Etappen (Pausen: Gipfel, Hütte), Pausen 20 und 35 min."""
    w = Tour(alt=900.0, **kw)
    w.halt(60, "start")
    w.gehe(2800, 380, 0.72, 20, "aufstieg1")
    w.halt(50, "foto")                                # Fotohalt: eine Rast unter 2 min, keine Pause
    w.gehe(2400, 440, 0.62, 330, "aufstieg2")
    w.gehe(1600, 290, 0.55, 40, "aufstieg3")
    w.halt(20 * 60, "gipfel")
    w.gehe(2200, -420, 0.80, 110, "abstieg1")
    w.gehe(1200, -210, 0.85, 200, "abstieg2")
    w.halt(35 * 60, "huette")
    w.gehe(4100, -480, 1.05, 250, "abstieg3")
    w.halt(60, "ende")
    return w


def radtour(**kw):
    """Radtour über einen Pass: 62 km, 1 070 m rauf. Talstück (flach, 24 km/h), Passauffahrt (14 km, +760 m, 11 km/h), Café 20 min am Pass, Abfahrt (18 km, −790 m, 38 km/h),
    Mittag 45 min, flaches Rückstück (14 km, +30 m, 22 km/h). 3 s Takt, Geschwindigkeit aus der Uhr. Erwartung: 3 Etappen, Art „rad“."""
    r = Tour(alt=520.0, dt=3, kurve=0.15, **kw)
    r.gehe(16000, 40, 6.6, 85, "tal")
    r.gehe(14000, 760, 3.05, 70, "pass")
    r.halt(20 * 60, "cafe")
    r.gehe(18000, -790, 10.5, 250, "abfahrt")
    r.halt(45 * 60, "mittag")
    r.gehe(14000, 30, 6.1, 265, "rueck")
    return r


def mehrtagestour(**kw):
    """Hüttentour über drei Tage (Mo, Di, Mi): Tag 1 aufwärts zur Hütte (+1 150 m, 9 km, Mittagspause 40 min), Nacht (Uhr aus, Lücke 14 h), Tag 2 über einen Pass (2 900 m) und runter in die nächste Hütte,
    Nacht (die Uhr läuft weiter und liegt 9 h still), Tag 3 Abstieg ins Tal. Erwartung: 3 Tage, Etappen je Tag, kein Abstieg über die Nacht."""
    m = Tour(alt=1250.0, start=datetime(2026, 8, 3, 6, 30, 0, tzinfo=timezone.utc), **kw)
    m.gehe(4200, 600, 0.9, 30, "t1a")
    m.halt(40 * 60, "mittag1")
    m.gehe(4800, 550, 0.8, 350, "t1b")
    m.halt(15 * 60, "huette1")                          # Ankunft, Rast vor der Nacht
    m.luecke(14 * 3600, 0.0, 0.0, "nacht1")
    m.gehe(3600, 520, 0.7, 15, "t2auf")                 # Aufstieg zum Pass (kein Halt, Gipfel schneidet)
    m.gehe(5200, -820, 0.95, 160, "t2ab")
    m.halt(25 * 60, "huette2")
    for _ in range(4):
        m.halt(2 * 3600, "nacht2")                      # Uhr läuft weiter und steht still
    m.gehe(6800, -1100, 1.0, 210, "t3ab")
    m.halt(60, "ende")
    return m


def rundweg_ohne_pause(**kw):
    """Durchgehender Rundweg ohne einen Halt über 10 min: rauf 640 m (4,6 km), runter 640 m (4,6 km). Der Gipfel schneidet die Etappen (2 Etappen: Aufstieg, Abstieg)."""
    w = Tour(alt=700.0, **kw)
    w.gehe(4600, 640, 0.85, 60, "auf")
    w.halt(90, "gipfel")                               # kurze Rast, keine Pause
    w.gehe(4600, -640, 1.0, 200, "ab")
    return w


def hin_und_zurueck(**kw):
    """Flacher Weg am See: 4 km hin, 8 min Eis (Rast unter 10 min, keine Pause), 4 km über denselben Weg zurück. Der Wendepunkt schneidet (2 Etappen)."""
    h = Tour(alt=400.0, kurve=0.05, **kw)
    h.gehe(4000, 6, 1.35, 90, "hin")
    h.halt(8 * 60, "eis")
    h.gehe(4000, -6, 1.4, 270, "zurueck")
    return h


def alle():
    return {"wanderung": wanderung(), "rad": radtour(), "mehrtag": mehrtagestour(), "rund": rundweg_ohne_pause(), "hinzurueck": hin_und_zurueck()}
