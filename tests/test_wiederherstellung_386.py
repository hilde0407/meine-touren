"""3.86.0 „Gehärtete Wiederherstellung“: Vorschau Jetzt/Sicherung mit Warnung, Sicherheitskopie nicht von der Rotation gelöscht, Rückgängig, Ordnerrechte, Abbruch mitten im Tausch.
Nur Wegwerf-Daten (DATA_DIR der Testumgebung, tmp_path als Sicherungsordner)."""
import os
import sqlite3
import sys
import time
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401
from tests.test_wiederherstellung_340 import (_check, _client, _kein_temp, _plan, _run, _sid, _stand, _tour, bak)  # noqa: F401,E402
from app import config, db, extras, wiederherstellung as wh  # noqa: E402


def _alt(p, tage):
    os.utime(p, (time.time() - tage * 86400,) * 2)


# ------------------------------------------------------------------------------------------------ Vorschau und Warnung
def test_vorschau_zaehlt_alles_und_nennt_neueste_tour(bak):
    _tour("a1", tage=30); _tour("a2", tage=20)
    db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id) VALUES('x.jpg',1,1,1,'a1')")
    db.execute("INSERT INTO tour_notes(id,note) VALUES('a1','schön'),('a2','')")
    db.execute("INSERT INTO goals(year,sport,metric,target) VALUES(2026,'hike','km',500)")
    db.execute("INSERT INTO guide_tours(book,title,pts) VALUES('Buch A','t1','[]'),('Buch A','t2','[]'),('Buch B','t3','[]')")
    p = extras.make_backup(str(bak))
    with _client() as c:
        z = _check(c, _sid(p))["zahlen"]["sicherung"]
    assert (z["touren"], z["fotos"], z["notizen"], z["ziele"], z["fuehrer"]) == (2, 1, 1, 1, 2)       # leere Notiz zählt nicht, Wanderführer = Bücher
    assert z["neueste"]["name"] == "Tour a2" and abs(z["neueste"]["ts"] - (time.time() - 20 * 86400)) < 5


def test_warnung_12_touren_neuer_und_weniger_fotos(bak):
    _tour("a1", tage=100)
    p = extras.make_backup(str(bak))
    for i in range(12):
        _tour(f"n{i}", tage=i + 1)
    db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id) VALUES('x.jpg',1,1,1,'n1')")
    vor = _stand()
    with _client() as c:
        v = _check(c, _sid(p))
    w = v["warnung"]
    assert w["warnen"] and w["neuer"] == 12 and w["weniger"] == {"touren": [1, 13], "fotos": [0, 1]} and not w["leer"]
    assert _stand() == vor and _kein_temp()                                            # Vorschau ändert nichts


def test_keine_warnung_wenn_die_sicherung_aktuell_ist_und_leer_wird_benannt(bak):
    _tour("a1")
    p = extras.make_backup(str(bak))
    with _client() as c:
        assert _check(c, _sid(p))["warnung"] == {"neuer": 0, "weniger": {}, "leer": False, "warnen": False}
        for t in db.query("SELECT id FROM tours"):
            db.execute("DELETE FROM tours WHERE id=?", (t["id"],))
        leer = extras.make_backup(str(bak), keep=0, kennung="x")
        _tour("b1"); _tour("b2")
        w = _check(c, _sid(leer))["warnung"]
    assert w["leer"] and w["neuer"] == 2 and w["warnen"]


