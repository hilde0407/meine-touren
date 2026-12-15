"""Kern und volle Suite (tests/README.md): jeder Test liegt in genau einem Topf, Kern + Rest = alle gesammelten Tests (keine Lücke, keine Doppelung);
jede Hauptseite hat mindestens eine Browser-Stichprobe im Kern; scripts/test.py und die Workflows benutzen die Töpfe wie beschrieben."""
import functools
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github" / "workflows"


_SAMMLER = """
import json, sys
import pytest

class Sammler:
    def pytest_collection_finish(self, session):
        json.dump([[i.nodeid, sorted({m.name for m in i.iter_markers()})] for i in session.items], open(sys.argv[1], "w"))

sys.exit(pytest.main(["--collect-only", "-q", "-p", "no:randomly", "-p", "no:cacheprovider", "tests"], plugins=[Sammler()]) and 1)
"""


@functools.lru_cache(maxsize=None)
def _sammlung():
    """Alle gesammelten Tests mit ihren Marken – EINMAL gesammelt (früher je Aufruf von `_ids` ein eigener pytest-Lauf mit `-m`: fünf Sammlungen zu je rund 4 s, zusammen 22 s)."""
    with tempfile.TemporaryDirectory() as d:
        ziel = Path(d) / "sammlung.json"
        out = subprocess.run([sys.executable, "-c", _SAMMLER, str(ziel)], capture_output=True, text=True, cwd=ROOT, timeout=300)
        assert ziel.exists(), out.stdout[-2000:] + out.stderr[-2000:]
        daten = json.loads(ziel.read_text(encoding="utf-8"))
    assert daten, out.stdout[-2000:] + out.stderr[-2000:]
    return tuple((i, frozenset(m)) for i, m in daten)


def _ids(*args):
    """Test-IDs wie `pytest --collect-only -q [-m <Ausdruck>] tests`; unterstützt wird nur, was die Tests hier brauchen: kein `-m`, `-m <marke>` und `-m "not <marke>"`."""
    if not args:
        return [i for i, _ in _sammlung()]
    assert args[0] == "-m" and len(args) == 2, args
    ausdruck = args[1].strip()
    if ausdruck.startswith("not "):
        marke = ausdruck[4:].strip()
        return [i for i, m in _sammlung() if marke not in m]
    return [i for i, m in _sammlung() if ausdruck in m]


def test_kern_plus_rest_gleich_alle():
    alle, kern, rest = _ids(), _ids("-m", "not voll"), _ids("-m", "voll")
    assert len(alle) == len(set(alle))
    assert set(kern) | set(rest) == set(alle) and not set(kern) & set(rest)
    assert len(kern) + len(rest) == len(alle)
    browser_kern = _ids("-m", "kern")
    assert set(browser_kern) <= set(kern) and set(browser_kern) <= set(_ids("-m", "browser"))      # „kern“ nur an Browsertests (Server-Tests sind ohnehin im Kern)
    assert 15 <= len(browser_kern) <= 60, len(browser_kern)                                        # Stichprobe, nicht die halbe Suite
    files = {i.split("::")[0] for i in rest}
    assert "tests/test_uebersicht_bilder_354.py" not in files and "tests/test_stil.py" not in files   # Server- und Stiltests immer im Kern


def test_jede_hauptseite_hat_eine_stichprobe_im_kern():
    kern = _ids("-m", "kern")
    need = {
        "Übersicht, Karte, Tourenliste, Statistik, Rückblick, Reisen, Wanderführer, Fotos, Prüfen, Verwaltung, Konto, Suche, Tourseite, Vergleich": "tests/test_browser.py::test_view_loads_without_errors",
        "Tourseite (Haupt- und Unterseite)": "tests/test_tourseite_ui.py::",
        "Statistik": "tests/test_statistik_ui.py::",
        "Tourenliste mit Fotos": "tests/test_titelfotos_352_ui.py::",
        "Foto-Streifen": "tests/test_fotostreifen_351_ui.py::",
        "Wanderführer": "tests/test_wanderfuehrer_353_ui.py::",
        "Aufzeichnen-Seite der App": "tests/test_app_aufzeichnen_349_ui.py::",
        "Aufzeichnen im Browser": "tests/test_browser.py::test_record_view_app",
        "Verwaltung (Reiter)": "tests/test_browser.py::test_admin_tabs",
        "Übersicht (Bilder, Bausteine)": "tests/test_uebersicht_bilder_354_ui.py::",
        "Seite anpassen": "tests/test_seitenlayout_ui.py::",
        "Karte": "tests/test_karte_343_ui.py::",
    }
    missing = [k for k, p in need.items() if not any(i.startswith(p) for i in kern)]
    assert not missing, missing
    src = (ROOT / "tests" / "test_browser.py").read_text(encoding="utf-8")
    views = re.search(r"^VIEWS = \[(.*?)\]", src, re.M | re.S).group(1)
    for v in ("dash", "map", "tours", "records", "trips", "places", "photos", "check", "admin", "account", "tour/"):
        assert f'"{v}' in views, v


