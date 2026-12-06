/* =====================  3.105.0 Gleitschirmflüge: Rechnung (GPX lesen, Flug auswerten, Streckenwertung, Wind)  =====================
   Portiert aus der Android-App „Flugbuch“ (js/core.js: parseGpx, analyze; js/xc.js: freeDistance, triangle, score, wind). Reine Logik ohne Browser-Abhängigkeit:
   läuft in der Seite (window.GsRechnung) und unter Node (tests/test_gleitschirm_3105.py). Ein Fix ist {t (ms, Unix), lat, lon, alt (m)}.
   Wörter wie im Leitfaden (Regel 38): Aufstieg (Summe aller Höhengewinne), Steigen/Sinken (m/s), Thermik, Gleitzahl, Strecke. Alles Ausgewertete ist eine Schätzung aus den GPS-Daten. */
(function (root) {
  "use strict";
  const RAD = Math.PI / 180,
    R = 6371000;

  /* ---------- Geo ---------- */
  const distanceM = (lat1, lon1, lat2, lon2) => {
    const dLat = (lat2 - lat1) * RAD,
      dLon = (lon2 - lon1) * RAD,
      a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * RAD) * Math.cos(lat2 * RAD) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
  };
  const bearing = (lat1, lon1, lat2, lon2) => {
    const dLon = (lon2 - lon1) * RAD,
      y = Math.sin(dLon) * Math.cos(lat2 * RAD),
      x = Math.cos(lat1 * RAD) * Math.sin(lat2 * RAD) - Math.sin(lat1 * RAD) * Math.cos(lat2 * RAD) * Math.cos(dLon);
    return ((Math.atan2(y, x) / RAD) + 360) % 360;
  };
  const angleDiff = (a, b) => {
    let d = (b - a) % 360;
    if (d > 180) d -= 360;
    if (d < -180) d += 360;
    return d;
  };

  /* ---------- GPX lesen ----------
     Liest alle Trackpunkte mit Zeit. Fehlt bei einzelnen Punkten die Höhe, gilt die zuletzt bekannte (nie 0 m mitten im Flug). Punkte mit gleicher oder früherer Zeit werden verworfen.
     Gibt {fixes, punkte, ohneZeit, ohneHoehe} zurück: „punkte“ = alle Trackpunkte der Datei, damit die Seite „keine Zeit“ und „keine Höhe“ unterscheiden kann. */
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
      raw.push({t, lat: +la[1], lon: +lo[1], alt: el ? +el[1] : null});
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

  /* Reicht die Datei für eine Flugauswertung? Gibt {ok: true} oder {ok: false, grund} mit grund = keine-zeit | keine-hoehe | zu-wenig | kein-flug zurück */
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
    if (f[f.length - 1].t - f[0].t < 60000 || mx - mn < 5) return {ok: false, grund: "kein-flug"};
    return {ok: true};
  }

  /* Mittlerer Abstand der Messpunkte in Sekunden (Median): sehr grobe Aufzeichnungen finden Thermiken schlechter */
  function takt(fixes) {
    if (fixes.length < 2) return 0;
    const d = [];
    for (let i = 1; i < fixes.length; i++) d.push((fixes[i].t - fixes[i - 1].t) / 1000);
    d.sort((a, b) => a - b);
    return d[d.length >> 1];
  }

  /* ---------- Auswertung ---------- */
  const C = {
    MOVING_MS: 3.3, // ab dieser Geschwindigkeit (m/s) gilt der Flug als in Bewegung
    MOVING_MIN_S: 15,
    CIRCLE_RATE: 6, // Grad/s Drehrate für „kreist“
    CIRCLE_MERGE_S: 8,
    CIRCLE_MIN_TURN: 270,
    THERMAL_MIN_S: 20,
    THERMAL_MAX_S: 1800,
    THERMAL_MIN_GAIN: 10,
    THERMAL_MIN_CLIMB: 0.1,
    GLIDE_MIN_S: 30,
    GAIN_HYST: 3,
    SOAR_BAND: 40,
    SOAR_MIN_S: 120,
  };

  function analyze(fixes) {
    const n = fixes.length;
    if (n < 2) throw new Error("Zu wenige Punkte");
    const t = fixes.map(f => f.t),
      alt = fixes.map(f => f.alt),
      stepDist = new Float64Array(n - 1),
      stepBrg = new Float64Array(n - 1),
      stepTurn = new Float64Array(n - 1);
    for (let i = 0; i < n - 1; i++) stepDist[i] = distanceM(fixes[i].lat, fixes[i].lon, fixes[i + 1].lat, fixes[i + 1].lon);
    let lastB = 0;
    for (let i = 0; i < n - 1; i++) {
      if (stepDist[i] >= 0.5) lastB = bearing(fixes[i].lat, fixes[i].lon, fixes[i + 1].lat, fixes[i + 1].lon);
      stepBrg[i] = lastB;
    }
    for (let i = 1; i < n - 1; i++) stepTurn[i] = stepDist[i] >= 0.5 && stepDist[i - 1] >= 0.5 ? angleDiff(stepBrg[i - 1], stepBrg[i]) : 0;
    const lowIdx = (i, w) => {
        let k = i;
        while (k > 0 && t[i] - t[k - 1] <= w) k--;
        return k;
      },
      highIdx = (i, w) => {
        let k = i;
        while (k < n - 1 && t[k + 1] - t[i] <= w) k++;
        return k;
      };
    const cumDist = new Float64Array(n),
      cumTurn = new Float64Array(n);
    for (let i = 1; i < n; i++) {
      cumDist[i] = cumDist[i - 1] + stepDist[i - 1];
      cumTurn[i] = cumTurn[i - 1] + stepTurn[i - 1];
    }
    const vario = new Float64Array(n),
      speed = new Float64Array(n),
      turnRate = new Float64Array(n);
    // Bei dünn aufgezeichneten Tracks (Lücken von vielen Sekunden) hat das Zeitfenster keinen Nachbarn: dann den nächsten Punkt nehmen.
    const win = (i, w) => {
      let lo = lowIdx(i, w),
        hi = highIdx(i, w);
      if (hi === lo) {
        lo = Math.max(0, i - 1);
        hi = Math.min(n - 1, i + 1);
      }
      return [lo, hi];
    };
    for (let i = 0; i < n; i++) {
      let [lo, hi] = win(i, 3000);
      vario[i] = hi > lo ? (alt[hi] - alt[lo]) / ((t[hi] - t[lo]) / 1000) : 0;
      [lo, hi] = win(i, 2000);
      speed[i] = hi > lo ? (cumDist[hi] - cumDist[lo]) / ((t[hi] - t[lo]) / 1000) : 0;
      lo = lowIdx(i, 4000);
      hi = highIdx(i, 4000);
      turnRate[i] = hi - lo >= 2 ? (cumTurn[hi - 1] - cumTurn[lo]) / ((t[hi - 1] - t[lo]) / 1000) : 0;
    }

    // Start und Landung: erste und letzte anhaltende Bewegung
    let takeoff = -1,
      landing = -1;
    for (let i = 0; i < n; ) {
      if (speed[i] >= C.MOVING_MS) {
        let j = i;
        while (j + 1 < n && speed[j + 1] >= C.MOVING_MS) j++;
        if ((t[j] - t[i]) / 1000 >= C.MOVING_MIN_S) {
          if (takeoff < 0) takeoff = i;
          landing = j;
        }
        i = j + 1;
      } else i++;
    }
    const detected = takeoff >= 0;
    if (!detected) {
      takeoff = 0;
      landing = n - 1;
    }

    // Kreisen
    const raw = [];
    for (let i = takeoff; i <= landing; ) {
      if (Math.abs(turnRate[i]) >= C.CIRCLE_RATE) {
        let j = i,
          k = i;
        while (k + 1 <= landing) {
          k++;
          if (Math.abs(turnRate[k]) >= C.CIRCLE_RATE) j = k;
          else if ((t[k] - t[j]) / 1000 > C.CIRCLE_MERGE_S) break;
        }
        raw.push({a: i, b: j});
        i = j + 1;
      } else i++;
    }
    const circ = raw.filter(s => {
      let sum = 0;
      for (let k = s.a; k < s.b; k++) sum += Math.abs(stepTurn[k]);
      return sum >= C.CIRCLE_MIN_TURN;
    });

    const thermals = [];
    for (const s of circ) {
      const dur = (t[s.b] - t[s.a]) / 1000,
        gain = alt[s.b] - alt[s.a];
      if (dur < C.THERMAL_MIN_S || dur > C.THERMAL_MAX_S) continue;
      if (gain < C.THERMAL_MIN_GAIN || gain / dur < C.THERMAL_MIN_CLIMB) continue;
      let sumAbs = 0,
        net = 0,
        maxV = -1e9,
        la = 0,
        lo = 0;
      for (let k = s.a; k <= s.b; k++) {
        if (k < n - 1) {
          sumAbs += Math.abs(stepTurn[k]);
          net += stepTurn[k];
        }
        maxV = Math.max(maxV, vario[k]);
        la += fixes[k].lat;
        lo += fixes[k].lon;
      }
      const cnt = s.b - s.a + 1,
        dir = Math.abs(net) < 0.5 * sumAbs ? "MIXED" : net > 0 ? "RIGHT" : "LEFT";
      thermals.push({
        startIdx: s.a,
        endIdx: s.b,
        durationS: dur,
        startAlt: alt[s.a],
        endAlt: alt[s.b],
        gain,
        avgClimb: gain / dur,
        maxClimb: maxV,
        turns: sumAbs / 360,
        direction: dir,
        lat: la / cnt,
        lon: lo / cnt,
      });
    }

    // Gleitflüge zwischen den Kreis-Abschnitten
    const glides = [],
      bounds = [];
    let from = takeoff;
    for (const s of circ) {
      bounds.push([from, s.a]);
      from = s.b;
    }
    bounds.push([from, landing]);
    for (const [a, b] of bounds) {
      if (b <= a) continue;
      const dur = (t[b] - t[a]) / 1000;
      if (dur < C.GLIDE_MIN_S) continue;
      const dist = cumDist[b] - cumDist[a],
        loss = alt[a] - alt[b];
      glides.push({startIdx: a, endIdx: b, durationS: dur, distanceM: dist, heightLoss: loss, ratio: loss >= 20 ? dist / loss : null, avgSpeedKmh: (dist / dur) * 3.6});
    }

    // Hangflug (Soaren): längere Abschnitte ohne Kreisen, in denen die Höhe in einem schmalen Band bleibt und hin und her geflogen wird
    const soaring = [],
      circAt = new Uint8Array(n);
    for (const c of circ) for (let k = c.a; k <= c.b; k++) circAt[k] = 1;
    {
      let i = takeoff;
      while (i < landing) {
        let hi = alt[i],
          lo = alt[i],
          j = i;
        while (j + 1 <= landing && !circAt[j + 1]) {
          const nh = Math.max(hi, alt[j + 1]),
            nl = Math.min(lo, alt[j + 1]);
          if (nh - nl > C.SOAR_BAND) break;
          hi = nh;
          lo = nl;
          j++;
        }
        const dur = (t[j] - t[i]) / 1000;
        let ok = false;
        if (j > i && dur >= C.SOAR_MIN_S) {
          let mnLa = 90,
            mxLa = -90,
            mnLo = 180,
            mxLo = -180;
          for (let k = i; k <= j; k++) {
            mnLa = Math.min(mnLa, fixes[k].lat);
            mxLa = Math.max(mxLa, fixes[k].lat);
            mnLo = Math.min(mnLo, fixes[k].lon);
            mxLo = Math.max(mxLo, fixes[k].lon);
          }
          const diag = distanceM(mnLa, mnLo, mxLa, mxLo),
            path = cumDist[j] - cumDist[i];
          ok = path >= 150 && path >= 2 * diag;
        }
        if (ok) {
          soaring.push({startIdx: i, endIdx: j, durationS: dur, minAlt: lo, maxAlt: hi, distanceM: cumDist[j] - cumDist[i]});
          i = j;
        } else i++;
      }
    }

    // Kennzahlen
    let maxAlt = -1e9,
      minAlt = 1e9,
      maxV = -1e9,
      minV = 1e9,
      climb = 0,
      ref = alt[takeoff],
      circTime = 0,
      maxDist = 0,
      maxSp = 0;
    for (let i = takeoff; i <= landing; i++) {
      maxAlt = Math.max(maxAlt, alt[i]);
      minAlt = Math.min(minAlt, alt[i]);
      maxV = Math.max(maxV, vario[i]);
      minV = Math.min(minV, vario[i]);
      maxSp = Math.max(maxSp, speed[i]);
      if (alt[i] > ref + C.GAIN_HYST) {
        climb += alt[i] - ref;
        ref = alt[i];
      } else if (alt[i] < ref - C.GAIN_HYST) ref = alt[i];
      maxDist = Math.max(maxDist, distanceM(fixes[takeoff].lat, fixes[takeoff].lon, fixes[i].lat, fixes[i].lon));
    }
    for (const s of circ) circTime += (t[s.b] - t[s.a]) / 1000;
    const durationS = (t[landing] - t[takeoff]) / 1000,
      trackLen = cumDist[landing] - cumDist[takeoff],
      glideS = glides.reduce((m, x) => m + x.durationS, 0),
      glideDist = glides.reduce((m, x) => m + x.distanceM, 0),
      glideLoss = glides.reduce((m, x) => m + (x.heightLoss > 0 ? x.heightLoss : 0), 0),
      thermalGain = thermals.reduce((m, x) => m + x.gain, 0),
      thermalS = thermals.reduce((m, x) => m + x.durationS, 0);
    const summary = {
      takeoffIdx: takeoff,
      landingIdx: landing,
      takeoffTimeMs: t[takeoff],
      landingTimeMs: t[landing],
      durationS,
      takeoffAlt: alt[takeoff],
      landingAlt: alt[landing],
      maxAlt,
      minAlt,
      totalClimb: climb,
      maxClimb: maxV,
      maxSink: minV,
      trackLengthM: trackLen,
      straightDistM: distanceM(fixes[takeoff].lat, fixes[takeoff].lon, fixes[landing].lat, fixes[landing].lon),
      maxDistFromTakeoffM: maxDist,
      circlingShare: durationS > 0 ? circTime / durationS : 0,
      soaringS: soaring.reduce((m, x) => m + x.durationS, 0),
      avgSpeedKmh: durationS > 0 ? (trackLen / durationS) * 3.6 : 0,
      maxSpeedKmh: maxSp * 3.6,
      thermalCount: thermals.length,
      bestThermalClimb: thermals.reduce((m, x) => Math.max(m, x.avgClimb), 0),
      avgThermalClimb: thermalS > 0 ? thermalGain / thermalS : 0,
      glideShare: durationS > 0 ? glideS / durationS : 0,
      glideRatio: glideLoss >= 20 ? glideDist / glideLoss : null,
      detectedTakeoff: detected,
      takeoffLat: fixes[takeoff].lat,
      takeoffLon: fixes[takeoff].lon,
      landingLat: fixes[landing].lat,
      landingLon: fixes[landing].lon,
    };
    return {vario, speed, turnRate, thermals, glides, soaring, summary};
  }

  /* ---------- Streckenwertung (Schätzung), Wind aus Thermikkreisen ---------- */
  const dist = distanceM;
  const brg = bearing;

  /* Punkte gleichmäßig ausdünnen (höchstens max), Indizes in fixes */
  function thin(fixes, i0, i1, max) {
    const n = i1 - i0 + 1,
      step = Math.max(1, Math.ceil(n / max)),
      idx = [];
    for (let i = i0; i <= i1; i += step) idx.push(i);
    if (idx[idx.length - 1] !== i1) idx.push(i1);
    return idx;
  }

  /* beste freie Strecke mit höchstens 3 Wendepunkten: Start -> W1 -> W2 -> W3 -> Ziel (Reihenfolge im Flug) */
  function freeDistance(fixes, i0, i1) {
    const idx = thin(fixes, i0, i1, 140),
      N = idx.length;
    if (N < 2) return {km: 0, pts: []};
    const D = [];
    for (let a = 0; a < N; a++) {
      D.push(new Float64Array(N));
      for (let b = a + 1; b < N; b++) D[a][b] = dist(fixes[idx[a]].lat, fixes[idx[a]].lon, fixes[idx[b]].lat, fixes[idx[b]].lon);
    }
    const L = 4,
      from = [],
      best = [];
    for (let l = 0; l <= L; l++) {
      from.push(new Int32Array(N).fill(-1));
      best.push(new Float64Array(N).fill(-1));
    }
    // best[l][p]: größte Länge mit genau l Teilstrecken, die in Punkt p endet (Start frei wählbar)
    for (let p = 0; p < N; p++) best[0][p] = 0;
    for (let l = 1; l <= L; l++)
      for (let p = 0; p < N; p++)
        for (let q = 0; q < p; q++) {
          if (best[l - 1][q] < 0) continue;
          const v = best[l - 1][q] + D[q][p];
          if (v > best[l][p]) {
            best[l][p] = v;
            from[l][p] = q;
          }
        }
    let bp = 0,
      bv = -1;
    for (let p = 0; p < N; p++)
      if (best[L][p] > bv) {
        bv = best[L][p];
        bp = p;
      }
    const pts = [bp];
    let p = bp;
    for (let l = L; l >= 1; l--) {
      p = from[l][p];
      pts.unshift(p);
    }
    return {km: bv / 1000, pts: pts.map(k => idx[k])};
  }

  /* bestes Dreieck (3 Wendepunkte aus dem Flug); FAI, wenn kürzeste Seite >= 28 % des Umfangs. Start/Ziel-Abstand wird nicht geprüft -> Schätzung */
  function triangle(fixes, i0, i1) {
    const idx = thin(fixes, i0, i1, 70),
      N = idx.length;
    if (N < 3) return null;
    const D = [];
    for (let a = 0; a < N; a++) {
      D.push(new Float64Array(N));
      for (let b = 0; b < N; b++) D[a][b] = a === b ? 0 : dist(fixes[idx[a]].lat, fixes[idx[a]].lon, fixes[idx[b]].lat, fixes[idx[b]].lon);
    }
    let bestF = null,
      bestA = null;
    for (let a = 0; a < N; a++)
      for (let b = a + 1; b < N; b++)
        for (let c = b + 1; c < N; c++) {
          const x = D[a][b],
            y = D[b][c],
            z = D[a][c],
            per = x + y + z,
            fai = Math.min(x, y, z) >= 0.28 * per;
          if (fai && (!bestF || per > bestF.per)) bestF = {per, a, b, c};
          if (!bestA || per > bestA.per) bestA = {per, a, b, c};
        }
    const mk = (tr, fai) => tr && {km: tr.per / 1000, fai, pts: [tr.a, tr.b, tr.c].map(k => idx[k])};
    return {fai: mk(bestF, true), flat: mk(bestA, false)};
  }

  /* Wertung wie XContest-Faktoren: frei 1,0 · flaches Dreieck 1,2 · FAI-Dreieck 1,4 Punkte je km (Schätzung) */
  function score(fixes, i0, i1) {
    const fr = freeDistance(fixes, i0, i1),
      tr = triangle(fixes, i0, i1) || {},
      out = [{kind: "free", km: fr.km, pts: fr.pts, f: 1.0}];
    if (tr.flat) out.push({kind: "flat", km: tr.flat.km, pts: tr.flat.pts, f: 1.2, closed: true});
    if (tr.fai) out.push({kind: "fai", km: tr.fai.km, pts: tr.fai.pts, f: 1.4, closed: true});
    for (const o of out) o.points = o.km * o.f;
    out.sort((a, b) => b.points - a.points);
    return out;
  }

  /* Wind aus dem Versatz der Thermikkreise: je Thermik Bodengeschwindigkeit über ganze Kreise, gemittelt als Vektor. Gibt {kmh, from, n} oder null. */
  function wind(fixes, thermals) {
    let sx = 0,
      sy = 0,
      w = 0,
      n = 0;
    for (const t of thermals) {
      if (t.turns < 2) continue;
      // Versatz zwischen erster und letzter Kreishälfte: Schwerpunkt der ersten und der letzten Hälfte der Punkte
      const a = t.startIdx,
        b = t.endIdx,
        m = Math.floor((a + b) / 2);
      if (b - a < 12) continue;
      const cen = (i, j) => {
        let la = 0,
          lo = 0,
          c = 0;
        for (let k = i; k <= j; k++) {
          la += fixes[k].lat;
          lo += fixes[k].lon;
          c++;
        }
        return [la / c, lo / c, (fixes[i].t + fixes[j].t) / 2];
      };
      const c1 = cen(a, m),
        c2 = cen(m + 1, b),
        dt = (c2[2] - c1[2]) / 1000;
      if (dt < 8) continue;
      const d = dist(c1[0], c1[1], c2[0], c2[1]),
        v = d / dt,
        bg = brg(c1[0], c1[1], c2[0], c2[1]);
      if (!isFinite(v) || v > 25) continue; // unplausibel (>90 km/h)
      const wt = t.durationS;
      sx += Math.sin(bg * RAD) * v * wt;
      sy += Math.cos(bg * RAD) * v * wt;
      w += wt;
      n++;
    }
    if (!n || !w) return null;
    const vx = sx / w,
      vy = sy / w,
      sp = Math.hypot(vx, vy),
      to = ((Math.atan2(vx, vy) / RAD) + 360) % 360;
    return {kmh: sp * 3.6, from: (to + 180) % 360, n};
  }
  /* Himmelsrichtung als Kürzel (deutsch: N, NO, O, SO, S, SW, W, NW) */
  const dirTxt = d => ["N", "NO", "O", "SO", "S", "SW", "W", "NW"][Math.round(d / 45) % 8];

  /* ---------- Hilfen für die Anzeige ---------- */
  /* Letzter Index mit Zeit <= tm (Binärsuche) */
  const idxAt = (fixes, tm) => {
    let lo = 0,
      hi = fixes.length - 1;
    while (lo < hi) {
      const m = (lo + hi + 1) >> 1;
      if (fixes[m].t <= tm) lo = m;
      else hi = m - 1;
    }
    return lo;
  };
  /* Profil auf höchstens `max` Spalten verdichten (Min/Max je Spalte): große Flüge (Sekundentakt, Stunden) bleiben flüssig. Spalten = {i (Index der höchsten Stelle), lo, hi, v} */
  function profil(fixes, vario, i0, i1, max) {
    const n = i1 - i0 + 1,
      cols = Math.min(max, n),
      out = [];
    for (let c = 0; c < cols; c++) {
      const a = i0 + Math.floor((c * n) / cols),
        b = Math.max(a, i0 + Math.floor(((c + 1) * n) / cols) - 1);
      let lo = 1e9,
        hi = -1e9,
        vs = 0;
      for (let k = a; k <= b; k++) {
        lo = Math.min(lo, fixes[k].alt);
        hi = Math.max(hi, fixes[k].alt);
        vs += vario[k];
      }
      out.push({i: a, lo, hi, v: vs / (b - a + 1)});
    }
    return out;
  }
  /* Variofarbe: grün steigt (ab +0,5 m/s), rot sinkt stark (ab −2 m/s), sonst weiß/neutral */
  const varioKlasse = v => (v >= 0.5 ? 1 : v <= -2 ? 2 : 0);

  root.GsRechnung = {distanceM, bearing, angleDiff, parseGpx, pruefe, takt, analyze, freeDistance, triangle, score, wind, dirTxt, idxAt, profil, varioKlasse, C};
  if (typeof module !== "undefined" && module.exports) module.exports = root.GsRechnung;
})(typeof window !== "undefined" ? window : globalThis);
