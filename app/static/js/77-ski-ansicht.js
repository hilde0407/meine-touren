/* =====================  3.108.0 Ski Alpin: Sonderansicht „Ski“ (#/tour/<id>/ski)  =====================
   Gilt für Touren mit Sportart Ski alpin (skialpin; auch in einer Liste mit weiteren Sportarten) und nur mit Zeit und Höhe in der Strecke. Aufbau wie die Flug-Ansicht der Gleitschirmflüge (js/72-gleitschirm-ansicht.js):
   Die Tourseite (#/tour/<id>) bekommt bei solchen Touren nur die Einstiegskarte „Ski“ (skiEintragHtml, aufgerufen in 03-tour.js); die Unterseite lädt die Strecke in voller Auflösung (GET /api/tours/<id>/ski-gpx,
   app/flug.py) und rechnet im Browser (js/75-ski-rechnung.js): Kennzahlen · Karte mit farbigen Abfahrten (Farbe nach Gefälle, Geschwindigkeit oder Abfahrt, Lifte grau gestrichelt) · Liste der Abfahrten (Antippen
   springt auf Karte und in die 3D-Ansicht) · 3D-Abfahrten (die 3D-Ansicht und das Vollbild der Flug-Seite mit der Figur Skifahrer, js/76-ski-figur.js) · Höhenprofil · Tagesbilanz · Lifte. Die Bühne (3D, Tempo, Kamera,
   Vollbild) ist die der Flug-Seite (gsStage), hier mit Hooks für Spur, Figur, Kamera und Gelände parametrisiert. Leitfaden Regel 41. Alles Ausgewertete ist eine Schätzung aus den GPS-Daten. */
const SKI_SPORT = "skialpin";
/* Ist die Tour ein Skitag? Steht eine Liste in der Sportart („hike,skialpin“), zählt der Skitag, sobald skialpin dabei ist. */
const skiIstSki = t =>
  !!t &&
  String(t.sport || "")
    .split(/[,;|+]/)
    .some(s => sNorm(s.trim()) === SKI_SPORT);
Object.assign(TL_ICON, {
  skiab: '<path d="M3 5l3.5 2.5M6.5 7.5L21 19M6.5 7.5L9 13l5 2"/><circle cx="15" cy="4.5" r="1.8"/>',
  skilift: '<path d="M3 20L21 5M8 15.5v4M14 10.5v4M3 5h18"/>',
});
const SKI_KEINE = {
  "keine-zeit": "Die Strecke dieser Tour hat keine Zeitangaben. Ohne Zeit lässt sich der Skitag nicht auswerten.",
  "keine-hoehe": "Die Strecke dieser Tour hat keine Höhenangaben. Ohne Höhe lässt sich der Skitag nicht auswerten.",
  "zu-wenig": "Die Strecke dieser Tour hat zu wenige Punkte für eine Ski-Auswertung.",
  "kein-ski": "Die Aufzeichnung zeigt keinen Skitag: Sie ist zu kurz oder die Höhe ändert sich kaum.",
  "keine-abfahrt": "In der Aufzeichnung wurde keine Abfahrt erkannt.",
  keine: "Für diese Tour liegt keine Strecke vor.",
};
const SKI_HINT_PILOT = "Skifahrer-Sicht: Der Blick geht in Fahrtrichtung. Ziehen schaut sich um, zwei Finger oder das Mausrad zoomen, „Ansicht zurücksetzen“ richtet den Blick wieder nach vorn.",
  SKI_HINT_BODEN = "Die Spur liegt für die Darstellung auf dem Schnee, Lifte hängen am Seil; die Höhenwerte stammen aus der Datei.";
const SKI_STUFEN = [
  {k: "gruen", n: "grün", bis: "bis 15 %"},
  {k: "blau", n: "blau", bis: "15 bis 25 %"},
  {k: "rot", n: "rot", bis: "25 bis 40 %"},
  {k: "schwarz", n: "schwarz", bis: "ab 40 %"},
];
const SKI_TEMPO = ["unter 20 km/h", "20 bis 40 km/h", "40 bis 60 km/h", "ab 60 km/h"];
const SKI_LIFT = {seilbahn: "Seilbahn", gondel: "Gondel oder Sessellift", schlepp: "Schlepplift oder Sessellift"};

