/* =====================  3.108.0 Ski Alpin: Rechnung (GPX lesen, Skitag in Abfahrten, Lifte, Pausen gliedern, Tempo, Gefälle, Tagesbilanz)  =====================
   Reine Logik ohne Browser-Abhängigkeit: läuft in der Seite (window.SkiRechnung) und unter Node (tests/test_ski_3108.py). Ein Fix ist {t (ms, Unix), lat, lon, alt (m), v (m/s, nur wenn die Uhr eine Geschwindigkeit
   mitschreibt), hr}. Wörter wie im Leitfaden (Regel 41): Abfahrt, Lift, Pause, Strecke (gefahrene Weglänge), Abstieg (Summe der Höhenverluste der Abfahrten), Aufstieg (im Lift),
   Gefälle (Prozent und Grad), Geschwindigkeit (Messwert km/h). Alles Ausgewertete ist eine Schätzung aus den GPS-Daten.

   Verfahren (jeder Schritt hat eine Schwelle in C, siehe unten):
   1. Bereinigen: GPS-Sprünge (mehr als 70 m/s zwischen zwei Punkten) fallen weg, Punkte mit gleicher oder früherer Zeit auch.
   2. Glätten: Höhe erst mit einem Median über 5 Punkte (Ausreißer), dann Mittel über ±3 s. Horizontale Geschwindigkeit aus der Sehne zwischen den Positionen bei t−3 s und t+3 s (Zittern im Stand
      fällt so weg), Steigrate aus der geglätteten Höhe bei t−8 s und t+8 s. Fenster enden vor einer Lücke (mehr als 60 s ohne Punkt), nie quer darüber.
   3. Beschriften je Punkt: Abfahrt (sinkt mit mindestens 0,35 m/s bei mindestens 2 m/s), Lift (steigt mit mindestens 0,3 m/s), Stand (unter 1 m/s und keine Höhenänderung), sonst Zwischenstück.
      Lücken: eine Lücke mit Höhengewinn ist Lift (Seilbahn im Tunnel, kein Empfang), mit Höhenverlust Abfahrt, sonst Pause (automatische Pause der Uhr).
   4. Läufe gleicher Beschriftung zusammenfassen und kurze Läufe der Umgebung zuschlagen (Hysterese, immer der kürzeste zuerst): ein Halt bis 60 s oder ein flaches Stück bis 180 s innerhalb einer Abfahrt,
      ein Gegenanstieg bis 60 s und 12 m innerhalb einer Abfahrt zerteilen sie nicht; ein Halt bis 5 min oder eine kurze Senke (bis 45 s) innerhalb eines Lifts bleibt Lift (Pause im Lift ist keine Pause).
      Eine Abfahrt braucht mindestens 20 s und 15 m Höhenverlust, ein Lift mindestens 30 s und 15 m Aufstieg, eine Pause mindestens 30 s.
   5. Grenzen schärfen: der Beginn einer Abfahrt sitzt am höchsten, das Ende am tiefsten Punkt in ±15 s um die Grenze.
   6. Je Abschnitt rechnen (Strecke, Abstieg, Geschwindigkeit, Gefälle), Fahrten (Bus, Auto) mit Hilfsregeln aussondern, Lifte nach der Geschwindigkeit einordnen.
   Die Zeit geht auf: Dauer = Abfahrten + Lifte + Pausen + Zwischenstücke + Fahrten (je Abschnitt von Punkt zu Punkt). */
