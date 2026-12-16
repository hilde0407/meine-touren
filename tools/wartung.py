#!/usr/bin/env python3
"""Monatliche Wartungsprüfung (Workflow .github/workflows/wartung.yml, Beschreibung: docs/WARTUNG.md).
Sie ändert NICHTS am Code und veröffentlicht NICHTS: sie prüft nur und schreibt einen Bericht (Markdown), auf Wunsch als GitHub-Issue „Wartung JJJJ-MM“.

    python tools/wartung.py --trocken                  # lokal ohne Netz und ohne Fremdprogramme: nur lokale Prüfungen, Bericht auf der Konsole
    python tools/wartung.py --ausgabe bericht.md       # alle Prüfungen (Netz nötig), Bericht in Datei
    python tools/wartung.py --ausgabe bericht.md --issue   # zusätzlich Issue „Wartung JJJJ-MM“ anlegen/aktualisieren (braucht gh und GH_TOKEN, Recht issues: write)

Prüfungen: 1 bekannte Sicherheitslücken (pip-audit, npm audit, OSV für Gradle), 2 veraltete Bibliotheken (PyPI, Maven Central / Google Maven),
3 Android-Zielniveau gegen tools/wartung_soll.json, 4 Erreichbarkeit der Fremddienste (tools/wartung_dienste.json), 5 Gesundheit der Testkarte (tools/testauswahl.py).
Jede Prüfung ist einzeln abgesichert: ein fehlendes oder fehlerhaftes Werkzeug steht im Bericht, bricht den Lauf aber nie ab (Endestatus immer 0).
Sicherheit: keine Geheimnisse im Skript (gh liest GH_TOKEN selbst aus der Umgebung), kein Shell-Aufruf, Fremdtexte werden vor dem Einsetzen in den Bericht bereinigt."""
import argparse
import datetime
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOLL = ROOT / "tools" / "wartung_soll.json"
DIENSTE = ROOT / "tools" / "wartung_dienste.json"
STANDARD_UA = "Wartungspruefung/1.0 (monatlicher Erreichbarkeitstest)"
STATI = {"ok": "OK", "hinweis": "HINWEIS", "fehler": "FEHLER", "uebersprungen": "übersprungen", "nz": "nicht zutreffend"}
NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
MAVEN_UNSTABIL = re.compile(r"(?i)alpha|beta|rc|dev|snapshot|preview|eap|-m\d|cr\d")
GOOGLE_PRAEFIX = ("androidx.", "com.android.", "com.google.android.", "com.google.mlkit", "com.google.firebase")
MAVEN_QUELLEN = {"central": "https://repo1.maven.org/maven2", "google": "https://dl.google.com/dl/android/maven2"}


# ---------------------------------------------------------------- Hilfen

def sauber(text, n=200):
    """Fremdtext für den Bericht: Steuerzeichen und Markdown-Sonderzeichen raus, gekürzt."""
    t = re.sub(r"[\x00-\x1f\x7f`|<>\[\]]", " ", str(text))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:n] + ("…" if len(t) > n else "")


def vtuple(v):
    """'1.46.0rc1' -> (1, 46, 0); nicht lesbar -> ()."""
    m = re.match(r"\d+(?:\.\d+)*", str(v).strip())
    return tuple(int(x) for x in m.group(0).split(".")) if m else ()


def http(url, methode="GET", daten=None, ua=STANDARD_UA, timeout=10, max_bytes=2_000_000):
    """(status, body, fehler); status None bei Netzfehler. Nur https."""
    if not url.startswith("https://"):
        return None, b"", "nur https erlaubt"
    kopf = {"User-Agent": ua, "Accept": "*/*"}
    if daten is not None:
        daten = json.dumps(daten).encode()
        kopf["Content-Type"] = "application/json"
    rq = urllib.request.Request(url, data=daten, method=methode, headers=kopf)
    try:
        with urllib.request.urlopen(rq, timeout=timeout) as r:
            return r.status, (r.read(max_bytes) if methode != "HEAD" else b""), ""
    except urllib.error.HTTPError as e:
        return e.code, b"", ""
    except Exception as e:  # noqa: BLE001 - jeder Netzfehler ist nur eine Meldung
        return None, b"", sauber(f"{type(e).__name__}: {e}", 120)


