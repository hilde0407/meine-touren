/* =====================  3.111.0 Ski Alpin: Tagesübersicht als Bild und als Video zum Teilen  =====================
   Zwei Teile. Der reine Teil (window.SkiBild, läuft auch unter Node: tests/test_ski_3111.py) rechnet die Aufteilung der Bilder (Hochformat 1080 × 1350, Quadrat 1080 × 1080), die Kamerafahrt des Videos,
   die Farben für hell und dunkel und zeichnet auf eine Leinwand (zeichne, buehne). Der Seitenteil (Funktionen ski…, nur im Browser) baut den Dialog „Als Bild teilen“: Standbild der 3D-Ansicht
   (WebGL- und Beschriftungsleinwand der Bühne) mit Titel, Datum, Kennzahlen, Zeitverteilung, Legende und Quellenhinweis; Speichern über saveFile (Download, in der Android-App über den Server),
   Teilen über die Web-Share-Funktion mit Datei, wo der Browser sie kann. Das Video (12 bis 15 s, Kamerafahrt von der Gesamtansicht in einen Kreisflug) nimmt MediaRecorder von einer Leinwand auf,
   die die Bühne Bild für Bild abbildet; es gibt den Schalter nur, wenn Browser und Gelände es können (Merkmalserkennung). Keine Zeitabhängigkeit in der Rechnung: die Fahrt ist eine reine Funktion
   des Fortschritts p (0 bis 1). Die Texte im Bild laufen über TL (Sprache der Seite). */
