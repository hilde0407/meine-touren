"""3.104.0 – Wanderführer: Vorschläge („Drei Touren für Samstag“) und Tourblatt/Plan-PDF mit der Beschreibung der Buchtour.
Geprüft: Hinweise auf die Jahreszeit im Text, Gewichte, deterministische Auswahl (gleicher Seed = gleiche Auswahl, „Anders würfeln“ zeigt andere), gewanderte Buchtouren fallen heraus,
Filter Strecke/Sportart, Bevorzugung nach Entfernung und Bewertung, Jahreszeit nur als Hinweis, keine Datenänderung, Eingaben, Betrachter; PDF: Beschreibung samt Quellen im Plan-PDF
und im Tourblatt, ohne Beschreibung unverändert, eigener Wanderführer ohne Beschreibung im PDF, Bild klein, Umlaute, mehrseitig, Hinweis „privater Gebrauch“."""
import io
import json
import re

import pypdf
import pytest

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client, _line, _setup
from app import db, routes, wf_pdf, wf_vorschlag as wv

T0 = 1_700_000_000


@pytest.fixture
def cl(tmp_path):
    from app import ctx
    c = _client()
    _setup(c)
    tok = ctx._uid.set(ctx.first_uid)
    yield c
    ctx._uid.reset(tok)


def _bt(title, lat, lon=11.0, km=8.0, up=250, book="Testbuch", text=None, stars=None):
    return db.execute("INSERT INTO guide_tours(book,title,pts,km,up,beschr,beschr_orig,beschr_edit,my_stars) VALUES(?,?,?,?,?,?,?,0,?)",
                      (book, title, json.dumps(_line(lat, lon, 80)), km, up, text, text, stars))


def _tour(tid, lat, lon=11.0):
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (tid, "Gelaufen", "hike", T0, T0 + 9000, 9000, 9000, 310, 310, lat, lon, "x", "komoot"))
    routes.store(tid, [(lat + j * 0.0005, lon + j * 0.0004, 500 + j, j * 30000) for j in range(80)])


def _api(c, **kw):
    return c.get("/api/guides/vorschlaege", params={k: v for k, v in kw.items() if v is not None})


def _ids(r):
    return [t["id"] for t in r.json()["touren"]]


# ---------- Jahreszeit im Text ----------
def test_saison_hinweis():
    h = wv.saison_hinweis("Der Steig ist nur im Sommer begehbar.", 7)
    assert h == {"text": "nur im Sommer", "passt": True}
    assert wv.saison_hinweis("Der Steig ist nur im Sommer begehbar.", 1)["passt"] is False
    assert wv.saison_hinweis("Tipp: nur im Frühjahr schön", 4) == {"text": "nur im Frühjahr", "passt": True}
    h = wv.saison_hinweis("Im Winter gesperrt (Lawinen).", 1)
    assert h["text"] == "Im Winter gesperrt" and h["passt"] is False
    assert wv.saison_hinweis("Im Winter gesperrt (Lawinen).", 7)["passt"] is True
    assert wv.saison_hinweis("Geöffnet nur von Mai bis Oktober", 6) == {"text": "nur von Mai bis Oktober", "passt": True}
    assert wv.saison_hinweis("nur von Mai bis Oktober", 12)["passt"] is False
    assert wv.saison_hinweis("nur von November bis März", 1)["passt"] is True        # über den Jahreswechsel
    assert wv.saison_hinweis("Eine schöne Runde im Sommer wie im Winter.", 7) is None
    assert wv.saison_hinweis("", 5) is None and wv.saison_hinweis(None, 5) is None
    assert [wv.jahreszeit(m) for m in (12, 1, 3, 5, 6, 8, 9, 11)] == ["winter", "winter", "fruehling", "fruehling", "sommer", "sommer", "herbst", "herbst"]


