"""3.108.1 – Kameras am Boden (js/73-ansicht-bausteine.js, Kamera3D.boden) unter Node, ohne Browser und ohne WebGL: künstliche steile Berglandschaft mit einem Kamm zwischen Kamera und Sportler.
Geprüft wird rechnerisch über viele Bilder: Kamerahöhe über Gelände (auch im Umkreis 2,5 m) und freie Sichtlinie (unabhängige, feinere Prüfung, Schritt 1 m), Near-Plane kleiner als der Abstand, Gewähr in allen Modi
(Umkreisen in vielen Richtungen und Neigungen, Verfolger, Kino mit allen Einstellungen, auch am Seil); Rahmen der Figur aus der Geländenormalen; Hocke der Figur."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "73-ansicht-bausteine.js"
FIG = ROOT / "app" / "static" / "js" / "76-ski-figur.js"

PRE = """
const vm = require('vm'), fs = require('fs');
const sb = {}; sb.globalThis = sb; vm.createContext(sb);
vm.runInContext(fs.readFileSync(%r, 'utf8'), sb);
const K = sb.Kamera3D, B = K.boden;
const SF = require(%r);
// ---- künstliche Berglandschaft: Hang fällt mit 35° nach Osten (x), darauf ein schmaler hoher Kamm bei x = 150 (Rippe, 200 m hoch, Breite 50 m), ein zweiter Kamm quer dazu bei y = 900,
//      dazu Wellen; der Sportler fährt auf der Leeseite (x = 300) nach Norden, am Ende ein Lift (Seil 7 m über dem Boden)
const g = (x, y) => 2000 - 0.7 * Math.min(x, 500) + (x > 500 ? -0.5 * (x - 500) : 0) + 200 * Math.exp(-Math.pow((x - 150) / 25, 2)) * (1 - 0.9 * Math.exp(-Math.pow((y - 300) / 40, 2)))
  + 220 * Math.exp(-Math.pow((y - 900) / 30, 2)) * (x > 200 ? 1 : 0.3) + 12 * Math.sin(x * 0.05) * Math.cos(y * 0.04) + 5 * Math.sin(y * 0.11);