/* Einstiegskarte auf der Tourseite (nur bei Skitagen): kein Laden der Daten, nur der Weg zur Unterseite; daneben der Knopf „3D-Strecke“ (allgemeine Ansicht #/flight/<id>) wie bei den Gleitschirmflügen */
function skiEintragHtml(t) {
  if (!skiIstSki(t)) return "";
  const id = encodeURIComponent(String(t.id));
  return `<section class="gsein skiein" id="skiein" aria-labelledby="skieh"><span class="gseic">${symHtml("sp:skialpin", 26)}</span><div class="gseb"><h2 class="gseh" id="skieh">Ski</h2>
    <p class="gset">Abfahrten, Lifte, Geschwindigkeit, Gefälle und 3D-Abfahrten dieses Skitags</p></div><a class="btn alt gsego" id="skigo" href="#/tour/${id}/ski">Abfahrten ansehen ›</a><a class="btn ghost sm gs3dl" id="ski3dl" href="#/flight/${id}" title="Die Strecke im 3D-Gelände ansehen">3D-Strecke</a></section>`;
}

let SKI = null; // Zustand der geöffneten Ski-Seite: {a, spur, modus, sel, ...}
async function skiLade(id) {
  let r;
  try {
    r = await fetch(`/api/tours/${encodeURIComponent(id)}/ski-gpx`);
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
    throw new Error(m || "Die Skidaten konnten nicht geladen werden.");
  }
  return {text: await r.text(), quelle: r.headers.get("X-Ski-Quelle") || ""};
}

VIEWS.tourski = async id => {
  gsAufraeumen();
  SKI = null;
  const t = BY[id];
  if (!t) throw notFound("Tour", "#/tours", "Alle Touren");
  const tok = window._rt,
    zurueck = `#/tour/${encodeURIComponent(String(t.id))}`;
  $("#main").innerHTML =
    `<div class="row"><a class="back" id="gsback" href="${zurueck}">‹ Zurück zur Tour</a></div>
   <div class="tlsubhead"><span class="tlsubeb">Ski</span><h1 class="tlsubt">${esc(t.name)}</h1>
   <p class="tlsubfig"><span class="tag" style="background:${sCol(t.sport)}">${sName(t.sport)}</span> <span>${fmtDatum(t.date)}</span></p></div>
   <p class="mut tlload" id="gsload" role="status">Skitag wird geladen …</p><div id="gsbody" class="gsbody" hidden></div>`;
  const stopp = (titel, text, extra = "") => {
    $("#gsload").hidden = true;
    $("#gsbody").hidden = false;
    $("#gsbody").innerHTML = `<div class="empty gskeine" id="gskeine" role="status"><h2>${titel}</h2><p class="mut">${text}</p>${extra}<p><a class="btn alt" href="${zurueck}">‹ Zurück zur Tour</a></p></div>`;
  };
  if (!skiIstSki(t)) return stopp("Kein Skitag", "Die Ski-Ansicht gibt es nur für Touren mit der Sportart Ski alpin. Auf der Tour änderst du die Sportart mit „Sportart ändern …“.");
  const geladen = await skiLade(t.id);
  if (tok !== window._rt) return;
  let p = null,
    pr;
  if (geladen.keine) pr = {ok: false, grund: "keine"};
  else {
    p = SkiRechnung.parseGpx(geladen.text);
    pr = SkiRechnung.pruefe(p);
  }
  if (!pr.ok) return stopp("Keine Skidaten", SKI_KEINE[pr.grund] || SKI_KEINE.keine);
  const a = SkiRechnung.analyze(p.fixes);
  if (!a.abfahrten.length) return stopp("Keine Skidaten", SKI_KEINE["keine-abfahrt"]);
  if (tok !== window._rt) return;
  skiBauen(t, a, geladen.quelle);
};

