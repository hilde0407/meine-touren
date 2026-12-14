/* =====================  3.105.0 Gleitschirmflüge: 3D-Flug (einfache Ansicht und Geländeansicht); ab 3.107.0 Gelände und Kamera wie in Flugbuch  =====================
   Portiert aus der Android-App „Flugbuch“ (js/view3d.js: Pseudo-3D auf Canvas; js/terrain3d.js: WebGL-Gelände). Beide haben dieselbe Schnittstelle:
     new GsView3D(overlayCanvas, fixes, vario, sum, hooks)                  einfache Ansicht (Canvas 2D, keine Netzabrufe, läuft überall)
     new GsTerrain3D(glCanvas, overlayCanvas, fixes, vario, sum, hooks)     Gelände: Höhenmodell (AWS Terrain Tiles, Terrarium) als Netz, OSM-Karte oder Esri-Satellit als Textur, die Flugspur darüber.
   Ab 3.107.0 (alles aus Flugbuch js/terrain3d.js übernommen): feines Netz im Fluggebiet (bis 25 Höhenkacheln, Textur bis 16×16 Kacheln) UND grobe, deutlich größere Umgebung (loadOuter, Loch im Innennetz,
   Nebel), Mipmaps und anisotrope Filterung, dem Piloten folgende scharfe Bodenbilder (DET: Stufe 17 und 18, je 4×4 Kacheln, „Keine Bilddaten“-Erkennung beim Satellitenbild), Kamera Umkreisen (wie Flugbuch)
   und Kino (wechselnde Einstellungen); die Kamera-Rechnung steht in js/73-ansicht-bausteine.js (Kamera3D), das Vollbild dort (AnsichtVollbild). hooks.figur = {draw(ctx, proj, look, bank, k), look}: die im Kino gezeichnete Figur
   (Vorgabe: Gleitschirm, js/74-gleitschirm-figur.js; Ski Alpin: js/76-ski-figur.js). Test-Merker: hasSurround, getDet(), getShot(), getExag().
   Kacheln laden nur über den Kachel-Zwischenspeicher des eigenen Servers (/tiles/dem|osm|sat/z/x/y, wie die Karten und der 3D-Flug der Tour); der Browser spricht nie selbst mit Fremdservern.
   hooks: onReady(texOk), onFail(error) → die Seite zeigt dann die einfache Ansicht, onStyleFail(stil), onFrame(zustand) bei jedem Bild, onStop() am Ende der Wiedergabe.
   3.108.0 Parametrisierung für andere Sportarten (Ski Alpin); ohne diese Hooks verhält sich alles wie bisher (Gleitschirm):
     hooks.spur = {cls (Klasse je Punkt, Uint8Array), farben, strich (gestrichelt je Klasse), breite (je Klasse), halo (Farbe des Rands, Vorgabe dunkel)} statt der Variofarben; Wechsel mit setSpur(spur). An jeder Klassengrenze liegt ein Spurpunkt.
     hooks.figur.groesse (Größe der Figur in m, Vorgabe 11) und .ziel (Bildpunkte, Vorgabe 46) und .kmax (größter Maßstab, Vorgabe 12); hooks.aufGelaende = true: die Spur wird um die mittlere Abweichung zum Geländemodell
     verschoben (nur die Darstellung, die Zahlen bleiben); hooks.kamera = {skala (Abstände von Verfolger und Kino, Vorgabe 1), auge (Augenhöhe der Pilotensicht in m, Vorgabe 2)}.
   3.108.1 hooks.boden = {art (Uint8Array je Punkt: 0 Abfahrt, 1 Lift, 2 Pause, 3 Zwischenstück, 4 Fahrt), dunkel() → true bei dunklem Modus, look "schnee" | "karte", ueberhoehung}: Ansicht für Sportarten am Boden (Ski Alpin) statt Flug:
     die Spur liegt auf dem Gelände (Lifte hängen am Seil), die Figur steht am Boden (Neigung aus der Geländenormalen, Kurvenlage, Hocke bei Tempo), alle Kameras (Kamera3D.boden) bleiben über dem Gelände und haben freie Sicht auf den Sportler,
     Winterdarstellung (Schnee, Himmelsverlauf, Nacht) mit Umschalter setLook("schnee" | "karte"); verdeckte Teile der Spur sind blass. Test-Haken: getCam(), groundAt(x, y), simKamera(modus, zeiten, opt), getFigur(), spurHoehen(), getLook().
     Ohne hooks.boden bleibt alles wie bisher (Gleitschirm).
   3.109.0 (nur am Boden): setUebersicht({sel, fokus} | null) = ganzer Tag, keine Figur, Abfahrt gelb hervorgehoben; setFilm(Zeitraffer), setKinoUhr(ms), setView({yaw, pitch, zoom}), setTNow(ms), pick(x, y) → {nr, i, d}; hooks.onTap(treffer), hooks.boden.nr (Abfahrtsnummer je Punkt).
   Methoden: setT(ms) / getT(), play(an), speed (Flugsekunden je Sekunde), isPlaying(), zoomBy(f), turn(dyaw, dpitch), resetView(), setMode("orbit"|"chase"|"pilot") (nur Gelände; „pilot“ = Pilotensicht ab 3.105.5: Kamera am Gleitschirm, Blick in Flugrichtung, Kurs/Nick/Rollen aus GsRechnung.pilotKamera, Ziehen schaut sich um), setStyle("map"|"sat"),
   resize(), destroy(), state() → {t, idx, alt, vario, agl}. Zeichnet nur, was sich geändert hat (Bild auf Abruf, in der Wiedergabe mit requestAnimationFrame). Die Spur wird ausgedünnt
   (Douglas-Peucker in 3D, höchstens ~1400 Punkte): Flüge mit Sekundentakt und mehreren Stunden bleiben flüssig. */
