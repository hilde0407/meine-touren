/* 3.120.1 – Gelände-Prüfung: Linienartefakte im Höhenmodell erkennen und beseitigen, Diagnosebericht.
   EIGENSTÄNDIG: keine Abhängigkeit von Meine-Touren, kein DOM, kein Netz; unter Node und im Browser nutzbar; lässt sich 1:1 in andere Apps kopieren (Tourentagebuch: js/terrain3d.js o. ä.).
   Eingabe ist immer ein Höhenfeld h (Float32Array, Zeile für Zeile, W × H Pixel, Meter; ungültige Werte vorher auffüllen).
   Schnittstelle (root.GsDemDiag):
     linien(h, W, H, opt)  → {liste, korrigiert}: findet gerade Linien (Pixelspalte/-zeile) mit Stufe oder Spitze, die über mindestens 128 Pixel (zwei 64er-Blöcke) gleichbleibt, und beseitigt sie (opt.korrigieren !== false).
                              Kachelgrenzen (opt.T, Vorgabe 256) werden nicht anders behandelt, sondern nur gekennzeichnet. liste: [{a: "x"|"y", art: "stufe"|"spitze", p (Pixelindex der Linie), s (m, Vorzeichen), von, bis, kachelgrenze}]
     sprung(h, W, H, n)    → die n größten Höhensprünge zwischen Nachbarpixeln [{x, y, d}]
     kachelstufen(h, W, H, T) → Stufen an den Kachelgrenzen: [{a, p, s (Median über die ganze Länge), blockmax (größter Median je Kachelreihe/-spalte)}]
     bericht(info)         → kurzer Text für die Zwischenablage (keine Orte, keine Koordinaten, nur Gittergrößen, Stufen und relative Positionen). */
