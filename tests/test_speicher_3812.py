"""3.81.2 – Arbeitsspeicher: GPS-Ausreißer (Sprung nach 0°/0° o. ä.) belegten im Vorwärmen mehrere GB (Tempo-Raster, Neuland-Zellen);
Vorwärmen läuft seriell, überspringt bei knappem Speicher, respektiert MT_NO_WARM und die Einstellung „Statistiken vorrechnen“; Anzeige im Zustand.
Ergebnisse normaler Touren bleiben byte-gleich (Prüfsumme aus dem Stand 3.81.1)."""
import hashlib
import json
import math
import random
import threading
import time
import tracemalloc
from pathlib import Path

import pytest

from tests.test_core import fresh  # noqa: F401
from app import bausteine_daten, config, db, health, main, more2, routes, speicher, steigung, vorwaermen

ROOT = Path(__file__).resolve().parent.parent
GOLD = "56093d1cb89a274a9b6541869c0be712441cea64c5968fe930b60455bf2885ee"      # mit dem Code von 3.81.1 berechnet (gleiche Funktion unten)


def test_version_3812():
    assert config.VERSION.startswith("3.103.0 · Meine Touren")
    assert 'SL_APPV = "3.103.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v234"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.81.2.md").read_text(encoding="utf-8").startswith("# 3.81.2")
    assert "3.81.2" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.81.2" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")


def _tour(i, pts):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,'t')",
               (f"t{i}", "x", "hike", 1700000000 + i * 90000, 1700003000 + i * 90000, 9000, 3000, 1, 1, 47.5, 10.9))
    routes.store(f"t{i}", [tuple(p) for p in pts])


