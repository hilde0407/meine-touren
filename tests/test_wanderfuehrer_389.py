"""3.89.0 – Wanderführer-Fortschritt: neu gewanderte Buchtouren je Jahr (wanderfuehrer.jahre_zaehlen, Feld „jahre“ in /api/guides/progress).
Regel: jede Buchtour zählt einmal, im Jahr ihrer jüngsten verknüpften eigenen Tour (dieselbe Tour, die als „gewandert am …“ erscheint), in der Zeitzone der App."""
import json
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client
from tests.test_wanderfuehrer_3766 import _line, _tour
from app import db, wanderfuehrer as wf

UTC, BERLIN = ZoneInfo("UTC"), ZoneInfo("Europe/Berlin")


def _ts(y, mo, d, h=12, mi=0, tz=UTC):
    return int(datetime(y, mo, d, h, mi, tzinfo=tz).timestamp())


def _x(ts, tour="t"):
    return {"tour": tour if ts is not None else None, "ts": ts}


def test_ohne_verknuepfung_zaehlt_nichts():
    assert wf.jahre_zaehlen([]) == {}
    assert wf.jahre_zaehlen([_x(None), {"tour": None, "ts": None}, {"tour": None, "ts": _ts(2025, 5, 5)}]) == {}      # ohne Tour zählt auch ein verirrter Zeitstempel nicht


def test_je_jahr_gezaehlt_neueste_zuerst():
    ts = [_ts(2024, 3, 1), _ts(2026, 1, 2), _ts(2026, 7, 7), _ts(2025, 9, 9), _x(None)]
    r = wf.jahre_zaehlen([_x(t) if isinstance(t, int) else t for t in ts], UTC)
    assert r == {"2026": 2, "2025": 1, "2024": 1} and list(r) == ["2026", "2025", "2024"]


def test_jahreswechsel_und_zeitzone():
    nacht = _ts(2026, 12, 31, 23, 30)                                    # 23:30 UTC = 00:30 am 1.1.2027 in Berlin
    assert wf.jahre_zaehlen([_x(nacht)], UTC) == {"2026": 1}
    assert wf.jahre_zaehlen([_x(nacht)], BERLIN) == {"2027": 1}
    assert wf.jahre_zaehlen([_x(_ts(2026, 12, 31, 22, 59))], BERLIN) == {"2026": 1}
    assert wf.jahre_zaehlen([_x(_ts(2026, 12, 31, 23, 0))], BERLIN) == {"2027": 1}     # genau Mitternacht Berlin
    assert wf.jahr_von_ts(_ts(2027, 1, 1, 0, 0), UTC) == 2027 and wf.jahr_von_ts(_ts(2026, 12, 31, 23, 59, tz=UTC), UTC) == 2026


def test_zeitzone_der_app_ist_vorgabe(monkeypatch):
    from app import config
    nacht = _ts(2026, 12, 31, 23, 30)
    monkeypatch.setattr(config, "TZ_NAME", "Europe/Berlin")
    assert wf.jahre_zaehlen([_x(nacht)]) == {"2027": 1}
    monkeypatch.setattr(config, "TZ_NAME", "America/Los_Angeles")
    assert wf.jahre_zaehlen([_x(nacht)]) == {"2026": 1}


def test_ungueltige_zeitstempel_fallen_nicht_um():
    assert wf.jahr_von_ts(None) is None and wf.jahr_von_ts("x") is None and wf.jahr_von_ts(float("nan")) is None and wf.jahr_von_ts(10 ** 30) is None
    assert wf.jahre_zaehlen([_x(10 ** 30), _x(float("inf"))]) == {}


def test_viele_buchtouren_bleiben_schnell():
    xs = [{"tour": f"t{i}", "ts": _ts(2015 + i % 12, 1 + i % 12, 1 + i % 28)} for i in range(20000)]
    t0 = time.perf_counter()
    r = wf.jahre_zaehlen(xs)
    assert time.perf_counter() - t0 < 1.5 and sum(r.values()) == 20000 and len(r) == 12


def _buch(book="Rother Test", n=2):
    for i in range(n):
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (book, f"Buchtour {'ABC'[i]}", json.dumps(_line(47.5 + i * 0.05, 11.0)), 3.0, 100))


def test_api_mehrere_touren_je_buchtour_zaehlt_einmal_im_jahr_der_juengsten():
    _buch()
    _tour("alt", "Lauf 2024", _ts(2024, 6, 1), 47.5, 11.0)
    _tour("mitte", "Lauf 2025", _ts(2025, 6, 1), 47.5, 11.0)
    _tour("neu", "Lauf 2026", _ts(2026, 6, 1), 47.5, 11.0)                 # drei volle Läufe der Buchtour A: zählt einmal, 2026
    _tour("b", "Lauf B", _ts(2025, 8, 1), 47.55, 11.0)                      # Buchtour B: 2025
    with _client() as c:
        b = c.get("/api/guides/progress").json()[0]
        assert b["done"] == 2 and b["jahre"] == {"2026": 1, "2025": 1}
        assert sum(b["jahre"].values()) == b["done"]                        # Jahre und „x von y gewandert“ zählen dasselbe
        a = next(x for x in b["tours"] if x["title"] == "Buchtour A")
        assert a["tour"] == "neu" and wf.jahr_von_ts(a["ts"]) == 2026


def test_api_ohne_verknuepfung_und_ohne_buecher():
    with _client() as c:
        assert c.get("/api/guides/progress").json() == []
    _buch()
    with _client() as c:
        b = c.get("/api/guides/progress").json()[0]
        assert b["done"] == 0 and b["jahre"] == {}


def test_api_jahreswechsel_in_der_zeitzone_der_app(monkeypatch):
    from app import config
    monkeypatch.setattr(config, "TZ_NAME", "Europe/Berlin")
    _buch(n=1)
    _tour("silvester", "Silvesterlauf", _ts(2026, 12, 31, 23, 30), 47.5, 11.0)
    with _client() as c:
        b = c.get("/api/guides/progress").json()[0]
        assert b["jahre"] == {"2027": 1}