/* ---------- Bausteine der Seite ---------- */
const skiSym = (stufe, farbe) => `<i class="skisym sk${stufe}" style="background:${farbe}" aria-hidden="true"></i>`;
const skiStufeHtml = s => `<span class="skistufe">${skiSym(s, SkiRechnung.FARBEN_GEF[s])}<span>${SKI_STUFEN[s].n}</span></span>`;
const skiGrad = g => `${fmtZahl(g, 0)}°`;

/* Legende zur Einfärbung: Form (Kreis, Quadrat, Dreieck, Raute) und Name neben der Farbe, dazu Breite der Linie */
function skiLegendeHtml(modus) {
  const R = SkiRechnung;
  let li = "";
  if (modus === "gefaelle")
    li = SKI_STUFEN.map((s, i) => `<li>${skiSym(i, R.FARBEN_GEF[i])}<span class="skilt"><b>${s.n}</b> <small>${s.bis}</small></span></li>`).join("");
  else if (modus === "tempo")
    li = SKI_TEMPO.map((s, i) => `<li><i class="skisw" style="background:${R.FARBEN_TEMPO[i]};height:${3 + i * 1.5}px" aria-hidden="true"></i><span class="skilt"><small>${s}</small></span></li>`).join("");
  else li = `<li><span class="skipal" aria-hidden="true">${R.FARBEN_AB.map(c => `<i style="background:${c}"></i>`).join("")}</span><span class="skilt"><small>Farbe je Abfahrt, die Nummer steht an der Karte</small></span></li>`;
  li += `<li><i class="skisw skiswl" aria-hidden="true"></i><span class="skilt"><b>Lift</b> <small>gestrichelt</small></span></li>`;
  return li;
}
const skiLookHtml = () => `<label class="gsol skilook"><span>Darstellung</span><select id="skilook"><option value="schnee">Schnee</option><option value="karte">Karte</option></select></label>`;
const skiFarbeHtml = id => `<label class="gsol skifarbe"><span>Farbe</span><select id="${id}" class="skimod"><option value="gefaelle">Gefälle</option><option value="tempo">Geschwindigkeit</option><option value="abfahrt">Abfahrt</option></select></label>`;

