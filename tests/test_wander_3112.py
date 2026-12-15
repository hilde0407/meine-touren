"""3.112.0 – Tagesübersicht für Wandern, Rad und andere Touren: Rechnung (app/static/js/80-wander-rechnung.js, in Node, ohne DOM) an konstruierten Touren (tests/wander_fixture.py):
Wanderung mit zwei Pausen, Radtour, Mehrtagestour, Rundweg ohne Pause (Gipfelschnitt), Hin und zurück (Wendepunkt). Mit MT_WANDER_GPX=<Datei> zusätzlich ein echter Track (nur lokal)."""
import json
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from tests import wander_fixture as F

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app/static/js/80-wander-rechnung.js"

KOPF = f"""globalThis.window=undefined;const W=require({str(JS)!r});const fs=require('fs');
const lad=(f,mv)=>{{const p=W.parseGpx(fs.readFileSync(f,'utf8'));return {{p,pr:W.pruefe(p)}}}};
"""


def node(code, *gpx):
    with tempfile.TemporaryDirectory() as d:
        pf = []
        for i, t in enumerate(gpx):
            f = Path(d) / f"t{i}.gpx"
            f.write_text(t, encoding="utf-8")
            pf.append(str(f))
        r = subprocess.run(["node", "-e", KOPF + f"const F={json.dumps(pf)};" + code], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


RES = """const o=F.map(f=>{const {p,pr}=lad(f);if(!pr.ok)return {pr};const a=W.analyze(p.fixes);
 return {pr,art:a.art,s:a.summary,tage:a.tage.length,et:a.etappen.map(e=>({nr:e.nr,tag:e.tag,an:e.anfang,en:e.ende,min:Math.round(e.dauerS/60),km:e.streckeM/1000,auf:e.aufM,ab:e.abM})),
 pausen:a.pausen.map(x=>Math.round(x.dauerS/60)),gipfel:a.gipfel.length,n:a.n,len:{t:a.t.length,alt:a.alt.length,cum:a.cum.length,v:a.vKmh.length,st:a.steig.length}}});
console.log(JSON.stringify(o))"""


@pytest.fixture(scope="module")
def erg():
    t = F.alle()
    r = node(RES, t["wanderung"].gpx(), t["rad"].gpx(mit_v=True), t["mehrtag"].gpx(), t["rund"].gpx(), t["hinzurueck"].gpx())
    return dict(zip(["wanderung", "rad", "mehrtag", "rund", "hinzurueck"], r))


def test_wanderung_drei_etappen_zwei_pausen(erg):
    r = erg["wanderung"]
    assert r["pr"]["ok"] and r["art"] == "fuss" and r["tage"] == 1
    assert len(r["et"]) == 3 and len(r["pausen"]) == 2
    assert sorted(r["pausen"]) == [20, 35] or all(abs(a - b) <= 2 for a, b in zip(r["pausen"], [20, 35]))
    assert abs(r["s"]["aufM"] - 1110) < 120, r["s"]["aufM"]           # 3 m Totband und Glättung: im Rahmen
    assert r["s"]["hoechstM"] > 1990 and r["s"]["hoechstM"] < 2030
    assert r["s"]["pauseS"] / 60 > 50 and r["s"]["bewegS"] < r["s"]["dauerS"]
    assert [e["en"] for e in r["et"]][:2] == ["pause", "pause"] and r["et"][0]["an"] == "start" and r["et"][-1]["en"] == "ziel"
    assert 14 < r["s"]["streckeM"] / 1000 < 16.5


def test_radtour_art_und_werte(erg):
    r = erg["rad"]
    assert r["art"] == "rad" and len(r["et"]) == 3 and len(r["pausen"]) == 2
    assert abs(r["s"]["streckeM"] / 1000 - 62) < 2.5
    assert abs(r["s"]["aufM"] - 830) < 90
    assert 35 < r["s"]["vMaxKmh"] < 60 and r["s"]["mitGeschwindigkeit"]


def test_mehrtagestour_je_tag(erg):
    r = erg["mehrtag"]
    assert r["tage"] == 3 and r["s"]["tage"] == 3
    assert {e["tag"] for e in r["et"]} == {1, 2, 3}
    assert any(e["en"] == "gipfel" or e["an"] == "gipfel" for e in r["et"])              # Passübergang schneidet an Tag 2
    assert r["s"]["aufM"] > 1500
    assert r["s"]["dauerS"] / 3600 < 24                                                  # Nächte zählen nicht zur Dauer


def test_gipfel_schneidet_ohne_pause(erg):
    r = erg["rund"]
    assert len(r["et"]) == 2 and r["gipfel"] >= 1 and len(r["pausen"]) == 0
    assert "gipfel" in (r["et"][0]["en"], r["et"][1]["an"])
    assert r["et"][0]["auf"] > 500 and r["et"][1]["ab"] > 500


def test_wendepunkt_schneidet(erg):
    r = erg["hinzurueck"]
    assert len(r["et"]) == 2 and len(r["pausen"]) == 0                                  # 8 min Eis ist nur eine Rast
    assert "wende" in (r["et"][0]["en"], r["et"][1]["an"])


def test_felder_gleich_lang_und_summen_stimmen(erg):
    for k, r in erg.items():
        assert r["len"]["t"] == r["len"]["alt"] == r["len"]["cum"] == r["len"]["v"] == r["len"]["st"] == r["n"], k
        assert abs(sum(e["km"] for e in r["et"]) - r["s"]["streckeM"] / 1000) < r["s"]["streckeM"] / 1000 * 0.3, k      # Etappen decken die Bewegung, Pausen zählen nicht doppelt
        assert r["s"]["etappenAnzahl"] == len(r["et"]) and r["s"]["pausenAnzahl"] == len(r["pausen"]), k


def test_pruefe_gruende():
    t = F.wanderung()
    g = t.gpx()
    ohne_zeit = "\n".join(l for l in g.split("\n"))
    import re
    r = node("const o=F.map(f=>{const p=W.parseGpx(fs.readFileSync(f,'utf8'));return W.pruefe(p)});console.log(JSON.stringify(o))",
             re.sub(r"<time>[^<]*</time>", "", ohne_zeit), re.sub(r"<ele>[^<]*</ele>", "", g), g.split("<trkpt")[0] + "".join("<trkpt" + x for x in g.split("<trkpt")[1:30]) + "</trkseg></trk></gpx>")
    assert [x["ok"] for x in r] == [False, False, False]
    assert r[0]["grund"] == "keine-zeit" and r[1]["grund"] == "keine-hoehe" and r[2]["grund"] in ("zu-wenig", "zu-kurz")


def test_spur_modi_und_klassenglaettung():
    t = F.wanderung()
    code = """const p=W.parseGpx(fs.readFileSync(F[0],'utf8'));const a=W.analyze(p.fixes);
    const out={};for(const m of W.MODI.map(x=>x.id||x)){const s=W.spur(a,m);const k=s.klasse||s.cls||s.k;out[m]={n:(k||[]).length,laeufe:0,min:1e9,keys:Object.keys(s)};}
    console.log(JSON.stringify(out))"""
    r = node(code, t.gpx())
    assert set(r) == {"tempo", "steigung", "hoehe", "zeit"}
    for m, v in r.items():
        assert v["n"] > 100, (m, v["keys"])


def test_klassen_laufen_nicht_zu_kurz():
    """Kein Farbabschnitt kürzer als 80 m und 30 s (außer am Rand), damit keine Perlen entstehen."""
    t = F.wanderung()
    code = """const p=W.parseGpx(fs.readFileSync(F[0],'utf8'));const a=W.analyze(p.fixes);const res={};
    for(const m of ['tempo','steigung','hoehe','zeit']){const s=W.spur(a,m);const k=s.klasse||s.cls||s.k;let kurz=0,n=0,i=0;
      while(i<k.length){let j=i;while(j+1<k.length&&k[j+1]===k[i])j++;n++;const m1=a.cum[j]-a.cum[i],s1=a.t[j]-a.t[i];
        if(i>0&&j<k.length-1&&k[i]!==5&&m1<75&&s1<28)kurz++;i=j+1}
      res[m]={n,kurz}}
    console.log(JSON.stringify(res))"""
    r = node(code, t.gpx())
    for m, v in r.items():
        assert v["kurz"] == 0 and v["n"] < 40, (m, v)


def test_keine_dom_zugriffe_in_der_rechnung():
    s = JS.read_text(encoding="utf-8")
    for w in ("document.", "window.document", "localStorage", "fetch(", "navigator."):
        assert w not in s, w


@pytest.mark.skipif(not os.environ.get("MT_WANDER_GPX"), reason="MT_WANDER_GPX nicht gesetzt")
def test_echter_track():
    t = Path(os.environ["MT_WANDER_GPX"]).read_text(encoding="utf-8")
    r = node(RES, t)[0]
    assert r["pr"]["ok"] and r["s"]["streckeM"] > 1000 and len(r["et"]) >= 1