(function (root) {
  "use strict";
  const FORMATE = {
    hoch: {id: "hoch", w: 1080, h: 1350, name: "Hochformat 4:5"},
    quadrat: {id: "quadrat", w: 1080, h: 1080, name: "Quadrat 1:1"},
  };
  /* Kennfarben der Zeit-Rollen (wie style.css, .skiz-…) */
  const ZEITFARBEN = {piste: "#2f7fe0", lift: "#5b6575", warten: "#f08c00", pause: "#8e44ad", aufstieg: "#2e9e4f", sonst: "#9aa1ab"};
  const THEMEN = {
    hell: {bg: "#f6f8f3", karte: "#ffffff", ink: "#0e2a2b", mut: "#5b6f6c", rule: "#c9d3cc", soft: "#dbe3dc", akz: "#f2c230", akzInk: "#241d00"},
    dunkel: {bg: "#0b1718", karte: "#10272a", ink: "#e3ece8", mut: "#8aa5a1", rule: "#25403f", soft: "#183234", akz: "#f2c230", akzInk: "#241d00"},
  };
  const R = (x, y, w, h) => ({x, y, w, h});

  /* Aufteilung: Rechtecke von Kopf, Bühne, Legende, Kennzahlen (Kacheln), Zeitverteilung (Balken, Legende) und Fuß. Alles in Bildpunkten des Formats (1080 breit). */
  function layout(id) {
    const f = FORMATE[id] || FORMATE.hoch,
      m = 48,
      W = f.w - 2 * m;
    let L;
    if (f.id === "quadrat") {
      L = {
        kopf: R(m, 34, W, 100),
        buehne: R(m, 142, W, 410),
        legende: R(m, 560, W, 34),
        zahlen: {x: m, y: 602, w: W, h: 182, sp: 3, ze: 2, kh: 86, gap: 10, wert: 34, label: 20},
        zeitBalken: R(m, 802, W, 22),
        zeitLegende: R(m, 836, W, 120),
        fuss: R(m, 972, W, 70),
        titel: 50,
        sub: 28,
        legZ: 2,
      };
    } else {
      L = {
        kopf: R(m, 44, W, 120),
        buehne: R(m, 176, W, 660),
        legende: R(m, 846, W, 40),
        zahlen: {x: m, y: 904, w: W, h: 190, sp: 3, ze: 2, kh: 88, gap: 14, wert: 44, label: 22},
        zeitBalken: R(m, 1112, W, 26),
        zeitLegende: R(m, 1152, W, 112),
        fuss: R(m, 1282, W, 50),
        titel: 56,
        sub: 30,
        legZ: 2,
      };
    }
    L.format = f;
    L.kacheln = [];
    const z = L.zahlen,
      kw = (z.w - (z.sp - 1) * z.gap) / z.sp;
    for (let i = 0; i < z.sp * z.ze; i++) L.kacheln.push(R(Math.round(z.x + (i % z.sp) * (kw + z.gap)), z.y + Math.floor(i / z.sp) * (z.kh + z.gap), Math.round(kw), z.kh));
    return L;
  }

  /* Rechteck, in das ein Bild von sw × sh ganz hineinpasst (Mitte, ohne Verzerrung) */
  function passe(sw, sh, r) {
    if (!(sw > 0 && sh > 0)) return R(r.x, r.y, r.w, r.h);
    const k = Math.min(r.w / sw, r.h / sh),
      w = sw * k,
      h = sh * k;
    return R(r.x + (r.w - w) / 2, r.y + (r.h - h) / 2, w, h);
  }

  /* Text auf die Breite kürzen (mit …); mess(text) → Breite */
  function kuerze(mess, text, maxW) {
    text = String(text == null ? "" : text);
    if (mess(text) <= maxW) return text;
    let lo = 0,
      hi = text.length;
    while (lo < hi) {
      const m = (lo + hi + 1) >> 1;
      if (mess(text.slice(0, m).trimEnd() + "…") <= maxW) lo = m;
      else hi = m - 1;
    }
    return lo > 0 ? text.slice(0, lo).trimEnd() + "…" : "…";
  }

  /* Kamerafahrt des Videos: Fortschritt p (0 bis 1) und Ausgangsansicht v0 {yaw, pitch, zoom, x, y, z} → Ansicht. Erst fährt die Kamera aus der Gesamtansicht näher heran (bis p = 0,22),
     dann kreist sie einmal um den Tag (Kurs +360° mit weichem Anfang und Ende), zuletzt geht sie zurück in die Ausgangsansicht (ab p = 0,88), damit die Aufnahme zum Anfang passt. */
  const glatt = x => {
    x = Math.max(0, Math.min(1, x));
    return x * x * (3 - 2 * x);
  };
  function kamera(p, v0) {
    p = Math.max(0, Math.min(1, p));
    const nah = glatt(p / 0.22) * (1 - glatt((p - 0.88) / 0.12)),
      kreis = glatt(p);
    return {
      yaw: v0.yaw + 2 * Math.PI * kreis,
      pitch: v0.pitch + 0.09 * Math.sin(Math.PI * p),
      zoom: v0.zoom * (1 + 0.45 * nah),
      x: v0.x,
      y: v0.y,
      z: v0.z,
    };
  }

  /* Videoformat wählen: das erste, das MediaRecorder kann (MP4 mit H.264 zuerst, dann WebM); null = Browser kann es nicht */
  const VIDEO_MIME = ["video/mp4;codecs=avc1.42E01E", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];
  function videoMime(win) {
    try {
      if (!win || !win.MediaRecorder || !win.HTMLCanvasElement || !win.HTMLCanvasElement.prototype.captureStream) return null;
      return VIDEO_MIME.find(x => win.MediaRecorder.isTypeSupported(x)) || null;
    } catch (e) {
      return null;
    }
  }

  const rund = (c, x, y, w, h, r) => {
    c.beginPath();
    if (c.roundRect) c.roundRect(x, y, w, h, r);
    else c.rect(x, y, w, h);
  };

  /* Bühnenbild in das Rechteck der Bühne: verschwommener Hintergrund aus demselben Bild (verkleinern und wieder vergrößern, ohne ctx.filter), davor das Bild ganz sichtbar (keine Verzerrung, nichts abgeschnitten) */
  function buehne(c, r, bild, th, sk) {
    sk = sk || 1;
    const rx = r.x * sk,
      ry = r.y * sk,
      rw = r.w * sk,
      rh = r.h * sk,
      rad = 18 * sk;
    c.save();
    rund(c, rx, ry, rw, rh, rad);
    c.clip();
    c.fillStyle = th.soft;
    c.fillRect(rx, ry, rw, rh);
    if (bild && bild.width > 0 && bild.height > 0) {
      const kl = typeof document !== "undefined" ? document.createElement("canvas") : null;
      if (kl) {
        kl.width = 48;
        kl.height = Math.max(8, Math.round((48 * rh) / rw));
        const k = kl.getContext("2d");
        const cov = Math.max(kl.width / bild.width, kl.height / bild.height);
        k.drawImage(bild, (kl.width - bild.width * cov) / 2, (kl.height - bild.height * cov) / 2, bild.width * cov, bild.height * cov);
        c.imageSmoothingEnabled = true;
        c.imageSmoothingQuality = "high";
        c.globalAlpha = 0.9;
        c.drawImage(kl, rx, ry, rw, rh);
        c.globalAlpha = 0.5; // milchiger Schleier: der verschwommene Rand bleibt ruhig
        c.fillStyle = th.bg;
        c.fillRect(rx, ry, rw, rh);
        c.globalAlpha = 1;
      }
      const q = passe(bild.width, bild.height, R(rx, ry, rw, rh));
      c.drawImage(bild, q.x, q.y, q.w, q.h);
    }
    c.restore();
    c.save();
    rund(c, rx, ry, rw, rh, rad);
    c.lineWidth = 2 * sk;
    c.strokeStyle = th.rule;
    c.stroke();
    c.restore();
  }

  /* Ganzes Bild zeichnen. d = {format, dunkel, titel, untertitel, kennzahlen: [{v, u, l}], zeit: [{k, name, wert, anteil}], legende: [{farbe, text, form}], bildLegende, fussL, fussR, bild (Bühnenbild),
     tr (Übersetzung)}; opt = {ohneBuehne, skala}. Alle sichtbaren Wörter gehen durch d.tr. */
  function zeichne(c, d, opt) {
    opt = opt || {};
    const sk = opt.skala || 1,
      L = layout(d.format),
      th = THEMEN[d.dunkel ? "dunkel" : "hell"],
      tr = d.tr || (x => x),
      FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
    c.save();
    c.scale(sk, sk);
    c.fillStyle = th.bg;
    c.fillRect(0, 0, L.format.w, L.format.h);
    // Kopf: gelber Streifen, Titel, Datum
    c.fillStyle = th.akz;
    c.fillRect(L.kopf.x, L.kopf.y - 24, 84, 8);
    c.textBaseline = "alphabetic";
    c.textAlign = "left";
    c.fillStyle = th.ink;
    c.font = `700 ${L.titel}px ${FONT}`;
    c.fillText(kuerze(t => c.measureText(t).width, d.titel, L.kopf.w), L.kopf.x, L.kopf.y + L.titel - 4);
    c.fillStyle = th.mut;
    c.font = `500 ${L.sub}px ${FONT}`;
    c.fillText(kuerze(t => c.measureText(t).width, d.untertitel, L.kopf.w), L.kopf.x, L.kopf.y + L.titel + L.sub + 6);
    // Bühne
    if (!opt.ohneBuehne) buehne(c, L.buehne, d.bild, th, 1);
    // Legende der Färbung (eine Zeile)
    c.font = `500 ${L.format.id === "quadrat" ? 20 : 22}px ${FONT}`;
    c.textBaseline = "middle";
    let lx = L.legende.x;
    const ly = L.legende.y + L.legende.h / 2;
    c.fillStyle = th.mut;
    if (d.bildLegende) {
      const t = tr(d.bildLegende) + ":";
      c.fillText(t, lx, ly);
      lx += c.measureText(t).width + 14;
    }
    for (const e of d.legende || []) {
      const t = e.text;
      const w = 30 + c.measureText(t).width + 18;
      if (lx + w > L.legende.x + L.legende.w + 4) break;
      c.fillStyle = e.farbe;
      if (e.form === "linie") c.fillRect(lx, ly - 3, 24, 6);
      else {
        c.beginPath();
        c.arc(lx + 9, ly, 9, 0, 7);
        c.fill();
      }
      c.fillStyle = th.ink;
      c.fillText(t, lx + 30, ly);
      lx += w;
    }
    // Kennzahlen: Kacheln mit Wert, Einheit und Name
    L.kacheln.forEach((r, i) => {
      const z = (d.kennzahlen || [])[i];
      if (!z) return;
      c.fillStyle = th.karte;
      rund(c, r.x, r.y, r.w, r.h, 14);
      c.fill();
      c.strokeStyle = th.rule;
      c.lineWidth = 2;
      c.stroke();
      c.textBaseline = "alphabetic";
      c.fillStyle = th.ink;
      c.font = `700 ${L.zahlen.wert}px ${FONT}`;
      c.fillText(z.v, r.x + 18, r.y + L.zahlen.wert + 8);
      const vw = c.measureText(z.v).width;
      if (z.u) {
        c.fillStyle = th.mut;
        c.font = `500 ${Math.round(L.zahlen.wert * 0.5)}px ${FONT}`;
        c.fillText(" " + z.u, r.x + 18 + vw, r.y + L.zahlen.wert + 8);
      }
      c.fillStyle = th.mut;
      c.font = `500 ${L.zahlen.label}px ${FONT}`;
      c.fillText(kuerze(t => c.measureText(t).width, tr(z.l), r.w - 30), r.x + 18, r.y + r.h - 12);
    });
    // Zeitverteilung: Balken und Legende (zwei Zeilen)
    const zb = L.zeitBalken,
      sum = (d.zeit || []).reduce((q, e) => q + e.wert, 0) || 1;
    c.save();
    rund(c, zb.x, zb.y, zb.w, zb.h, zb.h / 2);
    c.clip();
    c.fillStyle = th.soft;
    c.fillRect(zb.x, zb.y, zb.w, zb.h);
    let bx = zb.x;
    for (const e of d.zeit || []) {
      const w = (e.wert / sum) * zb.w;
      c.fillStyle = ZEITFARBEN[e.k] || th.mut;
      c.fillRect(bx, zb.y, Math.max(0, w - 2), zb.h);
      bx += w;
    }
    c.restore();
    const zl = L.zeitLegende,
      sp = 3,
      zw = zl.w / sp,
      fz = L.format.id === "quadrat" ? 20 : 22,
      zh = zl.h / L.legZ;
    c.textBaseline = "alphabetic";
    (d.zeit || []).forEach((e, i) => {
      if (i >= sp * L.legZ) return;
      const x = zl.x + (i % sp) * zw,
        y = zl.y + Math.floor(i / sp) * zh;
      c.fillStyle = ZEITFARBEN[e.k] || th.mut;
      c.fillRect(x, y + 6, 16, 16);
      c.fillStyle = th.ink;
      c.font = `600 ${fz}px ${FONT}`;
      c.fillText(kuerze(t => c.measureText(t).width, tr(e.name), zw - 34), x + 26, y + fz + 2);
      c.fillStyle = th.mut;
      c.font = `500 ${fz}px ${FONT}`;
      c.fillText(e.text, x + 26, y + 2 * fz + 8);
    });
    // Fuß: Quelle und Hinweise
    c.textBaseline = "alphabetic";
    c.fillStyle = th.mut;
    c.font = `500 ${L.format.id === "quadrat" ? 17 : 18}px ${FONT}`;
    const f = L.fuss;
    c.fillText(kuerze(t => c.measureText(t).width, d.fussL || "", f.w), f.x, f.y + 18);
    c.fillText(kuerze(t => c.measureText(t).width, d.fussR || "", f.w), f.x, f.y + 44);
    c.restore();
    return L;
  }

  const api = {FORMATE, ZEITFARBEN, THEMEN, layout, passe, kuerze, kamera, videoMime, buehne, zeichne, VIDEO_MIME, glatt};
  root.SkiBild = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);

/* ---------- Seitenteil: Dialog „Als Bild teilen“, Standbild, Video (nur im Browser aufgerufen) ---------- */
  const SKI_VIDEO_S = 13; // Dauer der Kamerafahrt in Sekunden (12 bis 15)
  const skiExFormat = () => (gsLs("skiexf") === "quadrat" ? "quadrat" : "hoch");

  /* Knopf unter der Bühne */
  function skiExportHtml() {
    return `<div class="skiexp" id="skiexp"><button type="button" class="btn alt sm skiexb" id="skiexbtn">Als Bild teilen …</button></div>`;
  }
  function skiExportStart() {
    const b = document.getElementById("skiexbtn");
    if (b) b.onclick = () => skiExportOeffne();
  }

  /* Bühnenbild: WebGL-Leinwand (Gelände) und Beschriftungsleinwand (Linien, Marken) zusammen, sofort frisch gezeichnet */
  function skiBuehnenBild() {
    const g = window.GS_STAGE,
      ov = document.getElementById("gsov"),
      gl = document.getElementById("gsgl");
    if (!g || !ov || !ov.width) return null;
    try {
      if (g.now) g.now();
    } catch (e) {
      /* egal */
    }
    const c = document.createElement("canvas");
    c.width = ov.width;
    c.height = ov.height;
    const x = c.getContext("2d");
    if (gl && !gl.hidden && gl.width > 0) x.drawImage(gl, 0, 0, c.width, c.height);
    x.drawImage(ov, 0, 0, c.width, c.height);
    return c;
  }

  /* Texte und Werte des Bildes aus dem Zustand der Seite */
  function skiExportDaten(fid) {
    const S = SKI,
      A = S.A,
      Z = A.summary.zeit,
      R = SkiRechnung,
      tr = skiTr,
      sm = A.summary,
      dauer = fmtDauerTeile(Z.gesamt);
    const kz = [
      {v: fmtZahl(sm.abfahrtAnzahl, 0), u: "", l: "Abfahrten"},
      {v: fmtZahl(sm.abstiegM, 0), u: "m", l: "Abstieg"},
      {v: fmtKm(sm.pistenM / 1000, {einheit: false}), u: "km", l: "Strecke Abfahrten"},
      {v: fmtZahl(sm.vMaxKmh, 0), u: "km/h", l: "Höchste Geschwindigkeit"},
      {v: fmtZahl(sm.hoechstM, 0), u: "m", l: "Höchster Punkt"},
      {v: dauer.v, u: dauer.u, l: "Dauer"},
    ];
    const G = Math.max(1, Z.gesamt),
      zeit = SKI_ZEIT.filter(z => Z[z[0]] >= 1).map(z => ({k: z[0], name: z[1], wert: Z[z[0]], text: `${fmtDauer(Z[z[0]])} · ${fmtZahl((100 * Z[z[0]]) / G, 0)} %`}));
    let leg = [],
      bl = "";
    if (S.modus === "gefaelle") {
      bl = "Gefälle";
      leg = SKI_STUFEN.map((s, i) => ({farbe: i === 3 && S.dunkel ? "#aab3c2" : R.FARBEN_GEF[i], text: `${tr(s.n)} ${tr(s.bis)}`}));
    } else if (S.modus === "tempo") {
      bl = "Tempo";
      leg = SKI_TEMPO.map((s, i) => ({farbe: R.FARBEN_TEMPO[i], text: tr(s)}));
    } else {
      bl = "Tageszeit";
      const dt = Math.max(1, S.t1 - S.t0);
      leg = R.FARBEN_ZEIT.map((c, i) => ({farbe: c, text: gsUhr(S.t0 + (dt * i) / 5)}));
    }
    leg.push({farbe: S.dunkel ? R.FARBE_LIFT_NACHT : R.FARBE_LIFT, text: tr("Lift"), form: "linie"});
    const g = window.GS_STAGE,
      attr = g && g.kind === "terrain" && g.attribution ? g.attribution() : "",
      osm = S.osm && (S.osm.status === "ok" || S.osm.status === "gespeichert") && (S.osm.n.abfahrten || S.osm.n.lifte);
    return {
      format: fid,
      dunkel: S.dunkel,
      titel: S.t.name,
      untertitel: `${fmtDatum(S.t.date)} · ${tr("Skitag")}`,
      kennzahlen: kz,
      zeit,
      legende: leg,
      bildLegende: bl,
      fussL: `Meine Touren · ${tr("Alle Werte sind aus den GPS-Daten berechnet (Schätzung).")}`,
      fussR: [attr, osm ? tr("Pistennamen") + " © OpenStreetMap-Mitwirkende (ODbL)" : ""].filter(Boolean).join(" · "),
      tr,
    };
  }

  function skiExportBild(fid, skala) {
    const d = skiExportDaten(fid),
      L = SkiBild.layout(fid),
      c = document.createElement("canvas");
    c.width = Math.round(L.format.w * (skala || 1));
    c.height = Math.round(L.format.h * (skala || 1));
    d.bild = skiBuehnenBild();
    SkiBild.zeichne(c.getContext("2d"), d, {skala: skala || 1});
    return c;
  }

  const skiDateiName = (ext, fid) => ((SKI.t.name || "skitag").replace(/[^\w\-äöüÄÖÜß ]+/g, "_").trim() || "skitag") + (fid ? "-" + fid : "") + "." + ext;
  const skiBlob = (c, typ, q) => new Promise(res => c.toBlob(res, typ, q));

  /* Dialog */
  function skiExportOeffne() {
    const S = SKI;
    if (!S || !document.getElementById("gsov")) return;
    const g = window.GS_STAGE,
      videoMime = SkiBild.videoMime(window),
      videoOk = !!videoMime && !!g && g.kind === "terrain" && !!g.getView && !!g.setView,
      teilen = f => !!(navigator.canShare && navigator.share && navigator.canShare({files: [f]}));
    const host = uiModal(`<h2>Als Bild teilen</h2>
      <p class="mut skiexl">Standbild der Tagesübersicht, so wie sie gerade auf dem Bildschirm steht (Färbung, gewählte Abfahrt, Blickwinkel).</p>
      <div class="skiexf" id="skiexf" role="group" aria-label="Format">${Object.values(SkiBild.FORMATE)
        .map(f => `<button type="button" class="btn alt sm skiexfb" data-f="${f.id}" aria-pressed="false">${f.name} <small>${f.w} × ${f.h}</small></button>`)
        .join("")}</div>
      <div class="skiexv"><canvas id="skiexc" class="skiexc" role="img" aria-label="Vorschau des Bildes"></canvas></div>
      <p class="mut skiexm" id="skiexm" role="status"></p>
      <div class="uifoot skiexfoot"><button type="button" class="btn ghost" id="skiexx">Schließen</button><button type="button" class="btn alt" id="skiexv"${videoOk ? "" : " hidden"}>Video aufnehmen</button>
      <button type="button" class="btn alt" id="skiext" hidden>Teilen</button><button type="button" class="btn" id="skiexs">Bild speichern</button></div>`);
    const q = id => host.querySelector("#" + id);
    let fid = skiExFormat(),
      abbruch = false,
      laeuft = false,
      png = null;
    const msg = (t, fehler) => {
      q("skiexm").textContent = t || "";
      q("skiexm").classList.toggle("skiexerr", !!fehler);
    };
    host.onClose = () => {
      abbruch = true;
    };
    const vorschau = () => {
      host.querySelectorAll(".skiexfb").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.f === fid)));
      const c = skiExportBild(fid, 0.4),
        v = q("skiexc");
      v.width = c.width;
      v.height = c.height;
      v.getContext("2d").drawImage(c, 0, 0);
      png = null;
      delete v.dataset.fertig;
      // Datei vorbereiten, damit Teilen ohne Wartezeit aus dem Tipp heraus geht (Browser verlangen die Geste)
      const grosz = skiExportBild(fid, 1);
      skiBlob(grosz, "image/png").then(b => {
        if (!b) return msg("Das Bild konnte nicht erstellt werden.", true);
        png = new File([b], skiDateiName("png", fid), {type: "image/png"});
        q("skiext").hidden = !teilen(png);
        v.dataset.fertig = "1";
      });
    };
    host.querySelectorAll(".skiexfb").forEach(b => {
      b.onclick = () => {
        fid = b.dataset.f;
        gsLsSet("skiexf", fid);
        vorschau();
      };
    });
    q("skiexx").onclick = () => host.remove();
    q("skiexs").onclick = async () => {
      if (!png) return;
      try {
        msg(await saveFile("Bild speichern", png.name, png, "image/png"));
      } catch (e) {
        msg(e.message, true);
      }
    };
    q("skiext").onclick = async () => {
      if (!png) return;
      try {
        await navigator.share({files: [png], title: S.t.name});
      } catch (e) {
        if (e && e.name !== "AbortError") msg("Teilen ist nicht möglich: " + (e.message || e), true);
      }
    };
    q("skiexv").onclick = async () => {
      if (laeuft) {
        abbruch = true;
        return;
      }
      laeuft = true;
      abbruch = false;
      const b = q("skiexv");
      b.textContent = "Aufnahme abbrechen";
      q("skiexs").disabled = true;
      try {
        const r = await skiVideoAufnehmen(fid, videoMime, p => msg(`Video wird erstellt … ${Math.round(p * 100)} %`), () => abbruch);
        if (r && !abbruch) {
          const ext = videoMime.includes("mp4") ? "mp4" : "webm";
          msg(await saveFile("Video speichern", skiDateiName(ext, fid), r, videoMime.split(";")[0]));
        } else msg("Die Aufnahme wurde abgebrochen.");
      } catch (e) {
        msg(e.message || String(e), true);
      }
      laeuft = false;
      b.textContent = "Video aufnehmen";
      q("skiexs").disabled = false;
    };
    vorschau();
  }

  /* Video: Bühne Bild für Bild auf eine Leinwand abbilden, Kamera nach SkiBild.kamera(p) führen. Gibt den Blob zurück (null bei Abbruch). Die Dauer kann ein Test über window.SKI_VIDEO_MS verkürzen. */
  async function skiVideoAufnehmen(fid, mime, fortschritt, abgebrochen) {
    const g = window.GS_STAGE,
      L = SkiBild.layout(fid),
      k = 720 / L.format.w,
      v0 = g.getView(),
      dauer = Math.max(200, window.SKI_VIDEO_MS || SKI_VIDEO_S * 1000),
      rc = document.createElement("canvas"),
      d = skiExportDaten(fid);
    rc.width = Math.round(L.format.w * k);
    rc.height = Math.round(L.format.h * k);
    const x = rc.getContext("2d"),
      fest = document.createElement("canvas");
    fest.width = rc.width;
    fest.height = rc.height;
    SkiBild.zeichne(fest.getContext("2d"), d, {ohneBuehne: true, skala: k});
    const th = SkiBild.THEMEN[d.dunkel ? "dunkel" : "hell"],
      bild = () => {
        x.drawImage(fest, 0, 0);
        SkiBild.buehne(x, L.buehne, skiBuehnenBild(), th, k);
      };
    const mr = new MediaRecorder(rc.captureStream(30), {mimeType: mime, videoBitsPerSecond: 5e6}),
      teile = [];
    mr.ondataavailable = e => e.data && e.data.size && teile.push(e.data);
    const ende = new Promise(res => (mr.onstop = res));
    bild();
    mr.start(250);
    const t0 = performance.now();
    await new Promise(res => {
      const schritt = now => {
        const p = Math.min(1, (now - t0) / dauer);
        g.setView(SkiBild.kamera(p, v0), true);
        bild();
        fortschritt(p);
        if (p < 1 && !abgebrochen()) requestAnimationFrame(schritt);
        else res();
      };
      requestAnimationFrame(schritt);
    });
    // 3.112.6: auf langsamen Geräten (oder Software-Grafik) kommt in der Schleife nur ein Einzelbild zustande; MediaRecorder liefert dann mitunter keinen Datenblock. Ein paar zusätzliche Bilder im Abstand und ein ausdrückliches requestData() stellen sicher, dass die Aufnahme nicht leer bleibt.
    for (let i = 0; i < 4 && !abgebrochen(); i++) {
      bild();
      await new Promise(r => setTimeout(r, 120));
    }
    try {
      mr.requestData();
    } catch (e) {}
    mr.stop();
    await ende;
    g.setView(v0);
    if (abgebrochen() || !teile.length) return null;
    return new Blob(teile, {type: mime.split(";")[0]});
  }