def test_gewichte():
    basis = {"id": 1, "d": 10.0, "ort": True, "ms": 0, "hinweis": None}
    assert wv.gewicht(dict(basis, d=0.0)) == 1.0 and wv.gewicht(dict(basis, d=25.0)) == pytest.approx(0.5)
    assert wv.gewicht(dict(basis, d=50.0)) < wv.gewicht(dict(basis, d=10.0))
    assert wv.gewicht(dict(basis, d=None)) == wv.OHNE_START and wv.gewicht(dict(basis, d=None, ort=False)) == 1.0
    assert wv.gewicht(dict(basis, ms=5)) > wv.gewicht(dict(basis, ms=4)) > wv.gewicht(dict(basis, ms=0)) > wv.gewicht(dict(basis, ms=1))
    assert wv.gewicht(dict(basis, hinweis={"text": "nur im Sommer", "passt": False})) < wv.gewicht(dict(basis, hinweis={"text": "nur im Sommer", "passt": True}))
    assert wv.gewicht(dict(basis, hinweis={"text": "x", "passt": True})) == wv.gewicht(basis)


# ---------- Auswahl ----------
def _cands(n, **kw):
    return [dict({"id": i, "title": f"T{i}", "d": float(i), "ort": True, "ms": 0, "hinweis": None}, **kw) for i in range(1, n + 1)]


def test_auswahl_deterministisch_und_anders():
    c = _cands(12)
    a = wv.waehle(c, 3, seed=7)
    assert len(a) == 3 and [x["id"] for x in a] == [x["id"] for x in wv.waehle(c, 3, seed=7)]
    assert [x["d"] for x in a] == sorted(x["d"] for x in a)                       # nach Entfernung sortiert
    gezeigt = [x["id"] for x in a]
    b = wv.waehle(c, 3, seed=8, ausser=gezeigt)
    assert not set(gezeigt) & {x["id"] for x in b}                                # „Anders würfeln“: nichts davon noch einmal, solange es andere gibt
    assert len({tuple(x["id"] for x in wv.waehle(c, 3, seed=s)) for s in range(30)}) > 5
    # zu wenige andere: die schon gezeigten füllen auf
    c4 = _cands(4)
    r = wv.waehle(c4, 3, seed=1, ausser=[1, 2, 3])
    assert len(r) == 3 and 4 in {x["id"] for x in r}
    assert wv.waehle(_cands(2), 3, seed=1) and len(wv.waehle(_cands(2), 3, seed=1)) == 2 and wv.waehle([], 3, seed=1) == []


def test_nahe_und_gut_bewertete_werden_bevorzugt():
    c = _cands(2)
    c[0]["d"], c[1]["d"] = 2.0, 80.0
    erste = sum(1 for s in range(300) if wv.waehle(c, 1, seed=s)[0]["id"] == 1)
    assert erste > 240                                                           # die nahe (Gewicht ~1) gegen die ferne (~0.09)
    c = _cands(2, d=5.0)
    c[1]["ms"] = 5
    gut = sum(1 for s in range(300) if wv.waehle(c, 1, seed=s)[0]["id"] == 2)
    assert 170 < gut < 260                                                       # 2,4 : 1  = etwa 70 %
    c = _cands(2, d=5.0)
    c[0]["hinweis"] = {"text": "nur im Sommer", "passt": False}
    assert sum(1 for s in range(300) if wv.waehle(c, 1, seed=s)[0]["id"] == 1) < 120   # abgewertet, aber nicht ausgeschlossen
    assert any(wv.waehle(c, 1, seed=s)[0]["id"] == 1 for s in range(300))


# ---------- Schnittstelle ----------
def test_nur_ungewanderte_und_keine_aenderung(cl):
    a = _bt("Alpha", 47.50)
    b = _bt("Beta", 47.60)
    c_ = _bt("Gamma", 47.70)
    _tour("t1", 47.50)                                                           # Alpha ist gewandert (Abgleich über die Strecke)
    vorher = [db.query(f"SELECT * FROM {t} ORDER BY 1") for t in ("guide_tours", "tours", "plans", "settings")]
    r = _api(cl, lat=47.5, lng=11.0, seed=1)
    assert r.status_code == 200
    j = r.json()
    assert sorted(_ids(r)) == [b, c_] and j["passend"] == 2 and a not in _ids(r)
    t = j["touren"][0]
    assert set(t) == {"id", "book", "ordner", "title", "km", "up", "d", "ms", "sport", "hinweis", "beschr"} and t["title"] == "Beta" and t["d"] == pytest.approx(11.1, abs=1.0) and t["km"] == 8.0 and t["up"] == 250
    assert [db.query(f"SELECT * FROM {t} ORDER BY 1") for t in ("guide_tours", "tours", "plans", "settings")] == vorher    # reine Berechnung


