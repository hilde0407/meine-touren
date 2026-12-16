"""3.115.1 – Ø Tempo = Strecke durch BEWEGUNGSZEIT überall (app/bewegung.py), nie durch die Gesamtdauer.
Zahlen an einer festen Fixture (Strecke mit Pause), Server-Auswertungen (Tourenliste, Ähnliche Touren, Rückblick, Bestwerte, Kennzahl, Hinweise, PDF-Zeilen),
Rückfall auf die Dauer ohne Zeitstempel und ein statischer Wächter: keine Stelle rechnet ein Tempo mit der Gesamtdauer."""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from app import bausteine_daten, bewegung, db, routes  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
T0 = 1700000000
DAY = 86400


def strecke(pause_s=600, lat0=48.0, lng0=11.0, n=60, schritt_s=30, zeit=True):
    """Rundweg: n Punkte im Abstand von schritt_s Sekunden (je ca. 40 m), in der Mitte steht man pause_s Sekunden (Punkte am selben Ort, alle 30 s)."""
    pts, t = [], 0
    for i in range(n):
        a = 2 * math.pi * i / (n - 1)
        pts.append([lat0 + 0.002 * math.sin(a), lng0 + 0.003 * (1 - math.cos(a)), 500.0, t * 1000 if zeit else None])
        t += schritt_s
        if i == n // 2:
            for _ in range(pause_s // 30):
                pts.append([pts[-1][0], pts[-1][1], 500.0, t * 1000 if zeit else None])
                t += 30
    return pts


def mk(tid, dur, dist, pts, days=0):
    ts = T0 + days * DAY
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES(?,?,?,?,?,?,?,?,?,'t','komoot')",
               (tid, f"Tour {tid}", "hike", ts, ts + dur, dist, dur, 100, 100, ))
    routes.store(tid, pts)


def client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


# ---------------------------------------------------------------- Rechnung
def test_pausen_zahlen_der_fixture():
    pts = strecke(pause_s=600)
    total, pause = bewegung.pausen(pts)
    assert total == (60 - 1) * 30 + 600 and pause == 630              # 59 Schritte à 30 s plus 10 Minuten Halt; der Halt (ab dem Punkt, an dem man stehen bleibt: 630 s) ist die einzige Pause
    # kurzer Halt (unter 3 Minuten) ist keine Pause
    total2, pause2 = bewegung.pausen(strecke(pause_s=120))
    assert pause2 == 0 and total2 == 59 * 30 + 120
    # ohne Zeit: keine Bewegungszeit
    assert bewegung.pausen(strecke(zeit=False)) is None and bewegung.pausen([]) is None and bewegung.pausen(None) is None


def test_bewegungszeit_nie_laenger_als_dauer_und_ohne_passende_zeit_keine():
    mk("a", 3000, 5000, strecke(pause_s=600))                             # Strecke 2370 s, davon 630 Pause -> 1740 s Bewegung
    assert bewegung.moving_s("a", 3000) == 1740
    assert bewegung.moving_s("a", 1500) == 1500                           # gespeicherte Dauer kürzer: gilt als Obergrenze
    assert bewegung.moving_s("a", 6000) is None                           # Zeit der Strecke unter der halben Dauer: Zeitstempel passen nicht zur Tour -> keine Bewegungszeit
    mk("o", 3000, 5000, strecke(zeit=False))
    assert bewegung.moving_s("o", 3000) is None
    assert bewegung.of("gibtsnicht") == {"status": "keine_strecke"}


def test_rueckfall_ist_die_dauer_und_tempo_rechnet_mit_bewegungszeit():
    assert bewegung.stunden({"mv_s": 1800, "dur_s": 3600}) == 0.5
    assert bewegung.stunden({"mv_s": None, "dur_s": 3600}) == 1.0       # Rückfall: Dauer (ohne andere Beschriftung)
    assert bewegung.stunden({"dur_s": None}) == 0
    assert bewegung.tempo_kmh({"dist_m": 5000, "mv_s": 3600, "dur_s": 7200}) == 5.0
    assert bewegung.tempo_kmh({"dist_m": 5000, "mv_s": None, "dur_s": 7200}) == 2.5
    assert bewegung.tempo_kmh({"dist_m": 5000, "dur_s": 0}) is None and bewegung.tempo_kmh({"dist_m": None, "dur_s": 100}) is None