def _build():
    spec = importlib.util.spec_from_file_location("mt_test_script", ROOT / "scripts" / "test.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.build


def test_skript_modi():
    build = _build()
    cmd, mode = build([])
    assert mode == "--kern" and cmd[cmd.index("-m", 3) + 1] == "not voll" and cmd[-1] == "tests"
    cmd, mode = build(["--voll"])
    assert mode == "--voll" and "-m" not in cmd[3:] and cmd[-1] == "tests"
    cmd, mode = build(["--rest"])
    assert cmd[cmd.index("-m", 3) + 1] == "voll"
    cmd, mode = build(["tests/test_stil.py", "-k", "x"])                     # genannte Dateien: alles darin, kein Kern-Filter
    assert mode == "--voll" and "-m" not in cmd[3:] and cmd[-3:] == ["tests/test_stil.py", "-k", "x"] and "tests" not in cmd
    cmd, mode = build(["--kern", "tests/test_browser.py"])
    assert cmd[cmd.index("-m", 3) + 1] == "not voll"


def test_haenger_waechter():
    """3.82.4: Zeitgrenze je Test (pytest-timeout), Wächter-Umgebung und -v für die CI; die CI lädt das Protokoll auch bei Abbruch hoch."""
    spec = importlib.util.spec_from_file_location("mt_test_script2", ROOT / "scripts" / "test.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    env = m.watch_env({"MT_TEST_TIMEOUT": "300"})
    assert env["MT_TEST_SLOW"] == "150" and env["MT_TEST_HARD"] == "600"
    assert "MT_TEST_HARD" not in m.watch_env({"MT_TEST_TIMEOUT": "0"})
    v = (WF / "tests-voll.yml").read_text(encoding="utf-8")
    assert 'MT_TEST_VERBOSE: "1"' in v and "tee testlauf.log" in v and "if: always()" in v and "actions/upload-artifact" in v
    assert re.search(r"(?m)^pytest-timeout==\d", (ROOT / "requirements-dev.txt").read_text(encoding="utf-8"))


def test_workflows():
    t = (WF / "tests.yml").read_text(encoding="utf-8")
    v = (WF / "tests-voll.yml").read_text(encoding="utf-8")
    r = (WF / "release.yml").read_text(encoding="utf-8")
    # Testauswahl: Push/Pull-Request gezielt, monatlich/auf Abruf/„[voll]“ komplett; die Auswahl selbst steckt in tests-voll.yml
    assert "uses: ./.github/workflows/tests-voll.yml" in t and "[voll]" in t and 'cron: "17 3 1 * *"' in t and "voll: false" in t and "voll: true" in t
    assert "python scripts/test.py --voll" in v and "tools/testauswahl.py" in v and "voll-ok-" in v and "workflow_call:" in v and "workflow_dispatch:" in v
    # Windows: monatlich (mit dem vollen Lauf), manuell mit „voll“ oder „[windows]“, volle Suite
    win = t[t.index("  windows:"):]
    assert "github.event_name == 'schedule'" in win and "workflow_dispatch" in win and "[windows]" in win and "scripts/test.py --voll" in win
    # Veröffentlichen: erst die volle Suite, dann die Veröffentlichung; Image und APK hängen an der Veröffentlichung
    jobs = r[r.index("jobs:"):]
    assert re.search(r"\n  tests:\n    uses: \./\.github/workflows/tests-voll\.yml", jobs)
    rel = jobs[jobs.index("\n  release:"):jobs.index("\n  docker:")]
    assert "\n    needs: tests\n" in rel and "gh release create" in rel
    assert jobs.index("\n  tests:") < jobs.index("\n  release:")
    assert "\n  docker:\n    needs: release\n" in jobs and "\n  android:\n    needs: release\n" in jobs