def http_json(url, **kw):
    st, body, fehler = http(url, **kw)
    if st != 200:
        return None, f"HTTP {st}" if st else fehler
    try:
        return json.loads(body.decode("utf-8", "replace")), ""
    except ValueError:
        return None, "keine gültige JSON-Antwort"


def lauf(cmd, timeout=900, cwd=None):
    """Fremdprogramm ohne Shell. (Rückgabecode, stdout, stderr) oder (None, '', Fehlertext)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, check=False)
        return r.returncode, r.stdout, r.stderr
    except FileNotFoundError:
        return None, "", f"{cmd[0]} nicht gefunden"
    except subprocess.TimeoutExpired:
        return None, "", f"{cmd[0]}: Zeitgrenze von {timeout} s überschritten"
    except Exception as e:  # noqa: BLE001
        return None, "", sauber(f"{type(e).__name__}: {e}", 160)


class Abschnitt:
    def __init__(self, titel):
        self.titel, self.status, self.zeilen = titel, "ok", []

    def hinweis(self, text):
        self.zeilen.append("- " + text)
        if self.status == "ok":
            self.status = "hinweis"

    def fehler(self, text):
        self.zeilen.append("- **" + text + "**")
        self.status = "fehler"

    def info(self, text):
        self.zeilen.append("- " + text)

    def setze(self, status):
        self.status = status


def abgesichert(titel, fkt, *a):
    """Führt eine Prüfung aus; jeder unerwartete Fehler wird Teil des Berichts."""
    try:
        return fkt(*a)
    except Exception as e:  # noqa: BLE001
        ab = Abschnitt(titel)
        ab.fehler(f"Prüfung selbst fehlgeschlagen: {sauber(type(e).__name__ + ': ' + str(e))}")
        return ab


# ---------------------------------------------------------------- Quellen lesen

def dateien(muster):
    """Git-verfolgte Dateien (sonst Verzeichnisbaum), die zu einem der Glob-Muster passen; node_modules und Build-Ordner ausgenommen."""
    rc, out, _ = lauf(["git", "ls-files"], timeout=60, cwd=ROOT)
    if rc == 0 and out.strip():
        alle = out.splitlines()
    else:
        alle = [str(p.relative_to(ROOT)).replace(os.sep, "/") for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return sorted(f for f in alle if "node_modules/" not in f and "/build/" not in f and any(fnmatch.fnmatchcase(f, m) for m in muster))


REQ_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*(.*)$")
OP_RE = re.compile(r"(===|==|~=|!=|>=|<=|<|>)\s*([0-9][^\s,;]*)")


def lies_requirements(pfad):
    """[(name, [(op, version)])] aus einer requirements-Datei (Kommentare, -r, Marker nach ';' ignoriert)."""
    res = []
    for z in (ROOT / pfad).read_text(encoding="utf-8", errors="replace").splitlines():
        z = z.split("#", 1)[0].split(";", 1)[0].strip()
        if not z or z.startswith("-"):
            continue
        m = REQ_RE.match(z)
        if m and NAME_RE.match(m.group(1)):
            res.append((m.group(1), OP_RE.findall(m.group(2))))
    return res


GRADLE_DEP_RE = re.compile(r"""(?:implementation|api|compileOnly|runtimeOnly|testImplementation|androidTestImplementation|kapt|annotationProcessor|classpath)\s*\(?\s*(?:platform\(\s*)?['"]([^'":\s]+):([^'":\s]+):([^'":\s]+)['"]""")
GRADLE_PLUGIN_RE = re.compile(r"""id\s*\(?\s*['"]([\w.]+)['"]\s*\)?\s+version\s+['"]([^'"]+)['"]""")
PLUGIN_ZU_ARTEFAKT = {"com.android.application": ("com.android.tools.build", "gradle"), "com.android.library": ("com.android.tools.build", "gradle")}


def lies_gradle():
    """[(gruppe, artefakt, version, datei)] aus allen build.gradle unter android/."""
    res, gesehen = [], set()
    for f in dateien(["android/build.gradle", "android/*/build.gradle", "build.gradle"]):
        text = (ROOT / f).read_text(encoding="utf-8", errors="replace")
        text = re.sub(r"(?m)^\s*//.*$", "", text)
        kandidaten = [(g, a, v) for g, a, v in GRADLE_DEP_RE.findall(text)]
        for pid, v in GRADLE_PLUGIN_RE.findall(text):
            if pid in PLUGIN_ZU_ARTEFAKT:
                kandidaten.append((*PLUGIN_ZU_ARTEFAKT[pid], v))
        for g, a, v in kandidaten:
            if "$" in v or not (NAME_RE.match(g) and NAME_RE.match(a) and NAME_RE.match(v)) or (g, a, v) in gesehen:
                continue
            gesehen.add((g, a, v))
            res.append((g, a, v, f))
    return res


# ---------------------------------------------------------------- 1 Sicherheitslücken

def pruefe_sicherheit(trocken):
    ab = Abschnitt("1. Bekannte Sicherheitslücken in Abhängigkeiten")
    reqs = dateien(["requirements*.txt"])
    gradle = lies_gradle()
    pkgs = dateien(["package.json", "*/package.json", "*/*/package.json"])
    if not (reqs or gradle or pkgs):
        ab.setze("nz")
        ab.info("keine requirements-Dateien, Gradle-Abhängigkeiten oder package.json gefunden")
        return ab
    ab.info(f"geprüft werden: {len(reqs)} requirements-Datei(en), {len(gradle)} Gradle-Abhängigkeit(en), {len(pkgs)} package.json")
    if trocken:
        ab.setze("uebersprungen")
        ab.info("Trockenlauf: pip-audit, npm audit und OSV-Abfrage nicht ausgeführt")
        return ab
    # Python: pip-audit
    if reqs:
        exe = shutil.which("pip-audit")
        cmd0 = [exe] if exe else None
        if not cmd0:
            ab.hinweis("pip-audit ist nicht installiert: Python-Abhängigkeiten NICHT geprüft")
        for f in reqs if cmd0 else []:
            rc, out, err = lauf(cmd0 + ["-r", f, "-f", "json", "--progress-spinner", "off"], timeout=900, cwd=ROOT)
            try:
                daten = json.loads(out)
            except ValueError:
                ab.hinweis(f"`{f}`: pip-audit lieferte kein auswertbares Ergebnis (Rückgabe {rc}): {sauber(err or out, 160)}")
                continue
            deps = daten.get("dependencies", [])
            treffer = [(d.get("name", "?"), d.get("version", "?"), v) for d in deps for v in d.get("vulns", [])]
            uebersprungen = [d.get("name", "?") for d in deps if d.get("skip_reason")]
            if treffer:
                for n, v, vu in treffer[:25]:
                    ab.fehler(f"`{f}`: {sauber(n, 60)} {sauber(v, 30)} – {sauber(vu.get('id', '?'), 40)}, behoben in: {sauber(', '.join(vu.get('fix_versions', [])) or 'unbekannt', 60)}")
            else:
                ab.info(f"`{f}`: keine bekannten Lücken ({len(deps)} Pakete)")
            if uebersprungen:
                ab.hinweis(f"`{f}`: nicht prüfbar (übersprungen): {sauber(', '.join(uebersprungen[:15]), 200)}")
    # npm
    for p in pkgs:
        ordner = ROOT / Path(p).parent
        if not (ordner / "package-lock.json").exists():
            ab.hinweis(f"`{p}`: keine package-lock.json, npm audit nicht möglich")
            continue
        rc, out, err = lauf(["npm", "audit", "--json"], timeout=300, cwd=ordner)
        try:
            v = json.loads(out)["metadata"]["vulnerabilities"]
            n = sum(v.get(k, 0) for k in ("low", "moderate", "high", "critical"))
            (ab.fehler if n else ab.info)(f"`{p}`: npm audit: {n} Lücke(n) " + sauber(json.dumps(v), 120))
        except (ValueError, KeyError, TypeError):
            ab.hinweis(f"`{p}`: npm audit ohne auswertbares Ergebnis: {sauber(err or out, 160)}")
    # Gradle: OSV
    fehl = 0
    for g, a, v, f in gradle:
        daten, e = http_json("https://api.osv.dev/v1/query", methode="POST", daten={"package": {"name": f"{g}:{a}", "ecosystem": "Maven"}, "version": v})
        if daten is None:
            fehl += 1
            continue
        for vu in daten.get("vulns", [])[:5]:
            ab.fehler(f"Gradle `{g}:{a}:{v}` – {sauber(vu.get('id', '?'), 40)}: {sauber(vu.get('summary', ''), 140)}")
    if gradle and fehl == len(gradle):
        ab.hinweis("OSV-Abfrage für Gradle-Abhängigkeiten nicht erreichbar: nicht geprüft")
    elif gradle and fehl:
        ab.hinweis(f"OSV-Abfrage für {fehl} von {len(gradle)} Gradle-Abhängigkeiten fehlgeschlagen")
    elif gradle and ab.status == "ok":
        ab.info(f"Gradle (OSV): keine bekannten Lücken in {len(gradle)} Abhängigkeiten")
    return ab


# ---------------------------------------------------------------- 2 Veraltete Bibliotheken

def bewerte_spec(ops, neueste):
    """Befund (Text) oder None für eine Anforderung gegenüber der neuesten Version."""
    ln = vtuple(neueste)
    for op, v in ops:
        t = vtuple(v)
        if op in ("==", "===") and t != ln:
            return f"festgenagelt auf {v}, neueste ist {neueste}"
        if op == "<" and ln >= t:
            return f"Obergrenze <{v} schließt die neueste Version {neueste} aus"
        if op == "<=" and ln > t:
            return f"Obergrenze <={v} schließt die neueste Version {neueste} aus"
        if op == "~=" and ln[:len(t) - 1] != t[:-1]:
            return f"~={v} schließt die neueste Version {neueste} aus"
    return None


def maven_neueste(g, a):
    """(neueste stabile Version oder None, Quelle, Fehler)."""
    pfad = "/".join(urllib.parse.quote(x, safe="") for x in g.split(".")) + "/" + urllib.parse.quote(a, safe="")
    reihe = ["google", "central"] if g.startswith(GOOGLE_PRAEFIX) else ["central", "google"]
    letzter = ""
    for q in reihe:
        st, body, fehler = http(f"{MAVEN_QUELLEN[q]}/{pfad}/maven-metadata.xml", timeout=15)
        if st == 200:
            vs = [v for v in re.findall(r"<version>([^<]{1,64})</version>", body.decode("utf-8", "replace")) if not MAVEN_UNSTABIL.search(v) and vtuple(v)]
            if vs:
                return max(vs, key=vtuple), q, ""
        letzter = f"HTTP {st}" if st else fehler
    return None, "", letzter or "keine stabile Version gefunden"


def pruefe_veraltet(trocken):
    ab = Abschnitt("2. Veraltete Bibliotheken")
    reqs = dateien(["requirements*.txt"])
    gradle = lies_gradle()
    if not (reqs or gradle):
        ab.setze("nz")
        ab.info("keine Python- oder Gradle-Abhängigkeiten gefunden")
        return ab
    pakete = {}
    for f in reqs:
        for name, ops in lies_requirements(f):
            pakete.setdefault(name.lower(), (name, ops, f))
    ab.info(f"{len(pakete)} Python-Paket(e) in {len(reqs)} Datei(en); {len(gradle)} Gradle-Abhängigkeit(en)")
    if trocken:
        ab.setze("uebersprungen")
        ab.info("Trockenlauf: Abfrage von PyPI, Maven Central und Google Maven nicht ausgeführt")
        for g, a, v, f in gradle:
            ab.info(f"Gradle: `{g}:{a}` = {v} (`{f}`)")
        return ab
    ohne, offen, fehl = 0, 0, []
    for key in sorted(pakete):
        name, ops, f = pakete[key]
        daten, e = http_json(f"https://pypi.org/pypi/{urllib.parse.quote(name, safe='')}/json", timeout=15)
        if daten is None:
            fehl.append(f"{name} ({e})")
            continue
        neueste = str(daten.get("info", {}).get("version", ""))
        b = bewerte_spec(ops, neueste) if vtuple(neueste) else None
        if b:
            offen += 1
            ab.hinweis(f"Python `{sauber(name, 60)}` (`{f}`): {sauber(b, 140)}")
        else:
            ohne += 1
    ab.info(f"Python: {ohne} ohne Befund (`>=` oder passende Grenzen nehmen die neueste Version), {offen} mit Hinweis")
    if fehl:
        ab.hinweis(f"PyPI-Abfrage fehlgeschlagen für: {sauber(', '.join(fehl[:12]), 240)}")
    gfehl = []
    for g, a, v, f in gradle:
        neu, q, e = maven_neueste(g, a)
        if not neu:
            gfehl.append(f"{g}:{a} ({e})")
            continue
        if vtuple(neu) > vtuple(v):
            art = "neue Hauptversion" if vtuple(neu)[:1] != vtuple(v)[:1] else "neuere Version"
            ab.hinweis(f"Gradle `{g}:{a}`: {v} -> {neu} ({art}, Quelle {q}; Android-Updates nur mit Gerätetest)")
        else:
            ab.info(f"Gradle `{g}:{a}` {v}: aktuell")
    if gfehl:
        ab.hinweis(f"Maven-Abfrage fehlgeschlagen für: {sauber(', '.join(gfehl[:12]), 240)}")
    return ab


# ---------------------------------------------------------------- 3 Android-Zielniveau

def lies_sdk():
    res = {}
    for f in dateien(["android/app/build.gradle"]):
        text = (ROOT / f).read_text(encoding="utf-8", errors="replace")
        for k in ("compileSdk", "targetSdk", "minSdk"):
            m = re.search(rf"(?m)^\s*{k}(?:Version)?\s*=?\s*(\d+)", text)
            if m:
                res[k] = int(m.group(1))
    return res


def pruefe_sdk(soll_pfad=SOLL, heute=None):
    ab = Abschnitt("3. Android-Zielniveau")
    sdk = lies_sdk()
    if not sdk:
        ab.setze("nz")
        ab.info("keine android/app/build.gradle mit compileSdk/targetSdk/minSdk gefunden")
        return ab
    try:
        soll = json.loads(Path(soll_pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        ab.fehler(f"tools/wartung_soll.json nicht lesbar: {sauber(e)}")
        soll = {}
    ab.info("Ist: " + ", ".join(f"{k} {v}" for k, v in sdk.items()))
    pflicht, empf = soll.get("ziel_sdk_pflicht"), soll.get("ziel_sdk_empfohlen")
    ab.info(f"Soll (Stand {sauber(soll.get('stand', '?'), 12)}): Google-Play-Pflicht targetSdk {pflicht}, empfohlen targetSdk {empf}, compileSdk {soll.get('compile_sdk_empfohlen')}; Quelle {sauber(soll.get('quelle', ''), 120)}")
    t, c = sdk.get("targetSdk"), sdk.get("compileSdk")
    if t is not None and pflicht and t < pflicht:
        ab.hinweis(f"targetSdk {t} liegt unter der Google-Play-Vorgabe {pflicht}{(' (Frist ' + sauber(soll.get('frist'), 12) + ')') if soll.get('frist') else ''}. "
                   f"Nur für eine Veröffentlichung im Play Store verbindlich, die Installation der APK über GitHub ist nicht betroffen. Anhebung nur mit Gerätetest")
    elif t is not None and empf and t < empf:
        ab.hinweis(f"targetSdk {t} liegt unter der Empfehlung {empf}")
    if c is not None and t is not None and c < t:
        ab.hinweis(f"compileSdk {c} liegt unter targetSdk {t}")
    if c is not None and soll.get("compile_sdk_empfohlen") and c < soll["compile_sdk_empfohlen"]:
        ab.hinweis(f"compileSdk {c} liegt unter der Empfehlung {soll['compile_sdk_empfohlen']}")
    if sdk.get("minSdk") is not None and soll.get("min_sdk_empfohlen") and sdk["minSdk"] < soll["min_sdk_empfohlen"]:
        ab.hinweis(f"minSdk {sdk['minSdk']} liegt unter der Empfehlung {soll['min_sdk_empfohlen']} (nur Hinweis)")
    try:
        alter = ((heute or datetime.date.today()) - datetime.date.fromisoformat(str(soll.get("stand")))).days
        if alter > 180:
            ab.hinweis(f"Die Soll-Datei ist {alter} Tage alt: Google-Play-Vorgabe prüfen und `tools/wartung_soll.json` pflegen")
    except ValueError:
        ab.hinweis("`stand` in tools/wartung_soll.json fehlt oder ist kein Datum (JJJJ-MM-TT)")
    return ab


# ---------------------------------------------------------------- 4 Fremddienste

def pruefe_dienste(trocken, pfad=DIENSTE, pause=1.0):
    ab = Abschnitt("4. Erreichbarkeit der Fremddienste")
    try:
        cfg = json.loads(Path(pfad).read_text(encoding="utf-8"))
        liste = cfg["dienste"]
    except (OSError, ValueError, KeyError) as e:
        ab.fehler(f"tools/wartung_dienste.json nicht lesbar: {sauber(e)}")
        return ab
    ua, grenze = cfg.get("user_agent", STANDARD_UA), float(cfg.get("zeitgrenze_s", 10))
    ab.info(f"{len(liste)} Dienst(e) in der Liste; leichte Anfragen (HEAD oder kleine GET), Zeitgrenze {grenze:g} s")
    if trocken:
        ab.setze("uebersprungen")
        for d in liste:
            ab.info(f"{sauber(d.get('name', '?'), 60)}: {sauber(d.get('methode', 'GET'), 6)} {sauber(d.get('url', ''), 120)} (nicht angefragt)")
        return ab
    zeilen = ["", "| Dienst | Ergebnis | Zeit |", "|---|---|---|"]
    for i, d in enumerate(liste):
        name, url, methode = sauber(d.get("name", "?"), 60), str(d.get("url", "")), str(d.get("methode", "GET")).upper()
        if methode not in ("GET", "HEAD"):
            methode = "GET"
        ok = d.get("ok") or list(range(200, 400))
        t0 = time.monotonic()
        st, _, fehler = http(url, methode=methode, ua=ua, timeout=grenze, max_bytes=20000)
        ms = int((time.monotonic() - t0) * 1000)
        if st in ok:
            erg = f"OK ({st})"
        elif st in (403, 429):
            erg = f"HINWEIS: Zugriff begrenzt ({st})"
            ab.hinweis(f"{name}: antwortet mit {st} (Zugriff begrenzt, Server aber erreichbar)")
        elif st is not None and st < 500:
            erg = f"HINWEIS: unerwartete Antwort {st}"
            ab.hinweis(f"{name}: unerwartete Antwort {st}{(' – ' + sauber(d['hinweis'], 120)) if d.get('hinweis') else ''}")
        else:
            erg = f"FEHLER: {st if st else fehler}"
            ab.fehler(f"{name}: nicht erreichbar oder gestört ({st if st else fehler})")
        zeilen.append(f"| {name} | {sauber(erg, 80)} | {ms} ms |")
        if i < len(liste) - 1:
            time.sleep(pause)
    ab.zeilen += zeilen
    return ab


# ---------------------------------------------------------------- 5 Testkarte

def pruefe_testkarte(trocken=False):
    ab = Abschnitt("5. Gesundheit der Testkarte")
    karte_pfad = ROOT / "tests" / "testkarte.json"
    if not karte_pfad.exists() or not (ROOT / "tools" / "testauswahl.py").exists():
        ab.setze("nz")
        ab.info("keine Testkarte (tests/testkarte.json) oder tools/testauswahl.py")
        return ab
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import testauswahl as ta
    finally:
        sys.path.pop(0)
    karte = json.loads(karte_pfad.read_text(encoding="utf-8"))
    tests = sorted({str(p.relative_to(ROOT)).replace(os.sep, "/") for g in karte.get("test_glob", ["tests/test_*.py"]) for p in ROOT.glob(g)})
    ab.info(f"{len(tests)} Testdatei(en), {len(karte.get('regeln', []))} Regel(n), Grundsatz-Satz mit {len(karte.get('grundsatz', []))} Eintrag/Einträgen")
    # (a) Ziele der Regeln, die es nicht (mehr) gibt
    tot = []
    for r in karte.get("regeln", []) + [{"muster": "grundsatz", "tests": karte.get("grundsatz", [])}]:
        for p in r.get("tests", []):
            datei = p.split("::", 1)[0]
            if any(c in datei for c in "*?["):
                if not any(fnmatch.fnmatchcase(t, datei) for t in tests):
                    tot.append(f"{datei} (Regel `{sauber(r['muster'], 60)}`, Muster ohne Treffer)")
            elif not (ROOT / datei).exists():
                tot.append(f"{datei} (Regel `{sauber(r['muster'], 60)}`, Datei fehlt)")
    for t in sorted(set(tot))[:20]:
        ab.hinweis(f"Regelziel ohne Testdatei: {sauber(t, 160)}")
    # (b) Quelldateien ohne Zuordnung (lösen sonst jedes Mal den vollen Lauf aus) und (c) Testdateien, die keine Änderung je auslöst
    tmuster = karte.get("test_muster", ["tests/test_*.py"])
    quellen = [f for f in dateien(["*"]) if not any(fnmatch.fnmatchcase(f, m) for m in tmuster + karte.get("kern", []) + karte.get("ignorieren", []))
               and not f.startswith("tests/") and re.search(r"\.(py|js|java|html|css|json|gradle|xml)$", f)]
    cache = {}

    def lies(p):
        if p not in cache:
            cache[p] = (ROOT / p).read_text(encoding="utf-8", errors="replace")
        return cache[p]
    erreicht = {t for p in karte.get("grundsatz", []) for t in ta._expand(p, tests)}
    ohne = []
    for f in quellen:
        r = ta.auswahl([f], karte, tests, lies, letzter_voll=datetime.date.today())
        erreicht |= set(r["tests"])
        if any(g.startswith("keine Zuordnung") for g in r["gruende"]):
            ohne.append(f)
    if ohne:
        ab.hinweis(f"{len(ohne)} Quelldatei(en) ohne Zuordnung (jede Änderung daran löst den vollen Lauf aus): " + ", ".join(f"`{sauber(x, 80)}`" for x in ohne[:12]) + (" …" if len(ohne) > 12 else ""))
    verwaist = [t for t in tests if t not in erreicht]
    if verwaist:
        ab.hinweis(f"{len(verwaist)} Testdatei(en), die keine Änderung an einer Quelldatei auswählt (laufen nur im vollen Lauf): " + ", ".join(f"`{sauber(x, 80)}`" for x in verwaist[:12]) + (" …" if len(verwaist) > 12 else ""))
    if ab.status == "ok":
        ab.info(f"alle {len(quellen)} Quelldateien und alle Testdateien sind zugeordnet")
    return ab


# ---------------------------------------------------------------- Bericht und Issue

def bericht(abschnitte, datum, trocken=False):
    z = [f"# Wartung {datum.strftime('%Y-%m')}", "",
         f"Stand: {datum.isoformat()}" + (" (Trockenlauf: keine Netz- und Werkzeugabfragen)" if trocken else ""),
         "Dieser Bericht wurde automatisch erstellt. Es wurde nichts geändert und nichts veröffentlicht; Hinweise zur Bearbeitung: `docs/WARTUNG.md`.", "",
         "| Prüfung | Ergebnis |", "|---|---|"]
    z += [f"| {a.titel} | {STATI[a.status]} |" for a in abschnitte]
    offen = [a for a in abschnitte if a.status in ("hinweis", "fehler")]
    z += ["", "**Handlungsbedarf:** " + (", ".join(a.titel.split('.')[0] + ' ' + a.titel.split('. ', 1)[1] for a in offen) if offen else "keiner")]
    for a in abschnitte:
        z += ["", f"## {a.titel}", f"Ergebnis: **{STATI[a.status]}**", ""] + (a.zeilen or ["- (keine Angaben)"])
    return "\n".join(z) + "\n"


def _gh(args, text=None):
    return lauf(["gh", *args], timeout=120)


def issue_schreiben(titel, datei, gh=_gh):
    """Legt das Issue an oder aktualisiert das offene des Monats. Gibt (Aktion, Meldung) zurück."""
    gh(["label", "create", "wartung", "--color", "0E8A16", "--description", "Monatliche Wartung", "--force"])
    rc, out, err = gh(["issue", "list", "--state", "open", "--label", "wartung", "--limit", "100", "--json", "number,title"])
    if rc != 0:
        return "fehler", f"gh issue list fehlgeschlagen: {sauber(err or out, 200)}"
    try:
        vorhanden = [i["number"] for i in json.loads(out or "[]") if i.get("title") == titel and isinstance(i.get("number"), int)]
    except (ValueError, TypeError, AttributeError):
        return "fehler", "gh issue list: Antwort nicht lesbar"
    if vorhanden:
        rc, out, err = gh(["issue", "edit", str(vorhanden[0]), "--body-file", str(datei)])
        return ("aktualisiert", f"Issue #{vorhanden[0]} aktualisiert") if rc == 0 else ("fehler", f"gh issue edit fehlgeschlagen: {sauber(err or out, 200)}")
    rc, out, err = gh(["issue", "create", "--title", titel, "--label", "wartung", "--body-file", str(datei)])
    return ("angelegt", f"Issue angelegt: {sauber(out.strip(), 120)}") if rc == 0 else ("fehler", f"gh issue create fehlgeschlagen: {sauber(err or out, 200)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--trocken", action="store_true", help="ohne Netz und ohne Fremdprogramme (nur lokale Prüfungen)")
    ap.add_argument("--ausgabe", help="Bericht in diese Datei schreiben (sonst nur Konsole)")
    ap.add_argument("--issue", action="store_true", help="GitHub-Issue „Wartung JJJJ-MM“ anlegen oder aktualisieren (gh, GH_TOKEN)")
    ap.add_argument("--monat", help="JJJJ-MM für den Issue-Titel (Standard: heute, UTC)")
    a = ap.parse_args(argv)
    heute = datetime.datetime.now(datetime.timezone.utc).date()
    datum = datetime.date.fromisoformat(a.monat + "-01") if a.monat else heute
    abschnitte = [abgesichert("1. Bekannte Sicherheitslücken in Abhängigkeiten", pruefe_sicherheit, a.trocken),
                  abgesichert("2. Veraltete Bibliotheken", pruefe_veraltet, a.trocken),
                  abgesichert("3. Android-Zielniveau", pruefe_sdk),
                  abgesichert("4. Erreichbarkeit der Fremddienste", pruefe_dienste, a.trocken),
                  abgesichert("5. Gesundheit der Testkarte", pruefe_testkarte)]
    text = bericht(abschnitte, datum, a.trocken)
    print(text)
    if a.ausgabe:
        Path(a.ausgabe).write_text(text, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)
    if a.issue:
        titel = f"Wartung {datum.strftime('%Y-%m')}"
        if a.trocken:
            print(f"Trockenlauf: Issue „{titel}“ würde angelegt oder aktualisiert (nicht ausgeführt)")
        else:
            pfad = Path(a.ausgabe or "wartung-bericht.md")
            if not a.ausgabe:
                pfad.write_text(text, encoding="utf-8")
            if len(text) > 60000:
                pfad.write_text(text[:60000] + "\n\n(Bericht gekürzt)\n", encoding="utf-8")
            aktion, meldung = issue_schreiben(titel, pfad)
            print(meldung)
            if os.environ.get("GITHUB_STEP_SUMMARY"):
                with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                    f.write(f"\n{meldung}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