function skiBauen(t, A, quelle) {
  const R = SkiRechnung,
    S = A.summary,
    fixes = A.fixes,
    sec = (id, icon, title, badge, body, def = true) => tlSecHtml({id: "ski" + id, key: "ski_" + id, icon, title, badge, body, def});
  const t0 = fixes[A.startIdx].t,
    t1 = fixes[A.endeIdx].t,
    dauerS = (t1 - t0) / 1000;
  const fig = (v, u, l) => `<div class="fig"><div class="v">${v}${u ? `<span class="u">${u}</span>` : ""}</div><div class="l">${l}</div></div>`;
  const figs = `<div class="figs gsfigs skifigs" id="skifigs">${fig(fmtZahl(S.abfahrtAnzahl, 0), "", "Abfahrten")}${fig(fmtZahl(S.abstiegM, 0), "m", "Abstieg")}${fig(fmtKm(S.pistenM / 1000, {einheit: false}), "km", "Strecke Abfahrten")}${fig(
    fmtZahl(S.vMaxKmh, 0),
    "km/h",
    "Höchste Geschwindigkeit"
  )}${fig(fmtZahl(S.gefMaxPct, 0), "%", "Steilstes Gefälle")}${fig(fmtZahl(S.liftAnzahl, 0), "", "Lifte")}</div>`;
  const row = (l, v, k = "") => `<div class="gsr"><dt>${l}</dt><dd>${v}${k ? `<small>${k}</small>` : ""}</dd></div>`;

  /* --- Karte --- */
  const karte = `<div class="skiktl">${skiFarbeHtml("skimod")}<button type="button" class="btn alt sm" id="skiall" hidden>Ganzen Tag zeigen</button></div>
    <ul class="skileg" id="skileg" aria-label="Legende"></ul>
    <div class="skimap" id="skimap" role="group" aria-label="Karte der Abfahrten"></div>
    <p class="mut gshint" id="skimaphint">Eine Abfahrt in der Liste oder auf der Karte antippen hebt sie hervor.</p>`;

  /* --- Abfahrten --- */
  const liste = `<ol class="gsthl skiabl" id="skiabl">${A.abfahrten
    .map((s, i) => {
      const bild = `${fmtKm(s.streckeM / 1000)} · ${fmtAb(s.verlustM)}`;
      return `<li><button type="button" class="gsth skiab" id="skiab-${s.nr}" data-i="${i}" data-t="${s.t0}" aria-pressed="false" aria-label="Abfahrt ${s.nr}: zum Zeitpunkt springen"><span class="gsthn">${s.nr}</span>
      <span class="gsthm"><b>${gsUhr(s.t0)}</b><span class="gsthv">${bild}</span>${skiStufeHtml(s.stufe)}${A.summary.schnellste === s ? '<span class="gsbest">schnellste</span>' : ""}${
        A.summary.steilste === s ? '<span class="gsbest">steilste</span>' : ""
      }${A.summary.laengste === s ? '<span class="gsbest">längste</span>' : ""}</span>
      <small class="gsths"><span>Geschwindigkeit Ø ${fmtTempo(s.vAvgKmh, {d: 0})}</span> · <span>max. ${fmtTempo(s.vMaxKmh, {d: 0})}</span> · <span>Gefälle Ø ${fmtPct(s.gefMittelPct)} (${skiGrad(s.gefMittelGrad)})</span> · <span>max. ${fmtPct(s.gefMaxPct)} (${skiGrad(
        s.gefMaxGrad
      )})</span>${s.luecke ? ' · <span class="skiluecke">enthält eine Lücke</span>' : ""}</small></button></li>`;
    })
    .join("")}</ol>`;

  /* --- 3D-Abfahrten --- */
  const hud = `<span><i>Zeit</i> <b id="gshz">0:00</b></span><span><i>Abschnitt</i> <b id="skihabs">–</b></span><span><i>Höhe</i> <b id="gsha">–</b></span><span><i>Geschwindigkeit</i> <b id="gshv">–</b></span><span id="gshgw" hidden><i>Gefälle</i> <b id="gshg">–</b></span>`;
  const stage = gsStageHtml(gsBar3dHtml(dauerS, {pilot: "Skifahrer-Sicht", opt: skiFarbeHtml("skimod3") + skiLookHtml()}), {
    label: "3D-Abfahrten",
    hud,
    hint: `<span>${GS_HINT}</span> <span>${GS_HINT_HOEHE}</span> <span>${SKI_HINT_BODEN}</span>`,
  });
  const legende3 = `<ul class="skileg" id="skileg3" aria-label="Legende"></ul>`;

  /* --- Höhenprofil --- */
  const prof = `<div class="gsprof" id="gsprof" role="img" aria-label="Höhenprofil des Skitags"><svg id="gsps" viewBox="0 0 1000 150" preserveAspectRatio="none" focusable="false"></svg>
    <span class="gsax gsax-hi" id="gsaxhi"></span><span class="gsax gsax-lo" id="gsaxlo"></span><span class="gsax gsax-t0" id="gsaxt0"></span><span class="gsax gsax-t1" id="gsaxt1"></span></div>
    <ul class="skileg" id="skileg2" aria-label="Legende"></ul>`;

  /* --- Tagesbilanz --- */
  const nrAb = (s, w) => (s ? `<span>Abfahrt</span> ${s.nr} · ${w}` : "–");
  const mitA = S.abfahrtAnzahl > 0;
  const daten =
    `<dl class="gsdl" id="skidaten">` +
    row("Dauer", fmtDauer(S.dauerS), `${gsUhr(t0)} <span>bis</span> ${gsUhr(t1)}`) +
    row("Aktive Zeit", fmtDauer(S.aktivS), "<span>Dauer ohne Pausen</span>") +
    row("Auf der Piste", fmtDauer(S.abfahrtS), "<span>in den Abfahrten</span>") +
    row("Im Lift", fmtDauer(S.liftS)) +
    row("Pausen", fmtDauer(S.pauseS)) +
    row("Übrige Zeit", fmtDauer(S.zwischenS + S.fahrtS), "<span>Zwischenstücke und Fahrten</span>") +
    row("Abfahrten", fmtZahl(S.abfahrtAnzahl, 0)) +
    row("Lifte", fmtZahl(S.liftAnzahl, 0)) +
    row("Abstieg", fmtHm(S.abstiegM), "<span>Summe der Abfahrten</span>") +
    row("Aufstieg in Liften", fmtHm(S.liftAufstiegM)) +
    row("Strecke Abfahrten", fmtKm(S.pistenM / 1000)) +
    row("Strecke gesamt", fmtKm(S.gesamtM / 1000)) +
    (mitA ? row("Längste Abfahrt", nrAb(S.laengste, fmtKm(S.laengste.streckeM / 1000))) : "") +
    (mitA ? row("Schnellste Abfahrt", nrAb(S.schnellste, fmtTempo(S.schnellste.vMaxKmh, {d: 0}))) : "") +
    (mitA ? row("Steilste Abfahrt", nrAb(S.steilste, `${fmtPct(S.steilste.gefMaxPct)} (${skiGrad(S.steilste.gefMaxGrad)})`)) : "") +
    (mitA ? row("Größter Abstieg", nrAb(S.groessteHoehe, fmtHm(S.groessteHoehe.verlustM))) : "") +
    row("Höchster Punkt", fmtHm(S.hoechstM)) +
    row("Tiefster Punkt", fmtHm(S.tiefstM)) +
    row("Aufzeichnung", `${fmtZahl(fixes.length, 0)} <span>Messpunkte</span>`, `${quelle === "original" ? "<span>Originaldatei</span>" : "<span>gespeicherte Strecke</span>"}${S.mitGeschwindigkeit ? " · <span>mit Geschwindigkeit der Uhr</span>" : ""}`) +
    `</dl>`;
  const hinweise =
    (S.luecken ? '<p class="mut gsnote" id="skinote-luecke">In der Aufzeichnung fehlen Stücke. Dort sind Strecke und Geschwindigkeit nur geschätzt.</p>' : "") +
    '<p class="mut gsnote">Alle Werte sind aus den GPS-Daten berechnet (Schätzung). Die Farbe einer Abfahrt folgt dem Gefälle (grün bis 15 %, blau bis 25 %, rot bis 40 %, darüber schwarz); sie muss nicht die Farbe der ausgeschilderten Piste sein.</p>' +
    '<p class="mut gsnote">Es gilt die Höhe aus der Datei (Uhr).</p>';

  /* --- Lifte --- */
  const lifte = A.lifte.length
    ? `<ol class="gsthl skilifte" id="skilifte">${A.lifte
        .map(
          (s, i) => `<li><button type="button" class="gsth skili" data-i="${i}" data-t="${s.t0}" aria-label="Lift ${s.nr}: zum Zeitpunkt springen"><span class="gsthn skin2">${s.nr}</span>
      <span class="gsthm"><b>${gsUhr(s.t0)}</b><span class="gsthv">${fmtAuf(s.gewinnM)}</span><span class="skistufe"><span>${SKI_LIFT[s.liftArt]}</span></span></span>
      <small class="gsths"><span>${fmtDauer(s.dauerS)}</span> · <span>${fmtKm(s.streckeM / 1000)}</span>${s.luecke ? ' · <span class="skiluecke">enthält eine Lücke</span>' : ""}</small></button></li>`
        )
        .join("")}</ol><p class="mut gsnote">Die Art des Lifts ist aus der Geschwindigkeit geschätzt.</p>`
    : '<p class="mut" id="skilinone">An diesem Tag wurde kein Lift erkannt.</p>';

  $("#gsload").hidden = true;
  const body = $("#gsbody");
  body.hidden = false;
  body.innerHTML =
    figs +
    `<div class="gsgrp">` +
    sec("map", "map", "Karte", fmtKm(S.gesamtM / 1000), karte) +
    sec("ab", "skiab", "Abfahrten", fmtAnzahl(S.abfahrtAnzahl, "Abfahrt", "Abfahrten"), liste) +
    sec("3d", "gs3d", "3D-Abfahrten", "", stage + legende3) +
    sec("prof", "prof", "Höhenprofil", "", prof) +
    sec("bilanz", "gswert", "Tagesbilanz", "", daten + hinweise) +
    tlSecHtml({id: "skili", key: "ski_li", icon: "skilift", title: "Lifte", badge: fmtAnzahl(S.liftAnzahl, "Lift", "Lifte"), body: lifte, def: false}) +
    `</div>`;

  SKI = {A, t, t0, t1, modus: ["gefaelle", "tempo", "abfahrt"].includes(gsLs("skifarbe")) ? gsLs("skifarbe") : "gefaelle", spur: {}, sel: -1, layer: null, sidx: A.startIdx};
  Object.assign(SKI.spur, R.spur(A, SKI.modus));
  skiKarte();
  skiFarbe(SKI.modus, true);
  skiStage();
  skiBedienung();
}

