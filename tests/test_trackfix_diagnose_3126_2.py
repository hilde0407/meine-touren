"""3.126.2 Diagnosetext: „Fahrt-Tempo“ nur bei echten Fahrten, schnelle Kandidaten heißen „vermutlich keine Fahrt“ (Regel 77); i18n der neuen Zeile."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from tests.test_trackfix_fahrt_3126_1 import _gehen, _gpx  # noqa: F401,E402
from app import tracks, trackfix  # noqa: E402


def _diag(teile, name):
    tid = tracks.adopt(_gpx(teile), name + ".gpx", name=name)[0]["id"]
    return trackfix.diagnose(tid)


def test_nur_kandidaten_kein_fahrt_tempo():
    d = _diag([_gehen(3600), (518, 120), _gehen(1800), (445, 97), _gehen(3600)], "Kandidaten")
    assert not any("Fahrt-Tempo" in x for x in d), d
    assert any("2 schnelle Abschnitte (vermutlich keine Fahrt)" == x for x in d), d


def test_ein_kandidat_einzahl():
    d = _diag([_gehen(3600), (518, 120), _gehen(3600)], "Einer")
    assert "1 schneller Abschnitt (vermutlich keine Fahrt)" in d and not any("Fahrt-Tempo" in x for x in d), d


def test_echte_fahrt_und_kandidat_getrennt():
    d = _diag([_gehen(7200), (1444, 169), _gehen(3600), (10000, 900)], "Beides")
    assert "1 Abschnitt mit Fahrt-Tempo (Seilbahn, Bus, Auto?)" in d and "1 schneller Abschnitt (vermutlich keine Fahrt)" in d, d


def test_nur_fahrt_wie_bisher():
    d = _diag([_gehen(3600), (10000, 900)], "Fahrt")
    assert "1 Abschnitt mit Fahrt-Tempo (Seilbahn, Bus, Auto?)" in d and not any("vermutlich keine Fahrt" in x for x in d), d


def test_i18n_regel_und_texte_in_allen_sprachen():
    js = (Path(__file__).resolve().parent.parent / "app/static/js/00-i18n.js").read_text(encoding="utf-8")
    assert "vermutlich keine Fahrt" in js and "pl(n, U.fast2[0], U.fast2[1])" in js
    for lang in ("en", "fr", "es"):
        zeile = next(z for z in js.splitlines() if z.startswith(f"    {lang}: {{photo"))
        assert re.search(r'fast2: \["[^"]+", "[^"]+"\]', zeile), lang
