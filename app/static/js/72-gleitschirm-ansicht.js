/* =====================  3.105.0 Gleitschirmflüge: Sonderansicht „Flug“ (#/tour/<id>/flug)  =====================
   Gilt für Touren mit Sportart Gleitschirm (paraglide; auch wenn die Sportart in einer Liste mit weiteren steht) und nur mit Zeit und Höhe in der Strecke.
   Die Tourseite (#/tour/<id>) bekommt bei solchen Touren nur die Einstiegskarte „Flug“ (gsEintragHtml, aufgerufen in 03-tour.js); Bearbeiten, Fotos, Notiz, Bewertung und Teilen bleiben dort
   unverändert. Die Unterseite lädt die Strecke in voller Auflösung (GET /api/tours/<id>/flug-gpx, app/flug.py) und rechnet im Browser (js/70-gleitschirm-rechnung.js):
   Kennzahlen · 3D-Flug (js/71-gleitschirm-3d.js: Gelände mit Fallback auf die einfache Ansicht) · Höhenprofil in Variofarben mit Zeitzeiger · Flugdaten · Thermiken mit Sprung zum Zeitpunkt ·
   Streckenwertung und Wind (Schätzung). Ab 3.105.5: Kamera „Pilotensicht“ (nur Gelände) und stufenloses Tempo (Regler 1× bis 480× plus Schnellwahl). Aufbau der Abschnitte wie die Unterseite „Auswertung“ (details.tls, tlSecHtml). Leitfaden Regel 38. */
const GS_SPORT = "paraglide";
/* Ist die Tour ein Gleitschirmflug? Die Sportart einer Tour ist eine Kennung; steht eine Liste darin („hike,paraglide“), zählt der Flug, sobald paraglide dabei ist. */
const gsIstFlug = t =>
  !!t &&
  String(t.sport || "")
    .split(/[,;|+]/)
    .some(s => sNorm(s.trim()) === GS_SPORT);
Object.assign(TL_ICON, {
  gs3d: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
  gsflug: '<path d="M3 10a9 7 0 0 1 18 0c-2.5-1.5-4-1.5-6 0-1.5-1.5-4.5-1.5-6 0-2-1.5-3.5-1.5-6 0zM8 11l4 9 4-9"/>',
  gswert: '<path d="M5 20V10M12 20V4M19 20v-7"/><path d="M3 20h18"/>',
});
const GS_HIMMEL = {
  de: ["N", "NO", "O", "SO", "S", "SW", "W", "NW"],
  en: ["N", "NE", "E", "SE", "S", "SW", "W", "NW"],
  fr: ["N", "NE", "E", "SE", "S", "SO", "O", "NO"],
  es: ["N", "NE", "E", "SE", "S", "SO", "O", "NO"],
};
const gsHimmel = grad => `<span translate="no">${GS_HIMMEL[FMT_LG()][Math.round((((grad % 360) + 360) % 360) / 45) % 8]}</span>`;
const gsKoord = (la, lo) => `<span translate="no">${fmtZahl(Math.abs(la), 4)}° ${la >= 0 ? "N" : "S"}, ${fmtZahl(Math.abs(lo), 4)}° ${lo >= 0 ? (FMT_LG() === "de" ? "O" : "E") : FMT_LG() === "fr" || FMT_LG() === "es" ? "O" : "W"}</span>`;
const gsUhr = ms => fmtUhrzeit(new Date(ms));
const gsMS = s => `${Math.floor(Math.max(0, s) / 60)}:${fmtPad2(Math.round(Math.max(0, s)) % 60)}`;
const gsVor = (v, d = 1) => (v >= 0 ? "+" : "−") + fmtZahl(Math.abs(v), d);
const gsLs = (k, d = "") => {
  try {
    return localStorage.getItem("mt_gs_" + k) || d;
  } catch (e) {
    return d;
  }
};
const gsLsSet = (k, v) => {
  try {
    localStorage.setItem("mt_gs_" + k, v);
  } catch (e) {
    /* egal */
  }
};
const GS_HINT = "Ziehen dreht und neigt, zwei Finger oder das Mausrad zoomen.",
  GS_HINT_PILOT = "Pilotensicht: Der Blick geht in Flugrichtung. Ziehen schaut sich um, zwei Finger oder das Mausrad zoomen, „Ansicht zurücksetzen“ richtet den Blick wieder nach vorn.",
  GS_HINT_HOEHE = "Die Höhe ist überhöht dargestellt.",
  GS_HINT_KINO = "Kino: Die Kamera wechselt alle paar Sekunden die Einstellung. Ein Tipp aufs Bild wechselt sofort.",
  GS_HINT_VOLL = "Tipp aufs Bild blendet die Bedienung ein und aus.",
  GS_HINT_EINFACH = "In der einfachen Ansicht gibt es nur diese Kamera: Umkreisen, Verfolger, Pilotensicht und Kino brauchen das Gelände.";
const GS_KEINE = {
  "keine-zeit": "Die Strecke dieser Tour hat keine Zeitangaben. Ohne Zeit lässt sich der Flug nicht auswerten.",
  "keine-hoehe": "Die Strecke dieser Tour hat keine Höhenangaben. Ohne Höhe lässt sich der Flug nicht auswerten.",
  "zu-wenig": "Die Strecke dieser Tour hat zu wenige Punkte für eine Flugauswertung.",
  "kein-flug": "Die Aufzeichnung zeigt keinen Flug: Sie ist zu kurz oder die Höhe ändert sich kaum.",
  keine: "Für diese Tour liegt keine Strecke vor.",
};

