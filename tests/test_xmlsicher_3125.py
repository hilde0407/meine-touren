"""3.112.5 – Sicherheitsbericht 2026-12, MT-16: XML aus fremden Dateien (Wanderführer-GPX, Wegpunkte) nur über defusedxml (app/xmlsafe.py):
Entitäten-Bombe, externe Entität (XXE), kein stiller Rückfall auf xml.etree."""
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import wanderfuehrer, wps, xmlsafe  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUNKTE = "".join(f'<trkpt lat="{49 + i / 1000}" lon="{8 + i / 1000}"><ele>{500 + i}</ele></trkpt>' for i in range(12))
WPT = '<wpt lat="49.5" lon="8.5"><name>Hütte</name><time>2026-05-01T09:00:00Z</time></wpt>'


def _gpx(kopf="", name="Tour", inhalt=""):
    return f'<?xml version="1.0"?>{kopf}<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>{name}</name><trkseg>{PUNKTE}</trkseg></trk>{WPT}{inhalt}</gpx>'


BOMBE = ('<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">'
         '<!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;"><!ENTITY lol4 "&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;">'
         '<!ENTITY lol5 "&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;&lol4;"><!ENTITY lol6 "&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;&lol5;">'
         '<!ENTITY lol7 "&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;&lol6;"><!ENTITY lol8 "&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;&lol7;">'
         '<!ENTITY lol9 "&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;&lol8;">]>')


def _marke(tmp_path):
    f = tmp_path / "geheim.txt"
    f.write_text("GEHEIMER-INHALT-4711", encoding="utf-8")
    return f


def _xxe(f):
    return f'<!DOCTYPE x [<!ENTITY xxe SYSTEM "file://{f}">]>'


def test_normales_xml_geht():
    root = xmlsafe.fromstring(_gpx(name="Rother 12 – Hütte & Co".replace("&", "&amp;")))
    assert sum(1 for e in root.iter() if e.tag.endswith("trkpt")) == 12
    title, pts = wanderfuehrer._guide_parse(_gpx(name="Mein Weg"), "x.gpx")
    assert title == "Mein Weg" and len(pts) == 12
    km, up = wanderfuehrer.guide_stats(_gpx(), pts)
    assert km > 1 and up is not None
    assert len(wps.from_gpx(_gpx())) == 1
    assert xmlsafe.fromstring(b"<a><b/></a>").tag == "a"
    with pytest.raises(xmlsafe.ParseError):
        xmlsafe.fromstring("<a><b></a>")                    # kaputtes XML bleibt ein gewöhnlicher ParseError


def test_entitaeten_bombe_wird_abgelehnt():
    text = _gpx(BOMBE, name="&lol9;")
    t0 = time.time()
    with pytest.raises(xmlsafe.ParseError) as e:
        xmlsafe.fromstring(text)
    assert "Entitäten" in str(e.value)
    with pytest.raises(xmlsafe.ParseError):
        wanderfuehrer._guide_parse(text, "x.gpx")
    assert wanderfuehrer.guide_stats(text, [(49.0, 8.0), (49.1, 8.1)])[1] is None       # Fehler beim Aufstieg -> None, kein Absturz
    assert wps.from_gpx(text) == []
    assert time.time() - t0 < 2.0                             # sofort, keine Entfaltung


def test_kleine_entitaet_ebenfalls_abgelehnt():
    """Auch eine harmlose Entitäten-Deklaration wird nicht gelesen (GPX braucht keine)."""
    with pytest.raises(xmlsafe.ParseError):
        xmlsafe.fromstring(_gpx('<!DOCTYPE g [<!ENTITY a "b">]>', name="&a;"))


def test_externe_entitaet_wird_nicht_gelesen(tmp_path):
    f = _marke(tmp_path)
    text = _gpx(_xxe(f), name="&xxe;")
    with pytest.raises(xmlsafe.ParseError):
        xmlsafe.fromstring(text)
    with pytest.raises(xmlsafe.ParseError):
        wanderfuehrer._guide_parse(text, "x.gpx")
    assert wps.from_gpx(text) == []
    # auch als Parameter-Entität / über eine Adresse
    for kopf in (f'<!DOCTYPE x [<!ENTITY % p SYSTEM "file://{f}"> %p;]>', '<!DOCTYPE x [<!ENTITY xxe SYSTEM "http://127.0.0.1:9/x">]>', f'<!DOCTYPE x SYSTEM "file://{f}">'):
        try:
            r = xmlsafe.fromstring(_gpx(kopf, name="&xxe;" if "xxe" in kopf else "t"))
        except xmlsafe.ParseError:
            continue
        assert "GEHEIMER-INHALT" not in "".join(r.itertext())      # ein externes DTD ohne Entität wird jedenfalls nicht geladen


