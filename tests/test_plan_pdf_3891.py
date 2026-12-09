"""3.89.1 Plan-PDF: Notrufnummern je Land (app/notruf.py) und Tabelle „Notruf in den Alpenländern“. Länderauswahl (nur aus gespeichertem Land der verknüpften Tour), Tabelle auf Seite 1 wenn Platz,
sonst Seite 2, keine unbelegten Nummern, Stand-Satz, Schwarzweiß, Version und Unterlagen."""
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pytest  # noqa: E402
from tests.test_core import fresh  # noqa: E402,F401
from tests.test_plan_pdf_388 import _text, _flach, _speichern, _pts_meer, netz  # noqa: E402,F401

ROOT = Path(__file__).resolve().parent.parent

# Alles, was die Tabelle an Nummern enthalten darf (je Land belegt, Quellen in app/notruf.py und docs/versionen/3.89.1.md); sonst nichts.
BELEGT = {
    "DE": ["112"], "AT": ["140", "144", "112"], "CH": ["1414", "144", "112"], "IT": ["112", "118"], "FR": ["112", "15"], "LI": ["144", "112", "117"],
    "SI": ["112"], "CZ": ["1210", "155", "112"], "PL": ["985", "+48 601 100 300", "999", "112"],
}
# Von Volker geliefert, aber nicht (so) belegt: dürfen nirgends stehen.
UNBELEGT = ["+423 144", "+41 333 333 333 mit ausländischer SIM", "+43 512 140", "999 Bergrettung", "155 Bergrettung", "15 Bergrettung"]


def _land_verknuepfen(pid, land):
    from app import db
    tid = f"t-{pid}"
    db.execute("INSERT INTO tours(id,name,sport,start_ts,dist_m,up_m,dur_s,lat,lng) VALUES(?,?,?,?,?,?,?,?,?)", (tid, "Gelaufen", "hike", 1700000000, 10000, 300, 3600, 47.0, 11.0))
    if land is not None:
        db.execute("INSERT INTO tour_geo(id,country,state,county,place,ts) VALUES(?,?,?,?,?,0)", (tid, land, None, None, None))
    db.execute("UPDATE plans SET tour_id=? WHERE id=?", (tid, pid))


def test_daten_vollstaendig_und_nur_belegte_nummern():
    from app import notruf
    assert [x["iso"] for x in notruf.LAENDER] == ["DE", "AT", "CH", "IT", "FR", "LI", "SI", "CZ", "PL"]
    for x in notruf.LAENDER:
        assert set(x["name"]) == {"de", "en", "fr", "es"} and all(x["name"].values())
        assert [n for n, _ in x["nummern"]] == BELEGT[x["iso"]], x["iso"]
        assert "112" in [n for n, _ in x["nummern"]]                        # überall zusätzlich die europäische Nummer
        assert notruf.QUELLEN[x["iso"]] and all(u.startswith("https://") for u in notruf.QUELLEN[x["iso"]])
        for n, b in x["nummern"]:
            assert re.fullmatch(r"\+?[\d ]+", n) and b
    assert notruf.STAND_SATZ == "Stand: Dezember 2026, vor der Tour prüfen"
    text = " ".join(x["hinweis"] for x in notruf.LAENDER) + notruf.EUROPA_SATZ
    for u in UNBELEGT:
        assert u not in text
    assert "+423" not in text and "+43 512 140" not in text
    assert "ausländischer SIM" not in text and "Schweizer SIM" in text       # Rega: +41 333 333 333 gilt mit Schweizer SIM aus dem Ausland (Volker: „ausländische SIM“ war falsch)


