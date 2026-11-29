"""3.78.0 – Tournamen angleichen: nur teilweise gelaufene Touren (Abdeckung < 85 %) bekommen den Vorschlag „<Buchtour-Titel> (gekürzt)“; die Zuordnung zur Buchtour läuft über die Strecke, nicht über den Namen."""
import json
import time

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client
from tests.test_wanderfuehrer_3766 import _line, _tour
from app import db


def _aufbau():
    db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", ("Rother Test", "Buchtour A", json.dumps(_line(47.5, 11.0)), 3.0, 100))
    now = int(time.time())
    _tour("voll", "Irgendein Lauf", now - 86400, 47.5, 11.0)
    _tour("teil", "Nur ein Stück", now - 86400 * 2, 47.5, 11.0, n=45)         # deckt 75 % ab: unter der Schwelle 85 %


def _items(c):
    return {x["tour"]: x for x in c.get("/api/guides/rename-suggestions").json()["items"]}


def test_teiltour_bekommt_zusatz_volle_tour_nicht():
    _aufbau()
    with _client() as c:
        by = _items(c)
        assert by["voll"]["neu"] == "Buchtour A" and by["voll"]["abdeckung"] >= 95
        assert by["teil"]["neu"] == "Buchtour A (gekürzt)" and 70 <= by["teil"]["abdeckung"] < 85
        assert by["teil"]["title"] == "Buchtour A"                                   # title bleibt der reine Titel (für „n Touren zu „Titel““)


def test_kein_eintrag_wenn_name_schon_dem_vorschlag_entspricht():
    _aufbau()
    db.execute("UPDATE tours SET name='buchtour a (GEKÜRZT)' WHERE id='teil'")     # ohne Rücksicht auf Groß-/Kleinschreibung
    db.execute("UPDATE tours SET name='Buchtour A' WHERE id='voll'")
    with _client() as c:
        assert _items(c) == {}


def test_teiltour_mit_reinem_titel_bekommt_zusatz_und_volle_tour_mit_zusatz_den_titel():
    _aufbau()
    db.execute("UPDATE tours SET name='Buchtour A' WHERE id='teil'")               # reiner Titel an einer Teiltour: wird „(gekürzt)“
    db.execute("UPDATE tours SET name='Buchtour A (gekürzt)' WHERE id='voll'")     # voll abgedeckt: der Zusatz passt nicht mehr
    with _client() as c:
        by = _items(c)
        assert by["teil"]["neu"] == "Buchtour A (gekürzt)" and by["voll"]["neu"] == "Buchtour A"


def test_zuordnung_unabhaengig_vom_namen_und_umbenennen_mit_rueckgaengig():
    _aufbau()
    with _client() as c:
        r = c.post("/api/guides/rename-tours", json={"items": [{"tour": "teil", "name": "Buchtour A (gekürzt)"}]}).json()
        assert r["umbenannt"] == 1 and r["ergebnisse"][0]["neu"] == "Buchtour A (gekürzt)"
        assert db.query("SELECT name FROM tours WHERE id='teil'")[0]["name"] == "Buchtour A (gekürzt)"
        assert "teil" not in _items(c)                                             # Treffer bleibt (Strecke), aber kein Vorschlag mehr; „voll“ steht weiter da
        from app import more
        assert "teil" in {t[0] for t in more._guide_match_alle()[1][0]}           # der Zusatz stört die Buchtour-Zuordnung nicht
        u = c.post("/api/guides/rename-undo", json={"batch": r["batch"]}).json()
        assert u.get("ok") and db.query("SELECT name FROM tours WHERE id='teil'")[0]["name"] == "Nur ein Stück"
        assert _items(c)["teil"]["neu"] == "Buchtour A (gekürzt)"