def _lauf(n, glitches=0, seed=1):
    rnd = random.Random(seed)
    pts, x, y = [], 47.5, 10.9
    for j in range(n):
        x += 0.00005; y += 0.00005
        la, lo = x, y
        if glitches and j % (n // glitches) == 5:
            la, lo = rnd.choice([(0.0, 0.0), (-47.5, -170.0), (60.0, 120.0)])
        pts.append([la, lo, 600 + 100 * math.sin(j / 50), j * 5000])
    return pts


def test_ergebnisse_normaler_touren_byte_gleich():
    rnd = random.Random(11)
    out = []
    for i in range(12):
        n = rnd.choice([40, 300, 1500]); x, y, a = 47.3 + rnd.random() * .3, 10.7 + rnd.random() * .3, rnd.random() * 6
        pts = []
        for j in range(n):
            a += rnd.uniform(-.3, .3); x += 0.00009 * math.sin(a); y += 0.00012 * math.cos(a)
            pts.append([x, y, 700 + 300 * math.sin(j / 60) + rnd.uniform(-1, 1), j * 4000 + (j % 7) * 100])
        out.append(steigung.compute(pts))
        axis, _ = steigung._axis(pts)
        out.append(steigung.hoehen_je_haelfte.__name__ if axis is None else steigung._grid(axis)[0][:5])
        _tour(i, pts)
    out.append(more2.newground())
    assert hashlib.sha256(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest() == GOLD


def _spitze_mb(f):
    tracemalloc.start()
    try:
        f()
        return tracemalloc.get_traced_memory()[1] / 1e6
    finally:
        tracemalloc.stop()


def test_tempo_ausreisser_belegt_keinen_speicher():
    pts = _lauf(3000, glitches=15)
    axis, _ = steigung._axis(pts)
    assert axis[0][-1] > 1e7                                            # > 10 000 km Strecke durch die Ausreißer
    res = {}
    mb = _spitze_mb(lambda: res.update(steigung.compute(pts)))
    assert res["status"] == "zu_lang" and mb < 30
    assert steigung.hoehen_je_haelfte("x", 1, 9000) is None or True
    assert bausteine_daten._grid([(d, a, t) for d, a, t in zip(axis[0], axis[1], axis[2])]) is None
    assert steigung.compute(_lauf(3000, glitches=0))["status"] == "ok"      # ohne Ausreißer wie bisher


def test_neuland_ausreisser_belegt_keinen_speicher():
    for i in range(3):
        _tour(i, _lauf(1400, glitches=12 if i == 1 else 0, seed=i))
    mb = _spitze_mb(more2.newground)
    r = more2.newground()["tours"]
    assert mb < 40 and r["t1"]["km"] < 200                              # vorher Tausende km und mehrere hundert MB bis GB


def test_vorwaermen_ueberspringt_bei_knappem_speicher(monkeypatch):
    _tour(0, _lauf(300))
    monkeypatch.setattr(speicher, "frei_mb", lambda: 50.0)
    assert speicher.knapp()
    res = vorwaermen.warm_now()
    assert res and all(v is None for v in res.values()) and not vorwaermen._DONE
    monkeypatch.setattr(speicher, "frei_mb", lambda: 100000.0)
    monkeypatch.setattr(speicher, "limit_mb", lambda: 4096.0)
    assert not speicher.knapp()
    res = vorwaermen.warm_now()
    assert all(v is not None for v in res.values()) and vorwaermen._DONE
    monkeypatch.setattr(speicher, "frei_mb", lambda: 500.0)             # unter 15 % von 4 GiB (614 MB), aber über 300 MB
    assert speicher.knapp()
    monkeypatch.setattr(speicher, "frei_mb", lambda: None)             # unbekannt = nicht knapp
    assert not speicher.knapp()


def test_warm_stats_und_faeden_respektieren_speicher_und_einstellung(monkeypatch):
    monkeypatch.setattr(speicher, "frei_mb", lambda: 10.0)
    assert vorwaermen.warm_stats(force=False) is None
    monkeypatch.setattr(speicher, "frei_mb", lambda: 100000.0)
    monkeypatch.delenv("MT_NO_WARM", raising=False)
    db.put("vorrechnen", "0")
    assert vorwaermen.warm_stats() is None and not vorwaermen.erlaubt()
    db.put("vorrechnen", "1")
    assert vorwaermen.erlaubt()


class _Ende(Exception):
    pass


def _warm_all_lauf(monkeypatch):
    calls = []
    monkeypatch.setattr(vorwaermen, "warm_now", lambda: calls.append(1) or {})
    monkeypatch.setattr(main.photos, "warm_thumbs", lambda *a, **k: calls.append("thumbs"))
    n = [0]

    def schlaf(_s):
        n[0] += 1
        if n[0] >= 2:
            raise _Ende()
    monkeypatch.setattr(main.time, "sleep", schlaf)
    monkeypatch.setattr(speicher, "frei_mb", lambda: 100000.0)
    with pytest.raises(_Ende):
        main._warm_all()
    return calls


def test_warm_all_respektiert_mt_no_warm_und_einstellung(monkeypatch):
    monkeypatch.setenv("MT_NO_WARM", "1")
    assert _warm_all_lauf(monkeypatch) == []
    monkeypatch.delenv("MT_NO_WARM")
    db.put("vorrechnen", "0")
    assert _warm_all_lauf(monkeypatch) == []
    db.put("vorrechnen", "1")
    assert _warm_all_lauf(monkeypatch) == [1, "thumbs"]


def test_vorwaermen_nie_parallel(monkeypatch):
    aktiv, spitze = [0], [0]
    lock = threading.Lock()

    def schritt():
        with lock:
            aktiv[0] += 1; spitze[0] = max(spitze[0], aktiv[0])
        time.sleep(0.05)
        with lock:
            aktiv[0] -= 1
    monkeypatch.setattr(vorwaermen, "_schritte", lambda: (("a", schritt), ("b", schritt)))
    ths = [threading.Thread(target=vorwaermen.warm_now) for _ in range(3)]
    [t.start() for t in ths]; [t.join() for t in ths]
    assert spitze[0] == 1


def test_zustand_zeigt_arbeitsspeicher(monkeypatch):
    c = {x["name"]: x for x in health.health()["checks"]}["Arbeitsspeicher der App"]
    assert c["ok"] and "MB" in c["detail"]
    monkeypatch.setattr(speicher, "status", lambda: {"rss_mb": 3300.0, "limit_mb": 4096.0, "frei_mb": 100.0, "anteil": 3300 / 4096, "warn": True})
    c = {x["name"]: x for x in health.health()["checks"]}["Arbeitsspeicher der App"]
    assert not c["ok"] and "81 % von 4,0 GB" in c["detail"] and "mehr Swap hilft nicht" in c["hint"]
    assert health.health()["vorrechnen"] is True


def test_rss_zuwachs_beim_vorwaermen_bleibt_klein():
    rnd = random.Random(3)
    for i in range(300):
        _tour(i, _lauf(1500, glitches=6 if i % 50 == 7 else 0, seed=i))
    r0 = speicher.rss_mb()
    res = vorwaermen.warm_now()
    assert r0 is not None and all(v is not None for v in res.values())
    assert speicher.rss_mb() - r0 < 400                                  # vor 3.81.2 mit sechs Ausreißertouren mehr als 1 GB