def test_laendererkennung_nur_bekannte_namen():
    from app import notruf
    for name, iso in (("Österreich", "AT"), ("Austria", "AT"), ("Schweiz", "CH"), ("Suisse", "CH"), ("Suiza", "CH"), ("Italien", "IT"), ("Italia", "IT"), ("Frankreich", "FR"), ("Deutschland", "DE"),
                      ("Liechtenstein", "LI"), ("Slowenien", "SI"), ("Slovenija", "SI"), ("Tschechien", "CZ"), ("Česko", "CZ"), ("Polen", "PL"), ("Polska", "PL"), (" österreich ", "AT"), ("AT", "AT")):
        assert notruf.iso_aus_name(name) == iso, name
    for name in (None, "", "Spanien", "Norwegen", "Alpen", "Tirol"):
        assert notruf.iso_aus_name(name) is None, name
    assert notruf.land("xx") is None and notruf.land(None) is None and notruf.land("at")["iso"] == "AT"


def test_ohne_land_nur_112_und_tabelle(netz):
    from app import plan
    n, seiten = _text(plan.api_plan_pdf(_speichern(pts=_pts_meer())).body)
    s1, alle = _flach(seiten[0]), _flach("\n".join(seiten))
    assert "Europäischer Notruf 112" in s1 and "Österreich: 140" not in s1 and "Schweiz: 1414" not in s1       # Land unbekannt: keine geratenen Nummern auf dem Notfallkasten
    assert "Notruf in den Alpenländern" in alle and "Stand: Dezember 2026, vor der Tour prüfen" in alle
    assert "Europaweit 112; Mobilfunk kann fehlen." in alle and "Notruf-App/SMS je nach Land" in alle and "Standort mitteilen" in alle


def test_land_der_tour_gross_im_notfallkasten(netz):
    from app import plan
    for land, erwartet in (("Österreich", "Österreich: 140 Bergrettung · 144 Rettung · 112 Notruf"), ("Schweiz", "Schweiz: 1414 Rega · 144 Rettung · 112 Notruf"),
                           ("Polen", "Polen: 985 Bergrettung · +48 601 100 300 Bergrettung · 999 Rettung · 112 Notruf"), ("Italia", "Italien: 112 Einheitlicher Notruf · 118 Rettung")):
        pid = _speichern(pts=_pts_meer())
        _land_verknuepfen(pid, land)
        n, seiten = _text(plan.api_plan_pdf(pid).body)
        s1 = _flach(seiten[0])
        assert erwartet in s1, (land, s1)
        assert "Europäischer Notruf 112" in s1 and "Kontaktperson" in s1
    pid = _speichern(pts=_pts_meer())
    _land_verknuepfen(pid, "Österreich")
    s1 = _flach(_text(plan.api_plan_pdf(pid).body)[1][0])
    assert "+43 512 für Innsbruck" in s1 and "Schweiz: 1414" not in s1
    pid = _speichern(pts=_pts_meer())
    _land_verknuepfen(pid, "Schweiz")
    s1 = _flach(_text(plan.api_plan_pdf(pid).body)[1][0])
    assert "Im Wallis 144 (KWRO)" in s1 and "+41 333 333 333" in s1 and "Schweizer SIM" in s1


def test_unbekanntes_oder_fehlendes_land_keine_schaetzung(netz):
    from app import plan, plan_pdf
    for land in (None, "Spanien", ""):
        pid = _speichern(pts=_pts_meer())
        _land_verknuepfen(pid, land)
        s1 = _flach(_text(plan.api_plan_pdf(pid).body)[1][0])
        assert "Spanien" not in s1 and "Bergrettung" not in s1, land
        assert plan_pdf.land_der_planung({"tour_id": f"t-{pid}"}) is None
    assert plan_pdf.land_der_planung({}) is None and plan_pdf.land_der_planung({"tour_id": "gibt-es-nicht"}) is None


