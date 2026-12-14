"""3.110.0 – Ski Alpin, Tagesübersicht: Rechnung (app/static/js/75-ski-rechnung.js) unter Node.
Gefälle nur über geglättete Fenster (mindestens 100 m), unmögliche Ausreißer (über 80 %) fallen weg; Liftnummern (gleiche Lifte, gleiche Nummer); Färbung nach Tempo, Gefälle, Tageszeit;
Tagesfilm und Einzelfahrt sind entfernt. Mit MT_SKI_GPX=<Datei> wird zusätzlich ein echter Skitag geprüft (die Datei gehört nie ins Repository)."""
import json
import os
import re
from pathlib import Path

import pytest

from tests import ski_fixture as F
from tests.test_ski_3108 import JS, ROOT, _node, node

JSDIR = ROOT / "app" / "static" / "js"


@node
def test_gefaelle_fenster_und_grenzen_stehen_fest():
    r = _node("process.stdout.write(JSON.stringify([S.C.STEIL_M, S.C.GEF_FENSTER_M, S.C.GEF_MAX, S.C.LIFT_GLEICH_M, S.C.TEMPO_STUFEN]));")
    assert r == [100, 100, 80, 150, [20, 35, 50]]


@node
def test_steilstes_gefaelle_ohne_ausreisser_und_ohne_kurzes_fenster():
    # Piste mit bekanntem Gefälle (30 %) und einem einzelnen Höhenfehler von 40 m auf 5 m Strecke: daraus darf kein Spitzenwert werden
    d = F.muster_tag(rausch_lage=0.0, rausch_hoehe=0.0)
    r0 = _node("const p = S.parseGpx(GPX); const a = S.analyze(p.fixes); process.stdout.write(JSON.stringify(a.abfahrten.map(s => s.gefMaxPct)));", d.gpx())
    assert all(x < 60 for x in r0)
    # Höhensprung einbauen
    ab = _node("const p = S.parseGpx(GPX); const a = S.analyze(p.fixes); process.stdout.write(JSON.stringify(a.abfahrten.map(s => [s.a, s.e])));", d.gpx())
    k = (ab[0][0] + ab[0][1]) // 2
    pts = [dict(p) for p in d.pts]
    for j in (k, k + 1):
        pts[j]["alt"] = pts[j]["alt"] - 40
    r1 = _node("const p = S.parseGpx(GPX); const a = S.analyze(p.fixes); process.stdout.write(JSON.stringify([a.abfahrten.map(s => s.gefMaxPct)]));", F.gpx(pts))
    assert max(r1[0]) < 70, r1


@node
def test_lifte_gleicher_ort_gleiche_nummer():
    d = F.muster_tag()
    r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      process.stdout.write(JSON.stringify({g: a.liftGruppen.map(g => [g.nr, g.fahrten]), l: a.lifte.map(s => s.liftNr)}));""", d.gpx())
    assert len(r["l"]) == 3 and all(isinstance(x, int) and x >= 1 for x in r["l"])
    assert [g[0] for g in r["g"]] == list(range(1, len(r["g"]) + 1))
    assert sum(g[1] for g in r["g"]) == 3


@node
def test_grober_tag_gleiche_lifte_werden_zusammengefasst():
    d, g = F.grober_tag()
    r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      process.stdout.write(JSON.stringify({n: a.lifte.length, gr: a.liftGruppen.length}));""", F.gpx(g))
    assert r["n"] >= 15 and r["gr"] <= 6              # die Lifte laufen auf drei Linien: mehr Fahrten als Nummern


@node
def test_modi_und_farben():
    d = F.muster_tag()
    r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      const z = S.spur(a, 'zeit'), t = S.spur(a, 'tempo'), g = S.spur(a, 'gefaelle');
      const ab = a.abfahrten.map(s => z.cls[s.a + 2]);
      process.stdout.write(JSON.stringify({modi: S.MODI.map(m => Array.isArray(m) ? m[0] : (m.id || m)), z: [z.farben.length, ab], t: t.farben.length, g: g.farben.length,
        film: ['FILM', 'filmPlan', 'filmAt', 'filmSprung', 'HL_ARTEN', 'highlights', 'FARBEN_AB'].filter(k => k in S)}));""", d.gpx())
    assert r["modi"] == ["tempo", "gefaelle", "zeit"] and r["film"] == []
    assert r["z"][0] == 7 and r["z"][1] == sorted(r["z"][1])
    assert r["t"] >= 4 and r["g"] >= 4


@node
def test_echter_skitag_steilstes_gefaelle_glaubhaft():
    pfad = os.environ.get("MT_SKI_GPX")
    if not pfad or not Path(pfad).exists():
        pytest.skip("MT_SKI_GPX nicht gesetzt")
    r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      process.stdout.write(JSON.stringify({n: a.abfahrten.length, steil: a.summary.steilste.gefMaxPct, je: a.abfahrten.map(s => s.gefMaxPct), l: a.liftGruppen.length}));""", Path(pfad).read_text(encoding="utf-8"))
    assert r["n"] >= 5 and r["steil"] < 70 and max(r["je"]) < 70, r


def test_tagesfilm_und_einzelfahrt_sind_ganz_entfernt():
    alt = re.compile(r"filmPlan|filmAt|filmSprung|setFilm|getFilm|setKinoUhr|SkiFigur|getFigur|skitab|skitag-film|simKamera|getSeilProbe|Kamera3D\.boden\.(chase|cine|pilot|folgen)|Einzelne Abfahrt|Tagesfilm")
    treffer = []
    for f in list(JSDIR.glob("*.js")) + [ROOT / "app" / "static" / "style.css", ROOT / "app" / "static" / "index.html"]:
        for z, zeile in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if alt.search(zeile):
                treffer.append(f"{f.name}:{z}")
    assert treffer == []
    assert not (JSDIR / "76-ski-figur.js").exists()
    assert "76-ski-figur" not in (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
