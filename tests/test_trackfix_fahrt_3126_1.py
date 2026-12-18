"""3.126.1 Fahrt oder nur schneller Abschnitt: Klassifikation mit den Zahlen aus Volkers Touren (Wandern, Dauertempo-Grenze 12 km/h).
Künstliche Abschnitte (Länge m / Dauer s / Ø km/h / Lage), kein Netz, keine echten Daten. Fahrt = Ø >= 1,7 x Grenze, Mitte >= 1500 m und 240 s,
Ende/Anfang >= 800 m und 90 s, mind. 8 Punkte, kein Sprung; Ø unter der Grenze nie."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_datenpflege_fahrt_3126 import _client, _pruefen, _zeile, _liste  # noqa: F401,E402
from app import datenpflege as dp, db, tracks, trackfix  # noqa: E402

M = 1 / 111195.0          # Grad Breite je Meter
GRENZE = trackfix.LIMITS["walk"][1]


def _spur(teile, schritt=5):
    """teile = [(Meter, Sekunden) | (Meter, Sekunden, Punkte)] -> Punkte [lat, lon, ele, ms] mit gleichmäßigem Tempo je Teil (Gehen: 6 m je 5 s)."""
    pts, lat, t = [[46.5, 10.0, 1500.0, 0]], 46.5, 0
    for te in teile:
        m, s = te[0], te[1]
        n = te[2] - 1 if len(te) > 2 else max(1, round(s / schritt))
        for k in range(n):
            lat += m / n * M
            t += s * 1000 / n
            pts.append([lat, 10.0, 1500.0, int(t)])
    return pts


def _gehen(sek):
    return (sek * 1.2, sek)


def _abschnitt(lage, m, s, punkte=None):
    teil = (m, s) if punkte is None else (m, s, punkte)
    if lage == "mitte":
        return _spur([_gehen(3600), teil, _gehen(3600)])
    if lage == "ende":
        return _spur([_gehen(3600), teil])
    return _spur([teil, _gehen(3600)])          # anfang


# Volkers Tabelle: (Länge m, Dauer s, Ø km/h, Lage, Punkte | None, Erwartung)
ECHT = [(5095, 381, 48, "ende"), (5451, 852, 23, "ende"), (9264, 863, 39, "ende"), (4194, 411, 37, "ende"), (1896, 117, 58, "ende"), (1821, 136, 48, "ende"),
        (3645, 451, 29, "mitte"), (1967, 254, 28, "ende"), (1229, 101, 44, "ende"), (929, 115, 29, "ende"), (1458, 182, 29, "anfang"), (1091, 188, 21, "ende"),
        (2713, 326, 30, "mitte")]
FALSCH = [(518, 120, 15.5, "mitte"), (445, 97, 16.5, "mitte"), (617, 116, 19, "mitte"), (896, 264, 12.2, "mitte"), (569, 114, 18, "mitte"), (463, 83, 20, "ende"),
          (500, 100, 18, "mitte"), (600, 130, 16.6, "mitte"), (1444, 169, 31, "mitte"), (2450, 565, 15.6, "mitte")]


@pytest.mark.parametrize("m,s,v,lage", ECHT)
def test_echte_fahrt_ist_fahrt(m, s, v, lage):
    fl = trackfix.find_fast(_abschnitt(lage, m, s), GRENZE)
    assert len(fl) == 1 and fl[0]["fahrt"] is True, fl
    assert abs(fl[0]["m"] - m) <= 2 and abs(fl[0]["s"] - s) <= 1 and abs(fl[0]["avg"] - v) < 1


@pytest.mark.parametrize("m,s,v,lage", FALSCH)
def test_falsch_positiv_ist_keine_fahrt(m, s, v, lage):
    fl = trackfix.find_fast(_abschnitt(lage, m, s), GRENZE)
    assert not any(f["fahrt"] for f in fl), fl
    assert all(f["avg"] > GRENZE for f in fl)                                  # ein Kandidat hat nie Ø unter der Grenze


def test_zwei_punkte_sind_keine_fahrt():
    fl = trackfix.find_fast(_abschnitt("mitte", 472, 94, punkte=2), GRENZE)         # 472 m / 94 s / 18 km/h mit nur 2 Punkten
    assert not any(f["fahrt"] for f in fl)
    fl = trackfix.find_fast(_abschnitt("ende", 1500, 60, punkte=3), GRENZE)         # 90 km/h, 3 Punkte: Sprung
    assert not any(f["fahrt"] for f in fl)


def test_gps_spruenge_sind_keine_fahrt():
    for m, s in ((461, 13), (1510, 36)):                                           # 128 und 151 km/h
        fl = trackfix.find_fast(_abschnitt("mitte", m, s), GRENZE)
        assert not any(f["fahrt"] for f in fl), (m, s, fl)


def test_mittel_unter_der_grenze_wird_gekuerzt():
    # 610 m in 208 s = 10,6 km/h: erst 300 m in 60 s (18 km/h), dann langsam (7,5 km/h) – das Zeitfenster darf das nicht als Abschnitt flaggen
    fl = trackfix.find_fast(_spur([_gehen(3600), (300, 60), (310, 148), _gehen(3600)]), GRENZE)
    assert all(f["avg"] > GRENZE for f in fl) and not any(f["fahrt"] for f in fl)
    # Fahrt mit langsamem Auslauf (Parkplatz-Rollen) im Fenster: Rand wird auf das schnelle Stück gekürzt
    fl = trackfix.find_fast(_spur([_gehen(3600), (3000, 240), (100, 120), _gehen(60)]), GRENZE)
    assert len(fl) == 1 and fl[0]["fahrt"] and fl[0]["m"] >= 2950 and fl[0]["avg"] > 40


def test_andere_sportarten_haben_eigene_schwelle():
    laufen = trackfix.LIMITS["run"][1]
    bike = trackfix.LIMITS["bike"][1]
    assert abs(laufen * trackfix.FAHRT_FAKTOR - 37.4) < 0.01 and abs(bike * trackfix.FAHRT_FAKTOR - 85) < 0.01
    # Rad mit 60 km/h (Abfahrt) bleibt Kandidat, mit 88 km/h über Minuten (Motor) ist Fahrt
    assert not any(f["fahrt"] for f in trackfix.find_fast(_abschnitt("mitte", 4000, 240), bike) if f)
    assert [f["fahrt"] for f in trackfix.find_fast(_abschnitt("ende", 5500, 225), bike)] == [True]


def test_regel_steht_in_der_cache_kennung(monkeypatch):
    s0 = dp._limits_sig()
    monkeypatch.setattr(trackfix, "FAHRT_FAKTOR", 2.0)
    monkeypatch.setattr(trackfix, "FAHRT_REGEL", trackfix.FAHRT_REGEL + ":x")
    assert dp._limits_sig() != s0
    assert trackfix.FAHRT_REGEL.startswith("fahrt2:")


# ---- ganze Tour: Kandidat in der Mitte bleibt Kandidat, Fahrt am Ende wird gefunden und gekürzt (Rheingau-Fall) ----
def _gpx(teile):
    from datetime import datetime, timedelta, timezone
    pts, t0 = _spur(teile), datetime(2026, 8, 5, 6, 0, tzinfo=timezone.utc)
    z = "".join(f'<trkpt lat="{p[0]:.6f}" lon="{p[1]:.6f}"><ele>{p[2]:.1f}</ele><time>{(t0 + timedelta(milliseconds=p[3])).strftime("%Y-%m-%dT%H:%M:%SZ")}</time></trkpt>' for p in pts)
    return f'<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>{z}</trkseg></trk></gpx>'


def test_ganze_tour_kandidat_mitte_und_fahrt_am_ende():
    c = _client()
    teile = [_gehen(7200), (1444, 169), _gehen(3600), (518, 120), _gehen(3000), (10000, 900)]          # Rheingau-Art: lange Wanderung (4 h), danach 10 km mit 40 km/h
    tid = tracks.adopt(_gpx(teile), "rheingau.gpx", name="Rheingau")[0]["id"]
    a = trackfix.analyse(tid)
    assert [f["fahrt"] for f in a["fast"]] == [False, False, True] and a["fast"][2]["trim"] == "end"
    fl = trackfix.fahrten(tid)
    assert len(fl) == 1 and fl[0]["k"] == 2 and fl[0]["art"] == "ende" and fl[0]["eindeutig"] is True and 9500 <= fl[0]["m"] <= 10100
    assert trackfix.fahrt_eindeutig(fl)
    _pruefen(c)
    z = _zeile(c)
    assert z["n"] == 1 and z["n_fahrt"] == 1
    assert _liste(c)[tid]["fahrt"]["weitere"] == 0                                    # die beiden kurzen Stücke zählen nicht als weitere Fahrten
    trackfix.fahrt_kuerzen(tid)
    pts = tracks.points_from_gpx(tracks.gpx_file(tid).read_text(encoding="utf-8"))
    assert sum(trackfix.hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) < 19000           # Fahrt weg (10 km), Wanderung samt kurzer Stücke bleibt (~18,5 km)
    assert sum(trackfix.hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) > 17500
    assert trackfix.fahrten(tid) == []


def test_tour_mit_nur_kurzen_schnellen_stuecken_ist_unauffaellig():
    c = _client()
    teile = [_gehen(3600), (518, 120), _gehen(1800), (445, 97), _gehen(1800), (569, 114), _gehen(3600)]
    tid = tracks.adopt(_gpx(teile), "kurz.gpx", name="Kurz")[0]["id"]
    assert trackfix.fahrten(tid) == []
    _pruefen(c)
    assert _zeile(c)["n"] == 0 and tid not in _liste(c)
    a = trackfix.analyse(tid)
    assert not any(f["fahrt"] for f in a["fast"])                                    # sichtbar als Kandidaten, aber nicht vorgewählt