/* Einstiegskarte auf der Tourseite (nur bei Gleitschirmflügen): kein Laden der Flugdaten, nur der Weg zur Unterseite; ab 3.115.0 ohne Zweitknopf: die 3D-Strecke liegt wie bei allen Touren nur im Menü „Ansehen“, dort steht auch dieser Eintrag */
function gsEintragHtml(t) {
  if (!gsIstFlug(t)) return "";
  const id = encodeURIComponent(String(t.id));
  return `<section class="gsein" id="gsein" aria-labelledby="gseh"><span class="gseic">${symHtml("sp:paraglide", 26)}</span><div class="gseb"><h2 class="gseh" id="gseh">Flug</h2>
    <p class="gset">Flugdaten, Höhenprofil, Thermiken und 3D-Flug dieses Gleitschirmflugs</p></div><a class="btn alt gsego" id="gsego" href="#/tour/${id}/flug">Flug ansehen ›</a></section>`;
}

const gsIcon = d => `<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" focusable="false"><path d="${d}"/></svg>`;
const GS_PFAD = {
  plus: "M12 5v14M5 12h14",
  minus: "M5 12h14",
  hoeher: "M3 19l6.5-10 4 6 2.5-3.5L21 19zM18 3v5M15.5 5.5L18 3l2.5 2.5", // Gelände stärker überhöhen (Symbol wie in Flugbuch)
  flacher: "M3 19l6.5-10 4 6 2.5-3.5L21 19zM18 8V3M15.5 5.5L18 8l2.5-2.5",
};
const gsKnopf = (id, label, svg, cls = "") => `<button type="button" class="sbtn ${cls}" id="${id}" aria-label="${label}" title="${label}">${svg}</button>`;

let GS_STAGE = null, // laufende 3D-Ansicht (wird beim Verlassen der Seite beendet)
  GS_VOLL = null; // Vollbild-Baustein der laufenden Ansicht (js/73-ansicht-bausteine.js)
function gsAufraeumen() {
  if (GS_VOLL) {
    try {
      GS_VOLL.destroy();
    } catch (e) {
      /* egal */
    }
    GS_VOLL = null;
  }
  if (GS_STAGE) {
    try {
      GS_STAGE.destroy();
    } catch (e) {
      /* egal */
    }
    GS_STAGE = null;
  }
  window.GS_STAGE = null;
  document.documentElement.classList.remove("gsfs");
}
addEventListener("hashchange", () => {
  if (!document.getElementById("gsstage")) gsAufraeumen();
});

async function gsLade(id) {
  let r;
  try {
    r = await fetch(`/api/tours/${encodeURIComponent(id)}/flug-gpx`);
  } catch (x) {
    const n = new Error("Keine Verbindung zum Server. Bitte Verbindung prüfen und noch einmal versuchen.");
    n.offline = true;
    throw n;
  }
  if (r.status === 401 && ME.users_enabled) {
    showAuth("login", "Bitte anmelden.");
    throw new Error("Bitte anmelden");
  }
  if (r.status === 404) return {keine: true, quelle: ""};
  if (!r.ok) {
    let m = "";
    try {
      m = (await r.json()).detail || "";
    } catch (e) {
      /* egal */
    }
    throw new Error(m || "Die Flugdaten konnten nicht geladen werden.");
  }
  return {text: await r.text(), quelle: r.headers.get("X-Flug-Quelle") || ""};
}

function gsWebgl() {
  try {
    const c = document.createElement("canvas"),
      g = c.getContext("webgl") || c.getContext("experimental-webgl");
    if (!g) return false;
    const e = g.getExtension("WEBGL_lose_context");
    if (e) e.loseContext();
    return true;
  } catch (e) {
    return false;
  }
}

/* 3.137.0: Geländehöhe an einzelnen Punkten aus den Höhenkacheln des eigenen Servers (Terrarium, Zoom 12) */
async function gsGelaende(punkte) {
  const Z = 12,
    n = 2 ** Z,
    kacheln = new Map();
  const lage = f => {
    const x = ((f.lon + 180) / 360) * n,
      r = (f.lat * Math.PI) / 180,
      y = ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n;
    return [Math.floor(x), Math.floor(y), Math.min(255, Math.floor((x % 1) * 256)), Math.min(255, Math.floor((y % 1) * 256))];
  };
  const lade = (x, y) => {
    const k = x + "/" + y;
    if (!kacheln.has(k))
      kacheln.set(
        k,
        new Promise(ok => {
          const img = new Image(),
            aus = setTimeout(() => ok(null), 8000);
          img.onload = () => {
            clearTimeout(aus);
            try {
              const c = document.createElement("canvas");
              c.width = c.height = 256;
              const g = c.getContext("2d", {willReadFrequently: true});
              g.drawImage(img, 0, 0, 256, 256);
              ok(g);
            } catch (e) {
              ok(null);
            }
          };
          img.onerror = () => {
            clearTimeout(aus);
            ok(null);
          };
          img.src = `/tiles/dem/${Z}/${x}/${y}`;
        })
      );
    return kacheln.get(k);
  };
  return Promise.all(
    punkte.map(async f => {
      const [x, y, px, py] = lage(f),
        g = await lade(x, y);
      if (!g) return NaN;
      const d = g.getImageData(px, py, 1, 1).data;
      return d[0] * 256 + d[1] + d[2] / 256 - 32768;
    })
  );
}
/* Höhen an Start und Landung auf das Gelände abgleichen; ohne Gelände oder Bodenkontakt bleibt alles wie aufgezeichnet */
async function gsAbgleich(fixes) {
  try {
    const s = GsRechnung.analyze(fixes).summary,
      [g0, g1] = await gsGelaende([fixes[s.takeoffIdx], fixes[s.landingIdx]]),
      off = GsRechnung.altOffset(fixes, s, i => (i === s.takeoffIdx ? g0 : g1));
    if (!off) return {fixes, meter: 0};
    const meter = Math.round((off(s.takeoffIdx) + off(s.landingIdx)) / 2);
    if (Math.abs(meter) < 3) return {fixes, meter: 0};
    return {fixes: fixes.map((f, i) => Object.assign({}, f, {alt: f.alt - off(i)})), meter};
  } catch (e) {
    return {fixes, meter: 0};
  }
}