def test_wanderfuehrer_endpunkt_bombe_und_xxe(tmp_path):
    from fastapi.testclient import TestClient
    from app import main, db
    f = _marke(tmp_path)
    with TestClient(main.app) as c:
        r = c.post("/api/guides", json={"book": "Buch", "items": [{"name": "bombe.gpx", "gpx": _gpx(BOMBE, name="&lol9;")}, {"name": "xxe.gpx", "gpx": _gpx(_xxe(f), name="&xxe;")}, {"name": "gut.gpx", "gpx": _gpx(name="Gut")}]})
        assert r.status_code == 200
        d = r.json()
        assert d["added"] == 1 and len(d["failed"]) == 2
        assert all("Entitäten" in x for x in d["failed"])        # lesbare Meldung statt Klassenname
        assert "GEHEIMER" not in str(d)
        titel = [x["title"] for x in db.query("SELECT title FROM guide_tours")]
        assert titel == ["Gut"]


def test_wegpunkte_aus_bombe_kein_import():
    from app import wps as w
    assert w.from_gpx(_gpx(BOMBE, name="&lol9;")) == []


def test_kein_stiller_rueckfall_ohne_defusedxml():
    """Fehlt defusedxml, bricht der Import von app.xmlsafe mit klarer Meldung ab (kein xml.etree-Rückfall)."""
    code = f"import sys; sys.path.insert(0, {str(ROOT)!r}); sys.modules['defusedxml'] = None; sys.modules['defusedxml.ElementTree'] = None\ntry:\n    import app.xmlsafe\nexcept ImportError as e:\n    print('FEHLER:', e); sys.exit(3)\nprint('GELADEN')"
    r = subprocess.run([sys.executable, "-I", "-c", code], cwd=ROOT, capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"}, timeout=60)
    assert r.returncode == 3 and "defusedxml" in r.stdout and "GELADEN" not in r.stdout, r.stdout + r.stderr


def test_quelltext_nutzt_nur_xmlsafe():
    """Keine Stelle in app/ liest XML mit xml.etree/minidom/sax/expat direkt (nur xmlsafe darf ParseError aus xml.etree importieren)."""
    bad = []
    for p in sorted((ROOT / "app").glob("*.py")):
        if p.name == "xmlsafe.py":
            continue
        t = p.read_text(encoding="utf-8")
        if re.search(r"^\s*(from|import)\s+xml\.(etree|dom|sax\.(?!saxutils)|parsers)|^\s*from\s+xml\s+import|\bminidom\b|\bexpatreader\b|\blxml\b", t, re.M):
            bad.append(p.name)
    assert bad == []
    assert "xml.etree" not in (ROOT / "app" / "wanderfuehrer.py").read_text(encoding="utf-8").split("def _guide_parse")[0]


def test_abhaengigkeit_in_allen_installationswegen():
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"^defusedxml>=0\.7", req, re.M)
    assert "requirements.txt" in (ROOT / "Dockerfile").read_text(encoding="utf-8") and "pip install -r requirements.txt" in (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert 'pip" install -q -r "$APP/requirements.txt"' in (ROOT / "deploy" / "install.sh").read_text(encoding="utf-8")        # Linux-Installation und -Update (update.sh ruft install.sh)
    assert "install.sh" in (ROOT / "deploy" / "update.sh").read_text(encoding="utf-8")
    mac = (ROOT / "mac" / "Meine-Touren-lokal.command").read_text(encoding="utf-8")
    assert "install -q -r" in mac and "import defusedxml" in mac                                                                  # richtet sich neu ein, wenn das Paket im venv fehlt
    assert "pip" in (ROOT / "windows" / "Meine-Touren-lokal.bat").read_text(encoding="utf-8") and "requirements.txt" in (ROOT / "windows" / "Meine-Touren-lokal.bat").read_text(encoding="utf-8")