def test_filter_strecke_sport_und_ohne_ort(cl):
    k = _bt("Kurz", 47.5, km=6.0)
    m = _bt("Mittel", 47.5, km=14.0)
    l_ = _bt("Lang", 47.5, km=22.0)
    u = _bt("Unbekannt", 47.5, km=None)
    assert sorted(_ids(_api(cl, seed=1, km=10))) == [k]                          # unbekannte Strecke fällt bei einer Grenze heraus
    assert sorted(_ids(_api(cl, seed=1, km=15))) == sorted([k, m])
    assert sorted(_ids(_api(cl, seed=1, km=20, lat=47.5, lng=11.0))) == sorted([k, m])
    assert len(_ids(_api(cl, seed=1))) == 3
    r = _api(cl, seed=1).json()
    assert r["passend"] == 4 and r["sportarten"] == [{"k": "hike", "n": 4}] and all(t["d"] is None for t in r["touren"])
    assert _api(cl, seed=1, sport="mtb").json()["touren"] == []
    assert len(_api(cl, seed=1, sport="hike").json()["touren"]) == 3
    assert u and l_


def test_sportart_eigener_wanderfuehrer_ohne_tour(cl):
    a = _bt("Hike", 47.5, book="Buch")
    b = _bt("Rad", 47.5, book="Rad-Buch")
    db.execute("INSERT INTO guide_auswahl(book,region,region_name,sports,min_stars,ts,gesehen) VALUES(?,?,?,?,?,?,?)", ("Rad-Buch", "", "", json.dumps(["racebike"]), 4, T0, "[]"))
    j = _api(cl, seed=1).json()
    assert j["sportarten"] == [{"k": "hike", "n": 1}, {"k": "racebike", "n": 1}]
    assert _ids(_api(cl, seed=1, sport="racebike")) == [b] and _ids(_api(cl, seed=1, sport="hike")) == [a]


def test_jahreszeit_nur_hinweis_kein_filter(cl):
    a = _bt("Sommertour", 47.5, text="KURZBESCHREIBUNG\nDer Weg ist nur im Sommer begehbar.\n\nQUELLEN\nBuch")
    b = _bt("Ohne", 47.5)
    r = _api(cl, seed=1, monat=1, lat=47.5, lng=11.0).json()
    assert sorted(t["id"] for t in r["touren"]) == [a, b] and r["jahreszeit"] == "winter" and r["monat"] == 1
    t = next(t for t in r["touren"] if t["id"] == a)
    assert t["hinweis"] == {"text": "nur im Sommer", "passt": False} and t["beschr"] == 1
    assert next(t for t in r["touren"] if t["id"] == b)["hinweis"] is None
    r = _api(cl, seed=1, monat=7).json()
    assert next(t for t in r["touren"] if t["id"] == a)["hinweis"]["passt"] is True


def test_bewertung_der_buchtour_kommt_mit(cl):
    a = _bt("Gut", 47.5, stars=5)
    r = _api(cl, seed=3).json()
    assert r["touren"][0]["id"] == a and r["touren"][0]["ms"] == 5


def test_anders_wuerfeln_ueber_die_schnittstelle(cl):
    ids = [_bt(f"Tour {i}", 47.5 + i * 0.01) for i in range(8)]
    e = _ids(_api(cl, seed=11, lat=47.5, lng=11.0))
    z = _ids(_api(cl, seed=12, lat=47.5, lng=11.0, ausser=",".join(map(str, e))))
    assert len(e) == 3 and len(z) == 3 and not set(e) & set(z) and set(e + z) <= set(ids)
    assert _ids(_api(cl, seed=11, lat=47.5, lng=11.0)) == e


def test_leer_und_eingaben(cl):
    assert _api(cl, seed=1).json() == {"touren": [], "passend": 0, "monat": _api(cl).json()["monat"], "jahreszeit": _api(cl).json()["jahreszeit"], "sportarten": []}
    for bad in ({"lat": "abc", "lng": "1"}, {"lat": "47", "lng": "999"}, {"lat": "47"}, {"km": "-3"}, {"km": "x"}, {"monat": "13"}, {"seed": "x"}, {"ausser": "1,x"}):
        assert _api(cl, **bad).status_code == 400, bad
    assert _api(cl, seed="  ").status_code == 200 and _api(cl, seed="-5").status_code == 200


