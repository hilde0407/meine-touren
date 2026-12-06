"""3.105.1 Datenpflege „Auffällige Höhe“: „So oft ich alles behebe, die Meldung kommt immer wieder“. Jeder Weg, auf dem eine gezählte Tour nach „Alles Sinnvolle beheben“ weiter
gezählt wurde, ist hier nachgebaut (ohne Netz: Gelände = Formel oder ein Fehler): keine Kacheln, keine/zu wenige Streckenpunkte, Geräte-Flag, Korrektur später entfernt
(Komoot-Abgleich nach Ausreißer-Korrektur), Gleitschirm/echt steil. Dazu: Zählung getrennt in „Vorschläge“ und „nicht automatisch behebbar“ mit Grund, „Als geprüft markieren“
(dauerhaft, rückgängig), „Noch einmal versuchen“, Protokoll."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh, FakeKomoot, _tour as _ktour  # noqa: F401,E402
from tests.test_geraetequalitaet import dem, T0  # noqa: F401,E402
from tests.test_messwerte import _client  # noqa: E402
from tests.test_datenpflege_387 import _beheben, _get, _tour, _tour_row, _wait  # noqa: E402
from app import config, datenpflege as dp, db, devquality, elev, jobs, routes, sync, tracks  # noqa: E402


def _ohne_strecke(tid):
    """Weder Anzeige-Strecke noch Original-GPX (3.105.3: mit Original-GPX baut die Datenpflege die Strecke selbst wieder auf)."""
    routes.path_full(tid).unlink()
    tracks.gpx_file(tid).unlink(missing_ok=True)


@pytest.fixture
def offline(monkeypatch):
    """Kein Internet: jede Geländekachel scheitert."""
    def boom(x, y):
        raise RuntimeError("Geländedaten: HTTP 503")
    monkeypatch.setattr(elev, "_tile", boom)


def _log():
    return "\n".join(jobs.snapshot()["log"])


def _lage(c):
    return c.get("/api/datenpflege/liste/hoehe").json()


def _grund(c, tid):
    return next(t for t in _lage(c)["touren"] if t["id"] == tid)


# ---------------------------------------------------------------- (a) keine Kacheln / kein Internet
def test_kein_netz_tour_wird_nicht_endlos_als_vorschlag_gezaehlt(offline):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    assert _get(c, "hoehe")["n"] == 1 and _get(c, "hoehe")["n_nicht"] == 0
    _beheben(c)
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"]) == (0, 1)                                    # ehrlich: kein Vorschlag mehr, aber auch nicht erledigt
    t = _grund(c, "t1")
    assert t["stand"] == "nicht" and t["grund"] == "kein_dem" and t["versuch"] and "503" in t["detail"]
    j = c.get("/api/datenpflege").json()
    assert j["nicht_behebbar"] == 1 and j["vorschlaege"] == sum(k["n"] for k in j["kategorien"] if not k.get("info")) and next(k for k in j["kategorien"] if k["id"] == "hoehe")["n"] == 0
    assert j["protokoll"][0]["nicht"] == 1 and j["protokoll"][0]["hoehe"] == 0
    assert "nicht automatisch behebbar" in _log() and "Geländekacheln fehlen oder kein Internet: 1" in _log()
    assert not db.one("SELECT 1 x FROM elev_fix WHERE id='t1'")
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["hoehe"]}).status_code == 400      # nichts mehr zu beheben: nichts wird endlos wiederholt


def test_noch_einmal_versuchen_klappt_mit_netz(dem, monkeypatch):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    dp.hoehe_merken("t1", "kein_dem", "Geländedaten: HTTP 503")
    assert _get(c, "hoehe")["n_nicht"] == 1
    r = c.post("/api/datenpflege/hoehe/t1/versuchen").json()
    assert r["ok"] and r["orig_up"] == 2000
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"]) == (0, 0) and db.one("SELECT 1 x FROM elev_fix WHERE id='t1'")
    assert not db.one("SELECT 1 x FROM datenpflege_hoehe WHERE tour_id='t1'")


def test_noch_einmal_versuchen_ohne_netz_meldet_grund(offline):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    r = c.post("/api/datenpflege/hoehe/t1/versuchen").json()
    assert r["ok"] is False and r["grund"] == "kein_dem"
    assert _get(c, "hoehe")["n_nicht"] == 1


def test_obergrenze_neuer_kacheln_ist_kein_dauerfehler(dem):
    """Nur die Obergrenze je Lauf erreicht: die Tour bleibt ein Vorschlag und kommt beim nächsten Lauf dran (die geladenen Kacheln bleiben gespeichert)."""
    c = _client()
    _tour("t1", dist=5000, up=2000)
    db.put("quality_tile_max", "0")
    _beheben(c)
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"]) == (1, 0) and "Obergrenze" in _log()
    db.put("quality_tile_max", "60")
    _beheben(c)
    assert _get(c, "hoehe")["n"] == 0 and db.one("SELECT 1 x FROM elev_fix WHERE id='t1'")


# ---------------------------------------------------------------- (b) keine oder zu wenige Streckenpunkte
def test_ohne_oder_zu_wenige_streckenpunkte(dem):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    _tour("t2", dist=5000, up=2000, start=T0 + 100000)
    _ohne_strecke("t1")
    routes.path_full("t2").write_text(json.dumps([[48.0, 8.0, 800.0, 0]] * 3))
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"]) == (0, 2)
    assert {t["id"]: t["grund"] for t in _lage(c)["touren"]} == {"t1": "ohne_strecke", "t2": "wenig_punkte"}
    assert not any(t["versuch"] for t in _lage(c)["touren"])                       # Wiederholen hilft hier nicht; erst die Strecke holen
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["hoehe"]}).status_code == 400


def test_viele_touren_ohne_strecke_brechen_den_lauf_nicht_ab(dem):
    """Früher zählte „Keine Streckenpunkte vorhanden“ in die Fehlerserie: 5 in Folge brachen den Lauf ab, alle weiteren Touren blieben liegen – und wurden wieder gezählt."""
    c = _client()
    for i in range(6):
        _tour(f"t{i}", dist=5000, up=2000, start=T0 + (6 - i) * 100000)           # t5 ist die älteste: sie kommt zuletzt dran
    assert _get(c, "hoehe")["n"] == 6
    for i in range(5):
        _ohne_strecke(f"t{i}")
    _beheben(c)
    k = _get(c, "hoehe")
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t5'") and (k["n"], k["n_nicht"]) == (0, 5)


# ---------------------------------------------------------------- (c) Gleitschirm, Seilbahn, wirklich steil
def test_gleitschirmflug_ist_nie_ein_hoehenfehler(dem):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    db.execute("UPDATE tours SET sport='paraglide' WHERE id='t1'")
    assert not elev.suspicious(_tour_row("t1"))
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"], k["n_geprueft"]) == (0, 0, 0)
    assert [t["id"] for t in c.get("/api/check").json()["suspicious"]] == []
    # wer sie von Hand korrigiert, darf es (nicht Teil der Sammel-Korrektur); der Aufstieg bleibt sonst unangetastet
    assert _tour_row("t1")["up_m"] == 2000


def test_gleitschirm_mit_offenem_geraete_flag_zaehlt_nicht(monkeypatch):
    _tour("t1", dist=10000, up=300)
    db.execute("UPDATE tours SET sport='paraglide' WHERE id='t1'")
    _flag(monkeypatch, "t1", up_dev=900.0, up_dem=300.0)
    assert dp.hoehe_lage() == {"behebbar": [], "nicht": [], "geprueft": []}


def _flag(monkeypatch, tid, up_dev, up_dem, state="ok", dist=10000):
    row = {"tour_id": tid, "h_state": state, "up_dev": up_dev, "up_dem": up_dem, "h_src": None, "dist_plausible": 1, "dist_ratio": 1.0, "dist_dev_m": dist, "dist_tour_m": dist,
           "gps_jumps": 0, "gps_gap_pct": 0, "hr_bad_pct": 0, "device_id": 1}
    monkeypatch.setattr(devquality, "_current_rows", lambda: ({1: [row]}, {}, {}))


def test_gelaende_selbst_steil_ist_nicht_behebbar_mit_grund(dem, monkeypatch):
    """Seilbahn/wirklich steil: auch das Geländemodell zeigt einen hohen Aufstieg – Beheben änderte nichts, also kein Vorschlag, sondern ein ehrlicher Grund."""
    c = _client()
    _tour("t1", dist=5000, up=2000)
    _flag(monkeypatch, "t1", up_dev=2000.0, up_dem=1900.0, dist=5000)
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"]) == (0, 1)
    t = _grund(c, "t1")
    assert t["grund"] == "steil_echt" and t["detail"] == "1900" and not t["versuch"]
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["hoehe"]}).status_code == 400
    assert not db.one("SELECT 1 x FROM elev_fix WHERE id='t1'")


def test_korrektur_die_weiter_hoch_bleibt_wird_im_protokoll_gesagt(monkeypatch, dem):
    """Das Gelände der Attrappe ist flach; ersetzt man die Rechnung durch einen hohen Wert, steht der Hinweis im Protokoll und die Tour zählt nicht mehr."""
    c = _client()
    _tour("t1", dist=5000, up=2000)
    monkeypatch.setattr(elev, "ascent", lambda v, hyst=4.0: (1500.0, 1500.0))
    _beheben(c)
    assert "wahrscheinlich echt" in _log() and _get(c, "hoehe")["n"] == 0 and _get(c, "hoehe")["n_nicht"] == 0


# ---------------------------------------------------------------- (d) Geräte-Flag
def test_geraete_flag_wird_behoben_und_bleibt_nicht_offen(dem, monkeypatch):
    c = _client()
    _tour("t1", dist=10000, up=300)
    _flag(monkeypatch, "t1", up_dev=900.0, up_dem=300.0)
    assert not elev.suspicious(_tour_row("t1")) and _get(c, "hoehe")["n"] == 1        # nur das Flag meldet die Tour
    _beheben(c)
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='t1'") and _get(c, "hoehe")["n"] == 0


def test_geraete_flag_ohne_netz_ist_nicht_behebbar_und_kann_geprueft_werden(offline, monkeypatch):
    c = _client()
    _tour("t1", dist=10000, up=300)
    _flag(monkeypatch, "t1", up_dev=900.0, up_dem=300.0)
    _beheben(c)
    assert _get(c, "hoehe")["n_nicht"] == 1 and _get(c, "hoehe")["n"] == 0
    assert c.post("/api/datenpflege/hoehe/t1/geprueft").json()["geprueft"] is True
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"], k["n_geprueft"]) == (0, 0, 1)


# ---------------------------------------------------------------- Als geprüft markieren
def test_als_geprueft_markieren_dauerhaft_und_rueckgaengig(dem):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    assert c.post("/api/datenpflege/hoehe/t1/geprueft").json() == {"ok": True, "tour": "t1", "geprueft": True}
    k = _get(c, "hoehe")
    assert (k["n"], k["n_nicht"], k["n_geprueft"]) == (0, 0, 1)
    assert _grund(c, "t1")["stand"] == "geprueft"
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["hoehe"]}).status_code == 400      # kommt nie wieder, auch nicht nach „Neu prüfen“
    assert c.post("/api/datenpflege/pruefen").status_code == 200
    _wait()
    assert _get(c, "hoehe")["n"] == 0 and _tour_row("t1")["up_m"] == 2000                              # die Tour selbst bleibt unverändert
    assert c.delete("/api/datenpflege/hoehe/t1/geprueft").json()["geprueft"] is False
    assert _get(c, "hoehe")["n"] == 1
    assert c.delete("/api/datenpflege/hoehe/t1/geprueft").status_code == 404


def test_markierung_gilt_nur_fuer_denselben_aufstieg(dem):
    """Ändert sich der Aufstieg danach (z. B. neue Daten von Komoot), soll die Tour neu angesehen werden."""
    c = _client()
    _tour("t1", dist=5000, up=2000)
    c.post("/api/datenpflege/hoehe/t1/geprueft")
    db.execute("UPDATE tours SET up_m=2600 WHERE id='t1'")
    assert _get(c, "hoehe")["n"] == 1


def test_markieren_nur_fuer_gemeldete_touren(dem):
    c = _client()
    _tour("t1", dist=5000, up=100)
    assert c.post("/api/datenpflege/hoehe/t1/geprueft").status_code == 409
    assert c.post("/api/datenpflege/hoehe/nix/geprueft").status_code == 404


# ---------------------------------------------------------------- (e) Korrektur wird später wieder entfernt
def _komoot_tour_mit_ausreisser_und_hoehenkorrektur(monkeypatch):
    k = FakeKomoot([_ktour(1, 1_700_000_000, dist=10000, up=2000)])
    monkeypatch.setattr(sync, "_komoot", lambda fresh=False: k)
    sync.refresh_tours(k)
    routes.store("1", [(48.0 + i * 1e-4, 8.0, 800.0, i * 1000) for i in range(80)])
    # Ausreißer wurden angeglichen: Länge und Aufstieg sinken (trackfix), Komoots eigene Werte stehen in track_fix
    db.execute("UPDATE tours SET dist_m=9800, up_m=1900, down_m=1900 WHERE id='1'")
    db.execute("INSERT INTO track_fix(id,orig_dist,orig_dur,dist,dur,removed,excluded,ts,orig_up,orig_down) VALUES('1',10000,7200,9800,7200,2,0,1,2000,2000)")
    elev.fix("1", tile=devquality._tile_factory({"tiles": 99}))                                                       # Höhenkorrektur danach (wie in „Alles Sinnvolle beheben“: erst Ausreißer, dann Höhe)
    return k


def test_komoot_abgleich_entfernt_die_hoehenkorrektur_nicht_mehr(dem, monkeypatch):
    k = _komoot_tour_mit_ausreisser_und_hoehenkorrektur(monkeypatch)
    fix = db.one("SELECT * FROM elev_fix WHERE id='1'")
    assert fix["orig_up"] == 1900                                                  # Ausgangslage, die den Fehler ausgelöst hat: nicht Komoots 2000
    up = db.one("SELECT up_m FROM tours WHERE id='1'")["up_m"]
    sync.refresh_tours(k)                                                          # Komoot hat nichts geändert
    sync.refresh_tours(k)
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='1'"), "Höhenkorrektur ging beim Abgleich verloren: die Meldung käme wieder"
    assert db.one("SELECT up_m FROM tours WHERE id='1'")["up_m"] == up
    assert routes.path_full("1").exists() and dp.hoehe_lage()["behebbar"] == []


def test_komoot_aenderung_nimmt_korrektur_weiter_zurueck(dem, monkeypatch):
    """Hat Komoot selbst etwas geändert, gilt weiter: die lokale Korrektur wird verworfen (sonst stünde sie auf alten Daten)."""
    k = _komoot_tour_mit_ausreisser_und_hoehenkorrektur(monkeypatch)
    k.tours_[0]["up_m"] = 1000
    k.tours_[0]["dist_m"] = 12000
    sync.refresh_tours(k)
    assert not db.one("SELECT 1 x FROM elev_fix WHERE id='1'")


def test_verschwundene_korrektur_ohne_ausreisser_bleibt_wie_bisher(dem, monkeypatch):
    k = FakeKomoot([_ktour(1, 1_700_000_000, dist=10000, up=2000)])
    monkeypatch.setattr(sync, "_komoot", lambda fresh=False: k)
    sync.refresh_tours(k)
    routes.store("1", [(48.0 + i * 1e-4, 8.0, 800.0, i * 1000) for i in range(80)])
    elev.fix("1", tile=devquality._tile_factory({"tiles": 99}))
    sync.refresh_tours(k)
    assert db.one("SELECT 1 x FROM elev_fix WHERE id='1'")


# ---------------------------------------------------------------- Zählung, Anzeige, Rechte, alte Schnittstelle
def test_zeile_zaehlt_ehrlich_und_summe_besteht_nur_aus_vorschlaegen(dem):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    _tour("t2", dist=5000, up=2000, start=T0 + 100000)
    _tour("t3", dist=5000, up=2000, start=T0 + 200000)
    _ohne_strecke("t2")
    c.post("/api/datenpflege/hoehe/t3/geprueft")
    j = c.get("/api/datenpflege").json()
    z = next(k for k in j["kategorien"] if k["id"] == "hoehe")
    assert (z["n"], z["n_nicht"], z["n_geprueft"], z["liste"]) == (1, 1, 1, True)
    assert j["nicht_behebbar"] == 1 and j["vorschlaege"] >= 1
    assert [t["stand"] for t in _lage(c)["touren"]] == ["nicht", "behebbar", "geprueft"]
    v = c.get("/api/datenpflege/vorschau").json()["massnahmen"]
    assert v[0]["id"] == "hoehe" and v[0]["n"] == 1
    assert [t["id"] for t in c.get("/api/check").json()["suspicious"]] == ["t2", "t1"]        # alte Schnittstelle: ohne die als geprüft markierten


def test_stand_verschwindet_wenn_die_hoehe_anders_korrigiert_wurde(offline, dem=None):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    dp.hoehe_merken("t1", "kein_dem", "x")
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts) VALUES('t1',2000,2000,300,300,1)")
    assert dp.hoehe_lage() == {"behebbar": [], "nicht": [], "geprueft": []}
    assert not db.one("SELECT 1 x FROM datenpflege_hoehe WHERE tour_id='t1'")
    elev.restore("t1")                                                           # Korrektur zurückgenommen: die Tour ist wieder ein normaler Vorschlag
    assert dp.hoehe_lage()["behebbar"] == ["t1"]


def test_rueckgaengig_eines_laufs_laesst_nicht_behobene_unberuehrt(dem, monkeypatch):
    c = _client()
    _tour("t1", dist=5000, up=2000)
    _tour("t2", dist=5000, up=2000, start=T0 + 100000)
    _ohne_strecke("t2")
    assert c.post("/api/datenpflege/beheben", json={"kategorien": ["hoehe"]}).status_code == 200
    _wait()
    p = c.get("/api/datenpflege").json()["protokoll"][0]
    assert p["hoehe"] == 1 and p["nicht"] == 0
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": p["batch"]}).json()["zurueck"] == 1
    assert _get(c, "hoehe")["n"] == 1 and _get(c, "hoehe")["n_nicht"] == 1
