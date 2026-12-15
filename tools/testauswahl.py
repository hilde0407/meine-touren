#!/usr/bin/env python3
"""Testauswahl: nur die zur Änderung passenden Tests laufen lassen, den kompletten Lauf nur monatlich/auf Abruf (Regeln: tests/testkarte.json, Beschreibung: tests/README.md).

    python tools/testauswahl.py --basis v3.110.0 --zeige      # Trockenlauf: nur die Auswahl und die Gründe ausgeben
    python tools/testauswahl.py --basis <vorheriger Stand> --github   # für die CI: schreibt modus/tests nach $GITHUB_OUTPUT und den Bericht nach $GITHUB_STEP_SUMMARY
    python tools/testauswahl.py --dateien app/layout.py docs/x.md --zeige   # ohne Git, nur zum Ausprobieren
    --voll erzwingt den vollen Lauf.

Ablauf (reine Logik in `auswahl`, getestet in tests/test_testauswahl.py):
  1. Rückfall auf VOLL (sicher): erzwungen; letzter voller erfolgreicher Lauf unbekannt oder älter als `max_alter_tage` (31); mehr als `max_dateien` Dateien geändert; eine geänderte Kerndatei
     (`kern`: Datenbank, i18n, Service Worker, Workflows, requirements, Testhilfen …; reine Versionszeilen in `version_zeilen` zählen nicht); eine Datei, der keine Regel und kein Test zugeordnet werden kann.
  2. Sonst: Grundsatz-Satz (`grundsatz`, billig und querschnittlich) + je geänderter Datei: geänderte Testdatei selbst, Regeln aus der Testkarte, Testdateien mit gleichem Namensstamm,
     Testdateien, die die Datei erwähnen (Import/Name). Ignorierte Dateien (Doku) lösen nur den Grundsatz-Satz aus.
Ausgabe: Modus (voll/gezielt), Testdateien, Gründe. Fehlt eine Zuordnung, läuft sicherheitshalber alles."""
import argparse
import datetime
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KARTE = ROOT / "tests" / "testkarte.json"
TAG_RE = re.compile(r"^voll-ok-(\d{4})-(\d\d)-(\d\d)$")


def passt(pfad, muster):
    return fnmatch.fnmatchcase(pfad, muster)


def _stamm(pfad):
    """app/static/js/52-bausteine-uebersicht.js -> bausteine_uebersicht; app/layout.py -> layout."""
    n = pfad.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    n = re.sub(r"^\d+-", "", n).replace("-", "_")
    return n


def _erwaehnt(pfad, text):
    base = pfad.rsplit("/", 1)[-1]
    if base in text:
        return True
    if pfad.endswith(".py") and "/" in pfad:
        mod = base[:-3]
        pkg = pfad.rsplit("/", 1)[0].replace("/", ".")
        return bool(re.search(rf"{re.escape(pkg)}\.{re.escape(mod)}\b|from {re.escape(pkg)} import[^\n]*\b{re.escape(mod)}\b", text))
    return False


def nur_version(pfad, diff_zeilen, karte):
    """True, wenn alle geänderten Zeilen der Datei Versionszeilen sind (Muster `version_zeilen`)."""
    zeilen = diff_zeilen(pfad) if diff_zeilen else None
    if not zeilen:
        return False
    pats = [re.compile(p) for p in karte.get("version_zeilen", [])]
    return all(any(p.search(z) for p in pats) for z in zeilen)


def auswahl(geaendert, karte, test_dateien, lies=None, diff_zeilen=None, heute=None, letzter_voll=None, erzwinge_voll=False):
    """Gibt {"modus": "voll"|"gezielt", "tests": [...], "gruende": [...], "regeln": [...], "geaendert": [...]} zurück.
    `test_dateien`: alle Testdateien des Repositories; `lies(pfad)`: Text einer Testdatei; `diff_zeilen(pfad)`: geänderte Zeilen (ohne +/-) einer Datei."""
    geaendert = sorted(set(geaendert))
    res = {"modus": "gezielt", "tests": [], "gruende": [], "regeln": [], "geaendert": geaendert}
    voll = res["gruende"]
    if erzwinge_voll:
        voll.append("voller Lauf angefordert")
    heute = heute or datetime.date.today()
    maxalter = karte.get("max_alter_tage", 31)
    if letzter_voll is None:
        voll.append("Datum des letzten vollen Laufs unbekannt")
    elif (heute - letzter_voll).days > maxalter:
        voll.append(f"letzter voller Lauf {letzter_voll.isoformat()} ist älter als {maxalter} Tage")
    if len(geaendert) > karte.get("max_dateien", 40):
        voll.append(f"{len(geaendert)} Dateien geändert (mehr als {karte.get('max_dateien', 40)})")
    gewaehlt = set()
    for p in karte.get("grundsatz", []):
        gewaehlt.update(_expand(p, test_dateien))
    tmuster = karte.get("test_muster", ["tests/test_*.py"])
    for f in geaendert:
        if any(passt(f, m) for m in karte.get("kern", [])) and not nur_version(f, diff_zeilen, karte):
            voll.append(f"Kerndatei geändert: {f}")
            continue
        if any(passt(f, m) for m in karte.get("kern", [])):
            res["regeln"].append(f"{f}: nur Versionszeilen (Grundsatz-Satz)")
            continue
        regeln = [r for r in karte.get("regeln", []) if passt(f, r["muster"])]
        if not regeln and any(passt(f, m) for m in karte.get("ignorieren", [])):
            res["regeln"].append(f"{f}: ignoriert (nur Grundsatz-Satz)")
            continue
        treffer = set()
        if any(passt(f, m) for m in tmuster):
            treffer.add(f)
            res["regeln"].append(f"{f}: geänderter Test läuft selbst")
        stopp = False
        for r in regeln:
            t = set()
            for p in r["tests"]:
                t.update(_expand(p, test_dateien))
            treffer |= t
            res["regeln"].append(f"{f}: Regel {r['muster']} -> {len(t)} Ziel(e)")
            if r.get("stopp"):
                stopp = True
                break          # „stopp“: spätere, allgemeinere Regeln und die automatische Suche entfallen für diese Datei
        stamm = _stamm(f)
        if not stopp and len(stamm) >= 4 and not any(passt(f, m) for m in tmuster):
            st = {t for t in test_dateien if t.rsplit("/", 1)[-1].startswith("test_" + stamm)}
            if st:
                res["regeln"].append(f"{f}: gleicher Namensstamm -> {len(st)} Test(s)")
            treffer |= st
            if lies:
                ref = {t for t in test_dateien if _erwaehnt(f, lies(t) or "")}
                if len(ref) > karte.get("max_verweise", 80):
                    voll.append(f"{f} wird von {len(ref)} Tests erwähnt (zu breit)")
                elif ref - treffer:
                    res["regeln"].append(f"{f}: von {len(ref - treffer)} weiteren Test(s) erwähnt")
                treffer |= ref
        if not treffer:
            voll.append(f"keine Zuordnung für {f}")
        gewaehlt |= treffer
    res["tests"] = sorted(gewaehlt)
    if voll:
        res["modus"] = "voll"
    return res


