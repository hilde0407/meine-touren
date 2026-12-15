/* =====================  3.108.0 Ski Alpin: Rechnung (GPX lesen, Skitag in Abfahrten, Lifte, Pausen gliedern, Tempo, Gefälle, Tagesbilanz)  =====================
   Reine Logik ohne Browser-Abhängigkeit: läuft in der Seite (window.SkiRechnung) und unter Node (tests/test_ski_3108.py). Ein Fix ist {t (ms, Unix), lat, lon, alt (m), v (m/s, nur wenn die Uhr eine Geschwindigkeit
   mitschreibt), hr}. Wörter wie im Leitfaden (Regel 41): Abfahrt, Lift, Pause, Strecke (gefahrene Weglänge), Abstieg (Summe der Höhenverluste der Abfahrten), Aufstieg (im Lift),
   Gefälle (Prozent und Grad), Geschwindigkeit (Messwert km/h). Alles Ausgewertete ist eine Schätzung aus den GPS-Daten.

   Verfahren (jeder Schritt hat eine Schwelle in C, siehe unten):
   1. Bereinigen: GPS-Sprünge (mehr als 70 m/s zwischen zwei Punkten) fallen weg, Punkte mit gleicher oder früherer Zeit auch.
   2. Glätten: Höhe erst mit einem Median über 5 Punkte (Ausreißer), dann Mittel über ±3 s. Horizontale Geschwindigkeit aus der Sehne zwischen den Positionen bei t−3 s und t+3 s (Zittern im Stand
      fällt so weg), Steigrate aus der geglätteten Höhe bei t−8 s und t+8 s. Fenster enden vor einer Lücke (mehr als 60 s ohne Punkt), nie quer darüber.
   3. Beschriften je Punkt: Abfahrt (sinkt mit mindestens 0,35 m/s bei mindestens 2 m/s), Lift (steigt mit mindestens 0,3 m/s), Stand (unter 1 m/s und keine Höhenänderung), sonst Zwischenstück.
      Lücken: eine Lücke mit Höhengewinn ist Lift (Seilbahn im Tunnel, kein Empfang), mit Höhenverlust Abfahrt, sonst Pause (automatische Pause der Uhr); eine Lücke über 10 min ist immer Pause (3.111.0).
   4. Läufe gleicher Beschriftung zusammenfassen und kurze Läufe der Umgebung zuschlagen (Hysterese, immer der kürzeste zuerst): ein Halt bis 60 s oder ein flaches Stück bis 180 s innerhalb einer Abfahrt,
      ein Gegenanstieg bis 60 s und 12 m innerhalb einer Abfahrt zerteilen sie nicht; ein Halt bis 5 min oder eine kurze Senke (bis 45 s) innerhalb eines Lifts bleibt Lift (Pause im Lift ist keine Pause).
      Eine Abfahrt braucht mindestens 20 s und 15 m Höhenverlust, ein Lift mindestens 30 s und 15 m Aufstieg, eine Pause mindestens 30 s.
   5. Grenzen schärfen: der Beginn einer Abfahrt sitzt am höchsten, das Ende am tiefsten Punkt in ±15 s um die Grenze.
   6. Je Abschnitt rechnen (Strecke, Abstieg, Geschwindigkeit, Gefälle), Fahrten (Bus, Auto) mit Hilfsregeln aussondern, Lifte nach der Geschwindigkeit einordnen.
   7. (3.111.0) Rollen der Zeit: Piste, Lift, Warten am Lift (Stillstand bis 10 min nahe der Talstation, unmittelbar vor dem Lift), Pause (Stillstand ab 3 min sonst, auch eine Lücke ohne Aufzeichnung über 10 min), Aufstieg zu Fuß
      (langsames Steigen ohne Lift: unter 1,6 m/s, mindestens 60 s und 15 m), Übriges (kurze Halte, Zwischenstücke, Fahrten). summary.zeit zählt sie auf, a.zeitleiste gibt sie in der Reihenfolge des Tages.
   8. (3.111.0) Namen aus OpenStreetMap: ordneZu(a, osm) ordnet jede Abfahrt einer Piste (piste:type=downhill) und jeden Lift einer Seilbahn (aerialway) zu: Punkte der Spur im Abstand von etwa 12 m, je Punkt der nächste Weg
      (Abstand höchstens 30 m bzw. 35 m, Richtung höchstens 60° bzw. 35° vom Weg abweichend, ohne Vorzeichen); Wege gleichen Namens zählen zusammen; es braucht mindestens die Hälfte der Punkte, bei zwei Wegen auf denselben Punkten
      mit fast gleichem Abstand gibt es keinen Namen (kein Falschtreffer). Die Rechnung ist rein: ohne OSM-Daten bleibt alles wie bisher.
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
    STEIL_M: 100, // Strecke (Weg), über die das steilste Gefälle gemessen wird: Gefälle nur über geglättete Fenster von mindestens 100 m (3.110.0, vorher 50 m ließ GPS-Höhenfehler als 80 % und mehr erscheinen)
    GEF_FENSTER_M: 100, // Fenster für das Gefälle je Punkt (Farbe der Spur)
    GEF_MAX: 80, // Prozent: ein Fenster mit mehr Gefälle ist ein Messfehler und zählt weder für das steilste Gefälle noch für die Farbe (3.110.0)
    LIFT_GLEICH_M: 150, // Lifte, deren Tal- und Bergstation beide höchstens so weit auseinanderliegen, gelten als derselbe Lift (3.110.0)
    GEF_STUFEN: [15, 25, 40], // Prozent: grün bis 15, blau bis 25, rot bis 40, darüber schwarz
    TEMPO_STUFEN: [20, 35, 50], // km/h (3.110.0: vorher 20, 40, 60; ein Skitag erreicht selten 60)
    FAHRT_MS: 12, // m/s (43 km/h): so schnell bei weniger als 10 % Gefälle bzw. Steigung (eine Skifahrerin schafft das nur kurz) ist keine Abfahrt und kein Lift, sondern eine Fahrt (Bus, Auto, Bahn) …
    FAHRT_GEF: 10, // Prozent
    FAHRT_MIN_S: 45, // … und dauert mindestens so lange (kürzer: Zwischenstück)
    HALT_IN_FAHRT_S: 120, // ein Halt (Ampel, Haltestelle) innerhalb einer Fahrt
    SEILBAHN_MS: 7, // Lift: ab 7 m/s im Mittel Seilbahn
    GONDEL_MS: 3.8, // ab 3,8 m/s Gondel oder Sessellift, darunter Schlepplift (oder langsamer Sessellift)
    MIN_DAUER_S: 120,
    MIN_HOEHE_M: 20,
    LUECKE_PAUSE_S: 600, // s: eine Lücke ohne Punkte, die länger dauert, ist eine Pause ohne Aufzeichnung, kein Lift (3.111.0; Mittagspause mit ausgeschalteter Uhr)
    FUSS_MS: 1.6, // m/s: Steigen mit weniger Geschwindigkeit im Mittel ist Aufstieg zu Fuß (Tour, Aufstieg mit Fellen), kein Lift
    FUSS_MIN_S: 60,
    FUSS_MIN_M: 15,
    WARTEN_M: 150, // m: Stillstand bis zu so weit von der Talstation und unmittelbar vor dem Lift ist Warten am Lift
    WARTEN_MAX_S: 600, // s: längerer Stillstand dort gilt als Pause
    PAUSE_LANG_S: 180, // s: Stillstand ab 3 min ist eine Pause, kürzere Halte zählen zum Übrigen
    ABD_MIN: 0.5, // Mindestanteil der Spur, der auf einer Piste bzw. einem Lift aus OpenStreetMap liegen muss (Anteil der Punkte)
    ABD_TEIL: 0.25, // Anteil, ab dem eine weitere Piste als Teil der Abfahrt genannt wird
    ABD_NEU: 0.2, // … und der Anteil, den sie neu (nicht schon von einer anderen Piste) abdeckt
    OSM_ABST_PISTE_M: 30,
    OSM_ABST_LIFT_M: 35,
    OSM_WINKEL_PISTE: 60, // Grad (ohne Vorzeichen)
    OSM_WINKEL_LIFT: 35,
    OSM_PROBE_M: 12, // m: Abstand der Probepunkte entlang der Spur
    OSM_MIN_WEG_M: 120, // m: kürzere Abfahrten und Lifte bekommen keinen Namen
  };

  /* ---------- Geo ---------- */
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

  /* ---------- GPX lesen ----------
     Wie GsRechnung.parseGpx (Zeit Pflicht, fehlende Höhe = zuletzt bekannte), dazu Geschwindigkeit (m/s) und Puls aus den Erweiterungen, wenn vorhanden (Garmin-Stil gpxtpx:speed / gpxtpx:hr, auch ohne Vorsatz). */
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
        lab[i] = d > C.LUECKE_PAUSE_S ? "S" : g >= C.LIFT_MIN_M ? "U" : g <= -C.AB_MIN_M ? "A" : "S";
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
        if (ds >= half / 2) {
          const g = ((alt[lo] - alt[hi]) / ds) * 100;
          if (g <= C.GEF_MAX) last = Math.max(-C.GEF_MAX, g); // Messfehler (über GEF_MAX): der letzte glaubwürdige Wert bleibt
        }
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
        lueckeS = 0,
        vmax = 0,
        hmax = -1e9,
        hmin = 1e9;
      for (let i = a; i <= e; i++) {
        if (i > a) {
          if (dt[i] > C.LUECKE_S) {
            luecke = true;
            lueckeS += dt[i];
          } else {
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
      s.lueckeS = lueckeS; // Zeit ohne Punkte (Lücken über 60 s) in diesem Abschnitt
      return s;
    });
    const NAME = {A: "abfahrt", U: "lift", S: "pause", F: "zwischen", R: "fahrt"};
    const abfahrten = [],
      lifte = [],
      aufstiege = [];
    /* Aufstieg zu Fuß (3.111.0): langsames Steigen ohne Lift, ohne Lücke; als Lift erkannt (steigt mit mindestens 0,3 m/s) oder als Zwischenstück (flacher Aufstieg) */
    const zuFuss = s => !s.luecke && s.dauerS >= C.FUSS_MIN_S && s.dHoehe >= C.FUSS_MIN_M && s.bewegtS >= s.dauerS * 0.5 && s.vAvgMs < C.FUSS_MS && s.dHoehe / s.dauerS >= 0.1;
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
          if (cum[j] - cum[i] >= C.STEIL_M - 1e-6) {
            const g = ((alt[i] - alt[j]) / (cum[j] - cum[i])) * 100;
            if (g <= C.GEF_MAX) gmax = Math.max(gmax, g);
          }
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
      } else if ((s.kind === "U" || s.kind === "F") && zuFuss(s)) {
        s.art = "aufstieg";
        s.nr = aufstiege.length + 1;
        s.aufstiegM = s.dHoehe;
        s.vAvgKmh = kmh(s.vAvgMs);
        for (let i = s.a; i < Math.min(s.b, n); i++) kindIdx[i] = 3; // gezeichnet wie ein Zwischenstück (kein Lift)
        aufstiege.push(s);
      } else if (s.kind === "U") {
        s.nr = lifte.length + 1;
        s.gewinnM = Math.max(0, s.dHoehe);
        s.vAvgKmh = kmh(s.vAvgMs);
        s.liftArt = s.vAvgMs >= C.SEILBAHN_MS ? "seilbahn" : s.vAvgMs >= C.GONDEL_MS ? "gondel" : "schlepp";
        lifte.push(s);
      }
    }
    const fahrten = abschnitte.filter(s => s.kind === "R");
    /* Gleiche Lifte erkennen (3.110.0): liegen Tal- und Bergstation zweier Lifte beide höchstens LIFT_GLEICH_M auseinander, ist es derselbe Lift; liftNr zählt die verschiedenen Lifte in der Reihenfolge der ersten Fahrt */
    const liftGruppen = [];
    for (const l of lifte) {
      const p0 = fixes[l.a],
        p1 = fixes[l.e];
      let g = liftGruppen.find(x => distanceM(x.lat0, x.lon0, p0.lat, p0.lon) <= C.LIFT_GLEICH_M && distanceM(x.lat1, x.lon1, p1.lat, p1.lon) <= C.LIFT_GLEICH_M);
      if (!g) {
        g = {nr: liftGruppen.length + 1, lat0: p0.lat, lon0: p0.lon, lat1: p1.lat, lon1: p1.lon, fahrten: 0, erste: l};
        liftGruppen.push(g);
      }
      g.fahrten++;
      l.liftNr = g.nr;
    }

    /* ---- Rollen der Zeit (3.111.0): Piste, Lift, Warten am Lift, Pause, Aufstieg zu Fuß, Übriges ---- */
    const BASIS = {A: "piste", U: "lift", S: "halt", F: "sonst", R: "sonst"};
    for (const s of abschnitte) s.rolle = s.art === "aufstieg" ? "aufstieg" : BASIS[s.kind];
    abschnitte.forEach((l, k) => {
      if (l.rolle !== "lift") return;
      const kette = [];
      let dsum = 0,
        mitStand = false;
      for (let j = k - 1; j >= 0; j--) {
        const q = abschnitte[j];
        if (!(q.kind === "S" || (q.kind === "F" && q.rolle === "sonst"))) break;
        if (distanceM(fixes[q.a].lat, fixes[q.a].lon, fixes[l.a].lat, fixes[l.a].lon) > C.WARTEN_M) break;
        dsum += q.dauerS;
        if (dsum > C.WARTEN_MAX_S || q.luecke && q.dauerS > C.LUECKE_PAUSE_S) break;
        kette.push(q);
        if (q.kind === "S") mitStand = true;
      }
      if (mitStand) {
        for (const q of kette) q.rolle = "warten";
        l.gewartet = true;
      }
    });
    for (const s of abschnitte) if (s.rolle === "halt") s.rolle = s.dauerS >= C.PAUSE_LANG_S ? "pause" : "sonst";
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
    /* Zeit je Rolle im aktiven Zeitraum (von der ersten Bewegung bis zur letzten; Stand davor und danach zählt nicht), Abschnitte an den Rändern abgeschnitten */
    const ROLLEN = ["piste", "lift", "warten", "pause", "aufstieg", "sonst"],
      tA = t[startIdx],
      tE = t[endeIdx],
      zeitRolle = {gesamt: 0, pauseOhneAufzeichnung: 0};
    for (const r of ROLLEN) zeitRolle[r] = 0;
    const zeitleiste = [];
    for (const s of abschnitte) {
      const a0 = Math.max(s.t0, tA),
        a1 = Math.min(s.t1, tE);
      if (a1 <= a0) continue;
      const d = (a1 - a0) / 1000;
      zeitRolle[s.rolle] += d;
      zeitRolle.gesamt += d;
      if (s.rolle === "pause") zeitRolle.pauseOhneAufzeichnung += Math.min(s.lueckeS, d);
      const l = zeitleiste[zeitleiste.length - 1];
      if (l && l.rolle === s.rolle && a0 - l.t1 < 1) l.t1 = a1;
      else zeitleiste.push({rolle: s.rolle, t0: a0, t1: a1});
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
      liftS: sum(lifte.map(x => x.dauerS)),
      pauseS: zeit("S"),
      zwischenS: zeit("F"),
      fahrtS: zeit("R"),
      zeit: zeitRolle,
      aufstiegAnzahl: aufstiege.length,
      aufstiegM: sum(aufstiege.map(x => x.aufstiegM)),
      wartenAnzahl: lifte.filter(x => x.gewartet).length, // Liftfahrten mit Warten davor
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
    return {fixes, t, alt, vz, vh, vKmh, gef, cum, kindIdx, abNr, abschnitte, abfahrten, lifte, aufstiege, liftGruppen, fahrten, zeitleiste, summary, startIdx, endeIdx};
  }

  /* Stufe nach Gefälle in Prozent: 0 grün, 1 blau, 2 rot, 3 schwarz */
  const stufeGef = p => (p < C.GEF_STUFEN[0] ? 0 : p < C.GEF_STUFEN[1] ? 1 : p < C.GEF_STUFEN[2] ? 2 : 3);
  const stufeTempo = kmh => (kmh < C.TEMPO_STUFEN[0] ? 0 : kmh < C.TEMPO_STUFEN[1] ? 1 : kmh < C.TEMPO_STUFEN[2] ? 2 : 3);
  const STUFE_NAME = ["gruen", "blau", "rot", "schwarz"];

  /* ---------- Farben der Spur (Karte und 3D) ----------
     modus: "tempo" (Vorgabe der Tagesübersicht) | "gefaelle" | "zeit" (Tageszeit). Rückgabe {modus, cls (Klasse je Punkt), farben, strich (gestrichelt), breite, namen}.
     Klassen 0…3 (Tempo, Gefälle) bzw. 0…4 (Tageszeit: fünf gleich lange Abschnitte des Tages) gelten für Abfahrten; danach Lift (kräftig, gestrichelt) und Zwischenstück/Pause/Fahrt (hellgrau).
     Das Zusatzmerkmal für Farbfehlsichtige ist die Linienbreite (je steiler bzw. schneller, desto breiter); dunkel = Nachtdarstellung (hellere Lifte). */
  const FARBEN_GEF = ["#2e9e4f", "#1f78d1", "#d62828", "#111111"],
    FARBEN_TEMPO = ["#2f7fe0", "#0f9d8a", "#f08c00", "#d9304f"],
    FARBEN_ZEIT = ["#e8890c", "#d6336c", "#8e44ad", "#2b6cb0", "#0b7a75"],
    FARBE_LIFT = "#323a47",
    FARBE_LIFT_NACHT = "#dfe4ec",
    FARBE_ZW = "#9aa1ab";
  const MODI = ["tempo", "gefaelle", "zeit"];
  function spur(a, modus, dunkel) {
    if (!MODI.includes(modus)) modus = "tempo";
    const n = a.fixes.length,
      nk = modus === "zeit" ? 5 : 4,
      cls = new Uint8Array(n),
      LIFT = nk,
      ZW = nk + 1,
      t0 = a.t[a.startIdx],
      dt = Math.max(1, a.t[a.endeIdx] - t0);
    for (let i = 0; i < n; i++) {
      const k = a.kindIdx[i];
      if (k === 0) cls[i] = modus === "tempo" ? stufeTempo(a.vKmh[i]) : modus === "zeit" ? Math.max(0, Math.min(4, Math.floor(((a.t[i] - t0) / dt) * 5))) : stufeGef(a.gef[i]);
      else if (k === 1) cls[i] = LIFT;
      else cls[i] = ZW;
    }
    const farben = (modus === "tempo" ? FARBEN_TEMPO : modus === "zeit" ? FARBEN_ZEIT : FARBEN_GEF).concat([dunkel ? FARBE_LIFT_NACHT : FARBE_LIFT, FARBE_ZW]),
      breite = (modus === "zeit" ? [4, 4, 4, 4, 4] : [3.4, 4.2, 5, 5.8]).concat([3.2, 2]),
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


  /* ---------- Namen und Pistenfarben aus OpenStreetMap (3.111.0) ----------
     Eingabe osm = {ways: [{k: "piste" | "lift", id, n (Name), r (Nummer), d (piste:difficulty), a (aerialway), g: [[lat, lon], …]}]} (Form der Antwort von GET /api/tours/<id>/ski-pisten).
     Ausgabe je Abfahrt und Lift {key, name, ref, stufe (0 grün … 3 schwarz, −1 unbekannt), art (Lift), abdeckung (0…1), namen: [{name, ref, stufe, abdeckung}]} oder null (keine sichere Zuordnung). */
  const OSM_STUFEN = {
    novice: 0, green: 0, gruen: 0, "grün": 0, vert: 0, verde: 0, anfaenger: 0, "anfänger": 0,
    easy: 1, blue: 1, blau: 1, bleu: 1, azul: 1, leicht: 1, facile: 1, "fácil": 1, facil: 1,
    intermediate: 2, red: 2, rot: 2, rouge: 2, rojo: 2, mittel: 2, moyen: 2, medio: 2,
    advanced: 3, expert: 3, black: 3, schwarz: 3, noir: 3, negro: 3, schwer: 3, difficile: 3, "difícil": 3, dificil: 3, extreme: 3,
  };
  /* piste:difficulty (englisch oder deutsch/französisch/spanisch, auch „blue;red“ = der erste Wert) → 0…3, sonst −1. Europäische Zuordnung: easy = blau, intermediate = rot, advanced = schwarz. */
  function pistenStufe(d) {
    if (d == null) return -1;
    const v = String(d)
      .toLowerCase()
      .split(/[;,/]/)[0]
      .trim();
    return Object.prototype.hasOwnProperty.call(OSM_STUFEN, v) ? OSM_STUFEN[v] : -1;
  }
  /* aerialway → Liftart: sessel, gondel, seilbahn, schlepp, band, kombi, standseil; Stützen, Stationen, Transportbahnen und Seilrutschen sind keine Lifte (null) */
  const OSM_LIFT = {chair_lift: "sessel", gondola: "gondel", cable_car: "seilbahn", mixed_lift: "kombi", drag_lift: "schlepp", "t-bar": "schlepp", "j-bar": "schlepp", platter: "schlepp", rope_tow: "schlepp", magic_carpet: "band", funicular: "standseil"};
  const liftArtOsm = a => (a != null && Object.prototype.hasOwnProperty.call(OSM_LIFT, String(a).toLowerCase()) ? OSM_LIFT[String(a).toLowerCase()] : null);

  /* Wege in ein Raster legen (Zellen von 60 m); je Art (piste, lift) eines */
  function osmIndex(osm, lat0, lon0) {
    const kx = RAD * R * Math.cos(lat0 * RAD),
      ky = RAD * R,
      CELL = 60,
      ix = {kx, ky, lat0, lon0, CELL, piste: new Map(), lift: new Map(), ways: [], n: {piste: 0, lift: 0}};
    for (const w of (osm && osm.ways) || []) {
      if (!w || !Array.isArray(w.g) || w.g.length < 2) continue;
      const kind = w.k === "lift" ? "lift" : "piste",
        stufe = kind === "piste" ? pistenStufe(w.d) : -1,
        art = kind === "lift" ? liftArtOsm(w.a) : null;
      if (kind === "lift" && !art) continue;
      const name = w.n ? String(w.n).trim() : "",
        ref = w.r ? String(w.r).trim() : "",
        key = name || (kind === "lift" ? "#" + (w.id != null ? w.id : ix.ways.length) : ref ? "r:" + ref : stufe >= 0 ? "d:" + stufe : null);
      if (key == null) continue; // ohne Namen, Nummer und Farbe sagt der Weg nichts
      const wi = ix.ways.length;
      ix.ways.push({key, name, ref, stufe, art, kind});
      ix.n[kind]++;
      let px = null,
        py = null;
      for (const q of w.g) {
        const x = (q[1] - lon0) * kx,
          y = (q[0] - lat0) * ky;
        if (!Number.isFinite(x) || !Number.isFinite(y)) {
          px = null;
          continue;
        }
        if (px !== null && (x !== px || y !== py)) {
          const L = Math.hypot(x - px, y - py),
            seg = {x1: px, y1: py, x2: x, y2: y, L, w: wi},
            c0 = Math.floor(Math.min(px, x) / CELL),
            c1 = Math.floor(Math.max(px, x) / CELL),
            r0 = Math.floor(Math.min(py, y) / CELL),
            r1 = Math.floor(Math.max(py, y) / CELL);
          for (let cx = c0; cx <= c1; cx++)
            for (let cy = r0; cy <= r1; cy++) {
              const k = cx + "," + cy,
                l = ix[kind].get(k);
              if (l) l.push(seg);
              else ix[kind].set(k, [seg]);
            }
        }
        px = x;
        py = y;
      }
    }
    return ix;
  }

  /* Probepunkte entlang eines Abschnitts: etwa alle OSM_PROBE_M Meter Weg, nur in Bewegung; je Punkt Lage (m) und Richtung (Einheitsvektor) */
  function osmProben(a, ix, i0, i1) {
    const P = [];
    let last = -1e9;
    for (let i = i0; i <= i1; i++) {
      if (a.vh[i] < C.STAND_MS) continue;
      if (a.cum[i] - last < C.OSM_PROBE_M) continue;
      last = a.cum[i];
      P.push({i, x: (a.fixes[i].lon - ix.lon0) * ix.kx, y: (a.fixes[i].lat - ix.lat0) * ix.ky});
    }
    for (let j = 0; j < P.length; j++) {
      const p = P[Math.max(0, j - 1)],
        q = P[Math.min(P.length - 1, j + 1)],
        L = Math.hypot(q.x - p.x, q.y - p.y);
      P[j].dx = L > 1 ? (q.x - p.x) / L : 0;
      P[j].dy = L > 1 ? (q.y - p.y) / L : 0;
    }
    return P;
  }

  /* Zuordnung eines Abschnitts zu den Wegen der Art kind ("piste" | "lift"); null, wenn nichts sicher passt */
  function osmZuordnen(a, ix, i0, i1, kind) {
    const maxD = kind === "lift" ? C.OSM_ABST_LIFT_M : C.OSM_ABST_PISTE_M,
      cosMin = Math.cos(((kind === "lift" ? C.OSM_WINKEL_LIFT : C.OSM_WINKEL_PISTE) * Math.PI) / 180),
      grid = ix[kind];
    if (!grid.size || a.cum[i1] - a.cum[i0] < C.OSM_MIN_WEG_M) return null;
    const P = osmProben(a, ix, i0, i1);
    if (P.length < 6) return null;
    const keys = new Map();
    P.forEach((p, j) => {
      const cx = Math.floor(p.x / ix.CELL),
        cy = Math.floor(p.y / ix.CELL),
        best = new Map(); // Schlüssel → kleinster Abstand an diesem Punkt
      for (let ax = cx - 1; ax <= cx + 1; ax++)
        for (let ay = cy - 1; ay <= cy + 1; ay++) {
          const l = grid.get(ax + "," + ay);
          if (!l) continue;
          for (const sg of l) {
            const vx = sg.x2 - sg.x1,
              vy = sg.y2 - sg.y1,
              t = Math.max(0, Math.min(1, ((p.x - sg.x1) * vx + (p.y - sg.y1) * vy) / (sg.L * sg.L))),
              d = Math.hypot(p.x - (sg.x1 + t * vx), p.y - (sg.y1 + t * vy));
            if (d > maxD) continue;
            if ((p.dx || p.dy) && Math.abs((vx * p.dx + vy * p.dy) / sg.L) < cosMin) continue; // quer zur Spur: keine Zuordnung
            const w = ix.ways[sg.w];
            if (!best.has(w.key) || best.get(w.key).d > d) best.set(w.key, {d, w});
          }
        }
      for (const [k, v] of best) {
        let e = keys.get(k);
        if (!e) keys.set(k, (e = {key: k, hits: new Set(), sumD: 0, first: j, name: "", ref: "", stufe: -1, art: null}));
        e.hits.add(j);
        e.sumD += v.d;
        if (v.w.name && !e.name) e.name = v.w.name;
        if (v.w.ref && !e.ref) e.ref = v.w.ref;
        if (v.w.stufe >= 0 && e.stufe < 0) e.stufe = v.w.stufe;
        if (v.w.art && !e.art) e.art = v.w.art;
      }
    });
    const N = P.length,
      liste = [...keys.values()].sort((x, y) => y.hits.size - x.hits.size || x.sumD / x.hits.size - y.sumD / y.hits.size);
    if (!liste.length || liste[0].hits.size / N < C.ABD_TEIL) return null;
    const top = liste[0],
      mD = e => e.sumD / e.hits.size;
    // zwei verschiedene Wege auf denselben Punkten mit fast gleichem Abstand: nicht raten
    for (const e of liste.slice(1)) {
      if (e.hits.size < top.hits.size * 0.8) break;
      let gemeinsam = 0;
      for (const j of e.hits) if (top.hits.has(j)) gemeinsam++;
      if (gemeinsam >= e.hits.size * 0.7 && Math.abs(mD(e) - mD(top)) < 4 && (e.name !== top.name || e.stufe !== top.stufe || e.art !== top.art)) return null;
    }
    const gewaehlt = [],
      gedeckt = new Set();
    for (const e of liste) {
      if (e.hits.size / N < C.ABD_TEIL && gewaehlt.length) continue;
      let neu = 0;
      for (const j of e.hits) if (!gedeckt.has(j)) neu++;
      if (gewaehlt.length && neu / N < C.ABD_NEU) continue;
      gewaehlt.push(e);
      for (const j of e.hits) gedeckt.add(j);
      if (gewaehlt.length >= 3) break;
    }
    if (gedeckt.size / N < C.ABD_MIN) return null;
    const namen = gewaehlt
      .slice()
      .sort((x, y) => x.first - y.first)
      .map(e => ({key: e.key, name: e.name, ref: e.ref, stufe: e.stufe, art: e.art, abdeckung: e.hits.size / N}));
    return {key: top.key, name: top.name, ref: top.ref, stufe: top.stufe >= 0 ? top.stufe : (namen.find(x => x.stufe >= 0) || {stufe: -1}).stufe, art: top.art, abdeckung: gedeckt.size / N, namen};
  }

  /* Alle Abfahrten und Lifte des Tages zuordnen. Rückgabe {abfahrten: [Ergebnis | null], lifte: [Ergebnis | null], gruppen: {liftNr: Ergebnis}, n: {abfahrten, lifte (zugeordnet)}} */
  function ordneZu(a, osm) {
    const out = {abfahrten: [], lifte: [], gruppen: {}, n: {abfahrten: 0, lifte: 0}};
    if (!osm || !Array.isArray(osm.ways) || !a.fixes.length) return (a.abfahrten.forEach(() => out.abfahrten.push(null)), a.lifte.forEach(() => out.lifte.push(null)), out);
    const f0 = a.fixes[a.startIdx],
      ix = osmIndex(osm, f0.lat, f0.lon);
    for (const s of a.abfahrten) out.abfahrten.push(osmZuordnen(a, ix, s.a, s.e, "piste"));
    for (const s of a.lifte) out.lifte.push(s.luecke ? null : osmZuordnen(a, ix, s.a, s.e, "lift"));
    // gleiche Lifte (Gruppe): das häufigste Ergebnis gilt für alle Fahrten
    const je = {};
    a.lifte.forEach((s, i) => {
      if (out.lifte[i]) (je[s.liftNr] = je[s.liftNr] || []).push(out.lifte[i]);
    });
    for (const nr of Object.keys(je)) {
      const z = {};
      for (const r of je[nr]) (z[r.key] = z[r.key] || {n: 0, r}).n++;
      out.gruppen[nr] = Object.values(z).sort((x, y) => y.n - x.n)[0].r;
    }
    a.lifte.forEach((s, i) => {
      if (!out.lifte[i] && out.gruppen[s.liftNr] && !s.luecke) out.lifte[i] = out.gruppen[s.liftNr];
    });
    out.n.abfahrten = out.abfahrten.filter(Boolean).length;
    out.n.lifte = out.lifte.filter(Boolean).length;
    return out;
  }
  /* Ergebnis an die Abschnitte hängen: s.osm (oder null); setzt auch g.osm der Liftgruppen. Mit osm = null werden alte Zuordnungen entfernt. */
  function osmAnwenden(a, osm) {
    const z = ordneZu(a, osm);
    a.abfahrten.forEach((s, i) => (s.osm = z.abfahrten[i]));
    a.lifte.forEach((s, i) => (s.osm = z.lifte[i]));
    for (const g of a.liftGruppen) g.osm = z.gruppen[g.nr] || null;
    return z.n;
  }


  root.SkiRechnung = {C, pistenStufe, liftArtOsm, ordneZu, osmAnwenden, distanceM, parseGpx, pruefe, bereinige, analyze, spur, profil, idxAt, stufeGef, stufeTempo, STUFE_NAME, MODI, FARBEN_GEF, FARBEN_TEMPO, FARBEN_ZEIT, FARBE_LIFT, FARBE_LIFT_NACHT, FARBE_ZW};
  if (typeof module !== "undefined" && module.exports) module.exports = root.SkiRechnung;
})(typeof window !== "undefined" ? window : globalThis);
