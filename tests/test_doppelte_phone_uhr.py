"""Prüfung „Mögliche doppelte Touren“ (app/more.py duplicates) mit einem realistischen Paar: dieselbe Wanderung einmal als
1-s-Handy-Aufzeichnung, einmal als Uhr-Aufzeichnung (andere Punktdichte, anderer Start, andere Dauer/Strecke/Höhen).
Synthetische Daten, keine Nutzerdaten. Reine Rechnung auf Tabellenzeilen (kein Server, kein Netz)."""
import itertools

from app import more

S = 1_782_900_000          # beliebiger Wandertag
DAUER = 3 * 3600
KM = 12.0
LAT, LNG = 47.45, 12.17


def zeile(i, start, dur, km, lat=LAT, lng=LNG, **kw):
    return {"id": i, "start_ts": start, "end_ts": start + dur, "dur_s": dur, "dist_m": km * 1000, "lat": lat, "lng": lng, "source": "local"} | kw


def paar(dstart, ddauer, dstrecke, dort_m=0.0, **kw):
    handy = zeile("handy", S, DAUER, KM)
    uhr = zeile("uhr", S + dstart, round(DAUER * (1 + ddauer)), KM * (1 + dstrecke), lat=LAT + dort_m / 111_195, **kw)
    return [handy, uhr]


def test_realistische_abweichungen_werden_alle_erkannt():
    """Start ±2–5 min, Dauer ±10 % (Pausen), Strecke ±1–3 %, Startpunkt bis 150 m daneben: jedes Paar wird gemeldet."""
    fehlt = []
    n = 0
    for ds, du, dd, off in itertools.product((-300, -120, 0, 120, 300), (-0.10, 0, 0.10), (-0.03, -0.01, 0.01, 0.03), (0, 50, 150)):
        n += 1
        if len(more.duplicates(paar(ds, du, dd, off))) != 1:
            fehlt.append((ds, du, dd, off))
    assert n == 180 and fehlt == [], fehlt


def test_start_20_minuten_spaeter_aber_selber_ort_wird_erkannt():
    assert len(more.duplicates(paar(1200, -0.15, 0.02, 100))) == 1


def test_bekannte_grenze_start_ueber_15_min_und_ueber_400_m_entfernt():
    """Ehrlich dokumentiert (nicht gewollt, aber so verhält es sich heute): Beginnt die zweite Aufzeichnung mehr als 15 Minuten später
    UND liegt ihr Startpunkt mehr als 400 m entfernt (Uhr erst nach dem Hüttenweg gestartet), meldet die Prüfung nichts."""
    assert more.duplicates(paar(1200, -0.10, 0.02, 500)) == []
    assert len(more.duplicates(paar(840, -0.10, 0.02, 500))) == 1      # unter 15 Minuten genügt der Zeitabstand


def test_andere_touren_am_selben_tag_sind_keine_doppelten():
    handy = zeile("handy", S, DAUER, KM)
    assert more.duplicates([handy, zeile("abend", S + 5 * 3600, 3600, KM)]) == []                      # nacheinander
    assert more.duplicates([handy, zeile("lang", S + 120, DAUER, KM * 1.5)]) == []                      # Länge > 15 % anders
    assert more.duplicates([handy, zeile("kurz", S + 300, 1800, KM * 0.5, lat=LAT + 0.02)]) == []       # kurze Runde mittendrin


def test_paar_enthaelt_beide_kennungen_und_herkunft():
    d = more.duplicates([zeile("a", S, DAUER, KM), zeile("b", S + 180, DAUER, KM * 1.02, source="komoot")])
    assert d == [{"a": "a", "b": "b", "a_local": True, "b_local": False}]