def test_betrachter_darf_vorschlaege_lesen(cl):
    _bt("Alpha", 47.5)
    cl.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"})
    v = _client()
    assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
    assert v.get("/api/guides/vorschlaege?seed=1").status_code == 200


# ---------- PDF ----------
TEXT = ("KURZBESCHREIBUNG\nSchöne Runde über die Höhen von Äpfelkirchen.\n\nTIPPS\n- Früh starten, Parkplatz füllt sich\n- Einkehr in der Größenhütte\n\n"
        "WEITERE ANGABEN\nLänge: 8,0 km | Aufstieg: 250 m\n\nQUELLEN\nRother Wanderführer, abgerufen am 04.12.2026")


def _jpg(w=900, h=600):
    from PIL import Image
    b = io.BytesIO()
    Image.effect_noise((w, h), 60).convert("RGB").save(b, "JPEG", quality=92)
    return b.getvalue()


def _bild(gid, raw=None):
    from app import wf_beschreibung as wb
    return wb.bild_anfuegen(gid, raw or _jpg())


def _pdf_text(data):
    r = pypdf.PdfReader(io.BytesIO(data))
    return len(r.pages), re.sub(r"\s+", " ", " ".join(p.extract_text() for p in r.pages))


@pytest.fixture
def netz(monkeypatch):
    from app import pdfgen, elev
    monkeypatch.setattr(pdfgen, "_tile", lambda *a: None)
    monkeypatch.setattr(elev, "lookup", lambda pts: None, raising=False)