/* ---------- Farbe (Gefälle, Geschwindigkeit, Abfahrt) ---------- */
function skiFarbe(modus, erst) {
  const S = SKI;
  if (!S) return;
  S.modus = modus;
  gsLsSet("skifarbe", modus);
  Object.assign(S.spur, SkiRechnung.spur(S.A, modus));
  for (const id of ["skimod", "skimod3"]) {
    const e = document.getElementById(id);
    if (e) e.value = modus;
  }
  for (const id of ["skileg", "skileg2", "skileg3"]) {
    const e = document.getElementById(id);
    if (e) e.innerHTML = skiLegendeHtml(modus);
  }
  if (!erst) {
    skiZeichne();
    const g = window.GS_STAGE;
    if (g && g.setSpur) g.setSpur(S.spur);
  }
  skiProfil();
}

/* ---------- Karte ---------- */
function skiKarte() {
  const S = SKI,
    A = S.A,
    fx = A.fixes;
  map = mkMap("skimap", {layers: true, leaflet: {preferCanvas: true}});
  const bb = [];
  for (let i = A.startIdx; i <= A.endeIdx; i++) bb.push([fx[i].lat, fx[i].lon]);
  S.bounds = L.latLngBounds(bb).pad(0.08);
  map.fitBounds(S.bounds);
  S.layer = L.layerGroup().addTo(map);
  S.selLayer = L.layerGroup().addTo(map);
  skiZeichne();
  // die Karte steckt in einem Abschnitt, der zugeklappt sein kann: beim Aufklappen neu messen
  const d = document.getElementById("tls-skimap");
  if (d) d.addEventListener("toggle", () => d.open && map && map.invalidateSize());
}
/* Linienzüge nach Klasse: erst Rand (hell), dann Farbe; Lifte grau gestrichelt, Nummern an den Abfahrten */
function skiZeichne() {
  const S = SKI,
    A = S.A,
    fx = A.fixes,
    sp = S.spur;
  if (!S.layer) return;
  S.layer.clearLayers();
  const runs = [];
  let a = A.startIdx;
  for (let i = A.startIdx + 1; i <= A.endeIdx + 1; i++) {
    if (i > A.endeIdx || sp.cls[i] !== sp.cls[a] || A.kindIdx[i] !== A.kindIdx[a] || A.abNr[i] !== A.abNr[a]) {
      runs.push([a, Math.min(i, A.endeIdx), sp.cls[a], A.kindIdx[a], A.abNr[a]]);
      a = i;
    }
  }
  const pts = (i0, i1) => {
    const o = [];
    let last = null;
    for (let i = i0; i <= i1; i++) {
      const p = fx[i];
      if (last && i < i1 && Math.abs(p.lat - last.lat) < 2e-5 && Math.abs(p.lon - last.lon) < 3e-5) continue; // etwa 2 m: nichts Neues
      o.push([p.lat, p.lon]);
      last = p;
    }
    return o;
  };
  const sichtbar = r => r[3] === 0 || r[3] === 1 || r[3] === 3 || r[3] === 4; // Pausen (Stand) bekommen keinen Strich
  // Reihenfolge: erst Zwischenstücke und Lifte, dann Abfahrten (oben)
  for (const stufe of [3, 4, 1, 0]) {
    for (const r of runs) {
      if (r[3] !== stufe || !sichtbar(r) || r[1] <= r[0]) continue;
      const lat = pts(r[0], r[1]),
        w = sp.breite[r[2]] || 3,
        ab = r[3] === 0;
      if (lat.length < 2) continue;
      L.polyline(lat, {color: "#ffffff", weight: w + 3, opacity: 0.85, interactive: false, lineCap: "round", lineJoin: "round"}).addTo(S.layer);
      const pl = L.polyline(lat, {color: sp.farben[r[2]], weight: w, opacity: 1, dashArray: sp.strich[r[2]] ? "8 7" : null, lineCap: "round", lineJoin: "round", interactive: ab});
      if (ab) {
        pl.on("click", () => skiSpringe(r[4] - 1, "karte"));
      }
      pl.addTo(S.layer);
    }
  }
  for (const s of A.abfahrten) {
    const p = fx[s.a],
      m = L.marker([p.lat, p.lon], {
        icon: L.divIcon({className: "skinr", html: `<span>${s.nr}</span>`, iconSize: [26, 26], iconAnchor: [13, 13]}),
        keyboard: false,
        title: `Abfahrt ${s.nr}`,
      });
    m.on("click", () => skiSpringe(s.nr - 1, "karte"));
    m.addTo(S.layer);
  }
  skiHebe();
}
/* Gewählte Abfahrt hervorheben (breite helle Linie mit Rand darunter) und die Karte darauf einpassen */
function skiHebe(passen) {
  const S = SKI;
  if (!S || !S.selLayer) return;
  S.selLayer.clearLayers();
  const all = document.getElementById("skiall");
  if (all) all.hidden = S.sel < 0;
  document.querySelectorAll("#skiabl .skiab").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.i === S.sel)));
  if (S.sel < 0) {
    if (passen && map) map.fitBounds(S.bounds);
    return;
  }
  const s = S.A.abfahrten[S.sel],
    lat = [];
  for (let i = s.a; i <= s.e; i++) lat.push([S.A.fixes[i].lat, S.A.fixes[i].lon]);
  L.polyline(lat, {color: "#000000", weight: 14, opacity: 0.55, interactive: false, lineCap: "round"}).addTo(S.selLayer);
  L.polyline(lat, {color: "#ffd400", weight: 10, opacity: 0.95, interactive: false, lineCap: "round"}).addTo(S.selLayer);
  S.selLayer.eachLayer(l => l.bringToBack && l.bringToBack());
  if (passen && map) map.fitBounds(L.latLngBounds(lat).pad(0.25), {maxZoom: 17});
}
/* Eine Abfahrt wählen (Liste, Karte oder Marke): Karte hebt sie hervor, die 3D-Ansicht springt an ihren Anfang; nochmal antippen hebt die Wahl auf */
function skiSpringe(i, aus) {
  const S = SKI;
  if (!S || i < 0 || i >= S.A.abfahrten.length) return;
  S.sel = S.sel === i && aus !== "karte" ? -1 : i;
  skiHebe(true);
  if (S.sel >= 0 && window.GS_STAGE) window.GS_STAGE.setT(S.A.abfahrten[S.sel].t0);
  const m = document.getElementById("skimap");
  if (m && S.sel >= 0) {
    const r = m.getBoundingClientRect();
    if (r.top < 0 || r.bottom > innerHeight) m.scrollIntoView({block: "nearest"});
  }
}