def test_tabelle_alle_laender_und_nur_belegte_nummern(netz):
    from app import plan, notruf
    n, seiten = _text(plan.api_plan_pdf(_speichern(pts=_pts_meer())).body)
    t = _flach("\n".join(seiten))
    for x in notruf.LAENDER:
        assert x["name"]["de"] in t, x["iso"]
        for num, _ in x["nummern"]:
            assert num in t, (x["iso"], num)
    assert "Italien und Südtirol" in t and "Bergrettung = Horská služba" in t
    for u in UNBELEGT:
        assert _flach(u) not in t, u
    assert "+423" not in t and "+43 512 140" not in t
    # jede Telefonnummer mit „+“ in der Tabelle gehört zu den belegten (Vorwahl +43 512 steht nur als Vorwahl, nicht mit 140)
    tab = t.split("Notruf in den Alpenländern")[1].split("Stand:")[0]
    assert set(re.findall(r"\+\d+(?: \d+)*", tab)) <= {"+43 512", "+41 333 333 333", "+33 4 50 53 16 89", "+48 601 100 300"}


def test_tabelle_auf_seite_1_wenn_platz_sonst_seite_2(monkeypatch):
    from app import plan, pdfgen, elev
    monkeypatch.setattr(pdfgen, "_tile", lambda *a: None)

    def kaputt(*a, **k):
        raise RuntimeError("Geländedaten: HTTP 503")
    monkeypatch.setattr(elev, "terrain", kaputt)                      # ohne Höhenprofil bleibt Platz
    n, seiten = _text(plan.api_plan_pdf(_speichern(pts=_pts_meer())).body)
    t = _flach(seiten[0])
    assert n == 1 and "Notruf in den Alpenländern" in t and "Seite 1 von 1" in t and "Polen" in t and "Stand: Dezember 2026, vor der Tour prüfen" in t
    monkeypatch.setattr(elev, "terrain", lambda pts, *a, **k: [1000 + 3 * i for i, _ in enumerate(pts)])
    n, seiten = _text(plan.api_plan_pdf(_speichern(pts=_pts_meer())).body)
    assert n == 2 and "Notruf in den Alpenländern" not in _flach(seiten[0]) and "Notruf in den Alpenländern" in _flach(seiten[1]) and "Europäischer Notruf 112" in seiten[0]
    # lange Notiz und Wegpunkte: Tabelle und Seite-2-Inhalt teilen sich Seite 2 (kein leeres Blatt dazwischen)
    p = [[47.0 + 0.001 * i, 11.0 + 0.0012 * i] for i in range(120)]
    n, seiten = _text(plan.api_plan_pdf(_speichern(pts=p, wps={"wp": [p[0], p[30], p[60], p[90], p[119]]})).body)
    t2 = _flach(seiten[1])
    assert n == 2 and "Notruf in den Alpenländern" in t2 and "Wegpunkte" in t2


def test_tabelle_schwarzweiss(netz):
    import pypdf
    from app import plan
    r = plan.api_plan_pdf(_speichern(pts=_pts_meer()))
    roh = b"".join(pg_.get_contents().get_data() for pg_ in pypdf.PdfReader(io.BytesIO(r.body)).pages)
    for m in re.finditer(rb"([\d.]+) ([\d.]+) ([\d.]+) (rg|RG)\b", roh):
        a, b, c = (float(x) for x in m.groups()[:3])
        assert abs(a - b) < 1e-6 and abs(b - c) < 1e-6, m.group(0)       # nur Grautöne


def test_version_und_unterlagen():
    from app import config
    assert config.VERSION.startswith("3.105.7 · Meine Touren")
    assert 'const V = "mt-v243"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert 'SL_APPV = "3.105.7"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    note = (ROOT / "docs" / "versionen" / "3.89.1.md").read_text(encoding="utf-8")
    assert note.startswith("# 3.89.1") and "Drucker" in note and "Quellen" in note and "Nummern können sich ändern" in note and "Abweichungen" in note
    for u in ("rega.ch", "oesterreich.gv.at", "topr.pl", "krnap.cz", "gov.si", "cnsas.it", "landespolizei.li", "chamonix.net", "alpenverein.de"):
        assert u in note, u
    assert "(3.89.1.md)" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    assert "## Version 3.89.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    h = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Notruf in den Alpenländern" in h and "Stand: Dezember 2026" in h
