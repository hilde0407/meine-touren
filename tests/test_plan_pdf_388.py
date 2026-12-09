"""3.88.0 Plan-PDF: geplante Tour als A4-Blatt (reportlab, Schwarzweiß). Server: PDF entsteht, Seitenzahl, Text (Titel, Zahlen, Notfall), fehlende Felder, ehrlicher Rückfall ohne Kacheln/Geländemodell,
Umlaute und lange Namen, große Tour, Dateiname, Berechtigung wie die Planung, nur Grautöne."""
import io
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pytest  # noqa: E402
from tests.test_core import fresh  # noqa: E402,F401

ROOT = Path(__file__).resolve().parent.parent
import pypdf  # noqa: E402  (steht in requirements-dev.txt)


def _text(data):
    r = pypdf.PdfReader(io.BytesIO(data))
    return len(r.pages), [p.extract_text() for p in r.pages]


def _flach(t):
    t = re.sub(r"\s+", " ", t)
    return re.sub(r"(\d)(km|m|Std\.)(?![A-Za-zäöüÄÖÜ])", r"\1 \2", t)      # je nach pypdf-Version fehlt das Leerzeichen vor der Einheit ("12,3km")


def _farben(img):
    raw = img.convert("RGB").tobytes()
    return {(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 3)}


def _pts(n=60, d=0.001):
    return [[47.0 + d * i, 11.0 + 0.0012 * i] for i in range(n)]


def _pts_meer(n=60):
    """Mitten im Atlantik: kein Land (seit 3.90.0 bestimmt das Plan-PDF das Land aus den Koordinaten; der Standardpfad liegt in Österreich)."""
    return [[40.0 + 0.001 * i, -20.0 + 0.0012 * i] for i in range(n)]


def _plan(**kw):
    d = {"name": "Zwölferkogel-Runde", "sport": "hike", "pts": _pts(), "km": 12.3, "up": 850, "down": 840, "max_alt": 2100, "est_h": 5.25, "plan_datum": "2026-07-18", "plan_start": "08:30"}
    d.update(kw)
    return d


@pytest.fixture
def netz(monkeypatch):
    """Kein Netz: keine Kacheln, Geländemodell liefert einen Anstieg."""
    from app import pdfgen, elev
    monkeypatch.setattr(pdfgen, "_tile", lambda *a: None)
    monkeypatch.setattr(elev, "terrain", lambda pts, *a, **k: [1000 + 3 * i for i, _ in enumerate(pts)])


def _speichern(**kw):
    from app import plan
    return plan.api_plan_save(_plan(**kw))["id"]


def test_blatt_eine_seite_mit_zahlen_und_notfall(netz):
    from app import plan_pdf, plan
    pid = _speichern(pts=_pts_meer(), note="Einkehr in der Hütte", links=[{"titel": "Lawinenbericht Tirol", "url": "https://lawine.example/x", "art": "wetter"}])
    r = plan.api_plan_pdf(pid)
    assert r.body[:5] == b"%PDF-" and r.media_type == "application/pdf"
    n, seiten = _text(r.body)
    t = _flach(seiten[0])
    assert n == 2                                                       # seit 3.89.1: die Tabelle „Notruf in den Alpenländern“ passt hier nicht mehr auf Seite 1 und steht auf Seite 2
    for erwartet in ("Zwölferkogel-Runde", "Wandern", "Sa, 18.07.2026", "Start 08:30 Uhr", "12,3 km", "850 m", "840 m", "2.100 m", "5:15 Std.", "Höhenprofil", "Einkehr in der Hütte",
                     "Rückkehr ca. 14:48 Uhr", "Aufgang", "Untergang", "Europäischer Notruf 112", "Mobilfunk kann fehlen", "Kontaktperson", "Telefon", "Wetter geprüft am", "Lawinenlage geprüft am",
                     "Lawinenbericht Tirol: https://lawine.example/x", "Seite 1 von 2"):
        assert erwartet in t, (erwartet, t)
    assert "Bergrettung" not in t and "144" not in t                  # Land der Tour unbekannt: Seite 1 zeigt nur 112 (Tabelle der Länder siehe test_plan_pdf_3891)
    assert plan_pdf.NOTRUF == "112"


