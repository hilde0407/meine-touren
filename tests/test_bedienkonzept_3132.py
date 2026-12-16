"""3.113.2 – Bedienkonzept-Politur (docs/LEITFADEN-BEGRIFFE.md, Regeln 45 bis 49), am Quelltext geprüft (ohne Browser, schnell):
(45) Rücksprünge nennen das Ziel, (46) Datei erzeugen heißt „exportieren“ / aus Datei „importieren“, Fehlermeldung „Teilen nicht möglich“,
(47) Tippflächen und Symbolknöpfe mit aria-label, (48) das Blatt „Mehr“ endet mit „Schließen“, (49) der Zustand in Allgemein nennt die Prüfung wie die Datenpflege.
Dazu: jeder neue deutsche Text hat eine Übersetzung in Englisch, Französisch und Spanisch (00-i18n-neu.js)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def _js(name):
    return (JS / name).read_text(encoding="utf-8")


def _alle_js():
    return {p.name: p.read_text(encoding="utf-8") for p in JS.glob("*.js") if not p.name.startswith("00-i18n") and p.name != "gebiete-daten.js"}


def _zeilen_neu():
    body = _js("00-i18n-neu.js").split("window.I18N_NEU = `", 1)[1].rsplit("`", 1)[0]
    return {r.split(" || ")[0].strip(): [c.strip() for c in r.split(" || ")] for r in body.split("\n") if " || " in r}


def test_ruecksprung_nennt_das_ziel():
    alle = _alle_js()
    treffer = [n for n, t in alle.items() if "‹ Zur Tour<" in t]
    assert not treffer, f"„‹ Zur Tour“ heißt „‹ Zurück zur Tour“ (Regel 45): {treffer}"
    assert '<a class="back" href="#/areas">‹ Alle Gebiete</a>' in alle["68-gebiete.js"]
    assert alle["36-wegpunkte.js"].count("‹ Zurück zur Tour") == 2


def test_datei_erzeugen_heisst_exportieren():
    alle = _alle_js()
    for n, t in alle.items():
        assert "Als GPX herunterladen" not in t, n
        assert "PDF herunterladen" not in t, n
        assert "GPX-Datei herunterladen" not in t, n
        assert "Teilen ist nicht möglich" not in t, n
    assert "Als GPX exportieren" in alle["27-planung.js"]
    assert "importiere eine GPX-Datei" in alle["27-planung.js"] and "lade eine GPX-Datei" not in alle["27-planung.js"]
    assert ">Als PDF exportieren</button>" in alle["17-tourblatt.js"]
    assert "Teilen nicht möglich: " in alle["78-ski-export.js"]


def test_neue_texte_in_vier_sprachen():
    z = _zeilen_neu()
    for de in ("Als PDF exportieren", "PDF-Datei erzeugen und speichern", "Strecke als GPX-Datei exportieren", "Teilen nicht möglich: {}",
               "Setze mindestens zwei Punkte oder importiere eine GPX-Datei.", "Punkte", "links", "rechts", "Alternativen", "Puls im Schnitt", "Mit Herzfrequenz",
               "Zuletzt gemeldeten Standort zeigen", "Hier eine Notiz eintragen …", "Anfahrt, Einkehr, beste Jahreszeit …", "Neuland ({} km)", "Webhook-Adresse", "Tipp:"):
        assert de in z, de
        assert len(z[de]) == 4 and all(z[de]), de
    assert "Teilen ist nicht möglich: {}" not in z


def test_symbolknoepfe_tragen_aria_label():
    alle = _alle_js()
    for datei, muster in (("07-flug.js", 'id="ffs" title="Vollbild" aria-label="Vollbild"'),
                          ("18-wunschliste.js", 'aria-label="Von der Wunschliste entfernen"'),
                          ("25-ausruestung.js", 'aria-label="Ausrüstung dieser Tour ändern"'),
                          ("36-wegpunkte.js", 'aria-label="Notiz ändern"'),
                          ("36-wegpunkte.js", 'aria-label="Wegpunkt löschen"'),
                          ("36-wegpunkte.js", 'id="pcx" title="Schließen" aria-label="Schließen"'),
                          ("37-heimat.js", 'aria-label="Heimatort entfernen"')):
        assert muster in alle[datei], (datei, muster)


def test_tippflaechen_in_der_oberflaeche():
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert ".lvl button{min-height:44px}" in css and ".lvl button small{font-size:13px}" in css       # Lawinenwarnstufe
    assert "html.mob .starrow button.st{flex:0 0 44px}" in css                                          # Sterne schrumpfen nicht auf 40 px
    assert "#pf>.mut{grid-column:1/-1}" in css                                                          # Hinweis der Planung über die ganze Breite
    assert "html.mob .row>label.chk{display:inline-flex;align-items:center;min-height:44px}" in css
    assert ".rsup,.rsup input[type=file]{max-width:100%;min-width:0}" in css


def test_mehr_blatt_hat_schliessen():
    t = _js("11-benutzer.js")
    assert 'id="mx">Schließen</button>' in t and 'm2.querySelector("#mx").onclick = () => m2.remove();' in t


def test_ski_seite_nennt_bewegungszeit():
    s = _js("77-ski-ansicht.js")
    assert 'row("Bewegungszeit"' in s and "Aktive Zeit" not in s


def test_zustand_nennt_die_pruefung_wie_die_datenpflege():
    h = (ROOT / "app" / "health.py").read_text(encoding="utf-8")
    assert 'add("Touren ohne gespeicherte Strecke"' not in h and 'add("Touren ohne Strecke"' not in h   # 3.115.0: nur noch in der Datenpflege
    assert "Touren ohne gespeicherte Strecke" in _js("68-datenpflege.js")


def test_version_3132():
    from app import config
    assert config.VERSION.startswith("3.116.0 · Meine Touren")
    assert 'SL_APPV = "3.116.0"' in _js("54-ansichten.js")
    assert re.search(r'const V = "mt-v263"', (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8"))
