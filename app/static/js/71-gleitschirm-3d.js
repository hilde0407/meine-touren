/* =====================  3.105.0 Gleitschirmflüge: 3D-Flug (einfache Ansicht und Geländeansicht)  =====================
   Portiert aus der Android-App „Flugbuch“ (js/view3d.js: Pseudo-3D auf Canvas; js/terrain3d.js: WebGL-Gelände). Beide haben dieselbe Schnittstelle:
     new GsView3D(overlayCanvas, fixes, vario, sum, hooks)                  einfache Ansicht (Canvas 2D, keine Netzabrufe, läuft überall)
     new GsTerrain3D(glCanvas, overlayCanvas, fixes, vario, sum, hooks)     Gelände: Höhenmodell (AWS Terrain Tiles, Terrarium) als Netz, OSM-Karte oder Esri-Satellit als Textur, die Flugspur darüber.
   Kacheln laden nur über den Kachel-Zwischenspeicher des eigenen Servers (/tiles/dem|osm|sat/z/x/y, wie die Karten und der 3D-Flug der Tour); der Browser spricht nie selbst mit Fremdservern.
   hooks: onReady(texOk), onFail(error) → die Seite zeigt dann die einfache Ansicht, onStyleFail(stil), onFrame(zustand) bei jedem Bild, onStop() am Ende der Wiedergabe.
   Methoden: setT(ms) / getT(), play(an), speed (Flugsekunden je Sekunde), isPlaying(), zoomBy(f), turn(dyaw, dpitch), resetView(), setMode("orbit"|"chase"|"pilot") (nur Gelände; „pilot“ = Pilotensicht ab 3.105.5: Kamera am Gleitschirm, Blick in Flugrichtung, Kurs/Nick/Rollen aus GsRechnung.pilotKamera, Ziehen schaut sich um), setStyle("map"|"sat"),
   resize(), destroy(), state() → {t, idx, alt, vario, agl}. Zeichnet nur, was sich geändert hat (Bild auf Abruf, in der Wiedergabe mit requestAnimationFrame). Die Spur wird ausgedünnt
   (Douglas-Peucker in 3D, höchstens ~1400 Punkte): Flüge mit Sekundentakt und mehreren Stunden bleiben flüssig. */
