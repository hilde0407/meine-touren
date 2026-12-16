"""3.113.0 – Baustein „Letzter Skitag“ (Übersicht): Sichtbarkeit (nur Ski alpin, höchstens 12 Monate alt, sonst unsichtbar), Rechnung der vier Kennzahlen und der Zeitverteilung aus der Ski-Rechnung,
Server (nur Übersicht), Quelltext (kein WebGL, kein Fremdzugriff, Texte in vier Sprachen). Ohne Browser; Datum über helpers_ui.heute()."""
import json
import re
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi import HTTPException

from tests import ski_fixture as F
from tests.helpers_ui import heute

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"
node = pytest.mark.skipif(not shutil.which("node"), reason="Node nicht installiert")

PRE = r"""
const vm = require('vm'), fs = require('fs');
const ctx = {console, window: {SL_WT: {}}, pad2: n => String(n).padStart(2, '0'), sNorm: s => s};
ctx.skiIstSki = t => !!t && String(t.sport || '').split(/[,;|+]/).some(s => s.trim() === 'skialpin');
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(%(rech)s, 'utf8'), ctx);
const src = fs.readFileSync(%(bau)s, 'utf8').replace(/^window\.SL_WT\.skitag = [\s\S]*$/m, '') + '\nglobalThis.X = {sktLetzter, sktZeit, sktZahlen, SKT_ROLLEN};';
vm.runInContext('var SkiRechnung = window.SkiRechnung || globalThis.SkiRechnung;', ctx);
vm.runInContext(src, ctx);
const X = ctx.X; const S = ctx.SkiRechnung || ctx.window.SkiRechnung;
"""


def _node(code, **daten):
    pre = PRE % {"rech": json.dumps(str(JS / "75-ski-rechnung.js")), "bau": json.dumps(str(JS / "79-bausteine-skitag.js"))}
    pre += f"const D = {json.dumps(daten)};\n"
    r = subprocess.run(["node", "-"], input=pre + code, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _t(tid, tage=0, sport="skialpin", monate=None):
    d = heute() - timedelta(days=tage)
    if monate is not None:                                                    # vor n Monaten, gleicher Tag des Monats (Monatsende bleibt gültig)
        m = d.month - monate
        y = d.year + (m - 1) // 12
        m = (m - 1) % 12 + 1
        import calendar
        d = d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1]))
    return {"id": tid, "name": tid, "sport": sport, "date": d.isoformat(), "start_ts": 1000 + tage}


def _ids(tours, now=None):
    now = now or heute().isoformat()
    r = _node("const n = new Date(D.now + 'T12:00:00'); const t = X.sktLetzter(D.tours, n); process.stdout.write(JSON.stringify(t && t.id));", tours=tours, now=now)
    return r


# ---------------------------------------------------------------- Sichtbarkeit
@node
def test_keine_skitour_unsichtbar():
    assert _ids([_t("w1", 3, "hike"), _t("r1", 5, "bike")]) is None
    assert _ids([]) is None


@node
def test_nur_ski_alpin_zaehlt_auch_in_einer_liste():
    assert _ids([_t("w1", 1, "hike"), _t("s1", 10, "skialpin")]) == "s1"
    assert _ids([_t("w1", 1, "hike"), _t("s1", 10, "hike,skialpin")]) == "s1"
    assert _ids([_t("s1", 10, "skitour")]) is None                              # Skitour ist eine andere Sportart


@node
def test_juengste_skitour_gewinnt():
    assert _ids([_t("alt", 100), _t("neu", 5), _t("mittel", 40)]) == "neu"
    assert _ids([_t("a", 5), _t("b", 5)]) in ("a", "b")


@node
def test_zwoelf_monate_grenze():
    assert _ids([_t("elf", monate=11)]) == "elf"
    assert _ids([_t("genau", monate=12)]) == "genau"                            # der Tag vor genau 12 Monaten zählt noch
    assert _ids([_t("dreizehn", monate=13)]) is None
    assert _ids([_t("dreizehn", monate=13), _t("zwoelf", monate=12)]) == "zwoelf"


@node
def test_zukunft_zaehlt_nicht():
    assert _ids([_t("morgen", -2)]) is None


# ---------------------------------------------------------------- Rechnung
@node
def test_kennzahlen_und_zeitverteilung_am_muster_tag():
    d = F.muster_tag(rausch_lage=1.5, rausch_hoehe=1.0)
    r = _node("""
      const p = S.parseGpx(D.gpx); const a = S.analyze(p.fixes); const z = X.sktZahlen(a);
      process.stdout.write(JSON.stringify({z, Z: a.summary.zeit, dauerRoh: (a.fixes[a.endeIdx].t - a.fixes[a.startIdx].t) / 1000}));""", gpx=d.gpx())
    z, Z = r["z"], r["Z"]
    soll = [s for s in d.soll if s["art"] == "abfahrt"]
    assert z["abfahrten"] == 3 and len(soll) == 3
    assert z["abstiegM"] == pytest.approx(sum(s["verlust"] for s in soll), abs=8)
    assert max(s["v"] for s in soll) * 3.6 == pytest.approx(z["vMaxKmh"], abs=2)
    assert z["dauerS"] == pytest.approx(r["dauerRoh"]) and z["dauerS"] > 2000
    zt = z["zeit"]
    assert zt["piste"] == pytest.approx(Z["piste"]) and zt["lift"] == pytest.approx(Z["lift"]) and zt["warten"] == pytest.approx(Z["warten"])
    assert zt["sonst"] == pytest.approx(Z["pause"] + Z["aufstieg"] + Z["sonst"])
    assert zt["gesamt"] == pytest.approx(Z["gesamt"], abs=1)                  # die Zeit geht auf: vier Rollen = Dauer
    assert zt["piste"] > 0 and zt["lift"] > 0 and zt["sonst"] > 0
    assert [x[1] for x in json.loads(json.dumps(_node("process.stdout.write(JSON.stringify(X.SKT_ROLLEN));")))] == ["Auf der Piste", "Im Lift", "Warten am Lift", "Übrige Zeit"]