/* ---------- Höhenprofil ---------- */
function skiProfil() {
  const S = SKI,
    A = S.A,
    sp = S.spur,
    e = document.getElementById("gsps");
  if (!e) return;
  const i0 = A.startIdx,
    i1 = A.endeIdx,
    dt = Math.max(1, S.t1 - S.t0),
    cols = SkiRechnung.profil(A, i0, i1, 700);
  let mn = 1e9,
    mx = -1e9;
  for (const c of cols) {
    mn = Math.min(mn, c.lo);
    mx = Math.max(mx, c.hi);
  }
  const H = 150,
    pad = 10,
    rg = Math.max(10, mx - mn),
    X = tm => ((tm - S.t0) / dt) * 1000,
    Y = alt => H - pad - ((alt - mn) / rg) * (H - 2 * pad);
  const pts = cols.map(c => [X(A.fixes[c.i].t), Y((c.lo + c.hi) / 2), sp.cls[c.i], c.kind]);
  let svg = `<path class="gsfl" d="M${pts[0][0].toFixed(1)},${H} ${pts.map(p => `L${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")} L${pts[pts.length - 1][0].toFixed(1)},${H}Z"/>`;
  let k = 0;
  while (k < pts.length - 1) {
    const c = pts[k][2],
      kd = pts[k][3];
    let j = k;
    while (j + 1 < pts.length - 1 && pts[j + 1][2] === c && pts[j + 1][3] === kd) j++;
    if (kd !== 2) svg += `<path class="skil${kd === 1 ? " skili2" : ""}" stroke="${sp.farben[c]}" stroke-width="${kd === 0 ? 3 : 2}"${sp.strich[c] ? ' stroke-dasharray="6 5"' : ""} d="M${pts.slice(k, j + 2).map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")}"/>`;
    k = j + 1;
  }
  svg += `<line class="gscur" id="gscur" x1="0" x2="0" y1="0" y2="${H}"/>`;
  e.innerHTML = svg;
  $("#gsaxhi").textContent = fmtHm(mx);
  $("#gsaxlo").textContent = fmtHm(mn);
  $("#gsaxt0").textContent = gsUhr(S.t0);
  $("#gsaxt1").textContent = gsUhr(S.t1);
}

