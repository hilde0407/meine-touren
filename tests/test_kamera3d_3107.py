"""3.107.0 – Kamera-Rechnung des 3D-Flugs (js/73-ansicht-bausteine.js, Kamera3D) unter Node, ohne Browser und ohne WebGL:
Modi und Reihenfolge, Umkreisen und Kino gleich den Formeln aus Flugbuch (terrain3d.js), Verfolger wie bis 3.106, Einstellungswechsel im Kino, Sichtprüfung."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "73-ansicht-bausteine.js"

PRE = """
const vm = require('vm'), fs = require('fs');
const sb = {}; sb.globalThis = sb; vm.createContext(sb);
vm.runInContext(fs.readFileSync(%r, 'utf8'), sb);
const K = sb.Kamera3D;
const near = (a, b, e = 1e-9) => Math.abs(a - b) <= e * Math.max(1, Math.abs(b));
""" % str(JS)


def node(code):
    r = subprocess.run(["node", "-e", PRE + "const out = (() => {" + code + "})(); console.log(JSON.stringify(out));"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_modi_reihenfolge_und_dauer():
    r = node("return [K.MODI, K.SHOT, K.SHOTS];")
    assert r == [["orbit", "chase", "pilot", "cine"], 9000, ["chase", "side", "orbit", "front", "high"]]


def test_umkreisen_wie_flugbuch_ganzer_flug_im_bild():
    r = node("""
      const st = K.neu(), c = {cur: [100, 50, 1900], zoom: 1, W: 800, H: 500, zex: 1.5, minZ: 1000, cx: 0, cy: 0, midZ: 1700, sphR: 2500, yaw: 0.6, pitch: 0.55, span: 4000, playing: false, dtf: 0, los: () => true};
      const k = K.orbit(st, c);
      const hf = 2 * Math.atan(Math.tan(0.4) * 800 / 500), r = 2500 / Math.sin(Math.min(0.8, hf) / 2) * 1.05;
      const t = [0, 0, (1700 - 1000) * 1.5];
      const e = [t[0] + r * Math.sin(0.6) * Math.cos(0.55), t[1] - r * Math.cos(0.6) * Math.cos(0.55), t[2] + r * Math.sin(0.55)];
      return [k.eye.every((v, i) => near(v, e[i])), k.target.every((v, i) => near(v, t[i])), k.fov, near(k.near, r * 0.02), near(k.far, r * 14 + 40000), k.sky, near(k.fog, 0.11 / (r + 4000 * 2 + 6000)), k.needDet];""")
    assert r == [True, True, 0.8, True, True, [0.1, 0.2, 0.33], True, False]


def test_umkreisen_folgt_dem_piloten_beim_heranzoomen_und_braucht_dann_bodenbild():
    r = node("""
      const st = K.neu(), base = {cur: [900, -400, 1800], W: 400, H: 700, zex: 1.5, minZ: 1000, cx: 0, cy: 0, midZ: 1700, sphR: 2500, yaw: 0.6, pitch: 0.55, span: 4000, playing: false, dtf: 0, los: () => true};
      const a = K.orbit(st, {...base, zoom: 1}), b = K.orbit(st, {...base, zoom: 3});
      const cz = (1800 - 1000) * 1.5;
      return [a.target[0], a.target[1], b.target[0], b.target[1], b.target[2], cz, a.needDet, b.needDet, b.r < a.r];""")
    assert r[0] == 0 and r[1] == 0 and r[2:5] == [900, -400, 1200] and r[5] == 1200 and r[6] is False and r[7] is True and r[8] is True


def test_umkreisen_sichtpruefung_hebt_die_kamera_bis_der_blick_frei_ist():
    r = node("""
      const st = K.neu(), c = {cur: [0, 0, 1800], zoom: 1, W: 800, H: 500, zex: 1.5, minZ: 1000, cx: 0, cy: 0, midZ: 1700, sphR: 2500, yaw: 0.6, pitch: 0.55, span: 4000, playing: false, dtf: 0};
      let n = 0; c.los = (ex, ey, ez) => { n++; return ez / 1 > 0 && Math.atan2(ez - 1000 - 1050, Math.hypot(ex, ey)) > -1 && n > 6; };
      const k = K.orbit(st, c); const h = Math.asin((k.eye[2] - k.target[2]) / Math.hypot(k.eye[0] - k.target[0], k.eye[1] - k.target[1], k.eye[2] - k.target[2]));
      return [n, +h.toFixed(3)];""")
    assert r[0] == 7 and abs(r[1] - (0.55 + 0.05 * 6)) < 0.01, r                            # sechs Schritte à 0,05 über der Vorgabe 0,55


def test_umkreisen_glaettet_nur_in_der_wiedergabe():
    r = node("""
      const st = K.neu(), c = {cur: [0, 0, 1800], zoom: 1, W: 800, H: 500, zex: 1.5, minZ: 1000, cx: 0, cy: 0, midZ: 1700, sphR: 2500, yaw: 0.6, pitch: 0.55, span: 4000, playing: true, dtf: 16, los: () => true};
      K.orbit(st, c); const a = st.orbP; c.pitch = 1.0; K.orbit(st, c); const b = st.orbP;
      c.playing = false; K.orbit(st, c); return [a, b > 0.55 && b < 1.0, st.orbP];""")
    assert r == [0.55, True, 1.0]


def test_kino_einstellungen_wechseln_alle_9_s_und_per_tipp():
    r = node("""
      const st = K.neu(), at = t => [t / 1000 * 10, 0, 1800], c = {cur: [0, 0, 1800], zoom: 1, dtc: 0, tn: 0, playing: false, speed: 60, ground: () => 1000, los: () => true, heading: () => Math.PI / 2, at};
      const seq = []; K.cine(st, c); seq.push(st.shot);
      for (let i = 0; i < 5; i++) { c.dtc = 9000; K.cine(st, c); seq.push(st.shot); }
      K.zuruecksetzen(st); c.dtc = 0; K.cine(st, c); const a = st.shot; K.naechsteEinstellung(st); K.cine(st, c); const b = st.shot; K.naechsteEinstellung(st); K.cine(st, c);
      return [seq, a, b, st.shot];""")
    assert r == [["chase", "side", "orbit", "front", "high", "chase"], "chase", "side", "orbit"]


def test_kino_verfolgereinstellung_geometrie_und_bodenabstand():
    r = node("""
      const st = K.neu(), c = {cur: [0, 0, 1800], zoom: 1, dtc: 0, tn: 0, playing: false, speed: 60, ground: () => 1000, los: () => true, heading: () => Math.PI / 2, at: () => [0, 0, 1800]};
      const k = K.cine(st, c), D = 1 + 1 / 90;
      return [near(k.eye[0], -110 * D, 1e-6), near(k.eye[2], 1800 + 35 * D, 1e-6), k.target.map(v => Math.round(v * 1e6) / 1e6), k.fov, k.needDet, k.unruhig];""")
    assert r[0] is True and r[1] is True and r[2] == [15, 0, 1800] and r[3] == 0.95 and r[4] is True and r[5] is False


def test_kino_hebt_kamera_wenn_gelaende_die_sicht_versperrt_und_haelt_mindestabstand():
    r = node("""
      const st = K.neu(), c = {cur: [0, 0, 1000], zoom: 1, dtc: 0, tn: 0, playing: false, speed: 60, ground: (x, y) => x < -50 ? 1060 : 960, los: (ex, ey, ez) => ez > 1200, heading: () => Math.PI / 2, at: () => [0, 0, 1000]};
      const k = K.cine(st, c);
      c.dtc = 2000; const k2 = K.cine(st, c);
      return [k.eye[2] >= 1060 + 8, k2.eye[2] > k.eye[2] - 1, k2.unruhig];""")
    assert r[0] is True and r[1] is True


def test_verfolger_wie_bis_3_106():
    r = node("""
      const st = K.neu(), c = {cur: [0, 0, 1800], zoom: 2, dtc: 0, tn: 0, ground: () => 1000, heading: () => 0};
      const k = K.chase(st, c);
      return [k.eye, k.target, k.fov, k.near, k.needDet];""")
    assert r == [[0, -55, 1817.5], [0, 15, 1800], 0.95, 5, True]
