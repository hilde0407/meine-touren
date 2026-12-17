"""Erfundene Beispieldaten für die Bilder des Handbuchs (docs/handbuch/bilder_erzeugen.py ruft dieses Skript mit DATA_DIR auf).

Aufruf:  DATA_DIR=<leerer Ordner> python3 docs/handbuch/seed_daten.py
Es entstehen nur erfundene Touren, Fotos (Farbverläufe mit Bergsilhouette), Wanderführer, Ausrüstung, Wetter- und Uhrwerte. Keine echten Namen, Orte von
Privatpersonen oder Adressen; Strecken sind künstliche Schleifen in öffentlich bekannten Wandergebieten (Schwarzwald, Dolomiten, Chiemgauer Alpen).
"""
import io
import json
import math
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from app import config, db, photos, routes, tracks, uhrtraining as ut, wf_beschreibung as wfb   # noqa: E402
from app.gpxtools import TZ   # noqa: E402

HEUTE = datetime.now(TZ)


def gpx(dt, lat, lon, r, n, typ, rot, spd, hr0=0, up=300.0, ele0=600.0, flach=False, teil=1.0):
    """Künstliche Schleife als GPX (Zeit, Höhe, optional Puls). dt = 'JJJJ-MM-TT--hh-mm-ss' (lokale Zeit)."""
    spd = spd * 1.6 if typ == "hiking" else spd           # Wandertempo (sonst meldet die Datenpflege „unplausibel“)
    t0 = datetime.strptime(dt, "%Y-%m-%d--%H-%M-%S").replace(tzinfo=TZ).astimezone(timezone.utc)
    rnd = random.Random(int(t0.timestamp()) % 9973)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / (n - 1) * teil
        rr = r * (1 + 0.35 * math.sin(3 * a + rot) + 0.15 * math.sin(5 * a))
        t = (t0 + timedelta(seconds=spd * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ele = ele0 + (0 if flach else up * 0.5 * (1 - math.cos(a)) * (1 + 0.15 * math.sin(7 * a))) + 6 * math.sin(11 * a) + rnd.random() * 1.5
        ext = ""
        if hr0:
            hr = int(hr0 + 18 * math.sin(2 * a + rot) + 12 * (1 - math.cos(a)) / 2 + rnd.randint(-3, 3))
            ext = f"<extensions><gpxtpx:TrackPointExtension><gpxtpx:hr>{hr}</gpxtpx:hr></gpxtpx:TrackPointExtension></extensions>"
        pts.append(f'<trkpt lat="{lat + rr * math.sin(a + rot) * 0.6:.6f}" lon="{lon + rr * (1 - math.cos(a)) * 0.9:.6f}"><ele>{ele:.1f}</ele><time>{t}</time>{ext}</trkpt>')
    return ('<?xml version="1.0"?><gpx version="1.1" creator="Beispiel" xmlns="http://www.topografix.com/GPX/1/1" '
            'xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1"><trk><type>' + typ + "</type><trkseg>" + "".join(pts) + "</trkseg></trk></gpx>")


# (Datum, Name, Breite, Länge, Radius, Punkte, Sportart, Drehung, Sekunden je Punkt, Ruhepuls-Basis (0 = keiner), Aufstieg, Starthöhe)
TOUREN = [
    ("2025-03-08--09-10-00", "Frühlingsrunde Kandel", 48.06, 8.01, .02, 500, "hiking", 0, 9, 118, 380, 480),
    ("2025-04-19--08-30-00", "Schauinsland Aufstieg", 47.92, 7.90, .03, 700, "hiking", 1, 10, 126, 640, 420),
    ("2025-05-24--10-00-00", "Rheinradweg Etappe", 48.40, 7.85, .06, 900, "cycling", 2, 14, 112, 120, 150),
    ("2025-06-14--07-45-00", "Feldberg Gipfeltour", 47.87, 8.00, .04, 800, "hiking", 3, 11, 124, 820, 880),
    ("2025-07-05--09-00-00", "Schluchtensteig Teil 1", 47.80, 8.20, .05, 800, "hiking", 4, 12, 0, 560, 620),
    ("2025-07-26--08-00-00", "Morgenlauf Dreisam", 47.99, 7.88, .012, 400, "running", 5, 5, 152, 60, 290),
    ("2025-08-16--11-00-00", "Titisee Rundweg", 47.90, 8.15, .025, 600, "hiking", 6, 10, 112, 180, 860),
    ("2025-09-06--09-30-00", "Kaiserstuhl Radrunde", 48.10, 7.65, .05, 900, "cycling", 7, 12, 118, 340, 190),
    ("2025-09-27--08-45-00", "Belchen Überschreitung", 47.82, 7.83, .035, 800, "hiking", 8, 11, 122, 790, 640),
    ("2025-10-11--10-15-00", "Herbstwanderung Münstertal", 47.85, 7.77, .03, 700, "hiking", 9, 11, 0, 520, 420),
    ("2026-03-14--09-00-00", "Rosskopf Frühjahr", 48.03, 7.89, .025, 600, "hiking", 10, 10, 116, 410, 330),
    ("2026-05-09--08-20-00", "Hotzenwald Runde", 47.65, 8.10, .04, 800, "hiking", 11, 11, 120, 460, 760),
    ("2026-06-20--07-30-00", "Schwarzwald Radmarathon", 48.20, 8.20, .09, 1100, "cycling", 12, 13, 126, 1480, 240),
    ("2026-08-01--09-15-00", "Wutachschlucht", 47.78, 8.35, .035, 700, "hiking", 3, 11, 114, 420, 640),
    ("2026-09-12--09-40-00", "Kandelhöhenweg", 48.07, 8.02, .03, 700, "hiking", 13, 11, 0, 1101, 640),
    ("2026-10-03--10-20-00", "Herbstrunde Kandel", 48.05, 8.00, .025, 600, "hiking", 5, 10, 119, 562, 500),
    ("2026-10-24--10-00-00", "Rheinaue Spaziergang", 48.00, 7.79, .02, 500, "walking", 2, 9, 104, 90, 200),
    ("2026-11-07--09-45-00", "Novemberrunde Schönberg", 47.93, 7.80, .03, 700, "hiking", 4, 11, 121, 562, 330),
    ("2026-10-28--17-50-00", "Abendrunde Roßkopf", 48.03, 7.90, .015, 400, "running", 7, 5, 150, 70, 330),
]
WIEDERHOLUNGEN = {"Titisee Rundweg": ("2025-10-05--10-00-00", "2026-04-11--09-30-00", "2026-08-22--10-10-00"),
                  "Schauinsland Aufstieg": ("2025-11-02--09-00-00", "2026-02-15--10-30-00")}
DOLOMITEN = [   # vier Tage, weit weg von zu Hause (Reise)
    ("2026-07-20--08-30-00", "Dolomiten Tag 1 Seiser Alm", 46.54, 11.62, .03, 700, 118, 520, 1850),
    ("2026-07-21--08-00-00", "Dolomiten Tag 2 Langkofel-Runde", 46.50, 11.70, .035, 800, 122, 780, 1900),
    ("2026-07-22--07-45-00", "Dolomiten Tag 3 Rosengarten – Sella", 46.46, 11.64, .04, 900, 124, 1050, 1700),
    ("2026-07-23--08-15-00", "Dolomiten Tag 4 Gardena-Pass", 46.52, 11.78, .03, 700, 117, 640, 2000),
]
FLUG_START = datetime(2026, 7, 4, 9, 0, 0, tzinfo=timezone.utc)


def ski_tag(seed=7):
    """Erfundener Skitag in einem erfundenen Skigebiet (Lage frei erfunden, 47,0 N / 11,0 O): drei Pisten vom selben Gipfel ins selbe Tal, eine Bahn zurück, zehn Abfahrten, Mittagspause.
    2 s Takt, leichtes GPS-Zittern. Gibt Punkte im Format von tests/ski_fixture.py zurück (s, lat, lon, alt, v)."""
    import math as m
    rnd = random.Random(seed); KY = 111320.0; KX = KY * m.cos(m.radians(47.0))
    ox, oy, oz = 0.0, 0.0, 2100.0; tx, ty, tz = 1800.0, -2200.0, 1500.0
    def piste(off, wellen, ph):
        pl = []
        for i in range(1201):
            u = i / 1200.0; seit = off * m.sin(m.pi * u) ** 1.4 + wellen * m.sin(u * m.pi * 5 + ph) * m.sin(m.pi * u)
            pl.append((ox + (tx - ox) * u + seit * 0.77, oy + (ty - oy) * u + seit * 0.63, oz + (tz - oz) * (0.55 * u + 0.45 * (1 - m.cos(m.pi * u)) / 2)))
        return pl
    pisten = {"A": piste(0, 45, 0.3), "B": piste(160, 60, 1.7), "C": piste(-190, 50, 3.1)}
    lift = [(tx + 150 + (ox + 150 - tx - 150) * i / 400.0, ty + (oy - ty) * i / 400.0, tz + 18 + (oz + 18 - tz - 18) * i / 400.0) for i in range(401)]
    out = []
    def laufe(pl, vf, t):
        d = [0.0]
        for a, b in zip(pl, pl[1:]): d.append(d[-1] + m.hypot(b[0] - a[0], b[1] - a[1]))
        pos = 0.0
        while pos < d[-1]:
            i = min(len(pl) - 1, next(k for k, q in enumerate(d) if q >= pos)); out.append((t, *pl[i], max(0.5, vf(pos / d[-1])))); pos += max(0.5, vf(pos / d[-1])) * 2; t += 2
        out.append((t, *pl[-1], 0.0)); return t + 2
    def stehe(pos, t, sek):
        for _ in range(int(sek / 2)): out.append((t, *pos, 0.0)); t += 2
        return t
    t = 0; faktor = [1.0, 0.8, 1.15, 0.9, 1.05, 0.7, 1.1, 0.95, 1.0, 0.85]
    t = stehe(lift[0], t, 120)
    for n, k in enumerate("ABACBCABCA"):
        t = laufe(lift, lambda u: 5.2, t)
        t = stehe(lift[-1], t, 45 * 60 if n == 5 else 25)
        f = faktor[n]; t = laufe(pisten[k], lambda u, f=f: f * (6.5 + 7.0 * m.sin(m.pi * u) ** 0.8), t)
        t = stehe(pisten[k][-1], t, rnd.randint(70, 190))
    return [{"s": tt, "lat": 47.0 + (y + rnd.gauss(0, 1.1)) / KY, "lon": 11.0 + (x + rnd.gauss(0, 1.1)) / KX, "alt": z + rnd.gauss(0, 1.5), "v": v} for (tt, x, y, z, v) in out]


def foto_jpeg(i, w=1200, h=800):
    """Neutrales Beispielfoto: Farbverlauf mit Bergsilhouette (keine Menschen, keine Orte)."""
    from PIL import Image, ImageDraw
    rnd = random.Random(i * 7919)
    top = [(110, 170, 230), (240, 190, 110), (150, 200, 140), (200, 150, 200), (130, 190, 210), (235, 160, 120)][i % 6]
    bot = (40 + 20 * (i % 3), 70, 60)
    im = Image.new("RGB", (w, h))
    dr = ImageDraw.Draw(im)
    for y in range(h):
        k = y / h
        dr.line([(0, y), (w, y)], fill=tuple(int(top[c] * (1 - k) + bot[c] * k) for c in range(3)))
    for lage, farbe in ((0.62, (60, 90, 100)), (0.74, (40, 70, 70)), (0.86, (30, 60, 50))):
        pts = [(0, h)]
        x = 0
        while x <= w:
            pts.append((x, h * lage - rnd.randint(0, int(h * 0.2))))
            x += w // 7
        pts += [(w, h * lage), (w, h)]
        dr.polygon(pts, fill=farbe)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=82)
    return b.getvalue()


def titelbild(i, w=420, h=300):
    return foto_jpeg(i + 40, w, h)


# ---------------------------------------------------------------- Wanderführer (erfundene Bücher und Texte)
B1, B2 = "Wanderführer Hochschwarzwald", "Wanderführer Markgräflerland"
TEXTE = {
    "01 Rund um den Titisee": """01 – Rund um den Titisee
Gemütliche Runde um den See mit vielen Aussichtspunkten und Bademöglichkeiten.
START UND ANREISE
Vom Parkplatz am Seebad Richtung Uferweg. Mit der Bahn bis Titisee, dann zehn Minuten zu Fuß.
WEGVERLAUF
Länge: 14,0 km. Gehzeit 3:30 h, Aufstieg etwa 150 m. Der Weg folgt dem Ufer, quert den Seebach und führt am Nordufer zurück.
EINKEHR
Das Café am Nordufer hat von Mai bis Oktober täglich geöffnet; Kuchen und Kaffee, gute Aussicht auf den See. Öffnungszeiten vorher prüfen.
TIPPS UND BESONDERHEITEN
Am Wochenende ist der Uferweg voll; früh starten. Hunde bitte anleinen.
QUELLEN
Beispieltext für das Handbuch, frei erfunden.""",
    "02 Feldberg-Gipfelrunde": """02 – Feldberg-Gipfelrunde
Anspruchsvolle Runde auf den höchsten Berg des Schwarzwalds mit weitem Blick.
START UND ANREISE
Vom Wanderparkplatz an der Passhöhe. Busverbindung ab dem Bahnhof, Fahrplan beachten.
WEGVERLAUF
Länge: 24,0 km. Gehzeit 6:00 h, Aufstieg 640 m. Der Weg steigt über Almweiden zum Gipfel und kehrt über den Grat zurück.
EINKEHR
Die Hütte am Sattel bietet Suppen und Vesper; im Winter nur am Wochenende geöffnet.
TIPPS UND BESONDERHEITEN
Bei Nebel kaum Sicht; auf dem Gipfel ist es oft windig, warme Kleidung einpacken.
QUELLEN
Beispieltext für das Handbuch, frei erfunden.""",
    "03 Schauinsland und Kappler Wand": """03 – Schauinsland und Kappler Wand
Aufstieg mit steilen Passagen, oben ein Rundblick über Rheinebene und Vogesen.
WEGVERLAUF
Länge: 33,0 km. Gehzeit 8:30 h, Aufstieg 720 m.
EINKEHR
Das Berghaus am Gipfel öffnet ab zehn Uhr; warme Küche bis 17 Uhr.
QUELLEN
Beispieltext für das Handbuch, frei erfunden.""",
    "06 Ravennaschlucht": """06 – Ravennaschlucht
Kurze Wanderung durch eine enge Schlucht mit Wasserfällen und Viadukt.
WEGVERLAUF
Länge: 4,5 km. Gehzeit 1:45 h, Aufstieg 380 m.
TIPPS UND BESONDERHEITEN
Der Schluchtweg ist im Winter gesperrt; nur im Sommer begehbar. Festes Schuhwerk, nach Regen rutschig.
EINKEHR
Der Gasthof am Viadukt hat montags Ruhetag.
QUELLEN
Beispieltext für das Handbuch, frei erfunden.""",
    "02 Belchen-Überschreitung": """02 – Belchen-Überschreitung
Gratwanderung über den Belchen mit Panorama bis zu den Alpen.
WEGVERLAUF
Länge: 17,0 km. Gehzeit 5:00 h, Aufstieg 790 m.
EINKEHR
Das Haus am Gipfel serviert Eintopf und Kuchen; Ruhetag dienstags.
QUELLEN
Beispieltext für das Handbuch, frei erfunden.""",
}


def hav(a, b):
    return 6371000 * 2 * math.asin(math.sqrt(math.sin(math.radians(b[0] - a[0]) / 2) ** 2 + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2))


def wanderfuehrer():
    def route_of(name):
        t = db.one("SELECT id FROM tours WHERE name=? ORDER BY start_ts LIMIT 1", (name,))
        return routes.load(t["id"])

    def thin(p, k=6):
        return [[round(x[0], 5), round(x[1], 5)] for x in p[::k]]

    def add(book, title, pts, up):
        km = round(sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) / 1000, 1)
        gid = db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, title, json.dumps(pts), km, up))
        if title in TEXTE:
            wfb.fuelle(gid, TEXTE[title], bilder=[foto_jpeg(gid * 3 + j, 640, 480) for j in range(3 if "Titisee" in title or "Feldberg" in title else 2)])
        return gid
    tit = thin(route_of("Titisee Rundweg"))
    add(B1, "01 Rund um den Titisee", tit, 180)
    add(B1, "02 Feldberg-Gipfelrunde", thin(route_of("Feldberg Gipfeltour")), 640)
    sch = thin(route_of("Schauinsland Aufstieg"))
    g3 = add(B1, "03 Schauinsland und Kappler Wand", sch + [[sch[-1][0] + 0.003 * j, sch[-1][1] + 0.002 * j] for j in range(1, 40)], 720)
    for i, (t, up) in enumerate((("04 Hinterzarten und Mathisleweiher", 210), ("05 Windgfällweiher", 150), ("06 Ravennaschlucht", 380))):
        g = add(B1, t, [[47.9 + i * 0.03 + j * 0.0006, 8.1 + j * 0.0005] for j in range(60)], up)
    db.execute("UPDATE guide_tours SET my_stars=4, my_note=? WHERE id=?", ("Parkplatz früh voll, Bus ist eine Alternative.", g3))
    add(B2, "01 Vom Kandel nach Waldkirch", thin(route_of("Kandelhöhenweg")), 520)
    add(B2, "02 Belchen-Überschreitung", thin(route_of("Belchen Überschreitung")), 790)
    for i, (t, up) in enumerate((("03 Blauen und Badenweiler", 460), ("04 Kaiserstuhl Rebenpfad", 300))):
        add(B2, t, [[47.75 + i * 0.05 + j * 0.0006, 7.6 + j * 0.0005] for j in range(70)], up)
    wfb.buchtext_fuellen(B1, "Erfundene Beispielroutenführer für den Hochschwarzwald.")
    from app import wf_vorschlag  # noqa: F401


