"""3.105.4 Namen passend zur Sportart: Vorschläge und Standardnamen kommen aus dem Katalog (gpxtools.CATALOG), „Sportart ändern“ (einzeln, „Läufe von der Uhr“) passt den
automatischen Standardnamen lokaler Touren an, eigene Namen und Komoot-Touren bleiben; Datenpflege: „Name passt nicht zur Sportart“ (Erweiterung von „Noch mit Standardname“)
mit Beheben, Liste, Rückgängig."""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_core import fresh, gpx  # noqa: F401
from tests.test_messwerte import _client  # noqa: E402
from tests.test_datenpflege_387 import _beheben, _get  # noqa: E402
from app import datenpflege as dp, db, extras, gpxtools, jobs, sport_umzug, sportnamen, tracks  # noqa: E402

D = "19.05.2024 08:57"


def _t(tid, name, sport="hike", source="local", start=1716101820):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, name, sport, start, start + 3600, 5000, 3600, 100, 100, None, None, "tour_recorded", source))


def test_woerter_kommen_aus_dem_katalog():
    assert not hasattr(extras, "SPORT_NAME")                                        # keine zweite Liste mehr
    for k, _n, vorgabe, _c in gpxtools.CATALOG:
        assert sportnamen.wort(k) == vorgabe
    assert sportnamen.wort("paraglide") == "Gleitschirmflug" and sportnamen.wort("climbing") == "Klettertour" and sportnamen.wort("horse") == "Ausritt"
    assert sportnamen.wort("sup") == gpxtools.LABEL["kayak"] and sportnamen.wort("fremd") == "Tour"           # Rückfall und Unbekanntes wie gpxtools.convert
    assert {"MTB-Tour", "Schneeschuhwanderung", "Golfrunde"} <= sportnamen.ALLE
    assert {"MTB-Tour", "Mountainbike-Tour"} == sportnamen.woerter("mtb")                                            # frühere Wörter zählen mit


def test_vorschlaege_im_umbenennen_dialog_nutzen_den_katalog(monkeypatch):
    monkeypatch.setattr(extras, "place_name", lambda la, lo: "Bad Tölz")
    for sport, wort in (("paraglide", "Gleitschirmflug"), ("climbing", "Klettertour"), ("horse", "Ausritt"), ("mtb", "Mountainbike-Tour"), ("hike", "Wanderung")):
        t = {"id": "x", "name": "Alt", "sport": sport, "lat": 47.7, "lng": 11.5, "dist_m": 4000}
        res = extras.name_suggestions(t, [[47.7, 11.5, 700.0, 0], [47.71, 11.52, 900.0, 60000]], "places")
        assert f"{wort} bei Bad Tölz" in res, (sport, res)
    assert not any(x.startswith("Tour bei") for x in res)


def test_muster_genau_und_eigene_namen():
    assert sportnamen.vorschlag(f"Wanderung {D}", "paraglide") == f"Gleitschirmflug {D}"
    assert sportnamen.vorschlag(f"Wanderung {D}", "hike") is None                    # passt schon
    assert sportnamen.vorschlag(f"Gleitschirmflug {D}", "paraglide") is None
    for eigen in ("Wanderung 19.05.2024", f"Meine Wanderung {D}", f"wanderung {D}", f"Wanderung {D} Gipfel", "Wanderung", "", None, f"Gipfeltour {D}", f"Wanderung  {D}"):
        assert sportnamen.vorschlag(eigen, "paraglide") is None, eigen
    assert sportnamen.neuer_name(f"Wanderung {D}", "hike", "paraglide") == f"Gleitschirmflug {D}"
    assert sportnamen.neuer_name(f"Lauf {D}", "hike", "paraglide") is None           # trägt das Wort einer anderen Sportart als der alten: nicht Sache des Wechsels
    assert sportnamen.neuer_name(f"MTB-Tour {D}", "mtb", "hike") == f"Wanderung {D}"                # früheres Wort der alten Sportart
    assert sportnamen.neuer_name(f"Segeltour {D}", "sailing", "hike") == f"Wanderung {D}"            # entfernte (Rückfall-)Sportart
    assert sportnamen.neuer_name(f"Schneeschuhwanderung {D}", "snowshoe", "hike") == f"Wanderung {D}"