/* ---------- 3D (Bühne der Flug-Seite mit Hooks für Ski) ---------- */
function skiStage() {
  const S = SKI,
    A = S.A,
    KIND = ["Abfahrt", "Lift", "Pause", "Zwischenstück", "Fahrt"],
    tl = x => (typeof window.TL === "function" ? window.TL(x) : x);
  const hooks = {
    get spur() {
      return S.spur;
    },
    figur: SkiFigur.hook,
    kamera: {auge: 1.7},
    // Ansicht am Boden (Ski): Spur auf dem Schnee, Lifte am Seil, Kameras über dem Gelände mit freier Sicht, Winterdarstellung (Schnee oder Karte, bei dunklem Modus Nacht)
    boden: {
      art: A.kindIdx,
      ueberhoehung: 1.25,
      dunkel: () => !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches),
      get look() {
        return gsLs("skilook") === "karte" ? "karte" : "schnee";
      },
    },
  };
  const hud = (z, set) => {
    const i = Math.max(0, Math.min(A.fixes.length - 1, z.idx)),
      kd = A.kindIdx[i],
      ab = kd === 0 ? A.abNr[i] : 0;
    set("skihabs", tl(kd === 0 ? `Abfahrt ${ab}` : KIND[kd]));
    set("gsha", fmtHm(A.alt[i]));
    set("gshv", fmtTempo(A.vKmh[i], {d: 0}));
    $("#gshgw").hidden = kd !== 0;
    if (kd === 0) set("gshg", fmtPct(Math.max(0, A.gef[i])));
  };
  gsStage(S.t, A.fixes, {vario: A.vz}, {takeoffIdx: A.startIdx, landingIdx: A.endeIdx}, {hooks, hud, hinweise: {pilot: SKI_HINT_PILOT}, scrollen: false});
}

/* ---------- Bedienung ---------- */
function skiBedienung() {
  const S = SKI;
  for (const id of ["skimod", "skimod3"]) document.getElementById(id).onchange = e => skiFarbe(e.target.value);
  const lk = document.getElementById("skilook");
  lk.value = gsLs("skilook") === "karte" ? "karte" : "schnee";
  lk.onchange = () => {
    gsLsSet("skilook", lk.value);
    if (window.GS_STAGE && window.GS_STAGE.setLook) window.GS_STAGE.setLook(lk.value);
  };
  $("#skiall").onclick = () => {
    S.sel = -1;
    skiHebe(true);
  };
  $("#gsbody").addEventListener("click", e => {
    const b = e.target.closest(".skiab");
    if (b) skiSpringe(+b.dataset.i);
  });
}