def main():
    db.init()
    config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
    # ---------------- Touren
    for dt, name, la, lo, r, n, typ, rot, spd, hr0, up, e0 in TOUREN:
        tracks.adopt(gpx(dt, la, lo, r, n, typ, rot, spd, hr0, up, e0), name + ".gpx", name=name)
    for dt0, name, la, lo, r, n, typ, rot, spd, hr0, up, e0 in TOUREN:
        for d in WIEDERHOLUNGEN.get(name, ()):
            tracks.adopt(gpx(d, la, lo, r, n, typ, rot, spd, hr0, up, e0), name + ".gpx", name=name)
    # zwei gekürzte Läufe der Titisee-Runde (folgen nur etwa drei Viertel der Buchtour: „nur teilweise“)
    for dt, nm in (("2026-05-23--14-00-00", "Titisee Kurzrunde"), ("2026-06-06--14-10-00", "Titisee Kurzrunde")):
        tracks.adopt(gpx(dt, 47.90, 8.15, .025, 450, "hiking", 6, 10, 112, 140, 860, teil=0.74), nm + ".gpx", name=nm)
    for dt, name, la, lo, r, n, hr0, up, e0 in DOLOMITEN:
        tracks.adopt(gpx(dt, la, lo, r, n, "hiking", 3, 12, hr0, up, e0), name + ".gpx", name=name)
    # Feierabendläufe (wöchentlich, kurz) – damit die Wochenansicht „Belastung und Erholung“ genug Wochen mit Uhr-Daten hat
    for i in range(11):
        d = datetime(2026, 9, 15, 18, 5) + timedelta(days=7 * i)
        tracks.adopt(gpx(d.strftime("%Y-%m-%d--%H-%M-%S"), 48.00, 7.86, .008, 260, "running", 2, 8, 150 + (i % 3) * 4, 40, 300),
                     "Feierabendlauf.gpx", name="Feierabendlauf")
    # Gleitschirmflug (synthetische Spur mit Zeit und Höhe, zwei Thermiken)
    from tests import flug_fixture as F
    sp = F.spur()
    tid = "flug1"
    t0 = int(FLUG_START.timestamp())
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, "Gleitschirmflug Beispielhang", "paraglide", t0, t0 + sp[-1][0], 4600, sp[-1][0], 388, 236, sp[0][1], sp[0][2], "t", "local"))
    tracks.gpx_file(tid).write_text(F.gpx(name="Gleitschirmflug Beispielhang"), encoding="utf-8")
    routes.store(tid, [(la, lo, h, s * 1000) for s, la, lo, h in sp])
    # Bewertungen, Notizen, Ziele, Heimatort
    sterne = {"Feldberg Gipfeltour": 5, "Titisee Rundweg": 4, "Belchen Überschreitung": 5, "Kandelhöhenweg": 4, "Wutachschlucht": 5, "Novemberrunde Schönberg": 4,
              "Dolomiten Tag 3 Rosengarten – Sella": 5, "Herbstrunde Kandel": 4, "Hotzenwald Runde": 4, "Schluchtensteig Teil 1": 5, "Rosskopf Frühjahr": 3, "Gleitschirmflug Beispielhang": 5}
    for t in db.query("SELECT id,name FROM tours"):
        if t["name"] in sterne:
            db.execute("INSERT OR REPLACE INTO tour_rating(id,stars) VALUES(?,?)", (t["id"], sterne[t["name"]]))
    notizen = {"Dolomiten Tag 3 Rosengarten – Sella": "Früh los wegen Gewittergefahr am Nachmittag. Einkehr auf der Hütte am Pass, Gulaschsuppe.",
               "Novemberrunde Schönberg": "Nebel im Tal, oben klare Sicht. Mit der Kamera, Stativ blieb zu Hause.",
               "Wutachschlucht": "Parkplatz um 9 Uhr schon voll. Trittsicherheit nötig, nach Regen rutschig."}
    for t in db.query("SELECT id,name FROM tours"):
        if t["name"] in notizen:
            db.execute("INSERT OR REPLACE INTO tour_notes(id,note) VALUES(?,?)", (t["id"], notizen[t["name"]]))
    for sp_, metrik, ziel in (("", "km", 400), ("", "up", 12000)):
        db.execute("INSERT INTO goals(year,sport,metric,target) VALUES(?,?,?,?)", (HEUTE.year, sp_, metrik, ziel))
    db.put("home_name", "Freiburg im Breisgau")
    db.put("home_lat", "47.9990")
    db.put("home_lng", "7.8421")
    db.put("auto_sync", "0")
    db.put("update_check", "0")
    db.put("photo_only_tracked", "0")
    # ---------------- Fotos entlang einiger Touren
    lib = config.LIB_DIR / "demo"
    lib.mkdir(parents=True, exist_ok=True)
    k = 0
    for t in db.query("SELECT id,name,start_ts,end_ts FROM tours WHERE source='local' ORDER BY start_ts"):
        if t["name"] not in ("Feldberg Gipfeltour", "Kandelhöhenweg", "Titisee Rundweg", "Dolomiten Tag 1 Seiser Alm", "Dolomiten Tag 2 Langkofel-Runde",
                             "Dolomiten Tag 3 Rosengarten – Sella", "Dolomiten Tag 4 Gardena-Pass", "Novemberrunde Schönberg", "Belchen Überschreitung", "Wutachschlucht"):
            continue
        pts = routes.load(t["id"]) or []
        if len(pts) < 10:
            continue
        anz = 7 if "Dolomiten" in t["name"] or t["name"] in ("Feldberg Gipfeltour", "Novemberrunde Schönberg") else 5
        for j in range(1, anz + 1):
            fr = j / (anz + 1)
            p = pts[int(fr * (len(pts) - 1))]
            ts = int(t["start_ts"] + (t["end_ts"] - t["start_ts"]) * fr)
            when = datetime.fromtimestamp(ts, TZ).strftime("%Y:%m:%d %H:%M:%S")
            (lib / f"bsp_{k + 1:02d}.jpg").write_bytes(photos.with_exif_time(foto_jpeg(k), when, p[0], p[1]))
            k += 1
    photos.scan()
    # ---------------- Wetter (erfunden; es wird nie ein Wetterdienst gefragt)
    rnd = random.Random(5)
    for t in db.query("SELECT id,start_ts FROM tours WHERE lat IS NOT NULL"):
        m = datetime.fromtimestamp(t["start_ts"], TZ).month
        mitte = 10 + 11 * math.sin((m - 4) / 12 * 2 * math.pi)
        p = round(max(0, rnd.gauss(1.5, 2.5)), 1) if m not in (6, 7) else round(max(0, rnd.gauss(3, 4)), 1)
        code = 0 if p < .5 else 61 if p < 4 else 63
        db.execute("INSERT OR REPLACE INTO weather(id,js,ts) VALUES(?,?,?)", (t["id"], json.dumps(
            {"tmin": round(mitte - 3, 1), "tmax": round(mitte + 4, 1), "precip": p, "wind": round(8 + rnd.random() * 14), "code": code, "text": "Klar" if code == 0 else "Regen",
             "hours": 5, "snowfall": 0, "snow72": 0, "snow_depth": None}), int(time.time())))
    # ---------------- Ausrüstung
    db.execute("INSERT INTO gear(name,kind,sports,since,until,limit_km,note) VALUES(?,?,?,?,?,?,?)", ("Wanderschuhe Alpin", "Schuhe", "hike", "2025-01-01", "", 400, ""))
    db.execute("INSERT INTO gear(name,kind,sports,since,until,limit_km,note) VALUES(?,?,?,?,?,?,?)", ("Laufschuhe Trail", "Schuhe", "jogging", "2025-03-01", "", 75, ""))
    db.execute("INSERT INTO gear(name,kind,sports,since,until,limit_km,note) VALUES(?,?,?,?,?,?,?)", ("Radschuhe", "Schuhe", "touringbicycle", "2025-01-01", "", 500, ""))
    db.execute("INSERT INTO gear(name,kind,sports,since,until,limit_km,note) VALUES(?,?,?,?,?,?,?)", ("Trekkingstöcke", "Sonstiges", "hike", "2025-01-01", "", None, ""))
    # ---------------- Belastung laut Uhr (Zusatzdateien einiger Touren; Quelle Zepp)
    n = 0
    for t in db.query("SELECT id,start_ts FROM tours WHERE source='local' AND sport IN ('hike','jogging','touringbicycle') ORDER BY start_ts"):
        db.execute("INSERT OR REPLACE INTO tour_source(tour_id,src,name) VALUES(?,?,?)", (t["id"], "zepp", "Beispieluhr"))
        load = 90 + (n * 37) % 120
        ut.store(t["id"], {"v": 1, "geladen": int(time.time()), "summary": {"trackid": str(t["start_ts"]), "dis": "5000", "run_time": "4000", "exercise_load": str(load), "te": "32"},
                           "detail": True, "kilo_pace": None})
        n += 1
    import time as _t
    _time = _t
    def geo_setzen(wo):
        for r in db.query("SELECT id,name FROM tours WHERE " + wo):
            if (r["name"] or "").startswith("Dolomiten"):          # die vier Dolomiten-Tage liegen wirklich in Südtirol, nicht im Schwarzwald
                g = ("Italien", "Südtirol", "Bozen", "Dolomiten")
            elif (r["name"] or "").startswith("Gleitschirm"):
                g = ("Österreich", "Tirol", "Imst", "Ötztal")
            elif (r["name"] or "").startswith("Skitag"):
                g = ("Österreich", "Tirol", "Schwaz", "Zillertal")
            elif (r["name"] or "").startswith("Wanderung zum Musterjoch"):
                g = ("Deutschland", "Bayern", "Miesbach", "Mangfallgebirge")
            else:
                g = ("Deutschland", "Baden-Württemberg", "Breisgau-Hochschwarzwald", "Schwarzwald")
            db.execute("INSERT OR REPLACE INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,?)", (r["id"], *g, int(_time.time())))
    geo_setzen("lat IS NOT NULL")
    # ---------------- Datenpflege: auffällige Höhe (behebbar / nicht behebbar / geprüft) und Namen, die nicht zur Sportart passen
    kand = db.query("SELECT id,name,dist_m FROM tours WHERE source='local' AND sport='hike' AND dist_m BETWEEN 3000 AND 16000 AND name NOT LIKE 'Titisee%' AND name NOT LIKE 'Feldberg%' "
                    "AND name NOT LIKE 'Schauinsland%' AND name NOT LIKE 'Dolomiten%' AND name NOT LIKE 'Gleitschirm%' ORDER BY start_ts DESC LIMIT 3")
    for i, c in enumerate(kand):
        db.execute("UPDATE tours SET up_m=? WHERE id=?", (round(c["dist_m"] / 1000 * 135 + 150 + i * 40), c["id"]))
    from app import datenpflege as dp
    dp.ensure()
    if len(kand) >= 3:
        dp.hoehe_merken(kand[1]["id"], "kein_dem", "Kachelgrenze")
        up = db.one("SELECT up_m FROM tours WHERE id=?", (kand[2]["id"],))["up_m"]
        db.execute("INSERT OR REPLACE INTO datenpflege_hoehe(tour_id,art,grund,detail,sig,ts) VALUES(?,'geprueft','','',?,?)", (kand[2]["id"], round(up or 0), int(_t.time())))
    for sp, wort in (("touringbicycle", "Wanderung"), ("jogging", "Radfahrt")):
        r = db.one("SELECT id,start_ts FROM tours WHERE source='local' AND sport=? ORDER BY start_ts LIMIT 1", (sp,))
        if r:
            d = datetime.fromtimestamp(r["start_ts"], TZ)
            db.execute("UPDATE tours SET name=? WHERE id=?", (f"{wort} {d:%d.%m.%Y %H:%M}", r["id"]))
    # Skitag und Wanderung für die Seiten „Ski“ und „Tagesübersicht“ (ab 3.108.0 / 3.112.0): erfundene Spuren aus den Testbaukästen (Lage 47,0 N / 11,0 O bzw. 47,5 N / 11,8 O, frei erfunden)
    from tests import ski_fixture as SF, wander_fixture as WF
    skitag = ski_tag()
    tracks.adopt(SF.gpx(skitag, start=datetime(2026, 2, 14, 8, 10, 0, tzinfo=timezone.utc), name="Skitag am Beispielhorn"), "Skitag am Beispielhorn.gpx", name="Skitag am Beispielhorn")
    wtour = WF.wanderung(start=datetime(2026, 6, 6, 6, 40, 0, tzinfo=timezone.utc))
    tracks.adopt(wtour.gpx(name="Wanderung zum Musterjoch"), "Wanderung zum Musterjoch.gpx", name="Wanderung zum Musterjoch")
    # Wetter und Region auch für Skitag und Wanderung (sonst melden Datenpflege „Touren ohne Region“ und die Statistik „Wetter holen“, und die App würde das Netz fragen)
    rnd = random.Random(6)
    for t in db.query("SELECT id,start_ts FROM tours WHERE lat IS NOT NULL AND id NOT IN (SELECT id FROM weather)"):
        m = datetime.fromtimestamp(t["start_ts"], TZ).month
        mitte = 10 + 11 * math.sin((m - 4) / 12 * 2 * math.pi)
        db.execute("INSERT OR REPLACE INTO weather(id,js,ts) VALUES(?,?,?)", (t["id"], json.dumps(
            {"tmin": round(mitte - 3, 1), "tmax": round(mitte + 4, 1), "precip": 0.0, "wind": round(8 + rnd.random() * 14), "code": 0, "text": "Klar",
             "hours": 5, "snowfall": 0, "snow72": 0, "snow_depth": None}), int(time.time())))
    geo_setzen("lat IS NOT NULL AND id NOT IN (SELECT id FROM tour_geo)")
    wanderfuehrer()
    db.execute("INSERT INTO devices(name,kind,model,since,until,active,note) VALUES(?,?,?,?,?,?,?)", ("Beispieluhr", "zepp", "Beispielmodell", "2025-01-01", "", 1, ""))
    from app import extras
    extras.auto_backup(max_age_s=0)
    print("seed ok", db.one("SELECT COUNT(*) n FROM tours")["n"], "Touren", k, "Fotos")


if __name__ == "__main__":
    main()