@node
def test_zeit_ignoriert_ungueltige_werte():
    r = _node("process.stdout.write(JSON.stringify(X.sktZeit({piste: 100, lift: -5, warten: 0})));")
    assert r == {"piste": 100, "lift": 0, "warten": 0, "sonst": 0, "gesamt": 100}


# ---------------------------------------------------------------- Server
def test_server_baustein_nur_auf_der_uebersicht():
    from app import layout
    assert "skitag" in layout.STD_IDS["uebersicht"]
    for k in layout.STD_IDS:
        if k != "uebersicht":
            assert "skitag" not in layout.STD_IDS[k]
    doc = {"v": 1, "widgets": [{"id": "sk1", "type": "skitag", "cfg": {"title": "Mein Skitag"}}], "order": ["sk1"], "cfg": {"skitag": {"title": "Skitag"}}}
    out = layout.clean(doc, "uebersicht")
    assert out["widgets"][0]["type"] == "skitag" and out["widgets"][0]["cfg"] == {"title": "Mein Skitag"}
    for key in ("statistik", "reise", "gebiet", "gebiete", "fotos", "karte", "tour-haupt"):
        with pytest.raises(HTTPException) as e:
            layout.clean({"v": 1, "widgets": [{"id": "sk1", "type": "skitag", "cfg": {}}]}, key)
        assert e.value.status_code == 400
    with pytest.raises(HTTPException):
        layout.clean({"v": 1, "widgets": [{"id": "sk1", "type": "skitag", "cfg": {"n": 3}}]}, "uebersicht")      # keine Einstellung außer dem Titel


# ---------------------------------------------------------------- Quelltext
def test_quelltext_registrierung_und_grenzen():
    reg = (JS / "49-seitenlayout.js").read_text(encoding="utf-8")
    assert 'id: "skitag", w: "halb", title: "Letzter Skitag", page: "uebersicht", build: "skitag"' in reg
    assert '<script src="js/79-bausteine-skitag.js"></script>' in (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
    src = (JS / "79-bausteine-skitag.js").read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    assert 'window.SL_WT.skitag = {' in src and 'cat: "rueck"' in src and 'seiten: ["uebersicht"]' in src and 'hnState(c, "aus")' in src and 'hnState(c, "an")' in src
    for verboten in ("webgl", "WebGL", "GsTerrain3D", "GsView3D", "canvas", "ski-pisten", "osmAnwenden", "/tiles/", "http://", "https://", "<script", "onclick", "style=\""):
        assert verboten not in code, verboten
    assert code.count("fetch(") == 1 and "/ski-gpx" in code                    # nur die eigene Strecke der Tour
    assert "IntersectionObserver" in code and "SKT_CACHE" in code                # rechnet erst bei Sichtbarkeit, Ergebnis im Speicher
    assert "esc(t.name)" in code and "${t.name}" not in code                     # Text aus Daten mit esc()
    assert "/ski`" in code                                                       # Antippen: Ski-Seite der Tour


def test_texte_in_vier_sprachen():
    rows = (JS / "00-i18n-neu.js").read_text(encoding="utf-8").split("window.I18N_NEU = `", 1)[1].rsplit("`", 1)[0].split("\n")
    de = {}
    for r in rows:
        c = [x.strip() for x in r.split(" || ")]
        if len(c) == 4:
            de.setdefault(c[0], c)
    src = (JS / "79-bausteine-skitag.js").read_text(encoding="utf-8")
    nötig = ["Letzter Skitag", "Auf der Piste", "Im Lift", "Warten am Lift", "Übrige Zeit", "Abfahrten", "Abstieg", "Höchste Geschwindigkeit", "Dauer", "Zeitverteilung",
             "Anteile der Zeit am Tag", "Skitag wird geladen …", "Für diesen Skitag liegt keine Auswertung vor.", "Ski-Seite dieses Skitags öffnen",
             "Sobald du einen Skitag aufgezeichnet hast, siehst du hier seine Bilanz.", "Der Baustein ist dann unsichtbar."]
    for n in nötig:
        assert n in src, n
        assert n in de, f"fehlt in der Übersetzungstabelle: {n}"
        assert all(de[n]) and len({*de[n]}) >= 2
    desc = re.search(r'desc: "([^"]+)"', src).group(1)
    assert desc in de and all(de[desc])