(function (root) {
  const BLOCK = 64, // Länge eines Messblocks entlang der Linie (Pixel); 256er-Kachelgrenzen fallen auf Blockgrenzen
    MINLEN = 2, // mindestens so viele aufeinanderfolgende Blöcke (128 Pixel) bzw. die ganze Länge, wenn das Feld kürzer ist
    FAKTOR = 8, // Schwelle: Vielfaches der robusten Streuung aller Blockmediane
    MINSTUFE = 1.0, // m: darunter nie eine Linie
    MAXLISTE = 24;

  const median = a => {
    if (!a.length) return NaN;
    const s = Float32Array.from(a).sort();
    return s[s.length >> 1];
  };

  /** Messwert an Position p der Achse, Zeile/Spalte t: Stufe (Sprung zwischen p-1 und p ohne den Hangverlauf) oder Spitze (p gegen den Mittelwert der Nachbarn). */
  function messen(h, A, B, p, t, art) {
    const o = p * A + t * B;
    if (art === 1) {
      // Spitze (Rippe oder Graben von einem Pixel Breite): Anstieg und Abstieg gleich groß und entgegengesetzt; eine Stufe hat nur einen Anstieg und zählt hier nicht
      const d1 = h[o] - h[o - A],
        d2 = h[o + A] - h[o];
      const a1 = Math.abs(d1),
        a2 = Math.abs(d2);
      if (d1 * d2 >= 0 || Math.min(a1, a2) < 0.5 * Math.max(a1, a2)) return 0; // Stufe am Hang (zweiter Schritt nur der Hang) oder ungleiche Flanken: keine Spitze
      return d1 > 0 ? Math.min(a1, a2) : -Math.min(a1, a2);
    }
    return h[o] - h[o - A] - (h[o - A] - h[o - 2 * A] + (h[o + A] - h[o])) / 2;
  }

  /** Eine Achse und eine Art prüfen. vert = Linien sind Pixelspalten (Sprung in x-Richtung). Gibt die gefundenen Linien zurück und korrigiert sie bei korr. */
  function achse(h, W, H, vert, art, korr, T, ausg) {
    const A = vert ? 1 : W,
      B = vert ? W : 1,
      nA = vert ? W : H,
      nB = vert ? H : W,
      nb = Math.max(1, Math.ceil(nB / BLOCK)),
      lo = art === 1 ? 1 : 2,
      hi = art === 1 ? nA - 2 : nA - 3;
    if (nA < 6 || nB < 16) return 0;
    const med = new Float32Array(nA * nb).fill(NaN);
    const alle = [];
    for (let p = lo; p <= hi; p++)
      for (let k = 0; k < nb; k++) {
        const t0 = k * BLOCK,
          t1 = Math.min(nB, t0 + BLOCK);
        if (t1 - t0 < 8) continue;
        const v = new Float32Array((t1 - t0 + 1) >> 1); // jede zweite Zeile genügt (Linien sind mindestens 128 Pixel lang) und halbiert die Rechenzeit
        for (let t = t0, q = 0; t < t1; t += 2) v[q++] = messen(h, A, B, p, t, art);
        const m = median(v);
        med[p * nb + k] = m;
        alle.push(Math.abs(m));
      }
    if (!alle.length) return 0;
    // robuste Streuung: Median der Beträge (die meisten Blöcke enthalten keine Linie)
    const sigma = Math.max(0.05, 1.4826 * median(alle)),
      thr = Math.max(MINSTUFE, FAKTOR * sigma);
    const cand = [];
    for (let p = lo; p <= hi; p++) {
      let k = 0;
      while (k < nb) {
        const m0 = med[p * nb + k];
        // nur lokale Maxima gelten (eine Stufe wirft einen halb so großen Schatten auf die Nachbarlinien, eine Spitze ebenso)
        const gipfel = k2 => {
          const m = med[p * nb + k2],
            l = p > lo ? Math.abs(med[(p - 1) * nb + k2]) : 0,
            r = p < hi ? Math.abs(med[(p + 1) * nb + k2]) : 0;
          return Math.abs(m) >= l && Math.abs(m) > r;
        };
        if (!(Math.abs(m0) > thr) || !gipfel(k)) {
          k++;
          continue;
        }
        let e = k;
        while (e + 1 < nb) {
          const m = med[p * nb + e + 1];
          if (!(Math.abs(m) > thr) || Math.sign(m) !== Math.sign(m0) || Math.abs(m) < 0.5 * Math.abs(m0) || Math.abs(m) > 2 * Math.abs(m0) || !gipfel(e + 1)) break;
          e++;
        }
        const blocks = e - k + 1;
        if (blocks >= Math.min(MINLEN, nb)) {
          const werte = [];
          for (let q = k; q <= e; q++) werte.push(med[p * nb + q]);
          const s = median(werte);
          cand.push({a: vert ? "x" : "y", art: art === 1 ? "spitze" : "stufe", p, s: Math.round(s * 10) / 10, von: k * BLOCK, bis: Math.min(nB, (e + 1) * BLOCK), kachelgrenze: p % T === 0, k, e});
        }
        k = e + 1;
      }
    }
    // Graben/Damm: zwei gegenläufige Stufen gleicher Größe dicht beieinander über denselben Bereich sind ein echtes Merkmal (Kanal, Bahndamm), kein Quellenwechsel
    const echt = new Set();
    for (const c of cand)
      if (c.art === "stufe")
        for (const d of cand)
          if (d !== c && d.art === "stufe" && d.p > c.p && d.p - c.p <= 24 && Math.sign(d.s) !== Math.sign(c.s) && Math.abs(d.s) > 0.6 * Math.abs(c.s) && Math.abs(d.s) < 1.67 * Math.abs(c.s) && d.von < c.bis && c.von < d.bis) {
            echt.add(c);
            echt.add(d);
          }
    let n = 0;
    for (const c of cand) {
      if (echt.has(c)) continue;
      n++;
      ausg.push({a: c.a, art: c.art, p: c.p, s: c.s, von: c.von, bis: c.bis, kachelgrenze: c.kachelgrenze});
      if (korr) korrigieren(h, A, B, c.p, c.k, c.e, med, nb, nB, art, nA);
    }
    return n;
  }

  /** Linie p in den Blöcken k..e beseitigen: Wert je Position t aus den Blockmedianen (linear zwischen den Blockmitten) */
  function korrigieren(h, A, B, p, k, e, med, nb, nB, art, nA) {
    const mitte = q => q * BLOCK + Math.min(BLOCK, nB - q * BLOCK) / 2,
      wert = t => {
        const q = Math.max(k, Math.min(e, Math.floor(t / BLOCK)));
        let q0 = t < mitte(q) ? q - 1 : q,
          q1 = q0 + 1;
        if (q0 < k) return med[p * nb + k];
        if (q1 > e) return med[p * nb + e];
        const u = (t - mitte(q0)) / (mitte(q1) - mitte(q0));
        return med[p * nb + q0] * (1 - u) + med[p * nb + q1] * u;
      },
      t0 = k * BLOCK,
      t1 = Math.min(nB, (e + 1) * BLOCK);
    if (art === 1) {
      for (let t = t0; t < t1; t++) h[p * A + t * B] -= wert(t);
      return;
    }
    // Stufe: beiderseits der Linie abbauen, über so viele Pixel, dass auf ebener Fläche (Wasser) nur eine sanfte Neigung bleibt
    for (let t = t0; t < t1; t++) {
      const s = wert(t),
        R = Math.max(12, Math.min(48, Math.round(12 + Math.abs(s)))),
        o = p * A + t * B;
      for (let d = 0; d < R; d++) {
        const w = 0.5 * (1 + Math.cos((Math.PI * d) / R)) * (s / 2);
        if (p - 1 - d >= 0) h[o - (d + 1) * A] += w;
        if (p + d < nA) h[o + d * A] -= w;
      }
    }
  }

  const GsDemDiag = {
    linien(h, W, H, opt) {
      opt = opt || {};
      const T = opt.T || 256,
        korr = opt.korrigieren !== false,
        liste = [];
      let k = 0;
      // erst Spitzen (Rippen/Gräben von einem Pixel Breite), dann Stufen, jeweils Spalten und Zeilen
      for (const art of [1, 0])
        for (const vert of [true, false]) k += achse(h, W, H, vert, art, korr, T, liste);
      liste.sort((a, b) => Math.abs(b.s) * (b.bis - b.von) - Math.abs(a.s) * (a.bis - a.von));
      return {liste: liste.slice(0, MAXLISTE), anzahl: k, korrigiert: korr ? k : 0};
    },
    sprung(h, W, H, n) {
      n = n || 3;
      const top = [];
      const sk = (x, y, d) => {
        d = Math.abs(d);
        if (!(d > 0) || (top.length >= n && d <= top[top.length - 1].d)) return;
        top.push({x, y, d: Math.round(d * 10) / 10});
        top.sort((a, b) => b.d - a.d);
        if (top.length > n) top.pop();
      };
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++) {
          const i = y * W + x;
          if (x > 0) sk(x, y, h[i] - h[i - 1]);
          if (y > 0) sk(x, y, h[i] - h[i - W]);
        }
      return top;
    },
    kachelstufen(h, W, H, T) {
      T = T || 256;
      const aus = [];
      const einer = (vert, p) => {
        const A = vert ? 1 : W,
          B = vert ? W : 1,
          nB = vert ? H : W,
          bl = [],
          alle = [];
        for (let k = 0; k * T < nB; k++) {
          const v = [];
          for (let t = k * T; t < Math.min(nB, (k + 1) * T); t++) v.push(messen(h, A, B, p, t, 0));
          const m = median(v);
          bl.push(m);
          alle.push(...v);
        }
        const s = median(alle);
        aus.push({a: vert ? "x" : "y", p, s: Math.round(s * 10) / 10, blockmax: Math.round(Math.max(...bl.map(Math.abs)) * 10) / 10});
      };
      for (let p = T; p < W - 2; p += T) einer(true, p);
      for (let p = T; p < H - 2; p += T) einer(false, p);
      return aus;
    },
    /** info: {version, zd, kachelnW, kachelnH, gnx, gny, index, fehlend, vorher: linien-Ergebnis, nachher: linien-Ergebnis, spruenge, kachelstufen, gpu, ort: "innen"|"aussen"} je Netz in info.netze[] */
    bericht(info) {
      const f = v => (v == null ? "?" : v),
        z = [];
      z.push(`Gelände-Diagnose · ${f(info.version)} · ${f(info.gpu)}`);
      for (const m of info.netze || []) {
        z.push(`[${m.name}] Stufe ${f(m.zd)}, ${f(m.kachelnW)}×${f(m.kachelnH)} Kacheln, Gitter ${f(m.gnx)}×${f(m.gny)} (${f(m.index)}-Indizes), fehlende Kacheln ${f(m.fehlend)}`);
        const li = m.vorher ? m.vorher.liste : [];
        z.push(`  Linienartefakte: ${m.vorher ? m.vorher.anzahl : "?"} gefunden, ${m.nachher ? m.nachher.anzahl : "?"} nach der Korrektur`);
        for (const l of li.slice(0, 8)) z.push(`   ${l.art} ${l.a === "x" ? "Spalte" : "Zeile"} ${l.p} (Kachel ${Math.floor(l.p / 256)}, ${l.kachelgrenze ? "an der Kachelgrenze" : "mitten in der Kachel"}): ${l.s} m, Pixel ${l.von}–${l.bis}, Länge ${l.bis - l.von}`);
        for (const s of m.spruenge || []) z.push(`   Sprung ${s.d} m bei Pixel x=${s.x}, y=${s.y} (Kachel ${Math.floor(s.x / 256)}/${Math.floor(s.y / 256)} im Netz)`);
        for (const s of (m.kachelstufen || []).filter(q => Math.abs(q.s) >= 0.5 || q.blockmax >= 1)) z.push(`   Kachelgrenze ${s.a === "x" ? "Spalte" : "Zeile"} ${s.p}: Stufe ${s.s} m (größter Wert je Kachelreihe ${s.blockmax} m)`);
      }
      return z.join("\n");
    },
  };
  root.GsDemDiag = GsDemDiag;
})(typeof window !== "undefined" ? window : globalThis);
