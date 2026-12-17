"""3.120.2 – Höhenmodell: teiltransparente Pixel (Alpha < 255) und dünne Gräben/Rippen (bis 3 Pixel breit) werden erkannt und ersetzt; Diagnose mit Gebieten, Querschnitt und Alpha-Statistik.
Rechnung unter Node (app/static/js/70-gelaende-diagnose.js und GsDemNaht.hoehen in 71-gleitschirm-3d.js), künstliche Felder, kein Browser. Ob die echten AWS-Kacheln so etwas enthalten, ist damit nicht belegt."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"

PRE = """
const vm = require('vm'), fs = require('fs');
const sb = {}; sb.globalThis = sb; sb.window = sb; vm.createContext(sb);
vm.runInContext(fs.readFileSync(%r, 'utf8'), sb); vm.runInContext(fs.readFileSync(%r, 'utf8'), sb);
const D = sb.GsDemDiag, N = sb.GsDemNaht;
let seed = 3; const rnd = () => { seed = (seed * 16807) %% 2147483647; return seed / 2147483647 - 0.5; };
const feld = (tw, th, fn) => { const W = tw * 256, H = th * 256, h = new Float32Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) h[y * W + x] = fn(x, y); return {h, W, H}; };
const welt = (x, y) => 600 + 0.4 * (300 - y) + 8 * Math.sin(x / 37) * Math.sin(y / 50) + 0.3 * rnd();
const rgba = (h, W, H, alpha) => { const o = new Uint8ClampedArray(W * H * 4); for (let i = 0; i < W * H; i++) { const v = h[i] + 32768, r = Math.floor(v / 256), g = Math.floor(v - r * 256), b = Math.round((v - r * 256 - g) * 256); o.set([r, g, b > 255 ? 255 : b, alpha ? alpha(i %% W, (i / W) | 0) : 255], i * 4); } return o; };
""" % (str(JS / "70-gelaende-diagnose.js"), str(JS / "71-gleitschirm-3d.js"))


def node(code):
    r = subprocess.run(["node", "-e", PRE + "const out = (() => {" + code + "})(); console.log(JSON.stringify(out));"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_teiltransparente_pixel_sind_ungueltig_und_werden_aufgefuellt():
    r = node("""
      const {h, W, H} = feld(2, 1, welt);
      const px = rgba(h, W, H, (x, y) => (x === 300 ? 128 : (x === 100 && y < 20 ? 0 : 255)));
      const st = {}; const e = N.hoehen(px, W, H, st);
      const n1 = e.filter(v => v !== v).length;
      N.fuell(e, W, H);
      let m = 0; for (let y = 0; y < H; y++) m = Math.max(m, Math.abs(e[y * W + 300] - h[y * W + 300]));
      // über die Hälfte teiltransparent: Alpha gilt nicht (sonst wäre alles ungültig)
      const px2 = rgba(h, W, H, () => 254); const st2 = {}; const e2 = N.hoehen(px2, W, H, st2);
      return {n1, teil: st.teil, leer: st.leer, spalte300: st.spalten[300], m, ign: st2.ignoriert, n2: e2.filter(v => v !== v).length};
    """)
    assert r["teil"] == 256 and r["leer"] == 20 and r["spalte300"] == 256 and r["n1"] == 276, r
    assert r["m"] < 1.0, r                                              # aufgefüllt aus den Nachbarspalten, nicht 257 m daneben
    assert r["ign"] is True and r["n2"] == 0, r


def test_duenne_graben_und_rippen_werden_ersetzt_breite_strukturen_bleiben():
    r = node("""
      const faelle = {
        graben1: [(x, y) => welt(x, y) - (x === 300 ? 60 : 0), 1],
        graben3: [(x, y) => welt(x, y) - (x >= 300 && x < 303 ? 60 : 0), 3],
        rippe2: [(x, y) => welt(x, y) + (y >= 200 && y < 202 ? 40 : 0), 2],
        diagonal: [(x, y) => welt(x, y) - (Math.abs(x - y - 100) <= 1 ? 50 : 0), 3],
        breit4: [(x, y) => welt(x, y) - (x >= 300 && x < 304 ? 60 : 0), 0],
        stufe: [(x, y) => welt(x, y) + (x >= 300 ? 60 : 0), 0],
        schlucht: [(x, y) => welt(x, y) - (x >= 300 && x < 330 ? 60 : 0), 0],
        sauber: [welt, 0],
      };
      const o = {};
      for (const [k, [f, w]] of Object.entries(faelle)) {
        const {h, W, H} = feld(3, 2, f); const alt = Float32Array.from(h); const sauber = feld(3, 2, (x, y) => (k === 'sauber' ? 0 : 0)); const g = D.duenne(h, W, H, {});
        let rest = 0; for (let i = 0; i < h.length; i++) rest = Math.max(rest, Math.abs(h[i] - alt[i]));
        o[k] = {n: g.n, breite: g.breite, aend: rest, komp: D.komponenten(h, W, H, 15, 2).anzahl};
      }
      return o;
    """)
    for k in ("graben1", "graben3", "rippe2", "diagonal"):
        assert r[k]["n"] >= 256 and r[k]["komp"] == 0, (k, r[k])        # ersetzt, danach keine Sprünge über 15 m mehr
    assert r["graben1"]["breite"]["1"] == r["graben1"]["n"] and r["graben3"]["breite"]["3"] == r["graben3"]["n"]
    for k in ("breit4", "stufe", "schlucht", "sauber"):
        assert r[k]["n"] == 0 and r[k]["aend"] == 0, (k, r[k])          # echte Wände, Schluchten und Stufen bleiben unberührt


def test_gebiete_querschnitt_und_bericht():
    r = node("""
      const {h, W, H} = feld(3, 2, (x, y) => welt(x, y) - (x >= 300 && x < 302 ? 60 : 0));
      const k = D.komponenten(h, W, H, 15, 3);
      const t = D.bericht({version: 'x', gpu: 'g', netze: [{name: 'innen', zd: 14, kachelnW: 3, kachelnH: 2, gnx: 10, gny: 10, index: '32-Bit', fehlend: 0, komponenten: k, alpha: D.alphaBericht({teil: 5, leer: 0, kante: 2, spalten: {300: 5}, zeilen: {1: 1}}), duenn: {n: 3, breite: {1: 1, 2: 1, 3: 1}, schwelle: 15}, gitterSprung: {d: 12.3, i: 4, j: 5, ri: 'x'}, zeilen: ['Ausdehnung 9×9 Gitterzellen']}]});
      return {k, t};
    """)
    g = r["k"]["liste"][0]
    assert g["richtung"] == "Spalte" and g["pixel"] >= 512 and g["min"] == 60 and g["max"] == 60 and len(g["querschnitt"]) == 21, g
    assert min(g["querschnitt"]) <= -55                                              # der Graben im Querschnitt, relativ zum Median
    t = r["t"]
    for s in ("Gebiete mit Sprung über 15 m", "Querschnitt", "Pixel mit Alpha unter 255: 5", "Spalten (Pixel:Anzahl) 300:5", "Dünne Gräben/Rippen", "Größter Sprung im Gitter nach dem Abtasten: 12.3 m", "Ausdehnung 9×9"):
        assert s in t, (s, t)
    assert "lat=" not in t.lower() and "lon=" not in t.lower() and "koordinat" not in t.lower()
