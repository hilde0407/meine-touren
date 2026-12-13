"""3.108.0 – Ski Alpin: Rechnung (app/static/js/75-ski-rechnung.js) unter Node an künstlichen Skitagen (tests/ski_fixture.py) mit bekannten Sollwerten:
Abfahrten, Lifte und Pausen trennen, Strecke, Höhenverlust, Gefälle in Prozent und Grad, Geschwindigkeit, Farbklassen, Tagesbilanz (die Zeit geht auf), GPS-Rauschen, Lücken,
Pausen im Lift, kurze Gegenanstiege, Fahrten (Bus), GPX im Stil von Garmin und Amazfit/Zepp. Echte Skitage mit echten Uhren sind hier nicht geprüft."""
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from tests import ski_fixture as F

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "75-ski-rechnung.js"
node = pytest.mark.skipif(not shutil.which("node"), reason="Node nicht installiert")

_ZUSAMMEN = """
const S = require(%(js)s);
const slim = a => ({
  abs: a.abschnitte.map(s => ({k: s.kind, a: s.a, e: s.e, dauer: s.dauerS, strecke: s.streckeM, dh: s.dHoehe, luecke: s.luecke})),
  ab: a.abfahrten.map(s => ({nr: s.nr, a: s.a, e: s.e, dauer: s.dauerS, strecke: s.streckeM, verlust: s.verlustM, gm: s.gefMittelPct, gmg: s.gefMittelGrad, gx: s.gefMaxPct, gxg: s.gefMaxGrad,
    typ: s.gefTypischPct, stufe: s.stufe, vmax: s.vMaxKmh, vavg: s.vAvgKmh, luecke: s.luecke, bewegt: s.bewegtS, hoechst: s.hStart, tief: s.hEnde, t0: s.t0})),
  li: a.lifte.map(s => ({nr: s.nr, dauer: s.dauerS, gewinn: s.gewinnM, art: s.liftArt, strecke: s.streckeM, vavg: s.vAvgKmh, luecke: s.luecke})),
  sum: Object.assign({}, a.summary, {laengste: a.summary.laengste && a.summary.laengste.nr, schnellste: a.summary.schnellste && a.summary.schnellste.nr, steilste: a.summary.steilste && a.summary.steilste.nr,
    groessteHoehe: a.summary.groessteHoehe && a.summary.groessteHoehe.nr}),
  fahrten: a.fahrten.length,
});
"""