(function (root) {
  "use strict";
  const RAD = Math.PI / 180,
    R = 6371000;

  /* ---------- Schwellen ---------- */
  const C = {
    SPRUNG_MS: 70, // m/s: schneller als das ist ein GPS-Sprung
    ALT_S: 3, // ± s: Mittel der Höhe (nach dem Median über 5 Punkte)
    POS_S: 2, // ± s: Mittel der Lage
    HOR_S: 3, // ± s: Sehne für die horizontale Geschwindigkeit
    SPITZE_S: 2, // ± s: Sehne für die Höchstgeschwindigkeit
    VERT_S: 8, // ± s: Fenster der Steigrate
    LUECKE_S: 60, // s: mehr Abstand zwischen zwei Punkten ist eine Lücke
    STAND_MS: 1.0, // m/s: darunter ist es Stand
    STAND_VZ: 0.25, // m/s: Höhenänderung, ab der es kein Stand mehr ist
    AB_VZ: -0.35, // m/s: so schnell muss es sinken
    AB_VH: 2.0, // m/s: und so schnell muss es dabei vorankommen
    AUF_VZ: 0.3, // m/s: so schnell muss es steigen (Lift)
    AB_MIN_S: 20,
    AB_MIN_M: 15, // Höhenverlust, mindestens
    LIFT_MIN_S: 30,
    LIFT_MIN_M: 15, // Aufstieg, mindestens
    PAUSE_MIN_S: 30,
    UEBERGANG_S: 4, // ein Zwischenstück bis 4 s (Übergang durch die Glättung) gehört zum längeren Nachbarn
    HALT_IN_AB_S: 60, // Halt innerhalb einer Abfahrt
    FLACH_IN_AB_S: 180, // flaches Stück innerhalb einer Abfahrt (Bewegung ohne Gefälle)
    GEGEN_S: 60, // Gegenanstieg innerhalb einer Abfahrt: Dauer
    GEGEN_M: 12, // … und Höhe
    HALT_IN_LIFT_S: 300, // Halt innerhalb eines Lifts
    SENKE_IN_LIFT_S: 45, // kurze Abfahrt innerhalb eines Lifts
    GEHEN_IN_LIFT_S: 60, // Gehen (Umsteigen) zwischen zwei Lifts, das noch zum Lift zählt
    GEHEN_IN_PAUSE_S: 90, // Bewegung innerhalb einer Pause
    SCHAERFEN_S: 15, // ± s: Fenster für Beginn und Ende
    STEIL_M: 50, // Strecke für das steilste Stück
    GEF_FENSTER_M: 80, // Fenster für das Gefälle je Punkt (Farbe der Spur)
    GEF_STUFEN: [15, 25, 40], // Prozent: grün bis 15, blau bis 25, rot bis 40, darüber schwarz
    TEMPO_STUFEN: [20, 40, 60], // km/h
    FAHRT_MS: 12, // m/s (43 km/h): so schnell bei weniger als 10 % Gefälle bzw. Steigung (eine Skifahrerin schafft das nur kurz) ist keine Abfahrt und kein Lift, sondern eine Fahrt (Bus, Auto, Bahn) …
    FAHRT_GEF: 10, // Prozent
    FAHRT_MIN_S: 45, // … und dauert mindestens so lange (kürzer: Zwischenstück)
    HALT_IN_FAHRT_S: 120, // ein Halt (Ampel, Haltestelle) innerhalb einer Fahrt
    SEILBAHN_MS: 7, // Lift: ab 7 m/s im Mittel Seilbahn
    GONDEL_MS: 3.8, // ab 3,8 m/s Gondel oder Sessellift, darunter Schlepplift (oder langsamer Sessellift)
    MIN_DAUER_S: 120,
    MIN_HOEHE_M: 20,
  };

  /* ---------- Geo ---------- */
  const distanceM = (lat1, lon1, lat2, lon2) => {
    const dLat = (lat2 - lat1) * RAD,
      dLon = (lon2 - lon1) * RAD,
      a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * RAD) * Math.cos(lat2 * RAD) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
  };

  /* ---------- GPX lesen ----------
     Wie GsRechnung.parseGpx (Zeit Pflicht, fehlende Höhe = zuletzt bekannte), dazu Geschwindigkeit (m/s) und Puls aus den Erweiterungen, wenn vorhanden (Garmin-Stil gpxtpx:speed / gpxtpx:hr, auch ohne Vorsatz). */
  function parseGpx(text) {
    const re = /<trkpt\b([^>]*?)(?:\/>|>([\s\S]*?)<\/trkpt>)/g,
      raw = [];
    let m,
      punkte = 0,
      ohneZeit = 0,
      ohneHoehe = 0;
    while ((m = re.exec(text))) {
      punkte++;
      const attrs = m[1],
        body = m[2] || "",
        la = /lat\s*=\s*["']([-+0-9.eE]+)["']/.exec(attrs),
        lo = /lon\s*=\s*["']([-+0-9.eE]+)["']/.exec(attrs);
      if (!la || !lo) continue;
      const tm = /<time>\s*([^<\s]+)\s*<\/time>/.exec(body),
        t = tm ? Date.parse(tm[1]) : NaN;
      if (Number.isNaN(t)) {
        ohneZeit++;
        continue;
      }
      const el = /<ele>\s*([-+0-9.eE]+)\s*<\/ele>/.exec(body);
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

  /* Reicht die Datei für die Ski-Auswertung? {ok: true} oder {ok: false, grund} mit grund = keine-zeit | keine-hoehe | zu-wenig | kein-ski | keine-abfahrt (letzteres meldet erst analyze) */
  function pruefe(p) {
    if (!p || !p.punkte) return {ok: false, grund: "zu-wenig"};
    if (p.ohneZeit && p.ohneZeit >= p.punkte * 0.5) return {ok: false, grund: "keine-zeit"};
    if (p.ohneHoehe && p.ohneHoehe >= p.punkte * 0.9) return {ok: false, grund: "keine-hoehe"};
    const f = p.fixes;
    if (f.length < 20) return {ok: false, grund: "zu-wenig"};
    let mn = 1e9,
      mx = -1e9;
    for (const x of f) {
      mn = Math.min(mn, x.alt);
      mx = Math.max(mx, x.alt);
    }
    if ((f[f.length - 1].t - f[0].t) / 1000 < C.MIN_DAUER_S || mx - mn < C.MIN_HOEHE_M) return {ok: false, grund: "kein-ski"};
    return {ok: true};
  }

  /* GPS-Sprünge entfernen: ein Punkt, der mehr als SPRUNG_MS vom letzten behaltenen entfernt liegt, fällt weg */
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

  const idxAt = (t, tm) => {
    let lo = 0,
      hi = t.length - 1;
    while (lo < hi) {
      const m = (lo + hi + 1) >> 1;
      if (t[m] <= tm) lo = m;
      else hi = m - 1;
    }
    return lo;
  };

  const median5 = (a, i) => {
    const w = [];
    for (let k = Math.max(0, i - 2); k <= Math.min(a.length - 1, i + 2); k++) w.push(a[k]);
    w.sort((x, y) => x - y);
    return w[w.length >> 1];
  };

  /* ---------- Auswertung ---------- */
  function analyze(fixes0) {
    const fixes = bereinige(fixes0),
      n = fixes.length;
    if (n < 2) throw new Error("Zu wenige Punkte");
    const t = fixes.map(f => f.t),
      lat0 = fixes[0].lat,
      lon0 = fixes[0].lon,
      kx = RAD * R * Math.cos(lat0 * RAD),
      ky = RAD * R,
      X0 = fixes.map(f => (f.lon - lon0) * kx),
      Y0 = fixes.map(f => (f.lat - lat0) * ky);
    /* Zeitfenster [lo, hi] (Indizes) um Punkt i, höchstens ±w s; endet vor einer Lücke */
    const fenster = (i, w) => {
      let lo = i,
        hi = i;
      while (lo > 0 && t[i] - t[lo - 1] <= w * 1000 && t[lo] - t[lo - 1] <= C.LUECKE_S * 1000) lo--;
      while (hi < n - 1 && t[hi + 1] - t[i] <= w * 1000 && t[hi + 1] - t[hi] <= C.LUECKE_S * 1000) hi++;
      // dünne Aufzeichnung (Abstand größer als das Fenster): wenigstens je ein Nachbar, solange keine Lücke dazwischen liegt
      if (lo === i && i > 0 && t[i] - t[i - 1] <= C.LUECKE_S * 1000) lo = i - 1;
      if (hi === i && i < n - 1 && t[i + 1] - t[i] <= C.LUECKE_S * 1000) hi = i + 1;
      return [lo, hi];
    };
    /* Lage: Mittel über ±POS_S (GPS-Zittern, vor allem im Stand, würde sonst Weg und Geschwindigkeit aufblähen) */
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
    /* Höhe: Median über 5, dann Mittel über ±ALT_S */
    const med = new Float64Array(n),
      altRoh = fixes.map(f => f.alt);
    for (let i = 0; i < n; i++) med[i] = median5(altRoh, i);
    const pre = new Float64Array(n + 1);
    for (let i = 0; i < n; i++) pre[i + 1] = pre[i] + med[i];
    const alt = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const [lo, hi] = fenster(i, C.ALT_S);
      alt[i] = (pre[hi + 1] - pre[lo]) / (hi - lo + 1);
    }
    /* Schritte (Punkt i−1 → i) */
    const dt = new Float64Array(n),
      step = new Float64Array(n);
    for (let i = 1; i < n; i++) {
      dt[i] = (t[i] - t[i - 1]) / 1000;
      step[i] = Math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1]);
    }
    /* horizontale Geschwindigkeit (Sehne), Spitzenwert (kürzere Sehne), Steigrate */
    const sehne = (i, w) => {
      const [lo, hi] = fenster(i, w);
      return hi > lo ? Math.hypot(X[hi] - X[lo], Y[hi] - Y[lo]) / ((t[hi] - t[lo]) / 1000) : 0;
    };
    const vh = new Float64Array(n),
      vSp = new Float64Array(n),
      vz = new Float64Array(n);
    const mitV = fixes.filter(f => f.v != null).length >= n * 0.9; // die Uhr schreibt die Geschwindigkeit mit
    const vMess = new Float64Array(n);
    if (mitV) {
      const pv = new Float64Array(n + 1);
      for (let i = 0; i < n; i++) pv[i + 1] = pv[i] + (fixes[i].v != null ? fixes[i].v : 0);
      for (let i = 0; i < n; i++) {
        const [lo, hi] = fenster(i, 1);
        vMess[i] = (pv[hi + 1] - pv[lo]) / (hi - lo + 1);
      }
    }
    for (let i = 0; i < n; i++) {
      vh[i] = sehne(i, C.HOR_S);
      vSp[i] = mitV ? vMess[i] : sehne(i, C.SPITZE_S);
      const [lo, hi] = fenster(i, C.VERT_S);
      vz[i] = hi > lo ? (alt[hi] - alt[lo]) / ((t[hi] - t[lo]) / 1000) : 0;
    }

    /* Weglänge nur bei Bewegung (über 1 m/s); über eine Lücke zählt die Luftlinie */
    const cum = new Float64Array(n);
    for (let i = 1; i < n; i++) cum[i] = cum[i - 1] + (dt[i] > C.LUECKE_S || vh[i] >= C.STAND_MS ? step[i] : 0);

    /* ---- Beschriften je Punkt ---- */
    const lab = new Array(n);
    for (let i = 0; i < n; i++) {
      if (vh[i] >= C.FAHRT_MS && Math.abs(vz[i]) / vh[i] * 100 < C.FAHRT_GEF) lab[i] = "R";
      else if (vz[i] <= C.AB_VZ && vh[i] >= C.AB_VH) lab[i] = "A";
      else if (vz[i] >= C.AUF_VZ) lab[i] = "U";
      else if (vh[i] < C.STAND_MS && Math.abs(vz[i]) < C.STAND_VZ) lab[i] = "S";
      else lab[i] = "F";
    }
    for (let i = 0; i < n - 1; i++) {
      const d = (t[i + 1] - t[i]) / 1000;
      if (d > C.LUECKE_S) {
        const g = alt[i + 1] - alt[i];
        lab[i] = g >= C.LIFT_MIN_M ? "U" : g <= -C.AB_MIN_M ? "A" : "S";
      }
    }

    /* ---- Läufe bilden und zusammenfassen ---- */
    let runs = [];
    for (let i = 0; i < n; ) {
      let j = i;
      while (j + 1 < n && lab[j + 1] === lab[i]) j++;
      runs.push({k: lab[i], a: i, b: j + 1});
      i = j + 1;
    }
    const ende = r => Math.min(r.b, n - 1),
      dur = r => (t[ende(r)] - t[r.a]) / 1000,
      dz = r => alt[ende(r)] - alt[r.a];
    /* Lücke zwischen zwei Läufen X: die Läufe um k, die nicht X sind, zusammen höchstens max s lang; gibt {l, r, d, S, F, U, A, R, g} oder null */
    const zwischen = (k, X, max) => {
      let l = k,
        r = k,
        d = dur(runs[k]);
      while (l > 0 && runs[l - 1].k !== X && d <= max) {
        l--;
        d += dur(runs[l]);
      }
      while (r < runs.length - 1 && runs[r + 1].k !== X && d <= max) {
        r++;
        d += dur(runs[r]);
      }
      if (d > max || l === 0 || r === runs.length - 1 || runs[l - 1].k !== X || runs[r + 1].k !== X) return null;
      const z = {l, r, d, S: 0, F: 0, U: 0, A: 0, R: 0, g: alt[ende(runs[r])] - alt[runs[l].a]};
      for (let i = l; i <= r; i++) z[runs[i].k] += dur(runs[i]);
      return z;
    };
    const entscheide = (k, r) => {
      const p = runs[k - 1],
        q = runs[k + 1],
        d = dur(r),
        g = dz(r);
      const nur = nk => ({nk, l: k, r: k});
      if (r.k === "F" && p && q && d <= C.UEBERGANG_S) return nur(dur(p) >= dur(q) ? p.k : q.k);
      if (r.k !== "A") {
        // Abfahrt mit kurzem Halt, flachem Stück oder Gegenanstieg dazwischen bleibt eine Abfahrt
        const z = zwischen(k, "A", C.FLACH_IN_AB_S);
        if (z && z.S <= C.HALT_IN_AB_S && z.U <= C.GEGEN_S && z.g <= C.GEGEN_M && z.A === 0 && z.R === 0) return {nk: "A", l: z.l, r: z.r};
      }
      if (r.k !== "U") {
        // Lift mit Halt (Lift steht), kurzem Gehen oder kurzer Senke dazwischen bleibt ein Lift
        const z = zwischen(k, "U", C.HALT_IN_LIFT_S);
        if (z && z.F <= C.GEHEN_IN_LIFT_S && z.A <= C.SENKE_IN_LIFT_S && z.U === 0 && z.R === 0) return {nk: "U", l: z.l, r: z.r};
      }
      if (r.k === "F" && p && q && p.k === "S" && q.k === "S" && d <= C.GEHEN_IN_PAUSE_S) return nur("S");
      if (r.k !== "R") {
        const z = zwischen(k, "R", C.HALT_IN_FAHRT_S);
        if (z && z.A === 0 && z.U === 0) return {nk: "R", l: z.l, r: z.r};
      }
      if (r.k === "R" && d < C.FAHRT_MIN_S) return nur("F");
      if (r.k === "A" && (d < C.AB_MIN_S || -g < C.AB_MIN_M)) return nur("F");
      if (r.k === "U" && (d < C.LIFT_MIN_S || g < C.LIFT_MIN_M)) return nur("F");
      if (r.k === "S" && d < C.PAUSE_MIN_S) return nur("F");
      return null;
    };
    const verschmelzen = () => {
      const o = [];
      for (const r of runs) {
        const l = o[o.length - 1];
        if (l && l.k === r.k) l.b = r.b;
        else o.push({k: r.k, a: r.a, b: r.b});
      }
      runs = o;
    };
    verschmelzen();
    for (let guard = 0; guard < 100000; guard++) {
      let best = null,
        bestD = Infinity;
      for (let k = 0; k < runs.length; k++) {
        const e = entscheide(k, runs[k]);
        if (e && (e.nk !== runs[k].k || e.l !== e.r)) {
          const d = dur(runs[k]);
          if (d < bestD) {
            bestD = d;
            best = e;
          }
        }
      }
      if (!best) break;
      for (let i = best.l; i <= best.r; i++) runs[i].k = best.nk;
      verschmelzen();
    }

    /* ---- Grenzen schärfen: Abfahrt beginnt am höchsten, endet am tiefsten Punkt nahe der Grenze ---- */
    const sw = C.SCHAERFEN_S * 1000;
    for (let k = 0; k < runs.length; k++) {
      const r = runs[k];
      if (r.k !== "A") continue;
      if (k > 0) {
        const p = runs[k - 1],
          lo = Math.max(p.a + 1, idxAt(t, t[r.a] - sw)),
          hi = Math.min(r.b - 2, idxAt(t, t[r.a] + sw));
        let best = Math.min(Math.max(r.a, lo), hi);
        for (let i = lo; i <= hi; i++) if (alt[i] > alt[best]) best = i;
        if (hi >= lo) p.b = r.a = best;
      }
      if (k < runs.length - 1) {
        const q = runs[k + 1],
          lo = Math.max(r.a + 2, idxAt(t, t[r.b] - sw)),
          hi = Math.min(q.b - 2, idxAt(t, t[r.b] + sw));
        let best = Math.min(Math.max(r.b, lo), hi);
        for (let i = lo; i <= hi; i++) if (alt[i] < alt[best]) best = i;
        if (hi >= lo) r.b = q.a = best;
      }
    }

    /* ---- Abschnitte und Kennzahlen ---- */
    const kmh = v => v * 3.6;
    /* Gefälle je Punkt in Prozent (positiv = bergab) über ein Fenster von GEF_FENSTER_M Weglänge, Zittern im Stand fließt nicht ein */
    const gef = new Float64Array(n);
    {
      const half = C.GEF_FENSTER_M / 2;
      let lo = 0,
        hi = 0,
        last = 0;
      for (let i = 0; i < n; i++) {
        while (lo < i && cum[i] - cum[lo] > half) lo++;
        if (hi < i) hi = i;
        while (hi < n - 1 && cum[hi + 1] - cum[i] <= half) hi++;
        const ds = cum[hi] - cum[lo];
        if (ds >= half / 2) last = ((alt[lo] - alt[hi]) / ds) * 100;
        gef[i] = last;
      }
    }
    const abschnitte = runs.map(r => {
      const a = r.a,
        e = ende(r);
      const s = {kind: r.k, a, b: r.b, e, t0: t[a], t1: t[e], dauerS: (t[e] - t[a]) / 1000, dHoehe: alt[e] - alt[a], hStart: alt[a], hEnde: alt[e]};
      let weg = 0,
        bewegt = 0,
        wegB = 0,
        luecke = false,
        vmax = 0,
        hmax = -1e9,
        hmin = 1e9;
      for (let i = a; i <= e; i++) {
        if (i > a) {
          if (dt[i] > C.LUECKE_S) luecke = true;
          else {
            weg += vh[i] >= C.STAND_MS ? step[i] : 0;
            if (vh[i] >= C.STAND_MS) {
              bewegt += dt[i];
              wegB += step[i];
            }
          }
        }
        if (vSp[i] < C.SPRUNG_MS) vmax = Math.max(vmax, vSp[i]);
        hmax = Math.max(hmax, alt[i]);
        hmin = Math.min(hmin, alt[i]);
      }
      s.streckeM = weg;
      s.bewegtS = bewegt;
      s.vAvgMs = bewegt > 0 ? wegB / bewegt : 0;
      s.vMaxMs = vmax;
      s.hoechstM = hmax;
      s.tiefstM = hmin;
      s.luecke = luecke;
      return s;
    });
    const NAME = {A: "abfahrt", U: "lift", S: "pause", F: "zwischen", R: "fahrt"};
    const abfahrten = [],
      lifte = [];
    const kindIdx = new Uint8Array(n); // 0 Abfahrt, 1 Lift, 2 Pause, 3 Zwischenstück, 4 Fahrt
    const abNr = new Uint16Array(n); // Nummer der Abfahrt je Punkt, sonst 0
    const KI = {A: 0, U: 1, S: 2, F: 3, R: 4};
    for (const s of abschnitte) {
      s.art = NAME[s.kind];
      for (let i = s.a; i < Math.min(s.b, n); i++) kindIdx[i] = KI[s.kind];
      if (s.kind === "A") {
        s.nr = abfahrten.length + 1;
        for (let i = s.a; i < Math.min(s.b, n); i++) abNr[i] = s.nr;
        const hor = s.streckeM;
        s.verlustM = Math.max(0, -s.dHoehe);
        s.gefMittelPct = hor > 0 ? (s.verlustM / hor) * 100 : 0;
        s.gefMittelGrad = Math.atan(s.gefMittelPct / 100) / RAD;
        // steilstes Stück über STEIL_M Weglänge
        let gmax = 0,
          j = s.a;
        for (let i = s.a; i <= s.e; i++) {
          if (j < i) j = i;
          while (j < s.e && cum[j] - cum[i] < C.STEIL_M) j++;
          if (cum[j] - cum[i] >= C.STEIL_M - 1e-6) gmax = Math.max(gmax, ((alt[i] - alt[j]) / (cum[j] - cum[i])) * 100);
        }
        s.gefMaxPct = Math.max(gmax, s.gefMittelPct);
        s.gefMaxGrad = Math.atan(s.gefMaxPct / 100) / RAD;
        // typisches Gefälle: 80 % der Abfahrt sind flacher (Einstufung)
        const gs = [];
        for (let i = s.a; i <= s.e; i++) if (vh[i] >= C.STAND_MS) gs.push(gef[i]);
        gs.sort((x, y) => x - y);
        s.gefTypischPct = gs.length ? Math.max(0, gs[Math.min(gs.length - 1, Math.floor(gs.length * 0.8))]) : s.gefMittelPct;
        s.stufe = stufeGef(s.gefTypischPct);
        s.vMaxKmh = kmh(s.vMaxMs);
        s.vAvgKmh = kmh(s.vAvgMs);
        abfahrten.push(s);
      } else if (s.kind === "U") {
        s.nr = lifte.length + 1;
        s.gewinnM = Math.max(0, s.dHoehe);
        s.vAvgKmh = kmh(s.vAvgMs);
        s.liftArt = s.vAvgMs >= C.SEILBAHN_MS ? "seilbahn" : s.vAvgMs >= C.GONDEL_MS ? "gondel" : "schlepp";
        lifte.push(s);
      }
    }
    const fahrten = abschnitte.filter(s => s.kind === "R");

    /* ---- Tagesbilanz ---- */
    const sum = x => x.reduce((q, y) => q + y, 0),
      zeit = k => sum(abschnitte.filter(s => s.kind === k).map(s => s.dauerS));
    const gesamtS = (t[n - 1] - t[0]) / 1000;
    let startIdx = 0,
      endeIdx = n - 1;
    const aktiv = abschnitte.filter(s => s.kind !== "S");
    if (aktiv.length) {
      startIdx = aktiv[0].a;
      endeIdx = Math.max(aktiv[aktiv.length - 1].e, startIdx + 1);
    }
    const best = (arr, f) => arr.reduce((b, s) => (b == null || f(s) > f(b) ? s : b), null);
    let hoechst = -1e9,
      tiefst = 1e9;
    for (let i = 0; i < n; i++) {
      hoechst = Math.max(hoechst, alt[i]);
      tiefst = Math.min(tiefst, alt[i]);
    }
    const summary = {
      punkte: n,
      dauerS: gesamtS,
      aktivS: gesamtS - zeit("S"),
      abfahrtS: zeit("A"),
      liftS: zeit("U"),
      pauseS: zeit("S"),
      zwischenS: zeit("F"),
      fahrtS: zeit("R"),
      abfahrtAnzahl: abfahrten.length,
      liftAnzahl: lifte.length,
      abstiegM: sum(abfahrten.map(s => s.verlustM)),
      liftAufstiegM: sum(lifte.map(s => s.gewinnM)),
      pistenM: sum(abfahrten.map(s => s.streckeM)),
      gesamtM: cum[n - 1],
      hoechstM: hoechst,
      tiefstM: tiefst,
      laengste: best(abfahrten, s => s.streckeM),
      schnellste: best(abfahrten, s => s.vMaxMs),
      steilste: best(abfahrten, s => s.gefMaxPct),
      groessteHoehe: best(abfahrten, s => s.verlustM),
      vMaxKmh: abfahrten.length ? Math.max(...abfahrten.map(s => s.vMaxKmh)) : 0,
      gefMaxPct: abfahrten.length ? Math.max(...abfahrten.map(s => s.gefMaxPct)) : 0,
      startIdx,
      endeIdx,
      mitGeschwindigkeit: mitV,
      luecken: abschnitte.some(s => s.luecke),
    };
    const vKmh = new Float64Array(n);
    for (let i = 0; i < n; i++) vKmh[i] = kmh(vh[i]);
    return {fixes, t, alt, vz, vh, vKmh, gef, cum, kindIdx, abNr, abschnitte, abfahrten, lifte, fahrten, summary, startIdx, endeIdx};
  }

  /* Stufe nach Gefälle in Prozent: 0 grün, 1 blau, 2 rot, 3 schwarz */
  const stufeGef = p => (p < C.GEF_STUFEN[0] ? 0 : p < C.GEF_STUFEN[1] ? 1 : p < C.GEF_STUFEN[2] ? 2 : 3);
  const stufeTempo = kmh => (kmh < C.TEMPO_STUFEN[0] ? 0 : kmh < C.TEMPO_STUFEN[1] ? 1 : kmh < C.TEMPO_STUFEN[2] ? 2 : 3);
  const STUFE_NAME = ["gruen", "blau", "rot", "schwarz"];

  /* ---------- Farben der Spur (Karte und 3D) ----------
     modus: "gefaelle" | "tempo" | "abfahrt". Rückgabe {modus, cls (Klasse je Punkt), farben, strich (gestrichelt), breite, namen}.
     Klassen 0…3 (Gefälle, Tempo) bzw. 0…7 (Abfahrten) gelten für Abfahrten; danach Lift (grau, gestrichelt) und Zwischenstück/Pause/Fahrt (hellgrau). Farben für helle und dunkle Karte gleich gut lesbar;
     das Zusatzmerkmal für Farbfehlsichtige ist die Linienbreite (je steiler bzw. schneller, desto breiter) und die Form im Legendeneintrag. */
  const FARBEN_GEF = ["#2e9e4f", "#1f78d1", "#d62828", "#111111"],
    FARBEN_TEMPO = ["#7fb7e6", "#3b86c4", "#7b3fa0", "#c2185b"],
    FARBEN_AB = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#008080", "#9a6324", "#808000"],
    FARBE_LIFT = "#8a8f98",
    FARBE_ZW = "#b9bec6";
  function spur(a, modus) {
    const n = a.fixes.length,
      nk = modus === "abfahrt" ? 8 : 4,
      cls = new Uint8Array(n),
      LIFT = nk,
      ZW = nk + 1;
    for (let i = 0; i < n; i++) {
      const k = a.kindIdx[i];
      if (k === 0) cls[i] = modus === "tempo" ? stufeTempo(a.vKmh[i]) : modus === "abfahrt" ? (a.abNr[i] - 1) % 8 : stufeGef(a.gef[i]);
      else if (k === 1) cls[i] = LIFT;
      else cls[i] = ZW;
    }
    const farben = (modus === "tempo" ? FARBEN_TEMPO : modus === "abfahrt" ? FARBEN_AB : FARBEN_GEF).concat([FARBE_LIFT, FARBE_ZW]),
      breite = (modus === "abfahrt" ? [4, 4, 4, 4, 4, 4, 4, 4] : [3, 4, 5, 6]).concat([2.5, 2]),
      strich = farben.map((_, i) => i === LIFT);
    return {modus, cls, farben, strich, breite, halo: "rgba(255,255,255,.85)", lift: LIFT, zwischen: ZW};
  }

  /* Höhenprofil in höchstens max Spalten: {i, lo, hi, alt, cls (Abfahrt/Lift/…)} */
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
      out.push({i, lo, hi, kind: a.kindIdx[i], gef: a.gef[i]});
    }
    return out;
  }


  /* =====================  3.109.0 Tagesfilm: Highlights und Zeitplan (reine Rechnung, deterministisch, ohne Zeit und Bildrate)  =====================
     highlights(a, opt?) → [{nr (Abfahrt, ab 1), arten (Kennungen, die diese Abfahrt gewonnen hat), i0, i1 (Punktindizes des gezeigten Stücks), fokus (Punktindex der Stelle), t0, t1 (ms), spanS, ganz (ganze Abfahrt)}] in zeitlicher Reihenfolge.
     Kennungen (HL_ARTEN): schnellste (höchste Geschwindigkeit), laengste (Strecke), steilste (steilstes Stück), hoechste (Abfahrt vom höchsten Punkt), beste (Gefälle Ø × Geschwindigkeit Ø), gut (auffüllen, nächstbeste nach dieser Wertung).
     Jede Wertung nimmt die Gewinnerin des Tages; gewinnt dieselbe Abfahrt mehrere, wird sie einmal gezeigt (mit mehreren Kennungen). Hat der Tag weniger als FILM.MIN_HL (4) verschiedene Gewinnerinnen, aber mehr Abfahrten,
     wird mit den nächstbesten Abfahrten (Wertung „beste“) auf FILM.MIN_HL aufgefüllt (Kennung „gut“). Höchstens FILM.MAX_HL (5). Zeigt wird die ganze Abfahrt, bei der längsten immer, sonst höchstens FENSTER_S Sekunden um die Stelle.
     filmPlan(a, opt?) → {dauerS, segmente, highlights, marken}; segmente = [{art: "titel" | "lift" | "highlight" | "ende", f0, f1 (Filmsekunden), dauerS, t0, t1 (ms der Aufzeichnung, bei titel und ende der ganze Tag), i0, i1, lapse (Aufzeichnungssekunden je Filmsekunde),
       hl (Index in highlights oder −1), nr (Abfahrt bzw. Lift), arten, schuss (Kameraeinstellung: "chase" | "side" | "slope" | "lift" | "tal" | "orbit"), k (laufende Nummer des Schnitts)}]; marken = [{f, art, hl}] (Titel, jedes Highlight, Schluss) für Vor und Zurück.
     filmAt(plan, f) → {f, seg (Index), art, u (0…1 im Abschnitt), t (ms), idx (Punktindex), lapse, hl, schuss, k, blende (0…1: Überblendung am Schnitt, 1 = voll)}.
     filmSprung(plan, f, richtung) → f der nächsten (richtung > 0) bzw. vorherigen Marke (zurück: ist das aktuelle Highlight schon länger als 1 s im Gang, beginnt es von vorn). */
  const FILM = {
    TITEL_S: 4, // Titelkarte
    ENDE_S: 7, // Tagesbilanz am Schluss
    LIFT_S: 2, // ein Lift als schneller Schwenk
    HL_MIN_S: 5, // Dauer eines Highlights, mindestens
    HL_MAX_S: 8, // … und höchstens
    HL_ZEIT: 12, // Aufzeichnungssekunden je Filmsekunde, die ein Highlight „von Natur aus“ braucht (Dauer = Stück / 12, begrenzt auf 5 bis 8 s)
    FENSTER_S: 240, // Stück einer langen Abfahrt (außer der längsten): höchstens so viele Aufzeichnungssekunden
    MAX_HL: 5,
    MIN_HL: 4, // bis hierher wird aufgefüllt, wenn der Tag genug Abfahrten hat
    GESAMT_MAX_S: 60, // der Film wird nie länger
    BLENDE_S: 0.4, // Überblendung am Schnitt (Filmsekunden)
    LIFT_MIN_S: 20, // kürzere Lifte werden nicht gezeigt
  };
  const HL_ARTEN = ["schnellste", "laengste", "steilste", "hoechste", "beste", "gut"];
  const hlWert = {
    schnellste: s => s.vMaxKmh,
    laengste: s => s.streckeM,
    steilste: s => s.gefMaxPct,
    hoechste: s => s.hoechstM,
    beste: s => s.gefMittelPct * s.vAvgKmh,
  };
  function highlights(a, opt) {
    const ab = a.abfahrten,
      o = Object.assign({}, FILM, opt || {});
    if (!ab.length) return [];
    // Gewinnerin je Wertung (bei Gleichstand die frühere Abfahrt: deterministisch)
    const sieger = art => ab.reduce((b, s) => (b === null || hlWert[art](s) > hlWert[art](b) ? s : b), null);
    const gew = new Map(); // Abfahrt → Kennungen
    const nimm = (s, art) => gew.set(s, (gew.get(s) || []).concat(art));
    for (const art of ["schnellste", "laengste", "steilste", "hoechste", "beste"]) nimm(sieger(art), art);
    // zu viele verschiedene Gewinnerinnen: die mit den meisten Kennungen, dann die nach „beste“ bleiben
    let liste = [...gew.keys()];
    if (liste.length > o.MAX_HL) {
      liste.sort((x, y) => gew.get(y).length - gew.get(x).length || hlWert.beste(y) - hlWert.beste(x) || x.nr - y.nr);
      for (const s of liste.slice(o.MAX_HL)) gew.delete(s);
      liste = liste.slice(0, o.MAX_HL);
    }
    // auffüllen mit den nächstbesten
    const ziel = Math.min(o.MIN_HL, ab.length);
    if (liste.length < ziel) {
      const rest = ab.filter(s => !gew.has(s)).sort((x, y) => hlWert.beste(y) - hlWert.beste(x) || x.nr - y.nr);
      for (const s of rest) {
        if (liste.length >= ziel) break;
        gew.set(s, ["gut"]);
        liste.push(s);
      }
    }
    liste.sort((x, y) => x.t0 - y.t0);
    const t = a.t;
    return liste.map(s => {
      const arten = gew.get(s).slice().sort((x, y) => HL_ARTEN.indexOf(x) - HL_ARTEN.indexOf(y)),
        erste = arten[0];
      let fokus;
      if (erste === "schnellste") {
        fokus = s.a;
        for (let i = s.a; i <= s.e; i++) if (a.vKmh[i] > a.vKmh[fokus]) fokus = i;
      } else if (erste === "steilste") {
        fokus = s.a;
        for (let i = s.a; i <= s.e; i++) if (a.gef[i] > a.gef[fokus]) fokus = i;
      } else if (erste === "hoechste") fokus = s.a;
      else fokus = (s.a + s.e) >> 1;
      let i0 = s.a,
        i1 = s.e;
      const ganz0 = (t[s.e] - t[s.a]) / 1000 <= o.FENSTER_S || arten.includes("laengste");
      if (!ganz0) {
        // Stück um die Stelle: FENSTER_S Sekunden, in die Abfahrt geschoben
        let w0 = t[fokus] - (o.FENSTER_S * 1000) / 2,
          w1 = w0 + o.FENSTER_S * 1000;
        if (w0 < t[s.a]) (w0 = t[s.a]), (w1 = w0 + o.FENSTER_S * 1000);
        if (w1 > t[s.e]) (w1 = t[s.e]), (w0 = w1 - o.FENSTER_S * 1000);
        i0 = Math.max(s.a, idxAt(t, w0));
        i1 = Math.min(s.e, idxAt(t, w1));
        if (i1 <= i0) i1 = Math.min(s.e, i0 + 1);
      }
      const spanS = (t[i1] - t[i0]) / 1000;
      return {nr: s.nr, arten, i0, i1, fokus, t0: t[i0], t1: t[i1], spanS, ganz: i0 === s.a && i1 === s.e};
    });
  }

  const SCHUESSE = ["chase", "side", "slope"]; // Einstellungen der Highlights nacheinander (Verfolger, Seite, Hang von oben)
  function filmPlan(a, opt) {
    const o = Object.assign({}, FILM, opt || {}),
      t = a.t,
      hls = highlights(a, opt),
      segs = [],
      tAnf = t[a.startIdx],
      tEnd = t[a.endeIdx];
    const hlDauer = hls.map(h => Math.max(o.HL_MIN_S, Math.min(o.HL_MAX_S, h.spanS / o.HL_ZEIT)));
    // Lifte: der letzte Lift vor jedem Highlight (nach dem vorigen Highlight), nur wenn er lang genug ist
    const lifte = hls.map((h, k) => {
      const vor = k ? hls[k - 1].t1 : -Infinity;
      let l = null;
      for (const x of a.lifte) if (x.t1 <= h.t0 + 1000 && x.t0 >= vor - 1000 && x.dauerS >= o.LIFT_MIN_S) l = x;
      return l;
    });
    // Gesamtdauer begrenzen: nur die Highlights werden bei Bedarf kürzer (nie unter HL_MIN_S)
    const fest = o.TITEL_S + o.ENDE_S + lifte.filter(Boolean).length * o.LIFT_S;
    const summe = hlDauer.reduce((x, y) => x + y, 0);
    if (hls.length && fest + summe > o.GESAMT_MAX_S) {
      const f = Math.max(0, o.GESAMT_MAX_S - fest) / summe;
      for (let k = 0; k < hlDauer.length; k++) hlDauer[k] = Math.max(o.HL_MIN_S, hlDauer[k] * f);
    }
    let f = 0,
      kNr = 0;
    const add = (art, dauerS, x) => {
      segs.push(Object.assign({art, f0: f, f1: f + dauerS, dauerS, hl: -1, nr: 0, arten: [], k: kNr++}, x));
      f += dauerS;
    };
    add("titel", o.TITEL_S, {t0: tAnf, t1: tEnd, i0: a.startIdx, i1: a.endeIdx, lapse: 0, schuss: "orbit"});
    let lift = 0;
    hls.forEach((h, k) => {
      const l = lifte[k];
      if (l) add("lift", o.LIFT_S, {t0: l.t0, t1: l.t1, i0: l.a, i1: l.e, lapse: l.dauerS / o.LIFT_S, nr: l.nr, schuss: lift++ % 2 ? "tal" : "lift"});
      add("highlight", hlDauer[k], {t0: h.t0, t1: h.t1, i0: h.i0, i1: h.i1, lapse: h.spanS / hlDauer[k], hl: k, nr: h.nr, arten: h.arten, schuss: SCHUESSE[k % SCHUESSE.length]});
    });
    add("ende", o.ENDE_S, {t0: tAnf, t1: tEnd, i0: a.startIdx, i1: a.endeIdx, lapse: 0, schuss: "orbit"});
    const marken = segs.filter(s => s.art === "titel" || s.art === "highlight" || s.art === "ende").map(s => ({f: s.f0, art: s.art, hl: s.hl}));
    return {dauerS: f, segmente: segs, highlights: hls, marken};
  }
  function filmAt(plan, f) {
    const segs = plan.segmente,
      ff = Math.max(0, Math.min(plan.dauerS, +f || 0));
    let k = segs.length - 1;
    for (let i = 0; i < segs.length; i++)
      if (ff < segs[i].f1) {
        k = i;
        break;
      }
    const s = segs[k],
      u = s.dauerS > 0 ? Math.max(0, Math.min(1, (ff - s.f0) / s.dauerS)) : 0,
      tm = s.art === "titel" ? s.t0 : s.art === "ende" ? s.t1 : s.t0 + (s.t1 - s.t0) * u;
    return {f: ff, seg: k, art: s.art, u, t: tm, idx: s.i0, lapse: s.lapse, hl: s.hl, nr: s.nr, schuss: s.schuss, k: s.k, blende: Math.max(0, 1 - (ff - s.f0) / FILM.BLENDE_S)};
  }
  function filmSprung(plan, f, richtung) {
    const m = plan.marken,
      e = 1e-6;
    if (richtung > 0) {
      for (const x of m) if (x.f > f + 0.05) return x.f;
      return plan.dauerS;
    }
    let best = 0;
    for (const x of m) if (x.f <= f - 1 + e) best = x.f;
    return best;
  }

  root.SkiRechnung = {FILM, HL_ARTEN, highlights, filmPlan, filmAt, filmSprung, C, distanceM, parseGpx, pruefe, bereinige, analyze, spur, profil, idxAt, stufeGef, stufeTempo, STUFE_NAME, FARBEN_GEF, FARBEN_TEMPO, FARBEN_AB, FARBE_LIFT, FARBE_ZW};
  if (typeof module !== "undefined" && module.exports) module.exports = root.SkiRechnung;
})(typeof window !== "undefined" ? window : globalThis);