def test_zwischenspeicher_je_tour_und_neu_bei_geaenderter_strecke():
    mk("a", 3000, 5000, strecke(pause_s=600))
    assert bewegung.moving_s("a", 3000) == 1740
    assert bewegung.cache_path("a").exists()
    assert bewegung.moving_s("a", 3000, allow_compute=False) == 1740       # aus dem Zwischenspeicher
    routes.store("a", strecke(pause_s=1200))                                 # Strecke geändert: Signatur ungültig, neu gerechnet
    assert bewegung.of("a")["pause_s"] == 1230
    assert db.one("SELECT dur_s FROM tours WHERE id='a'")["dur_s"] == 3000   # nichts in der Datenbank umgeschrieben


# ---------------------------------------------------------------- Auswertungen an der Fixture
def test_tourenliste_hat_mv_s_und_server_auswertungen_nehmen_bewegungszeit():
    mk("t1", 3000, 5000, strecke(pause_s=600), days=0)            # 1740 s Bewegung: 5 km / (1740/3600 h) = 10,34 km/h; durch die Dauer wären es 6,0
    mk("t2", 3000, 5000, strecke(pause_s=600), days=400)
    c = client()
    ts = {t["id"]: t for t in c.get("/api/tours").json()}
    assert ts["t1"]["mv_s"] == 1740 and ts["t1"]["dur_s"] == 3000       # Dauer bleibt, wie gespeichert
    soll = round(5000 / 1000 / (1740 / 3600), 2)
    assert soll == 10.34
    d = c.get("/api/tours/t2/aehnliche").json()
    assert d["status"] == "ok" and all(r["tempo_kmh"] == soll for r in d["touren"]), d
    # Bestwerte (Baustein Statistik): Tempo = Strecke durch Bewegungszeit; die Mindestwerte 3 km und 30 Minuten gelten für die Dauer
    # Strecke und Dauer sind groß genug (5 km, 50 Minuten)
    top = bausteine_daten.statistik_auswertung(wert="tempo")["top"]
    assert top and top[0]["kmh"] == soll and top[0]["stunden"] == round(3000 / 3600, 3)
    # eigene Kennzahl „tempo“ (gewichtet: Summe Strecke durch Summe Bewegungszeit)
    from app import kennzahl
    rows = [dict(r, dist_m=r["dist_m"]) for r in db.query("SELECT id,dist_m,dur_s,up_m,down_m FROM tours")]
    bewegung.fill(rows)
    assert kennzahl._ratio(rows[0], "tempo") == (5.0, 1740 / 3600, 1.0)
    # Rückblick (Einordnung gegen frühere Touren)
    from app import tourrueckblick
    assert abs(tourrueckblick._werte(dict(rows[0]))["tempo"] - 5000 / 1000 / (1740 / 3600)) < 1e-9


def test_tour_ohne_zeitstempel_nimmt_die_dauer():
    mk("o", 3600, 6000, strecke(zeit=False))
    ts = {t["id"]: t for t in client().get("/api/tours").json()}
    assert ts["o"]["mv_s"] is None
    assert bewegung.tempo_kmh(ts["o"]) == 6.0


def test_pdf_zeilen_je_sportart_nehmen_bewegungszeit():
    from app import pdfgen
    mk("t1", 3000, 5000, strecke(pause_s=600))
    ts = db.query("SELECT * FROM tours")
    rows, foot = pdfgen._activity_rows(ts)
    assert rows[0][6] == "10,3"                       # Ø km/h; durch die Dauer wären es 6,0


