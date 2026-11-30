"""3.80.0 – Schnellere Statistik-/Auswertungsseiten: Versionsstellen, Vergleich alt/neu (gleiche Ergebnisse), Vorwärmen, Zwischenspeicher und Zeitgrenzen.
Daten sind synthetisch (Zufallswege mit festem Startwert); „alt“ = die bis 3.79.1 gültigen Rechenwege als Referenz im Test."""
import json
import math
import random
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.test_core import fresh  # noqa: F401
from tests.test_version_3765 import _walk
from app import config, db, gpxtools, memo, more2, puls, routes, steigung, vorwaermen, wiederholungen
from app.gpxtools import TZ

ROOT = Path(__file__).resolve().parent.parent


def test_version_3800():
    assert config.VERSION.startswith("3.80.0 · Meine Touren")
    assert 'SL_APPV = "3.80.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v186"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.80.0.md").read_text(encoding="utf-8").startswith("# 3.80.0")
    assert "3.80.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.80.0" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "3.80.0" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- Daten
def _gpx(pts, t0, hr=True):
    out = ['<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1" xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1"><trk><type>hiking</type><trkseg>']
    for j, p in enumerate(pts):
        tt = (t0 + timedelta(seconds=p[3] / 1000)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ext = f"<extensions><gpxtpx:TrackPointExtension><gpxtpx:hr>{110 + (j * 7) % 40}</gpxtpx:hr></gpxtpx:TrackPointExtension></extensions>" if hr else ""
        out.append(f'<trkpt lat="{p[0]:.5f}" lon="{p[1]:.5f}"><ele>{500 + 80 * math.sin(j / 25):.1f}</ele><time>{tt}</time>{ext}</trkpt>')
    out.append("</trkseg></trk></gpx>")
    return "".join(out)


def _daten(n=60, seed=5):
    """n Touren: jede vierte wiederholt die vorige; Strecken (routes), GPX (jede zweite mit Puls), Tourenzeilen."""
    rnd = random.Random(seed)
    config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
    base = datetime(2026, 11, 20, 9, tzinfo=TZ)
    prev = None
    for i in range(n):
        ts = int((base - timedelta(days=i * 3)).timestamp())
        if i % 4 == 1 and prev:
            pts = [(p[0] + rnd.uniform(-1e-5, 1e-5), p[1] + rnd.uniform(-1e-5, 1e-5), p[2], p[3]) for p in prev]
        else:
            la, lo = 47.2 + rnd.random() * 0.3, 10.5 + rnd.random() * 0.4
            pts = [(a, b, 500 + 60 * math.sin(j / 20), j * 12000) for j, (a, b, _c, _d) in enumerate(_walk(rnd, la, lo, 240, 0.0004))]
        prev = pts
        tid = f"t{i}"
        db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,'t')",
                   (tid, tid, "hike", ts, ts + 3000, 9000 + i, 3000, 300, 290, pts[0][0], pts[0][1], ))
        routes.store(tid, pts)
        if i % 3 != 2:
            (config.TRACK_DIR / f"{tid}.gpx").write_text(_gpx(pts, datetime.fromtimestamp(ts, tz=TZ), hr=(i % 2 == 0)))


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


# ---------------------------------------------------------------- Vergleich alt/neu
def test_parse_time_und_gpx_punkte_wie_vorher():
    def alt_time(t):
        t = re.sub(r"\.\d+", "", t.strip())
        if not re.search(r"(Z|[+-]\d\d:?\d\d)$", t):
            t += "Z"
        t = t.replace("Z", "+00:00")
        return datetime.fromisoformat(t).astimezone(timezone.utc)
    for t in ("2026-05-01T09:30:00Z", "2026-05-01T09:30:00.123Z", "2026-05-01T09:30:00+02:00", "2026-05-01T09:30:00", " 2026-05-01T09:30:00Z ", "2026-05-01T09:30:00-0530", "2026-05-01 09:30:00Z"):
        assert gpxtools.parse_time(t) == alt_time(t) and gpxtools.parse_time(t).utcoffset() == alt_time(t).utcoffset()
    for bad in ("kaputt", "2026-13-01T09:30:00Z", "2026-05-01T09:3x:00Z"):
        with pytest.raises(ValueError):
            gpxtools.parse_time(bad)

    def alt_pts(text):
        head = re.sub(r"<trkpt\b.*", "", text, flags=re.S)
        m = re.search(r"<type>([^<]*)</type>", head)
        pts = []
        for m2 in re.finditer(r"<trkpt\b([^>]*)>(.*?)</trkpt>", text, flags=re.S):
            attr, inner = m2.group(1), m2.group(2)
            lat = re.search(r"lat\s*=\s*[\"']([^\"']+)[\"']", attr)
            lon = re.search(r"lon\s*=\s*[\"']([^\"']+)[\"']", attr)
            ele = re.search(r"<ele>([^<]*)</ele>", inner)
            t = re.search(r"<time>([^<]*)</time>", inner)
            if lat and lon and t:
                hr = re.search(r"<(?:\w+:)?hr>\s*([^<\s]*)\s*</(?:\w+:)?hr>", inner)
                pts.append((float(lat.group(1)), float(lon.group(1)), ele.group(1) if ele else "", t.group(1), gpxtools._hr_ok(hr.group(1)) if hr else None))
        return (m.group(1) if m else ""), pts
    rnd = random.Random(1)
    pts = _walk(rnd, 47.5, 11.0, 80, 0.0003)
    for hr in (True, False):
        text = _gpx(pts, datetime(2026, 5, 1, 9, tzinfo=TZ), hr)
        assert gpxtools._points_gpx_hr(text) == alt_pts(text)
    assert gpxtools._points_gpx_hr("<gpx><trk></trk></gpx>") == alt_pts("<gpx><trk></trk></gpx>")


