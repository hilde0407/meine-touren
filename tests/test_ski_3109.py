"""3.109.0 – Tagesfilm: Highlights und Zeitplan (app/static/js/75-ski-rechnung.js: highlights, filmPlan, filmAt, filmSprung) unter Node an künstlichen Skitagen (tests/ski_fixture.py).
Reine Rechnung: nichts hängt an Zeit oder Bildrate; dieselbe Eingabe gibt immer denselben Plan. Mit MT_SKI_GPX=<Pfad> läuft dasselbe auf einem echten Track (liegt nur lokal, nie im Repository)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests import ski_fixture as F

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "75-ski-rechnung.js"
node = pytest.mark.skipif(not shutil.which("node"), reason="Node nicht installiert")

PRE = """
const S = require(%(js)s);
const GPX = %(gpx)s;
const p = S.parseGpx(GPX), a = S.analyze(p.fixes), plan = S.filmPlan(a);
"""


def _run(gpx, code):
    pre = PRE % {"js": json.dumps(str(JS)), "gpx": json.dumps(gpx)}
    r = subprocess.run(["node", "-"], input=pre + code, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _plan(gpx):
    return _run(gpx, "process.stdout.write(JSON.stringify({plan, hl: S.highlights(a), ab: a.abfahrten.map(s => ({nr: s.nr, a: s.a, e: s.e, t0: s.t0, t1: s.t1, v: s.vMaxKmh, km: s.streckeM, g: s.gefMaxPct, h: s.hoechstM, gm: s.gefMittelPct, va: s.vAvgKmh})), li: a.lifte.map(s => ({nr: s.nr, t0: s.t0, t1: s.t1, a: s.a, e: s.e}))}));")


TAGE = {
    "muster": lambda: F.muster_tag(rausch_lage=1.5, rausch_hoehe=1.0).gpx(),
    "lang": lambda: F.langer_tag(zyklen=6).gpx(),
    "grob": lambda: F.gpx(F.grober_tag()[1]),
}
if os.environ.get("MT_SKI_GPX") and os.path.exists(os.environ["MT_SKI_GPX"]):
    TAGE["echt"] = lambda: open(os.environ["MT_SKI_GPX"], encoding="utf-8").read()


@pytest.fixture(scope="module", params=sorted(TAGE))
def tag(request):
    return request.param, _plan(TAGE[request.param]())


@node
def test_plan_ist_deterministisch_und_gleich_nach_zweitem_lauf(tag):
    name, d = tag
    assert _plan(TAGE[name]()) == d


@node
def test_zeitplan_luckenlos_und_in_der_dauer(tag):
    name, d = tag
    p = d["plan"]
    segs = p["segmente"]
    assert segs[0]["art"] == "titel" and segs[-1]["art"] == "ende"
    assert segs[0]["f0"] == 0 and segs[-1]["f1"] == pytest.approx(p["dauerS"])
    for a, b in zip(segs, segs[1:]):
        assert b["f0"] == pytest.approx(a["f1"])                                   # keine Lücke, keine Überlappung
    for s in segs:
        assert s["dauerS"] == pytest.approx(s["f1"] - s["f0"])
        if s["art"] == "highlight":
            assert 5 - 1e-9 <= s["dauerS"] <= 8 + 1e-9, s
            assert s["lapse"] == pytest.approx((s["t1"] - s["t0"]) / 1000 / s["dauerS"])
        if s["art"] == "lift":
            assert s["dauerS"] == 2
    assert p["dauerS"] <= 60 + 1e-9
    n = len(p["highlights"])
    if n >= 4:
        assert p["dauerS"] >= 45, p["dauerS"]                                     # ab vier Highlights 45 bis 60 s
    assert 1 <= n <= 5


@node
def test_highlights_gewinner_und_reihenfolge(tag):
    name, d = tag
    ab = d["ab"]
    hl = d["hl"]
    assert [h["t0"] for h in hl] == sorted(h["t0"] for h in hl)                   # zeitliche Reihenfolge
    assert len({h["nr"] for h in hl}) == len(hl)                                  # jede Abfahrt höchstens einmal
    sieger = {
        "schnellste": max(ab, key=lambda s: (s["v"], -s["nr"])),
        "laengste": max(ab, key=lambda s: (s["km"], -s["nr"])),
        "steilste": max(ab, key=lambda s: (s["g"], -s["nr"])),
        "hoechste": max(ab, key=lambda s: (s["h"], -s["nr"])),
    }
    bymr = {h["nr"]: h for h in hl}
    for art, s in sieger.items():
        # der Gewinner steht im Film (bei mehr als fünf verschiedenen Gewinnern fällt der mit den wenigsten Kennungen weg)
        if len(hl) < 5:
            assert s["nr"] in bymr and art in bymr[s["nr"]]["arten"], (art, s["nr"], hl)
    for h in hl:
        s = ab[h["nr"] - 1]
        assert s["a"] <= h["i0"] < h["i1"] <= s["e"]
        assert h["t1"] > h["t0"]
        if "laengste" in h["arten"]:
            assert h["ganz"] is True
        else:
            assert h["spanS"] <= 240 + 15


@node
def test_lifte_nur_als_kurzer_schwenk_vor_dem_highlight(tag):
    name, d = tag
    segs = d["plan"]["segmente"]
    for k, s in enumerate(segs):
        if s["art"] == "lift":
            n = segs[k + 1]
            assert n["art"] == "highlight" and s["t1"] <= n["t0"] + 1000
            assert s["dauerS"] <= 2


@node
def test_film_at_und_sprung(tag):
    name, d = tag
    r = _run(TAGE[name](), """
