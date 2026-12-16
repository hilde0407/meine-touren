"""Wartungsprüfung (tools/wartung.py): reine Logik und Trockenlauf, ohne Netz. Lauf: pytest oder `python tests/test_wartung.py`."""
import datetime
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import wartung as w  # noqa: E402


def test_versionen_und_grenzen():
    assert w.vtuple("1.46.0rc1") == (1, 46, 0) and w.vtuple("x") == ()
    assert w.bewerte_spec([(">=", "1.0")], "9.9") is None
    assert "festgenagelt" in w.bewerte_spec([("==", "1.2.0")], "1.3.0")
    assert w.bewerte_spec([("==", "1.3.0")], "1.3.0") is None
    assert "Obergrenze" in w.bewerte_spec([("<", "1.46")], "1.46.1")
    assert w.bewerte_spec([("<", "1.46")], "1.45.9") is None
    assert "Obergrenze" in w.bewerte_spec([("<=", "2.0")], "2.1")


def test_requirements_lesen():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "r.txt").write_text("-r x.txt\n# k\nfastapi>=0.110\nuvicorn[standard]>=0.29\ntzdata>=2024.1; sys_platform == 'win32'\nopentelemetry-api<1.46   # grund\n$(evil)\n", encoding="utf-8")
        alt = w.ROOT
        w.ROOT = Path(d)
        try:
            r = w.lies_requirements("r.txt")
        finally:
            w.ROOT = alt
    assert [n for n, _ in r] == ["fastapi", "uvicorn", "tzdata", "opentelemetry-api"]
    assert r[3][1] == [("<", "1.46")]


def test_gradle_lesen_in_diesem_repo():
    g = w.lies_gradle()
    assert any(a == "appcompat" for _, a, _, _ in g)
    assert all(w.NAME_RE.match(x) for t in g for x in t[:3])


def test_sauber_entfernt_markdown_und_steuerzeichen():
    t = w.sauber("a`b|c<d>\n\x00e" + "x" * 500, 50)
    assert not any(c in t for c in "`|<>\n\x00") and len(t) <= 51


def test_sdk_gegen_soll():
    with tempfile.TemporaryDirectory() as d:
        s = Path(d) / "soll.json"
        s.write_text(json.dumps({"stand": "2026-12-01", "ziel_sdk_pflicht": 99, "ziel_sdk_empfohlen": 99, "compile_sdk_empfohlen": 99}), encoding="utf-8")
        ab = w.pruefe_sdk(s, heute=datetime.date(2026, 12, 16))
        assert ab.status == "hinweis" and any("Play-Vorgabe 99" in z for z in ab.zeilen)
        s.write_text(json.dumps({"stand": "2020-01-01", "ziel_sdk_pflicht": 1}), encoding="utf-8")
        ab = w.pruefe_sdk(s, heute=datetime.date(2026, 12, 16))
        assert any("Tage alt" in z for z in ab.zeilen)
        s.write_text("kein json", encoding="utf-8")
        assert w.pruefe_sdk(s).status == "fehler"


def test_dienste_mit_attrappe():
    antworten = {"https://a.example/ok": (200, b"", ""), "https://a.example/limit": (429, b"", ""), "https://a.example/tot": (None, b"", "Zeitgrenze"), "https://a.example/kaputt": (503, b"", "")}
    alt = w.http
    w.http = lambda url, **kw: antworten[url]
    try:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "d.json"
            p.write_text(json.dumps({"dienste": [{"name": n, "url": u} for n, u in (("ok", "https://a.example/ok"), ("limit", "https://a.example/limit"), ("tot", "https://a.example/tot"), ("kaputt", "https://a.example/kaputt"))]}), encoding="utf-8")
            ab = w.pruefe_dienste(False, p, pause=0)
    finally:
        w.http = alt
    text = "\n".join(ab.zeilen)
    assert ab.status == "fehler" and "| ok | OK (200)" in text and "limit" in text and "tot: nicht erreichbar" in text and "kaputt: nicht erreichbar" in text


def test_http_nur_https():
    assert w.http("http://example.org/")[0] is None


def test_konfigurationsdateien_gueltig():
    s = json.loads((ROOT / "tools" / "wartung_soll.json").read_text(encoding="utf-8"))
    assert isinstance(s["ziel_sdk_pflicht"], int) and datetime.date.fromisoformat(s["stand"])
    d = json.loads((ROOT / "tools" / "wartung_dienste.json").read_text(encoding="utf-8"))
    assert d["dienste"] and all(x["url"].startswith("https://") and x.get("methode", "GET") in ("GET", "HEAD") for x in d["dienste"])


def test_issue_anlegen_oder_aktualisieren():
    def fake(vorhanden):
        log = []

        def gh(args):
            log.append(args)
            if args[:2] == ["issue", "list"]:
                return 0, json.dumps(vorhanden), ""
            return 0, "https://github.com/x/y/issues/9\n", ""
        return gh, log
    gh, log = fake([{"number": 5, "title": "Wartung 2026-11"}])
    assert w.issue_schreiben("Wartung 2026-12", "b.md", gh)[0] == "angelegt"
    assert log[-1][:2] == ["issue", "create"] and "wartung" in log[-1]
    gh, log = fake([{"number": 7, "title": "Wartung 2026-12"}])
    assert w.issue_schreiben("Wartung 2026-12", "b.md", gh)[0] == "aktualisiert"
    assert log[-1][:3] == ["issue", "edit", "7"]
    assert w.issue_schreiben("t", "b.md", lambda a: (1, "", "kaputt"))[0] == "fehler"


def test_pruefung_faellt_nicht_um():
    def boese(*a):
        raise RuntimeError("kaputt")
    ab = w.abgesichert("9. Test", boese, 1)
    assert ab.status == "fehler" and "kaputt" in ab.zeilen[0]


def test_trockenlauf_ende_null_und_bericht():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "b.md"
        assert w.main(["--trocken", "--ausgabe", str(out), "--issue", "--monat", "2026-12"]) == 0
        t = out.read_text(encoding="utf-8")
    assert t.startswith("# Wartung 2026-12") and "Trockenlauf" in t and "## 5." in t


def test_workflow_ist_dicht():
    import re
    t = (ROOT / ".github" / "workflows" / "wartung.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in t and re.search(r'cron: "(?!0 )\d+ \d+ 2 \* \*"', t)
    assert "contents: read" in t and "issues: write" in t and "contents: write" not in t
    for z in t.splitlines():          # keine Ausdrücke aus fremden Eingaben in Shell-Zeilen
        if z.strip() and not z.strip().startswith(("#", "- name", "env", "if:")) and "${{" in z and "run" in z:
            raise AssertionError("Ausdruck in run-Zeile: " + z)


if __name__ == "__main__":
    fehler = 0
    for n, f in sorted(globals().items()):
        if n.startswith("test_") and callable(f):
            try:
                f()
                print("ok  ", n)
            except Exception as e:  # noqa: BLE001
                fehler += 1
                print("FEHL", n, repr(e))
    sys.exit(1 if fehler else 0)