def test_dateiname_und_kopfzeile(netz):
    from fastapi.testclient import TestClient
    from app import main
    pid = _speichern(name="Ärgerliche Größe / Gipfel: Süd")
    r = TestClient(main.app).get(f"/api/plans/{pid}/pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content[:5] == b"%PDF-"
    cd = r.headers["content-disposition"]
    assert cd.startswith("attachment;")
    voll = unquote(re.search(r"filename\*=UTF-8''([^;]+)", cd).group(1))
    assert voll == "Plan_Ärgerliche_Größe_Gipfel_Süd_2026-07-18.pdf", voll
    assert re.search(r'filename="Plan_Argerliche_Grosse_Gipfel_Sud_2026-07-18\.pdf"', cd), cd
    pid2 = _speichern(name="Ohne Datum", plan_datum=None, plan_start=None)
    cd2 = TestClient(main.app).get(f"/api/plans/{pid2}/pdf").headers["content-disposition"]
    assert re.search(r"Plan_Ohne_Datum_\d{4}-\d{2}-\d{2}\.pdf", unquote(cd2))             # ohne Termin: Tag des Speicherns


def test_berechtigung_wie_die_planung(netz):
    from fastapi.testclient import TestClient
    from app import main, db
    c = TestClient(main.app)
    assert c.get("/api/plans/99999/pdf").status_code == 404
    pid = _speichern()
    assert c.get(f"/api/plans/{pid}/pdf").status_code == 200
    db.put("plan_enabled", "0")                                        # Tourplanung aus: dieselbe 403-Sperre wie die ganze Planungs-Schnittstelle
    assert c.get(f"/api/plans/{pid}/pdf").status_code == 403
    assert c.get(f"/api/plans/{pid}").status_code == 403


def test_fehlende_felder(netz):
    from app import plan_pdf
    leer = {"id": 1, "name": "", "sport": None, "pts": "[]", "km": None, "up": None, "down": None, "max_alt": None, "est_h": None, "note": None, "ts": int(time.time()), "wps": None}
    data, stamm = plan_pdf.erzeugen(leer)
    n, seiten = _text(data)
    t = _flach("\n".join(seiten))
    assert n == 1 and "Planung" in t and "keine Kennzahlen gespeichert" in t and "keine Strecke gespeichert" in t and "Europäischer Notruf 112" in t
    assert "Rückkehr ca." not in t and "Termin" not in t and "Herkunft" not in t and "Notiz" not in t and "Wegpunkte" not in t
    assert stamm.startswith("Plan_Planung_")
    # nur Strecke, sonst nichts: Strecke wird aus den Punkten gemessen, keine erfundenen Werte
    kurz = dict(leer, name="Nur Linie", pts=json.dumps(_pts(10)))
    t = _flach("\n".join(_text(plan_pdf.erzeugen(kurz)[0])[1]))
    assert re.search(r"\d+,\d km", t) and "Aufstieg" not in t.replace("AUFSTIEG", "") and "Dauer" not in t and "Rückkehr ca." not in t
    # Datum ohne Startzeit: Sonnenzeiten ja, Rückkehr nein
    t = _flach("\n".join(_text(plan_pdf.erzeugen(dict(leer, name="Tag", pts=json.dumps(_pts(10)), est_h=3, plan_datum="2026-07-18"))[0])[1]))
    assert "Sa, 18.07.2026" in t and "Untergang" in t and "Rückkehr ca." not in t and not re.search(r"Start \d\d:\d\d", t)


def test_ehrlicher_rueckfall_ohne_karte_und_gelaendemodell(monkeypatch):
    from app import plan_pdf, pdfgen, elev
    monkeypatch.setattr(pdfgen, "_tile", lambda *a: None)

    def kaputt(*a, **k):
        raise RuntimeError("Geländedaten: HTTP 503")
    monkeypatch.setattr(elev, "terrain", kaputt)
    pid = _speichern(pts=_pts_meer())
    from app import plan
    n, seiten = _text(plan.api_plan_pdf(pid).body)
    t = _flach(seiten[0])
    assert n == 1 and "nur die Strecke" in t and "Kartenhintergrund" in t and "nicht erreichbar" in t
    assert "Geländemodell war beim Erzeugen nicht erreichbar" in t and "Höchster Punkt 1" not in t        # kein erfundenes Profil
    assert "850 m" in t and "Europäischer Notruf 112" in t                    # Zahlen aus der Planung bleiben


def test_mit_kacheln_nennt_die_quelle_und_kein_hinweis(monkeypatch):
    from PIL import Image
    from app import plan_pdf, pdfgen, elev, plan
    monkeypatch.setattr(pdfgen, "_tile", lambda *a: Image.new("RGB", (256, 256), "#3a9a4a"))
    monkeypatch.setattr(elev, "terrain", lambda pts, *a, **k: [1000 + i for i, _ in enumerate(pts)])
    t = _flach(_text(plan.api_plan_pdf(_speichern()).body)[1][0])
    assert "OpenStreetMap" in t and "Graustufen" in t and "Kartenhintergrund" not in t


def test_karte_und_pdf_nur_grautoene(monkeypatch):
    """Schwarzweißdruck: Kartenbild ohne Farbe (auch bei farbigen Kacheln), Vektorteil nur mit gleichen R/G/B-Werten."""
    from PIL import Image
    from app import pdfgen, plan, elev
    monkeypatch.setattr(pdfgen, "_tile", lambda *a: Image.new("RGB", (256, 256), "#3a9a4a"))
    img = pdfgen.map_image([(_pts(30), "#e11d74")], 900, 400, druck=True)
    assert img.info["tiles"] > 0
    assert all(abs(r - g) <= 1 and abs(g - b) <= 1 for r, g, b in _farben(img))
    bunt = pdfgen.map_image([(_pts(30), "#e11d74")], 900, 400)                      # ohne druck=True bleibt es farbig (Tourblatt unverändert)
    assert any(abs(r - g) > 20 for r, g, b in _farben(bunt))
    monkeypatch.setattr(elev, "terrain", lambda pts, *a, **k: [1000 + 3 * i for i, _ in enumerate(pts)])
    pid = _speichern(note="x", links=[{"titel": "W", "url": "https://w.example", "art": "wetter"}], wps={"wp": [_pts()[0], _pts()[20], _pts()[40], _pts()[59]]})
    r = pypdf.PdfReader(io.BytesIO(plan.api_plan_pdf(pid).body))
    n_farbe = 0
    for seite in r.pages:
        inhalt = seite.get_contents().get_data().decode("latin-1")
        for a, b, c, op in re.findall(r"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (rg|RG)\b", inhalt):
            n_farbe += 1
            assert float(a) == float(b) == float(c), (a, b, c, op)
        assert not re.search(r"\b(k|K)\b", re.sub(r"\([^)]*\)", "", inhalt))          # kein CMYK
    assert n_farbe > 5


def test_umlaute_und_lange_namen(netz):
    from app import plan_pdf, plan
    lang = "Überschreitung der Höchsten Spitze über Äcker, Öde Wände und Straße – Łódź Čapek " * 2
    pid = _speichern(name=lang[:120])
    r = plan.api_plan_pdf(pid)
    n, seiten = _text(r.body)
    t = _flach(seiten[0])
    assert n == 2 and "Überschreitung der Höchsten Spitze über Äcker, Öde Wände und Straße" in t
    assert "Lódz Capek" in t                                          # nicht darstellbare Buchstaben: Grundbuchstabe statt „?“
    stamm = plan_pdf.dateiname(lang[:120], "2026-07-18")
    assert len(stamm) <= len("Plan__2026-07-18") + 60 and stamm.startswith("Plan_Überschreitung") and re.fullmatch(r"[\w\-]+", stamm)
    assert "/" not in stamm and ":" not in stamm
    assert plan_pdf.dateiname("", None) == "Plan_Planung_ohne-Datum" and plan_pdf.dateiname("../../etc/passwd", "x2026-01-02y") == "Plan_etc_passwd_2026-01-02"
    # Name nur aus Sonderzeichen: Rückfall
    assert plan_pdf.dateiname("///", "2026-01-02") == "Plan_Planung_2026-01-02"


def test_wegpunkte_tabelle_seite_zwei(netz):
    from app import plan
    p = _pts(120)
    pid = _speichern(pts=p, wps={"wp": [p[0], p[30], p[60], p[90], p[119]]}, links=[{"titel": "Führer S. 12", "url": "https://f.example/s12", "art": "fuehrer"}])
    n, seiten = _text(plan.api_plan_pdf(pid).body)
    t = _flach(seiten[1])
    assert n == 2 and "Wegpunkte" in t and "Start" in t and "Punkt 3" in t and "Ziel" in t and "Führer S. 12: https://f.example/s12" in t and "Seite 2 von 2" in t
    assert "Rastplätze und Einkehr stehen nur" in t                   # ehrlich: keine Namen gespeichert
    km = [float(x.replace(",", ".")) for x in re.findall(r"(\d+,\d) \d[\d.]*(?: |$)", t)]
    assert km == sorted(km) and km[0] == 0.0                          # Kilometer wachsen entlang der Strecke
    # nur Start und Ziel / importierte Strecke mit sehr vielen Punkten: keine Wegpunkt-Tabelle, Seite 1 bleibt
    n, seiten = _text(plan.api_plan_pdf(_speichern(wps={"wp": [p[0], p[-1]]})).body)
    assert n == 2 and "Wegpunkte" not in "\n".join(seiten)
    n, seiten = _text(plan.api_plan_pdf(_speichern(pts=_pts(200), wps={"wp": _pts(200)})).body)
    assert n == 2 and "Wegpunkte" not in "\n".join(seiten)


def test_lange_notiz_steht_ganz_auf_seite_zwei(netz):
    from app import plan
    notiz = "Anfahrt mit dem Zug bis Mayrhofen, dann Bus. " * 40 + "ENDEMARKE"
    n, seiten = _text(plan.api_plan_pdf(_speichern(note=notiz[:4000])).body)
    assert 2 <= n <= 3 and "steht vollständig auf Seite 2" in _flach(seiten[0]) and "Europäischer Notruf 112" in seiten[0]      # Notfall bleibt auf Seite 1
    assert "Anfahrt mit dem Zug" in seiten[1]
    n, seiten = _text(plan.api_plan_pdf(_speichern(note="Kurz\nund bündig")).body)
    assert n == 2 and "Kurz" in seiten[0] and "und bündig" in seiten[0]


def test_grosse_tour(netz):
    from app import plan
    gross = [[40.0 + 0.0003 * i, -20.0 + 0.0004 * i + 0.01 * (i % 7 == 0)] for i in range(3000)]
    links = [{"titel": f"Link {i}", "url": f"https://l{i}.example/x", "art": "wetter" if i < 4 else "sonstiges"} for i in range(20)]
    pid = _speichern(name="Große Runde " + "x" * 100, pts=gross, km=950.5, up=61234, down=61000, max_alt=3798, est_h=300.5, note="n" * 4000, links=links,
                     wps={"wp": [gross[i * 49] for i in range(60)]})
    t0 = time.time()
    r = plan.api_plan_pdf(pid)
    assert time.time() - t0 < 30
    n, seiten = _text(r.body)
    assert 2 <= n <= 5 and "950,5 km" in _flach(seiten[0]) and "61.234 m" in _flach(seiten[0]) and "300:30 Std." in _flach(seiten[0])
    assert "Europäischer Notruf 112" in seiten[0] and f"Seite 1 von {n}" in seiten[0]
    assert "Link 19: https://l19.example/x" in _flach("\n".join(seiten))              # auch weitere Links stehen auf Seite 2
    assert len(r.body) < 3_000_000


def test_gleiche_planung_gleicher_inhalt_keine_nebenwirkung(netz):
    from app import plan, db
    pid = _speichern(note="Unverändert")
    vorher = db.one("SELECT * FROM plans WHERE id=?", (pid,))
    plan.api_plan_pdf(pid)
    assert db.one("SELECT * FROM plans WHERE id=?", (pid,)) == vorher                 # nur lesend
    assert db.one("SELECT COUNT(*) AS n FROM plans")["n"] == 1


def test_version_und_unterlagen():
    from app import config
    assert config.VERSION.startswith("3.105.7 · Meine Touren")
    sw = (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v243"' in sw and "plans\\/[^/]+\\/pdf" in sw
    assert 'SL_APPV = "3.105.7"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    note = (ROOT / "docs" / "versionen" / "3.88.0.md").read_text(encoding="utf-8")
    assert note.startswith("# 3.88.0") and "Nicht auf einem echten Gerät" in note and "Drucker" in note
    assert "3.88.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8").split("## Version 3.87.1")[0]
    assert "(3.88.0.md)" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    h = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Als PDF exportieren" in h and "Notruf 112" in h and "Schwarzweiß" in h
    assert "pypdf" in (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