const out = {at: [], sp: []};
for (const f of [-5, 0, 0.5, 3.99, 4, 10, plan.dauerS / 2, plan.dauerS - 0.01, plan.dauerS, plan.dauerS + 9]) out.at.push(S.filmAt(plan, f));
let f = 0, guard = 0; const vor = [];
while (guard++ < 30) { const n = S.filmSprung(plan, f, 1); vor.push(n); if (n >= plan.dauerS) break; f = n; }
const zur = []; f = plan.dauerS; guard = 0;
while (guard++ < 30) { const n = S.filmSprung(plan, f, -1); zur.push(n); if (n <= 0) break; f = n; }
out.vor = vor; out.zur = zur; out.mitten = S.filmSprung(plan, plan.segmente.find(s => s.art === 'highlight').f0 + 3, -1); out.anfang = S.filmSprung(plan, plan.segmente.find(s => s.art === 'highlight').f0 + 0.5, -1);
process.stdout.write(JSON.stringify(out));""")
    p = d["plan"]
    at = r["at"]
    assert at[0]["f"] == 0 and at[-1]["f"] == p["dauerS"] and at[-1]["art"] == "ende"
    assert at[1]["art"] == "titel" and at[1]["blende"] == 1
    assert at[3]["art"] == "titel" and at[4]["art"] != "titel"
    for z in at:
        s = p["segmente"][z["seg"]]
        assert s["f0"] - 1e-9 <= z["f"] <= s["f1"] + 1e-9 and 0 <= z["u"] <= 1
        if s["art"] in ("highlight", "lift"):
            assert s["t0"] - 1 <= z["t"] <= s["t1"] + 1
    # vor: Marken in aufsteigender Reihenfolge bis zum Schluss; zurück: absteigend bis 0
    assert r["vor"] == sorted(r["vor"]) and r["vor"][-1] == p["dauerS"] and r["vor"][-2] == p["marken"][-1]["f"]
    assert r["zur"] == sorted(r["zur"], reverse=True) and r["zur"][-1] == 0
    starts = [s["f0"] for s in p["segmente"] if s["art"] == "highlight"]
    assert r["mitten"] == starts[0]                                                # schon 3 s im Gang: von vorn
    assert r["anfang"] < starts[0]                                                 # gerade begonnen: zum vorigen


@node
def test_ein_und_zwei_abfahrten_geben_weniger_highlights():
    d = F.muster_tag()
    r = _plan(d.gpx())
    assert len(r["ab"]) == 3 and len(r["hl"]) == 3                                # drei Abfahrten: alle drei, jede mit ihren Kennungen
    kennungen = sorted(a for h in r["hl"] for a in h["arten"])
    assert {"schnellste", "laengste", "steilste", "hoechste"} <= set(kennungen)
    k = F.Tag(); k.stand(30); k.lift(1500, 300, 3.0); k.stand(20); k.abfahrt(1500, 25, 10.0); k.stand(30)
    r1 = _plan(F.gpx(k.pts))
    assert len(r1["ab"]) == 1 and len(r1["hl"]) == 1 and sorted(r1["hl"][0]["arten"]) == sorted(["schnellste", "laengste", "steilste", "hoechste", "beste"])
    assert [s["art"] for s in r1["plan"]["segmente"]] == ["titel", "lift", "highlight", "ende"]
    assert r1["plan"]["dauerS"] < 25


@node
def test_viele_abfahrten_geben_hoechstens_fuenf_und_auffuellen():
    d = F.langer_tag(zyklen=12)
    r = _plan(d.gpx())
    assert len(r["ab"]) >= 20 and 4 <= len(r["hl"]) <= 5
    assert r["plan"]["dauerS"] <= 60