(function (root) {
  "use strict";
  const KLASSE = ["#ffffff", "#3ddc84", "#ff5a5f"], // Variofarben: normal / steigt / sinkt stark (wie im Höhenprofil)
    varioCls = v => (v >= 0.5 ? 1 : v <= -2 ? 2 : 0);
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
  function loadImg(url) {
    return new Promise((res, rej) => {
      const i = new Image(),
        to = setTimeout(() => rej(new Error("Kachel (Zeit abgelaufen)")), 20000);
      i.crossOrigin = "anonymous";
      i.referrerPolicy = "strict-origin-when-cross-origin"; // nur für die Weiterleitung zum Anbieter, wenn der Server keine Kachel hat (OSM sperrt Abrufe ohne Herkunft)
      i.onload = () => (clearTimeout(to), res(i));
      i.onerror = () => (clearTimeout(to), rej(new Error("Kachel")));
      i.src = url;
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
    overlay.addEventListener("pointerdown", e => {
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
    const self = this,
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
    function paint() {
      if (!W) size();
      if (!W || !H) return;
      const tn = base.time(),
        end = base.idxOf(tn),
        fr = end < n - 1 && fixes[end + 1].t > fixes[end].t ? (tn - fixes[end].t) / (fixes[end + 1].t - fixes[end].t) : 0,
        cur = end < n - 1 ? [0, 1, 2].map(k => pts[end][k] + (pts[end + 1][k] - pts[end][k]) * fr) : pts[end].slice();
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
      // Schatten (Spur auf dem Boden)
      ctx.strokeStyle = "rgba(0,0,0,.4)";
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
      ctx.strokeStyle = "rgba(255,255,255,.1)";
      ctx.beginPath();
      for (let i = takeoff; i <= end; i += 30 * stp) {
        const a = proj(pts[i][0], pts[i][1], pts[i][2]),
          b = proj(pts[i][0], pts[i][1], minZ);
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
      }
      ctx.stroke();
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
          c = varioCls(vario[k]);
        if (c !== run || !pen) {
          if (pen) ctx.stroke();
          ctx.strokeStyle = KLASSE[c];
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
        ctx.lineTo(cp[0], cp[1]);
        ctx.stroke();
      }
      // Start und aktuelle Position
      const s0 = proj(pts[takeoff][0], pts[takeoff][1], pts[takeoff][2]);
      ctx.fillStyle = "#9fb";
      ctx.beginPath();
      ctx.arc(s0[0], s0[1], 5, 0, 7);
      ctx.fill();
      ctx.fillStyle = "#ffb703";
      ctx.strokeStyle = "#fff";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cp[0], cp[1], 7, 0, 7);
      ctx.fill();
      ctx.stroke();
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
    });
    self.kind = "simple";
    self.exaggeration = zex;
    self.setMode = () => {};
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
      pts = fixes.map(f => [(f.lon - lon0) * kx, (f.lat - lat0) * ky, f.alt]);
    // ---- Flugspur ausdünnen (Douglas-Peucker in 3D, Meter), höchstens ~1400 Punkte; je Abschnitt Farbklasse nach mittlerem Steigen ----
    const trk = (() => {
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
        let c = 0;
        for (let k = i0; k <= i1; k++) c += keep[k];
        return c;
      };
      let tol = 1.2;
      while (dp(tol) > 1400 && tol < 80) tol *= 1.35;
      const idx = [];
      for (let k = i0; k <= i1; k++) if (keep[k]) idx.push(k);
      return idx;
    })();
    const trkCls = (() => {
      const o = new Uint8Array(Math.max(0, trk.length - 1));
      for (let k = 0; k < o.length; k++) {
        let s2 = 0,
          c = 0;
        for (let i = trk[k]; i <= trk[k + 1]; i++) {
          s2 += vario[i];
          c++;
        }
        o[k] = varioCls(s2 / c);
      }
      return o;
    })();
    let ready = false,
      W = 0,
      H = 0,
      dpr = 1,
      grid = null,
      style = hooks.style && TEX[hooks.style] ? hooks.style : "map",
      yaw = 0.6,
      pitch = 0.55,
      zoom = 1,
      zex = 1.5,
      mode = "orbit",
      dprCap = 2,
      ftAvg = 0,
      ftN = 0,
      camE = null,
      camT = null,
      camLast = 0,
      hdg = 0,
      pil = null, // Pilotensicht: {kurs, nick, rollen} (nachgeführt), pilT: Zeit des letzten Bildes, look*: Umschauen per Ziehen/Pfeiltasten, pilCam: letzter Kamerazustand (Tests)
      pilT = 0,
      pilNach = false,
      pilSpiel = false,
      lookYaw = 0,
      lookPitch = 0,
      pilCam = null;
    let gl, prog, buf, idxBuf, nIdx, tex, heights = null, minZ = 1e9, maxZ = -1e9, cx = 0, cy = 0, span = 1, baseR = 1000, midZ = 0, maxTex = 2048, MAXG = 250, idxType = 0x1403, mvp = null;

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

    // Textur: Karte bzw. Satellitenbild eine Stufe feiner als das Höhenmodell, höchstens 8 × 8 Kacheln (64) – schont Handy und Kartenserver
    async function loadTex(st) {
      const {tx0, ty0, tw, th, zd} = grid,
        side = Math.max(2, Math.min(8, Math.floor(maxTex / 256)));
      let zt = Math.min(zd + 4, 18);
      while (zt > zd && (tw << (zt - zd) > side || th << (zt - zd) > side || (tw << (zt - zd)) * (th << (zt - zd)) > 64)) zt--;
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
          ph = pot(tc.height),
          pc = document.createElement("canvas");
        pc.width = pw;
        pc.height = ph;
        const px2 = pc.getContext("2d");
        px2.imageSmoothingQuality = "high";
        px2.drawImage(tc, 0, 0, pw, ph);
        return {tc: pc, texOk};
      }
      return {tc, texOk};
    }
    function upload(tc, texOk) {
      gl.bindTexture(gl.TEXTURE_2D, tex);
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
      if (ani && texOk) gl.texParameterf(gl.TEXTURE_2D, ani.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(ani.MAX_TEXTURE_MAX_ANISOTROPY_EXT) || 1));
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.useProgram(prog);
      gl.uniform1f(gl.getUniformLocation(prog, "hasTex"), texOk ? 1 : 0);
      self.texOk = texOk;
      return texOk;
    }
    /** Karte ↔ Satellit umschalten (Gelände bleibt). */
    self.setStyle = async st => {
      if (!ready || st === style || !TEX[st]) return;
      const r = await loadTex(st);
      if (base.isDead()) return;
      if (!r.texOk) {
        if (hooks.onStyleFail) hooks.onStyleFail(st);
        return;
      }
      style = st;
      upload(r.tc, true);
      self.redraw();
    };
    self.getStyle = () => style;
    self.attribution = () => TEX[style].attr + " · Höhen: AWS Terrain Tiles";

    async function build() {
      gl = canvas.getContext("webgl", {antialias: true, alpha: true, preserveDrawingBuffer: true});
      if (!gl) throw new Error("WebGL");
      const u32 = !!gl.getExtension("OES_element_index_uint");
      maxTex = Math.min(4096, gl.getParameter(gl.MAX_TEXTURE_SIZE) || 2048);
      MAXG = u32 ? 320 : 250; // Gitterpunkte je Seite (Uint16-Indizes erlauben nur 250)
      idxType = u32 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
      // DEM-Zoom: höchstens 4×4 Kacheln
      let zd = 14;
      while (zd > 6 && (Math.floor(mx(d, zd)) - Math.floor(mx(c, zd)) + 1) * (Math.floor(my(a, zd)) - Math.floor(my(b, zd)) + 1) > 25) zd--;
      const tx0 = Math.floor(mx(c, zd)),
        tx1 = Math.floor(mx(d, zd)),
        ty0 = Math.floor(my(b, zd)),
        ty1 = Math.floor(my(a, zd)),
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
      if (base.isDead()) return;
      const px = dc.getImageData(0, 0, dem.width, dem.height).data,
        gnx = Math.min(MAXG, tw * 256),
        gny = Math.min(MAXG, th * 256),
        hgt = new Float32Array(gnx * gny),
        verts = new Float32Array(gnx * gny * 5);
      const sample = (u, v) => {
        const fx = u * (dem.width - 1),
          fy = v * (dem.height - 1),
          x0 = Math.floor(fx),
          y0 = Math.floor(fy),
          x1 = Math.min(dem.width - 1, x0 + 1),
          y1 = Math.min(dem.height - 1, y0 + 1),
          tx = fx - x0,
          ty = fy - y0,
          e = (x, y) => {
            const i = (y * dem.width + x) * 4;
            return px[i] * 256 + px[i + 1] + px[i + 2] / 256 - 32768;
          };
        return (e(x0, y0) * (1 - tx) + e(x1, y0) * tx) * (1 - ty) + (e(x0, y1) * (1 - tx) + e(x1, y1) * tx) * ty;
      };
      for (let j = 0; j < gny; j++)
        for (let i = 0; i < gnx; i++) {
          const u = i / (gnx - 1),
            v = j / (gny - 1),
            lon = lonOf(tx0 + u * tw, zd),
            lat = latOf(ty0 + v * th, zd),
            h = sample(u, v),
            o = (j * gnx + i) * 5;
          hgt[j * gnx + i] = h;
          minZ = Math.min(minZ, h);
          maxZ = Math.max(maxZ, h);
          verts[o] = (lon - lon0) * kx;
          verts[o + 1] = (lat - lat0) * ky;
          verts[o + 2] = h;
          verts[o + 3] = u;
          verts[o + 4] = v;
        }
      heights = {hgt, gnx, gny, verts};
      grid = {tx0, ty0, tw, th, zd};
      const {tc, texOk: t0} = await loadTex(style);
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
      // Normalen für die Schattierung
      const nrm = new Float32Array(gnx * gny * 3);
      for (let j = 0; j < gny; j++)
        for (let i = 0; i < gnx; i++) {
          const i0 = Math.max(0, i - 1),
            i1 = Math.min(gnx - 1, i + 1),
            j0 = Math.max(0, j - 1),
            j1 = Math.min(gny - 1, j + 1),
            dx = verts[(j * gnx + i1) * 5] - verts[(j * gnx + i0) * 5],
            dy = verts[(j1 * gnx + i) * 5 + 1] - verts[(j0 * gnx + i) * 5 + 1],
            hx = ((hgt[j * gnx + i1] - hgt[j * gnx + i0]) * zex) / (dx || 1),
            hy = ((hgt[j1 * gnx + i] - hgt[j0 * gnx + i]) * zex) / (dy || -1),
            nn = norm([-hx, -hy, 1]),
            o = (j * gnx + i) * 3;
          nrm[o] = nn[0];
          nrm[o + 1] = nn[1];
          nrm[o + 2] = nn[2];
        }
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
        sh(gl.VERTEX_SHADER, "attribute vec3 p;attribute vec2 t;attribute vec3 n;uniform mat4 m;uniform float ze;uniform float z0;varying vec2 vt;varying vec3 vn;varying float vh;void main(){vt=t;vn=n;vh=p.z;gl_Position=m*vec4(p.xy,(p.z-z0)*ze,1.0);}")
      );
      gl.attachShader(
        prog,
        sh(
          gl.FRAGMENT_SHADER,
          "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\nvarying vec2 vt;varying vec3 vn;varying float vh;uniform sampler2D s;uniform float hasTex;uniform float zf0;uniform float zf1;void main(){vec3 L=normalize(vec3(-0.5,-0.6,0.7));float l=0.45+0.75*max(dot(normalize(vn),L),0.0);vec3 base=mix(mix(vec3(0.35,0.5,0.3),vec3(0.62,0.58,0.5),clamp((vh-zf0)/(zf1-zf0),0.0,1.0)),texture2D(s,vt).rgb,hasTex);gl_FragColor=vec4(base*l,1.0);}"
        )
      );
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("Shader");
      gl.useProgram(prog);
      const inter = new Float32Array(gnx * gny * 8);
      for (let k = 0; k < gnx * gny; k++) {
        inter.set(verts.subarray(k * 5, k * 5 + 3), k * 8);
        inter.set(verts.subarray(k * 5 + 3, k * 5 + 5), k * 8 + 3);
        inter.set(nrm.subarray(k * 3, k * 3 + 3), k * 8 + 5);
      }
      buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, inter, gl.STATIC_DRAW);
      const loc = nm => gl.getAttribLocation(prog, nm);
      gl.enableVertexAttribArray(loc("p"));
      gl.vertexAttribPointer(loc("p"), 3, gl.FLOAT, false, 32, 0);
      gl.enableVertexAttribArray(loc("t"));
      gl.vertexAttribPointer(loc("t"), 2, gl.FLOAT, false, 32, 12);
      gl.enableVertexAttribArray(loc("n"));
      gl.vertexAttribPointer(loc("n"), 3, gl.FLOAT, false, 32, 20);
      const idx = idxType === 0x1405 ? new Uint32Array((gnx - 1) * (gny - 1) * 6) : new Uint16Array((gnx - 1) * (gny - 1) * 6);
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
      idxBuf = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
      nIdx = idx.length;
      tex = gl.createTexture();
      const texOk = upload(tc, t0);
      gl.uniform1f(gl.getUniformLocation(prog, "zf0"), minZ);
      gl.uniform1f(gl.getUniformLocation(prog, "zf1"), maxZ + 1);
      gl.enable(gl.DEPTH_TEST);
      baseR = span * 1.6;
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
      if (hooks.onReady) hooks.onReady(texOk);
      base.now();
    }

    // Höhe des Geländes an Position (Meter-Koordinaten) – für Fußpunkte der Flugspur
    function groundAt(x, y) {
      if (!heights) return minZ;
      const {gnx, gny, verts} = heights,
        x0 = verts[0],
        x1 = verts[(gnx - 1) * 5],
        y0 = verts[1],
        y1 = verts[(gny - 1) * gnx * 5 + 1],
        i = Math.max(0, Math.min(gnx - 1, Math.round(((x - x0) / (x1 - x0)) * (gnx - 1)))),
        j = Math.max(0, Math.min(gny - 1, Math.round(((y - y0) / (y1 - y0)) * (gny - 1))));
      return heights.hgt[j * gnx + i];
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
      return [f(0), f(1), f(2)];
    };
    const atT = tm => {
      tm = Math.max(fixes[sum.takeoffIdx].t, Math.min(fixes[sum.landingIdx].t, tm));
      const i = base.idxOf(tm);
      if (i >= n - 1) return pts[n - 1].slice();
      const dt = fixes[i + 1].t - fixes[i].t;
      return cr(i, dt > 0 ? (tm - fixes[i].t) / dt : 0);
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

    function paint() {
      if (!ready || base.isDead()) return;
      const t0 = performance.now(),
        tn = base.time(),
        pos = base.idxOf(tn),
        tz = v => (v - minZ) * zex,
        cur = atT(tn),
        chase = mode === "chase",
        pilot = mode === "pilot" && !!root.GsRechnung;
      if (pilot) {
        // Pilotensicht: Auge am Gleitschirm (Flughöhe + 2 m, nie unter dem Gelände), Blick in Flugrichtung; Kurs, Nick und Rollen kommen als Zeitfunktion aus den Messpunkten
        const G = root.GsRechnung,
          spiel = self.isPlaying();
        if (spiel !== pilSpiel) {
          pilSpiel = spiel; // Beginn oder Ende der Wiedergabe: die Zeit seit dem letzten Bild zählt nicht (kein Ruck)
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
        if (!self.isPlaying() && Math.max(Math.abs(G.bogenDiff(pil.kurs, ziel.kurs)), Math.abs(pil.nick - ziel.nick), Math.abs(pil.rollen - ziel.rollen)) > 0.002) pilNach = true;
        const h = pil.kurs + lookYaw,
          pn = Math.max(-1.3, Math.min(1.3, pil.nick + lookPitch)),
          ea = Math.max(cur[2] + 2, groundAt(cur[0], cur[1]) + 2.5),
          eye = [cur[0], cur[1], tz(ea)],
          dir = [Math.sin(h) * Math.cos(pn), Math.cos(h) * Math.cos(pn), Math.sin(pn)],
          sr = Math.sin(pil.rollen),
          up = [Math.cos(h) * sr, -Math.sin(h) * sr, Math.cos(pil.rollen)],
          fov = 2 * Math.atan(Math.tan(0.55) / Math.max(0.6, Math.min(4, zoom)));
        pilCam = {kurs: pil.kurs, nick: pil.nick, rollen: pil.rollen, lookYaw, lookPitch, alt: ea, fov};
        mvp = mul(persp(fov, W / H, 2, 60000), lookAt(eye, [eye[0] + dir[0] * 100, eye[1] + dir[1] * 100, eye[2] + dir[2] * 100], up));
        gl.clearColor(0.55, 0.74, 0.92, 1);
      } else if (chase) {
        // Verfolgerkamera: hinter und über dem Piloten, weich nachgeführt (die Flugrichtung kommt aus dem Verlauf der Spur)
        const h = heading(tn, 5000);
        if (h !== null) hdg = h;
        const dtc = camLast ? Math.min(120, t0 - camLast) : 0;
        camLast = t0;
        const fx = Math.sin(hdg),
          fy = Math.cos(hdg),
          D = 1 / zoom,
          e = [cur[0] - fx * 110 * D, cur[1] - fy * 110 * D, cur[2] + 35 * D],
          tg = [cur[0] + fx * 15, cur[1] + fy * 15, cur[2]];
        e[2] = Math.max(e[2], groundAt(e[0], e[1]) + 12);
        if (!camE) {
          camE = e.slice();
          camT = tg.slice();
        } else {
          const a1 = 1 - Math.exp(-dtc / 500),
            a2 = 1 - Math.exp(-dtc / 300);
          for (let i = 0; i < 3; i++) {
            camE[i] += (e[i] - camE[i]) * a1;
            camT[i] += (tg[i] - camT[i]) * a2;
          }
        }
        mvp = mul(persp(0.95, W / H, 5, 60000), lookAt([camE[0], camE[1], tz(Math.max(camE[2], groundAt(camE[0], camE[1]) + 8))], [camT[0], camT[1], tz(camT[2])], [0, 0, 1]));
        gl.clearColor(0.55, 0.74, 0.92, 1);
      } else {
        const target = [cx, cy, (midZ - minZ) * zex],
          r = (baseR / zoom) * (W < H ? Math.min(2.2, (H / W) * 0.8) : 1),
          eye = [target[0] + r * Math.sin(yaw) * Math.cos(pitch), target[1] - r * Math.cos(yaw) * Math.cos(pitch), target[2] + r * Math.sin(pitch)];
        mvp = mul(persp(0.8, W / H, r * 0.02, r * 12), lookAt(eye, target, [0, 0, 1]));
        gl.clearColor(0.1, 0.2, 0.33, 1);
      }
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.useProgram(prog);
      gl.uniformMatrix4fv(gl.getUniformLocation(prog, "m"), false, mvp);
      gl.uniform1f(gl.getUniformLocation(prog, "ze"), zex);
      gl.uniform1f(gl.getUniformLocation(prog, "z0"), minZ);
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
      gl.drawElements(gl.TRIANGLES, nIdx, idxType, 0);
      // Überlagerung: Flugspur
      const o = overlay.getContext("2d");
      o.setTransform(dpr, 0, 0, dpr, 0, 0);
      o.clearRect(0, 0, W, H);
      o.lineCap = "round";
      o.lineJoin = "round";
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
      const cs = pilot ? null : toScreen(cur[0], cur[1], tz(cur[2])); // in der Pilotensicht sitzt die Kamera im Punkt
      if (P2.length) {
        C2.push(C2.length ? C2[C2.length - 1] : 0);
        P2.push(cs);
      } else P2.push(cs);
      // Schatten: ein Linienzug
      o.strokeStyle = "rgba(0,0,0,.65)";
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
          o.strokeStyle = KLASSE[c0];
          o.beginPath();
          o.moveTo(a0[0], a0[1]);
          runC = c0;
          pen = true;
        }
        o.lineTo(b0[0], b0[1]);
      }
      if (pen) o.stroke();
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
      if (hooks.onFrame) hooks.onFrame(zustand(fixes, vario, sum, tn, base.idxOf, cur[2] - groundAt(cur[0], cur[1])));
      if (pilNach) {
        pilNach = false;
        self.redraw();
      }
      // Bei langsamer Darstellung die Auflösung schrittweise senken (nie unter 1×)
      const dtm = performance.now() - t0;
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
        if (mode === "chase") return;
        yaw -= dx * 0.008;
        pitch = Math.max(0.08, Math.min(1.45, pitch + dy * 0.005));
        self.redraw();
      },
      zoom: f => {
        zoom = Math.max(0.3, Math.min(8, zoom * f));
        self.redraw();
      },
      turnBy: (dy, dp) => {
        if (mode === "pilot") {
          lookYaw = Math.max(-1.6, Math.min(1.6, lookYaw + dy));
          lookPitch = Math.max(-0.7, Math.min(0.7, lookPitch - dp));
          self.redraw();
          return;
        }
        if (mode === "chase") return;
        yaw -= dy;
        pitch = Math.max(0.08, Math.min(1.45, pitch + dp));
        self.redraw();
      },
    });
    self.kind = "terrain";
    self.trackPoints = trk.length; // (Test) Zahl der gezeichneten Spurpunkte
    self.setMode = m => {
      mode = m === "chase" ? "chase" : m === "pilot" ? "pilot" : "orbit";
      camE = camT = null;
      pil = null;
      lookYaw = lookPitch = 0;
      camLast = 0;
      zoom = 1;
      self.redraw();
    };
    self.getMode = () => mode;
    self.resetView = () => {
      yaw = 0.6;
      pitch = 0.55;
      zoom = 1;
      camE = camT = null;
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