def _plan(gid=None, name="Äpfel-Runde"):
    return db.execute("INSERT INTO plans(name,sport,pts,km,up,note,ts,quelle,guide_id,status) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (name, "hike", json.dumps(_line(47.5, 11.0, 60)), 8.0, 250, "", T0, "fuehrer", gid, "geplant"))


def test_plan_pdf_mit_beschreibung(cl, netz):
    g = _bt("Äpfelkirchen-Runde", 47.5, text=TEXT)
    _bild(g)
    pid = _plan(g)
    r = cl.get(f"/api/plans/{pid}/pdf")
    assert r.status_code == 200 and r.content[:5] == b"%PDF-"
    n, t = _pdf_text(r.content)
    assert n >= 2 and "Beschreibung aus dem Wanderführer" in t and "Äpfelkirchen" in t and "Höhen" in t and "Größenhütte" in t and "Früh starten, Parkplatz füllt sich" in t
    assert "Quellen" in t and "Rother Wanderführer, abgerufen am 04.12.2026" in t and "Nur für den privaten Gebrauch" in t and "Buch: Testbuch" in t
    ohne = cl.get(f"/api/plans/{_plan(None)}/pdf")
    n2, t2 = _pdf_text(ohne.content)
    assert "Beschreibung aus dem Wanderführer" not in t2 and n2 < n


def test_plan_pdf_ohne_beschreibung_unveraendert(cl, netz):
    g = _bt("Ohne Text", 47.5)                          # Buchtour ohne Beschreibung (auch mit Bild: ohne Text kein Anhang)
    _bild(g)
    p1, p2 = _plan(g, "Gleich"), _plan(None, "Gleich")
    a, b = cl.get(f"/api/plans/{p1}/pdf").content, cl.get(f"/api/plans/{p2}/pdf").content
    ta, tb = _pdf_text(a), _pdf_text(b)
    assert ta[0] == tb[0] and "Beschreibung aus dem Wanderführer" not in ta[1]
    assert abs(len(a) - len(b)) < 3000


def test_quellen_immer_auch_ohne_quellenabschnitt(cl, netz):
    g = _bt("Nur Text", 47.5, text="KURZBESCHREIBUNG\nEin kurzer Text.")
    n, t = _pdf_text(cl.get(f"/api/plans/{_plan(g)}/pdf").content)
    assert "Quellen" in t and "Wanderführer „Testbuch“, Buchtour „Nur Text“" in t


def test_eigener_wanderfuehrer_kommt_nicht_ins_pdf(cl, netz):
    _tour("t9", 47.5)
    g = db.execute("INSERT INTO guide_tours(book,title,pts,km,up,beschr,beschr_orig,beschr_edit,tour_id) VALUES(?,?,?,?,?,?,?,0,?)",
                   ("Mein Buch", "Eigene", json.dumps(_line(47.5, 11.0, 80)), 8.0, 250, "Strecke: 9 km\nNotiz: Parkplatz", "x", "t9"))
    assert wf_pdf.buchtour(g) is None
    n, t = _pdf_text(cl.get(f"/api/plans/{_plan(g)}/pdf").content)
    assert "Beschreibung aus dem Wanderführer" not in t


def test_tourblatt_mit_beschreibung(cl, netz):
    g = _bt("Äpfelkirchen-Runde", 47.5, text=TEXT)
    _tour("t1", 47.5)
    r = cl.get("/api/tours/t1/pdf?photos_on=0")
    assert r.status_code == 200 and r.content[:5] == b"%PDF-"
    n, t = _pdf_text(r.content)
    assert "Beschreibung aus dem Wanderführer" in t and "Äpfelkirchen" in t and "Größenhütte" in t and "Rother Wanderführer, abgerufen" in t and "Nur für den privaten Gebrauch" in t
    # ohne passende Buchtour: wie bisher
    _tour("t2", 49.0)
    n2, t2 = _pdf_text(cl.get("/api/tours/t2/pdf?photos_on=0").content)
    assert "Beschreibung aus dem Wanderführer" not in t2 and n2 < n
    # Buchtour ohne Text: nichts
    db.execute("UPDATE guide_tours SET beschr=NULL WHERE id=?", (g,))
    n3, t3 = _pdf_text(cl.get("/api/tours/t1/pdf?photos_on=0").content)
    assert "Beschreibung aus dem Wanderführer" not in t3 and n3 < n


def test_langer_text_mehrseitig_und_bild_klein(cl, netz):
    absatz = "Weiter geht es durch den Wald zur Äußeren Höhe, Größe der Mühe lohnt sich. " * 6
    lang = "KURZBESCHREIBUNG\n" + "\n\n".join(absatz for _ in range(40)) + "\n\nQUELLEN\nBuch XY"
    g = _bt("Lange Tour", 47.5, text=lang)
    ohne_bild = cl.get(f"/api/plans/{_plan(g)}/pdf").content
    _bild(g, _jpg(3000, 2000))
    mit = cl.get(f"/api/plans/{_plan(g)}/pdf").content
    n, t = _pdf_text(mit)
    assert n >= 4 and "Buch XY" in t and "Äußeren Höhe" in t
    assert len(mit) - len(ohne_bild) < 60_000                                     # ein Bild von höchstens 400 Pixeln, nicht das Original
    b = wf_pdf.titelbild(g)
    assert b and max(b[1], b[2]) == 400 and len(b[0]) < 60_000
    assert wf_pdf.titelbild(g, grau=True)[0] != b[0]
    assert wf_pdf.titelbild(999) is None


def test_fehlerhaftes_bild_bricht_das_pdf_nicht(cl, netz):
    g = _bt("Defekt", 47.5, text=TEXT)
    db.execute("INSERT INTO guide_images(gid,pos,img,v,ts) VALUES(?,?,?,?,?)", (g, 0, b"kein bild", "x", 1))
    n, t = _pdf_text(cl.get(f"/api/plans/{_plan(g)}/pdf").content)
    assert "Beschreibung aus dem Wanderführer" in t and "Größenhütte" in t


def test_absaetze_und_sonderzeichen():
    from reportlab.lib.styles import ParagraphStyle  # noqa: F401
    S = wf_pdf._stile("#000000", "#444444")
    ps = wf_pdf._absaetze("Zeile 1 <b> & mehr\nZeile 2\n\n- Punkt A\n• Punkt B\n\nŁódź ñ", S)
    assert len(ps) == 4
    assert "&lt;b&gt;" in ps[0].text and "&amp;" in ps[0].text and "<br/>" in ps[0].text