def test_sportart_aendern_einzeln_passt_standardnamen_an_und_zurueck():
    c = _client()
    _t("l1", f"Wanderung {D}")
    r = c.post("/api/tours/l1/sport", json={"sport": "paraglide"}).json()
    assert r["sport"] == "paraglide" and r["name"] == {"alt": f"Wanderung {D}", "neu": f"Gleitschirmflug {D}"}
    assert db.one("SELECT name, sport FROM tours WHERE id='l1'") == {"name": f"Gleitschirmflug {D}", "sport": "paraglide"}
    r = c.post("/api/tours/l1/sport", json={"sport": "hike"}).json()                  # zurück: der Name folgt wieder (die Änderung ist ihre eigene Umkehrung)
    assert r["name"]["neu"] == f"Wanderung {D}" and db.one("SELECT name FROM tours WHERE id='l1'")["name"] == f"Wanderung {D}"


def test_eigene_namen_und_komoot_bleiben():
    c = _client()
    _t("l2", "Mein Flug am Brauneck")
    _t("l3", f"Wanderung {D} Brauneck")
    _t("k1", f"Wanderung {D}", source="komoot")
    for tid in ("l2", "l3", "k1"):
        r = c.post(f"/api/tours/{tid}/sport", json={"sport": "paraglide"}).json()
        assert r["name"] is None and r["sport"] == "paraglide"
    assert [db.one("SELECT name FROM tours WHERE id=?", (t,))["name"] for t in ("l2", "l3", "k1")] == ["Mein Flug am Brauneck", f"Wanderung {D} Brauneck", f"Wanderung {D}"]


def test_laeufe_von_der_uhr_sammel(monkeypatch):
    _t("a1", f"Wanderung {D}"); _t("a2", "Feierabendrunde"); _t("a3", f"Wanderung 20.05.2024 09:00", start=1716190000)
    monkeypatch.setattr(sport_umzug, "kandidaten", lambda: [{"id": "a1"}, {"id": "a2"}, {"id": "a3"}])
    r = sport_umzug.api_laufen({"ids": ["a1", "a2", "a3"]})
    assert r["n"] == 3 and r["namen"] == 2
    assert [db.one("SELECT name FROM tours WHERE id=?", (t,))["name"] for t in ("a1", "a2", "a3")] == [f"Lauf {D}", "Feierabendrunde", "Lauf 20.05.2024 09:00"]


def test_import_mit_sportart_des_aufrufers_traegt_deren_wort():
    t, _ = tracks.adopt(gpx("Workout--2021-12-05--16-10-17.gpx"), "rec.gpx", sport="paraglide")
    assert t["name"].startswith("Gleitschirmflug 05.12.2021 ")
    t2, _ = tracks.adopt(gpx("Workout--2021-12-06--16-10-17.gpx"), "rec.gpx", sport="paraglide", name="Eigener Name")
    assert t2["name"] == "Eigener Name"


# ---------------------------------------------------------------- Datenpflege
def _zeile(c):
    return _get(c, "namen")