VIEWS.tourflug = async id => {
  gsAufraeumen();
  const t = BY[id];
  if (!t) throw notFound("Tour", "#/tours", "Alle Touren");
  const tok = window._rt,
    zurueck = `#/tour/${encodeURIComponent(String(t.id))}`;
  $("#main").innerHTML =
    `<div class="row"><a class="back" id="gsback" href="${zurueck}">‹ Zurück zur Tour</a></div>
   <div class="tlsubhead"><span class="tlsubeb">Flug</span><h1 class="tlsubt">${esc(t.name)}</h1>
   <p class="tlsubfig"><span class="tag" style="background:${sCol(t.sport)}">${sName(t.sport)}</span> <span>${fmtDatum(t.date)}</span></p></div>
   <p class="mut tlload" id="gsload" role="status">Flug wird geladen …</p><div id="gsbody" class="gsbody" hidden></div>`;
  const stopp = (titel, text, extra = "") => {
    $("#gsload").hidden = true;
    $("#gsbody").hidden = false;
    $("#gsbody").innerHTML = `<div class="empty gskeine" id="gskeine" role="status"><h2>${titel}</h2><p class="mut">${text}</p>${extra}<p><a class="btn alt" href="${zurueck}">‹ Zurück zur Tour</a></p></div>`;
  };
  if (!gsIstFlug(t)) return stopp("Kein Gleitschirmflug", "Die Flug-Ansicht gibt es nur für Touren mit der Sportart Gleitschirm. Auf der Tour änderst du die Sportart mit „Sportart ändern …“.");
  const geladen = await gsLade(t.id);
  if (tok !== window._rt) return;
  let p = null,
    pr;
  if (geladen.keine) pr = {ok: false, grund: "keine"};
  else {
    p = GsRechnung.parseGpx(geladen.text);
    pr = GsRechnung.pruefe(p);
  }
  if (!pr.ok) return stopp("Keine Flugdaten", GS_KEINE[pr.grund] || GS_KEINE.keine);
  const roh = GsRechnung.despike(p.fixes),
    abgleich = gsWebgl() ? await gsAbgleich(roh) : {fixes: roh, meter: 0};
  if (tok !== window._rt) return;
  const fixes = abgleich.fixes,
    a = GsRechnung.analyze(fixes),
    s = a.summary,
    takt = GsRechnung.takt(fixes),
    wind = GsRechnung.wind(fixes, a.thermals);
  let wertung = [];
  try {
    wertung = GsRechnung.score(fixes, s.takeoffIdx, s.landingIdx);
  } catch (e) {
    wertung = [];
  }
  if (tok !== window._rt) return;
  gsBauen(t, fixes, a, s, takt, wind, wertung, geladen.quelle);
  if (abgleich.meter) {
    const h = document.createElement("p");
    h.className = "mut gsabgl";
    h.id = "gsabgl";
    h.textContent = `Die aufgezeichnete Höhe wurde an Start- und Landeplatz auf das Gelände abgeglichen (${abgleich.meter > 0 ? "−" : "+"}${fmtZahl(Math.abs(abgleich.meter), 0)} m). Die gespeicherte Strecke bleibt unverändert.`;
    $("#gsbody").appendChild(h);
  }
};