# ---------------------------------------------------------------- Wächter
# Stellen, die absichtlich mit der Dauer rechnen (kein „Ø Tempo“ einer Tour), mit Grund
ERLAUBT = {
    "app/static/js/27-planung.js": "Planung: Tempo aus ähnlichen Touren dient der Schätzung der Dauer inklusive Pausen (so beschriftet)",
    "app/static/js/14-trackfix.js": "Zeitkorrektur (Zeitstempel/Dauer prüfen): vergleicht Original und Korrektur der Dauer, kein Ø Tempo",
    "app/static/js/70-gleitschirm-rechnung.js": "Flug: Flugzeit ist Bewegungszeit",
    "app/bewegung.py": "die Definition selbst",
}
JS_MUSTER = [
    re.compile(r"\.km\s*/\s*\(?\s*[a-z]\.h\b"),                    # t.km / t.h, f.km / f.h
    re.compile(r"(?<![\w\"'/])km / h\b"),                         # km / h (Zahl durch Stunden)
    re.compile(r"sm\(a, t => t\.km\)\s*/\s*sm\(a, t => t\.h\)"),
]
PY_MUSTER = [
    re.compile(r"dist(?:_m)?\"?\]?\s*(?:or 0\))?\s*/\s*(?:t|r)\[\"dur_s\"\]\s*\*\s*3\.6"),
    re.compile(r"dist\s*/\s*dur\s*\*\s*3\.6"),
    re.compile(r"/\s*\(r\[\"s\"\]\s*/\s*3600"),
]


def test_waechter_kein_tempo_mit_gesamtdauer():
    funde = []
    for p in sorted((ROOT / "app").rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix not in (".js", ".py") or rel in ERLAUBT or "vendor" in rel or "i18n" in rel:
            continue
        muster = JS_MUSTER if p.suffix == ".js" else PY_MUSTER
        for n, zeile in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if zeile.lstrip().startswith(("//", "#", "*", "/*")):
                continue
            if any(m.search(zeile) for m in muster):
                funde.append(f"{rel}:{n}: {zeile.strip()[:120]}")
    assert not funde, "Tempo mit der Gesamtdauer gerechnet (stattdessen bewegung.stunden/tempo_kmh bzw. tempoKmh(t)):\n" + "\n".join(funde)


def test_waechter_erklaerung_und_alte_woerter():
    js = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "app/static/js").glob("*.js") if "i18n" not in p.name}
    for name, txt in js.items():
        for alt in ("Ø Tempo gesamt", "Ø Tempo in Bewegung", "geteilt durch die gesamte Dauer"):
            assert alt not in txt, (name, alt)
    assert "Strecke durch Bewegungszeit" in js["03-tour.js"] and "Strecke durch Bewegungszeit" in js["08-analyse.js"] and "Strecke durch Bewegungszeit" in js["81-wander-ansicht.js"]
    assert "Strecke durch Bewegungszeit" in (ROOT / "app/pdfgen.py").read_text(encoding="utf-8")
    # Köpfe wie im Tourentagebuch
    ski = js["77-ski-ansicht.js"]
    kopf = ski[ski.index('id="skifigs"'):]
    kopf = kopf[:kopf.index("</div>`;")]
    assert [x for x in re.findall(r'"([A-ZÄÖÜ][^"]+)"\)', kopf)] == ["Abfahrten", "Abstieg", "Höchste Geschwindigkeit"]
    wa = js["81-wander-ansicht.js"]
    kopf = wa[wa.index('id="wafigs"'):]
    kopf = kopf[:kopf.index("</div>`;")]
    assert [x for x in re.findall(r'"([A-ZÄÖÜ][^"]+)"\)', kopf)] == ["Etappen", "Pausen", "Höchste Geschwindigkeit"]


def test_version_3151():
    from app import config
    assert config.VERSION.startswith("3.115.1 · Meine Touren")
    assert 'SL_APPV = "3.115.1"' in (ROOT / "app/static/js/54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v263"' in (ROOT / "app/static/sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs/versionen/3.115.1.md").exists()
