"""3.119.1 – Nähte im 3D-Gelände (Tagesübersicht/3D-Karte): Sprünge an den Höhenkachel-Grenzen und am Rand des feinen Netzes.
Die Rechnung (app/static/js/71-gleitschirm-3d.js, GsDemNaht) läuft unter Node mit künstlichen Höhenkacheln (Attrappe, kein Netz, kein Browser). Ob die echten AWS-Kacheln genau so springen, ist damit nicht belegt."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "71-gleitschirm-3d.js"

PRE = """
const vm = require('vm'), fs = require('fs');
const sb = {}; sb.globalThis = sb; vm.createContext(sb);
vm.runInContext(fs.readFileSync(%r, 'utf8'), sb);
const D = sb.GsDemNaht;
// Terrarium-Kodierung: Meter -> RGBA
const rgba = (h, W, H) => { const o = new Uint8ClampedArray(W * H * 4); for (let i = 0; i < W * H; i++) { const v = h[i] + 32768, r = Math.floor(v / 256), g = Math.floor(v - r * 256), b = Math.round((v - r * 256 - g) * 256); o.set([r, g, b > 255 ? 255 : b, 255], i * 4); } return o; };
// glattes Gelände aus Wellen (stetig über das ganze Feld, so wie ein fehlerfreies Höhenmodell)
const welt = (x, y) => 1800 + 300 * Math.sin(x * 0.011) * Math.cos(y * 0.007) + 90 * Math.sin(x * 0.043 + y * 0.021) + 0.9 * x - 0.4 * y;
const feld = (tw, th, fn) => { const W = tw * 256, H = th * 256, h = new Float32Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) h[y * W + x] = fn(x, y); return {h, W, H}; };
const maxSprung = (h, W, H, xb) => { let m = 0; for (let y = 0; y < H; y++) m = Math.max(m, Math.abs(h[y * W + xb] - h[y * W + xb - 1])); return m; };
""" % str(JS)


def node(code):
    r = subprocess.run(["node", "-e", PRE + "const out = (() => {" + code + "})(); console.log(JSON.stringify(out));"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_kachelsprung_wird_geglaettet():
    """Rechte Kachelspalte 25 m höher (andere Quelle): vorher springt die Höhe an der Grenze, nachher nicht mehr; weit weg von der Grenze bleibt alles unverändert."""
    r = node("""
      const {h, W, H} = feld(3, 2, (x, y) => welt(x, y) + (x >= 256 ? 25 : 0) + (x >= 512 ? 15 : 0));
      const alt = Float32Array.from(h);
      const vorher = [maxSprung(h, W, H, 256), maxSprung(h, W, H, 512)];
      const g = D.naht(h, W, H, 3, 2, 256);
      const nachher = [maxSprung(h, W, H, 256), maxSprung(h, W, H, 512)];
      // Verlauf ohne Sprung: größter Nachbarschritt der Welt in der Zeile
      let natur = 0; for (let x = 1; x < W; x++) natur = Math.max(natur, Math.abs(welt(x, 100) - welt(x - 1, 100)));
      let fern = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const d = Math.min(Math.abs(x - 256), Math.abs(x - 512)); if (d > 14) fern = Math.max(fern, Math.abs(h[y * W + x] - alt[y * W + x])); }
      return {vorher, nachher, g, natur, fern};
    """)
    assert min(r["vorher"]) > 14, r
    assert max(r["nachher"]) < r["natur"] + 1.5, r
    assert r["g"] > 14
    assert r["fern"] == 0, r                                # nur 12 Pixel beiderseits der Grenze ändern sich, das Gelände dahinter bleibt


def test_waagerechte_naht_und_ecke():
    r = node("""
      const {h, W, H} = feld(2, 3, (x, y) => welt(x, y) + (y >= 256 ? -30 : 0) + (y >= 512 ? 18 : 0));
      const sp = yb => { let m = 0; for (let x = 0; x < W; x++) m = Math.max(m, Math.abs(h[yb * W + x] - h[(yb - 1) * W + x])); return m; };
      const vor = [sp(256), sp(512)];
      D.naht(h, W, H, 2, 3, 256);
      return {vor, nach: [sp(256), sp(512)]};
    """)
    assert min(r["vor"]) > 15
    assert max(r["nach"]) < 5.5, r                               # natürliche Schritte der Welt in y-Richtung: bis etwa 4 m


def test_stetiges_gelaende_bleibt_unveraendert():
    """Ohne Sprung (auch steiler Hang, echte Felswand mitten in der Kachel) ändert die Glättung nichts."""
    r = node("""
      const {h, W, H} = feld(3, 3, (x, y) => welt(x, y) + (x > 400 && x < 410 ? 40 * (x - 400) / 10 : x >= 410 ? 40 : 0));
      const alt = Float32Array.from(h);
      const g = D.naht(h, W, H, 3, 3, 256);
      let d = 0; for (let i = 0; i < h.length; i++) d = Math.max(d, Math.abs(h[i] - alt[i]));
      return {g, d};
    """)
    assert r["g"] == 0 and r["d"] == 0, r


def test_nodata_und_fehlende_kachel_werden_aufgefuellt():
    """Alpha 0 (fehlende Kachel) und Nodata-Werte werden nicht als 0 m übernommen, sondern aus den Nachbarn aufgefüllt."""
    r = node("""
      const {h, W, H} = feld(3, 2, (x, y) => welt(x, y));
      const px = rgba(h, W, H);
      // Kachel (1, 0) fehlt ganz (Alpha 0), dazu ein Nodata-Pixel (-32768) und ein unmöglicher Wert
      for (let y = 0; y < 256; y++) for (let x = 256; x < 512; x++) px[(y * W + x) * 4 + 3] = 0;
      const i1 = (400 * W + 100) * 4; px.set([0, 0, 0, 255], i1);
      const e = D.hoehen(px, W, H);
      const nan0 = e.filter(v => v !== v).length;
      const gefuellt = D.fuell(e, W, H);
      let nan1 = 0, mn = 1e9, mx = -1e9, fehlMax = 0;
      for (let i = 0; i < e.length; i++) { if (e[i] !== e[i]) nan1++; mn = Math.min(mn, e[i]); mx = Math.max(mx, e[i]); }
      for (let y = 0; y < 256; y += 16) for (let x = 256; x < 512; x += 16) fehlMax = Math.max(fehlMax, Math.abs(e[y * W + x] - welt(x, y)));
      return {nan0, gefuellt, nan1, mn, mx, fehlMax, nodata: e[400 * W + 100], soll: welt(100, 400)};
    """)
    assert r["nan0"] == 256 * 256 + 1 and r["gefuellt"] == r["nan0"] and r["nan1"] == 0, r
    assert r["mn"] > 1000, r                                  # nie 0 m oder -32768 m
    assert abs(r["nodata"] - r["soll"]) < 3, r                # einzelnes Nodata-Pixel: Mittel der Nachbarn
    assert r["fehlMax"] < 400, r                              # die fehlende Kachel liegt zwischen den Werten der Nachbarn (grobe Füllung, kein Loch)


def test_alles_fehlend_ergibt_keine_nan():
    r = node("const W = 256, H = 256, e = new Float32Array(W * H).fill(NaN); D.fuell(e, W, H); return e.every(v => v === 0);")
    assert r is True


def test_pixelmitten_beim_abtasten():
    """Pixel p deckt p..p+1 der Kachelkoordinate; ein Hang h = x wird an Pixelmitten genau getroffen, über die Kachelgrenze hinweg stetig."""
    r = node("""
      const {h, W, H} = feld(2, 1, x => x);
      const f = (p) => D.sample(h, W, H, (p + 0.5) / W, 0.5);
      return {mitte: [f(10), f(255), f(256), f(300)], grenze: D.sample(h, W, H, 256 / W, 0.5), rand0: D.sample(h, W, H, 0, 0), rand1: D.sample(h, W, H, 1, 1)};
    """)
    assert r["mitte"] == [10, 255, 256, 300]
    assert abs(r["grenze"] - 255.5) < 1e-4                    # genau zwischen Pixel 255 und 256
    assert r["rand0"] == 0 and r["rand1"] == 511


def test_umgebungsnetz_passt_zum_innennetz():
    """Das grobe Umgebungsnetz liegt am Rand des feinen Netzes 30 m daneben: vorher Stufe, nachher keine; weit außen bleibt es unverändert."""
    r = node("""
      const gnx = 61, gny = 61, xs = new Float32Array(gnx), ys = new Float32Array(gny);
      for (let i = 0; i < gnx; i++) { xs[i] = -3000 + i * 100; ys[i] = 3000 - i * 100; }
      const fn = (x, y) => 1500 + 0.1 * x + 80 * Math.sin(x / 700) * Math.cos(y / 900);
      const hgt = new Float32Array(gnx * gny);
      for (let j = 0; j < gny; j++) for (let i = 0; i < gnx; i++) hgt[j * gnx + i] = fn(xs[i], ys[j]) + 30 * Math.sin(xs[i] / 400);   // grobes Netz weicht vom feinen ab
      const alt = Float32Array.from(hgt);
      const rc = {x0: -1000, x1: 1000, y0: -1000, y1: 1000};
      const hi = (x, y) => fn(x, y);                                                                                           // feines Netz = Wahrheit
      const stufe = (g, x, y) => { const i = Math.round((x + 3000) / 100), j = Math.round((3000 - y) / 100); return Math.abs(g[j * gnx + i] - hi(xs[i], ys[j])); };
      const vor = stufe(alt, 1000, 0);
      const n = D.randAngleich(hgt, xs, ys, gnx, gny, rc, hi, 1000);
      const innen = stufe(hgt, 0, 0), rand = stufe(hgt, 1000, 0);
      let fern = 0; for (let j = 0; j < gny; j++) for (let i = 0; i < gnx; i++) { const d = Math.hypot(Math.max(0, Math.abs(xs[i]) - 1000), Math.max(0, Math.abs(ys[j]) - 1000)); if (d >= 1000) fern = Math.max(fern, Math.abs(hgt[j * gnx + i] - alt[j * gnx + i])); }
      return {vor, innen, rand, fern, n};
    """)
    assert r["vor"] > 15, r
    assert r["innen"] < 0.5 and r["rand"] < 0.5, r
    assert r["fern"] == 0 and r["n"] > 0, r


def test_einbau_im_netz():
    """Das Gitter wird nur noch über die geprüften Helfer gebildet (keine eigene Abtastung mit u * (Breite - 1)); fehlende Kacheln werden wiederholt und aufgefüllt."""
    s = JS.read_text(encoding="utf-8")
    assert "DemNaht.hoehen(" in s and "DemNaht.fuell(" in s and "DemNaht.naht(" in s and "DemNaht.sample(" in s and "DemNaht.randAngleich(" in s
    assert "fx = u * (dem.width - 1)" not in s
    assert "versuch < 3" in s and "Höhenkacheln fehlen" in s