function gsBauen(t, fixes, a, s, takt, wind, wertung, quelle) {
  const sec = (id, icon, title, badge, body, def = true) => tlSecHtml({id: "gs" + id, key: "gs_" + id, icon, title, badge, body, def});
  const th = a.thermals,
    t0 = fixes[s.takeoffIdx].t,
    t1 = fixes[s.landingIdx].t,
    best = (th.length < 4 ? [] : th).map((x, i) => [x.avgClimb, i]).sort((x, y) => y[0] - x[0]).slice(0, Math.min(3, th.length)).map(x => x[1]);
  const fig = (v, u, l) => `<div class="fig"><div class="v">${v}${u ? `<span class="u">${u}</span>` : ""}</div><div class="l">${l}</div></div>`,
    dur = fmtDauerTeile(s.durationS);
  const figs = `<div class="figs gsfigs" id="gsfigs">${fig(dur.v, dur.u, "Flugdauer")}${fig(fmtZahl(s.maxAlt, 0), "m", "Höchster Punkt")}${fig(fmtZahl(s.totalClimb, 0), "m", "Aufstieg")}${fig(
    fmtKm(s.trackLengthM / 1000, {einheit: false}),
    "km",
    "Strecke"
  )}${fig(gsVor(s.maxClimb), "m/s", "Max. Steigen")}${fig(String(s.thermalCount), "", "Thermiken")}</div>`;

  /* --- 3D-Flug --- */
  const bar3d = `<div class="gsbar" id="gsbar"><button type="button" class="sbtn sb-ui" id="gsplay" aria-label="Abspielen" title="Abspielen">${sbIcon("play")}</button>
    <input type="range" class="gsseek" id="gsseek" min="0" max="1000" value="0" step="1" aria-label="Zeitregler"><span class="gstime" id="gstime" aria-hidden="true">0:00 / ${gsMS((t1 - t0) / 1000)}</span></div>
    <div class="gstempo" id="gstempo"><div class="gstk"><label for="gsspd">Tempo</label><output class="gsspdv" id="gsspdv" for="gsspd">60×</output></div>
    <input type="range" class="gsseek gsspd" id="gsspd" min="0" max="${GsRechnung.TEMPO.schritte}" step="1" value="66">
    <div class="gsstufen" id="gsstufen" role="group" aria-label="Schnellwahl">${GsRechnung.TEMPO.stufen.map(f => `<button type="button" class="gstb" id="gsspd-${f}" data-f="${f}" aria-pressed="false">${f}×</button>`).join("")}</div></div>
    <div class="gsopt">
    <label class="gsol" id="gscamw" hidden><span>Kamera</span><select id="gscam"><option value="orbit">Umkreisen</option><option value="chase">Verfolger</option><option value="pilot">Pilotensicht</option><option value="cine">Kino</option></select></label>
    <label class="gsol" id="gsstylew" hidden><span>Karte</span><select id="gsstyle"><option value="map">Karte</option><option value="sat">Satellit</option></select></label></div>`;
  const stage = `<div class="gs3d" id="gs3d"><div class="gsstage" id="gsstage" tabindex="0" role="group" aria-label="3D-Flug" data-ansicht="laedt">
    <canvas class="gsgl" id="gsgl" hidden></canvas><canvas class="gsov" id="gsov"></canvas>
    <div class="gshud" id="gshud"><span><i>Zeit</i> <b id="gshz">0:00</b></span><span><i>Höhe</i> <b id="gsha">–</b></span><span><i>Steigen</i> <b id="gshv">–</b></span><span id="gshgw" hidden><i>über Grund</i> <b id="gshg">–</b></span></div>
    <div class="gstools" id="gstools">${gsKnopf("gszoomin", "Vergrößern", gsIcon(GS_PFAD.plus))}${gsKnopf("gszoomout", "Verkleinern", gsIcon(GS_PFAD.minus))}${gsKnopf("gsreset", "Ansicht zurücksetzen", sbIcon("reload"))}${gsKnopf("gsexup", "Gelände stärker überhöhen", gsIcon(GS_PFAD.hoeher))}${gsKnopf(
      "gsexdn",
      "Gelände weniger überhöhen",
      gsIcon(GS_PFAD.flacher)
    )}${gsKnopf(
      "gsfs",
      "Vollbild",
      sbIcon("fs")
    )}</div>
    <div class="gsmsg" id="gsmsg" role="status" hidden></div><div class="gsattr" id="gsattr"></div></div><div class="gsctl" id="gsctl">${bar3d}</div></div>
    <p class="mut gshint" id="gshint"><span>${GS_HINT}</span> <span>${GS_HINT_HOEHE}</span></p>`;

  /* --- Höhenprofil --- */
  const prof = `<div class="gsprof" id="gsprof" role="img" aria-label="Höhenprofil des Flugs"><svg id="gsps" viewBox="0 0 1000 150" preserveAspectRatio="none" focusable="false"></svg>
    <span class="gsax gsax-hi" id="gsaxhi"></span><span class="gsax gsax-lo" id="gsaxlo"></span><span class="gsax gsax-t0" id="gsaxt0"></span><span class="gsax gsax-t1" id="gsaxt1"></span></div>
    <div class="gsleg"><span><i class="gsd gsl1"></i>Steigen ab +0,5 m/s</span><span><i class="gsd gsl0"></i>Gleiten</span><span><i class="gsd gsl2"></i>Sinken ab −2 m/s</span><span><i class="gsd gsdth"></i>Thermik</span></div>`;

  /* --- Flugdaten --- */
  const row = (l, v, k = "") => `<div class="gsr"><dt>${l}</dt><dd>${v}${k ? `<small>${k}</small>` : ""}</dd></div>`,
    ort = (la, lo) => gsKoord(la, lo),
    fixesAnz = fmtZahl(fixes.length, 0);
  const daten =
    `<dl class="gsdl" id="gsdaten">` +
    row("Start", `${gsUhr(s.takeoffTimeMs)} · ${fmtHm(s.takeoffAlt)}`, ort(s.takeoffLat, s.takeoffLon)) +
    row("Landung", `${gsUhr(s.landingTimeMs)} · ${fmtHm(s.landingAlt)}`, ort(s.landingLat, s.landingLon)) +
    row("Flugdauer", fmtDauer(s.durationS)) +
    row("Höchster Punkt", fmtHm(s.maxAlt), `${fmtAuf(s.maxAlt - s.takeoffAlt)} <span>über dem Start</span>`) +
    row("Aufstieg", fmtHm(s.totalClimb)) +
    row("Strecke", fmtKm(s.trackLengthM / 1000)) +
    row("Luftlinie", fmtKm(s.straightDistM / 1000), "<span>Start bis Landung</span>") +
    row("Größte Entfernung vom Start", fmtKm(s.maxDistFromTakeoffM / 1000)) +
    row("Max. Steigen", `${gsVor(s.maxClimb)} m/s`) +
    row("Max. Sinken", `${gsVor(s.maxSink)} m/s`) +
    (s.thermalCount ? row("Steigen in Thermiken", `${gsVor(s.avgThermalClimb)} m/s`, "<span>Durchschnitt</span>") : "") +
    (s.glideRatio != null ? row("Gleitzahl", fmtZahl(s.glideRatio, 1), "<span>Durchschnitt aller Gleitphasen</span>") : "") +
    row("Geschwindigkeit", fmtTempo(s.avgSpeedKmh, {d: 0}), `<span>Durchschnitt</span> · ${fmtTempo(s.maxSpeedKmh, {d: 0})} <span>Höchstwert</span>`) +
    row("Kreisen", fmtPct(s.circlingShare * 100)) +
    row("Gleiten", fmtPct(s.glideShare * 100)) +
    row("Hangflug", fmtPct((s.soaringS / Math.max(1, s.durationS)) * 100)) +
    row("Aufzeichnung", `${fixesAnz} <span>Messpunkte</span>`, `<span>Abstand</span> ${fmtZahl(takt, takt < 10 ? 1 : 0)} s · <span>${quelle === "original" ? "Originaldatei" : "gespeicherte Strecke"}</span>`) +
    `</dl>`;
  const hinweise =
    (s.detectedTakeoff ? "" : '<p class="mut gsnote" id="gsnote-start">Start und Landung wurden nicht sicher erkannt. Die ganze Aufzeichnung gilt als Flug.</p>') +
    (takt > 5 ? '<p class="mut gsnote" id="gsnote-grob">Die Strecke ist grob aufgezeichnet. Thermiken und Gleitzahl können deshalb abweichen.</p>' : "") +
    '<p class="mut gsnote">Alle Werte sind aus den GPS-Daten berechnet (Schätzung).</p>';

  /* --- Thermiken --- */
  const vomStart = x => {
      const d = GsRechnung.distanceM(s.takeoffLat, s.takeoffLon, x.lat, x.lon),
        b = GsRechnung.bearing(s.takeoffLat, s.takeoffLon, x.lat, x.lon);
      return d < 50 ? "<span>am Start</span>" : `${fmtKm(d / 1000)} ${gsHimmel(b)} <span>vom Start</span>`;
    },
    richt = {LEFT: "links", RIGHT: "rechts", MIXED: "gemischt"};
  const them = th.length
    ? `<ol class="gsthl" id="gsthl">${th
        .map(
          (x, i) =>
            `<li><button type="button" class="gsth" data-i="${i}" data-t="${fixes[x.startIdx].t}" aria-label="Thermik ${i + 1}: zum Zeitpunkt springen"><span class="gsthn">${i + 1}</span>
      <span class="gsthm"><b>${gsUhr(fixes[x.startIdx].t)}</b><span class="gsthv">${fmtAuf(x.gain)} · ${gsVor(x.avgClimb)} m/s</span>${best.includes(i) ? `<span class="gsbest">beste</span>` : ""}</span>
      <small class="gsths">${fmtDauer(x.durationS)} · ${fmtZahl(x.turns, 1)} <span>Kreise</span> · <span>${richt[x.direction]}</span> · ${vomStart(x)}</small></button></li>`
        )
        .join("")}</ol>`
    : '<p class="mut" id="gsthnone">In diesem Flug wurde keine Thermik erkannt.</p>';

  /* --- Streckenwertung und Wind (Schätzung) --- */
  const nm = {free: "Freie Strecke", flat: "Flaches Dreieck", fai: "FAI-Dreieck"};
  const wr =
    wertung.length && wertung[0].km >= 0.3
      ? `<table class="gswt" id="gswt"><thead><tr><th scope="col">Wertung</th><th scope="col">Strecke</th><th scope="col">Punkte</th></tr></thead><tbody>${wertung
          .map((w, i) => `<tr${i === 0 ? ' class="gsw0"' : ""}><th scope="row">${nm[w.kind]}</th><td>${fmtKm(w.km)}</td><td>${fmtZahl(w.points, 1)}</td></tr>`)
          .join("")}</tbody></table><p class="mut gsnote">Punkte nach den Faktoren von XContest (1,0 · 1,2 · 1,4 je km). Das ist eine Schätzung, keine offizielle Wertung.</p>`
      : "";
  const wd = wind
    ? `<div class="gswind" id="gswind"><span class="gswl">Wind</span> <b>${gsHimmel(wind.from)} ${fmtTempo(wind.kmh, {d: 0})}</b> <small><span>geschätzt aus dem Versatz der Thermikkreise</span> (<span>${fmtAnzahl(wind.n, "Thermik", "Thermiken")}</span>)</small></div>`
    : "";
  const wertBody = wr || wd ? wr + wd : '<p class="mut">Für diesen Flug gibt es keine Wertung und keine Windschätzung.</p>';

  $("#gsload").hidden = true;
  const body = $("#gsbody");
  body.hidden = false;
  body.innerHTML =
    figs +
    `<div class="gsgrp">` +
    sec("3d", "gs3d", "3D-Flug", "", stage) +
    sec("prof", "prof", "Höhenprofil", "", prof) +
    sec("daten", "gsflug", "Flugdaten", "", daten + hinweise) +
    sec("therm", "trend", "Thermiken", fmtAnzahl(th.length, "Thermik", "Thermiken"), them) +
    tlSecHtml({id: "gswert", key: "gs_wert", icon: "gswert", title: "Streckenwertung und Wind (Schätzung)", body: wertBody, def: false}) +
    `</div>`;

  gsProfil(fixes, a, s, th);
  gsStage(t, fixes, a, s);
}