const T0 = 0, SPEED = 12; // m/s
const pathAt = t => { // Zeit in ms -> Position auf dem Boden (Fahrt nach Norden mit leichtem Schwung); danach Lift
  const s = Math.max(0, t / 1000) * SPEED, x = 300 + 18 * Math.sin(s / 45), y = -400 + s;
  const lift = y > 1000;
  return [x, y, g(x, y) + (lift ? 7 : 0.12)];
};
const heading = (t, w) => { const a = pathAt(t - w), b = pathAt(t + w), dx = b[0] - a[0], dy = b[1] - a[1]; return Math.hypot(dx, dy) > 1 ? Math.atan2(dx, dy) : null; };
// unabhängige Prüfung (feiner als die Kamera selbst): Höhe über Gelände im Umkreis, freie Sicht in 1-m-Schritten
const pruefen = (e, head, minHoehe, marg) => {
  let mx = g(e[0], e[1]);
  for (let k = 0; k < 16; k++) { const a = k * Math.PI / 8; mx = Math.max(mx, g(e[0] + 2.5 * Math.cos(a), e[1] + 2.5 * Math.sin(a))); }
  const fehl = [];
  if (e[2] < mx + minHoehe - 1e-6) fehl.push('hoehe ' + (e[2] - mx).toFixed(2));
  const d = Math.hypot(head[0] - e[0], head[1] - e[1], head[2] - e[2]), n = Math.ceil(d);
  let worst = 1e9;
  for (let k = 1; k < n - 3; k++) { const u = k / n, z = e[2] + (head[2] - e[2]) * u, gg = g(e[0] + (head[0] - e[0]) * u, e[1] + (head[1] - e[1]) * u); worst = Math.min(worst, z - gg); }
  if (worst < marg) fehl.push('sicht ' + worst.toFixed(2));
  return fehl;
};
const ctx0 = (tn, extra) => Object.assign({cur: pathAt(tn), tn, dtc: 100, heading, at: pathAt, ground: g, zoom: 1, speed: 60, playing: true}, extra || {});
""" % (str(JS), str(FIG))


def node(code):
    r = subprocess.run(["node", "-e", PRE + "const out = (() => {" + code + "})(); console.log(JSON.stringify(out));"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_landschaft_ist_wirklich_verdeckt():
    """Gültigkeit der Prüfung: ohne die Gewähr der Kameras verdeckt der Kamm den Sportler aus vielen Wunschpositionen."""
    r = node("""
      let blockiert = 0, n = 0;
      for (let t = 0; t < 120000; t += 4000) {
        const c = pathAt(t), head = [c[0], c[1], c[2] + 1.4];
        for (const [dx, dy] of [[-110, -30], [-90, 40], [-250, 0], [-60, -20]]) { const e = [c[0] + dx, c[1] + dy, g(c[0] + dx, c[1] + dy) + 3]; n++; if (B.anhebung(g, e, head, 1) > 0) blockiert++; }
      }
      return [blockiert, n];""")
    assert r[0] >= 0.5 * r[1], r


def test_umkreisen_immer_ueber_gelaende_und_freie_sicht():
    r = node("""
      const bad = [], st = B.neu(); let lifted = 0, n = 0;
      for (const yaw of [-2.6, -1.6, -0.8, 0, 0.8, 1.6, 2.6, 3.1]) for (const pitch of [0.1, 0.3, 0.55, 0.9]) for (const zoom of [1, 2.2, 5]) {
        B.neu(); const s2 = B.neu();
        for (let t = 0; t < 130000; t += 2500) {
          const cur = pathAt(t), c = {cur, zoom, W: 390, H: 450, cx: 300, cy: 200, midZ: 1700, sphR: 800, yaw, pitch, playing: true, dtf: 40, ground: g},
            k = B.orbit(s2, c); n++;
          if (k.lift > 0) lifted++;
          const f = pruefen(k.eye, k.head, 5, 0.0);
          if (k.near <= 0 || k.near > 0.5 * k.frei + 1e-9) f.push('near');
          if (f.length) bad.push([yaw, pitch, zoom, t, f.join(',')]);
        }
      }
      return [bad.slice(0, 8), bad.length, n];""")
    assert r[1] == 0, r
    assert r[2] > 1000


def test_verfolger_und_kino_alle_einstellungen():
    r = node("""
      const bad = [], gesehen = {}; let n = 0;
      for (const zoom of [0.6, 1, 3]) for (const speed of [1, 15, 60, 240]) {
        const st = B.neu();
        for (let i = 0, t = 0; t < 150000; i++, t += 700 * Math.max(1, speed / 20)) {
          const c = ctx0(t, {zoom, speed, playing: speed > 1, imLift: pathAt(t)[1] > 1000}); c.cur = [c.cur[0], c.cur[1], c.cur[2] - (c.imLift ? 3.2 : 0)];
          for (const [name, fn] of [['chase', () => B.chase(st, c)], ['cine', () => { st.camClock += 3000; return B.cine(st, c); }]]) {
            const k = fn(); n++;
            gesehen[name + (k.kind ? ':' + k.kind : '')] = 1 + (gesehen[name + (k.kind ? ':' + k.kind : '')] || 0);
            const f = pruefen(k.eye, k.head, 1.2, 0.0);
            if (k.near <= 0 || k.near > 0.5 * k.frei + 1e-9) f.push('near');
            if (!isFinite(k.eye[2]) || !isFinite(k.target[2])) f.push('nan');
            if (f.length) bad.push([name, k.kind, zoom, speed, t, f.join(',')]);
          }
        }
      }
      return [bad.slice(0, 8), bad.length, n, gesehen];""")
    assert r[1] == 0, r
    assert {"cine:chase", "cine:side", "cine:pass", "cine:slope", "cine:lift", "cine:tal", "chase"} <= set(r[3]), r[3]


def test_kamera_bewegt_sich_weich():
    """Keine Sprünge: von Bild zu Bild (100 ms) bewegt sich die Kamera in der Wiedergabe mit Tempo 1 nur wenig (Sportler 12 m/s = 1,2 m je Bild); auch am Kamm; über die fast senkrechte Wand bei y = 900 m höchstens 12 m."""
    r = node("""
      const st = B.neu(); let prev = null, maxd = 0, maxw = 0;
      for (let t = 0; t < 125000; t += 100) {
        const c = ctx0(t, {speed: 1, playing: true}); const k = B.chase(st, c);
        if (prev) { const d = Math.hypot(k.eye[0] - prev[0], k.eye[1] - prev[1], k.eye[2] - prev[2]); if (t < 90000) maxd = Math.max(maxd, d); else maxw = Math.max(maxw, d); }
        prev = k.eye.slice();
      }
      return [maxd, maxw];""")
    assert r[0] < 3.0 and r[1] < 12.0, r


def test_figurrahmen_aus_gelaendenormale():
    r = node("""
      const h = (x, y) => -0.5 * x;                           // Hang fällt nach Osten mit 26,6°
      const A = B.figurRahmen(h, [10, 0, -5], Math.PI / 2);  // Fahrt nach Osten, bergab
      const q = (x, y) => 0.3 * y;                            // Querhang: steigt nach Norden
      const Q = B.figurRahmen(q, [0, 10, 3], Math.PI / 2);    // Fahrt nach Osten quer zum Hang
      const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      return [A.F[2], A.neigung, dot(A.U, A.N), dot(A.F, A.U), dot(A.R, A.U), dot(A.R, A.F), A.U[2], Q.F[2], Q.quer, dot(Q.U, Q.N)];""")
    assert r[0] < -0.3 and -0.6 < r[1] < -0.3          # bergab: Vorwärts-Vektor zeigt nach unten, Neigung etwa -26°
    assert r[2] > 0.99 and abs(r[3]) < 1e-9 and abs(r[4]) < 1e-9 and abs(r[5]) < 1e-9      # Hoch in der Normalen (zu 85 %), Rahmen rechtwinklig
    assert 0.8 < r[6] < 1                               # Körper bleibt eher senkrecht als der Hang
    assert abs(r[7]) < 1e-9 and r[8] < -0.1 and r[9] > 0.99      # quer: Fahrtrichtung waagerecht, Neigung zur Seite aus der Normalen


def test_figur_hocke_senkt_den_koerper():
    r = node("""
      const hoch = SF.parts({}, 0, 1), tief = SF.parts({hocke: 1}, 0, 1), halb = SF.parts({hocke: 0.5}, 0, 1);
      const kopf = p => p.kopf;
      return [hoch.hoehe, halb.hoehe, tief.hoehe, hoch.kopf[2], halb.kopf[2], tief.kopf[2], hoch.kopf[1], tief.kopf[1], hoch.prims.length === tief.prims.length];""")
    assert r[0] > r[1] > r[2] and r[3] > r[4] > r[5]       # tiefer
    assert r[7] > r[6] + 0.3                               # Kopf weiter vorn
    assert r[8]