def test_cover_mit_streifen_wie_ohne():
    rnd = random.Random(7)
    for _ in range(40):
        la, lo = 47 + rnd.random() * 0.3, 10 + rnd.random() * 0.3
        line = [(p[0], p[1]) for p in _walk(rnd, la, lo, rnd.choice([5, 30, 250]), rnd.choice([0.0002, 0.001, 0.01]))]
        if rnd.random() < .3:
            line.insert(len(line) // 2, (line[0][0] + 0.3, line[0][1]))             # langer Sprung (> 2 km) wie bei einem GPS-Fehler
        other = [(p[0] + rnd.uniform(-0.0006, 0.0006), p[1] + rnd.uniform(-0.0006, 0.0006)) for p in line[:: max(1, len(line) // 40)]]
        samp = other + [(la + rnd.uniform(-.01, .01), lo + rnd.uniform(-.01, .01)) for _ in range(15)]
        cos = math.cos(math.radians(la))
        bands = wiederholungen._bands(line)
        for r in (30, 60, 120):
            assert wiederholungen._cover(samp, line, r, cos, bands) == wiederholungen._cover(samp, line, r, cos)


def test_wiederholungen_gleich_mit_und_ohne_streifen(monkeypatch):
    _daten(48)
    memo._C.clear()
    neu = wiederholungen.api_repeats()
    assert neu and any(v["n"] >= 2 for v in neu.values())
    memo._C.clear()
    monkeypatch.setattr(wiederholungen, "_bands", lambda line: None)                   # Referenz: alle Abschnitte prüfen
    assert wiederholungen.api_repeats() == neu


def test_grid_wie_bisect_version():
    rnd = random.Random(3)
    for _ in range(25):
        n = rnd.randint(12, 300)
        d = [0.0]
        for _i in range(n - 1):
            d.append(d[-1] + (0 if rnd.random() < .1 else rnd.uniform(0.5, 40)))               # auch gleiche Strecken-Werte hintereinander
        h = [500 + rnd.uniform(-5, 5) * i / 10 for i in range(n)]
        mt = [i * 3.7 for i in range(n)]
        if d[-1] < 20:
            continue
        sm, tim = steigung._grid((d, h, mt))
        N = int(d[-1] // steigung.STEP) + 1
        alt = [steigung._interp(d, h, i * steigung.STEP) for i in range(N)]
        t2 = [steigung._interp(d, mt, i * steigung.STEP) for i in range(N)]
        w = steigung.SMOOTH_STEPS // 2
        ref = [sum(alt[max(0, i - w):min(N, i + w + 1)]) / (min(N, i + w + 1) - max(0, i - w)) for i in range(N)]
        assert tim == t2 and sm == ref


# ---------------------------------------------------------------- Zwischenspeicher: gleich wie frisch gerechnet, Invalidierung
def test_tempo_zwischenspeicher_gleich_frisch_und_wird_ungueltig():
    _daten(40)
    steigung._ST.clear()
    a = steigung.stats()
    assert a["offen"] == 0 and a["gruppen"]["wandern"]["touren"] > 5 and steigung._ST
    key = next(iter(steigung._ST))
    assert steigung.stats() == a and steigung.stats() is not steigung.stats()           # Kopie: Änderungen des Aufrufers schaden dem Speicher nicht
    steigung.stats()["gruppen"]["wandern"]["touren"] = -1
    assert steigung.stats() == a
    steigung._ST.clear()
    assert steigung.stats() == a                                                         # frisch gerechnet = zwischengespeichert
    # Änderung an den Touren: Speicher wird ungültig (hier: Tour ausblenden ist unerheblich, wir fügen eine Tour mit Strecke hinzu)
    rnd = random.Random(99)
    pts = [(a_, b_, 500 + 40 * math.sin(j / 20), j * 12000) for j, (a_, b_, _c, _d) in enumerate(_walk(rnd, 47.3, 10.7, 240, 0.0004))]
    ts = int(datetime(2026, 11, 29, 9, tzinfo=TZ).timestamp())
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status) VALUES('neu','neu','hike',?,?,12000,3000,300,290,'t')", (ts, ts + 3000))
    routes.store("neu", pts)
    b = steigung.stats()
    assert b["gruppen"]["wandern"]["touren"] == a["gruppen"]["wandern"]["touren"] + 1
    assert steigung._ST[key][0] != 0


def test_teilergebnis_wird_nicht_gespeichert():
    _daten(20)
    steigung._ST.clear()
    r = steigung.stats(budget_s=0)
    assert r["offen"] > 0 and not steigung._ST                                           # Zeitbudget leer: unvollständig, nichts gemerkt
    r2 = steigung.stats()
    assert r2["offen"] == 0 and steigung._ST


def test_neuland_invalidierung_bei_neuer_tour():
    _daten(24)
    memo._C.clear()
    more2._NG.update(key=None, val=None)
    a = more2.api_newground()
    assert len(a["tours"]) >= 20
    assert more2.api_newground() is a                                                   # zweiter Aufruf: aus dem Speicher
    ts = int(datetime(2026, 11, 29, 9, tzinfo=TZ).timestamp())
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status) VALUES('zz','zz','hike',?,?,5000,1000,'t')", (ts, ts + 1000))
    routes.store("zz", [(48.5 + j * 0.0003, 11.5, 500, j * 1000) for j in range(30)])
    b = more2.api_newground()
    assert "zz" in b["tours"] and "zz" not in a["tours"]


# ---------------------------------------------------------------- Vorwärmen
def test_vorwaermen_fuellt_alle_speicher_und_antworten_sind_schnell():
    _daten(80)
    memo._C.clear(); steigung._ST.clear(); more2._NG.update(key=None, val=None)
    res = vorwaermen.warm_now()
    assert set(res) == {"tempo", "puls", "hoechste", "karte", "neuland", "wiederholungen", "wanderfuehrer"} and all(v is not None for v in res.values())
    assert vorwaermen._DONE.get(None) == vorwaermen.stand() and steigung._ST
    with _client() as c:
        for ep in ("/api/stats/tempo", "/api/hr/stats", "/api/newground", "/api/repeats", "/api/records/altitude", "/api/routes", "/api/guides/progress"):
            t0 = time.time()
            r = c.get(ep)
            dt = time.time() - t0
            assert r.status_code == 200 and dt < 0.8, (ep, dt)                           # mit Zwischenspeicher: Millisekunden; Schwelle großzügig für langsame Rechner
        assert c.get("/api/hr/stats").json()["tours"]


def test_ergebnisse_nach_vorwaermen_gleich_ohne():
    _daten(40)
    with _client() as c:
        eps = ("/api/stats/tempo", "/api/hr/stats", "/api/newground", "/api/repeats", "/api/records/altitude", "/api/routes", "/api/stats")
        memo._C.clear(); steigung._ST.clear(); more2._NG.update(key=None, val=None)
        kalt = {ep: c.get(ep).content for ep in eps}
        memo._C.clear(); steigung._ST.clear(); more2._NG.update(key=None, val=None)
        vorwaermen.warm_now()
        warm = {ep: c.get(ep).content for ep in eps}
    assert kalt == warm


def test_warm_stats_nur_bei_geaendertem_stand_und_fehler_werden_verschluckt(monkeypatch):
    _daten(12)
    monkeypatch.delenv("MT_NO_WARM", raising=False)
    th = vorwaermen.warm_stats()
    assert th is not None
    th.join(timeout=60)
    assert vorwaermen._DONE.get(None) == vorwaermen.stand()
    assert vorwaermen.warm_stats() is None                                              # Stand unverändert: kein neuer Faden
    assert vorwaermen.warm_stats(force=True) is not None
    vorwaermen._WARM[None].join(timeout=60)
    db.execute("UPDATE tours SET name='x' WHERE id='t1'")                               # Änderung an den Touren: neuer Stand
    assert vorwaermen.stand() != vorwaermen._DONE.get(None)
    th = vorwaermen.warm_stats()
    assert th is not None
    th.join(timeout=60)
    assert vorwaermen._DONE.get(None) == vorwaermen.stand()
    monkeypatch.setattr(puls, "api_hr_stats", lambda: 1 / 0)                            # ein Schritt scheitert: die anderen laufen, Stand gilt nicht als erledigt
    vorwaermen._DONE.clear()
    res = vorwaermen.warm_now()
    assert res["puls"] is None and res["tempo"] is not None and res["neuland"] is not None and None not in vorwaermen._DONE
    monkeypatch.setenv("MT_NO_WARM", "1")
    assert vorwaermen.warm_stats(force=False) is None


def test_tourenliste_startet_vorwaermen(monkeypatch):
    _daten(12)
    monkeypatch.delenv("MT_NO_WARM", raising=False)
    with _client() as c:
        assert c.get("/api/tours").status_code == 200
        for th in list(vorwaermen._WARM.values()):
            th.join(timeout=60)
        assert vorwaermen._DONE
        assert c.get("/api/tours").status_code == 200                                    # zweiter Aufruf: Stand gleich, kein Neustart
