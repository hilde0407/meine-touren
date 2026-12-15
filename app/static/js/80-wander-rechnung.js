/* =====================  3.112.0 Touren (Wandern, Rad, andere): Rechnung für die Tagesübersicht (GPX lesen, Tage, Pausen, Etappen, Gipfel, Tempo, Steigung)  =====================
   Reine Logik ohne Browser-Abhängigkeit: läuft in der Seite (window.WanderRechnung) und unter Node (tests/test_wander_3112.py). Sie ist so geschrieben, dass sie unverändert in „Mein Tourentagebuch“ übernommen werden kann
   (keine DOM-Zugriffe, keine Abhängigkeit von anderen Dateien). Ein Fix ist {t (ms, Unix), lat, lon, alt (m), v (m/s, nur wenn die Uhr eine Geschwindigkeit mitschreibt), hr}.
   Wörter wie im Leitfaden (Regel 42): Etappe, Pause, Tag, Strecke (gelaufener oder gefahrener Weg), Aufstieg, Abstieg, Dauer (gesamt), Bewegungszeit (ohne Halte), Steigung (Prozent, bergab negativ),
   Geschwindigkeit (Messwert km/h), Höchster Punkt, Gipfel. Alles Ausgewertete ist eine Schätzung aus den GPS-Daten.

   Verfahren:
   1. Bereinigen: GPS-Sprünge (mehr als 50 m/s) und Punkte mit gleicher oder früherer Zeit fallen weg.
   2. Glätten: Lage (Mittel ±5 s), Höhe (Median über 5, dann Mittel ±10 s), Geschwindigkeit aus der Sehne ±15 s. Fenster enden vor einer Lücke (mehr als 5 min ohne Punkt), nie quer darüber.
   3. Halte: unter 0,3 m/s gilt als Stand. Ein Halt von mindestens 10 min im Umkreis von 100 m ist eine Pause (teilt die Etappen), 2 bis 10 min eine Rast (bleibt in der Etappe, zählt aber nicht zur
      Bewegungszeit); ab 5 h Stand oder Lücke beginnt ein neuer Tag (Nacht, Mehrtagestour). Eine Lücke ohne Ortswechsel zählt als Stand (automatische Pause der Uhr).
   4. Etappen: ein Tag wird an seinen Pausen in Etappen geteilt; zusätzlich schneiden Gipfel (Erhebung von mindestens 100 m bei Fuß, 200 m bei Rad) und der Wendepunkt einer Hin-und-zurück-Tour,
      jedoch nur, wenn jedes Stück mindestens 10 min und 800 m (Rad: 15 min und 3 km) lang ist; höchstens 12 Etappen (Pausen schneiden immer, die stärksten Gipfel zuerst).
   5. Je Etappe: Strecke, Dauer, Bewegungszeit, Aufstieg/Abstieg (Totband 3 m), Höhe, Geschwindigkeit, Steigung (über Stücke von 100 m Strecke, über 80 % gilt als Messfehler).
   Die Zahlen gehen auf: Summe der Etappen + Pausen + Zwischenstücke = Tour (Strecke, Aufstieg, Abstieg).

   Ergebnis von analyze(fixes) (zur Übertragung ins Tagebuch; alle Felder JSON-fähig außer den Feldern je Punkt, die als Typed Arrays vorliegen und mit Array.from kopiert werden können):
   {art: "fuss" | "rad" | "schnell", n, startIdx, endeIdx, fixes, t[], alt[] (geglättet, m), cum[] (Strecke m), vKmh[] (km/h), steig[] (Prozent), kindIdx[] (0 Etappe, 2 Pause, 3 sonst), etNr[] (Etappennummer, 0 = keine), tagNr[],
    tage: [{nr, a, e, t0, t1, dauerS, bewegS, streckeM, aufM, abM, etappen: [nr …]}],
    etappen: [{nr, tag, a, e, t0, t1, dauerS, bewegS, streckeM, aufM, abM, hStart, hEnde, hMax, hMin, vAvgKmh, vMaxKmh, steigMaxPct, gefMaxPct, anfang, ende, pauseDanachS}]  (anfang/ende: "start" | "pause" | "gipfel" | "wende" | "tag" | "ziel"),
    pausen: [{nr, tag, a, e, t0, t1, dauerS}], gipfel: [{i, h, prom, hoechst}], skalen: {tempo: [3 Schwellen km/h oder 4], hoehe: [4 Schwellen m], steig: [-25, -8, 8, 25]},
    summary: {streckeM, aufM, abM, dauerS, bewegS, pauseS, hoechstM, hoechstIdx, tiefstM, vAvgKmh, vMaxKmh, etappenAnzahl, pausenAnzahl, tage, luecken, mitGeschwindigkeit}}. */