(function (root) {
  "use strict";
  const KLASSE = ["#ffffff", "#3ddc84", "#ff5a5f"], // Variofarben: normal / steigt / sinkt stark (wie im Höhenprofil)
    varioCls = v => (v >= 0.5 ? 1 : v <= -2 ? 2 : 0);
  /* Spur-Darstellung: Vorgabe sind die Variofarben (Klasse aus dem Steigen); hooks.spur ersetzt sie (Klasse je Punkt, Farben, Strich, Breite) */
  function spurHelfer(hooks, vario) {
    const H = {
      sp: hooks.spur || null,
      cls(i) {
        return H.sp ? H.sp.cls[i] : varioCls(vario[i]);
      },
      farbe(c) {
        return H.sp ? H.sp.farben[c] || "#ffffff" : KLASSE[c];
      },
      strich(c) {
        return H.sp ? (H.sp.strich && H.sp.strich[c] ? [7, 6] : []) : [];
      },
      halo() {
        return (H.sp && H.sp.halo) || "rgba(0,0,0,.65)";
      },
      breite(c, d) {
        return H.sp && H.sp.breite && H.sp.breite[c] ? H.sp.breite[c] * (d / 3.5) : d;
      },
    };
    return H;
  }
  const TEX = {
    map: {url: (z, x, y) => `${TB()}tiles/osm/${z}/${x}/${y}`, attr: "© OpenStreetMap"},
    sat: {url: (z, x, y) => `${TB()}tiles/sat/${z}/${x}/${y}`, attr: "Esri, Maxar, Earthstar"},
  };
  const DEM = (z, x, y) => `${TB()}tiles/dem/${z}/${x}/${y}`;
  function TB() {
    return typeof TBASE === "string" ? TBASE : location.origin + location.pathname.replace(/[^/]*$/, "");
  }
  const mx = (lon, z) => ((lon + 180) / 360) * 2 ** z,
    my = (lat, z) => {
      const s = Math.sin((lat * Math.PI) / 180);
      return (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * 2 ** z;
    },
    lonOf = (x, z) => (x / 2 ** z) * 360 - 180,
    latOf = (y, z) => (180 / Math.PI) * Math.atan(Math.sinh(Math.PI - (2 * Math.PI * y) / 2 ** z));
  /* Kacheln über den eigenen Server, höchstens 10 gleichzeitig: die Zeitgrenze (20 s) läuft erst ab dem Start des Abrufs, nicht schon in der Warteschlange (das Gelände holt über 200 Kacheln auf einmal) */
  let ladend = 0;
  const warte = [];
  function loadImg(url) {
    return new Promise((res, rej) => {
      const los = () => {
        ladend++;
        let fin = false;
        const i = new Image(),
          fertig = fn => v => {
            if (fin) return;
            fin = true;
            clearTimeout(to);
            ladend--;
            if (warte.length) warte.shift()();
            fn(v);
          },
          to = setTimeout(() => {
            i.src = "";
            fertig(rej)(new Error("Kachel (Zeit abgelaufen)"));
          }, 20000);
        i.crossOrigin = "anonymous";
        i.referrerPolicy = "strict-origin-when-cross-origin"; // nur für die Weiterleitung zum Anbieter, wenn der Server keine Kachel hat (OSM sperrt Abrufe ohne Herkunft)
        i.onload = () => fertig(res)(i);
        i.onerror = () => fertig(rej)(new Error("Kachel"));
        i.src = url;
      };
      if (ladend < 10) los();
      else warte.push(los);
    });
  }
  // ---- kleine Matrix-Hilfen (spaltenweise, wie WebGL) ----
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
    dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
    cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
    norm = a => {
      const l = Math.hypot(a[0], a[1], a[2]) || 1;
      return [a[0] / l, a[1] / l, a[2] / l];
    };
  const mul = (a, b) => {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++)
      for (let r = 0; r < 4; r++) {
        let s = 0;
        for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k];
        o[c * 4 + r] = s;
      }
    return o;
  };
  const persp = (fov, asp, n, f) => {
    const t = 1 / Math.tan(fov / 2),
      o = new Float32Array(16);
    o[0] = t / asp;
    o[5] = t;
    o[10] = (f + n) / (n - f);
    o[11] = -1;
    o[14] = (2 * f * n) / (n - f);
    return o;
  };
  function lookAt(e, c, up) {
    const z = norm(sub(e, c)),
      x = norm(cross(up, z)),
      y = cross(z, x),
      o = new Float32Array(16);
    o[0] = x[0];
    o[4] = x[1];
    o[8] = x[2];
    o[12] = -dot(x, e);
    o[1] = y[0];
    o[5] = y[1];
    o[9] = y[2];
    o[13] = -dot(y, e);
    o[2] = z[0];
    o[6] = z[1];
    o[10] = z[2];
    o[14] = -dot(z, e);
    o[15] = 1;
    return o;
  }

  /* Gemeinsame Grundlage: Zeit, Wiedergabe, Gesten, Bild auf Abruf. cfg.draw() zeichnet; cfg.drag(dx, dy) dreht; cfg.zoom(f) zoomt. */
  function grundlage(self, o) {
    const {fixes, sum, overlay, hooks} = o,
      n = fixes.length;
    let t = fixes[sum.takeoffIdx].t,
      playing = false,
      raf = 0,
      pend = false,
      dead = false,
      lastPlay = 0;
    const tMin = fixes[sum.takeoffIdx].t,
      tMax = fixes[sum.landingIdx].t;
    const idxOf = tm => {
      let lo = 0,
        hi = n - 1;
      while (lo < hi) {
        const m = (lo + hi + 1) >> 1;
        if (fixes[m].t <= tm) lo = m;
        else hi = m - 1;
      }
      return lo;
    };
    self.speed = 60; // Flugsekunden pro Sekunde
    self.minT = tMin;
    self.maxT = tMax;
    self.getT = () => t;
    self.idxAt = idxOf;
    self.isDead = () => dead;
    self.setT = ms => {
      t = Math.max(tMin, Math.min(tMax, ms));
      self.redraw();
    };
    /* 3.109.0 Zeit setzen und sofort zeichnen (Tagesfilm: ein Bild je Schritt der Film-Uhr, kein zweites Bild über redraw) */
    self.setTNow = ms => {
      t = Math.max(tMin, Math.min(tMax, ms));
      if (!dead && !playing) o.paint();
    };
    self.redraw = () => {
      if (dead || pend || playing) return;
      pend = true;
      requestAnimationFrame(() => {
        pend = false;
        if (!dead && !playing) o.paint();
      });
    };
    self.now = () => {
      // sofort zeichnen (Tests, erste Anzeige)
      if (!dead) o.paint();
    };
    self.play = on => {
      if (on === playing) return;
      playing = on;
      cancelAnimationFrame(raf);
      if (!on) {
        o.paint();
        return;
      }
      if (t >= tMax) t = tMin;
      lastPlay = performance.now();
      const step = now => {
        if (!playing || dead) return;
        t += self.speed * Math.min(100, now - lastPlay);
        lastPlay = now;
        if (t >= tMax) {
          t = tMax;
          playing = false;
          o.paint();
          if (hooks.onStop) hooks.onStop();
          return;
        }
        o.paint();
        raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    };
    self.isPlaying = () => playing;
    self.destroy = () => {
      dead = true;
      playing = false;
      cancelAnimationFrame(raf);
    };
    // Gesten: ein Finger/Maus dreht und neigt, zwei Finger zoomen; Rad zoomt; Tasten wie die Knöpfe
    const ptrs = new Map();
    let lastD = 0;
    let tapS = null,
      lastTap = 0;
    overlay.addEventListener("pointerdown", e => {
      tapS = ptrs.size === 0 ? {x: e.clientX, y: e.clientY, t: Date.now()} : null; // ein Finger, kurz, ohne Ziehen = Tipp
      try {
        overlay.setPointerCapture(e.pointerId);
      } catch (x) {
        /* egal */
      }
      ptrs.set(e.pointerId, [e.clientX, e.clientY]);
      lastD = 0;
    });
    overlay.addEventListener("pointermove", e => {
      const p = ptrs.get(e.pointerId);
      if (!p) return;
      if (ptrs.size === 1) {
        o.drag(e.clientX - p[0], e.clientY - p[1]);
        ptrs.set(e.pointerId, [e.clientX, e.clientY]);
      } else {
        ptrs.set(e.pointerId, [e.clientX, e.clientY]);
        const [u, v] = [...ptrs.values()],
          d = Math.hypot(u[0] - v[0], u[1] - v[1]);
        if (lastD) o.zoom(d / lastD);
        lastD = d;
      }
    });
    const up = e => {
      const s = tapS;
      tapS = null;
      if (s && ptrs.size === 1 && e.type === "pointerup" && Date.now() - s.t < 350 && Math.hypot(e.clientX - s.x, e.clientY - s.y) < 8 && o.tap) {
        const now = Date.now(),
          dbl = now - lastTap < 320;
        lastTap = dbl ? 0 : now;
        const rc = overlay.getBoundingClientRect();
        o.tap(dbl, e.clientX - rc.left, e.clientY - rc.top);
      }
      ptrs.delete(e.pointerId);
      lastD = 0;
    };
    overlay.addEventListener("pointerup", up);
    overlay.addEventListener("pointercancel", up);
    overlay.addEventListener(
      "wheel",
      e => {
        e.preventDefault();
        o.zoom(e.deltaY < 0 ? 1.15 : 0.87);
      },
      {passive: false}
    );
    self.zoomBy = f => o.zoom(f);
    self.turn = (dyaw, dpitch) => o.turnBy(dyaw, dpitch);
    return {idxOf, time: () => t, isDead: () => dead};
  }

  /* Bildzustand für die Anzeige: Zeit seit Start, Höhe, Steigen, Höhe über Grund (nur Gelände) */
  function zustand(fixes, vario, sum, t, idxOf, agl) {
    const i = idxOf(t);
    return {t, idx: i, sec: Math.round((t - fixes[sum.takeoffIdx].t) / 1000), alt: fixes[i].alt, vario: vario[i], agl};
  }

  /* =======================  Einfache Ansicht (Canvas 2D)  ======================= */
  function GsView3D(canvas, fixes, vario, sum, hooks) {
    hooks = hooks || {};
    const SPH = spurHelfer(hooks, vario),
      self = this,
      ctx = canvas.getContext("2d"),
      n = fixes.length,
      lat0 = fixes[0].lat,
      lon0 = fixes[0].lon,
      kx = 111320 * Math.cos((lat0 * Math.PI) / 180),
      ky = 111320,
      pts = fixes.map(f => [(f.lon - lon0) * kx, (f.lat - lat0) * ky, f.alt]);
    let minX = 1e9,
      maxX = -1e9,
      minY = 1e9,
      maxY = -1e9,
      minZ = 1e9,
      maxZ = -1e9;
    for (let i = sum.takeoffIdx; i <= sum.landingIdx; i++) {
      const p = pts[i];
      minX = Math.min(minX, p[0]);
      maxX = Math.max(maxX, p[0]);
      minY = Math.min(minY, p[1]);
      maxY = Math.max(maxY, p[1]);
      minZ = Math.min(minZ, p[2]);
      maxZ = Math.max(maxZ, p[2]);
    }
    const cx = (minX + maxX) / 2,
      cy = (minY + maxY) / 2,
      cz = (minZ + maxZ) / 2,
      span = Math.max(maxX - minX, maxY - minY, 1),
      zex = Math.max(1.5, Math.min(4, span / Math.max(maxZ - minZ, 1) / 3)); // Überhöhung
    let yaw = -0.6,
      pitch = 0.9,
      zoom = 1,
      W = 0,
      H = 0,
      dpr = 1;
    const size = () => {
      dpr = window.devicePixelRatio || 1;
      const r = canvas.getBoundingClientRect();
      W = r.width;
      H = r.height;
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
    };
    const proj = (x, y, z) => {
      x -= cx;
      y -= cy;
      z = (z - cz) * zex;
      const c = Math.cos(yaw),
        s = Math.sin(yaw),
        rx = x * c - y * s,
        ry = x * s + y * c,
        cp = Math.cos(pitch),
        sp = Math.sin(pitch),
        sy = ry * sp + z * cp,
        sc = (Math.min(W, H) / (span * 1.5)) * zoom;
      return [W / 2 + rx * sc, H * 0.55 - sy * sc];
    };
    const takeoff = sum.takeoffIdx,
      landing = sum.landingIdx,
      stp = Math.max(1, Math.ceil((landing - takeoff) / 1200)); // viele Punkte: nur jeden stp-ten zeichnen
    let base = {
      idxOf: null,
    };
    let ueb = null; // 3.109.0 Tagesübersicht (wie GsTerrain3D.setUebersicht, ohne Gelände): ganze Spur, gewählte Abfahrt gelb unterlegt, keine Marke der aktuellen Stelle
    function paint() {
      if (!W) size();
      if (!W || !H) return;
      const tn = base.time(),
        end = ueb ? landing : base.idxOf(tn),
        fr = !ueb && end < n - 1 && fixes[end + 1].t > fixes[end].t ? (tn - fixes[end].t) / (fixes[end + 1].t - fixes[end].t) : 0,
        cur = end < n - 1 && !ueb ? [0, 1, 2].map(k => pts[end][k] + (pts[end + 1][k] - pts[end][k]) * fr) : pts[end].slice();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      // Bodenraster
      const raw = span / 3,
        mag = Math.pow(10, Math.floor(Math.log10(raw))),
        g = mag * (raw / mag > 5 ? 5 : raw / mag > 2 ? 2 : 1),
        ext = Math.ceil((span * 0.8) / g) * g;
      ctx.strokeStyle = "rgba(255,255,255,.14)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let u = -ext; u <= ext; u += g) {
        let a = proj(cx + u, cy - ext, minZ),
          b = proj(cx + u, cy + ext, minZ);
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
        a = proj(cx - ext, cy + u, minZ);
        b = proj(cx + ext, cy + u, minZ);
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
      }
      ctx.stroke();
      // Schatten (Spur auf dem Boden); am Boden (Ski) gibt es weder Schatten noch senkrechte Linien: die Spur liegt auf dem Gelände
      ctx.strokeStyle = hooks.boden ? "rgba(0,0,0,0)" : "rgba(0,0,0,.4)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = takeoff; i <= end; i += stp) {
        const p = proj(pts[i][0], pts[i][1], minZ);
        if (i === takeoff) ctx.moveTo(p[0], p[1]);
        else ctx.lineTo(p[0], p[1]);
      }
      const sh = proj(cur[0], cur[1], minZ);
      ctx.lineTo(sh[0], sh[1]);
      ctx.stroke();
      // Senkrechte Linien
      ctx.strokeStyle = hooks.boden ? "rgba(0,0,0,0)" : "rgba(255,255,255,.1)";
      ctx.beginPath();
      for (let i = takeoff; i <= end; i += 30 * stp) {
        const a = proj(pts[i][0], pts[i][1], pts[i][2]),
          b = proj(pts[i][0], pts[i][1], minZ);
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
      }
      ctx.stroke();
      if (ueb && ueb.sel) {
        // gewählte Abfahrt: dunkler Rand und gelber Streifen unter der Spur
        for (const [fb, lw] of [["rgba(0,0,0,.6)", 11], ["#ffd400", 7]]) {
          ctx.strokeStyle = fb;
          ctx.lineWidth = lw;
          ctx.lineCap = "round";
          ctx.setLineDash([]);
          ctx.beginPath();
          for (let i = Math.max(takeoff, ueb.sel[0]); i <= Math.min(landing, ueb.sel[1]); i++) {
            const p = proj(pts[i][0], pts[i][1], pts[i][2]);
            if (i === Math.max(takeoff, ueb.sel[0])) ctx.moveTo(p[0], p[1]);
            else ctx.lineTo(p[0], p[1]);
          }
          ctx.stroke();
        }
      }
      // Flugbahn in Variofarben (je Farbklasse zusammenhängend)
      ctx.lineWidth = 3;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      let prev = proj(pts[takeoff][0], pts[takeoff][1], pts[takeoff][2]),
        run = -1,
        pen = false;
      for (let i = takeoff + stp; i <= end + stp - 1; i += stp) {
        const k = Math.min(i, end),
          p = proj(pts[k][0], pts[k][1], pts[k][2]),
          c = SPH.cls(k);
        if (c !== run || !pen) {
          if (pen) ctx.stroke();
          ctx.strokeStyle = SPH.farbe(c);
          ctx.setLineDash(SPH.strich(c));
          ctx.lineWidth = SPH.breite(c, 3);
          ctx.beginPath();
          ctx.moveTo(prev[0], prev[1]);
          run = c;
          pen = true;
        }
        ctx.lineTo(p[0], p[1]);
        prev = p;
        if (k === end) break;
      }
      const cp = proj(cur[0], cur[1], cur[2]);
      if (pen) {
        if (!ueb) ctx.lineTo(cp[0], cp[1]);
        ctx.stroke();
      }
      ctx.setLineDash([]);
      // Start und aktuelle Position
      const s0 = proj(pts[takeoff][0], pts[takeoff][1], pts[takeoff][2]);
      ctx.fillStyle = "#9fb";
      ctx.beginPath();
      ctx.arc(s0[0], s0[1], 5, 0, 7);
      ctx.fill();
      if (!ueb) {
        ctx.fillStyle = "#ffb703";
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(cp[0], cp[1], 7, 0, 7);
        ctx.fill();
        ctx.stroke();
      }
      if (hooks.onFrame) hooks.onFrame(zustand(fixes, vario, sum, tn, base.idxOf, null));
    }
    base = grundlage(self, {
      fixes,
      sum,
      overlay: canvas,
      hooks,
      paint,
      drag: (dx, dy) => {
        yaw += dx * 0.01;
        pitch = Math.max(0.1, Math.min(1.5, pitch + dy * 0.006));
        self.redraw();
      },
      zoom: f => {
        zoom = Math.max(0.4, Math.min(6, zoom * f));
        self.redraw();
      },
      turnBy: (dy, dp) => {
        yaw += dy;
        pitch = Math.max(0.1, Math.min(1.5, pitch + dp));
        self.redraw();
      },
      tap: (dbl, px, py) => {
        if (!ueb) return;
        if (dbl) self.resetView();
        else if (hooks.onTap) hooks.onTap(self.pick(px, py));
      },
    });
    self.kind = "simple";
    self.setUebersicht = o => {
      if (!hooks.boden) return;
      ueb = o ? {sel: o.sel || null, fokus: o.fokus != null ? o.fokus : null} : null;
      self.redraw();
    };
    self.getUebersicht = () => (ueb ? {sel: ueb.sel ? ueb.sel.slice() : null, fokus: ueb.fokus} : null);
    self.setFilm = () => {};
    self.setKinoUhr = () => {};
    self.setView = (v, still) => {
      if (v.yaw !== undefined) yaw = v.yaw;
      if (v.pitch !== undefined) pitch = Math.max(0.1, Math.min(1.5, v.pitch));
      if (v.zoom !== undefined) zoom = Math.max(0.4, Math.min(6, v.zoom));
      if (!still) self.redraw();
    };
    self.pick = (px, py, maxD = 26) => {
      const B = hooks.boden;
      if (!B || !B.art) return null;
      let best = null,
        pa = null;
      for (let i = takeoff; i <= landing; i++) {
        const ab = B.art[i] === 0,
          q = ab ? proj(pts[i][0], pts[i][1], pts[i][2]) : null;
        if (ab && pa && B.art[i - 1] === 0 && (!B.nr || B.nr[i] === B.nr[i - 1])) {
          const dx = q[0] - pa[0],
            dy = q[1] - pa[1],
            L = dx * dx + dy * dy,
            u = L ? Math.max(0, Math.min(1, ((px - pa[0]) * dx + (py - pa[1]) * dy) / L)) : 0,
            d = Math.hypot(px - pa[0] - u * dx, py - pa[1] - u * dy);
          if (d <= maxD && (!best || d < best.d)) best = {nr: B.nr ? B.nr[i] : 0, i: u < 0.5 ? i - 1 : i, d};
        }
        pa = q;
      }
      return best;
    };
    self.setSpur = sp => {
      SPH.sp = sp || null;
      self.redraw();
    };
    self.exaggeration = zex;
    self.setMode = () => {};
    self.exaggerate = () => {};
    self.setStyle = () => {};
    self.resetView = () => {
      yaw = -0.6;
      pitch = 0.9;
      zoom = 1;
      self.redraw();
    };
    self.resize = () => {
      size();
      self.redraw();
    };
    self.state = () => zustand(fixes, vario, sum, base.time(), base.idxOf, null);
    self.getView = () => ({yaw, pitch, zoom});
    self.size = size;
    size();
    self.redraw();
  }

  /* =======================  Geländeansicht (WebGL)  ======================= */
  function GsTerrain3D(canvas, overlay, fixes, vario, sum, hooks) {
    hooks = hooks || {};
    const self = this,
      n = fixes.length,
      lat0 = fixes[0].lat,
      lon0 = fixes[0].lon,
      ky = 111320,
      kx = 111320 * Math.cos((lat0 * Math.PI) / 180),
      pts = fixes.map(f => [(f.lon - lon0) * kx, (f.lat - lat0) * ky, f.alt]),
      figur = hooks.figur || (root.GsGlider ? {draw: root.GsGlider.draw, look: root.GsGlider.DEF} : null),
      SPH = spurHelfer(hooks, vario),
      KAM = Object.assign({skala: 1, auge: 2}, hooks.kamera || {}),
      bd = !!hooks.boden,
      BD = hooks.boden || {};
    // ---- Flugspur ausdünnen (Douglas-Peucker in 3D, Meter), höchstens ~1400 Punkte; je Abschnitt Farbklasse nach mittlerem Steigen (mit hooks.spur: Klasse der Punkte, an jeder Klassengrenze ein Spurpunkt) ----
    const trkBauen = () => {
      const i0 = sum.takeoffIdx,
        i1 = Math.min(sum.landingIdx, n - 1),
        keep = new Uint8Array(n);
      const dp = tol => {
        keep.fill(0);
        keep[i0] = keep[i1] = 1;
        const st = [[i0, i1]];
        while (st.length) {
          const [i, j] = st.pop();
          if (j - i < 2) continue;
          const A = pts[i],
            B = pts[j],
            dx = B[0] - A[0],
            dy = B[1] - A[1],
            dz = B[2] - A[2],
            L = dx * dx + dy * dy + dz * dz;
          let md = 0,
            mi = -1;
          for (let k = i + 1; k < j; k++) {
            const P = pts[k];
            let t = L ? ((P[0] - A[0]) * dx + (P[1] - A[1]) * dy + (P[2] - A[2]) * dz) / L : 0;
            t = t < 0 ? 0 : t > 1 ? 1 : t;
            const d = Math.hypot(P[0] - A[0] - t * dx, P[1] - A[1] - t * dy, (P[2] - A[2] - t * dz) * 1.5);
            if (d > md) {
              md = d;
              mi = k;
            }
          }
          if (md > tol && mi > 0) {
            keep[mi] = 1;
            st.push([i, mi], [mi, j]);
          }
        }
        if (SPH.sp) for (let k = i0 + 1; k <= i1; k++) if (SPH.cls(k) !== SPH.cls(k - 1)) keep[k - 1] = keep[k] = 1; // Klassengrenzen (Gefälle, Lift …) bleiben scharf
        let c = 0;
        for (let k = i0; k <= i1; k++) c += keep[k];
        return c;
      };
      let tol = 1.2;
      while (dp(tol) > (bd ? 3000 : 1400) && tol < 80) tol *= 1.35;
      const idx = [];
      for (let k = i0; k <= i1; k++) if (keep[k]) idx.push(k);
      return idx;
    };
    const trkKlassen = trk => {
      const o = new Uint8Array(Math.max(0, trk.length - 1));
      for (let k = 0; k < o.length; k++) {
        if (SPH.sp) {
          o[k] = SPH.cls(trk[k]);
          continue;
        }
        let s2 = 0,
          c = 0;
        for (let i = trk[k]; i <= trk[k + 1]; i++) {
          s2 += vario[i];
          c++;
        }
        o[k] = varioCls(s2 / c);
      }
      return o;
    };
    let trk = trkBauen(),
      trkCls = trkKlassen(trk);
    let ready = false,
      W = 0,
      H = 0,
      dpr = 1,
      style = hooks.style && TEX[hooks.style] ? hooks.style : "map",
      yaw = 0.6,
      pitch = 0.55,
      zoom = 1,
      zex = bd && BD.ueberhoehung ? BD.ueberhoehung : 1.5,
      mode = "orbit",
      dprCap = 2,
      ftAvg = 0,
      ftN = 0,
      camLast = 0,
      frameLast = 0,
      cineT = 0,
      camNach = false,
      bankS = 0,
      sphR = 1,
      sphZ = 0,
      hdg = 0,
      pil = null, // Pilotensicht: {kurs, nick, rollen} (nachgeführt), pilT: Zeit des letzten Bildes, look*: Umschauen per Ziehen/Pfeiltasten, pilCam: letzter Kamerazustand (Tests)
      pilT = 0,
      pilNach = false,
      pilSpiel = false,
      ueb = null, // 3.109.0 Tagesübersicht: {sel: [i0, i1] | null, fokus: Punktindex | null}; ganze Spur, keine Figur, Umkreisen um die Mitte oder die gewählte Abfahrt
      filmSpeed = 0, // 3.109.0 Tagesfilm: Zeitraffer-Faktor (Aufzeichnungssekunden je Filmsekunde); > 0 behandelt die Kameras wie bei einer Wiedergabe mit diesem Tempo
      projFn = null,
      lookYaw = 0,
      lookPitch = 0,
      pilCam = null;
    const cam = Kamera3D.neu();
    const spd = () => (filmSpeed > 0 ? filmSpeed : self.speed);
    let skyP = null, skyU = null, skyB = null, lookW = bd && BD.look === "karte" ? "karte" : "schnee", camInfo = null, figInfo = null, simDt = 0, simClock = 0, hdgF = 0, hockeS = 0, bankB = 0, masten = [], seile = [], seilProbe = [], probeOn = false, subC = new Map();
    let gl, prog, minZ = 1e9, maxZ = -1e9, cx = 0, cy = 0, span = 1, midZ = 0, maxTex = 2048, MAXG = 250, mvp = null, inner = null, outer = null;
    const U = {};
    // zwei kleine, scharfe Bodenbilder (Stufe 17 und 18), die dem Piloten folgen
    const DET = [
      {z: 17, tex: null, rect: null, key: "", bad: "", busy: false, on: false, X: 0, Y: 0, st: ""},
      {z: 18, tex: null, rect: null, key: "", bad: "", busy: false, on: false, X: 0, Y: 0, st: ""},
    ];
    const TILES = new Map();
    const tile = url => {
      let p = TILES.get(url);
      if (!p) {
        if (TILES.size > 160) TILES.clear();
        p = loadImg(url);
        TILES.set(url, p);
        p.catch(() => TILES.delete(url));
      }
      return p;
    };

    // ---- Ausdehnung des Flugs ----
    let a = 90,
      b = -90,
      c = 180,
      d = -180;
    for (let i = sum.takeoffIdx; i <= sum.landingIdx; i++) {
      a = Math.min(a, fixes[i].lat);
      b = Math.max(b, fixes[i].lat);
      c = Math.min(c, fixes[i].lon);
      d = Math.max(d, fixes[i].lon);
    }
    const padLat = Math.max((b - a) * 0.2, 0.008),
      padLon = Math.max((d - c) * 0.2, 0.012);
    a -= padLat;
    b += padLat;
    c -= padLon;
    d += padLon;

    const size = () => {
      dpr = Math.min(window.devicePixelRatio || 1, dprCap);
      const r = canvas.getBoundingClientRect();
      W = r.width;
      H = r.height;
      for (const k of [canvas, overlay]) {
        k.width = Math.round(W * dpr);
        k.height = Math.round(H * dpr);
      }
      if (gl) gl.viewport(0, 0, canvas.width, canvas.height);
    };

    /** Höhenmodell für ein Gebiet laden und als Gitter aufbereiten. B = {a: Süd, b: Nord, c: West, d: Ost}. */
    async function makeMesh(B, maxTiles, maxG, zTop) {
      let zd = zTop;
      const cnt = z => (Math.floor(mx(B.d, z)) - Math.floor(mx(B.c, z)) + 1) * (Math.floor(my(B.a, z)) - Math.floor(my(B.b, z)) + 1);
      while (zd > 5 && cnt(zd) > maxTiles) zd--;
      const tx0 = Math.floor(mx(B.c, zd)),
        tx1 = Math.floor(mx(B.d, zd)),
        ty0 = Math.floor(my(B.b, zd)),
        ty1 = Math.floor(my(B.a, zd)),
        tw = tx1 - tx0 + 1,
        th = ty1 - ty0 + 1,
        dem = document.createElement("canvas");
      dem.width = tw * 256;
      dem.height = th * 256;
      const dc = dem.getContext("2d", {willReadFrequently: true});
      await Promise.all(
        [...Array(tw * th)].map(async (_, k) => {
          const x = tx0 + (k % tw),
            y = ty0 + Math.floor(k / tw);
          dc.drawImage(await loadImg(DEM(zd, x, y)), (x - tx0) * 256, (y - ty0) * 256);
        })
      );
      const px = dc.getImageData(0, 0, dem.width, dem.height).data,
        gnx = Math.min(maxG, tw * 256),
        gny = Math.min(maxG, th * 256),
        hgt = new Float32Array(gnx * gny),
        xs = new Float32Array(gnx),
        ys = new Float32Array(gny),
        e = (x, y) => {
          const i = (y * dem.width + x) * 4;
          return px[i] * 256 + px[i + 1] + px[i + 2] / 256 - 32768;
        },
        sample = (u, v) => {
          // u, v in 0..1 über das Kachelfeld
          const fx = u * (dem.width - 1),
            fy = v * (dem.height - 1),
            x0 = Math.floor(fx),
            y0 = Math.floor(fy),
            x1 = Math.min(dem.width - 1, x0 + 1),
            y1 = Math.min(dem.height - 1, y0 + 1),
            tx = fx - x0,
            ty = fy - y0;
          return (e(x0, y0) * (1 - tx) + e(x1, y0) * tx) * (1 - ty) + (e(x0, y1) * (1 - tx) + e(x1, y1) * tx) * ty;
        };
      for (let i = 0; i < gnx; i++) xs[i] = (lonOf(tx0 + (i / (gnx - 1)) * tw, zd) - lon0) * kx;
      for (let j = 0; j < gny; j++) ys[j] = (latOf(ty0 + (j / (gny - 1)) * th, zd) - lat0) * ky;
      let mn = 1e9,
        mxz = -1e9;
      for (let j = 0; j < gny; j++)
        for (let i = 0; i < gnx; i++) {
          const h = sample(i / (gnx - 1), j / (gny - 1));
          hgt[j * gnx + i] = h;
          if (h < mn) mn = h;
          if (h > mxz) mxz = h;
        }
      // Ecken: Position, Texturkoordinate, Normale (für die Schattierung)
      const inter = new Float32Array(gnx * gny * 8);
      for (let j = 0; j < gny; j++)
        for (let i = 0; i < gnx; i++) {
          const i0 = Math.max(0, i - 1),
            i1 = Math.min(gnx - 1, i + 1),
            j0 = Math.max(0, j - 1),
            j1 = Math.min(gny - 1, j + 1),
            nz0 = bd ? 1 : zex, // am Boden: Normalen in wahrer Höhe (die Schattierung überhöht der Shader), sonst wie bisher
            hx = ((hgt[j * gnx + i1] - hgt[j * gnx + i0]) * nz0) / (xs[i1] - xs[i0] || 1),
            hy = ((hgt[j1 * gnx + i] - hgt[j0 * gnx + i]) * nz0) / (ys[j1] - ys[j0] || -1),
            nn = norm([-hx, -hy, 1]),
            o = (j * gnx + i) * 8;
          inter[o] = xs[i];
          inter[o + 1] = ys[j];
          inter[o + 2] = hgt[j * gnx + i];
          inter[o + 3] = i / (gnx - 1);
          inter[o + 4] = j / (gny - 1);
          inter[o + 5] = nn[0];
          inter[o + 6] = nn[1];
          inter[o + 7] = nn[2];
        }
      return {zd, tx0, ty0, tw, th, gnx, gny, hgt, inter, x0: xs[0], x1: xs[gnx - 1], y0: ys[0], y1: ys[gny - 1], mn, mx: mxz, tex: null, texOk: false, hole: null};
    }
    function gpuMesh(M) {
      const {gnx, gny} = M,
        big = gnx * gny > 65535;
      M.buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, M.buf);
      gl.bufferData(gl.ARRAY_BUFFER, M.inter, gl.STATIC_DRAW);
      M.inter = null;
      const idx = big ? new Uint32Array((gnx - 1) * (gny - 1) * 6) : new Uint16Array((gnx - 1) * (gny - 1) * 6);
      let q = 0;
      for (let j = 0; j < gny - 1; j++)
        for (let i = 0; i < gnx - 1; i++) {
          const p0 = j * gnx + i,
            p1 = p0 + 1,
            p2 = p0 + gnx,
            p3 = p2 + 1;
          idx[q++] = p0;
          idx[q++] = p2;
          idx[q++] = p1;
          idx[q++] = p1;
          idx[q++] = p2;
          idx[q++] = p3;
        }
      M.idxBuf = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, M.idxBuf);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
      M.nIdx = idx.length;
      M.type = big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
      M.tex = gl.createTexture();
    }
    function drawMesh(M) {
      gl.bindBuffer(gl.ARRAY_BUFFER, M.buf);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, M.idxBuf);
      gl.vertexAttribPointer(U.p, 3, gl.FLOAT, false, 32, 0);
      gl.vertexAttribPointer(U.t, 2, gl.FLOAT, false, 32, 12);
      gl.vertexAttribPointer(U.n, 3, gl.FLOAT, false, 32, 20);
      gl.bindTexture(gl.TEXTURE_2D, M.tex);
      gl.uniform1f(U.hasTex, M.texOk ? 1 : 0);
      const h = M.hole;
      gl.uniform4f(U.hole, h ? h[0] : 0, h ? h[1] : 0, h ? h[2] : 0, h ? h[3] : 0);
      gl.drawElements(gl.TRIANGLES, M.nIdx, M.type, 0);
    }
    // Textur eines Netzes: Karte bzw. Satellitenbild feiner als das Höhenmodell, begrenzt auf side Kacheln je Seite und total insgesamt
    async function meshTex(M, st, side, total) {
      const {tx0, ty0, tw, th, zd} = M;
      side = Math.max(2, Math.min(side, Math.floor(maxTex / 256)));
      let zt = Math.min(zd + 4, 18);
      while (zt > zd && (tw << (zt - zd) > side || th << (zt - zd) > side || (tw << (zt - zd)) * (th << (zt - zd)) > total)) zt--;
      const f = 2 ** (zt - zd),
        ttw = tw * f,
        tth = th * f,
        tc = document.createElement("canvas");
      tc.width = ttw * 256;
      tc.height = tth * 256;
      const tcx = tc.getContext("2d");
      tcx.fillStyle = "#7a8f6a";
      tcx.fillRect(0, 0, tc.width, tc.height);
      let texOk = true;
      try {
        await Promise.all(
          [...Array(ttw * tth)].map(async (_, k) => {
            const x = tx0 * f + (k % ttw),
              y = ty0 * f + Math.floor(k / ttw);
            tcx.drawImage(await loadImg(TEX[st].url(zt, x, y)), (x - tx0 * f) * 256, (y - ty0 * f) * 256);
          })
        );
      } catch (e) {
        texOk = false;
      }
      if (texOk) {
        // auf Zweierpotenz skalieren, damit Mipmaps (scharf aus der Ferne, ohne Flimmern) möglich sind
        const pot = v => Math.min(maxTex, 2 ** Math.ceil(Math.log2(v))),
          pw = pot(tc.width),
          ph = pot(tc.height);
        if (pw === tc.width && ph === tc.height) return {tc, texOk, zt};
        const pc = document.createElement("canvas");
        pc.width = pw;
        pc.height = ph;
        const px2 = pc.getContext("2d");
        px2.imageSmoothingQuality = "high";
        px2.drawImage(tc, 0, 0, pw, ph);
        return {tc: pc, texOk, zt};
      }
      return {tc, texOk, zt};
    }
    function upload(t, tc, texOk) {
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, t);
      if (texOk) {
        try {
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, tc);
        } catch (e) {
          try {
            // zu wenig Speicher: halbe Auflösung versuchen
            const hc = document.createElement("canvas");
            hc.width = Math.max(256, tc.width >> 1);
            hc.height = Math.max(256, tc.height >> 1);
            hc.getContext("2d").drawImage(tc, 0, 0, hc.width, hc.height);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, hc);
          } catch (e2) {
            texOk = false;
          }
        }
      }
      if (!texOk) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([120, 140, 110, 255]));
      let mip = false;
      if (texOk) {
        try {
          gl.generateMipmap(gl.TEXTURE_2D);
          mip = true;
        } catch (e) {
          mip = false;
        }
      }
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      const ani = gl.getExtension("EXT_texture_filter_anisotropic") || gl.getExtension("WEBKIT_EXT_texture_filter_anisotropic");
      if (ani && texOk) gl.texParameterf(gl.TEXTURE_2D, ani.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(16, gl.getParameter(ani.MAX_TEXTURE_MAX_ANISOTROPY_EXT) || 1));
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      return texOk;
    }
    /** Scharfes Bodenbild um den Piloten (4×4 Kacheln der Stufe L.z) nachladen, wenn er den mittleren Bereich verlässt. */
    async function detUpdate(L, lon, lat) {
      if (L.busy) return;
      const fx = mx(lon, L.z),
        fy = my(lat, L.z);
      if (L.on && L.st === style && fx > L.X + 1 && fx < L.X + 3 && fy > L.Y + 1 && fy < L.Y + 3) return;
      const X = Math.round(fx) - 2,
        Y = Math.round(fy) - 2,
        st = style,
        key = st + L.z + "/" + X + "/" + Y;
      if (key === L.key || key === L.bad) return;
      L.busy = true;
      try {
        const cv = document.createElement("canvas");
        cv.width = cv.height = 1024;
        const c2 = cv.getContext("2d");
        await Promise.all(
          [...Array(16)].map(async (_, k) => {
            c2.drawImage(await tile(TEX[st].url(L.z, X + (k % 4), Y + (k >> 2))), (k % 4) * 256, (k >> 2) * 256);
          })
        );
        if (base.isDead() || st !== style) return;
        if (st === "sat") {
          // „Keine Bilddaten“-Kacheln sind einfarbig: dann lieber das gröbere Bild behalten
          const sc = document.createElement("canvas");
          sc.width = sc.height = 16;
          const s2 = sc.getContext("2d", {willReadFrequently: true});
          s2.drawImage(cv, 0, 0, 16, 16);
          const q = s2.getImageData(0, 0, 16, 16).data;
          let m = 0,
            v = 0;
          for (let i = 0; i < q.length; i += 4) m += q[i + 1];
          m /= 256;
          for (let i = 0; i < q.length; i += 4) v += (q[i + 1] - m) ** 2;
          if (v / 256 < 3) throw new Error("leer");
        }
        if (!L.tex) L.tex = gl.createTexture();
        if (!upload(L.tex, cv, true)) throw new Error("Textur");
        const xW = (lonOf(X, L.z) - lon0) * kx,
          yN = (latOf(Y, L.z) - lat0) * ky;
        L.rect = [xW, yN, 1 / ((lonOf(X + 4, L.z) - lon0) * kx - xW), 1 / (yN - (latOf(Y + 4, L.z) - lat0) * ky)];
        L.X = X;
        L.Y = Y;
        L.key = key;
        L.st = st;
        L.on = true;
        self.redraw();
      } catch (e) {
        L.bad = key;
      } finally {
        L.busy = false;
      }
    }
    /** Karte ↔ Satellit umschalten (Gelände bleibt). */
    self.setStyle = async st => {
      if (!ready || st === style || !TEX[st]) return;
      const r = await meshTex(inner, st, 16, 144);
      if (base.isDead()) return;
      if (!r.texOk) {
        if (hooks.onStyleFail) hooks.onStyleFail(st);
        return;
      }
      style = st;
      inner.texOk = upload(inner.tex, r.tc, true);
      self.texOk = inner.texOk;
      for (const L of DET) {
        L.on = false;
        L.key = L.bad = "";
      }
      self.redraw();
      if (outer) {
        const o = outer,
          r2 = await meshTex(o, st, 8, 64);
        if (!base.isDead() && style === st) {
          o.texOk = upload(o.tex, r2.tc, r2.texOk);
          self.redraw();
        }
      }
    };
    self.getStyle = () => style;
    self.attribution = () => TEX[style].attr + " · Höhen: AWS Terrain Tiles";

    async function build() {
      gl = canvas.getContext("webgl", {antialias: true, alpha: true, preserveDrawingBuffer: true});
      if (!gl) throw new Error("WebGL");
      const u32 = !!gl.getExtension("OES_element_index_uint");
      maxTex = Math.min(4096, gl.getParameter(gl.MAX_TEXTURE_SIZE) || 2048);
      MAXG = u32 ? (bd ? 420 : 320) : 250; // Gitterpunkte je Seite (Uint16-Indizes erlauben nur 250); am Boden feiner, der Skifahrer steht auf dem Netz
      // Fluggebiet: höchstens 25 Höhenkacheln
      const M = await makeMesh({a, b, c, d}, 25, MAXG, 14);
      if (base.isDead()) return;
      minZ = M.mn;
      maxZ = M.mx;
      const t0 = await meshTex(M, style, 16, 144);
      if (base.isDead()) return;
      // Zentrum / Größe
      let mnx = 1e9,
        mxx = -1e9,
        mny = 1e9,
        mxy = -1e9;
      for (let i = sum.takeoffIdx; i <= sum.landingIdx; i++) {
        mnx = Math.min(mnx, pts[i][0]);
        mxx = Math.max(mxx, pts[i][0]);
        mny = Math.min(mny, pts[i][1]);
        mxy = Math.max(mxy, pts[i][1]);
      }
      cx = (mnx + mxx) / 2;
      cy = (mny + mxy) / 2;
      span = Math.max(mxx - mnx, mxy - mny, 800);
      // WebGL
      const sh = (t, s) => {
        const o = gl.createShader(t);
        gl.shaderSource(o, s);
        gl.compileShader(o);
        if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o));
        return o;
      };
      prog = gl.createProgram();
      gl.attachShader(
        prog,
        sh(
          gl.VERTEX_SHADER,
          "attribute vec3 p;attribute vec2 t;attribute vec3 n;uniform mat4 m;uniform float ze;uniform float z0;varying vec2 vt;varying vec3 vn;varying float vh;varying vec2 vw;varying float vd;void main(){vt=t;vn=n;vh=p.z;vw=p.xy;gl_Position=m*vec4(p.xy,(p.z-z0)*ze,1.0);vd=gl_Position.w;}"
        )
      );
      gl.attachShader(
        prog,
        sh(
          gl.FRAGMENT_SHADER,
          "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\nvarying vec2 vt;varying vec3 vn;varying float vh;varying vec2 vw;varying float vd;uniform sampler2D s;uniform sampler2D d1;uniform sampler2D d2;uniform float hasTex;uniform float zf0;uniform float zf1;uniform float a1;uniform float a2;uniform float fog;uniform vec4 r1;uniform vec4 r2;uniform vec4 hole;uniform vec3 sky;uniform float wi;uniform float nacht;uniform float rel;" +
            "float edge(vec2 u){vec2 q=min(u,1.0-u);return smoothstep(0.0,0.12,min(q.x,q.y));}" +
            "float hsh(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}float vnz(vec2 p){vec2 i=floor(p);vec2 f=fract(p);vec2 u=f*f*(3.0-2.0*f);return mix(mix(hsh(i),hsh(i+vec2(1.0,0.0)),u.x),mix(hsh(i+vec2(0.0,1.0)),hsh(i+vec2(1.0,1.0)),u.x),u.y);}" +
            "void main(){if(hole.z>hole.x&&vw.x>hole.x&&vw.x<hole.z&&vw.y>hole.y&&vw.y<hole.w)discard;" +
            "vec3 L=normalize(vec3(-0.5,-0.6,0.7));float rr=rel>0.0?rel:1.0;float l=0.45+0.75*max(dot(normalize(vec3(vn.xy*rr,vn.z)),L),0.0);vec3 tx=texture2D(s,vt).rgb;" +
            "if(a1>0.0){vec2 u=vec2((vw.x-r1.x)*r1.z,(r1.y-vw.y)*r1.w);tx=mix(tx,texture2D(d1,u).rgb,edge(u)*a1);}" +
            "if(a2>0.0){vec2 u=vec2((vw.x-r2.x)*r2.z,(r2.y-vw.y)*r2.w);tx=mix(tx,texture2D(d2,u).rgb,edge(u)*a2);}" +
            // Winter (nur Ansichten am Boden, wi = 1): Schnee mit bläulichen Schatten aus der Geländeform, steile Flanken als dunkler Fels, das Kartenbild nur als schwache Helligkeitszeichnung
            "if(wi>0.5){vec3 N=normalize(vn);float ts=length(N.xy)/max(N.z,0.05);vec3 N2=normalize(vec3(N.xy*rel,N.z));vec3 Ls=normalize(vec3(-0.62,-0.5,0.55));float dl=dot(N2,Ls);float sh=clamp(dl,0.0,1.0);" +
            "float lum=dot(tx,vec3(0.299,0.587,0.114));vec3 col=mix(vec3(0.66,0.72,0.84),vec3(0.99,0.995,1.0),smoothstep(0.02,0.6,dl));" +
            "float rk=smoothstep(0.6,1.1,ts);vec3 rock=vec3(0.30,0.31,0.35)*(0.55+0.9*sh);col=mix(col,rock,rk*0.92);" +
            "float tone=clamp(0.8+0.6*(lum-0.38),0.68,1.05);col*=mix(1.0,tone,0.6*hasTex);col=mix(col,col*(0.55+0.9*tx),0.05*hasTex);" +
            "float rip=0.5+0.5*sin(vw.x*0.37+sin(vw.y*0.11)*2.0)*sin(vw.y*0.29+sin(vw.x*0.13)*2.0);col*=1.0-0.03*rip*(1.0-rk)*clamp(1.0-vd/500.0,0.0,1.0);" +
            "float gn=vnz(vw*1.3);float gm=vnz(vw/9.0);col*=1.0+((gn-0.5)*0.06*clamp(1.0-vd/60.0,0.0,1.0)+(gm-0.5)*0.07*clamp(1.0-vd/500.0,0.0,1.0))*(1.0-rk);" +
            "col*=mix(vec3(1.0),vec3(0.4,0.48,0.66),nacht);gl_FragColor=vec4(mix(col,sky,1.0-exp(-vd*fog)),1.0);return;}" +
            "vec3 base=mix(mix(vec3(0.35,0.5,0.3),vec3(0.62,0.58,0.5),clamp((vh-zf0)/(zf1-zf0),0.0,1.0)),tx,hasTex);gl_FragColor=vec4(mix(base*l,sky,1.0-exp(-vd*fog)),1.0);}"
        )
      );
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("Shader");
      gl.useProgram(prog);
      for (const k of ["m", "ze", "z0", "hasTex", "zf0", "zf1", "a1", "a2", "fog", "r1", "r2", "hole", "sky", "s", "d1", "d2", "wi", "nacht", "rel"]) U[k] = gl.getUniformLocation(prog, k);
      for (const k of ["p", "t", "n"]) {
        U[k] = gl.getAttribLocation(prog, k);
        gl.enableVertexAttribArray(U[k]);
      }
      gl.uniform1i(U.s, 0);
      gl.uniform1i(U.d1, 1);
      gl.uniform1i(U.d2, 2);
      if (bd) {
        // Himmel mit Verlauf (Horizont-Dunst bis Zenit), gezeichnet hinter dem Gelände
        const sp = gl.createProgram();
        gl.attachShader(sp, sh(gl.VERTEX_SHADER, "attribute vec2 p;varying vec2 q;void main(){q=p;gl_Position=vec4(p,1.0,1.0);}"));
        gl.attachShader(
          sp,
          sh(
            gl.FRAGMENT_SHADER,
            "precision mediump float;varying vec2 q;uniform vec3 cf;uniform vec3 cr;uniform vec3 cu;uniform vec3 hz;uniform vec3 zn;uniform vec2 tf;void main(){vec3 d=normalize(cf+cr*(q.x*tf.x)+cu*(q.y*tf.y));float e=d.z;vec3 c=mix(hz,zn,pow(clamp(e*2.2,0.0,1.0),0.6));gl_FragColor=vec4(c,1.0);}"
          )
        );
        gl.bindAttribLocation(sp, 0, "p");
        gl.linkProgram(sp);
        if (gl.getProgramParameter(sp, gl.LINK_STATUS)) {
          skyP = sp;
          skyU = {};
          for (const k of ["cf", "cr", "cu", "hz", "zn", "tf"]) skyU[k] = gl.getUniformLocation(sp, k);
          skyB = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, skyB);
          gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
        }
        gl.useProgram(prog);
      }
      gpuMesh(M);
      M.texOk = upload(M.tex, t0.tc, t0.texOk);
      self.texOk = M.texOk;
      inner = M;
      if (bd) bodenSpur();
      if (hooks.aufGelaende) {
        // Darstellung: die Spur um die mittlere Abweichung (Median) zum Geländemodell verschieben, damit der Läufer auf dem Boden steht; die Messwerte bleiben unverändert
        const dz = [];
        for (let i = sum.takeoffIdx; i <= sum.landingIdx; i += Math.max(1, Math.round((sum.landingIdx - sum.takeoffIdx) / 400))) dz.push(groundAt(pts[i][0], pts[i][1]) - pts[i][2]);
        dz.sort((x, y) => x - y);
        self.hoehenVersatz = dz.length ? dz[dz.length >> 1] : 0;
        for (const p of pts) p[2] += self.hoehenVersatz;
      }
      gl.uniform1f(U.zf0, minZ);
      gl.uniform1f(U.zf1, maxZ + 1);
      gl.enable(gl.DEPTH_TEST);
      {
        let g = 0,
          t2 = 0,
          k = 0;
        for (let i = sum.takeoffIdx; i <= sum.landingIdx; i += 10) {
          g += groundAt(pts[i][0], pts[i][1]);
          t2 += pts[i][2];
          k++;
        }
        midZ = (g + t2) / (2 * k);
      }
      size();
      ready = true;
      if (hooks.onReady) hooks.onReady(M.texOk);
      self.now();
      loadOuter();
    }
    /** Spur für den Boden: jeder Punkt liegt 12 cm über dem Schnee (Darstellung; die Messwerte bleiben), Lifte hängen etwa 7 m über dem geglätteten Gelände am Seil, mit sanftem Auf- und Ablauf an den Stationen. */
    function bodenSpur() {
      subC = new Map();
      const art = BD.art,
        gz = new Float32Array(n),
        cum = new Float32Array(n);
      for (let i = 0; i < n; i++) {
        gz[i] = groundAt(pts[i][0], pts[i][1]);
        if (i) cum[i] = cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      }
      const glatt = i => {
        // Mittel der Geländehöhe über etwa ±120 m Weg
        let a = i,
          b = i,
          s2 = gz[i],
          c = 1;
        while (a > 0 && cum[i] - cum[a - 1] <= 120) s2 += gz[--a], c++;
        while (b < n - 1 && cum[b + 1] - cum[i] <= 120) s2 += gz[++b], c++;
        return s2 / c;
      };
      const dz = [];
      for (let i = 0; i < n; i++) {
        if (art && art[i] === 1) continue;
        pts[i][2] = gz[i] + 0.12;
      }
      for (let i = 0; i < n; ) {
        if (!(art && art[i] === 1)) {
          i++;
          continue;
        }
        let j = i;
        while (j + 1 < n && art[j + 1] === 1) j++;
        for (let k = i; k <= j; k++) {
          const d = Math.min(cum[k] - cum[i], cum[j] - cum[k]),
            r = Math.max(0, Math.min(1, d / 60)),
            ramp = r * r * (3 - 2 * r),
            seil = Math.max(glatt(k) + 7.5, gz[k] + 6.5);
          pts[k][2] = gz[k] + 0.12 + (seil - gz[k] - 0.12) * ramp;
        }
        i = j + 1;
      }
      // Seile und Stützen: je Lift eine dichte Linie (alle etwa 14 m) längs der Spur; das Seil liegt überall mindestens 6 m über dem Gelände (auch zwischen den Messpunkten), Durchhang nur nach oben begrenzt;
      // die Stützen (alle etwa 90 m) stehen auf dem Gelände und reichen bis ans Seil
      masten = [];
      seile = [];
      for (let i = 0; i < n; ) {
        if (!(art && art[i] === 1)) {
          i++;
          continue;
        }
        let j = i;
        while (j + 1 < n && art[j + 1] === 1) j++;
        const dicht = [];
        for (let k = i; k < j; k++) {
          const L = cum[k + 1] - cum[k],
            m = Math.max(1, Math.ceil(L / 14));
          for (let q = 0; q < m; q++) {
            const w = q / m,
              x = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * w,
              y = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * w,
              g = groundAt(x, y);
            dicht.push({x, y, g, z: pts[k][2] + (pts[k + 1][2] - pts[k][2]) * w, d: cum[k] - cum[i] + L * w});
          }
        }
        dicht.push({x: pts[j][0], y: pts[j][1], g: gz[j], z: pts[j][2], d: cum[j] - cum[i]});
        const D = dicht[dicht.length - 1].d;
        for (let r = 0; r < 2; r++) {
          // Seil über dem Gelände halten (Station: Auf- und Ablauf über 40 m ausgenommen), dann etwas glätten
          for (const q of dicht) {
            const f = Math.max(0, Math.min(1, Math.min(q.d, D - q.d) / 40));
            q.z = Math.max(q.z, q.g + 0.12 + (6.2 - 0.12) * f);
          }
          if (r === 0) {
            const z0 = dicht.map(q => q.z);
            for (let k = 1; k < dicht.length - 1; k++) dicht[k].z = (z0[k - 1] + z0[k] + z0[k + 1]) / 3;
          }
        }
        seile.push(dicht);
        const run = [];
        let nextD = 0;
        for (let k = 0; k < dicht.length; k++) {
          if (dicht[k].d >= nextD || k === dicht.length - 1) {
            run.push({x: dicht[k].x, y: dicht[k].y, g: dicht[k].g, z: dicht[k].z});
            nextD = dicht[k].d + 90;
          }
        }
        masten.push(run);
        i = j + 1;
      }
      trk = trkBauen();
      trkCls = trkKlassen(trk);
      self.trackPoints = trk.length;
    }
    // Umgebung: deutlich größeres Gebiet in gröberer Auflösung, wird nachgeladen, sobald das Fluggebiet steht
    async function loadOuter() {
      try {
        const ph = Math.max(b - a, 0.05),
          pw = Math.max(d - c, 0.075),
          M = await makeMesh({a: a - ph, b: b + ph, c: c - pw, d: d + pw}, 16, 180, Math.max(6, inner.zd - 1));
        if (base.isDead()) return;
        const t = await meshTex(M, style, 8, 64);
        if (base.isDead()) return;
        gpuMesh(M);
        M.texOk = upload(M.tex, t.tc, t.texOk);
        // im Fluggebiet zeichnet nur das feine Netz; ein schmaler Rand überlappt, damit keine Lücke entsteht
        const cw = (Math.abs(M.x1 - M.x0) / (M.gnx - 1)) * 1.5,
          ch = (Math.abs(M.y0 - M.y1) / (M.gny - 1)) * 1.5;
        M.hole = [Math.min(inner.x0, inner.x1) + cw, Math.min(inner.y0, inner.y1) + ch, Math.max(inner.x0, inner.x1) - cw, Math.max(inner.y0, inner.y1) - ch];
        outer = M;
        self.hasSurround = true;
        self.redraw();
      } catch (e) {
        console.warn("Umgebung:", e && e.message); // Umgebung ist Zugabe: ohne sie bleibt das feine Netz
      }
    }

    // Höhe des Geländes an Position (Meter-Koordinaten), zwischen den Gitterpunkten gemittelt
    function gAt(M, x, y, clamp) {
      let fx = ((x - M.x0) / (M.x1 - M.x0)) * (M.gnx - 1),
        fy = ((y - M.y0) / (M.y1 - M.y0)) * (M.gny - 1);
      if (fx < 0 || fy < 0 || fx > M.gnx - 1 || fy > M.gny - 1) {
        if (!clamp) return null;
        fx = Math.max(0, Math.min(M.gnx - 1, fx));
        fy = Math.max(0, Math.min(M.gny - 1, fy));
      }
      const i = Math.min(M.gnx - 2, Math.floor(fx)),
        j = Math.min(M.gny - 2, Math.floor(fy)),
        u = fx - i,
        v = fy - j,
        o = j * M.gnx + i,
        h = M.hgt;
      if (bd) {
        // am Boden: genau die gezeichneten Dreiecke (Diagonale von (i+1, j) nach (i, j+1)), damit nichts im Netz steckt, was die Höhe als darüber meldet
        if (u + v <= 1) return h[o] + u * (h[o + 1] - h[o]) + v * (h[o + M.gnx] - h[o]);
        const h3 = h[o + M.gnx + 1];
        return h3 + (1 - u) * (h[o + M.gnx] - h3) + (1 - v) * (h[o + 1] - h3);
      }
      return (h[o] * (1 - u) + h[o + 1] * u) * (1 - v) + (h[o + M.gnx] * (1 - u) + h[o + M.gnx + 1] * u) * v;
    }
    function groundAt(x, y) {
      if (!inner) return minZ;
      let h = gAt(inner, x, y, false);
      if (h === null && outer) h = gAt(outer, x, y, false);
      return h === null ? gAt(inner, x, y, true) : h;
    }
    /** Freie Sicht von der Kamera (e) zum Ziel (t), Höhen in echten Metern. margin = Mindestabstand zum Gelände an der Kamera, zum Ziel hin abnehmend. */
    function los(ex, ey, ez, tx, ty, tzr, margin) {
      if (ez < groundAt(ex, ey) + margin) return false;
      for (let k = 1; k <= 22; k++) {
        const u = k / 24;
        if (ez + (tzr - ez) * u < groundAt(ex + (tx - ex) * u, ey + (ty - ey) * u) + margin * (1 - u)) return false;
      }
      return true;
    }
    // Catmull-Rom-Kurve durch die Messpunkte: weiche Bewegung statt Knicken zwischen den Fixes
    const cr = (i, u) => {
      const a0 = pts[Math.max(0, i - 1)],
        a1 = pts[Math.min(n - 1, i)],
        a2 = pts[Math.min(n - 1, i + 1)],
        a3 = pts[Math.min(n - 1, i + 2)],
        u2 = u * u,
        u3 = u2 * u,
        f = k => 0.5 * (2 * a1[k] + (-a0[k] + a2[k]) * u + (2 * a0[k] - 5 * a1[k] + 4 * a2[k] - a3[k]) * u2 + (-a0[k] + 3 * a1[k] - 3 * a2[k] + a3[k]) * u3);
      if (bd) {
        // Boden, grobe Abtastung (Uhr: alle 8 bis 15 s): Hermite-Kurve mit auf die Länge des Stücks begrenzten Tangenten (kein Überschwingen, wenn auf einen Halt eine schnelle Fahrt folgt)
        const L = Math.max(1e-6, Math.hypot(a2[0] - a1[0], a2[1] - a1[1], a2[2] - a1[2])),
          lim = (a, b) => {
            const m = [0.5 * (b[0] - a[0]), 0.5 * (b[1] - a[1]), 0.5 * (b[2] - a[2])],
              l = Math.hypot(m[0], m[1], m[2]),
              s2 = l > L ? L / l : 1;
            return [m[0] * s2, m[1] * s2, m[2] * s2];
          },
          m1 = lim(a0, a2),
          m2 = lim(a1, a3),
          h00 = 2 * u3 - 3 * u2 + 1,
          h10 = u3 - 2 * u2 + u,
          h01 = -2 * u3 + 3 * u2,
          h11 = u3 - u2;
        return [0, 1, 2].map(k => h00 * a1[k] + h10 * m1[k] + h01 * a2[k] + h11 * m2[k]);
      }
      return [f(0), f(1), f(2)];
    };
    /** Höhe des Seils zwischen zwei Messpunkten i und i+1: die Höhe über dem Gelände wird zwischen den Enden gemischt (Station: nahe 0, sonst mindestens 6 m), g = Gelände an der Stelle */
    const seilZ = (i, u, g) => {
      const r0 = pts[i][2] - groundAt(pts[i][0], pts[i][1]),
        r1 = pts[i + 1][2] - groundAt(pts[i + 1][0], pts[i + 1][1]);
      return g + Math.max(0.12, r0 + (r1 - r0) * u);
    };
    const atT = tm => {
      tm = Math.max(fixes[sum.takeoffIdx].t, Math.min(fixes[sum.landingIdx].t, tm));
      const i = base.idxOf(tm);
      if (i >= n - 1) return pts[n - 1].slice();
      const dt = fixes[i + 1].t - fixes[i].t,
        w = cr(i, dt > 0 ? (tm - fixes[i].t) / dt : 0);
      if (bd) {
        // grobe Abtastung (Uhr: alle 10 bis 15 s): zwischen zwei Messpunkten bleibt die Spur auf dem Schnee, im Lift am Seil (mindestens 6 m darüber)
        const g = groundAt(w[0], w[1]),
          lift = BD.art && BD.art[i] === 1 && BD.art[i + 1] === 1;
        w[2] = lift ? seilZ(i, dt > 0 ? (tm - fixes[i].t) / dt : 0, g) : g + 0.12;
      }
      return w;
    };
    const heading = (tm, w) => {
      const A = atT(tm - w),
        B = atT(tm + w),
        dx = B[0] - A[0],
        dy = B[1] - A[1];
      return Math.hypot(dx, dy) > 1 ? Math.atan2(dx, dy) : null;
    };
    const toScreen = (x, y, z) => {
      const m = mvp,
        X = m[0] * x + m[4] * y + m[8] * z + m[12],
        Y = m[1] * x + m[5] * y + m[9] * z + m[13],
        Wc = m[3] * x + m[7] * y + m[11] * z + m[15];
      if (Wc <= 0.01) return null;
      return [(X / Wc * 0.5 + 0.5) * W, (1 - (Y / Wc * 0.5 + 0.5)) * H, Wc];
    };

    // ---- Ansicht am Boden: Hilfen ----
    let wl = null,
      simNur = false;
    const WTAG = {hz: [0.86, 0.9, 0.95], zn: [0.52, 0.66, 0.85]},
      WNACHT = {hz: [0.1, 0.14, 0.24], zn: [0.015, 0.03, 0.09]};
    /** Schräglage aus der Richtungsänderung (rad, rechts positiv) */
    const bankAt = tm => {
      const hA = heading(tm - 1500, 1500),
        hB = heading(tm + 1500, 1500);
      if (hA === null || hB === null) return 0;
      const dh = Math.atan2(Math.sin(hB - hA), Math.cos(hB - hA)),
        A = atT(tm - 1500),
        B = atT(tm + 1500),
        v = Math.hypot(B[0] - A[0], B[1] - A[1]) / 3;
      return Math.max(-0.7, Math.min(0.7, Math.atan((v * (dh / 3)) / 9.81)));
    };
    /** Höhe des Sportlers unter dem Seil (m): im Lift hängt er bis zu 3,2 m unter der Spur, am Boden 0 */
    const hangAt = (tm, i) => {
      const c = atT(tm);
      return Math.min(3.2, 0.46 * Math.max(0, c[2] - groundAt(c[0], c[1]) - 0.12));
    };
    function paint() {
      if (!ready || base.isDead()) return;
      const t0 = simDt ? (simClock += simDt) : performance.now(),
        w0 = performance.now(),
        tn = base.time(),
        pos = ueb ? n - 1 : base.idxOf(tn),
        playing = self.isPlaying() || filmSpeed > 0,
        cur = ueb ? (ueb.fokus != null ? [pts[ueb.fokus][0], pts[ueb.fokus][1], groundAt(pts[ueb.fokus][0], pts[ueb.fokus][1])] : [cx, cy, midZ]) : atT(tn),
        chase = mode === "chase",
        cine = mode === "cine",
        pilot = mode === "pilot" && !!root.GsRechnung,
        zv = bd ? (mode === "orbit" ? zex : 1) : cine ? 1 : zex, // im Kino wirklichkeitsgetreu, sonst überhöht (am Boden nur beim Umkreisen)
        tz = v => (v - minZ) * zv,
        dtf = frameLast ? Math.min(120, t0 - frameLast) : 0,
        gCur = groundAt(cur[0], cur[1]),
        agl = cur[2] - gCur;
      frameLast = t0;
      let K; // Ergebnis der Kamera: eye, target (schon in Bildhöhen), fov, near, far, sky, fog, needDet
      let fuss = null,
        hang = 0,
        bpos = pos;
      if (bd) {
        // ---- Ansicht am Boden (Ski): Sportler auf dem Boden bzw. am Seil, Kameras mit Gewähr (Kamera3D.boden) ----
        const B = Kamera3D.boden,
          G = root.GsRechnung,
          sp = playing ? spd() : 1,
          fen = Math.max(4000, Math.min(12000, sp * 120));
        hang = ueb ? 0 : hangAt(tn, pos);
        fuss = [cur[0], cur[1], cur[2] - hang];
        if (playing !== pilSpiel) {
          pilSpiel = playing;
          camLast = 0;
        }
        const dtc = camLast ? Math.min(120, t0 - camLast) : 0;
        camLast = t0;
        if (Math.abs(tn - cineT) > Math.max(8000, spd() * 400)) {
          cam.camE = cam.camT = null; // großer Zeitsprung: die Kamera springt mit
          pil = null;
        }
        cineT = tn;
        const hh = heading(tn, fen);
        if (hh !== null) hdgF = hh;
        let K0, up = [0, 0, 1];
        if (mode === "orbit") {
          if (sphZ !== 1) {
            sphZ = 1;
            sphR = 400;
            for (const k of trk) sphR = Math.max(sphR, Math.hypot(pts[k][0] - cx, pts[k][1] - cy, pts[k][2] - midZ));
          }
          K0 = B.orbit(cam, {cur: fuss, zoom, W, H, cx, cy, midZ, sphR, yaw, pitch, playing, dtf, ground: groundAt});
        } else if (mode === "chase") K0 = B.chase(cam, {cur: fuss, zoom, dtc, tn, heading, ground: groundAt, speed: spd(), playing});
        else if (mode === "cine") K0 = B.cine(cam, {cur: fuss, zoom, dtc, tn, heading, at: atT, ground: groundAt, speed: spd(), playing, imLift: hang > 1.6});
        else {
          // Skifahrer-Sicht: Auge am Sportler, Blick in Fahrtrichtung, Nick folgt dem Hang, Rollen aus der Kurve
          const P = B.pilot({cur: fuss, ground: groundAt, auge: KAM.auge}),
            f0 = hh === null ? (pil ? pil.kurs : hdgF) : hh,
            sl = Math.atan2(groundAt(fuss[0] + Math.sin(f0) * 8, fuss[1] + Math.cos(f0) * 8) - groundAt(fuss[0] - Math.sin(f0) * 2, fuss[1] - Math.cos(f0) * 2), 10),
            nickT = Math.max(-0.75, Math.min(0.35, 0.65 * sl - 0.04)),
            rollT = Math.max(-0.5, Math.min(0.5, 0.8 * bankAt(tn)));
          if (!pil) pil = {kurs: f0, nick: nickT, rollen: rollT};
          else {
            pil.kurs = G ? G.winkelFolgen(pil.kurs, f0, dtc) : f0;
            pil.nick = G ? G.winkelFolgen(pil.nick, nickT, dtc) : nickT;
            pil.rollen = G ? G.winkelFolgen(pil.rollen, rollT, dtc) : rollT;
          }
          pilT = tn;
          if (!playing && Math.max(Math.abs(G ? G.bogenDiff(pil.kurs, f0) : 0), Math.abs(pil.nick - nickT), Math.abs(pil.rollen - rollT)) > 0.002) pilNach = true;
          const h = pil.kurs + lookYaw,
            pn = Math.max(-1.3, Math.min(1.3, pil.nick + lookPitch)),
            dir = [Math.sin(h) * Math.cos(pn), Math.cos(h) * Math.cos(pn), Math.sin(pn)],
            sr = Math.sin(pil.rollen);
          up = [Math.cos(h) * sr, -Math.sin(h) * sr, Math.cos(pil.rollen)];
          const fov = 2 * Math.atan(Math.tan(0.55) / Math.max(0.6, Math.min(4, zoom)));
          K0 = {eye: P.eye, target: [P.eye[0] + dir[0] * 100, P.eye[1] + dir[1] * 100, P.eye[2] + dir[2] * 100], fov, near: 0.15, far: 60000, needDet: true, frei: P.auge, lift: 0, head: [fuss[0], fuss[1], fuss[2] + 1.6]};
          pilCam = {kurs: pil.kurs, nick: pil.nick, rollen: pil.rollen, lookYaw, lookPitch, alt: P.eye[2], fov};
        }
        camInfo = {mode, eye: K0.eye.slice(), target: K0.target.slice(), cur: fuss.slice(), head: K0.head ? K0.head.slice() : null, frei: K0.frei, lift: K0.lift || 0, kind: K0.kind || "", near: K0.near, hang, shot: cam.shot};
        // Winterdarstellung: Himmelsverlauf und Dunst; „Karte“ behält die Farben der Flug-Ansicht
        const dunkel = !!(BD.dunkel && BD.dunkel()),
          schnee = lookW === "schnee";
        wl = schnee ? (dunkel ? WNACHT : WTAG) : null;
        K = {
          eye: K0.eye.slice(),
          target: K0.target.slice(),
          up,
          fov: K0.fov,
          near: K0.near,
          far: K0.far,
          needDet: K0.needDet,
          sky: schnee ? wl.hz : dunkel ? [0.07, 0.11, 0.17] : [0.6, 0.77, 0.93],
          fog: schnee ? 1.1 / (mode === "orbit" ? K0.r * 1.6 + 2500 : 7000) : mode === "orbit" ? 0.11 / (K0.r + span * 2 + 6000) : 0.00003,
        };
        K.eye[2] = tz(K.eye[2]);
        K.target[2] = tz(K.target[2]);
        if (K0.unruhig && !playing) camNach = true;
        if (simNur) return;
      } else if (pilot) {
        // Pilotensicht: Auge am Gleitschirm (Flughöhe + 2 m, nie unter dem Gelände), Blick in Flugrichtung; Kurs, Nick und Rollen kommen als Zeitfunktion aus den Messpunkten
        const G = root.GsRechnung;
        if (playing !== pilSpiel) {
          pilSpiel = playing; // Beginn oder Ende der Wiedergabe: die Zeit seit dem letzten Bild zählt nicht (kein Ruck)
          camLast = 0;
        }
        const dtc = camLast ? Math.min(50, t0 - camLast) : 0,
          ziel = G.pilotKamera(fixes, tn, G.pilotFenster(self.speed));
        camLast = t0;
        if (!pil || Math.abs(tn - pilT) > Math.max(20000, self.speed * 400)) pil = {kurs: ziel.kurs, nick: ziel.nick, rollen: ziel.rollen}; // erstes Bild oder großer Zeitsprung (Regler, Thermik-Liste): sofort
        else {
          pil.kurs = G.winkelFolgen(pil.kurs, ziel.kurs, dtc);
          pil.nick = G.winkelFolgen(pil.nick, ziel.nick, dtc);
          pil.rollen = G.winkelFolgen(pil.rollen, ziel.rollen, dtc);
        }
        pilT = tn;
        // in der Pause weiter nachführen, bis das Ziel erreicht ist (weich, nie ein Sprung)
        if (!playing && Math.max(Math.abs(G.bogenDiff(pil.kurs, ziel.kurs)), Math.abs(pil.nick - ziel.nick), Math.abs(pil.rollen - ziel.rollen)) > 0.002) pilNach = true;
        const h = pil.kurs + lookYaw,
          pn = Math.max(-1.3, Math.min(1.3, pil.nick + lookPitch)),
          ea = Math.max(cur[2] + KAM.auge, groundAt(cur[0], cur[1]) + KAM.auge + 0.5),
          eye = [cur[0], cur[1], tz(ea)],
          dir = [Math.sin(h) * Math.cos(pn), Math.cos(h) * Math.cos(pn), Math.sin(pn)],
          sr = Math.sin(pil.rollen),
          up = [Math.cos(h) * sr, -Math.sin(h) * sr, Math.cos(pil.rollen)],
          fov = 2 * Math.atan(Math.tan(0.55) / Math.max(0.6, Math.min(4, zoom)));
        pilCam = {kurs: pil.kurs, nick: pil.nick, rollen: pil.rollen, lookYaw, lookPitch, alt: ea, fov};
        K = {eye, target: [eye[0] + dir[0] * 100, eye[1] + dir[1] * 100, eye[2] + dir[2] * 100], up, fov, near: 2, far: 120000, sky: [0.6, 0.77, 0.93], fog: 0.00003, needDet: true};
      } else if (chase) {
        // Verfolgerkamera: hinter und über dem Piloten, weich nachgeführt (die Flugrichtung kommt aus dem Verlauf der Spur)
        const dtc = camLast ? Math.min(120, t0 - camLast) : 0;
        camLast = t0;
        K = Kamera3D.chase(cam, {cur, zoom, dtc, tn, ground: groundAt, heading, sk: KAM.skala});
        K.eye[2] = tz(K.eye[2]);
        K.target[2] = tz(K.target[2]);
      } else if (cine) {
        // Kamerafahrt (Flugbuch): wechselnde Einstellungen, weich nachgeführt, Sichtprüfung auf den Piloten
        if (playing !== pilSpiel) {
          pilSpiel = playing;
          camLast = 0;
        }
        const dtc = camLast ? Math.min(120, t0 - camLast) : 0;
        camLast = t0;
        if (cam.camE && Math.abs(tn - cineT) > Math.max(20000, self.speed * 400)) cam.camE = cam.camT = null; // großer Zeitsprung: Kamera springt mit
        cineT = tn;
        K = Kamera3D.cine(cam, {cur, zoom, dtc, tn, playing, speed: self.speed, ground: groundAt, los, heading, at: atT, sk: KAM.skala});
        K.eye[2] = tz(K.eye[2]);
        K.target[2] = tz(K.target[2]);
        if (K.unruhig && !playing) camNach = true;
      } else {
        // Außenansicht (Flugbuch): bei Zoom 1 passt der ganze Flug ins Bild; je weiter herangezoomt, desto mehr folgt die Kamera dem Piloten
        if (sphZ !== zex) {
          sphZ = zex;
          sphR = 400;
          for (const k of trk) {
            const q = pts[k];
            sphR = Math.max(sphR, Math.hypot(q[0] - cx, q[1] - cy, (q[2] - midZ) * zex));
          }
        }
        K = Kamera3D.orbit(cam, {cur, zoom, W, H, zex, minZ, cx, cy, midZ, sphR, yaw, pitch, span, playing, dtf, los});
      }
      mvp = mul(persp(K.fov, W / H, K.near, K.far), lookAt(K.eye, K.target, K.up || [0, 0, 1]));
      const sky = K.sky;
      gl.clearColor(sky[0], sky[1], sky[2], 1);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (bd && skyP && wl) {
        // Himmel: Verlauf vom Horizont-Dunst (Farbe des Nebels) zum Zenit, nach der Blickrichtung der Kamera
        const f = norm(sub(K.target, K.eye)),
          r = norm(cross(f, K.up || [0, 0, 1])),
          u = cross(r, f),
          th = Math.tan(K.fov / 2);
        gl.disable(gl.DEPTH_TEST);
        gl.useProgram(skyP);
        gl.uniform3fv(skyU.cf, f);
        gl.uniform3fv(skyU.cr, r);
        gl.uniform3fv(skyU.cu, u);
        gl.uniform3fv(skyU.hz, wl.hz);
        gl.uniform3fv(skyU.zn, wl.zn);
        gl.uniform2f(skyU.tf, th * (W / H), th);
        gl.bindBuffer(gl.ARRAY_BUFFER, skyB);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        gl.enable(gl.DEPTH_TEST);
      }
      gl.useProgram(prog);
      if (bd) {
        gl.uniform1f(U.wi, wl ? 1 : 0);
        gl.uniform1f(U.nacht, wl && BD.dunkel && BD.dunkel() ? 1 : 0);
        gl.uniform1f(U.rel, wl ? 1.7 : 1.4);
      }
      gl.uniformMatrix4fv(U.m, false, mvp);
      gl.uniform1f(U.ze, zv);
      gl.uniform1f(U.z0, minZ);
      gl.uniform1f(U.fog, K.fog);
      gl.uniform3f(U.sky, sky[0], sky[1], sky[2]);
      for (let k = 0; k < 2; k++) {
        const L = DET[k],
          on = K.needDet && L.on;
        gl.uniform1f(k ? U.a2 : U.a1, on ? 1 : 0);
        if (on) {
          gl.activeTexture(gl.TEXTURE1 + k);
          gl.bindTexture(gl.TEXTURE_2D, L.tex);
          gl.uniform4f(k ? U.r2 : U.r1, L.rect[0], L.rect[1], L.rect[2], L.rect[3]);
        }
      }
      gl.activeTexture(gl.TEXTURE0);
      if (outer) {
        gl.enable(gl.POLYGON_OFFSET_FILL);
        gl.polygonOffset(2, 8);
        drawMesh(outer);
        gl.disable(gl.POLYGON_OFFSET_FILL);
      }
      drawMesh(inner);
      // Scharfes Bodenbild nachladen (nur bei ruhiger Wiedergabe, sonst wäre es veraltet, bevor es ankommt)
      if (K.needDet && (!playing || spd() <= 20)) {
        const lon = lon0 + cur[0] / kx,
          lat = lat0 + cur[1] / ky;
        detUpdate(DET[0], lon, lat);
        if (agl < 300) detUpdate(DET[1], lon, lat);
      }
      // Überlagerung: Flugspur
      const o = overlay.getContext("2d");
      o.setTransform(dpr, 0, 0, dpr, 0, 0);
      o.clearRect(0, 0, W, H);
      o.lineCap = "round";
      o.lineJoin = "round";
      let cs = null;
      if (bd) {
        // ---- Spur auf dem Schnee (verdeckte Teile blass) und Sportler am Boden ----
        const eyeR = camInfo.eye,
          sicht = q => {
            const dx = q[0] - eyeR[0],
              dy = q[1] - eyeR[1],
              dz = q[2] - eyeR[2],
              d = Math.hypot(dx, dy, dz);
            if (d < 8) return true;
            const m = Math.max(4, Math.min(48, Math.ceil(d / 8))),
              tol = 0.8 + 0.004 * d,
              end = 1 - 4 / d;
            for (let k = 1; k < m; k++) {
              const u = (k / m) * end;
              if (groundAt(eyeR[0] + dx * u, eyeR[1] + dy * u) > eyeR[2] + dz * u + tol) return false;
            }
            return true;
          },
          P2 = [],
          C2 = [],
          V2 = [],
          T2 = [], // Punktindex je Stück der Spur (für die Auswahl in der Tagesübersicht)
          drin = p => p && p[0] > -30 && p[0] < W + 30 && p[1] > -30 && p[1] < H + 30;
        let tagI = 0;
        const punkt = (x, y, z) => {
          const p = toScreen(x, y, tz(z));
          P2.push(p);
          V2.push(drin(p) ? sicht([x, y, z]) : true);
          T2.push(tagI);
        };
        for (let k = 0; k < trk.length && trk[k] <= pos; k++) {
          if (k > 0 && trk[k] === trk[k - 1] + 1) {
            const dts = (fixes[trk[k]].t - fixes[trk[k - 1]].t) / 1000;
            if (dts > 3) {
              if (bd) {
                // Zwischenpunkte (Abstand etwa 12 m) werden einmal berechnet und gemerkt: am Boden auf dem Schnee, im Lift am Seil (mindestens 6 m über dem Gelände)
                let sub = subC.get(k);
                if (!sub) {
                  const kk = Math.max(2, Math.min(24, Math.ceil(Math.hypot(pts[trk[k]][0] - pts[trk[k - 1]][0], pts[trk[k]][1] - pts[trk[k - 1]][1]) / 12))),
                    lift = BD.art && BD.art[trk[k - 1]] === 1 && BD.art[trk[k]] === 1;
                  sub = [];
                  for (let j = 1; j < kk; j++) {
                    const w = cr(trk[k - 1], j / kk),
                      g = groundAt(w[0], w[1]);
                    w[2] = lift ? seilZ(trk[k - 1], j / kk, g) : g + 0.12;
                    sub.push(w);
                  }
                  subC.set(k, sub);
                }
                tagI = trk[k - 1];
                for (const w of sub) {
                  punkt(w[0], w[1], w[2]);
                  C2.push(trkCls[k - 1]);
                }
              } else {
                const kk = Math.min(10, Math.ceil(dts / 3));
                for (let j = 1; j < kk; j++) {
                  const w = cr(trk[k - 1], j / kk);
                  punkt(w[0], w[1], w[2]);
                  C2.push(trkCls[k - 1]);
                }
              }
            }
          }
          const q = pts[trk[k]];
          tagI = trk[k];
          punkt(q[0], q[1], q[2]);
          if (k > 0) C2.push(trkCls[k - 1]);
        }
        const cPos = mode === "pilot" || ueb ? null : toScreen(cur[0], cur[1], tz(cur[2]));
        if (cPos || P2.length) {
          C2.push(C2.length ? C2[C2.length - 1] : 0);
          P2.push(cPos);
          V2.push(true);
          T2.push(tagI);
        }
        projFn = (x, y, z) => toScreen(x, y, tz(z));
        const sel = ueb && ueb.sel ? ueb.sel : null,
          imSel = i => !!sel && T2[i] >= sel[0] && T2[i] <= sel[1];
        const runs = [];
        let run = null;
        for (let i = 1; i < P2.length; i++) {
          const a0 = P2[i - 1],
            b0 = P2[i];
          if (!a0 || !b0) {
            run = null;
            continue;
          }
          const vis = V2[i - 1] && V2[i],
            c0 = C2[i - 1] | 0,
            sl = imSel(i) && imSel(i - 1);
          if (!run || run.vis !== vis || run.c !== c0 || run.sl !== sl) {
            run = {vis, c: c0, sl, p: [a0]};
            runs.push(run);
          }
          run.p.push(b0);
        }
        // Liftseile mit Stützen: dünne dunkle Linie; jedes Stück wird gegen das Gelände geprüft (Strahl zur Kamera), Verdecktes verschwindet; Stützen nur, wenn Fuß und Kopf sichtbar sind
        o.strokeStyle = "rgba(36,40,48,.85)";
        o.lineWidth = 1.4;
        seilProbe = [];
        const nah = q => Math.hypot(q.x - eyeR[0], q.y - eyeR[1]) < 3200;
        for (const dicht of ueb ? [] : seile) {
          let vor = null;
          for (const q of dicht) {
            if (!nah(q)) {
              vor = null;
              continue;
            }
            const sp = toScreen(q.x, q.y, tz(q.z)),
              cu = {p: sp, v: sp && drin(sp) ? sicht([q.x, q.y, q.z]) : false};
            if (probeOn && sp && drin(sp)) seilProbe.push([q.x, q.y, q.z, cu.v ? 1 : 0]);
            if (vor && vor.p && sp && (vor.v || cu.v) && (drin(sp) || drin(vor.p)) && vor.v && cu.v) {
              o.beginPath();
              o.moveTo(vor.p[0], vor.p[1]);
              o.lineTo(sp[0], sp[1]);
              o.stroke();
            }
            vor = cu;
          }
        }
        for (const run of masten) {
          let mi = -1;
          for (const a of run) {
            mi++;
            if (ueb ? mi % 3 : !nah(a)) continue; // Übersicht: nur jede dritte Stütze (angedeutet)
            const f = toScreen(a.x, a.y, tz(a.g)),
              t = toScreen(a.x, a.y, tz(a.z));
            if (f && t && drin(t) && sicht([a.x, a.y, a.z]) && sicht([a.x, a.y, a.g + 2])) {
              o.lineWidth = ueb ? 1.2 : 2;
              o.beginPath();
              o.moveTo(f[0], f[1]);
              o.lineTo(t[0], t[1]);
              o.stroke();
              o.lineWidth = 1.4;
            }
          }
        }
        const bahn = r => {
          o.beginPath();
          o.moveTo(r.p[0][0], r.p[0][1]);
          for (let i = 1; i < r.p.length; i++) o.lineTo(r.p[i][0], r.p[i][1]);
          o.stroke();
        };
        o.strokeStyle = wl && !(BD.dunkel && BD.dunkel()) ? "rgba(26,40,70,.62)" : SPH.halo(); // auf weißem Schnee ein dunkler Rand, bei Nacht und Karte ein heller
        o.lineWidth = 6;
        o.setLineDash([]);
        const dimm = sel ? 0.42 : 1; // gewählte Abfahrt: alles andere zurückgenommen
        for (const r of runs) {
          if (r.vis) {
            o.globalAlpha = r.sl || !sel ? 1 : dimm;
            bahn(r);
          }
        }
        if (sel) {
          // Unterlage der gewählten Abfahrt: dunkler Rand, gelber Streifen
          for (const [fb, lw] of [["rgba(0,0,0,.6)", 13], ["#ffd400", 9]]) {
            o.globalAlpha = 1;
            o.strokeStyle = fb;
            o.lineWidth = lw;
            for (const r of runs) if (r.sl && SPH.strich(r.c).length === 0) bahn(r);
          }
        }
        for (const r of runs) {
          o.globalAlpha = (r.vis ? 1 : 0.3) * (r.sl || !sel ? 1 : dimm);
          o.strokeStyle = SPH.farbe(r.c);
          o.setLineDash(SPH.strich(r.c));
          o.lineWidth = r.vis ? SPH.breite(r.c, 3.5) : 2;
          bahn(r);
        }
        o.globalAlpha = 1;
        o.setLineDash([]);
        const s0 = toScreen(pts[sum.takeoffIdx][0], pts[sum.takeoffIdx][1], tz(pts[sum.takeoffIdx][2]));
        if (s0) {
          o.fillStyle = "#9fb";
          o.strokeStyle = "#2a3a30";
          o.lineWidth = 1.5;
          o.beginPath();
          o.arc(s0[0], s0[1], 4.5, 0, 7);
          o.fill();
          o.stroke();
        }
        if (mode !== "pilot" && !ueb) {
          // Der Sportler: Fuß auf dem Schnee (am Seil unter der Spur), Neigung aus der Geländenormalen und der Fahrtrichtung, Kurvenlage, Hocke bei Tempo
          const B = Kamera3D.boden,
            ff = B.figurRahmen(groundAt, fuss, hdgF),
            imLift = hang > 1.6,
            Hh = [Math.sin(hdgF), Math.cos(hdgF), 0],
            F = imLift ? Hh : ff.F,
            U = imLift ? [0, 0, 1] : ff.U,
            R = imLift ? [Hh[1], -Hh[0], 0] : ff.R,
            vv = (() => {
              const A = atT(tn - 1500),
                C = atT(tn + 1500);
              return Math.hypot(C[0] - A[0], C[1] - A[1]) / 3;
            })(),
            kdn = BD.art ? BD.art[Math.min(pos, n - 1)] : 0,
            hockeT = kdn === 0 ? Math.max(0, Math.min(1, (vv - 9) / 9)) : 0,
            wp = (a, b, c) => [fuss[0] + R[0] * a + F[0] * b + U[0] * c, fuss[1] + R[1] * a + F[1] * b + U[1] * c, fuss[2] + R[2] * a + F[2] * b + U[2] * c],
            sp3 = q => toScreen(q[0], q[1], tz(q[2]));
          bankS += (bankAt(tn) - bankS) * (dtf ? 1 - Math.exp(-dtf / 400) : 1);
          hockeS += (hockeT - hockeS) * (dtf ? 1 - Math.exp(-dtf / 500) : 1);
          figInfo = {sitzt: false, lift: "", F, U, R, N: ff.N, neigung: ff.neigung, quer: ff.quer, bank: bankS, hocke: hockeS, hang, fuss: fuss.slice(), hdg: hdgF, imLift};
          const pc = sp3(wp(0, 0, 0.9));
          if (figur && pc) {
            const fg = figur.groesse || 1.8,
              a1 = sp3(wp(-fg * 0.5, 0, fg * 0.36)),
              a2 = sp3(wp(fg * 0.5, 0, fg * 0.36)),
              a3 = sp3(wp(0, 0, fg)),
              a0 = sp3(wp(0, 0, 0)),
              px = a1 && a2 && a3 && a0 ? Math.max(Math.hypot(a1[0] - a2[0], a1[1] - a2[1]), Math.hypot(a3[0] - a0[0], a3[1] - a0[1])) : 0,
              k = px > 0 ? Math.max(figur.kmin || 1, Math.min(figur.kmax || 14, (figur.ziel || 60) / px)) : figur.kmin || 1;
            if (px * k < 26) {
              // aus der Ferne (Umkreisen) zu klein für die Figur: Marke
              o.fillStyle = "#ffb703";
              o.strokeStyle = "#fff";
              o.lineWidth = 2;
              o.beginPath();
              o.arc(pc[0], pc[1], 7, 0, 7);
              o.fill();
              o.stroke();
            } else {
            if (imLift && figur.drawLift) {
              // Liftfahrt: sitzend im Sessel bzw. in der Gondelkabine, am Seil (Ursprung = Seil über dem Fahrer)
              figInfo.lift = vv > 6 ? "kabine" : "sessel";
              figInfo.sitzt = true;
              figur.drawLift(o, p => toScreen(cur[0] + R[0] * p[0] + F[0] * p[1] + U[0] * p[2], cur[1] + R[1] * p[0] + F[1] * p[1] + U[1] * p[2], tz(cur[2] + R[2] * p[0] + F[2] * p[1] + U[2] * p[2])), figur.look, 0, k, figInfo.lift);
            } else figur.draw(o, p => sp3(wp(p[0], p[1], p[2])), Object.assign({}, figur.look, {hocke: hockeS}), bankS, k);
            }
          } else if (pc) {
            o.fillStyle = "#ffb703";
            o.strokeStyle = "#fff";
            o.lineWidth = 2;
            o.beginPath();
            o.arc(pc[0], pc[1], 6, 0, 7);
            o.fill();
            o.stroke();
          }
        }
      } else if (cine) {
        // Kino: die letzten 100 s der Spur, darunter der Fußpunkt, der Gleitschirm als gezeichnete Figur
        const sec = 2000,
          tp2 = [];
        for (let tt = Math.max(fixes[sum.takeoffIdx].t, tn - 100000); tt < tn; tt += sec) {
          const q = atT(tt);
          q.push(SPH.cls(base.idxOf(tt)));
          tp2.push(q);
        }
        const qn = cur.slice();
        qn.push(SPH.cls(Math.min(pos, n - 1)));
        tp2.push(qn);
        for (const pass of [0, 1]) {
          let prev = null;
          for (let i = 0; i < tp2.length; i++) {
            const p = toScreen(tp2[i][0], tp2[i][1], tz(tp2[i][2]));
            if (prev && p) {
              o.strokeStyle = pass ? SPH.farbe(tp2[i][3]) : SPH.halo();
              o.setLineDash(pass ? SPH.strich(tp2[i][3]) : []);
              o.lineWidth = pass ? SPH.breite(tp2[i][3], 3) : 5.5;
              o.beginPath();
              o.moveTo(prev[0], prev[1]);
              o.lineTo(p[0], p[1]);
              o.stroke();
            }
            prev = p;
          }
        }
        o.setLineDash([]);
        const hx = Math.cos(cam.hdg),
          hy = -Math.sin(cam.hdg), // quer zur Flugrichtung (rechts)
          pc = toScreen(cur[0], cur[1], tz(cur[2])),
          gp = toScreen(cur[0], cur[1], tz(gCur));
        if (gp && pc) {
          o.strokeStyle = "rgba(255,255,255,.4)";
          o.lineWidth = 1;
          o.beginPath();
          o.moveTo(pc[0], pc[1]);
          o.lineTo(gp[0], gp[1]);
          o.stroke();
        }
        if (figur && pc) {
          // Schräglage aus der Drehrate, Größe so, dass die Figur auch aus der Ferne erkennbar bleibt
          const hA = heading(tn - 1500, 1500),
            hB = heading(tn + 1500, 1500);
          let bank = 0;
          if (hA !== null && hB !== null) {
            const dh = Math.atan2(Math.sin(hB - hA), Math.cos(hB - hA)),
              A = atT(tn - 1500),
              B = atT(tn + 1500),
              v = Math.hypot(B[0] - A[0], B[1] - A[1]) / 3;
            bank = Math.max(-0.7, Math.min(0.7, Math.atan((v * (dh / 3)) / 9.81)));
          }
          bankS += (bank - bankS) * (dtf ? 1 - Math.exp(-dtf / 400) : 1);
          const fwx = Math.sin(cam.hdg),
            fwy = Math.cos(cam.hdg),
            fg = figur.groesse || 11, // Größe der Figur in Metern (Gleitschirm 11 m)
            a1 = toScreen(cur[0] - hx * fg * 0.5, cur[1] - hy * fg * 0.5, tz(cur[2] + fg * 0.36)),
            a2 = toScreen(cur[0] + hx * fg * 0.5, cur[1] + hy * fg * 0.5, tz(cur[2] + fg * 0.36)),
            a3 = toScreen(cur[0], cur[1], tz(cur[2] + fg)),
            px = a1 && a2 && a3 ? Math.max(Math.hypot(a1[0] - a2[0], a1[1] - a2[1]), Math.hypot(a3[0] - pc[0], a3[1] - pc[1])) : 0, // sichtbare Größe von fg Metern
            k = px > 0 ? Math.max(figur.kmin || 1.5, Math.min(figur.kmax || 12, (figur.ziel || 46) / px)) : figur.kmin || 1.5;
          figur.draw(o, p => toScreen(cur[0] + hx * p[0] + fwx * p[1], cur[1] + hy * p[0] + fwy * p[1], tz(cur[2] + p[2])), figur.look, bankS, k);
        } else if (pc) {
          o.fillStyle = "#ffb703";
          o.strokeStyle = "#fff";
          o.lineWidth = 2;
          o.beginPath();
          o.arc(pc[0], pc[1], 6, 0, 7);
          o.fill();
          o.stroke();
        }
      } else {
        const P2 = [],
          C2 = [];
        for (let k = 0; k < trk.length && trk[k] <= pos; k++) {
          if (k > 0 && trk[k] === trk[k - 1] + 1) {
            // weit auseinanderliegende Messpunkte (seltene Aufzeichnung): weich dazwischen
            const dts = (fixes[trk[k]].t - fixes[trk[k - 1]].t) / 1000;
            if (dts > 3) {
              const kk = Math.min(10, Math.ceil(dts / 3));
              for (let j = 1; j < kk; j++) {
                const w = cr(trk[k - 1], j / kk);
                P2.push(toScreen(w[0], w[1], tz(w[2])));
                C2.push(trkCls[k - 1]);
              }
            }
          }
          const q = pts[trk[k]];
          P2.push(toScreen(q[0], q[1], tz(q[2])));
          if (k > 0) C2.push(trkCls[k - 1]);
        }
        cs = pilot ? null : toScreen(cur[0], cur[1], tz(cur[2])); // in der Pilotensicht sitzt die Kamera im Punkt
        if (P2.length) {
          C2.push(C2.length ? C2[C2.length - 1] : 0);
          P2.push(cs);
        } else P2.push(cs);
        // Schatten (mit hooks.spur.halo ein heller Rand): ein Linienzug
        o.strokeStyle = SPH.halo();
        o.lineWidth = 6;
        o.beginPath();
        let pen = false;
        for (const p of P2) {
          if (!p) {
            pen = false;
            continue;
          }
          if (pen) o.lineTo(p[0], p[1]);
          else {
            o.moveTo(p[0], p[1]);
            pen = true;
          }
        }
        o.stroke();
        // Farbe: je Farbklasse zusammenhängende Läufe in einem Zug
        o.lineWidth = 3.5;
        let runC = -1;
        pen = false;
        for (let i = 1; i < P2.length; i++) {
          const a0 = P2[i - 1],
            b0 = P2[i],
            c0 = C2[i - 1] | 0;
          if (!a0 || !b0) {
            if (pen) {
              o.stroke();
              pen = false;
            }
            continue;
          }
          if (c0 !== runC || !pen) {
            if (pen) o.stroke();
            o.strokeStyle = SPH.farbe(c0);
            o.setLineDash(SPH.strich(c0));
            o.lineWidth = SPH.breite(c0, 3.5);
            o.beginPath();
            o.moveTo(a0[0], a0[1]);
            runC = c0;
            pen = true;
          }
          o.lineTo(b0[0], b0[1]);
        }
        if (pen) o.stroke();
        o.setLineDash([]);
        // Fußpunkt-Linien zum Gelände, etwa 40 über die Spur verteilt
        const stp = Math.max(1, Math.round(trk.length / 40));
        o.strokeStyle = "rgba(255,255,255,.3)";
        o.lineWidth = 1;
        o.beginPath();
        for (let k = 0; k < trk.length && trk[k] <= pos; k += stp) {
          const q = pts[trk[k]],
            p = P2[k],
            g = toScreen(q[0], q[1], tz(groundAt(q[0], q[1])));
          if (p && g) {
            o.moveTo(p[0], p[1]);
            o.lineTo(g[0], g[1]);
          }
        }
        o.stroke();
        const s0 = toScreen(pts[sum.takeoffIdx][0], pts[sum.takeoffIdx][1], tz(pts[sum.takeoffIdx][2]));
        if (s0) {
          o.fillStyle = "#9fb";
          o.beginPath();
          o.arc(s0[0], s0[1], 5, 0, 7);
          o.fill();
        }
        if (cs) {
          o.fillStyle = "#ffb703";
          o.strokeStyle = "#fff";
          o.lineWidth = 2;
          o.beginPath();
          o.arc(cs[0], cs[1], 7, 0, 7);
          o.fill();
          o.stroke();
        }
      }
      if (hooks.onFrame) hooks.onFrame(zustand(fixes, vario, sum, tn, base.idxOf, agl));
      if (pilNach || camNach) {
        pilNach = camNach = false;
        self.redraw();
      }
      // Bei langsamer Darstellung die Auflösung schrittweise senken (nie unter 1×)
      const dtm = performance.now() - w0;
      ftAvg = ftAvg ? ftAvg * 0.9 + dtm * 0.1 : dtm;
      if (++ftN >= 25) {
        ftN = 0;
        if (ftAvg > 26 && dprCap > 1) {
          dprCap = Math.max(1, dprCap - 0.35);
          size();
          ftAvg = 0;
        }
      }
    }
    const base = grundlage(self, {
      fixes,
      sum,
      overlay,
      hooks,
      paint,
      drag: (dx, dy) => {
        if (mode === "pilot") {
          // Umschauen: wie Greifen der Welt (nach rechts ziehen = nach links schauen), begrenzt, damit man nie die Orientierung verliert
          lookYaw = Math.max(-1.6, Math.min(1.6, lookYaw - dx * 0.006));
          lookPitch = Math.max(-0.7, Math.min(0.7, lookPitch + dy * 0.004));
          self.redraw();
          return;
        }
        if (mode === "chase" || mode === "cine") return;
        yaw -= dx * 0.008;
        pitch = Math.max(0.08, Math.min(1.45, pitch + dy * 0.005));
        self.redraw();
      },
      zoom: f => {
        zoom = Math.max(0.3, Math.min(12, zoom * f));
        self.redraw();
      },
      turnBy: (dy, dp) => {
        if (mode === "pilot") {
          lookYaw = Math.max(-1.6, Math.min(1.6, lookYaw + dy));
          lookPitch = Math.max(-0.7, Math.min(0.7, lookPitch - dp));
          self.redraw();
          return;
        }
        if (mode === "chase" || mode === "cine") return;
        yaw -= dy;
        pitch = Math.max(0.08, Math.min(1.45, pitch + dp));
        self.redraw();
      },
      tap: (dbl, px, py) => {
        if (ueb) {
          // Tagesübersicht: Tipp wählt die Abfahrt unter dem Finger (oder hebt die Wahl auf), Doppeltipp setzt die Ansicht zurück
          if (dbl) self.resetView();
          else if (hooks.onTap) hooks.onTap(self.pick(px, py));
          return;
        }
        if (mode === "cine") {
          Kamera3D.naechsteEinstellung(cam); // Tipp im Kino: sofort die nächste Einstellung
          self.redraw();
        } else if (dbl && mode === "orbit") self.resetView(); // Doppeltipp: Ansicht zurücksetzen
      },
    });
    self.kind = "terrain";
    self.trackPoints = trk.length; // (Test) Zahl der gezeichneten Spurpunkte
    self.hoehenVersatz = 0; // (Test) Verschiebung der Spur zum Gelände (nur mit hooks.aufGelaende)
    self.setSpur = sp => {
      SPH.sp = sp || null;
      trk = trkBauen();
      trkCls = trkKlassen(trk);
      self.trackPoints = trk.length;
      self.redraw();
    };
    self.hasSurround = false; // (Test) die grobe Umgebung ist geladen
    self.setMode = m => {
      mode = Kamera3D.MODI.includes(m) ? m : "orbit";
      Kamera3D.zuruecksetzen(cam);
      pil = null;
      lookYaw = lookPitch = 0;
      camLast = 0;
      frameLast = 0;
      zoom = 1;
      self.redraw();
    };
    self.getMode = () => mode;
    /* 3.109.0 Tagesübersicht (nur am Boden): o = {sel: [Punktindex von, bis] | null (hervorgehobene Abfahrt), fokus: Punktindex | null (Umkreisen und Heranzoomen um diese Stelle statt um die Mitte)} oder null (aus: Einzelansicht mit Figur).
       Die ganze Spur ist sichtbar (unabhängig von der Zeit), keine Figur. */
    self.setUebersicht = o => {
      if (!bd) return;
      ueb = o ? {sel: o.sel || null, fokus: o.fokus != null ? o.fokus : null} : null;
      sphZ = 0;
      cam.orbP = null;
      self.redraw();
    };
    self.getUebersicht = () => (ueb ? {sel: ueb.sel ? ueb.sel.slice() : null, fokus: ueb.fokus} : null);
    /* Tagesfilm: Zeitraffer-Faktor (Aufzeichnungssekunden je Filmsekunde, 0 = aus); die Kameras rechnen dann wie bei einer Wiedergabe mit diesem Tempo, ohne dass die Zeit von selbst läuft */
    self.setFilm = f => {
      filmSpeed = Math.max(0, +f || 0);
    };
    self.getFilm = () => filmSpeed;
    /* Kino-Uhr (ms) setzen: so wählt der Film die Einstellung (Verfolger, Seite, Hang von oben) selbst; die Uhr zählt je Bild noch die echte Bildzeit dazu */
    self.setKinoUhr = ms => {
      cam.camClock = Math.max(0, +ms || 0);
    };
    /* Ansicht (Umkreisen) setzen: {yaw, pitch, zoom}; fehlende Werte bleiben */
    self.setView = (v, still) => {
      if (v.yaw !== undefined) yaw = v.yaw;
      if (v.pitch !== undefined) pitch = Math.max(0.08, Math.min(1.45, v.pitch));
      if (v.zoom !== undefined) zoom = Math.max(0.3, Math.min(12, v.zoom));
      if (!still) self.redraw();
    };
    /* Abfahrt unter dem Finger (Bildpunkt px, py in der Leinwand): {nr, i (Punktindex des nächsten Stücks), d (Bildpunkte)} oder null; nur Stücke, die als Abfahrt gelten (hooks.boden.art = 0, hooks.boden.nr = Nummer) */
    self.projiziere = i => (projFn && pts[i] ? projFn(pts[i][0], pts[i][1], groundAt(pts[i][0], pts[i][1]) + 0.12) : null); // (Test) Bildpunkt eines Messpunkts im letzten Bild
    self.pick = (px, py, maxD = 26) => {
      if (!bd || !projFn || !BD.art) return null;
      let best = null,
        pa = null;
      for (let i = sum.takeoffIdx; i <= sum.landingIdx; i++) {
        const ab = BD.art[i] === 0;
        const q = ab ? projFn(pts[i][0], pts[i][1], groundAt(pts[i][0], pts[i][1]) + 0.12) : null;
        if (ab && pa && BD.art[i - 1] === 0 && q && (!BD.nr || BD.nr[i] === BD.nr[i - 1])) {
          const dx = q[0] - pa[0],
            dy = q[1] - pa[1],
            L = dx * dx + dy * dy,
            u = L ? Math.max(0, Math.min(1, ((px - pa[0]) * dx + (py - pa[1]) * dy) / L)) : 0,
            d = Math.hypot(px - pa[0] - u * dx, py - pa[1] - u * dy);
          if (d <= maxD && (!best || d < best.d)) best = {nr: BD.nr ? BD.nr[i] : 0, i: u < 0.5 ? i - 1 : i, d};
        }
        pa = q;
      }
      return best;
    };
    self.exaggerate = f => {
      zex = Math.max(1, Math.min(4, zex * f));
      sphZ = 0;
      self.redraw();
    };
    self.getExag = () => zex;
    self.kinoVor = ms => {
      cam.camClock += ms; // (Test) Kino-Uhr vorstellen, statt echte Sekunden abzuwarten (die Uhr zählt je Bild höchstens 120 ms)
      self.redraw();
    };
    self.getShot = () => cam.shot; // (Test) Einstellung im Kino
    self.groundAt = groundAt; // (Test) Höhe des Geländes (wie gezeichnet) in Metern
    self.getCam = () => camInfo; // (Test, nur am Boden) letzte Kamera in echten Metern: {mode, eye, target, cur (Fuß), head, frei, lift, kind, near}
    self.getFigur = () => figInfo; // (Test, nur am Boden) Rahmen der Figur: {F, U, R, N (Geländenormale), neigung, quer, bank, hocke, hang, fuss}
    self.getLook = () => (bd ? lookW : null);
    self.getSeilProbe = () => ((probeOn = true), seilProbe); // (Test, nur am Boden) im letzten Bild gezeichnete Seilpunkte im Bild: [x, y, z, 1 sichtbar / 0 verdeckt] (schaltet die Aufzeichnung ein)
    self.getSeile = () => seile; // (Test, nur am Boden) dichte Seillinien je Lift: [{x, y, g, z, d}]
    self.getMasten = () => masten; // (Test, nur am Boden) Liftstützen je Lift: [{x, y, g (Gelände), z (Seil)}]
    self.setLook = l => {
      if (!bd || (l !== "schnee" && l !== "karte")) return;
      lookW = l;
      self.redraw();
    };
    /** (Test, nur am Boden) Kamera in vielen Bildern ohne Zeichnen rechnen: je Zeit ein Bild mit fester Bildzeit opt.dt (ms, Vorgabe 100); opt.kino = ms, um die die Kino-Uhr je Bild vorrückt (so kommen alle Einstellungen dran);
        opt.zoom, opt.yaw, opt.pitch setzen die Ansicht; Ergebnis: Liste der getCam()-Werte mit t. */
    self.simKamera = (modus, zeiten, opt = {}) => {
      if (!bd || !ready) return [];
      const out = [],
        t00 = base.time(),
        mode0 = mode;
      self.setMode(modus);
      if (opt.zoom) zoom = opt.zoom;
      if (opt.yaw !== undefined) yaw = opt.yaw;
      if (opt.pitch !== undefined) pitch = opt.pitch;
      simDt = opt.dt || 100;
      simNur = true;
      try {
        for (const ms of zeiten) {
          self.setT(ms);
          if (opt.kino) cam.camClock += opt.kino;
          paint();
          if (camInfo) out.push(Object.assign({t: ms, shot: cam.shot}, camInfo));
        }
      } finally {
        simDt = 0;
        simNur = false;
        self.setMode(mode0);
        self.setT(t00);
      }
      return out;
    };
    /** (Test, nur am Boden) Höhe der Spur über dem Gelände je Punkt: {art, dz} */
    self.spurHoehen = () => {
      const o = [];
      for (let i = sum.takeoffIdx; i <= sum.landingIdx; i++) o.push([BD.art ? BD.art[i] : 0, pts[i][2] - groundAt(pts[i][0], pts[i][1])]);
      return o;
    };
    self.getDet = () => DET.map(L => ({z: L.z, on: L.on, key: L.key, bad: L.bad, st: L.st})); // (Test) scharfe Bodenbilder
    const meshInfo = M => (M ? {zd: M.zd, gnx: M.gnx, gny: M.gny, w: Math.abs(M.x1 - M.x0), h: Math.abs(M.y1 - M.y0)} : null);
    self.getMesh = () => ({inner: meshInfo(inner), outer: meshInfo(outer)}); // (Test) Größe der Netze in Metern
    self.resetView = () => {
      yaw = 0.6;
      pitch = 0.55;
      zoom = 1;
      Kamera3D.zuruecksetzen(cam);
      lookYaw = lookPitch = 0;
      self.redraw();
    };
    self.resize = () => {
      size();
      self.redraw();
    };
    self.state = () => {
      const t = base.time(),
        c2 = ready ? atT(t) : null;
      return zustand(fixes, vario, sum, t, base.idxOf, ready ? c2[2] - groundAt(c2[0], c2[1]) : null);
    };
    self.getView = () => ({yaw, pitch, zoom, mode, lookYaw, lookPitch});
    self.getPilot = () => pilCam; // (Test) letzter Kamerazustand der Pilotensicht
    const destroy0 = self.destroy;
    self.destroy = () => {
      destroy0();
      try {
        const e = gl && gl.getExtension("WEBGL_lose_context");
        if (e) e.loseContext();
      } catch (e) {
        /* egal */
      }
    };
    size();
    build().catch(e => {
      if (!base.isDead() && hooks.onFail) hooks.onFail(e);
    });
  }

  root.GsView3D = GsView3D;
  root.GsTerrain3D = GsTerrain3D;
})(typeof window !== "undefined" ? window : globalThis);
