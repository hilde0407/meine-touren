"""3.120.1 – Gelände-Prüfung (app/static/js/70-gelaende-diagnose.js, GsDemDiag): gerade Linien im Höhenmodell (Stufe oder Spitze über die ganze Länge einer Pixelspalte/-zeile,
auch mitten in einer Kachel, auch nur über eine Kachelreihe) werden gefunden und beseitigt; echte Merkmale (Fluss-Einschnitt, Damm, schiefe Steinbruchwand, Weinbergterrassen) bleiben unberührt.
Künstliche Höhenfelder unter Node (Rheinfläche eben bei 80 m + Hang), kein Browser, kein Netz. Ob die echten AWS-Kacheln so eine Linie enthalten, ist damit nicht belegt."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js" / "70-gelaende-diagnose.js"

PRE = """
globalThis.window = globalThis; require(%r);
const D = GsDemDiag;
let seed = 1; const rnd = () => { seed = (seed * 16807) %% 2147483647; return seed / 2147483647 - 0.5; };
const feld = (tw, th, fn) => { const W = tw * 256, H = th * 256, h = new Float32Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) h[y * W + x] = fn(x, y); return {h, W, H}; };
// Rheinfläche (y > 300) völlig eben bei 80 m, nördlich ein Hang mit Wellen, dazu etwas Rauschen
const welt = (x, y) => (y > 300 ? 80 : 80 + (300 - y) * 0.35 + 6 * Math.sin(x / 40) * Math.sin(y / 55) * Math.min(1, (300 - y) / 40)) + 0.3 * rnd();
const kurz = r => r.liste.map(l => [l.a, l.art, l.p, Math.round(l.s), l.von, l.bis]);
""" % str(JS)


def node(code):
    r = subprocess.run(["node", "-e", PRE + "const out = (() => {" + code + "})(); console.log(JSON.stringify(out));"], capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_konstante_stufe_ueber_ganze_laenge_mitten_in_der_kachel():
    """Hauptfall: Stufe von 10 bis 40 m entlang einer Pixelspalte (nicht an der 256er-Grenze), auch über der ebenen Rheinfläche."""
    r = node("""
      const aus = {};
      for (const s of [10, 25, 40, 120]) {
        const {h, W, H} = feld(3, 2, (x, y) => welt(x, y) + (x >= 317 ? s : 0));
        const g = D.linien(h, W, H, {T: 256});
        const nach = D.linien(h, W, H, {korrigieren: false});
        let mj = 0; for (let y = 0; y < H; y++) for (let x = 1; x < W; x++) mj = Math.max(mj, Math.abs(h[y * W + x] - h[y * W + x - 1]));
        aus[s] = {liste: kurz(g), nach: nach.anzahl, maxSprung: mj, wasserMax: Math.max(...Array.from({length: W - 1}, (_, x) => Math.abs(h[400 * W + x + 1] - h[400 * W + x])))};
      }
      return aus;
    """)
    for s in ("10", "25", "40", "120"):
        e = r[s]
        assert len(e["liste"]) == 1 and e["liste"][0][:3] == ["x", "stufe", 317] and abs(e["liste"][0][3] - int(s)) <= 1, e
        assert e["liste"][0][4:] == [0, 512]                                       # über die ganze Länge
        assert e["nach"] == 0, e
        assert e["maxSprung"] < 0.02 * int(s) + 1.5, e                              # kein Sprung mehr, nur noch die sanfte Rampe (Rauschen und Hang bis etwa 1 m)
        assert e["wasserMax"] < 0.02 * int(s) + 0.7, e                              # auf der ebenen Fläche (Rhein) eine sanfte Rampe, keine Kante


def test_linie_nur_ueber_eine_kachelreihe_und_an_kachelgrenzen():
    r = node("""
      const a = feld(3, 3, (x, y) => welt(x, y % 400) + (x >= 317 && y >= 256 && y < 512 ? 25 : 0));
      const ra = D.linien(a.h, a.W, a.H, {});
      const b = feld(3, 2, (x, y) => welt(x, y) + (x >= 512 ? -18 : 0));
      const rb = D.linien(b.h, b.W, b.H, {T: 256});
      const c = feld(3, 2, (x, y) => welt(x, y) + (y >= 200 ? -20 : 0));
      const rc = D.linien(c.h, c.W, c.H, {});
      return {a: ra.liste.filter(l => l.a === 'x').map(l => [l.p, Math.round(l.s), l.von, l.bis]), b: rb.liste.map(l => [l.a, l.p, Math.round(l.s), l.kachelgrenze]), c: kurz(rc)};
    """)
    assert r["a"] == [[317, 25, 256, 512]], r                                     # nur die mittlere Kachelreihe
    assert r["b"] == [["x", 512, -18, True]], r
    assert r["c"][0][:4] == ["y", "stufe", 200, -20], r


def test_rippe_und_graben_von_einem_pixel():
    r = node("""
      const {h, W, H} = feld(3, 2, (x, y) => welt(x, y) + (x === 400 ? 20 : 0) + (y === 100 ? -15 : 0));
      const g = D.linien(h, W, H, {});
      let m = 0; for (let y = 0; y < H; y++) m = Math.max(m, Math.abs(h[y * W + 400] - (h[y * W + 399] + h[y * W + 401]) / 2));
      return {liste: kurz(g).sort(), m, nach: D.linien(h, W, H, {korrigieren: false}).anzahl};
    """)
    assert [l[:4] for l in r["liste"]] == [["x", "spitze", 400, 20], ["y", "spitze", 100, -15]], r
    assert r["m"] < 1.0 and r["nach"] == 0, r


def test_keine_fehlalarme_bei_echten_merkmalen():
    r = node("""
      const faelle = {
        sauber: (x, y) => welt(x, y),
        fluss: (x, y) => welt(x, y) - (Math.abs(x - 300) < 4 ? 15 : 0),           // Einschnitt mit senkrechten Wänden, 8 Pixel breit
        damm: (x, y) => welt(x, y) + (Math.abs(y - 150 - 0.02 * x) < 3 ? 8 : 0), // Bahndamm
        bruch: (x, y) => welt(x, y) + (x > 400 + 0.3 * y ? 40 : 0),               // Steinbruchwand, schräg zum Gitter
        terrasse: (x, y) => welt(x, y) + 3 * Math.floor((y + 0.2 * x) / 12),      // Weinbergterrassen, Stufen von 3 m
        klippe: (x, y) => welt(x, y) + (x >= 317 && x < 380 && y < 90 ? 60 : 0),  // Felsklotz: Kanten nur 63 bzw. 90 Pixel lang (weniger als 128)
      };
      const o = {};
      for (const [k, f] of Object.entries(faelle)) { const {h, W, H} = feld(3, 2, f); const alt = Float32Array.from(h); const g = D.linien(h, W, H, {}); let d = 0; for (let i = 0; i < h.length; i++) d = Math.max(d, Math.abs(h[i] - alt[i])); o[k] = {n: g.anzahl, d}; }
      return o;
    """)
    for k, e in r.items():
        assert e["n"] == 0 and e["d"] == 0, (k, e)                                 # nichts gefunden, nichts verändert


def test_sprung_kachelstufen_und_bericht_ohne_orte():
    r = node("""
      const {h, W, H} = feld(3, 2, (x, y) => welt(x, y) + (x >= 512 ? 30 : 0));
      const sp = D.sprung(h, W, H, 3), ks = D.kachelstufen(h, W, H, 256);
      const g = D.linien(h, W, H, {T: 256});
      const t = D.bericht({version: '3.120.1', gpu: 'Test-GPU', netze: [{name: 'innen', zd: 14, kachelnW: 3, kachelnH: 2, gnx: 320, gny: 256, index: '32-Bit', fehlend: 0, vorher: g, nachher: D.linien(h, W, H, {korrigieren: false}), spruenge: sp, kachelstufen: ks}]});
      return {sp, ks, t};
    """)
    assert r["sp"][0]["x"] == 512 and 29 < r["sp"][0]["d"] < 32, r["sp"]
    assert any(k["a"] == "x" and k["p"] == 512 and abs(k["s"] - 30) < 1 for k in r["ks"]), r["ks"]
    t = r["t"]
    assert "3.120.1" in t and "Test-GPU" in t and "Stufe 14" in t and "320×256" in t and "32-Bit" in t and "an der Kachelgrenze" in t and "Sprung 3" in t
    assert "lat" not in t.lower() and "lon" not in t.lower()                         # keine Koordinaten
    assert "0 nach der Korrektur" in t


def test_rechenzeit_grosses_feld_und_datei_ist_eigenstaendig():
    r = node("""
      const {h, W, H} = feld(5, 5, (x, y) => welt(x, y % 400) + (x >= 517 ? 30 : 0));
      const t = Date.now(); const g = D.linien(h, W, H, {}); return {ms: Date.now() - t, n: g.anzahl};
    """)
    assert r["n"] >= 1 and r["ms"] < 4000, r
    t = JS.read_text(encoding="utf-8")
    for verboten in ("document", "fetch(", "XMLHttpRequest", "GsDemNaht", "esc(", "localStorage"):
        assert verboten not in t, verboten