def test_beschaedigtes_archiv_wird_mit_pruefsumme_erkannt(bak):
    _tour("a1")
    p = extras.make_backup(str(bak))
    b = bytearray(p.read_bytes())
    with zipfile.ZipFile(p) as z:
        zi = z.getinfo("komoot_hub.sqlite")
    start = zi.header_offset + 30 + len(zi.filename) + len(zi.extra) + zi.compress_size // 2          # mitten in den gepackten Daten der Datenbank (Größe unabhängig vom Inhalt)
    for k in range(start, start + min(40, zi.compress_size // 4)):
        b[k] ^= 0xFF
    f = bak / "meine-touren-kaputt.zip"; f.write_bytes(bytes(b))
    vor = _stand()
    with _client() as c:
        r = c.post("/api/restore/check", json={"id": _sid(f)})
    assert r.status_code == 400 and ("Beschädigter Eintrag im ZIP" in r.json()["detail"]) and _stand() == vor and _kein_temp()


def test_integritaetspruefung_der_kopie_lehnt_innen_defekte_datenbank_ab(bak, monkeypatch):
    """Die Umstellung läuft durch, aber integrity_check findet etwas: Ablehnung, nichts verändert."""
    _tour("a1")
    p = extras.make_backup(str(bak))
    orig = db.query

    def q(sql, *a, **k):
        if sql == "PRAGMA integrity_check":
            return [{"integrity_check": "row 3 missing from index idx_x"}]
        return orig(sql, *a, **k)
    monkeypatch.setattr(wh.db, "query", q)
    vor = _stand()
    with _client() as c:
        r = c.post("/api/restore/check", json={"id": _sid(p)})
    assert r.status_code == 400 and "beschädigt" in r.json()["detail"] and "row 3 missing" in r.json()["detail"]
    monkeypatch.undo()
    assert _stand() == vor


# ------------------------------------------------------------------------------------------------ Sicherheitskopie und Rotation
def test_sicherheitskopie_bleibt_bei_rotation_und_nach_30_tagen_geht_sie(bak):
    _tour("a1")
    p = extras.make_backup(str(bak))
    with _client() as c:
        _run(c, _check(c, _sid(p)))
    k = next(bak.glob("*vor-wiederherstellung*.zip"))
    for i in range(5):
        f = bak / f"meine-touren-2020-01-{i + 1:02d}_0300.zip"; f.write_bytes(p.read_bytes()); _alt(f, 200 + i)
    extras.make_backup(str(bak), keep=2)                                              # nächtliche Rotation: behält 2 reguläre Sicherungen
    regulaer = [f for f in bak.glob("*.zip") if extras.VOR_RESTORE not in f.name]
    assert len(regulaer) == 2 and k.is_file()                                         # die Sicherheitskopie zählt nicht mit und bleibt
    _alt(k, 31)
    extras.make_backup(str(bak), keep=2)
    assert not k.exists()


def test_sicherheitskopie_ersetzt_keine_regulaere_sicherung_im_zustand(bak):
    _tour("a1")
    p = extras.make_backup(str(bak)); _alt(p, 3)
    with _client() as c:
        _run(c, _check(c, _sid(p)))
    assert extras.newest_backup() == p                                                # sonst sähe es nach einer frischen Sicherung aus


# ------------------------------------------------------------------------------------------------ Rückgängig
def test_rueckgaengig_wird_angeboten_und_spielt_den_stand_davor_ein(bak):
    _tour("a1")
    p = extras.make_backup(str(bak))
    _tour("b1"); _plan("heute")
    vor = _stand()
    with _client() as c:
        assert c.get("/api/restore/list").json()["rueckgaengig"] is None
        r = _run(c, _check(c, _sid(p)))
        assert {t["id"] for t in db.query("SELECT id FROM tours")} == {"a1"}
        u = c.get("/api/restore/list").json()["rueckgaengig"]
        assert u["name"] == r["sicherheitskopie"] and u["bis_ts"] - u["ts"] == 30 * 86400
        v = _check(c, u["id"])
        assert v["sicherheitskopie"] and v["warnung"]["neuer"] == 0 and v["zahlen"]["sicherung"]["touren"] == 2
        r2 = _run(c, v)
        assert r2["nachher"]["touren"] == 2
    jetzt = _stand()
    for t in vor:
        if t != "settings":
            assert jetzt[t] == vor[t], t


def test_rueckgaengig_verschwindet_nach_30_tagen_und_zeigt_immer_die_juengste(bak):
    _tour("a1")
    p = extras.make_backup(str(bak))
    with _client() as c:
        _run(c, _check(c, _sid(p)))
        k = next(bak.glob("*vor-wiederherstellung*.zip"))
        _alt(k, 31)
        assert c.get("/api/restore/list").json()["rueckgaengig"] is None
        _alt(k, 2)
        assert c.get("/api/restore/list").json()["rueckgaengig"]["name"] == k.name
        _run(c, _check(c, _sid(p)))
        assert c.get("/api/restore/list").json()["rueckgaengig"]["name"] != k.name


def test_ohne_schreibrecht_im_sicherungsordner_bricht_es_ab_mit_ordnerhinweis(bak, monkeypatch):
    _tour("a1")
    p = extras.make_backup(str(bak))
    _tour("b1")
    vor = _stand()

    def verboten(*a, **k):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(extras, "make_backup", verboten)
    with _client() as c:
        v = _check(c, _sid(p))
        r = _run(c, v, 500)
    assert "nichts verändert" in r["detail"] and "Permission denied" in r["detail"] and "Besitzer des Ordners" in r["detail"]
    assert _stand() == vor and _kein_temp()


# ------------------------------------------------------------------------------------------------ Abbruch mitten im Tausch
def test_abbruch_mitten_im_tausch_laesst_den_alten_stand_unveraendert(bak, monkeypatch):
    """Die geprüfte Kopie wird erst beim Tausch beschädigt: SQLite bricht die eine Schreibtransaktion ab, der alte Stand bleibt, die Oberfläche bekommt einen verständlichen Text."""
    _tour("a1")
    for i in range(200):
        db.execute("INSERT INTO tour_notes(id,note) VALUES(?,?)", (f"n{i}", "x" * 500))
    p = extras.make_backup(str(bak))
    _tour("b1"); _plan("heute")
    vor = _stand()
    orig, n = wh.einspielen, []

    def mitten_kaputt(quelle):
        n.append(1)
        if len(n) > 1:                                                                  # der Rückfall (zweiter Aufruf) arbeitet mit der heilen Sicherheitskopie
            return orig(quelle)
        data = bytearray(Path(quelle).read_bytes())
        for k in range(len(data) // 2, len(data) // 2 + 4096):                          # hintere Seiten zerstören: der Fehler tritt erst mitten im Kopieren auf
            data[k] = 0xAB
        Path(quelle).write_bytes(bytes(data))
        return orig(quelle)
    monkeypatch.setattr(wh, "einspielen", mitten_kaputt)
    with _client() as c:
        r = _run(c, _check(c, _sid(p)), 500)
    assert "Das Zurückspielen ist fehlgeschlagen" in r["detail"] and "es ist nichts verloren" in r["detail"]
    assert _stand() == vor and _kein_temp() and db.one("PRAGMA quick_check")["quick_check"] == "ok"
    assert len(list(bak.glob("*vor-wiederherstellung*.zip"))) == 1                      # die Sicherheitskopie bleibt trotzdem liegen


# ------------------------------------------------------------------------------------------------ Berechtigung
def test_rueckgaengig_nur_fuer_administratoren(bak):
    from tests.test_wiederherstellung_340 import test_nur_administratoren_403_fuer_benutzer_und_betrachter as basis
    basis(bak)                                                                          # Liste (mit „rueckgaengig“), Vorprüfung und Wiederherstellung bleiben für Nicht-Administratoren gesperrt
