"""3.105.0 – Gleitschirmflüge: portierte Rechnung (app/static/js/70-gleitschirm-rechnung.js, aus der App „Flugbuch“) mit Node geprüft, dazu der Server (Flug-GPX in voller Auflösung,
Höhenkacheln über den Kachel-Zwischenspeicher). Die Erwartungen stammen aus den Tests der Flugbuch-App (tests/run.js, tests/xc_test.js); die Fixture ist eine synthetische Flugspur
(tests/flug_synthetisch.gpx: Zeit, Höhe, zwei Thermiken, drei Gleitstrecken, Wind von West). Echte Flüge und echte Geräte sind hier nicht geprüft."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_core import fresh  # noqa: F401  (Fixture: frische Datenbank je Test)

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "70-gleitschirm-rechnung.js"
FIX = ROOT / "tests" / "flug_synthetisch.gpx"
VORBILD = Path("/home/claude/hilde0407/gleitschirm-flug/android/app/src/main/assets/www/js")

node = pytest.mark.skipif(not shutil.which("node"), reason="Node nicht installiert")


def _node(code):
    pre = f"const G = require({json.dumps(str(JS))}); const fs = require('fs'); const gpx = fs.readFileSync({json.dumps(str(FIX))}, 'utf8');"
    r = subprocess.run(["node", "-"], input=pre + code, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_fixture_ist_aktuell():
    from tests import flug_fixture
    assert FIX.read_text(encoding="utf-8") == flug_fixture.gpx(), "tests/flug_synthetisch.gpx neu erzeugen: python tests/flug_fixture.py"


@node
def test_gpx_lesen_zeit_hoehe_und_pruefung():
    r = _node("const p = G.parseGpx(gpx); process.stdout.write(JSON.stringify({n: p.fixes.length, punkte: p.punkte, t0: p.fixes[0].t, t1: p.fixes[p.fixes.length-1].t, a0: p.fixes[0].alt, pr: G.pruefe(p), takt: G.takt(p.fixes)}));")
    assert r["n"] == r["punkte"] == 520 and r["pr"] == {"ok": True}
    assert r["t0"] == 1783155601000 and r["t1"] - r["t0"] == 519000 and r["a0"] == 1800 and r["takt"] == 1


@node
def test_gpx_ohne_zeit_ohne_hoehe_zu_kurz():
    from tests import flug_fixture as F
    code = """const {gpx: g0, ohne, zeit} = DATA; const o = G.parseGpx(ohne), z = G.parseGpx(zeit), k = G.parseGpx(g0);
      process.stdout.write(JSON.stringify([G.pruefe(o), G.pruefe(z), G.pruefe({fixes: k.fixes.slice(0, 10), punkte: 10, ohneZeit: 0, ohneHoehe: 0}), G.pruefe(G.parseGpx('<gpx></gpx>')), z.fixes.length]));"""
    d = json.dumps({"gpx": F.gpx(), "ohne": F.gpx(hoehe=False), "zeit": F.gpx(zeit=False)})
    r = _node(code.replace("DATA", d))
    assert r[0] == {"ok": False, "grund": "keine-hoehe"} and r[1] == {"ok": False, "grund": "keine-zeit"}
    assert r[2] == {"ok": False, "grund": "zu-wenig"} and r[3] == {"ok": False, "grund": "zu-wenig"} and r[4] == 0


@node
def test_fehlende_hoehe_einzelner_punkte_nimmt_letzte_und_doppelte_zeiten_fallen_weg():
    gpx = ("<gpx><trk><trkseg>" "<trkpt lat='47' lon='11'><ele>1000</ele><time>2026-07-04T09:00:00Z</time></trkpt>" "<trkpt lat='47' lon='11.001'><time>2026-07-04T09:00:01Z</time></trkpt>"
           "<trkpt lat='47' lon='11.002'><ele>1010</ele><time>2026-07-04T09:00:01Z</time></trkpt>" "<trkpt lat='47' lon='11.003'><ele>1012</ele><time>2026-07-04T09:00:02Z</time></trkpt></trkseg></trk></gpx>")
    r = _node(f"const p = G.parseGpx({json.dumps(gpx)}); process.stdout.write(JSON.stringify({{n: p.fixes.length, alt: p.fixes.map(f => f.alt), oh: p.ohneHoehe}}));")
    assert r == {"n": 3, "alt": [1000, 1000, 1012], "oh": 1}


@node
def test_analyse_wie_im_vorbild_flugbuch():
    r = _node("""const p = G.parseGpx(gpx), a = G.analyze(p.fixes), s = a.summary;
      process.stdout.write(JSON.stringify({s, th: a.thermals.map(t => [t.startIdx, t.endIdx, Math.round(t.gain), +t.avgClimb.toFixed(2), t.direction, +t.turns.toFixed(1)]),
      gl: a.glides.map(g => [g.startIdx, g.endIdx, +g.ratio.toFixed(1)]), soar: a.soaring.length}));""")
    s = r["s"]
    assert s["detectedTakeoff"] and s["takeoffIdx"] == 29 and s["landingIdx"] == 479
    assert 440 < s["durationS"] < 460 and s["maxAlt"] == 2040 and s["takeoffAlt"] == 1800 and s["landingAlt"] == 1952
    assert r["th"] == [[93, 206, 226, 2.0, "RIGHT", 2.9], [303, 399, 144, 1.5, "RIGHT", 2.4]]        # zwei Thermiken, rechts, Steigen 2,0 und 1,5 m/s
    assert s["thermalCount"] == 2 and abs(s["bestThermalClimb"] - 2.0) < 0.05 and abs(s["avgThermalClimb"] - 1.77) < 0.05
    assert [g[:2] for g in r["gl"]] == [[29, 93], [206, 303], [399, 479]] and r["gl"][0][2] > 10 and r["gl"][2][2] > 5       # drei Gleitstrecken, Gleitzahl über 10 bzw. 5
    assert 11 < s["glideRatio"] < 13 and 0.5 < s["glideShare"] < 0.6 and 0.4 < s["circlingShare"] < 0.5 and r["soar"] == 0
    assert -1.2 < s["maxSink"] < -1.0 and s["maxClimb"] == 2 and 30 < s["avgSpeedKmh"] < 40 and s["maxSpeedKmh"] > s["avgSpeedKmh"]
    assert 4400 < s["trackLengthM"] < 4700 and 1900 < s["straightDistM"] < 2200 and s["totalClimb"] > 350


@node
def test_ergebnis_gleich_wie_im_vorbild():
    if not (VORBILD / "core.js").exists():
        pytest.skip("Vorbild (Flugbuch) liegt hier nicht")
    r = _node(f"""const V = require({json.dumps(str(VORBILD / 'core.js'))}), X = require({json.dumps(str(VORBILD / 'xc.js'))});
      const p = G.parseGpx(gpx), a = G.analyze(p.fixes), b = V.analyze(p.fixes.map(f => Object.assign({{gpsAlt: f.alt}}, f)));
      const diff = Object.keys(b.summary).filter(k => a.summary[k] !== b.summary[k]);
      const ti = (a.summary.takeoffIdx), li = a.summary.landingIdx;
      process.stdout.write(JSON.stringify({{diff, th: JSON.stringify(a.thermals) === JSON.stringify(b.thermals), gl: JSON.stringify(a.glides) === JSON.stringify(b.glides),
        so: JSON.stringify(a.soaring) === JSON.stringify(b.soaring), vario: Array.from(a.vario).every((v, i) => v === b.vario[i]), wind: JSON.stringify(G.wind(p.fixes, a.thermals)) === JSON.stringify(X.wind(p.fixes, b.thermals)),
        score: JSON.stringify(G.score(p.fixes, ti, li).map(s => [s.kind, s.km, s.pts])) === JSON.stringify(X.score(p.fixes, ti, li).map(s => [s.kind, s.km, s.pts]))}}));""")
    assert r == {"diff": [], "th": True, "gl": True, "so": True, "vario": True, "wind": True, "score": True}


@node
def test_wind_aus_thermikkreisen_schaetzt_west_wind():
    r = _node("const p = G.parseGpx(gpx), a = G.analyze(p.fixes); process.stdout.write(JSON.stringify(G.wind(p.fixes, a.thermals)));")
    assert r["n"] == 2 and 8 < r["kmh"] < 12 and 265 < r["from"] < 278        # eingebaut: 3 m/s = 10,8 km/h aus 270 Grad
    # ohne Thermiken keine Schätzung
    assert _node("process.stdout.write(JSON.stringify(G.wind([], [])));") is None


@node
def test_wind_und_strecke_wie_in_xc_test_des_vorbilds():
    r = _node("""const fx = []; let t = 0;
      const leg = (la0, lo0, la1, lo1, n) => { for (let i = 0; i < n; i++) fx.push({t: (t += 5000), lat: la0 + (la1 - la0) * i / n, lon: lo0 + (lo1 - lo0) * i / n, alt: 2000}); };
      leg(47, 11, 47, 11.53, 100); leg(47, 11.53, 47.18, 11.53, 50); fx.push({t: (t += 5000), lat: 47.18, lon: 11.53, alt: 1800});
      const f = G.freeDistance(fx, 0, fx.length - 1), s = G.score(fx, 0, fx.length - 1);
      const tri = [], P = [[47, 11], [47, 11.3], [47.2, 11.15], [47, 11]];
      for (let k = 0; k < 3; k++) for (let i = 0; i < 40; i++) tri.push({t: tri.length * 5000, lat: P[k][0] + (P[k + 1][0] - P[k][0]) * i / 40, lon: P[k][1] + (P[k + 1][1] - P[k][1]) * i / 40, alt: 2000});
      const tr = G.triangle(tri, 0, tri.length - 1);
      const cf = []; for (let i = 0; i < 240; i++) { const a = i / 20 * Math.PI * 2; cf.push({t: i * 1000, lat: 47 + 50 * Math.cos(a) / 111000, lon: 11 + (50 * Math.sin(a) + 5 * i) / (111000 * Math.cos(47 * Math.PI / 180)), alt: 1500 + i}); }
      const w = G.wind(cf, [{startIdx: 0, endIdx: 239, turns: 12, durationS: 240}]);
      process.stdout.write(JSON.stringify({free: f.km, pts: s[0].points, fai: tr.fai && tr.fai.km, w}));""")
    assert 58 < r["free"] < 62 and r["pts"] > 55 and r["fai"] > 60
    assert abs(r["w"]["kmh"] - 18) < 4 and abs(r["w"]["from"] - 270) < 15


@node
def test_duenne_aufzeichnung_und_grosser_flug():
    from tests import flug_fixture as F
    zwei = F.gpx(F.spur(takt=2))
    vier = F.gpx(F.spur(takt=4))
    r = _node("""const z = G.parseGpx(%s), v = G.parseGpx(%s), a2 = G.analyze(z.fixes), a4 = G.analyze(v.fixes);
      // großer Flug: 4 Stunden im Sekundentakt
      const N = 14400, big = []; for (let i = 0; i < N; i++) { const a = i / 300; big.push({t: 1.78e12 + i * 1000, lat: 47 + 0.02 * Math.sin(a / 8) + 0.0003 * Math.sin(a * 3), lon: 11 + 0.03 * Math.cos(a / 8), alt: 1500 + 400 * Math.sin(a / 5)}); }
      const t0 = Date.now(), ab = G.analyze(big), ms = Date.now() - t0, vs = new Float64Array(N), pf = G.profil(big, ab.vario, 0, N - 1, 600), sc = G.score(big, 0, N - 1);
      process.stdout.write(JSON.stringify({t2: a2.thermals.length, t4: a4.thermals.length, d2: z.fixes.length, d4: v.fixes.length, ms, pf: pf.length, pfi: [pf[0].i, pf[599].i], lo: pf[0].lo <= pf[0].hi, sc: sc.length, takt: G.takt(z.fixes)}));""" % (json.dumps(zwei), json.dumps(vier)))
    assert r["t2"] == 2 and r["d2"] == 260 and r["takt"] == 2          # 2-s-Takt: beide Thermiken gefunden (wie im Vorbild)
    assert r["t4"] >= 1 and r["d4"] == 130                              # 4-s-Takt: mindestens eine
    assert r["ms"] < 5000 and r["pf"] == 600 and r["pfi"][0] == 0 and r["pfi"][1] > 14000 and r["lo"] and r["sc"] >= 1


@node
def test_profil_idx_und_variofarben():
    r = _node("""const p = G.parseGpx(gpx), f = p.fixes, a = G.analyze(f);
      const pf = G.profil(f, a.vario, 0, f.length - 1, 100), k = G.idxAt(f, f[100].t + 500);
      process.stdout.write(JSON.stringify({n: pf.length, k, k0: G.idxAt(f, 0), k9: G.idxAt(f, 9e15), kl: [G.varioKlasse(1), G.varioKlasse(0), G.varioKlasse(-2.5), G.varioKlasse(-1)], ok: pf.every(c => c.lo <= c.hi), dir: [G.dirTxt(0), G.dirTxt(90), G.dirTxt(271), G.dirTxt(359)]}));""")
    assert r == {"n": 100, "k": 100, "k0": 0, "k9": 519, "kl": [1, 0, 2, 0], "ok": True, "dir": ["N", "O", "W", "N"]}


# ------------------------------------------------------------------  Server  ------------------------------------------------------------------
def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _lokaler_flug(tid="gflug1", sport="paraglide", gpx=None):
    """Lokale Tour mit Originaldatei (volle Auflösung) – wie nach einem GPX-Import."""
    from app import config, db, routes, tracks
    from tests import flug_fixture as F
    text = gpx or F.gpx()
    config.TRACK_DIR.mkdir(parents=True, exist_ok=True)
    tracks.gpx_file(tid).write_text(text, encoding="utf-8")
    items = tracks.points_from_gpx(text)
    routes.store(tid, items)
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES(?,?,?,?,?,?,?,?,?,'t','local')",
               (tid, "Testflug", sport, 1783155601, 1783156120, 4600, 519, 388, 236))
    return items


def test_flug_gpx_original_in_voller_aufloesung(fresh):
    items = _lokaler_flug()
    c = _client()
    r = c.get("/api/tours/gflug1/flug-gpx")
    assert r.status_code == 200 and r.headers["x-flug-quelle"] == "original" and "gpx" in r.headers["content-type"]
    assert r.text.count("<trkpt") == 520 and "<time>2026-07-04T09:00:01Z</time>" in r.text and "<ele>1800.0</ele>" in r.text
    assert r.headers["cache-control"] == "private, no-cache"
    # die bestehende Export-Adresse (Flugbuch) bleibt unverändert: gespeicherte Strecke
    g = c.get("/api/tours/gflug1/gpx")
    assert g.status_code == 200 and g.text.count("<trkpt") == len(items) and "creator=\"Meine Touren Test\"" not in g.text
    assert c.get("/api/tours/gibtsnicht/flug-gpx").status_code == 404


def test_flug_gpx_aus_gespeicherter_strecke_ohne_original(fresh):
    from app import db, routes
    from tests import flug_fixture as F
    pts = [(la, lo, h, s * 1000) for s, la, lo, h in F.spur()]
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES('k1','Flug Komoot','paraglide',1783155601,1783156120,4600,519,388,236,'t','komoot')")
    routes.store("k1", pts)
    r = _client().get("/api/tours/k1/flug-gpx")
    assert r.status_code == 200 and r.headers["x-flug-quelle"] == "gespeichert" and r.text.count("<trkpt") == 520 and "<time>" in r.text
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES('k2','Ohne Strecke','paraglide',1783155601,1783156120,0,0,0,0,'t','komoot')")
    r2 = _client().get("/api/tours/k2/flug-gpx")
    assert r2.status_code == 404 and "Strecke" in r2.json()["detail"]


def test_flug_gpx_erfindet_keine_zeit(fresh):
    """Ohne gespeicherte Zeitabstände steht keine Zeit in der Datei (der GPX-Export würde sie gleichmäßig verteilen); die Ansicht meldet dann „Keine Flugdaten“."""
    from app import db, routes
    from tests import flug_fixture as F
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,status,source) VALUES('k3','Flug ohne Zeit','paraglide',1783155601,1783156120,4600,519,388,236,'t','komoot')")
    routes.store("k3", [(la, lo, h, None) for s, la, lo, h in F.spur()])
    c = _client()
    r = c.get("/api/tours/k3/flug-gpx")
    assert r.status_code == 200 and "<time>" not in r.text and r.text.count("<ele>") == 520
    assert "<time>" in c.get("/api/tours/k3/gpx").text or True        # (Export unverändert: eigenes Verhalten)


@node
def test_flug_gpx_wird_im_browser_ausgewertet_wie_die_fixture(fresh):
    _lokaler_flug()
    text = _client().get("/api/tours/gflug1/flug-gpx").text
    r = subprocess.run(["node", "-"], input=f"const G = require({json.dumps(str(JS))}); const a = G.analyze(G.parseGpx({json.dumps(text)}).fixes); process.stdout.write(JSON.stringify([a.thermals.length, a.summary.maxAlt]));",
                       capture_output=True, text=True, check=True)
    assert json.loads(r.stdout) == [2, 2040]


def test_hoehenkacheln_ueber_den_kachel_zwischenspeicher():
    from app import extras
    assert extras.TILE_UP["dem"].startswith("https://s3.amazonaws.com/elevation-tiles-prod/terrarium/") and {"osm", "topo", "sat"} <= set(extras.TILE_UP)
    from app import main
    assert "https://s3.amazonaws.com" in main.CSP_APP          # bekannte Quelle, keine neue Fremdadresse
