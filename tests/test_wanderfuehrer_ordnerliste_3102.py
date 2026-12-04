"""3.100.2 – Wanderführer-Austausch mit dem Tagebuch: „ordnerListe“ im Export und Import (auch leere Ordner), vorhandene Bücher ohne Ordner bekommen den Ordner aus der Datei."""
import json

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client, _datei, _fb, _post, _book, _setup  # noqa: F401
from app import db


def _folders():
    return {r["k"]: r["name"] for r in db.query("SELECT k,name FROM guide_folders")}


def _bf():
    return {r["book"]: r["fk"] for r in db.query("SELECT book,fk FROM guide_book_folder")}


def test_export_ordnerliste_nur_bei_vorhandenen_ordnern_auch_leere():
    _book("Buch A", n=1)
    with _client() as c:
        d = c.get("/api/guides/export").json()
        assert "ordnerListe" not in d and d["version"] == 1
        db.execute("INSERT INTO guide_folders(k,name) VALUES(?,?)", ("leer", "Leer"))
        db.execute("INSERT INTO guide_folders(k,name) VALUES(?,?)", ("alpen", "Alpen"))
        db.execute("INSERT INTO guide_book_folder(book,fk) VALUES(?,?)", ("Buch A", "alpen"))
        d = c.get("/api/guides/export").json()
        assert d["ordnerListe"] == ["Alpen", "Leer"] and d["version"] == 1
        assert d["buecher"][0]["ordner"] == "Alpen"


def test_import_legt_fehlende_ordner_an_auch_leere_und_schreibweisen():
    db.execute("INSERT INTO guide_folders(k,name) VALUES(?,?)", ("alpen", "Alpen"))
    d = _datei([_fb("Neues Buch", [("A", 5.0, 45.0)], ordner="  alpen ")])
    d["ordnerListe"] = ["Leer", "ALPEN", "leer", "Ohne Ordner", 5, None, "  ", "Harz"]
    with _client() as c:
        p = _post(c, "/api/guides/import/preview", d).json()
        assert p["neueOrdner"] == 2 and p["ordnerZugeordnet"] == 0
        assert _folders() == {"alpen": "Alpen"}                           # Vorschau schreibt nichts
        r = _post(c, "/api/guides/import", d).json()
        assert r["neueOrdner"] == 2 and r["neueBuecher"] == 1
    f = _folders()
    assert f["alpen"] == "Alpen" and f["leer"] == "Leer" and f["harz"] == "Harz" and len(f) == 3        # eigener Name bleibt, Doppelte entfallen
    assert _bf() == {"Neues Buch": "alpen"}


def test_vorhandenes_buch_ohne_ordner_bekommt_ordner_mit_ordner_bleibt():
    _book("Buch Ohne", n=1)
    _book("Buch Mit", n=1, lat=46.0)
    db.execute("INSERT INTO guide_folders(k,name) VALUES(?,?)", ("alt", "Alt"))
    db.execute("INSERT INTO guide_book_folder(book,fk) VALUES(?,?)", ("Buch Mit", "alt"))
    d = _datei([_fb("buch ohne", [], ordner="Neu"), _fb("Buch Mit", [], ordner="Neu")])
    with _client() as c:
        p = _post(c, "/api/guides/import/preview", d).json()
        assert p["neueOrdner"] == 1 and p["ordnerZugeordnet"] == 1 and p["neueBuecher"] == 0
        _post(c, "/api/guides/import", d)
    assert _bf() == {"Buch Ohne": "neu", "Buch Mit": "alt"} and _folders()["neu"] == "Neu"


def test_datei_ohne_ordnerliste_und_version_ueber_1():
    d = _datei([_fb("Buch", [("A", 5.0, 45.0)])])
    with _client() as c:
        r = _post(c, "/api/guides/import", d).json()
        assert r["neueBuecher"] == 1 and r["neueOrdner"] == 0 and r["ordnerZugeordnet"] == 0
        assert _folders() == {} and _bf() == {}
        e = dict(d, version=2, ordnerListe=["X"])
        assert _post(c, "/api/guides/import/preview", e).status_code == 400
        assert _post(c, "/api/guides/import", e).status_code == 400
        assert _folders() == {}
        assert _post(c, "/api/guides/import/preview", dict(d, ordnerListe="kein Liste")).status_code == 200


def test_ordnerliste_hoechstens_200_und_gekuerzt():
    d = _datei([])
    d["ordnerListe"] = [f"Ordner {i}" for i in range(300)] + ["x" * 100]
    with _client() as c:
        assert _post(c, "/api/guides/import/preview", d).json()["neueOrdner"] == 200
    d["ordnerListe"] = ["y" * 100]
    with _client() as c:
        _post(c, "/api/guides/import", d)
    assert list(_folders().values()) == ["y" * 60]


def test_rundlauf_export_import_in_leere_datenbank():
    _book("Buch A", n=2)
    _book("Buch B", n=1, lat=46.0)
    for k, n in (("alpen", "Alpen"), ("leer", "Leer")):
        db.execute("INSERT INTO guide_folders(k,name) VALUES(?,?)", (k, n))
    db.execute("INSERT INTO guide_book_folder(book,fk) VALUES(?,?)", ("Buch A", "alpen"))
    with _client() as c:
        text = c.get("/api/guides/export").text
    for t in ("guide_tours", "guide_folders", "guide_book_folder", "guide_cover"):
        db.execute(f"DELETE FROM {t}")
    with _client() as c:
        r = c.post("/api/guides/import", content=text, headers={"content-type": "application/json"}).json()
        assert r["neueBuecher"] == 2 and r["neueOrdner"] == 2
        assert json.loads(c.get("/api/guides/export").text)["ordnerListe"] == ["Alpen", "Leer"]
    assert _bf() == {"Buch A": "alpen"} and _folders() == {"alpen": "Alpen", "leer": "Leer"}
