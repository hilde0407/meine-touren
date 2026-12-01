"""3.90.0 Länderbestimmung aus Koordinaten, offline (app/laender.py) und ihre Nutzung im Plan-PDF (Notfallkasten)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pytest  # noqa: E402
from tests.test_core import fresh  # noqa: E402,F401
from tests.test_plan_pdf_388 import _text, _flach, _speichern, _pts_meer, netz  # noqa: E402,F401

ROOT = Path(__file__).resolve().parent.parent

SICHER = [("Innsbruck", 47.2692, 11.4041, "AT"), ("Zermatt", 46.0207, 7.7491, "CH"), ("Cortina d'Ampezzo", 46.5405, 12.1357, "IT"), ("Chamonix", 45.9237, 6.8694, "FR"),
          ("Triesenberg", 47.1195, 9.5640, "LI"), ("Garmisch", 47.4921, 11.0954, "DE"), ("Triglav", 46.3783, 13.8367, "SI"), ("Zakopane", 49.2992, 19.9496, "PL"),
          ("Špindlerův Mlýn", 50.7276, 15.6099, "CZ"), ("Bozen", 46.4983, 11.3548, "IT"), ("Kitzbühel", 47.446, 12.392, "AT"), ("München", 48.1374, 11.5755, "DE")]


@pytest.mark.parametrize("name,lat,lon,iso", SICHER)
def test_bekannte_orte(name, lat, lon, iso):
    from app import laender
    assert laender.pruefen(lat, lon) == {"laender": [iso], "sicher": True}, name
    assert laender.iso(lat, lon) == iso


def test_grenznahe_punkte_liefern_beide_laender():
    from app import laender
    for name, lat, lon, paar in (("Brenner-Pass", 47.0, 11.5058, ["AT", "IT"]), ("Vaduz (Rhein 1,5 km)", 47.141, 9.5209, ["CH", "LI"]), ("Stilfser Joch", 46.5285, 10.4531, ["CH", "IT"])):
        r = laender.pruefen(lat, lon)
        assert r["laender"] == paar and r["sicher"] is False, name
        assert laender.iso(lat, lon) is None                                # keine Zuordnung erzwingen
    assert laender.laender_entlang([(47.0, 11.5058)]) == ["AT", "IT"]


def test_meer_und_ungueltig_ist_leer():
    from app import laender
    for lat, lon in ((40.0, -20.0), (55.0, 16.0), (0.0, 0.0), (35.0, 18.0)):
        assert laender.pruefen(lat, lon) == {"laender": [], "sicher": False}, (lat, lon)
        assert laender.iso(lat, lon) is None
    for lat, lon in ((None, 1), ("x", 1), (91, 0), (0, 181), (float("nan"), 5)):
        assert laender.pruefen(lat, lon)["laender"] == []


def test_entlang_reihenfolge_ohne_doppelte_und_hoechstens_drei():
    from app import laender
    innsbruck, bozen, zermatt, garmisch = (47.2692, 11.4041), (46.4983, 11.3548), (46.0207, 7.7491), (47.4921, 11.0954)
    assert laender.laender_entlang([innsbruck, bozen, innsbruck]) == ["AT", "IT"]
    assert laender.laender_entlang([innsbruck, bozen, zermatt, garmisch]) == ["AT", "IT", "CH"]
    assert laender.laender_entlang([innsbruck, bozen, zermatt, garmisch], hoechstens=2) == ["AT", "IT"]
    assert laender.laender_entlang([]) == []


def test_datei_klein_und_mit_quelle():
    d = json.loads((ROOT / "app" / "laender_europa.json").read_text(encoding="utf-8"))
    assert "Natural Earth" in d["quelle"] and "Public Domain" in d["quelle"]
    assert (ROOT / "app" / "laender_europa.json").stat().st_size <= 1_000_000
    assert {"DE", "AT", "CH", "IT", "FR", "LI", "SI", "CZ", "PL"} <= set(d["laender"])


def test_plan_ohne_tourverknuepfung_zeigt_land_des_starts(netz):
    from app import plan
    s1 = _flach(_text(plan.api_plan_pdf(_speichern()).body)[1][0])                       # Standardpfad: Stubaier Alpen, Österreich
    assert "Österreich: 140 Bergrettung · 144 Rettung · 112 Notruf" in s1 and "Italien: 112 Einheitlicher" not in s1 and "Mehrere Länder" not in s1
    assert "Europäischer Notruf 112" in s1


def test_tour_ueber_grenze_zeigt_beide(netz):
    from app import plan
    pfad = [[47.2692 - 0.0125 * i, 11.4041] for i in range(60)]                          # Innsbruck bis nahe Sterzing: über den Brenner nach Südtirol
    s1 = _flach(_text(plan.api_plan_pdf(_speichern(pts=pfad)).body)[1][0])
    assert "Österreich: 140" in s1 and "Italien: 112 Einheitlicher Notruf · 118 Rettung" in s1
    assert "Mehrere Länder" in s1 or "Grenznah" in s1


def test_tourland_hat_vorrang_und_meer_bleibt_leer(netz):
    from app import plan, plan_pdf, db
    pid = _speichern(pts=_pts_meer())
    assert plan_pdf.laender_der_planung({"pts": json.dumps(_pts_meer())}) == ([], False)
    s1 = _flach(_text(plan.api_plan_pdf(pid).body)[1][0])
    assert "Europäischer Notruf 112" in s1 and "Bergrettung" not in s1
    tid = "t-vorrang"
    db.execute("INSERT INTO tours(id,name,sport,start_ts,dist_m,up_m,dur_s,lat,lng) VALUES(?,?,?,?,?,?,?,?,?)", (tid, "Gelaufen", "hike", 1700000000, 10000, 300, 3600, 47.0, 11.0))
    db.execute("INSERT INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,0)", (tid, "Schweiz", None, None, None))
    assert plan_pdf.laender_der_planung({"tour_id": tid, "pts": json.dumps(_pts_meer())})[0] == ["CH"]
    assert plan_pdf.laender_der_planung({"tour_id": tid, "pts": json.dumps([[47.2692, 11.4041], [47.2700, 11.4050]])})[0] == ["CH", "AT"]
    assert plan_pdf.laender_der_planung({"pts": json.dumps([[41.39, 2.17], [41.40, 2.18]])})[0] == []        # Spanien hat keinen Eintrag: keine Nummern geraten