def _node(code, gpx_text=None, **daten):
    pre = _ZUSAMMEN % {"js": json.dumps(str(JS))} + f"const DATA = {json.dumps(daten)}; const GPX = {json.dumps(gpx_text)};"
    r = subprocess.run(["node", "-"], input=pre + code, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def auswerten(gpx_text):
    return _node("const p = S.parseGpx(GPX); const a = S.analyze(p.fixes); process.stdout.write(JSON.stringify(slim(a)));", gpx_text)


def _soll(d, art):
    return [s for s in d.soll if s["art"] == art]


# ---------------------------------------------------------------- der Muster-Tag
@node
def test_muster_tag_ohne_rauschen_trifft_die_sollwerte():
    d = F.muster_tag()
    r = auswerten(d.gpx())
    sa = _soll(d, "abfahrt")
    assert len(r["ab"]) == 3 and len(r["li"]) == 3, (len(r["ab"]), len(r["li"]))
    for ist, soll in zip(r["ab"], sa):
        assert ist["strecke"] == pytest.approx(soll["strecke"], rel=0.01)
        assert ist["verlust"] == pytest.approx(soll["verlust"], abs=2)
        assert ist["gm"] == pytest.approx(soll["gefaelle"], abs=0.5)
        assert ist["gmg"] == pytest.approx(math.degrees(math.atan(soll["gefaelle"] / 100)), abs=0.4)
        assert ist["vmax"] == pytest.approx(soll["v"] * 3.6, abs=0.6)                    # die Uhr schreibt die Geschwindigkeit mit
    # steilstes Stück über 50 m: im Gleichmaß gleich dem Gefälle; Abfahrt 2 hat einen flacheren Gegenanstieg und 30 % sonst
    assert [round(a["gx"]) for a in r["ab"]] == [22, 30, 45]
    # Einstufung nach dem typischen Gefälle: 22 % blau, 27 % rot, 45 % schwarz
    assert [a["stufe"] for a in r["ab"]] == [1, 2, 3]
    # Lifte: Aufstieg und Art
    sl = _soll(d, "lift")
    for ist, soll in zip(r["li"], sl):
        assert ist["gewinn"] == pytest.approx(soll["gewinn"], abs=3)
        assert ist["strecke"] == pytest.approx(soll["strecke"], rel=0.02)
    assert [x["art"] for x in r["li"]] == ["gondel", "schlepp", "seilbahn"]
    # der Halt im Sessellift (100 s) ist keine Pause, der Gegenanstieg zerteilt Abfahrt 2 nicht
    assert r["sum"]["pauseS"] == pytest.approx(60 + 90 + 45 + 600 + 60, abs=40)
    assert r["li"][1]["dauer"] == pytest.approx(1000 / 2.6 + 100, abs=20)        # Fahrt plus Halt, in einem Stück
    s = r["sum"]
    assert s["abfahrtAnzahl"] == 3 and s["liftAnzahl"] == 3
    assert s["abstiegM"] == pytest.approx(sum(x["verlust"] for x in sa), abs=5)
    assert s["liftAufstiegM"] == pytest.approx(sum(x["gewinn"] for x in sl), abs=8)
    assert s["pistenM"] == pytest.approx(sum(x["strecke"] for x in sa), rel=0.01)
    assert s["laengste"] == 1 and s["schnellste"] == 1 and s["steilste"] == 3 and s["groessteHoehe"] == 2
    assert s["vMaxKmh"] == pytest.approx(11 * 3.6, abs=0.6)
    assert s["hoechstM"] == pytest.approx(1942, abs=6) and s["tiefstM"] == pytest.approx(1342, abs=6)
    assert s["mitGeschwindigkeit"] is True and s["luecken"] is False


@node
def test_tagesbilanz_die_zeit_geht_auf():
    for kw in ({}, {"rausch_lage": 1.5, "rausch_hoehe": 1.0}):
        r = auswerten(F.muster_tag(**kw).gpx())
        s = r["sum"]
        teile = s["abfahrtS"] + s["liftS"] + s["pauseS"] + s["zwischenS"] + s["fahrtS"]
        assert teile == pytest.approx(s["dauerS"], abs=0.001), (teile, s["dauerS"])
        assert s["aktivS"] == pytest.approx(s["dauerS"] - s["pauseS"], abs=0.001)
        assert sum(a["dauer"] for a in r["abs"]) == pytest.approx(s["dauerS"], abs=0.001)
        # Abschnitte schließen lückenlos aneinander an
        assert all(r["abs"][i]["e"] == r["abs"][i + 1]["a"] for i in range(len(r["abs"]) - 1))
        assert r["abs"][0]["a"] == 0 and r["abs"][-1]["e"] == s["punkte"] - 1


@node
def test_mit_gps_rauschen_bleibt_alles_erkannt():
    d = F.muster_tag(rausch_lage=1.5, rausch_hoehe=1.0)
    r = auswerten(d.gpx())
    sa = _soll(d, "abfahrt")
    assert len(r["ab"]) == 3 and len(r["li"]) == 3
    for ist, soll in zip(r["ab"], sa):
        assert ist["strecke"] == pytest.approx(soll["strecke"], rel=0.04)
        assert ist["verlust"] == pytest.approx(soll["verlust"], abs=5)
        assert ist["gm"] == pytest.approx(soll["gefaelle"], abs=1.5)
        assert ist["vmax"] == pytest.approx(soll["v"] * 3.6, abs=3)
    assert [a["stufe"] for a in r["ab"]] == [1, 2, 3]
    assert r["sum"]["pistenM"] < 1.05 * sum(x["strecke"] for x in sa)        # das Zittern im Stand und in der Spur bläht die Strecke nicht auf
    assert r["sum"]["pauseS"] == pytest.approx(855, abs=45)
    # Stand: kein Weg
    assert sum(a["strecke"] for a in r["abs"] if a["k"] == "S") == 0


@node
def test_starkes_rauschen_ohne_geschwindigkeit_der_uhr():
    d = F.muster_tag(rausch_lage=3.0, rausch_hoehe=3.0, seed=5)
    r = auswerten(d.gpx(stil="schlicht"))
    assert len(r["ab"]) == 3 and len(r["li"]) == 3, [(a["k"], round(a["dauer"])) for a in r["abs"]]
    assert r["sum"]["mitGeschwindigkeit"] is False
    assert r["sum"]["abstiegM"] == pytest.approx(1165, abs=25)
    assert all(a["vmax"] > 0 for a in r["ab"])


@node
def test_geschwindigkeit_ohne_uhrwert_aus_den_positionen():
    d = F.muster_tag()
    r = auswerten(d.gpx(stil="schlicht"))
    assert r["sum"]["mitGeschwindigkeit"] is False
    for ist, soll in zip(r["ab"], _soll(d, "abfahrt")):
        assert ist["vmax"] == pytest.approx(soll["v"] * 3.6, rel=0.06)           # Sehne über vier Sekunden: leicht unter dem Spitzenwert
        assert ist["vavg"] < ist["vmax"] + 0.01


@node
def test_dichte_der_aufzeichnung_5_sekunden_takt():
    d = F.muster_tag()
    g = F.gpx(d.pts[::5])
    r = auswerten(g)
    assert len(r["ab"]) == 3 and len(r["li"]) == 3, [(a["k"], round(a["dauer"])) for a in r["abs"]]


@node
def test_langer_tag_mit_viel_rauschen_ist_stabil_und_schnell():
    d = F.langer_tag()
    assert len(d.pts) > 19000
    r = _node("""const p = S.parseGpx(GPX); const t0 = Date.now(); const a = S.analyze(p.fixes); const ms = Date.now() - t0;
      process.stdout.write(JSON.stringify({ms, d: slim(a)}));""", d.gpx(stil="schlicht"))
    assert len(r["d"]["ab"]) == 24 and len(r["d"]["li"]) == 24, (len(r["d"]["ab"]), len(r["d"]["li"]))
    assert r["d"]["sum"]["abstiegM"] == pytest.approx(sum(x["verlust"] for x in _soll(d, "abfahrt")), rel=0.02)
    assert r["ms"] < 3000, r["ms"]                                                        # läuft im Browser ohne Wartezeit (Rechner mit knapper CPU: großzügig)


# ---------------------------------------------------------------- einzelne Fälle
@node
def test_nur_abfahrt_ohne_lift():
    d = F.Tag()
    d.stand(40)
    d.abfahrt(1500, 25, 10.0)
    d.stand(40)
    r = auswerten(d.gpx())
    assert len(r["ab"]) == 1 and len(r["li"]) == 0
    assert r["ab"][0]["gm"] == pytest.approx(25, abs=0.5) and r["ab"][0]["gmg"] == pytest.approx(math.degrees(math.atan(0.25)), abs=0.4)
    assert r["sum"]["liftS"] == 0 and r["sum"]["liftAufstiegM"] == 0


@node
def test_synthetische_piste_mit_bekanntem_gefaelle_gibt_genau_diese_prozent():
    for gef in (8, 18, 33, 55):
        d = F.Tag()
        d.stand(30)
        d.abfahrt(1200, gef, 9.0)
        d.stand(30)
        a = auswerten(d.gpx())["ab"]
        assert len(a) == 1
        assert a[0]["gm"] == pytest.approx(gef, abs=0.4) and a[0]["gx"] == pytest.approx(gef, abs=0.6), (gef, a[0])
        assert a[0]["stufe"] == (0 if gef < 15 else 1 if gef < 25 else 2 if gef < 40 else 3)


@node
def test_pause_von_zehn_minuten_und_lange_luecke_im_stand_ist_pause():
    d = F.Tag()
    d.stand(30)
    d.abfahrt(1000, 20, 9.0)
    d.stand(30)
    d.luecke(600)                                           # die Uhr pausiert 10 Minuten (automatische Pause)
    d.stand(30)
    d.abfahrt(1000, 20, 9.0)
    d.stand(30)
    r = auswerten(d.gpx())
    assert len(r["ab"]) == 2 and len(r["li"]) == 0
    assert r["sum"]["pauseS"] >= 600 + 30
    assert r["sum"]["luecken"] is True


@node
def test_luecke_im_lift_bleibt_ein_lift_mit_aufstieg():
    d = F.Tag()
    d.stand(30)
    d.bewege(400, -30, 3.0, anlauf=True)
    d.luecke(180, laenge=540, dalt=162)                      # kein Empfang mitten im Lift
    d.bewege(60, -30, 3.0, auslauf=True)
    d.stand(30)
    d.abfahrt(900, 20, 9.0)
    d.stand(30)
    r = auswerten(d.gpx())
    assert len(r["li"]) == 1 and len(r["ab"]) == 1, [(a["k"], round(a["dauer"])) for a in r["abs"]]
    assert r["li"][0]["gewinn"] == pytest.approx(300, abs=8) and r["li"][0]["luecke"] is True
    assert r["ab"][0]["luecke"] is False


@node
def test_kurzer_halt_und_flaches_stueck_zerteilen_die_abfahrt_nicht_ein_langer_halt_schon():
    def tag(halt):
        d = F.Tag()
        d.stand(30)
        d.bewege(500, 25, 9.0, anlauf=True)
        d.stand(halt)
        d.bewege(100, 0, 1.5)                                # flaches Stück, in Bewegung
        d.bewege(500, 25, 9.0, auslauf=True)
        d.stand(30)
        return auswerten(d.gpx())
    assert len(tag(40)["ab"]) == 1
    assert len(tag(150)["ab"]) == 2


@node
def test_gegenanstieg_innerhalb_der_abfahrt():
    d = F.Tag()
    d.stand(30)
    d.abfahrt(0, 0, 9.0, teile=[(600, 28), (90, -10), (600, 28)])     # 9 m Gegenanstieg
    d.stand(30)
    r = auswerten(d.gpx())
    assert len(r["ab"]) == 1 and len(r["li"]) == 0
    assert r["ab"][0]["verlust"] == pytest.approx(0.28 * 1200 - 9, abs=3)


@node
def test_zu_kurzer_abfall_ist_keine_abfahrt():
    d = F.Tag()
    d.stand(30)
    d.bewege(60, 12, 3.0, anlauf=True, auslauf=True)         # 7 m Höhenverlust
    d.stand(30)
    r = auswerten(d.gpx())
    assert len(r["ab"]) == 0 and len(r["li"]) == 0
    d2 = F.Tag()
    d2.stand(30)
    d2.bewege(2000, 12, 9.0, anlauf=True, auslauf=True)      # 240 m: gilt
    d2.stand(30)
    assert len(auswerten(d2.gpx())["ab"]) == 1


@node
def test_fahrt_im_bus_ist_keine_abfahrt():
    d = F.Tag()
    d.stand(30)
    d.bewege(6000, 4, 14.0, anlauf=True, auslauf=True)       # 14 m/s bei 4 % Gefälle: Straße
    d.stand(30)
    d.abfahrt(900, 22, 10.0)
    d.stand(30)
    r = auswerten(d.gpx())
    assert len(r["ab"]) == 1 and r["fahrten"] >= 1 and r["sum"]["fahrtS"] > 300
    assert r["ab"][0]["gm"] == pytest.approx(22, abs=0.6)


@node
def test_lift_arten_nach_geschwindigkeit():
    arten = []
    for v, gewinn in ((2.4, 200), (5.0, 300), (9.0, 500)):
        d = F.Tag()
        d.stand(30)
        d.lift(1500, gewinn, v)
        d.stand(30)
        d.abfahrt(1200, 22, 10.0)
        arten.append(auswerten(d.gpx())["li"][0]["art"])
    assert arten == ["schlepp", "gondel", "seilbahn"]


@node
def test_aufzeichnung_ohne_abfahrt():
    d = F.Tag()
    d.stand(30)
    d.lift(1500, 300, 3.0)
    d.stand(30)
    r = auswerten(d.gpx())
    assert r["sum"]["abfahrtAnzahl"] == 0 and r["sum"]["liftAnzahl"] == 1


@node
def test_pruefung_gruende():
    d = F.muster_tag()
    r = _node("""const o = [S.pruefe(S.parseGpx(DATA.ok)), S.pruefe(S.parseGpx(DATA.ohneZeit)), S.pruefe(S.parseGpx(DATA.ohneHoehe)), S.pruefe(S.parseGpx('<gpx></gpx>')),
      S.pruefe({fixes: S.parseGpx(DATA.ok).fixes.slice(0, 10), punkte: 10, ohneZeit: 0, ohneHoehe: 0}), S.pruefe(S.parseGpx(DATA.flach))];
      process.stdout.write(JSON.stringify(o));""",
              ok=d.gpx(), ohneZeit=d.gpx(zeit=False), ohneHoehe=d.gpx(hoehe=False), flach=_flach())
    assert r[0] == {"ok": True}
    assert r[1] == {"ok": False, "grund": "keine-zeit"} and r[2] == {"ok": False, "grund": "keine-hoehe"}
    assert r[3] == {"ok": False, "grund": "zu-wenig"} and r[4] == {"ok": False, "grund": "zu-wenig"}
    assert r[5] == {"ok": False, "grund": "kein-ski"}


def _flach():
    d = F.Tag()
    d.bewege(3000, 0.2, 1.4)
    return d.gpx()


# ---------------------------------------------------------------- GPX im Stil der Uhren
@node
def test_gpx_stile_garmin_zepp_schlicht():
    d = F.muster_tag(rausch_lage=1.0, rausch_hoehe=0.5)
    ergebnisse = {}
    for stil in ("garmin", "zepp", "schlicht"):
        g = d.gpx(stil=stil)
        r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
          process.stdout.write(JSON.stringify({n: p.fixes.length, v: p.fixes.filter(f => f.v != null).length, hr: p.fixes.filter(f => f.hr != null).length, hr1: p.fixes[3].hr, v1: p.fixes[100].v, d: slim(a)}));""", g)
        ergebnisse[stil] = r
        assert r["n"] == len(d.pts) and len(r["d"]["ab"]) == 3 and len(r["d"]["li"]) == 3
    assert ergebnisse["garmin"]["v"] == len(d.pts) and ergebnisse["garmin"]["hr"] == len(d.pts) and ergebnisse["garmin"]["hr1"] == 95 + (3 * 7) % 60
    assert ergebnisse["garmin"]["v1"] == pytest.approx(d.pts[100]["v"], abs=0.01)
    assert ergebnisse["zepp"]["v"] == 0 and ergebnisse["zepp"]["hr"] == len(d.pts)
    assert ergebnisse["schlicht"]["v"] == 0 and ergebnisse["schlicht"]["hr"] == 0
    # derselbe Tag, drei Dateiformen: gleiche Abfahrten (Strecke und Gefälle weichen kaum ab)
    for st in ("zepp", "schlicht"):
        for a, b in zip(ergebnisse["garmin"]["d"]["ab"], ergebnisse[st]["d"]["ab"]):
            assert a["strecke"] == pytest.approx(b["strecke"], rel=0.001) and a["gm"] == pytest.approx(b["gm"], abs=0.01)


@node
def test_gpx_lesen_eigenheiten():
    gpx = ("<gpx><trk><trkseg>"
           "<trkpt lat='47' lon='11'><ele>1000</ele><time>2027-01-16T09:00:00Z</time></trkpt>"
           "<trkpt lat='47' lon='11.0001'><time>2027-01-16T09:00:01Z</time></trkpt>"                               # ohne Höhe: die letzte gilt
           "<trkpt lat='47' lon='11.0002'><ele>1001</ele><time>2027-01-16T09:00:01Z</time></trkpt>"                  # gleiche Zeit: fällt weg
           "<trkpt lat='47' lon='11.0003'><ele>1002</ele><time>2027-01-16T09:00:02Z</time><extensions><ns3:TrackPointExtension><ns3:speed>3.5</ns3:speed><ns3:hr>101</ns3:hr></ns3:TrackPointExtension></extensions></trkpt>"
           "<trkpt lat='47' lon='11.0004'><ele>1003</ele></trkpt>"                                                    # ohne Zeit
           "</trkseg></trk></gpx>")
    r = _node("const p = S.parseGpx(GPX); process.stdout.write(JSON.stringify({n: p.fixes.length, alt: p.fixes.map(f => f.alt), oz: p.ohneZeit, oh: p.ohneHoehe, punkte: p.punkte, v: p.fixes.map(f => f.v), hr: p.fixes.map(f => f.hr)}));", gpx)
    assert r["n"] == 3 and r["alt"] == [1000, 1000, 1002] and r["oz"] == 1 and r["oh"] == 1 and r["punkte"] == 5
    assert r["v"][2] == 3.5 and r["hr"][2] == 101 and r["v"][0] is None


@node
def test_gps_sprung_wird_entfernt():
    d = F.muster_tag()
    pts = [dict(p) for p in d.pts]
    pts[900]["lat"] += 0.01                                  # ein Punkt 1,1 km daneben
    r = auswerten(F.gpx(pts))
    ref = auswerten(d.gpx())
    assert len(r["ab"]) == 3 and r["sum"]["punkte"] == ref["sum"]["punkte"] - 1
    assert r["sum"]["gesamtM"] == pytest.approx(ref["sum"]["gesamtM"], rel=0.01)


# ---------------------------------------------------------------- Farben
@node
def test_spur_klassen_gefaelle_tempo_abfahrt():
    d = F.muster_tag()
    r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      const g = S.spur(a, 'gefaelle'), t = S.spur(a, 'tempo'), b = S.spur(a, 'abfahrt');
      const mitte = s => s.a + ((s.e - s.a) >> 2);                                  // ein Viertel in die Abfahrt hinein (Abfahrt 2 hat in der Mitte den Gegenanstieg)
      process.stdout.write(JSON.stringify({g: [g.farben.length, g.cls.length, g.lift, g.zwischen, g.strich, g.breite],
        gm: a.abfahrten.map(s => g.cls[mitte(s)]), tm: a.abfahrten.map(s => t.cls[mitte(s)]), bm: a.abfahrten.map(s => b.cls[mitte(s)]),
        lift: a.lifte.map(s => [g.cls[mitte(s)], t.cls[mitte(s)], b.cls[mitte(s)]]), pause: g.cls[10], b: [b.farben.length, b.lift]}));""", d.gpx())
    assert r["g"][0] == 6 and r["g"][1] == len(d.pts) and r["g"][2] == 4 and r["g"][3] == 5
    assert r["g"][4] == [False, False, False, False, True, False]                 # nur der Lift ist gestrichelt (Zusatzmerkmal neben der Farbe)
    assert r["g"][5][:4] == sorted(r["g"][5][:4]) and len(set(r["g"][5][:4])) == 4  # je steiler, desto breiter
    assert r["gm"] == [1, 2, 3]                                                    # 22 % blau, 30 % rot, 45 % schwarz
    assert r["tm"] == [1, 1, 1]                                                    # 39,6 / 32,4 / 25,2 km/h: alle in Stufe 1 (20 bis 40)
    assert r["bm"] == [0, 1, 2]
    assert all(x == [4, 4, 8] for x in r["lift"]) and r["pause"] == 5 and r["b"] == [10, 8]