def _expand(muster, test_dateien):
    t = [x for x in test_dateien if passt(x, muster)]
    if t:
        return t
    return [] if any(c in muster for c in "*?[") else [muster]          # Ziele ohne Testdatei (z. B. „web:ski_2560“) bleiben wörtlich


def letzter_voll_aus_tags(tags):
    d = None
    for t in tags:
        m = TAG_RE.match(t.strip())
        if m:
            x = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            d = x if d is None or x > d else d
    return d


def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def geaenderte_dateien(basis):
    r = _git("diff", "--name-only", basis, "HEAD")
    if r.returncode != 0:
        return None
    return [l for l in r.stdout.splitlines() if l.strip()]


def diff_zeilen_git(basis):
    def f(pfad):
        r = _git("diff", "-U0", basis, "HEAD", "--", pfad)
        return [l[1:] for l in r.stdout.splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    return f


def bericht(res, basis, letzter):
    z = [f"## Testauswahl: {'VOLLER Lauf' if res['modus'] == 'voll' else 'gezielter Lauf'}", f"Vergleichsstand: {basis or '(Dateiliste)'}; letzter voller Lauf: {letzter.isoformat() if letzter else 'unbekannt'}",
         f"Geänderte Dateien ({len(res['geaendert'])}): " + ", ".join(res["geaendert"][:30]) + (" …" if len(res["geaendert"]) > 30 else "")]
    if res["gruende"]:
        z += ["Rückfall auf voll, weil:"] + ["  - " + g for g in res["gruende"]]
    z += ["Zuordnung:"] + ["  - " + r for r in res["regeln"]]
    z += [f"Tests ({len(res['tests'])}):"] + ["  " + t for t in res["tests"]]
    return "\n".join(z)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--basis", help="Git-Stand, gegen den verglichen wird (Tag des letzten Release, Vorgänger-Commit)")
    ap.add_argument("--dateien", nargs="*", help="statt Git: Liste geänderter Dateien")
    ap.add_argument("--voll", action="store_true", help="vollen Lauf erzwingen")
    ap.add_argument("--zeige", action="store_true", help="Trockenlauf: nur ausgeben")
    ap.add_argument("--github", action="store_true", help="modus/tests nach $GITHUB_OUTPUT, Bericht nach $GITHUB_STEP_SUMMARY")
    ap.add_argument("--letzter-voll", help="JJJJ-MM-TT (sonst aus den Git-Tags voll-ok-JJJJ-MM-TT)")
    a = ap.parse_args(argv)
    karte = json.loads(KARTE.read_text(encoding="utf-8"))
    tests = sorted({str(p.relative_to(ROOT)).replace(os.sep, "/") for g in karte.get("test_glob", ["tests/test_*.py"]) for p in ROOT.glob(g)})
    letzter = datetime.date.fromisoformat(a.letzter_voll) if a.letzter_voll else letzter_voll_aus_tags(_git("tag", "--list", "voll-ok-*").stdout.split())
    geaendert, diffz, erzwinge = a.dateien, None, a.voll
    if geaendert is None:
        geaendert = geaenderte_dateien(a.basis) if a.basis else None
        if geaendert is None:
            geaendert, erzwinge = [], True
            print("Vergleichsstand unbekannt oder nicht erreichbar: voller Lauf", file=sys.stderr)
        else:
            diffz = diff_zeilen_git(a.basis)
    cache = {}

    def lies(p):
        if p not in cache:
            cache[p] = (ROOT / p).read_text(encoding="utf-8", errors="replace")
        return cache[p]
    res = auswahl(geaendert, karte, tests, lies, diffz, letzter_voll=letzter, erzwinge_voll=erzwinge)
    text = bericht(res, a.basis, letzter)
    print(text)
    if a.github:
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write(f"modus={res['modus']}\ntests={' '.join(res['tests'])}\n")
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write("```\n" + text + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