/* Höhenprofil: SVG in Variofarben, Thermiken gelb hinterlegt, Zeitzeiger; Antippen und Ziehen springt zur Zeit */
function gsProfil(fixes, a, s, th) {
  const i0 = s.takeoffIdx,
    i1 = s.landingIdx,
    t0 = fixes[i0].t,
    dt = Math.max(1, fixes[i1].t - t0),
    cols = GsRechnung.profil(fixes, a.vario, i0, i1, 600);
  let mn = 1e9,
    mx = -1e9;
  for (const c of cols) {
    mn = Math.min(mn, c.lo);
    mx = Math.max(mx, c.hi);
  }
  const H = 150,
    pad = 10,
    rg = Math.max(10, mx - mn),
    X = tm => ((tm - t0) / dt) * 1000,
    Y = alt => H - pad - ((alt - mn) / rg) * (H - 2 * pad);
  const mid = c => (c.lo + c.hi) / 2,
    pts = cols.map(c => [X(fixes[c.i].t), Y(mid(c)), GsRechnung.varioKlasse(c.v)]);
  let svg = `<path class="gsfl" d="M${pts[0][0].toFixed(1)},${H} ${pts.map(p => `L${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")} L${pts[pts.length - 1][0].toFixed(1)},${H}Z"/>`;
  for (const x of th) svg += `<rect class="gsthr" x="${X(fixes[x.startIdx].t).toFixed(1)}" y="0" width="${Math.max(2, X(fixes[x.endIdx].t) - X(fixes[x.startIdx].t)).toFixed(1)}" height="${H}"/>`;
  // zusammenhängende Läufe gleicher Farbklasse in einem Pfad
  let k = 0;
  while (k < pts.length - 1) {
    const c = pts[k][2];
    let j = k;
    while (j + 1 < pts.length - 1 && pts[j + 1][2] === c) j++;
    svg += `<path class="gsl gsl${c}" d="M${pts.slice(k, j + 2).map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")}"/>`;
    k = j + 1;
  }
  svg += `<line class="gscur" id="gscur" x1="0" x2="0" y1="0" y2="${H}"/>`;
  $("#gsps").innerHTML = svg;
  $("#gsaxhi").textContent = fmtHm(mx);
  $("#gsaxlo").textContent = fmtHm(mn);
  $("#gsaxt0").textContent = gsUhr(t0);
  $("#gsaxt1").textContent = gsUhr(fixes[i1].t);
}