# ---------------------------------------------------------------- Stufen
@node
def test_stufen_grenzen():
    r = _node("process.stdout.write(JSON.stringify([[0, 14.9, 15, 24.9, 25, 39.9, 40, 80].map(S.stufeGef), [0, 19.9, 20, 39.9, 40, 59.9, 60, 120].map(S.stufeTempo)]));")
    assert r[0] == [0, 0, 1, 1, 2, 2, 3, 3] and r[1] == [0, 0, 1, 1, 2, 2, 3, 3]


# ---------------------------------------------------------------- Figur (js/76-ski-figur.js)
FIG = ROOT / "app" / "static" / "js" / "76-ski-figur.js"


@node
def test_skifigur_rote_jacke_groesse_und_neigung():
    code = f"""
    const F = require({json.dumps(str(FIG))}).SkiFigur || globalThis.SkiFigur;
    const hoch = (b) => {{ const P = F.parts(null, b, 1); return P; }};
    const P0 = F.parts(null, 0, 1), PR = F.parts(null, 0.5, 1), PL = F.parts(null, -0.5, 1);
    const alle = (P) => P.prims.flatMap(p => p.pts || [p.a, p.b, p.p].filter(Boolean));
    const maxZ = (P) => Math.max(...alle(P).map(q => q[2]));
    const cols = new Set(P0.prims.map(p => p.col));
    const ctxLog = []; const ctx = new Proxy({{}}, {{ get: (t, k) => k in t ? t[k] : (...a) => {{ ctxLog.push(k); }}, set: (t, k, v) => {{ t[k] = v; if (k === 'fillStyle') ctxLog.push('fill:' + v); return true; }} }});
    F.draw(ctx, (p) => [200 + p[0] * 50, 300 - p[2] * 50, 1], null, 0.4, 1);
    const xs = (P) => alle(P).map(q => q[0]);
    process.stdout.write(JSON.stringify({{ h0: maxZ(P0), cols: [...cols], rot: ctxLog.some(s => String(s).includes('d62828') || /rgb\\(214/.test(String(s))), mid: (Math.max(...xs(PR)) + Math.min(...xs(PR))) / 2, midL: (Math.max(...xs(PL)) + Math.min(...xs(PL))) / 2, mid0: (Math.max(...xs(P0)) + Math.min(...xs(P0))) / 2,
      hook: F.hook.groesse, jacke: F.look(null).jacke, schlecht: F.look({{jacke: 'rot;x'}}).jacke }}));
    """
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert 1.5 <= d["h0"] <= 1.9 and d["hook"] == 1.8
    assert "#d62828" in d["cols"] and d["rot"]
    assert d["jacke"] == "#d62828" and d["schlecht"] == "#d62828"       # ungültige Farbe wird ersetzt
    assert d["mid"] != d["mid0"] and abs(d["mid"] + d["midL"] - 2 * d["mid0"]) < 1e-6      # spiegelsymmetrische Neigung
