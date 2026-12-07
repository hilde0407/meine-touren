"""3.105.6: „Mögliche doppelte Touren“ meldet nur Aufzeichnungen, deren Zeiträume übereinanderliegen
(nicht mehrere Flüge/Runden nacheinander vom selben Startplatz)."""
from app import more


def t(i, start, dur, km, lat=47.45, lng=12.17, **kw):
    return dict(id=i, start_ts=start, end_ts=start + dur if dur else None, dur_s=dur, dist_m=km * 1000, lat=lat, lng=lng, **({"source": "local"} | kw))


def test_flüge_nacheinander_sind_keine_doppelten():
    s = 1707990000                       # 15.02.2024
    flüge = [t("a", s, 900, 7.6), t("b", s + 1800, 900, 7.2), t("c", s + 3600, 950, 7.6), t("d", s + 5400, 880, 7.9)]
    assert more.duplicates(flüge) == []


def test_zwei_aufzeichnungen_derselben_tour_sind_doppelt():
    s = 1707990000
    d = more.duplicates([t("a", s, 3600, 10.0), t("b", s + 120, 3540, 10.1, source="komoot")])
    assert [(x["a"], x["b"]) for x in d] == [("a", "b")]


def test_ohne_dauer_gilt_wie_bisher_der_nahe_start():
    s = 1707990000
    assert len(more.duplicates([t("a", s, 0, 10.0), t("b", s + 300, 0, 10.1)])) == 1


def test_gleiche_strecke_am_selben_tag_nacheinander_keine_doppelten():
    s = 1707990000
    assert more.duplicates([t("a", s, 3600, 10.0), t("b", s + 7200, 3500, 10.1)]) == []
