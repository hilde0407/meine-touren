"""3.76.5 – Versionsstellen und der schnellere Wanderführer-Abgleich: Ergebnis wie der alte Abgleich (Vergleichstest), Umriss-Zwischenspeicher, _covered mit Index,
Vorwärmen, Hinweis auf der Seite."""
import json
import math
import random
import time
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import config, db, extras, routes

ROOT = Path(__file__).resolve().parent.parent


def test_version_3765():
    assert config.VERSION.startswith("3.76.5 · Meine Touren")
    assert 'SL_APPV = "3.76.5"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v177"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.76.5.md").read_text(encoding="utf-8").startswith("# 3.76.5")
    assert "3.76.5" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.76.5" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")


def _alt():
    """Der Abgleich bis 3.76.4 (Umriss je Tour einmal, alle Strecken laden, einfaches _covered) als Referenz."""
    def cov(samples, line, r):
        hit = 0
        for p in samples:
            for i in range(len(line) - 1):
                a = line[i]
                if abs(a[0] - p[0]) > 0.01 or abs(a[1] - p[1]) > 0.015:
                    continue
                if extras._seg_dist(p, a, line[i + 1]) <= r:
                    hit += 1; break
        return hit / max(1, len(samples))
    gs = db.query("SELECT id,pts FROM guide_tours ORDER BY book,id")
    out, mine = {}, []
    for t in db.query("SELECT id,start_ts FROM tours ORDER BY start_ts DESC"):
        p = routes.load(t["id"])
        if p and len(p) > 5:
            q = p[::10]
            n = min(40, len(p))
            samp = [(p[int(i * (len(p) - 1) / max(1, n - 1))][0], p[int(i * (len(p) - 1) / max(1, n - 1))][1]) for i in range(n)]
            mine.append((t["id"], t["start_ts"], p, (min(x[0] for x in q), max(x[0] for x in q), min(x[1] for x in q), max(x[1] for x in q)), samp))
    for g in gs:
        line = json.loads(g["pts"]); step = max(1, len(line) // 40)
        la, lo = [p[0] for p in line], [p[1] for p in line]
        a0, a1, o0, o1 = min(la) - 0.02, max(la) + 0.02, min(lo) - 0.03, max(lo) + 0.03
        done = None
        for tid, ts, p, bb, samp in mine:
            if a0 > bb[1] or a1 < bb[0] or o0 > bb[3] or o1 < bb[2]:
                continue
            if cov(line[::step], [(x[0], x[1]) for x in p], 120) >= 0.7 and cov(samp, line, 80) >= 0.4:
                done = (tid, ts); break
        out[g["id"]] = (done, line[0] if line else None)
    return out


def _walk(rnd, lat, lon, n, step):
    out, a = [], rnd.random() * 6.28
    for j in range(n):
        a += rnd.uniform(-.3, .3); lat += step * math.sin(a); lon += step * math.cos(a) * 1.5
        out.append((lat, lon, 500 + j * 0.1, j * 1000))
    return out


def _daten(rnd, nt=40, nb=40):
    now = int(time.time())
    tours = []
    for i in range(nt):
        la, lo = 47 + rnd.random() * 0.6, 10 + rnd.random() * 0.8
        pts = _walk(rnd, la, lo, rnd.choice([4, 6, 80, 400, 1200]), 0.0003)
        tours.append(pts)
        db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status,lat,lng) VALUES(?,?,?,?,?,?,?,?,?,?)", (f"t{i}", f"t{i}", "hike", now - i * 86400, now - i * 86400 + 3600, 9000, 3600, "x", la, lo))
        routes.store(f"t{i}", pts)
    for b in range(nb):
        src = rnd.choice(tours)
        k = b % 4
        if k == 0 and len(src) > 40:                       # folgt einer eigenen Tour (enge Streuung)
            line = [[round(p[0] + rnd.uniform(-1e-4, 1e-4), 5), round(p[1] + rnd.uniform(-1e-4, 1e-4), 5)] for p in src[::max(1, len(src) // 60)]]
        elif k == 1 and len(src) > 40:                     # folgt nur zur Hälfte (Teilüberdeckung um die Schwellen)
            h = src[:len(src) // 2]
            line = [[round(p[0], 5), round(p[1], 5)] for p in h[::max(1, len(h) // 30)]] + [[round(h[-1][0] + 0.02 + j * 0.0005, 5), round(h[-1][1] + j * 0.0005, 5)] for j in range(30)]
        else:
            line = [[round(p[0], 5), round(p[1], 5)] for p in _walk(rnd, 47 + rnd.random() * 0.6, 10 + rnd.random() * 0.8, 70, 0.0005)]
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (f"Buch{b // 10}", f"{b} T", json.dumps(line), 5.0, 100))


def test_abgleich_wie_alter_abgleich_auch_mit_geaenderter_tour():
    from app import memo, more
    rnd = random.Random(11)
    _daten(rnd)
    neu = more._guide_match()
    assert neu == _alt()
    assert sum(1 for v in neu.values() if v[0]) >= 5                     # der Test prüft auch echte Treffer, nicht nur „keine“
    # Neustart (Speicher leer, Umrisse in der Datei) und geänderte Tour (Streckendatei neu geschrieben): weiter dasselbe Ergebnis wie der alte Abgleich
    memo._C.clear()
    assert more._guide_match() == neu
    routes.store("t3", _walk(rnd, 47.2, 10.4, 900, 0.0003))
    memo._C.clear()
    assert more._guide_match() == _alt()


def test_umriss_zwischenspeicher_gueltig_und_ungueltig():
    from app import memo, more
    _daten(random.Random(5), 12, 8)
    more._guide_match()
    f = more._outline_file()
    d = json.loads(f.read_text())
    assert d["v"] == 2 and len(d["t"]) == 12
    e = d["t"]["t1"]
    assert e[0] == [routes.path_full("t1").stat().st_mtime_ns, routes.path_full("t1").stat().st_size]
    p = routes.load("t1")
    bb, samp, fb = more._outline_of(p)
    assert bb == e[1] and [list(x) for x in samp] == e[2] and fb == e[3]
    # unverändert: nicht neu geschrieben
    m = f.stat().st_mtime_ns
    memo._C.clear()
    more._guide_match()
    assert f.stat().st_mtime_ns == m
    # geänderte Strecke: nur diese Tour neu; kaputte Datei: wird still neu aufgebaut
    routes.store("t1", _walk(random.Random(1), 47.1, 10.1, 300, 0.0003))
    memo._C.clear()
    more._guide_match()
    assert json.loads(f.read_text())["t"]["t1"][0] != e[0]
    f.write_text("{kaputt")
    memo._C.clear()
    more._guide_match()
    assert len(json.loads(f.read_text())["t"]) == 12


def test_covered_mit_index_wie_doppelschleife():
    from app import wanderfuehrer as w
    rnd = random.Random(3)
    line = [(p[0], p[1]) for p in _walk(rnd, 47.5, 11.0, 800, 0.0003)]
    for _ in range(30):
        samples = [(47.5 + rnd.uniform(-.03, .03), 11.0 + rnd.uniform(-.04, .04)) for _ in range(40)] + line[::40]
        for r in (80, 120, 400):
            plain = 0
            for p in samples:
                for i in range(len(line) - 1):
                    a = line[i]
                    if abs(a[0] - p[0]) > 0.01 or abs(a[1] - p[1]) > 0.015:
                        continue
                    if w._seg_dist(p, a, line[i + 1]) <= r:
                        plain += 1; break
            assert w._covered(samples, line, r) == plain / len(samples) == w._covered(samples, line, r, w._lat_index(line))


def test_vorwaermen_rechnet_im_hintergrund_und_schluckt_fehler(monkeypatch):
    from app import more
    _daten(random.Random(9), 10, 6)
    more.warm_guides()
    for th in list(more._GUIDE_WARM.values()):
        th.join(timeout=20)
    t0 = time.time()
    r = more.api_guides_progress()
    assert r and time.time() - t0 < 1.0 and more._outline_file().exists()
    monkeypatch.setattr(more, "api_guides_progress", lambda: 1 / 0)
    more.warm_guides()
    for th in list(more._GUIDE_WARM.values()):
        th.join(timeout=20)                                              # kein Fehler nach außen


def test_seite_zeigt_hinweis_nach_zwei_sekunden():
    js = (ROOT / "app" / "static" / "js" / "10-auswertung.js").read_text(encoding="utf-8")
    assert "Der Abgleich ‚schon gewandert‘ wird berechnet, das kann beim ersten Mal etwas dauern." in js and "}, 2000);" in js and 'id="gfslow"' in js
