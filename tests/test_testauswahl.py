"""Testauswahl (tools/testauswahl.py): Szenarien der Zuordnung Änderung -> Tests und der sichere Rückfall auf den vollen Lauf."""
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import testauswahl as ta  # noqa: E402

KARTE = json.loads((ROOT / "tests" / "testkarte.json").read_text(encoding="utf-8"))
TESTS = sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in ROOT.glob("tests/test_*.py"))
HEUTE = datetime.date(2026, 12, 15)
FRISCH = datetime.date(2026, 12, 1)


def wahl(dateien, **kw):
    kw.setdefault("letzter_voll", FRISCH)
    return ta.auswahl(dateien, KARTE, TESTS, lambda p: (ROOT / p).read_text(encoding="utf-8", errors="replace"), heute=HEUTE, **kw)


def grundsatz():
    return {t for p in KARTE["grundsatz"] for t in ta._expand(p, TESTS)}


def test_nur_ski_js_nur_ski_tests_und_grundsatz():
    r = wahl(["app/static/js/75-ski-rechnung.js"])
    assert r["modus"] == "gezielt", r["gruende"]
    assert "tests/test_ski_3110_ui.py" in r["tests"] and grundsatz() <= set(r["tests"])
    assert not any("test_gebiete" in t or "test_cast" in t for t in r["tests"])


def test_nur_doku_nur_grundsatz():
    r = wahl(["docs/versionen/3.110.1.md", "README.md"])
    assert r["modus"] == "gezielt" and set(r["tests"]) == grundsatz()


def test_unbekannte_datei_voll():
    r = wahl(["app/static/js/" + "zz" + "-unbekannt.xyz"])          # Name nicht als Ganzes im Quelltext, sonst „erwähnt“ ihn dieser Test
    assert r["modus"] == "voll" and any("keine Zuordnung" in g for g in r["gruende"])


def test_workflow_requirements_conftest_datenbank_i18n_voll():
    for f in (".github/workflows/tests.yml", "requirements-dev.txt", "tests/conftest.py", "tests/helpers_ui.py", "app/db.py", "app/static/js/00-i18n-data.js", "app/static/sw.js", "android/app/build.gradle"):
        r = wahl([f])
        assert r["modus"] == "voll", f


def test_nur_versionszeilen_in_kerndatei_gelten_nicht_als_kernaenderung():
    r = wahl(["app/config.py", "app/static/sw.js"], diff_zeilen=lambda p: ['VERSION = "3.110.1 · Meine Touren (2026-12-15)"'] if p.endswith("config.py") else ['const V = "mt-v251";'])
    assert r["modus"] == "gezielt", r["gruende"]
    r = wahl(["app/config.py"], diff_zeilen=lambda p: ['VERSION = "3.110.1"', "TILE_FETCH = False"])
    assert r["modus"] == "voll"


def test_geaenderter_test_laeuft_selbst_und_namensstamm():
    r = wahl(["tests/test_kachel_proxy.py"])
    assert r["modus"] == "gezielt" and "tests/test_kachel_proxy.py" in r["tests"]
    r = wahl(["app/layout.py"])
    assert r["modus"] == "voll" or set(r["tests"]) - grundsatz()          # über Verweise (Import) gefundene Tests kommen dazu


def test_zu_viele_dateien_voll():
    r = wahl([f"docs/seite{i}.md" for i in range(KARTE["max_dateien"] + 1)])
    assert r["modus"] == "voll" and any("Dateien geändert" in g for g in r["gruende"])


def test_letzter_voller_lauf_zu_alt_oder_unbekannt_voll():
    assert wahl(["docs/a.md"], letzter_voll=datetime.date(2026, 11, 1))["modus"] == "voll"
    assert wahl(["docs/a.md"], letzter_voll=datetime.date(2026, 11, 20))["modus"] == "gezielt"
    r = ta.auswahl(["docs/a.md"], KARTE, TESTS, None, heute=HEUTE, letzter_voll=None)
    assert r["modus"] == "voll" and "unbekannt" in r["gruende"][0]


def test_erzwungen_voll_und_tags():
    assert wahl(["docs/a.md"], erzwinge_voll=True)["modus"] == "voll"
    assert ta.letzter_voll_aus_tags(["v3.1.0", "voll-ok-2026-11-03", "voll-ok-2026-12-01", "voll-ok-x"]) == datetime.date(2026, 12, 1)
    assert ta.letzter_voll_aus_tags(["v1"]) is None


def test_jede_testkarten_regel_trifft_mindestens_eine_testdatei():
    for r in KARTE["regeln"]:
        assert any(ta._expand(p, TESTS) for p in r["tests"]), r
    for p in KARTE["grundsatz"]:
        assert ta._expand(p, TESTS), p


def test_zeige_trockenlauf(capsys):
    assert ta.main(["--dateien", "docs/a.md", "--letzter-voll", datetime.date.today().isoformat(), "--zeige"]) == 0
    assert "gezielter Lauf" in capsys.readouterr().out