(function (root) {
  "use strict";
  const RAD = Math.PI / 180,
    R = 6371000;

  /* ---------- Schwellen ---------- */
  const C = {
    SPRUNG_MS: 50, // m/s: schneller als das ist ein GPS-Sprung
    LUECKE_S: 300, // s: mehr Abstand zwischen zwei Punkten ist eine Lücke
    POS_S: 5, // ± s: Mittel der Lage
    ALT_S: 10, // ± s: Mittel der Höhe (nach dem Median über 5 Punkte)
    HOR_S: 15, // ± s: Sehne für die Geschwindigkeit
    SPITZE_S: 5, // ± s: Sehne für die Höchstgeschwindigkeit
    STAND_MS: 0.3, // m/s: darunter ist es Stand
    RAST_MIN_S: 120, // Halt, ab dem es eine Rast ist
    PAUSE_MIN_S: 600, // Halt, ab dem es eine Pause ist (teilt die Etappen)
    PAUSE_RADIUS_M: 100, // ein Halt bleibt in diesem Umkreis seines Mittelpunkts
    NACHT_S: 5 * 3600, // ab so langem Stand oder so langer Lücke beginnt ein neuer Tag
    TOTBAND_M: 3, // Höhenänderung, ab der Aufstieg bzw. Abstieg gezählt wird
    GIPFEL_PROM_M: {fuss: 100, rad: 200, schnell: 300}, // Erhebung über den tiefsten Sattel zum nächsten höheren Punkt
    ETAPPE_MIN_S: {fuss: 600, rad: 900, schnell: 900}, // kürzeste Etappe, die ein Gipfel oder Wendepunkt abtrennen darf
    ETAPPE_MIN_M: {fuss: 800, rad: 3000, schnell: 5000},
    ETAPPEN_MAX: 12, // so viele Etappen höchstens durch Gipfel und Wendepunkte (Pausen teilen immer)
    SPLITTER_S: 180, // eine Etappe zwischen zwei Pausen unter 3 min und 150 m zählt nicht
    SPLITTER_M: 150,
    WENDE_MIN_M: 1500, // Entfernung des Wendepunkts vom Start (Luftlinie)
    WENDE_REST: 0.35, // am Ende höchstens dieser Anteil davon vom Start entfernt
    GEF_FENSTER_M: 100, // Strecke, über die die Steigung gemessen wird
    GEF_MAX: 80, // Prozent: mehr ist ein Messfehler und zählt nicht
    STEIG_STUFEN: [-25, -8, 8, 25], // Prozent: steil bergab, bergab, flach, bergauf, steil bergauf
    MIN_DAUER_S: 120,
    MIN_STRECKE_M: 300,
    MIN_PUNKTE: 10,
    KLASSE_MIN_M: 80, // Läufe gleicher Farbklasse unter dieser Strecke oder Dauer werden dem Nachbarn zugeschlagen (nur Darstellung)
    KLASSE_MIN_S: 30,
    GIPFEL_ANZ: 5, // so viele Gipfelmarken höchstens (ohne den höchsten Punkt)
  };

  const distanceM = (lat1, lon1, lat2, lon2) => {
    const dLat = (lat2 - lat1) * RAD,
      dLon = (lon2 - lon1) * RAD,
      a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * RAD) * Math.cos(lat2 * RAD) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
  };

  /* 3.112.1 (MT-12): Trackpunkte in linearer Zeit lesen (die frühere Regex brauchte bei vielen „<trkpt“ ohne Schluss quadratische Zeit: 1,8 MB ≈ 44 s). Gleiche Treffer:
     <trkpt …/> (ohne Inhalt) oder <trkpt …>Inhalt</trkpt>; ohne „>“ oder ohne Schluss-Tag endet die Suche. */
  function trkptBloecke(text) {
    const out = [];
    let pos = 0;
    for (;;) {
      const a = text.indexOf("<trkpt", pos);
      if (a < 0) break;
      const h = a + 6,
        c = text.charCodeAt(h);
      if ((c >= 48 && c <= 57) || (c >= 65 && c <= 90) || c === 95 || (c >= 97 && c <= 122)) {
        pos = h;
        continue;
      }
      const g = text.indexOf(">", h);
      if (g < 0) break;
      if (g > h && text.charCodeAt(g - 1) === 47) {
        out.push({attrs: text.slice(h, g - 1), body: ""});
        pos = g + 1;
        continue;
      }
      const e = text.indexOf("</trkpt>", g + 1);
      if (e < 0) break;
      out.push({attrs: text.slice(h, g), body: text.slice(g + 1, e)});
      pos = e + 8;
    }
    return out;
  }

  /* ---------- GPX lesen (Zeit Pflicht, fehlende Höhe = zuletzt bekannte; Geschwindigkeit und Puls aus den Erweiterungen) ---------- */
  function parseGpx(text) {
    const raw = [];
    let punkte = 0,
      ohneZeit = 0,
      ohneHoehe = 0;
    for (const m of trkptBloecke(text)) {
      punkte++;
      const attrs = m.attrs,
        body = m.body,
        la = /lat\s*=\s*["']([-+0-9.eE]+)["']/.exec(attrs),
        lo = /lon\s*=\s*["']([-+0-9.eE]+)["']/.exec(attrs);
      if (!la || !lo) continue;
      if (!(Math.abs(+la[1]) <= 90 && Math.abs(+lo[1]) <= 180)) continue; // NaN, Unendlich und Werte außerhalb des Bereichs (MT-12)
      const tm = /<time>\s*([^<\s]+)\s*<\/time>/.exec(body),
        t = tm ? Date.parse(tm[1]) : NaN;
      if (Number.isNaN(t)) {
        ohneZeit++;
        continue;
      }
      const el0 = /<ele>\s*([-+0-9.eE]+)\s*<\/ele>/.exec(body),
        el = el0 && Number.isFinite(+el0[1]) ? el0 : null;
      if (!el) ohneHoehe++;
      const sp = /<(?:[\w-]+:)?speed>\s*([-+0-9.eE]+)\s*<\/(?:[\w-]+:)?speed>/.exec(body),
        hr = /<(?:[\w-]+:)?hr>\s*(\d+)\s*<\/(?:[\w-]+:)?hr>/.exec(body),
        f = {t, lat: +la[1], lon: +lo[1], alt: el ? +el[1] : null};
      if (sp && Number.isFinite(+sp[1]) && +sp[1] >= 0 && +sp[1] < 100) f.v = +sp[1];
      if (hr) f.hr = +hr[1];
      raw.push(f);
    }
    const fixes = [];
    let last = null;
    for (const f of raw) {
      if (f.alt === null) {
        if (last === null) continue;
        f.alt = last;
      }
      last = f.alt;
      if (fixes.length && f.t <= fixes[fixes.length - 1].t) continue;
      fixes.push(f);
    }
    return {fixes, punkte, ohneZeit, ohneHoehe};
  }

  /* Reicht die Datei? {ok: true} oder {ok: false, grund} mit grund = keine-zeit | keine-hoehe | zu-wenig | zu-kurz */
  function pruefe(p) {
    if (!p || !p.punkte) return {ok: false, grund: "zu-wenig"};
    if (p.ohneZeit && p.ohneZeit >= p.punkte * 0.5) return {ok: false, grund: "keine-zeit"};
    if (p.ohneHoehe && p.ohneHoehe >= p.punkte * 0.9) return {ok: false, grund: "keine-hoehe"};
    const f = p.fixes;
    if (f.length < C.MIN_PUNKTE) return {ok: false, grund: "zu-wenig"};
    let weg = 0;
    for (let i = 1; i < f.length; i++) weg += distanceM(f[i - 1].lat, f[i - 1].lon, f[i].lat, f[i].lon);
    if ((f[f.length - 1].t - f[0].t) / 1000 < C.MIN_DAUER_S || weg < C.MIN_STRECKE_M) return {ok: false, grund: "zu-kurz"};
    return {ok: true};
  }

  function bereinige(fixes) {
    const out = [];
    for (const f of fixes) {
      const l = out[out.length - 1];
      if (l) {
        const dt = (f.t - l.t) / 1000;
        if (dt <= 0) continue;
        if (distanceM(l.lat, l.lon, f.lat, f.lon) / dt > C.SPRUNG_MS) continue;
      }
      out.push(f);
    }
    return out;
  }

  const median5 = (a, i) => {
    const w = [];
    for (let k = Math.max(0, i - 2); k <= Math.min(a.length - 1, i + 2); k++) w.push(a[k]);
    w.sort((x, y) => x - y);
    return w[w.length >> 1];
  };
  const quantil = (arr, q) => {
    if (!arr.length) return 0;
    const s = arr.slice().sort((x, y) => x - y);
    return s[Math.min(s.length - 1, Math.floor(q * s.length))];
  };

  /* Schöne Rundungen für die Stufen der Färbung */
  const rund = (v, schritt) => Math.round(v / schritt) * schritt;
  function tempoStufen(art) {
    return art === "fuss" ? [2, 3.5, 5, 7] : art === "rad" ? [10, 18, 26, 36] : [20, 40, 70, 100];
  }
  function hoehenStufen(mn, mx) {
    const sp = Math.max(1, mx - mn),
      sch = sp > 1500 ? 250 : sp > 600 ? 100 : sp > 250 ? 50 : sp > 100 ? 20 : sp > 40 ? 10 : 5,
      o = [];
    for (let k = 1; k <= 4; k++) o.push(rund(mn + (sp * k) / 5, sch));
    for (let k = 1; k < 4; k++) if (o[k] <= o[k - 1]) o[k] = o[k - 1] + sch;
    return o;
  }

  /* Gipfel: Erhebung (Prominenz) je lokalem Hochpunkt der geglätteten Höhe in [i0, i1]; Rückgabe [{i, h, prom}] */
  function gipfelSuche(alt, i0, i1, minProm) {
    const len = i1 - i0 + 1;
    if (len < 5) return [];
    const stp = Math.max(1, Math.ceil(len / 700)),
      idx = [];
    for (let i = i0; i <= i1; i += stp) idx.push(i);
    if (idx[idx.length - 1] !== i1) idx.push(i1);
    const v = idx.map(i => alt[i]),
      m = v.length,
      out = [];
    for (let k = 1; k < m - 1; k++) {
      if (!(v[k] >= v[k - 1] && v[k] > v[k + 1])) continue;
      let lMin = v[k],
        rMin = v[k];
      for (let j = k - 1; j >= 0 && v[j] <= v[k]; j--) lMin = Math.min(lMin, v[j]);
      for (let j = k + 1; j < m && v[j] <= v[k]; j++) rMin = Math.min(rMin, v[j]);
      const prom = v[k] - Math.max(lMin, rMin);
      if (prom >= minProm) out.push({i: idx[k], h: v[k], prom});
    }
    // Hochebenen: mehrere gleich hohe Punkte hintereinander zählen einmal (der erste)
    const res = [];
    for (const g of out) {
      const l = res[res.length - 1];
      if (l && Math.abs(l.h - g.h) < 0.5 && g.i - l.i < stp * 4) continue;
      res.push(g);
    }
    return res;
  }

  /* ---------- Auswertung ---------- */
  function analyze(fixes0) {
    const fixes = bereinige(fixes0),
      n = fixes.length;
    if (n < 2) throw new Error("Zu wenige Punkte");
    const t = new Float64Array(n),
      lat0 = fixes[0].lat,
      lon0 = fixes[0].lon,
      kx = RAD * R * Math.cos(lat0 * RAD),
      ky = RAD * R,
      X0 = new Float64Array(n),
      Y0 = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      t[i] = fixes[i].t;
      X0[i] = (fixes[i].lon - lon0) * kx;
      Y0[i] = (fixes[i].lat - lat0) * ky;
    }
    const fenster = (i, w) => {
      let lo = i,
        hi = i;
      while (lo > 0 && t[i] - t[lo - 1] <= w * 1000 && t[lo] - t[lo - 1] <= C.LUECKE_S * 1000) lo--;
      while (hi < n - 1 && t[hi + 1] - t[i] <= w * 1000 && t[hi + 1] - t[hi] <= C.LUECKE_S * 1000) hi++;
      if (lo === i && i > 0 && t[i] - t[i - 1] <= C.LUECKE_S * 1000) lo = i - 1; // dünne Aufzeichnung: wenigstens ein Nachbar, solange keine Lücke dazwischen liegt
      if (hi === i && i < n - 1 && t[i + 1] - t[i] <= C.LUECKE_S * 1000) hi = i + 1;
      return [lo, hi];
    };
    const mittel = (arr, w) => {
      const pm = new Float64Array(n + 1),
        o = new Float64Array(n);
      for (let i = 0; i < n; i++) pm[i + 1] = pm[i] + arr[i];
      for (let i = 0; i < n; i++) {
        const [lo, hi] = fenster(i, w);
        o[i] = (pm[hi + 1] - pm[lo]) / (hi - lo + 1);
      }
      return o;
    };
    const X = mittel(X0, C.POS_S),
      Y = mittel(Y0, C.POS_S);
    const altRoh = fixes.map(f => f.alt),
      med = new Float64Array(n);
    for (let i = 0; i < n; i++) med[i] = median5(altRoh, i);
    const alt = mittel(med, C.ALT_S);

    const dt = new Float64Array(n),
      step = new Float64Array(n);
    let luecken = 0;
    for (let i = 1; i < n; i++) {
      dt[i] = (t[i] - t[i - 1]) / 1000;
      step[i] = Math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1]);
      if (dt[i] > C.LUECKE_S) luecken++;
    }
    const sehne = (i, w) => {
      const [lo, hi] = fenster(i, w);
      return hi > lo ? Math.hypot(X[hi] - X[lo], Y[hi] - Y[lo]) / ((t[hi] - t[lo]) / 1000) : 0;
    };
    const mitV = fixes.filter(f => f.v != null).length >= n * 0.9;
    const vMess = new Float64Array(n);
    if (mitV) {
      const pv = new Float64Array(n + 1);
      for (let i = 0; i < n; i++) pv[i + 1] = pv[i] + (fixes[i].v != null ? fixes[i].v : 0);
      for (let i = 0; i < n; i++) {
        const [lo, hi] = fenster(i, 2);
        vMess[i] = (pv[hi + 1] - pv[lo]) / (hi - lo + 1);
      }
    }
    const vh = new Float64Array(n),
      vSp = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      vh[i] = sehne(i, C.HOR_S);
      vSp[i] = mitV ? vMess[i] : sehne(i, C.SPITZE_S);
    }

    /* ---- Stand ---- */
    const still = new Uint8Array(n);
    for (let i = 0; i < n; i++) still[i] = vh[i] < C.STAND_MS ? 1 : 0;
    for (let i = 1; i < n; i++)
      if (dt[i] > C.LUECKE_S) {
        const s = step[i] / dt[i] < C.STAND_MS ? 1 : 0; // Lücke ohne Ortswechsel: Stand (Uhr pausiert); mit Ortswechsel: Bewegung
        still[i - 1] = still[i] = s;
      }
    /* Strecke und Bewegungszeit */
    const cum = new Float64Array(n);
    for (let i = 1; i < n; i++) cum[i] = cum[i - 1] + (dt[i] > C.LUECKE_S || !still[i] ? step[i] : 0);
    /* Aufstieg und Abstieg mit Totband (Zuwachs wird dem Punkt zugeschrieben, an dem die Schwelle fällt) */
    const auf = new Float32Array(n),
      ab = new Float32Array(n);
    {
      let ref = alt[0];
      for (let i = 1; i < n; i++) {
        const d = alt[i] - ref;
        if (d >= C.TOTBAND_M) {
          auf[i] = d;
          ref = alt[i];
        } else if (d <= -C.TOTBAND_M) {
          ab[i] = -d;
          ref = alt[i];
        }
      }
    }
    /* Steigung je Punkt über Stücke von GEF_FENSTER_M Strecke (±50 m) */
    const steig = new Float32Array(n);
    {
      let lo = 0,
        hi = 0;
      for (let i = 0; i < n; i++) {
        while (lo < i && cum[i] - cum[lo] > C.GEF_FENSTER_M / 2) lo++;
        if (hi < i) hi = i;
        while (hi < n - 1 && cum[hi] - cum[i] < C.GEF_FENSTER_M / 2) hi++;
        const L = cum[hi] - cum[lo];
        if (L >= C.GEF_FENSTER_M * 0.6) {
          const g = ((alt[hi] - alt[lo]) / L) * 100;
          steig[i] = Math.abs(g) > C.GEF_MAX ? 0 : g;
        }
      }
    }

    /* ---- Art der Tour (nach dem Tempo in Bewegung) ---- */
    const vb = [];
    for (let i = 0; i < n; i++) if (!still[i]) vb.push(vh[i]);
    const v75 = quantil(vb, 0.75),
      art = v75 < 3.6 ? "fuss" : v75 < 11 ? "rad" : "schnell";

    /* ---- Läufe von Stand: Rast, Pause, Nacht ---- */
    const halte = [];
    for (let i = 0; i < n; ) {
      if (!still[i]) {
        i++;
        continue;
      }
      let j = i;
      while (j + 1 < n && still[j + 1]) j++;
      const ts = i > 0 && dt[i] > C.LUECKE_S ? t[i - 1] : t[i],
        dauer = (t[j] - ts) / 1000;
      let sx = 0,
        sy = 0;
      for (let k = i; k <= j; k++) {
        sx += X[k];
        sy += Y[k];
      }
      sx /= j - i + 1;
      sy /= j - i + 1;
      let rr = 0;
      for (let k = i; k <= j; k++) rr = Math.max(rr, Math.hypot(X[k] - sx, Y[k] - sy));
      if (dauer >= C.RAST_MIN_S && rr <= C.PAUSE_RADIUS_M) halte.push({a: i, b: j, dauer, art: dauer >= C.NACHT_S ? "nacht" : dauer >= C.PAUSE_MIN_S ? "pause" : "rast"});
      i = j + 1;
    }
    // lange Lücken mit Ortswechsel (Aufzeichnung über Nacht aus): neuer Tag zwischen i−1 und i
    const naechte = []; // {a, b}: Indizes, die zur Nacht gehören (a..b); bei einer Lücke a = i, b = i − 1 (leer)
    for (const h of halte) if (h.art === "nacht") naechte.push({a: h.a, b: h.b});
    for (let i = 1; i < n; i++) if (dt[i] >= C.NACHT_S && !naechte.some(h => h.a <= i && h.b >= i - 1)) naechte.push({a: i, b: i - 1});
    naechte.sort((p, q) => p.a - q.a);

    /* ---- Tage ---- */
    const tage = [];
    {
      let s = 0;
      const stuecke = [];
      for (const h of naechte) {
        stuecke.push([s, h.a - 1]);
        s = h.b + 1;
      }
      stuecke.push([s, n - 1]);
      for (const [a0, e0] of stuecke) {
        let a = a0,
          e = e0;
        while (a < e && still[a]) a++; // führender und endender Stand gehört nicht zum Tag
        while (e > a && still[e]) e--;
        if (e - a < 2 || cum[e] - cum[a] < 50) continue;
        tage.push({nr: tage.length + 1, a, e});
      }
    }
    if (!tage.length) tage.push({nr: 1, a: 0, e: n - 1});

    /* ---- Gipfel (je Tag) ---- */
    const promMin = C.GIPFEL_PROM_M[art];
    const gipfelRoh = [];
    for (const d of tage) for (const g of gipfelSuche(alt, d.a, d.e, promMin)) gipfelRoh.push(Object.assign(g, {tag: d.nr}));

    /* ---- Etappen: erst an den Pausen, dann Gipfel und Wendepunkte ---- */
    const pausenRoh = halte.filter(h => h.art === "pause");
    const stuecke = []; // {tag, a, e, anfang, ende}
    const pausen = [];
    for (const d of tage) {
      const hier = pausenRoh.filter(h => h.a > d.a && h.b < d.e);
      let s = d.a,
        anf = "start";
      if (d.nr > 1) anf = "tag";
      for (const h of hier) {
        // Etappe endet an der ersten Stand-Stelle, die nächste beginnt an der letzten
        stuecke.push({tag: d.nr, a: s, e: h.a, anfang: anf, ende: "pause"});
        pausen.push({tag: d.nr, a: h.a, e: h.b, t0: t[h.a], t1: t[h.b], dauerS: h.dauer});
        s = h.b;
        anf = "pause";
      }
      stuecke.push({tag: d.nr, a: s, e: d.e, anfang: anf, ende: d.nr < tage.length ? "tag" : "ziel"});
    }
    // winzige Stücke zwischen zwei Pausen fallen weg
    const klein = s => (t[s.e] - t[s.a]) / 1000 < C.SPLITTER_S && cum[s.e] - cum[s.a] < C.SPLITTER_M && s.anfang === "pause" && s.ende === "pause";
    for (let k = stuecke.length - 1; k >= 0; k--) if (klein(stuecke[k])) stuecke.splice(k, 1);

    /* Schnitte durch Gipfel und Wendepunkte (die stärksten zuerst, Mindestlängen, Höchstzahl) */
    const minS = C.ETAPPE_MIN_S[art],
      minM = C.ETAPPE_MIN_M[art];
    const kand = [];
    for (const g of gipfelRoh) kand.push({i: g.i, art: "gipfel", stark: g.prom, tag: g.tag});
    for (const d of tage) {
      // Wendepunkt: am weitesten vom Start entfernt, wenn der Tag dorthin und zurück führt
      let best = -1,
        bd = 0;
      for (let i = d.a; i <= d.e; i++) {
        const q = Math.hypot(X[i] - X[d.a], Y[i] - Y[d.a]);
        if (q > bd) {
          bd = q;
          best = i;
        }
      }
      const rest = Math.hypot(X[d.e] - X[d.a], Y[d.e] - Y[d.a]);
      if (best > 0 && bd >= C.WENDE_MIN_M && rest <= C.WENDE_REST * bd && cum[best] - cum[d.a] > 0.3 * (cum[d.e] - cum[d.a]) && cum[d.e] - cum[best] > 0.3 * (cum[d.e] - cum[d.a])) {
        const nah = gipfelRoh.some(g => g.tag === d.nr && Math.abs(cum[g.i] - cum[best]) < 0.08 * (cum[d.e] - cum[d.a]));
        if (!nah) kand.push({i: best, art: "wende", stark: 150, tag: d.nr});
      }
    }
    kand.sort((p, q) => q.stark - p.stark);
    const imStueck = (s, i) => i > s.a && i < s.e;
    const passt = (s, i) => (t[i] - t[s.a]) / 1000 >= minS && (t[s.e] - t[i]) / 1000 >= minS && cum[i] - cum[s.a] >= minM && cum[s.e] - cum[i] >= minM;
    for (const c of kand) {
      if (stuecke.length >= C.ETAPPEN_MAX) break;
      const k = stuecke.findIndex(s => s.tag === c.tag && imStueck(s, c.i));
      if (k < 0) continue;
      const s = stuecke[k];
      if (!passt(s, c.i)) continue;
      stuecke.splice(k, 1, {tag: s.tag, a: s.a, e: c.i, anfang: s.anfang, ende: c.art}, {tag: s.tag, a: c.i, e: s.e, anfang: c.art, ende: s.ende});
    }
    stuecke.sort((p, q) => p.a - q.a);
    if (!stuecke.length) stuecke.push({tag: 1, a: tage[0].a, e: tage[tage.length - 1].e, anfang: "start", ende: "ziel"});

    /* ---- je Punkt: Art, Etappe, Tag ---- */
    const kindIdx = new Uint8Array(n).fill(3),
      etNr = new Uint16Array(n),
      tagNr = new Uint8Array(n);
    stuecke.forEach((s, k) => {
      for (let i = s.a; i <= s.e; i++) {
        kindIdx[i] = 0;
        etNr[i] = k + 1;
        tagNr[i] = s.tag;
      }
    });
    pausen.sort((p, q) => p.a - q.a);
    pausen.forEach((p, k) => {
      p.nr = k + 1;
      for (let i = p.a + 1; i < p.e; i++) {
        kindIdx[i] = 2;
        etNr[i] = 0;
      }
    });
    for (const d of tage) for (let i = d.a; i <= d.e; i++) if (!tagNr[i]) tagNr[i] = d.nr;

    /* ---- je Etappe rechnen ---- */
    const summe = (arr, a, e) => {
      let s = 0;
      for (let i = a + 1; i <= e; i++) s += arr[i];
      return s;
    };
    const etappen = stuecke.map((s, k) => {
      let bew = 0,
        hMax = -1e9,
        hMin = 1e9,
        vMax = 0,
        stM = 0,
        gefM = 0;
      for (let i = s.a; i <= s.e; i++) {
        if (i > s.a && dt[i] <= C.LUECKE_S && !still[i]) bew += dt[i];
        hMax = Math.max(hMax, alt[i]);
        hMin = Math.min(hMin, alt[i]);
        vMax = Math.max(vMax, vSp[i]);
        if (steig[i] > stM) stM = steig[i];
        if (-steig[i] > gefM) gefM = -steig[i];
      }
      const dauer = (t[s.e] - t[s.a]) / 1000,
        str = cum[s.e] - cum[s.a],
        nach = pausen.find(p => p.a === s.e);
      return {
        nr: k + 1,
        tag: s.tag,
        a: s.a,
        e: s.e,
        t0: t[s.a],
        t1: t[s.e],
        dauerS: dauer,
        bewegS: bew,
        streckeM: str,
        aufM: summe(auf, s.a, s.e),
        abM: summe(ab, s.a, s.e),
        hStart: alt[s.a],
        hEnde: alt[s.e],
        hMax,
        hMin,
        vAvgKmh: bew > 0 ? (str / bew) * 3.6 : 0,
        vMaxKmh: vMax * 3.6,
        steigMaxPct: stM,
        gefMaxPct: gefM,
        anfang: s.anfang,
        ende: s.ende,
        pauseDanachS: nach ? nach.dauerS : 0,
      };
    });
    // Tage zusammenfassen
    for (const d of tage) {
      const es = etappen.filter(e => e.tag === d.nr);
      d.etappen = es.map(e => e.nr);
      d.t0 = t[d.a];
      d.t1 = t[d.e];
      d.dauerS = (d.t1 - d.t0) / 1000;
      d.streckeM = es.reduce((s, e) => s + e.streckeM, 0);
      d.aufM = summe(auf, d.a, d.e);
      d.abM = summe(ab, d.a, d.e);
      d.bewegS = es.reduce((s, e) => s + e.bewegS, 0);
    }
    const startIdx = etappen[0].a,
      endeIdx = etappen[etappen.length - 1].e;

    /* Gipfelmarken: der höchste Punkt, dazu die stärksten weiteren Gipfel (mindestens 500 m Strecke Abstand) */
    let hoechstIdx = startIdx;
    for (let i = startIdx; i <= endeIdx; i++) if (alt[i] > alt[hoechstIdx]) hoechstIdx = i;
    const gipfel = [{i: hoechstIdx, h: alt[hoechstIdx], prom: 0, hoechst: true}];
    for (const g of gipfelRoh.slice().sort((p, q) => q.prom - p.prom)) {
      if (gipfel.length > C.GIPFEL_ANZ) break;
      if (g.i < startIdx || g.i > endeIdx) continue;
      if (gipfel.some(o => Math.abs(cum[o.i] - cum[g.i]) < 500)) {
        const o = gipfel.find(o => Math.abs(cum[o.i] - cum[g.i]) < 500);
        if (o.hoechst) o.prom = Math.max(o.prom, g.prom);
        continue;
      }
      gipfel.push({i: g.i, h: g.h, prom: g.prom, hoechst: false});
    }
    gipfel.sort((p, q) => p.i - q.i);

    /* ---- Zeit in Bewegung, Halte, Summen ---- */
    let bewegS = 0,
      vMaxAll = 0,
      tiefst = 1e9;
    for (let i = startIdx + 1; i <= endeIdx; i++) if (dt[i] <= C.LUECKE_S && !still[i]) bewegS += dt[i];
    for (let i = startIdx; i <= endeIdx; i++) {
      vMaxAll = Math.max(vMaxAll, vSp[i]);
      tiefst = Math.min(tiefst, alt[i]);
    }
    const dauerS = tage.reduce((s, d) => s + d.dauerS, 0),
      streckeM = etappen.reduce((s, e) => s + e.streckeM, 0),
      pauseS = pausen.reduce((s, p) => s + p.dauerS, 0);
    /* Aktive Zeit bis Punkt i (ohne Nächte), für die Färbung nach Tageszeit */
    const tAkt = new Float64Array(n);
    for (let i = 1; i < n; i++) tAkt[i] = tAkt[i - 1] + (dt[i] >= C.NACHT_S ? 0 : dt[i]);
    let mnA = 1e9,
      mxA = -1e9;
    for (let i = startIdx; i <= endeIdx; i++) {
      mnA = Math.min(mnA, alt[i]);
      mxA = Math.max(mxA, alt[i]);
    }
    const vKmh = new Float32Array(n);
    for (let i = 0; i < n; i++) vKmh[i] = vh[i] * 3.6;
    return {
      art,
      n,
      startIdx,
      endeIdx,
      fixes,
      t,
      alt,
      cum,
      vKmh,
      steig,
      tAkt,
      kindIdx,
      etNr,
      tagNr,
      tage,
      etappen,
      pausen,
      gipfel,
      skalen: {tempo: tempoStufen(art), hoehe: hoehenStufen(mnA, mxA), steig: C.STEIG_STUFEN.slice()},
      summary: {
        streckeM,
        aufM: etappen.reduce((s, e) => s + e.aufM, 0),
        abM: etappen.reduce((s, e) => s + e.abM, 0),
        dauerS,
        bewegS,
        pauseS,
        hoechstM: alt[hoechstIdx],
        hoechstIdx,
        tiefstM: tiefst,
        vAvgKmh: bewegS > 0 ? (streckeM / bewegS) * 3.6 : 0,
        vMaxKmh: vMaxAll * 3.6,
        etappenAnzahl: etappen.length,
        pausenAnzahl: pausen.length,
        tage: tage.length,
        luecken: luecken,
        mitGeschwindigkeit: mitV,
      },
    };
  }

  /* ---------- Färbung ---------- */
  const MODI = ["tempo", "steigung", "hoehe", "zeit"];
  const FARBEN = {
    tempo: ["#2f6fe0", "#10a0a0", "#f2b600", "#f07a00", "#d62f4f"],
    steigung: ["#1f4fb8", "#5aa9ea", "#9aa3ad", "#f29e1c", "#d02a2a"],
    hoehe: ["#2b6cb0", "#6a4fc4", "#b13fb0", "#e8590c", "#f2b600"],
    zeit: ["#e8890c", "#d6336c", "#8e44ad", "#2b6cb0", "#0b7a75"],
  };
  const FARBE_ZW = "#aab2bd",
    BREITE = {tempo: [3.4, 3.9, 4.4, 5, 5.6], steigung: [5.2, 4, 3.4, 4, 5.2], hoehe: [4.4, 4.4, 4.4, 4.4, 4.4], zeit: [4.4, 4.4, 4.4, 4.4, 4.4]};
  const stufe = (v, s) => {
    let k = 0;
    while (k < s.length && v >= s[k]) k++;
    return k;
  };
  /* Kurze Läufe gleicher Klasse (unter 80 m Strecke oder 30 s) werden dem Nachbarn zugeschlagen, damit die Linie nicht flimmert (eine Geschwindigkeit nahe an einer Stufengrenze wechselt sonst ständig die Farbe) */
  function klassenGlatt(a, cls) {
    const n = a.n;
    for (let i0 = 0; i0 < n; ) {
      if (a.kindIdx[i0] !== 0) {
        i0++;
        continue;
      }
      let i1 = i0;
      while (i1 + 1 < n && a.kindIdx[i1 + 1] === 0) i1++;
      let runs = [];
      for (let i = i0; i <= i1; ) {
        let j = i;
        while (j + 1 <= i1 && cls[j + 1] === cls[i]) j++;
        runs.push({a: i, b: j, c: cls[i]});
        i = j + 1;
      }
      const kurz = r => a.cum[Math.min(i1, r.b + 1)] - a.cum[r.a] < C.KLASSE_MIN_M || (a.t[Math.min(i1, r.b + 1)] - a.t[r.a]) / 1000 < C.KLASSE_MIN_S;
      for (let guard = 0; guard < 100000 && runs.length > 1; guard++) {
        let k = -1,
          best = 1e18;
        for (let q = 0; q < runs.length; q++) {
          if (!kurz(runs[q])) continue;
          const len = a.cum[Math.min(i1, runs[q].b + 1)] - a.cum[runs[q].a];
          if (len < best) {
            best = len;
            k = q;
          }
        }
        if (k < 0) break;
        const r = runs[k],
          l = runs[k - 1],
          rr = runs[k + 1];
        let ziel;
        if (l && rr) ziel = Math.abs(l.c - r.c) !== Math.abs(rr.c - r.c) ? (Math.abs(l.c - r.c) < Math.abs(rr.c - r.c) ? l : rr) : l.b - l.a >= rr.b - rr.a ? l : rr;
        else ziel = l || rr;
        for (let i = r.a; i <= r.b; i++) cls[i] = ziel.c;
        if (ziel === l) l.b = r.b;
        else rr.a = r.a;
        runs.splice(k, 1);
        // gleiche Nachbarn verschmelzen
        for (let q = Math.max(0, k - 1); q < Math.min(runs.length - 1, k + 1); q++)
          if (runs[q].c === runs[q + 1].c) {
            runs[q].b = runs[q + 1].b;
            runs.splice(q + 1, 1);
            q--;
          }
      }
      i0 = i1 + 1;
    }
  }

  /* Spur für die 3D-Ansicht (hooks.spur): Klasse je Punkt, Farben, Breiten; die letzte Klasse ist das Zwischenstück (Pause, Nacht). Die Klasse „lift“ gibt es hier nicht (−1). */
  function spur(a, modus) {
    if (!MODI.includes(modus)) modus = "tempo";
    const n = a.n,
      cls = new Uint8Array(n),
      ZW = 5,
      t0 = a.tAkt[a.startIdx],
      dt = Math.max(1, a.tAkt[a.endeIdx] - t0);
    for (let i = 0; i < n; i++) {
      if (a.kindIdx[i] !== 0) {
        cls[i] = ZW;
        continue;
      }
      cls[i] =
        modus === "tempo"
          ? stufe(a.vKmh[i], a.skalen.tempo)
          : modus === "steigung"
          ? stufe(a.steig[i], a.skalen.steig)
          : modus === "hoehe"
          ? stufe(a.alt[i], a.skalen.hoehe)
          : Math.max(0, Math.min(4, Math.floor(((a.tAkt[i] - t0) / dt) * 5)));
    }
    klassenGlatt(a, cls);
    return {modus, cls, farben: FARBEN[modus].concat([FARBE_ZW]), strich: [false, false, false, false, false, false], breite: BREITE[modus].concat([2]), halo: "rgba(255,255,255,.85)", lift: -1, zwischen: ZW};
  }

  /* Höhenprofil in höchstens max Spalten: {i, lo, hi, kind} */
  function profil(a, i0, i1, max) {
    const n = i1 - i0 + 1,
      stp = Math.max(1, Math.ceil(n / max)),
      out = [];
    for (let i = i0; i <= i1; i += stp) {
      const j = Math.min(i1, i + stp - 1);
      let lo = 1e9,
        hi = -1e9;
      for (let k = i; k <= j; k++) {
        lo = Math.min(lo, a.alt[k]);
        hi = Math.max(hi, a.alt[k]);
      }
      out.push({i, lo, hi, kind: a.kindIdx[i]});
    }
    return out;
  }

  /* Beschriftung der Stufen einer Färbung: [{farbe, von, bis}] (von/bis in der Einheit der Färbung, null = offen); Text setzt die Seite zusammen (Übersetzung) */
  function stufenListe(a, modus) {
    const s = modus === "tempo" ? a.skalen.tempo : modus === "steigung" ? a.skalen.steig : modus === "hoehe" ? a.skalen.hoehe : null;
    if (!s) return FARBEN.zeit.map((f, k) => ({farbe: f, von: null, bis: null, k}));
    return FARBEN[modus].map((f, k) => ({farbe: f, von: k ? s[k - 1] : null, bis: k < s.length ? s[k] : null, k}));
  }

  root.WanderRechnung = {C, distanceM, parseGpx, pruefe, bereinige, analyze, spur, profil, stufenListe, gipfelSuche, tempoStufen, hoehenStufen, MODI, FARBEN, FARBE_ZW, BREITE};
  if (typeof module !== "undefined" && module.exports) module.exports = root.WanderRechnung;
})(typeof window !== "undefined" ? window : globalThis);