function gsStage(t, fixes, a, s) {
  const box = $("#gs3d"),
    st = $("#gsstage"),
    ov = $("#gsov"),
    msg = $("#gsmsg"),
    t0 = fixes[s.takeoffIdx].t,
    t1 = fixes[s.landingIdx].t,
    set = (id, v) => {
      const e = document.getElementById(id);
      if (e && e.textContent !== v) e.textContent = v;
    };
  let inst = null,
    haltT = t0,
    gl = $("#gsgl"),
    glBenutzt = false;
  /* Tempo: Faktor (Flugsekunden je Sekunde) bleibt in tempoF, unabhängig von Kamera, Pause und Neustart der Ansicht; gespeichert als Zahl (früher nur 15/60/240) */
  let tempoF = GsRechnung.tempoZahl(parseFloat(gsLs("tempo")), 60);
  const tempo = () => tempoF,
    tempoText = f => (f === 1 ? "Echtzeit" : `${fmtZahl(f, f < 10 && f % 1 ? 1 : 0)}×`);
  const tempoZeigen = mitRegler => {
    const r = $("#gsspd"),
      tx = tempoText(tempoF);
    if (mitRegler) r.value = String(GsRechnung.tempoStand(tempoF));
    set("gsspdv", tx);
    r.setAttribute("aria-valuetext", typeof window.TL === "function" ? window.TL(tx) : tx);
    const nah = GsRechnung.tempoStufe(tempoF);                                         // 3.106.0: immer die nächstliegende Stufe ist markiert
    document.querySelectorAll("#gsstufen .gstb").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.f === nah)));
    st.dataset.tempo = String(tempoF);
  };
  const tempoSetzen = (f, mitRegler) => {
    tempoF = f;
    gsLsSet("tempo", String(f));
    if (inst) inst.speed = f;
    tempoZeigen(mitRegler);
  };
  tempoZeigen(true);
  $("#gsstyle").value = gsLs("stil") === "sat" ? "sat" : "map";
  const KAMERAS = Kamera3D.MODI; // Umkreisen, Verfolger, Pilotensicht, Kino
  $("#gscam").value = KAMERAS.includes(gsLs("kamera")) ? gsLs("kamera") : "orbit";
  /* Hinweis unter der Ansicht: je nach Kamera und Ansicht */
  const hinweis = () => {
    const terrain = !!inst && inst.kind === "terrain",
      kam = $("#gscam").value;
    st.dataset.kamera = terrain ? kam : "";
    const teile = [terrain && kam === "pilot" ? GS_HINT_PILOT : terrain && kam === "cine" ? GS_HINT_KINO : GS_HINT, GS_HINT_HOEHE];
    if (inst && !terrain) teile.push(GS_HINT_EINFACH);
    $("#gshint").innerHTML = teile.map(x => `<span>${x}</span>`).join(" ");
  };
  /* Überhöhung (höher/tiefer) gibt es wie in Flugbuch nur beim Umkreisen */
  const exagKnoepfe = () => {
    const ok = !!inst && inst.kind === "terrain" && $("#gscam").value === "orbit";
    $("#gsexup").disabled = $("#gsexdn").disabled = !ok;
  };
  /* Anzeige bei jedem Bild: Lesefeld, Regler, Zeit, Zeiger im Profil */
  const frame = z => {
    haltT = z.t;
    set("gshz", gsMS((z.t - t0) / 1000));
    set("gsha", fmtHm(z.alt));
    set("gshv", gsVor(z.vario) + " m/s");
    $("#gshgw").hidden = z.agl == null;
    if (z.agl != null) set("gshg", fmtHm(Math.max(0, z.agl)));
    const f = (z.t - t0) / Math.max(1, t1 - t0),
      sk = $("#gsseek");
    sk.value = String(Math.round(f * 1000));
    set("gstime", `${gsMS((z.t - t0) / 1000)} / ${gsMS((t1 - t0) / 1000)}`);
    const c = $("#gscur");
    if (c) {
      const x = (f * 1000).toFixed(1);
      c.setAttribute("x1", x);
      c.setAttribute("x2", x);
    }
    st.dataset.t = String(Math.round(z.t));
    st.dataset.idx = String(z.idx);
  };
  const playIcon = on => {
    const b = $("#gsplay");
    b.innerHTML = sbIcon(on ? "pause" : "play");
    const l = on ? "Pause" : "Abspielen";
    b.setAttribute("aria-label", l);
    b.title = l;
    b.setAttribute("aria-pressed", String(on));
  };
  playIcon(false);
  const hooks = {onFrame: frame, onStop: () => playIcon(false), style: $("#gsstyle").value};
  const melde = (text, retry) => {
    msg.hidden = !text;
    msg.innerHTML = text ? `<span>${text}</span>${retry ? '<button type="button" class="btn alt sm" id="gsretry">Noch einmal versuchen</button>' : ""}` : "";
    if (retry && $("#gsretry")) $("#gsretry").onclick = () => starteGelaende();
  };
  const attr = () => {
    $("#gsattr").textContent = inst && inst.kind === "terrain" ? inst.attribution() : "";
  };
  const uebernehmen = neu => {
    if (inst) {
      haltT = inst.getT();
      try {
        inst.destroy();
      } catch (e) {
        /* egal */
      }
    }
    inst = neu;
    GS_STAGE = inst;
    window.GS_STAGE = inst;
    inst.speed = tempo();
    inst.setT(haltT);
    playIcon(false);
    $("#gscamw").hidden = $("#gsstylew").hidden = $("#gsexup").hidden = $("#gsexdn").hidden = inst.kind !== "terrain";
    exagKnoepfe();
    st.dataset.ansicht = inst.kind === "terrain" ? "gelaende" : "einfach";
    attr();
    hinweis();
  };
  const einfach = (grund, retry) => {
    gl.hidden = true;
    const v = new GsView3D(ov, fixes, a.vario, s, hooks);
    uebernehmen(v);
    melde(grund, retry);
    v.now();
  };
  function starteGelaende() {
    if (!gsWebgl()) return einfach("Dieser Browser kann kein WebGL. Das 3D-Gelände ist nicht möglich, es gilt die einfache Ansicht.", false);
    melde("Gelände wird geladen …", false);
    if (!inst) st.dataset.ansicht = "laedt";
    if (glBenutzt) {
      // ein beendeter WebGL-Kontext lässt sich auf derselben Leinwand nicht neu anlegen: frische Leinwand
      const n = document.createElement("canvas");
      n.id = "gsgl";
      n.className = gl.className;
      gl.replaceWith(n);
      gl = n;
    }
    glBenutzt = true;
    gl.hidden = false;
    let fertig = false;
    const g = new GsTerrain3D(gl, ov, fixes, a.vario, s, {
      ...hooks,
      onReady: texOk => {
        fertig = true;
        uebernehmen(g);
        melde(texOk ? "" : "Das Kartenbild ist nicht erreichbar. Das Gelände wird ohne Karte gezeigt.", false);
        g.setMode($("#gscam").value);
        g.now();
      },
      onFail: e => {
        if (fertig) return;
        console.warn("Gelände:", e && e.message);
        g.destroy();
        einfach("Die Höhendaten sind nicht erreichbar. Es gilt die einfache Ansicht ohne Gelände.", true);
      },
      onStyleFail: () => {
        melde("Das Satellitenbild ist nicht erreichbar.", false);
        $("#gsstyle").value = g.getStyle();
      },
    });
    GS_STAGE = g;
  }
  starteGelaende();

  /* Bedienung */
  const sk = $("#gsseek");
  const seek = ms => inst && inst.setT(ms);
  sk.oninput = () => seek(t0 + (+sk.value / 1000) * (t1 - t0));
  $("#gsplay").onclick = () => {
    if (!inst) return;
    inst.speed = tempo();
    const on = !inst.isPlaying();
    inst.play(on);
    playIcon(on);
  };
  $("#gsspd").oninput = () => tempoSetzen(GsRechnung.tempoVon(+$("#gsspd").value), false);
  $("#gsstufen").addEventListener("click", e => {
    const b = e.target.closest(".gstb");
    if (b) tempoSetzen(+b.dataset.f, true);
  });
  $("#gscam").onchange = () => {
    gsLsSet("kamera", $("#gscam").value);
    if (inst) inst.setMode($("#gscam").value);
    hinweis();
    exagKnoepfe();
  };
  $("#gsexup").onclick = () => inst && inst.exaggerate && inst.exaggerate(1.3);
  $("#gsexdn").onclick = () => inst && inst.exaggerate && inst.exaggerate(1 / 1.3);
  $("#gsstyle").onchange = () => {
    gsLsSet("stil", $("#gsstyle").value);
    if (inst && inst.kind === "terrain") {
      inst.setStyle($("#gsstyle").value).then(attr);
    }
  };
  $("#gszoomin").onclick = () => inst && inst.zoomBy(1.3);
  $("#gszoomout").onclick = () => inst && inst.zoomBy(1 / 1.3);
  $("#gsreset").onclick = () => inst && inst.resetView();
  /* Vollbild (Baustein AnsichtVollbild): Fullscreen-API, sonst fixierte Ebene; die Bedienung liegt im Vollbild über dem Bild und blendet sich aus */
  const fsb = $("#gsfs");
  const voll = AnsichtVollbild({
    box,
    stage: st,
    ctl: [$("#gsctl"), $("#gstools")],
    cls: "gsfull",
    htmlCls: "gsfs",
    tapNurZeigen: () => !!inst && inst.getMode && inst.getMode() === "cine", // im Kino wechselt der Tipp die Einstellung; die Bedienung erscheint nur
    onResize: () => inst && !inst.isDead() && inst.resize(),
    onChange: on => {
      fsb.innerHTML = sbIcon(on ? "fsx" : "fs");
      const l = on ? "Vollbild beenden" : "Vollbild";
      fsb.setAttribute("aria-label", l);
      fsb.title = l;
      fsb.setAttribute("aria-pressed", String(on));
      st.dataset.voll = on ? "1" : "";
      if (on) {
        st.focus({preventScroll: true});
        melde(GS_HINT_VOLL, false);
        setTimeout(() => {
          if (msg.textContent === GS_HINT_VOLL || msg.textContent === (typeof window.TL === "function" ? window.TL(GS_HINT_VOLL) : GS_HINT_VOLL)) melde("", false);
        }, 3500);
      }
    },
  });
  GS_VOLL = voll;
  fsb.onclick = () => voll.toggle();
  st.addEventListener("keydown", e => {
    if (!inst) return;
    const k = e.key;
    const m = {ArrowLeft: [-0.12, 0], ArrowRight: [0.12, 0], ArrowUp: [0, -0.06], ArrowDown: [0, 0.06]}[k];
    if (m) return (e.preventDefault(), inst.turn(m[0], m[1]));
    if (k === "+" || k === "=") return (e.preventDefault(), inst.zoomBy(1.2));
    if (k === "-" || k === "_") return (e.preventDefault(), inst.zoomBy(1 / 1.2));
    if (k === "Home") return (e.preventDefault(), inst.resetView());
    if (k === " ") return (e.preventDefault(), $("#gsplay").click());
  });
  if (window.ResizeObserver) {
    let fr = 0;
    new ResizeObserver(() => {
      cancelAnimationFrame(fr);
      fr = requestAnimationFrame(() => inst && !inst.isDead() && st.isConnected && inst.resize());
    }).observe(st);
  }

  /* Profil: Antippen/Ziehen setzt die Zeit; die Zeilen der Thermik-Liste springen zum Beginn der Thermik */
  const prof = $("#gsprof");
  let drag = false;
  const aufProfil = e => {
    const r = prof.getBoundingClientRect();
    seek(t0 + Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width))) * (t1 - t0));
  };
  prof.addEventListener("pointerdown", e => {
    drag = true;
    try {
      prof.setPointerCapture(e.pointerId);
    } catch (x) {
      /* egal */
    }
    aufProfil(e);
  });
  prof.addEventListener("pointermove", e => drag && aufProfil(e));
  prof.addEventListener("pointerup", () => (drag = false));
  prof.addEventListener("pointercancel", () => (drag = false));
  const springe = b => {
    seek(+b.dataset.t || t0);
    const r = st.getBoundingClientRect();
    if (r.top < 0 || r.bottom > innerHeight) st.scrollIntoView({block: "nearest"});
  };
  $("#gsbody").addEventListener("click", e => {
    const b = e.target.closest(".gsth");
    if (b) springe(b);
  });
}