def test_datenpflege_zaehlt_und_beheben_mit_rueckgaengig():
    c = _client()
    _t("p1", f"Wanderung {D}", "paraglide")                                   # passt nicht
    _t("p2", f"Wanderung 20.05.2024 09:00", "hike", start=1716190000)          # passt, bleibt aber Standardname
    _t("p3", "Mein Flug am Brauneck", "paraglide")                             # eigener Name: nicht dabei
    _t("p4", f"Radtour 21.05.2024 10:00", "paraglide", start=1716270000)       # noch ein Fall (andere Sportart)
    _t("pk", f"Wanderung {D}", "paraglide", source="komoot", start=1716300000)
    z = _zeile(c)
    assert z["n"] == 4 and z["n_sport"] == 2 and z["n_sport_komoot"] == 1 and z["fix"] is True                    # p1, p2, p4, pk tragen ein Datum; behebbar: p1, p4
    ls = c.get("/api/datenpflege/liste/namen").json()
    assert {x["id"]: (x["neu"], x["grund"]) for x in ls["sport"]} == {"p1": (f"Gleitschirmflug {D}", None), "p4": ("Gleitschirmflug 21.05.2024 10:00", None), "pk": (f"Gleitschirmflug {D}", "komoot")}
    assert ls["n_sport"] == 2 and ls["n_sport_komoot"] == 1
    assert {m["id"]: m["n"] for m in c.get("/api/datenpflege/vorschau").json()["massnahmen"]} == {"namen_sport": 2}
    batch = _beheben(c)
    names = {t: db.one("SELECT name FROM tours WHERE id=?", (t,))["name"] for t in ("p1", "p2", "p3", "p4", "pk")}
    assert names == {"p1": f"Gleitschirmflug {D}", "p2": "Wanderung 20.05.2024 09:00", "p3": "Mein Flug am Brauneck", "p4": "Gleitschirmflug 21.05.2024 10:00", "pk": f"Wanderung {D}"}
    z = _zeile(c)
    assert z["n_sport"] == 0 and z["n_sport_komoot"] == 1 and z["n"] == 4 and z["fix"] is False
    prot = c.get("/api/datenpflege").json()["protokoll"][0]
    assert prot["namen_sport"] == 2 and prot["angepasst"] == 2 and prot["kann_zurueck"] is True
    db.execute("UPDATE tours SET name='Von Hand' WHERE id='p4'")              # inzwischen von Hand geändert: Rückgängig lässt sie unberührt
    r = c.post("/api/datenpflege/rueckgaengig", json={"batch": batch}).json()
    assert r == {"zurueck": 1, "geaendert": 1}
    assert db.one("SELECT name FROM tours WHERE id='p1'")["name"] == f"Wanderung {D}" and db.one("SELECT name FROM tours WHERE id='p4'")["name"] == "Von Hand"


def test_datenpflege_einzeln_anpassen_und_zurueck():
    c = _client()
    _t("p1", f"Wanderung {D}", "paraglide")
    _t("pk", f"Wanderung {D}", "paraglide", source="komoot", start=1716300000)
    r = c.post("/api/datenpflege/namen/p1/anpassen").json()
    assert r["ok"] and r["neu"] == f"Gleitschirmflug {D}" and db.one("SELECT name FROM tours WHERE id='p1'")["name"] == f"Gleitschirmflug {D}"
    assert c.post("/api/datenpflege/namen/p1/anpassen").status_code == 409                      # passt schon
    k = c.post("/api/datenpflege/namen/pk/anpassen")
    assert k.status_code == 409 and "Komoot" in k.json()["detail"] and db.one("SELECT name FROM tours WHERE id='pk'")["name"] == f"Wanderung {D}"
    assert c.post("/api/datenpflege/namen/gibtsnicht/anpassen").status_code == 404
    assert c.post("/api/datenpflege/rueckgaengig", json={"batch": r["batch"]}).json()["zurueck"] == 1
    assert db.one("SELECT name FROM tours WHERE id='p1'")["name"] == f"Wanderung {D}"


def test_texte_in_vier_sprachen():
    js = (Path(__file__).parent.parent / "app/static/js/00-i18n-neu.js").read_text(encoding="utf-8").splitlines()
    for de in ("{} Namen passen nicht zur Sportart", "{} Name passt nicht zur Sportart", "Namen an die Sportart anpassen", "Alle {} anpassen", "Name angepasst:", "Anpassen"):
        z = next(x for x in js if x.startswith(de + " ||"))
        assert len([t for t in z.split("||") if t.strip()]) == 4, de
