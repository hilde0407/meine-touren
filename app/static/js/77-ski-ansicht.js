/* =====================  Ski Alpin: Seite „Ski“ (#/tour/<id>/ski) mit der Tagesübersicht (ab 3.108.0, neu gefasst in 3.110.0)  =====================
   Gilt für Touren mit Sportart Ski alpin (skialpin; auch in einer Liste mit weiteren Sportarten) und nur mit Zeit und Höhe in der Strecke. Die Tourseite (#/tour/<id>) bekommt bei solchen Touren nur die Einstiegskarte „Ski“
   (skiEintragHtml, aufgerufen in 03-tour.js); die Unterseite lädt die Strecke in voller Auflösung (GET /api/tours/<id>/ski-gpx, app/flug.py) und rechnet im Browser (js/75-ski-rechnung.js).
   Aufbau von oben nach unten: Kennzahlen (Abfahrten, Abstieg, Strecke, Höchste Geschwindigkeit, Höchster Punkt, Dauer) · Tagesübersicht (3D-Gelände im Winterlook mit allen Abfahrten als Linien, Färbung nach Tempo, Gefälle oder Tageszeit
   mit Legende, Start- und Zielnummern der Abfahrten sowie Lifte mit Stationen und Nummer als Marken im Bild, darunter die Wertekarte der gewählten Abfahrt mit Höhenprofil) · Abfahrten (Liste in der Reihenfolge des Tages mit Tempo-Balken;
   Antippen hebt die Abfahrt hervor und die Kamera fliegt hin) · Karte (Leaflet, dieselben Farben) · Höhenprofil · Tagesbilanz · Lifte. Die Bühne (3D, Zoom, Vollbild) nutzt dieselben Bausteine wie die Flug-Seite (GsTerrain3D / GsView3D,
   AnsichtVollbild); ohne WebGL gilt die einfache Ansicht. Leitfaden Regel 41. Alles Ausgewertete ist eine Schätzung aus den GPS-Daten.
   3.111.0: (A) Namen und Pistenfarben aus OpenStreetMap (GET /api/tours/<id>/ski-pisten, Zuordnung in js/75-ski-rechnung.js, Schalter „Pistennamen aus OpenStreetMap laden“, Rückfall still auf „Abfahrt 5“ / „L1“);
   (B) Bild und Video der Tagesübersicht zum Teilen (js/78-ski-export.js); (C) Abschnitt „Zeitverteilung“ (Piste, Lift, Warten, Pause, Aufstieg zu Fuß) mit Tageszeitleiste und erweiterter Tagesbilanz. */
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
  skizeit: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5.2l3.2 2"/>',
});
const SKI_KEINE = {
  "keine-zeit": "Die Strecke dieser Tour hat keine Zeitangaben. Ohne Zeit lässt sich der Skitag nicht auswerten.",
  "keine-hoehe": "Die Strecke dieser Tour hat keine Höhenangaben. Ohne Höhe lässt sich der Skitag nicht auswerten.",
  "zu-wenig": "Die Strecke dieser Tour hat zu wenige Punkte für eine Ski-Auswertung.",
  "kein-ski": "Die Aufzeichnung zeigt keinen Skitag: Sie ist zu kurz oder die Höhe ändert sich kaum.",
  "keine-abfahrt": "In der Aufzeichnung wurde keine Abfahrt erkannt.",
  keine: "Für diese Tour liegt keine Strecke vor.",
};
const SKI_STUFEN = [
  {k: "gruen", n: "grün", bis: "bis 15 %"},
  {k: "blau", n: "blau", bis: "15 bis 25 %"},
  {k: "rot", n: "rot", bis: "25 bis 40 %"},
  {k: "schwarz", n: "schwarz", bis: "ab 40 %"},
];
const SKI_TEMPO = ["unter 20 km/h", "20 bis 35 km/h", "35 bis 50 km/h", "ab 50 km/h"];
const SKI_MODI = [
  ["tempo", "Tempo"],
  ["gefaelle", "Gefälle"],
  ["zeit", "Tageszeit"],
];
const SKI_HINT = "Ziehen dreht, zwei Finger oder das Mausrad zoomen. Eine Abfahrt antippen hebt sie hervor, ein Doppeltipp setzt die Ansicht zurück.";
const SKI_LIFT = {seilbahn: "Seilbahn", gondel: "Gondel oder Sessellift", schlepp: "Schlepplift oder Sessellift"};
const SKI_LIFT_OSM = {sessel: "Sessellift", gondel: "Gondelbahn", seilbahn: "Seilbahn", schlepp: "Schlepplift", band: "Förderband", kombi: "Kombibahn", standseil: "Standseilbahn"}; // Art laut OpenStreetMap
/* Rollen der Zeit (3.111.0): Schlüssel wie in SkiRechnung (summary.zeit), Name, Farbe (Kennfarbe, Muster in style.css), Erklärung */
const SKI_ZEIT = [
  ["piste", "Auf der Piste", "in den Abfahrten"],
  ["lift", "Im Lift", "Fahrten im Lift"],
  ["warten", "Warten am Lift", "Stillstand an der Talstation"],
  ["pause", "Pausen", "Stillstand ab 3 Minuten"],
  ["aufstieg", "Aufstieg zu Fuß", "langsam bergauf ohne Lift"],
  ["sonst", "Übrige Zeit", "kurze Halte, Zwischenstücke, Fahrten"],
];
const SKI_MARK = {kreis: 8, ring: 7, stat: 4}; // Halbmesser der Marken im Bild (Bildpunkte)

/* Einstiegskarte auf der Tourseite (nur bei Skitagen): kein Laden der Daten, nur der Weg zur Unterseite; die 3D-Strecke liegt (wie bei allen Touren) nur im Menü „Ansehen“ */
function skiEintragHtml(t) {
  if (!skiIstSki(t)) return "";
  const id = encodeURIComponent(String(t.id));
  return `<section class="gsein skiein" id="skiein" aria-labelledby="skieh"><span class="gseic">${symHtml("sp:skialpin", 26)}</span><div class="gseb"><h2 class="gseh" id="skieh">Ski</h2>
    <p class="gset">Abfahrten, Lifte, Geschwindigkeit, Gefälle und Tagesübersicht in 3D dieses Skitags</p></div><a class="btn alt gsego" id="skigo" href="#/tour/${id}/ski">Ski: Abfahrten ansehen ›</a></section>`;
}

let SKI = null; // Zustand der geöffneten Ski-Seite: {A, t, modus, sel, spur, start, ...}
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
const skiDunkel = () => !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
const skiLeise = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
const skiTr = x => (typeof window.TL === "function" ? window.TL(x) : x);

/* ---------- Namen aus OpenStreetMap (3.111.0): s.osm kommt aus SkiRechnung.osmAnwenden, ohne Treffer ist es null und es bleibt bei „Abfahrt 5“ / „L1“ ---------- */
const skiPisteName = n => (n.name ? n.name : n.ref ? `${skiTr("Piste")} ${n.ref}` : "");
const skiNamen = s => (s && s.osm && s.osm.namen ? s.osm.namen.map(skiPisteName).filter(Boolean) : []);
const skiAbName = s => skiNamen(s).join(" › "); // mehrere Pisten einer Abfahrt in der Reihenfolge der Fahrt
const skiNameHtml = s => {
  const t = skiAbName(s);
  return t ? `<span class="skinm" translate="no">${esc(t)}</span>` : "";
};
const skiLiftName = s => (s && s.osm && s.osm.name) || "";
const skiLiftArt = s => (s.osm && s.osm.art && SKI_LIFT_OSM[s.osm.art]) || SKI_LIFT[s.liftArt];
const skiKurz = (t, n) => (t.length > n ? t.slice(0, n - 1).trimEnd() + "…" : t);
/* Farbe der ausgeschilderten Piste (OpenStreetMap) statt der Farbe aus dem Gefälle, wenn bekannt */
const skiPisteStufeHtml = st => `<span class="skistufe skiosm" title="Farbe der Piste laut OpenStreetMap">${skiSym(st, SkiRechnung.FARBEN_GEF[st])}<span>${SKI_STUFEN[st].n}</span></span>`;
const skiStufeAb = s => (s.osm && s.osm.stufe >= 0 ? skiPisteStufeHtml(s.osm.stufe) : skiStufeHtml(s.stufe));

/* Legende zur gewählten Färbung: Farbe, Breite bzw. Form und Name; dazu Lifte und die Marken im Bild */
function skiLegendeHtml(modus, S) {
  const R = SkiRechnung;
  let li = "";
  if (modus === "gefaelle") li = SKI_STUFEN.map((s, i) => `<li>${skiSym(i, R.FARBEN_GEF[i])}<span class="skilt"><b>${s.n}</b> <small>${s.bis}</small></span></li>`).join("");
  else if (modus === "tempo") li = SKI_TEMPO.map((s, i) => `<li><i class="skisw" style="background:${R.FARBEN_TEMPO[i]};height:${3 + i * 1.5}px" aria-hidden="true"></i><span class="skilt"><small>${s}</small></span></li>`).join("");
  else {
    const t0 = S.t0,
      dt = Math.max(1, S.t1 - S.t0);
    li = R.FARBEN_ZEIT.map((c, i) => `<li><i class="skisw" style="background:${c}" aria-hidden="true"></i><span class="skilt"><small>${gsUhr(t0 + (dt * i) / 5)}</small></span></li>`).join("");
  }
  li += `<li><i class="skisw skiswl" aria-hidden="true"></i><span class="skilt"><b>Lift</b> <small>gestrichelt, Nummer L1, L2 …</small></span></li>`;
  li += `<li><i class="skimk skimk1" aria-hidden="true"></i><span class="skilt"><small>Start</small></span><i class="skimk skimk2" aria-hidden="true"></i><span class="skilt"><small>Ziel einer Abfahrt</small></span></li>`;
  return li;
}
const skiModusHtml = () =>
  `<div class="skimodus" id="skimodus" role="group" aria-label="Färben nach"><span class="skiml">Färben nach</span>${SKI_MODI.map(([k, l]) => `<button type="button" class="gstb skimb" data-m="${k}" aria-pressed="false">${l}</button>`).join("")}</div>`;
/* Schalter „Pistennamen aus OpenStreetMap laden“ (Standard an) mit Zustand und Quelle */
const skiOsmHtml = () =>
  `<div class="skiosmb" id="skiosmb"><label class="skiosmt"><input type="checkbox" id="skiosm" checked> <span>Pistennamen aus OpenStreetMap laden</span></label>
    <p class="mut skiosmz" id="skiosmz" role="status"></p><p class="mut skiosmu" id="skiosmu" hidden></p><button type="button" class="btn ghost sm skiosmn" id="skiosmneu" hidden>Neu laden</button><p class="mut skiosmq">Quelle: © OpenStreetMap-Mitwirkende (ODbL). Abgefragt wird nur der Kartenausschnitt des Skitags, das Ergebnis liegt in dieser Tour gespeichert.</p></div>`;
const skiLookHtml = () => `<label class="gsol skilook"><span>Darstellung</span><select id="skilook"><option value="schnee">Schnee</option><option value="karte">Kartenbild</option><option value="sat">Satellit</option></select></label>`;
/* gespeicherte Darstellung (3.122.0: Schnee, Kartenbild oder Satellit; sonst Schnee) */
const skiLookWert = () => ["karte", "sat"].includes(gsLs("skilook")) ? gsLs("skilook") : "schnee";
/* Quellenangabe unten im Bild: Karte „© OpenStreetMap“, Satellit „© Esri, Maxar, Earthstar“, dazu die Höhen */
function skiQuelle(inst) {
  const a = document.getElementById("gsattr");
  if (a) a.textContent = inst && inst.kind === "terrain" ? inst.attribution() : "";
}
/* Satellit fällt aus: Look und Kartenstil zurück auf das Kartenbild (die gespeicherte Wahl bleibt) */
function skiSatZurueck(g) {
  const lk = document.getElementById("skilook");
  if (!lk || lk.value !== "sat") return;
  lk.value = "karte";
  if (g.setLook) g.setLook("karte");
  if (g.setStyle) Promise.resolve(g.setStyle("map")).then(() => skiQuelle(g));
}

/* Zeilen der Abfahrtsliste (neu gezeichnet, sobald die Namen aus OpenStreetMap da sind) */
function skiAbListe(A) {
  const R = SkiRechnung,
    vTop = Math.max(1, ...A.abfahrten.map(s => s.vMaxKmh));
  return A.abfahrten
    .map(s => {
      const bild = `${fmtKm(s.streckeM / 1000)} · ${fmtAb(s.verlustM)}`,
        f = (s.vMaxKmh / vTop).toFixed(3),
        nm = skiAbName(s);
      return `<li><button type="button" class="gsth skiab" id="skiab-${s.nr}" data-i="${s.nr - 1}" aria-pressed="false" aria-label="Abfahrt ${s.nr}${nm ? ` (${esc(nm)})` : ""}: hervorheben"><span class="gsthn">${s.nr}</span>
      <span class="gsthm"><b>${gsUhr(s.t0)}</b>${skiNameHtml(s)}<span class="gsthv">${bild}</span>${skiStufeAb(s)}${A.summary.schnellste === s ? '<span class="gsbest">schnellste</span>' : ""}${
        A.summary.steilste === s ? '<span class="gsbest">steilste</span>' : ""
      }${A.summary.laengste === s ? '<span class="gsbest">längste</span>' : ""}</span>
      <span class="skitb"><span class="skitbar" aria-hidden="true"><i style="--f:${f};--c:${R.FARBEN_TEMPO[R.stufeTempo(s.vMaxKmh)]}"></i></span><span class="skitv">${fmtTempo(s.vMaxKmh, {d: 0})}</span></span>
      <small class="gsths"><span>Ø Tempo ${fmtTempo(s.vAvgKmh, {d: 0})}</span> · <span>Gefälle Ø ${fmtPct(s.gefMittelPct)} (${skiGrad(s.gefMittelGrad)})</span> · <span>max. ${fmtPct(s.gefMaxPct)} (${skiGrad(
        s.gefMaxGrad
      )})</span>${s.luecke ? ' · <span class="skiluecke">enthält eine Lücke</span>' : ""}</small></button></li>`;
    })
    .join("");
}
/* Zeilen der Liftliste (gleiche Lifte tragen dieselbe Nummer) */
function skiLiftListe(A) {
  return A.lifte
    .map(s => {
      const nm = skiLiftName(s);
      return `<li><button type="button" class="gsth skili" data-i="${s.nr - 1}" aria-label="Lift ${s.liftNr}${nm ? ` (${esc(nm)})` : ""}: zeigen"><span class="gsthn skin2">L${s.liftNr}</span>
      <span class="gsthm"><b>${gsUhr(s.t0)}</b>${nm ? `<span class="skinm" translate="no">${esc(nm)}</span>` : ""}<span class="gsthv">${fmtAuf(s.gewinnM)}</span><span class="skistufe"><span>${skiLiftArt(s)}</span></span></span>
      <small class="gsths"><span>${fmtDauer(s.dauerS)}</span> · <span>${fmtKm(s.streckeM / 1000)}</span>${s.luecke ? ' · <span class="skiluecke">enthält eine Lücke</span>' : ""}</small></button></li>`;
    })
    .join("");
}

function skiBauen(t, A, quelle) {
  const R = SkiRechnung,
    S = A.summary,
    fixes = A.fixes,
    sec = (id, icon, title, badge, body, def = true) => tlSecHtml({id: "ski" + id, key: "ski_" + id, icon, title, badge, body, def});
  const t0 = fixes[A.startIdx].t,
    t1 = fixes[A.endeIdx].t;
  const fig = (v, u, l) => `<div class="fig"><div class="v">${v}${u ? `<span class="u">${u}</span>` : ""}</div><div class="l">${l}</div></div>`;
  /* 3.115.1: Kopf wie im Tourentagebuch: Abfahrten, Abstieg, Höchste Geschwindigkeit; Dauer, Strecke Abfahrten und Höchster Punkt stehen in der Tagesbilanz (Rest auf der Tourseite) */
  const figs = `<div class="figs sm gsfigs skifigs" id="skifigs">${fig(fmtZahl(S.abfahrtAnzahl, 0), "", "Abfahrten")}${fig(fmtZahl(S.abstiegM, 0), "m", "Abstieg")}${fig(fmtZahl(S.vMaxKmh, 0), "km/h", "Höchste Geschwindigkeit")}</div>`;
  const row = (l, v, k = "") => `<div class="gsr"><dt>${l}</dt><dd>${v}${k ? `<small>${k}</small>` : ""}</dd></div>`;

  /* --- Tagesübersicht (Bühne, Färbung, Legende, Wertekarte) --- */
  const stage = `<div class="gs3d skibuehne" id="gs3d"><div class="gsstage" id="gsstage" tabindex="0" role="group" aria-label="Tagesübersicht in 3D" data-ansicht="laedt">
    <canvas class="gsgl" id="gsgl" hidden></canvas><canvas class="gsov" id="gsov"></canvas>
    <div class="gshud skiwahl" id="gshud" hidden></div>
    <div class="gstools" id="gstools">${gsKnopf("gszoomin", "Vergrößern", gsIcon(GS_PFAD.plus))}${gsKnopf("gszoomout", "Verkleinern", gsIcon(GS_PFAD.minus))}${gsKnopf("gsreset", "Ansicht zurücksetzen", sbIcon("reload"))}${gsKnopf("gsexup", "Gelände stärker überhöhen", gsIcon(GS_PFAD.hoeher))}${gsKnopf(
      "gsexdn",
      "Gelände weniger überhöhen",
      gsIcon(GS_PFAD.flacher)
    )}${gsKnopf("gsfs", "Vollbild", sbIcon("fs"))}</div>
    <div class="gsmsg" id="gsmsg" role="status" hidden></div><div class="gsattr" id="gsattr"></div></div>
    <div class="gsctl skictl" id="gsctl"><div class="gsopt skiopt">${skiModusHtml()}${skiLookHtml()}</div><ul class="skileg" id="skileg" aria-label="Legende"></ul></div></div>
    ${skiOsmHtml()}${skiExportHtml()}
    <p class="mut gshint" id="gshint"><span>${SKI_HINT}</span> <span>${GS_HINT_HOEHE}</span></p>
    <div class="skikarte" id="skikarte" hidden></div><p class="mut skikarte0" id="skikarte0">Eine Abfahrt antippen zeigt ihre Werte.</p>`;

  /* --- Abfahrten (Reihenfolge des Tages, Tempo-Balken) --- */
  const liste = `<ol class="gsthl skiabl" id="skiabl">${skiAbListe(A)}</ol>`;

  /* --- Karte --- */
  const karte = `<div class="skiktl"><button type="button" class="btn alt sm" id="skiall" hidden>Ganzen Tag zeigen</button></div>
    <div class="skimap" id="skimap" role="group" aria-label="Karte der Abfahrten"></div>
    <p class="mut gshint" id="skimaphint">Eine Abfahrt in der Liste oder auf der Karte antippen hebt sie hervor.</p>`;

  /* --- Höhenprofil --- */
  const prof = `<div class="gsprof" id="gsprof" role="img" aria-label="Höhenprofil des Skitags"><svg id="gsps" viewBox="0 0 1000 150" preserveAspectRatio="none" focusable="false"></svg>
    <span class="gsax gsax-hi" id="gsaxhi"></span><span class="gsax gsax-lo" id="gsaxlo"></span><span class="gsax gsax-t0" id="gsaxt0"></span><span class="gsax gsax-t1" id="gsaxt1"></span></div>
    <ul class="skileg" id="skileg2" aria-label="Legende"></ul>`;

  /* --- Tagesbilanz --- */
  const nrAb = (s, w) => (s ? `<span>Abfahrt</span> ${s.nr} · ${w}` : "–");
  const mitA = S.abfahrtAnzahl > 0;
  const daten =
    `<dl class="gsdl" id="skidaten">` +
    row("Dauer", fmtDauer(S.zeit.gesamt), `${gsUhr(t0)} <span>bis</span> ${gsUhr(t1)}`) +
    row("Bewegungszeit", fmtDauer(S.zeit.gesamt - S.zeit.pause), "<span>Dauer ohne Pausen</span>") +
    SKI_ZEIT.filter(z => z[0] !== "aufstieg" || S.zeit.aufstieg > 0)
      .map(z => row(z[1], fmtDauer(S.zeit[z[0]]), `<span>${z[2]}</span>`))
      .join("") +
    row("Abfahrten", fmtZahl(S.abfahrtAnzahl, 0)) +
    row("Lifte", fmtZahl(S.liftAnzahl, 0)) +
    (S.aufstiegAnzahl ? row("Aufstiege zu Fuß", fmtZahl(S.aufstiegAnzahl, 0), fmtHm(S.aufstiegM)) : "") +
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
    '<p class="mut gsnote">Alle Werte sind aus den GPS-Daten berechnet (Schätzung). Das Gefälle wird über Stücke von mindestens 100 m Strecke gemessen, Ausreißer über 80 % zählen nicht. Die Gefälle-Farbe (grün bis 15 %, blau bis 25 %, rot bis 40 %, darüber schwarz) muss nicht die Farbe der ausgeschilderten Piste sein.</p>' +
    '<p class="mut gsnote">Es gilt die Höhe aus der Datei (Uhr).</p>';

  /* --- Lifte (gleiche Lifte tragen dieselbe Nummer) --- */
  const lifte = A.lifte.length
    ? `<ol class="gsthl skilifte" id="skilifte">${skiLiftListe(A)}</ol><p class="mut gsnote" id="skilihint">Die Art des Lifts ist aus der Geschwindigkeit geschätzt. Gleiche Lifte (Tal- und Bergstation am selben Ort) tragen dieselbe Nummer.</p>`
    : '<p class="mut" id="skilinone">An diesem Tag wurde kein Lift erkannt.</p>';

  $("#gsload").hidden = true;
  const body = $("#gsbody");
  body.hidden = false;
  body.innerHTML =
    figs +
    `<div class="gsgrp">` +
    sec("tag", "gs3d", "Tagesübersicht", "", stage) +
    sec("zeit", "skizeit", "Zeitverteilung", fmtDauer(S.zeit.gesamt), skiZeitHtml(A)) +
    sec("ab", "skiab", "Abfahrten", fmtAnzahl(S.abfahrtAnzahl, "Abfahrt", "Abfahrten"), liste) +
    sec("map", "map", "Karte", fmtKm(S.gesamtM / 1000), karte, false) +
    sec("prof", "prof", "Höhenprofil", "", prof) +
    sec("bilanz", "gswert", "Tagesbilanz", "", daten + hinweise) +
    tlSecHtml({id: "skili", key: "ski_li", icon: "skilift", title: "Lifte", badge: fmtAnzahl(S.liftAnzahl, "Lift", "Lifte"), body: lifte, def: false}) +
    `</div>`;

  const m0 = gsLs("skifarbe");
  SKI = {A, t, t0, t1, modus: R.MODI.includes(m0) ? m0 : "tempo", spur: null, sel: -1, layer: null, marken: [], start: skiStartansicht(A), dunkel: skiDunkel(), osm: {status: "", n: {abfahrten: 0, lifte: 0}, daten: null}};
  SKI.spur = R.spur(A, SKI.modus, SKI.dunkel);
  skiKarte();
  skiFarbe(SKI.modus, true);
  skiStage();
  skiBedienung();
  skiHebe();
  skiZeitStile();
  skiOsmStart();
  if (typeof skiExportStart === "function") skiExportStart();
}

/* ---------- Namen aus OpenStreetMap laden und zuordnen (3.111.0) ----------
   Rückfall still: ohne Verbindung, bei Fehler des Kartendienstes, ohne passende Wege oder bei ausgeschaltetem Schalter bleibt alles wie bisher („Abfahrt 5“, „L1“, Farbe aus dem Gefälle). */
const skiOsmAn = () => gsLs("skiosm") !== "0";
function skiOsmStart() {
  const cb = document.getElementById("skiosm"),
    neu = document.getElementById("skiosmneu");
  if (!cb) return;
  cb.checked = skiOsmAn();
  cb.onchange = () => {
    gsLsSet("skiosm", cb.checked ? "1" : "0");
    skiOsmLaden(false);
  };
  if (neu) neu.onclick = () => skiOsmLaden(true);
  skiOsmLaden(false);
}
function skiOsmRahmen(A) {
  const fx = A.fixes;
  let s = 90,
    w = 180,
    n = -90,
    e = -180;
  for (let i = A.startIdx; i <= A.endeIdx; i++) {
    s = Math.min(s, fx[i].lat);
    n = Math.max(n, fx[i].lat);
    w = Math.min(w, fx[i].lon);
    e = Math.max(e, fx[i].lon);
  }
  const pad = 0.004; // etwa 450 m: auch Pisten und Lifte knapp neben der Spur
  return [s - pad, w - pad * 1.5, n + pad, e + pad * 1.5].map(x => +x.toFixed(5));
}
async function skiOsmLaden(neu) {
  const S = SKI;
  if (!S) return;
  const o = S.osm,
    A = S.A;
  const fertig = () => {
    if (SKI !== S) return;
    skiOsmZustand();
    skiNamenAktualisieren();
  };
  if (!skiOsmAn()) {
    SkiRechnung.osmAnwenden(A, null);
    o.status = "aus";
    o.n = {abfahrten: 0, lifte: 0};
    return fertig();
  }
  o.status = "laedt";
  skiOsmZustand();
  const [bs, bw, bn, be] = skiOsmRahmen(A);
  let j = null;
  o.ursache = "";
  try {
    // Zahlen immer mit Punkt (toFixed, keine Gebietsschema-Formatierung)
    const r = await fetch(`/api/tours/${encodeURIComponent(S.t.id)}/ski-pisten?s=${bs}&w=${bw}&n=${bn}&e=${be}${neu ? "&neu=1" : ""}`);
    if (r.ok) j = await r.json();
    else o.ursache = await skiOsmUrsache(r);
  } catch (x) {
    j = null; // keine Verbindung: still zurück auf die Nummern
    o.ursache = "Keine Verbindung zu Meine Touren (" + String((x && x.name) || "Fehler").slice(0, 40) + ")";
  }
  if (SKI !== S) return;
  if (!j || !Array.isArray(j.ways)) {
    SkiRechnung.osmAnwenden(A, null);
    o.status = "fehler";
    o.n = {abfahrten: 0, lifte: 0};
    return fertig();
  }
  o.daten = j;
  o.n = SkiRechnung.osmAnwenden(A, j);
  o.status = !j.ways.length ? "leer" : o.n.abfahrten + o.n.lifte ? (j.gespeichert ? "gespeichert" : "ok") : "keine";
  fertig();
}
/* Kurze Ursache aus der Fehlerantwort des Servers (JSON {detail}), sonst „HTTP <Status>“ */
async function skiOsmUrsache(r) {
  let t = "";
  try {
    const txt = await r.text();
    try {
      const d = JSON.parse(txt).detail;
      t = typeof d === "string" ? d : Array.isArray(d) ? d.map(x => (x && x.msg) || "").join("; ") : "";
    } catch (e) {
      t = /^\s*</.test(txt) ? "" : txt;
    }
  } catch (e) {}
  t = String(t || "").replace(/\s+/g, " ").trim().slice(0, 300);
  return r.status === 401 ? "Nicht angemeldet (HTTP 401)" : t ? `HTTP ${r.status}: ${t}` : `HTTP ${r.status}`;
}
function skiOsmZustand() {
  const S = SKI,
    z = document.getElementById("skiosmz"),
    neu = document.getElementById("skiosmneu");
  if (!S || !z) return;
  const o = S.osm,
    A = S.A;
  let t = "";
  if (o.status === "laedt") t = "Pistennamen werden geladen …";
  else if (o.status === "ok" || o.status === "gespeichert") t = `Zugeordnet: ${fmtZahl(o.n.abfahrten, 0)} Abfahrten, ${fmtZahl(o.n.lifte, 0)} Lifte (von ${fmtZahl(A.abfahrten.length, 0)} und ${fmtZahl(A.lifte.length, 0)})${o.status === "gespeichert" ? " · gespeichert" : ""}`;
  else if (o.status === "keine") t = "In OpenStreetMap passt hier keine Piste und kein Lift sicher zur Spur. Es gelten die Nummern.";
  else if (o.status === "leer") t = "In OpenStreetMap gibt es hier keine Pisten und Lifte. Es gelten die Nummern.";
  else if (o.status === "fehler") t = "Die Pistennamen sind gerade nicht erreichbar. Es gelten die Nummern.";
  z.textContent = t;
  z.hidden = !t;
  const u = document.getElementById("skiosmu");
  if (u) {
    u.textContent = o.status === "fehler" && o.ursache ? `Ursache: ${o.ursache}` : "";
    u.hidden = !u.textContent;
  }
  if (neu) neu.hidden = !(o.status === "ok" || o.status === "gespeichert" || o.status === "keine" || o.status === "leer" || o.status === "fehler");
}
/* Listen, Karte, Marken und Wertekarte mit den (neuen oder entfernten) Namen neu zeichnen */
function skiNamenAktualisieren() {
  const S = SKI;
  if (!S) return;
  const ab = document.getElementById("skiabl"),
    li = document.getElementById("skilifte"),
    hint = document.getElementById("skilihint");
  if (ab) ab.innerHTML = skiAbListe(S.A);
  if (li) li.innerHTML = skiLiftListe(S.A);
  if (hint) hint.textContent = S.A.lifte.some(l => l.osm) ? "Name und Art des Lifts stammen, wo vorhanden, aus OpenStreetMap, sonst ist die Art aus der Geschwindigkeit geschätzt. Gleiche Lifte (Tal- und Bergstation am selben Ort) tragen dieselbe Nummer." : "Die Art des Lifts ist aus der Geschwindigkeit geschätzt. Gleiche Lifte (Tal- und Bergstation am selben Ort) tragen dieselbe Nummer.";
  skiZeichne();
  skiHebe();
}

/* Werte der Zeitverteilung (Breite, Lage) als Eigenschaften setzen: kein Inline-Stil im Quelltext (data-fl, data-l, data-w) */
function skiZeitStile() {
  document.querySelectorAll("#skizeit [data-fl], #skizeit [data-l]").forEach(e => {
    if (e.dataset.fl) e.style.flex = e.dataset.fl;
    if (e.dataset.l) e.style.setProperty("--l", e.dataset.l);
    if (e.dataset.w) e.style.setProperty("--w", e.dataset.w);
  });
}
/* ---------- Zeitverteilung (3.111.0): Balken der Anteile, Legende mit Werten, Tageszeitleiste ----------
   Rollen aus SkiRechnung (summary.zeit, zeitleiste): Piste, Lift, Warten, Pause, Aufstieg zu Fuß, Übriges. Farben und Muster stehen in style.css (skiz-…), die Werte stehen immer im Text daneben. */
function skiZeitHtml(A) {
  const Z = A.summary.zeit,
    G = Math.max(1, Z.gesamt),
    t0 = A.t[A.startIdx],
    dt = Math.max(1, A.t[A.endeIdx] - t0),
    teile = SKI_ZEIT.filter(z => Z[z[0]] >= 1);
  const bar = teile.map(z => `<i class="skiz skiz-${z[0]}" data-fl="${Z[z[0]].toFixed(1)}"></i>`).join("");
  const leg = teile
    .map(z => `<li><i class="skizsw skiz-${z[0]}" aria-hidden="true"></i><span class="skizn">${z[1]}<small>${z[2]}</small></span><b class="skizv">${fmtDauer(Z[z[0]])}</b><span class="skizp">${fmtZahl((100 * Z[z[0]]) / G, 0)} %</span></li>`)
    .join("");
  // Zeitleiste: Abschnitte in der Reihenfolge des Tages, Beschriftung zu vollen Stunden (höchstens sieben)
  const seg = A.zeitleiste
    .map(l => `<i class="skiz skiz-${l.rolle}" data-l="${(((l.t0 - t0) / dt) * 100).toFixed(3)}%" data-w="${(((l.t1 - l.t0) / dt) * 100).toFixed(3)}%"></i>`)
    .join("");
  // Beschriftung zu runden Uhrzeiten: Abstand 15, 30, 60, 120 oder 180 Minuten, so dass höchstens sechs Marken entstehen
  const schrittMin = [15, 30, 60, 120, 180].find(m => dt / 60000 / m <= 6) || 240,
    ticks = [],
    h = new Date(t0);
  if (schrittMin < 60) h.setMinutes(Math.floor(h.getMinutes() / schrittMin) * schrittMin, 0, 0);
  else {
    h.setMinutes(0, 0, 0);
    h.setHours(Math.floor(h.getHours() / (schrittMin / 60)) * (schrittMin / 60));
  }
  for (let m = h.getTime(); m < t0 + dt && ticks.length < 12; m += schrittMin * 60000) {
    if (m > t0 + dt * 0.04 && m < t0 + dt * 0.96) ticks.push(`<span class="skizx" data-l="${(((m - t0) / dt) * 100).toFixed(3)}%">${gsUhr(m)}</span>`);
  }
  const lifte = A.lifte.length,
    wn = A.summary.wartenAnzahl,
    notiz = [];
  if (Z.warten >= 1 && lifte)
    notiz.push(`<p class="mut gsnote" id="skizwarten">Gewartet wurde an ${fmtZahl(wn, 0)} von ${fmtZahl(lifte, 0)} Liftfahrten, Wartezeit im Schnitt: ${fmtDauer(Z.warten / Math.max(1, wn))}</p>`);
  if (Z.pauseOhneAufzeichnung >= 60) notiz.push(`<p class="mut gsnote" id="skizluecke">Von den Pausen sind ${fmtDauer(Z.pauseOhneAufzeichnung)} ohne Aufzeichnung (Uhr aus oder kein Empfang).</p>`);
  return `<div class="skizeit" id="skizeit">
    <div class="skizbar" id="skizbar" role="img" aria-label="Anteile der Zeit am Tag">${bar}</div>
    <ul class="skizleg" id="skizleg" aria-label="Zeitverteilung">${leg}</ul>
    <p class="skizkopf"><b>Der Tag im Verlauf</b> <span class="mut">${gsUhr(t0)} <span>bis</span> ${gsUhr(t0 + dt)}</span></p>
    <div class="skizlt" id="skizlt" role="img" aria-label="Tageszeitleiste"><div class="skizseg">${seg}</div>${ticks.join("")}</div>
    ${notiz.join("")}
    <p class="mut gsnote">Warten am Lift ist Stillstand bis 10 Minuten nahe der Talstation, unmittelbar vor einem Lift. Eine Pause ist Stillstand ab 3 Minuten sonst, auch eine Lücke über 10 Minuten ohne Aufzeichnung. Aufstieg zu Fuß ist langsames Steigen ohne Lift (Tour, Fellaufstieg). Alles ist aus den GPS-Daten geschätzt.</p>
  </div>`;
}

/* Startansicht: Kamera talwärts vom Tag (Ebene durch die Höhen der Abfahrten: bergab zeigt −(b, c)), 49° Blickwinkel; zoom 0 = so nah, dass der ganze Tag das Bild füllt */
function skiStartansicht(A) {
  const fx = A.fixes,
    lat0 = fx[A.startIdx].lat,
    lon0 = fx[A.startIdx].lon,
    kx = 111320 * Math.cos((lat0 * Math.PI) / 180),
    ky = 111320;
  let n = 0,
    sx = 0,
    sy = 0,
    sz = 0;
  const P = [];
  for (let i = A.startIdx; i <= A.endeIdx; i++)
    if (A.kindIdx[i] === 0) {
      const p = [(fx[i].lon - lon0) * kx, (fx[i].lat - lat0) * ky, A.alt[i]];
      P.push(p);
      sx += p[0];
      sy += p[1];
      sz += p[2];
      n++;
    }
  let yaw = 0.6;
  if (n > 3) {
    sx /= n;
    sy /= n;
    sz /= n;
    let xx = 0,
      yy = 0,
      xy = 0,
      xz = 0,
      yz = 0;
    for (const p of P) {
      const x = p[0] - sx,
        y = p[1] - sy,
        z = p[2] - sz;
      xx += x * x;
      yy += y * y;
      xy += x * y;
      xz += x * z;
      yz += y * z;
    }
    const det = xx * yy - xy * xy;
    if (Math.abs(det) > 1e-6) {
      const b = (xz * yy - yz * xy) / det,
        c = (yz * xx - xz * xy) / det;
      if (Math.hypot(b, c) > 0.02) yaw = Math.atan2(-b, c); // Kamera auf der Talseite: Blick bergauf
    }
  }
  return {yaw, pitch: 0.85, zoom: 0};
}

/* ---------- Farbe (Tempo, Gefälle, Tageszeit) ---------- */
function skiFarbe(modus, erst) {
  const S = SKI;
  if (!S) return;
  S.modus = modus;
  gsLsSet("skifarbe", modus);
  S.spur = SkiRechnung.spur(S.A, modus, S.dunkel);
  document.querySelectorAll("#skimodus .skimb").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.m === modus)));
  for (const id of ["skileg", "skileg2"]) {
    const e = document.getElementById(id);
    if (e) e.innerHTML = skiLegendeHtml(modus, S);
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
  if (d)
    d.addEventListener("toggle", () => {
      if (d.open && map) {
        map.invalidateSize();
        map.fitBounds(S.bounds);
      }
    });
}
/* Liftname zu einem Punkt des Tages (Lifte tragen ihr Ergebnis in s.osm) */
function skiLiftNameBei(A, i) {
  const l = A.lifte.find(x => i >= x.a && i <= x.e);
  return l ? (skiLiftName(l) ? `L${l.liftNr} ${skiLiftName(l)}` : "") : "";
}
/* Text für eine Leaflet-Hilfe: als Textknoten, nie als HTML (Namen sind Daten) */
function skiTipText(t) {
  const e = document.createElement("span");
  e.textContent = t;
  e.setAttribute("translate", "no");
  return e;
}
/* Linienzüge nach Klasse: erst Rand (hell), dann Farbe; Lifte gestrichelt, Nummern an den Abfahrten */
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
      const lnm = ab ? skiAbName(A.abfahrten[r[4] - 1]) : r[3] === 1 ? skiLiftNameBei(A, r[0]) : "",
        pl = L.polyline(lat, {color: sp.farben[r[2]], weight: w, opacity: 1, dashArray: sp.strich[r[2]] ? "8 7" : null, lineCap: "round", lineJoin: "round", interactive: ab || !!lnm});
      if (ab) pl.on("click", () => skiWaehle(r[4] - 1, "karte"));
      if (lnm) pl.bindTooltip(skiTipText(lnm), {sticky: true, direction: "top"});
      pl.addTo(S.layer);
    }
  }
  for (const s of A.abfahrten) {
    const p = fx[s.a],
      nm = skiAbName(s),
      st = s.osm && s.osm.stufe >= 0 ? ` skin${s.osm.stufe}` : "", // Rand in der Farbe der Piste (OpenStreetMap)
      m = L.marker([p.lat, p.lon], {
        icon: L.divIcon({className: "skinr" + st, html: `<span>${s.nr}</span>`, iconSize: [26, 26], iconAnchor: [13, 13]}),
        keyboard: false,
        title: nm ? `Abfahrt ${s.nr}: ${nm}` : `Abfahrt ${s.nr}`,
      });
    m.on("click", () => skiWaehle(s.nr - 1, "karte"));
    m.addTo(S.layer);
  }
  skiHebeKarte();
}
/* Gewählte Abfahrt auf der Karte hervorheben (breite helle Linie mit Rand darunter) */
function skiHebeKarte(passen) {
  const S = SKI;
  if (!S || !S.selLayer) return;
  S.selLayer.clearLayers();
  const all = document.getElementById("skiall");
  if (all) all.hidden = S.sel < 0;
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

/* ---------- Auswahl einer Abfahrt (Liste, Bild, Karte) ---------- */
/* i = Index in A.abfahrten (−1 = keine). aus: "liste" (nochmal antippen hebt die Wahl auf), "bild" (ohne Kameraflug bei leerem Tipp), "karte" */
function skiWaehle(i, aus) {
  const S = SKI;
  if (!S || i < -1 || i >= S.A.abfahrten.length) return;
  S.sel = S.sel === i && aus === "liste" ? -1 : i;
  skiHebe(true);
  if (S.sel >= 0 && aus === "liste") {
    // aus der Liste: die Bühne in den Blick holen
    const st = document.getElementById("gsstage");
    if (st) {
      const r = st.getBoundingClientRect();
      if (r.top < 0 || r.bottom > innerHeight) st.scrollIntoView({block: "nearest", behavior: skiLeise() ? "auto" : "smooth"});
    }
  }
}
function skiHebe(passen) {
  const S = SKI;
  if (!S) return;
  document.querySelectorAll("#skiabl .skiab").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.i === S.sel)));
  skiHebeKarte(passen);
  const s = S.sel >= 0 ? S.A.abfahrten[S.sel] : null,
    k = document.getElementById("skikarte"),
    k0 = document.getElementById("skikarte0"),
    hud = document.getElementById("gshud");
  if (k && k0) {
    k.hidden = !s;
    k0.hidden = !!s;
    if (s) k.innerHTML = skiKarteHtml(s);
  }
  if (hud) {
    hud.hidden = !s;
    hud.innerHTML = s ? `<span><i>Abfahrt</i> <b>${s.nr}</b>${skiAbName(s) ? ` <b class="skihudn" translate="no">${esc(skiAbName(s))}</b>` : ""}</span><span><i>Geschwindigkeit</i> <b>${fmtTempo(s.vMaxKmh, {d: 0})}</b></span><span><i>Gefälle</i> <b>${fmtPct(s.gefMaxPct)}</b></span>` : "";
  }
  const g = window.GS_STAGE;
  if (g && g.setUebersicht) g.setUebersicht({sel: s ? [s.a, s.e] : null});
  else if (g) g.redraw();
}
/* Tipp ins Bild: hit = {nr, i, d} der Abfahrt unter dem Finger oder null (Wahl aufheben) */
function skiTipp(hit) {
  const S = SKI;
  if (!S) return;
  const neu = hit && hit.nr ? hit.nr - 1 : -1;
  if (neu === S.sel) return;
  S.sel = neu;
  skiHebe(true);
}
/* Wertekarte der gewählten Abfahrt: Werte und Höhenprofil (nach der gewählten Färbung) */
function skiKarteHtml(s) {
  const dl = (l, v) => `<div class="skikr"><dt>${l}</dt><dd>${v}</dd></div>`;
  return `<div class="skikh"><span class="skikn" aria-hidden="true">${s.nr}</span><b>Abfahrt ${s.nr}</b>${skiNameHtml(s)}<span class="skikz">${gsUhr(s.t0)}</span>${skiStufeAb(s)}<button type="button" class="skikx" id="skikx" aria-label="Auswahl aufheben" title="Auswahl aufheben">${sbIcon("x")}</button></div>
    <dl class="skikdl">${dl("Geschwindigkeit", `Ø ${fmtTempo(s.vAvgKmh, {d: 0})} · max. ${fmtTempo(s.vMaxKmh, {d: 0})}`)}${dl("Höhe", `${fmtHm(s.hStart)} → ${fmtHm(s.hEnde)} <small>(${fmtAb(s.verlustM)})</small>`)}${dl(
    "Gefälle",
    `Ø ${fmtPct(s.gefMittelPct)} (${skiGrad(s.gefMittelGrad)}) · max. ${fmtPct(s.gefMaxPct)}`
  )}${s.osm && s.osm.stufe >= 0 ? dl("Gefälle-Farbe", skiStufeHtml(s.stufe)) : ""}${dl("Länge", fmtKm(s.streckeM / 1000))}${dl("Dauer", fmtDauer(s.dauerS))}</dl>
    <div class="skikprof" id="skikprof" role="img" aria-label="Höhenprofil der Abfahrt">${skiProfilAb(s)}<span class="skikpa">${fmtHm(s.hStart)}</span><span class="skikpb">${fmtHm(s.hEnde)}</span></div>`;
}
/* Höhenprofil einer Abfahrt (SVG, x = Strecke, Farbe nach der gewählten Färbung) */
function skiProfilAb(s) {
  const S = SKI,
    A = S.A,
    sp = S.spur,
    cols = SkiRechnung.profil(A, s.a, s.e, 110),
    W = 300,
    H = 64,
    pad = 5;
  let mn = 1e9,
    mx = -1e9;
  for (const c of cols) {
    mn = Math.min(mn, c.lo);
    mx = Math.max(mx, c.hi);
  }
  const L0 = Math.max(1, A.cum[s.e] - A.cum[s.a]),
    rg = Math.max(10, mx - mn),
    pts = cols.map(c => [((A.cum[c.i] - A.cum[s.a]) / L0) * W, H - pad - (((c.lo + c.hi) / 2 - mn) / rg) * (H - 2 * pad), sp.cls[c.i]]);
  if (pts.length < 2) return "";
  let svg = `<path class="skifa2" d="M${pts[0][0].toFixed(1)},${H} L${pts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")} L${pts[pts.length - 1][0].toFixed(1)},${H}Z"/>`;
  let k = 0;
  while (k < pts.length - 1) {
    const c = pts[k][2];
    let j = k;
    while (j + 1 < pts.length - 1 && pts[j + 1][2] === c) j++;
    svg += `<path class="skil" stroke="${sp.farben[c]}" stroke-width="3" d="M${pts.slice(k, j + 2).map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")}"/>`;
    k = j + 1;
  }
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" focusable="false" aria-hidden="true">${svg}</svg>`;
}

/* ---------- Höhenprofil des Tages ---------- */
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
  e.innerHTML = svg;
  $("#gsaxhi").textContent = fmtHm(mx);
  $("#gsaxlo").textContent = fmtHm(mn);
  $("#gsaxt0").textContent = gsUhr(S.t0);
  $("#gsaxt1").textContent = gsUhr(S.t1);
}

/* ---------- Marken im Bild: Start- und Zielnummern der Abfahrten, Lifte mit Stationen und Nummer ----------
   Wird von der 3D-Ansicht nach den Linien aufgerufen (hooks.zeichne). Kollisionsarm: jede Marke sucht einen freien Platz im Ring um ihren Punkt; die gewählte Abfahrt wird immer gezeichnet,
   alles andere nur, wo Platz ist (zuerst Starts, dann Lifte, zuletzt Ziele). Verdeckte Punkte (hinter dem Gelände) sind abgeblendet. */
const SKI_OFFS = [[0, 0], [0, -15], [15, 0], [-15, 0], [0, 15], [11, -11], [-11, -11], [11, 11], [-11, 11], [0, -26], [26, 0], [-26, 0], [0, 26]];
function skiMarken(o, api) {
  const S = SKI;
  if (!S) return;
  const A = S.A,
    sel = S.sel,
    nacht = api.dunkel,
    ink = nacht ? "#f2f5f9" : "#16202b",
    papier = nacht ? "#16202b" : "#ffffff",
    bel = [],
    gez = [];
  const frei = (x, y, r) => x > r && y > r && x < api.W - r && y < api.H - r && bel.every(b => Math.hypot(b.x - x, b.y - y) >= b.r + r + 1);
  const platz = (p, r, pflicht) => {
    for (const [dx, dy] of SKI_OFFS) {
      const x = p[0] + dx,
        y = p[1] + dy;
      if (frei(x, y, r)) return [x, y];
    }
    return pflicht ? [p[0], p[1]] : null;
  };
  o.save();
  o.font = "700 11px system-ui, -apple-system, 'Segoe UI', sans-serif";
  o.textAlign = "center";
  o.textBaseline = "middle";
  // Stationen der Lifte (kleine Punkte, ohne Kollisionsprüfung): Tal gefüllt, Berg hohl
  for (const g of A.liftGruppen) {
    const l = g.erste,
      lo = A.alt[l.a] <= A.alt[l.e] ? [l.a, l.e] : [l.e, l.a],
      dim = sel >= 0 ? 0.6 : 1;
    [[lo[0], true], [lo[1], false]].forEach(([i, tal]) => {
      const p = api.pt(i);
      if (!p) return;
      o.globalAlpha = (api.sichtbar(i) ? 1 : 0.5) * dim;
      o.beginPath();
      o.arc(p[0], p[1], SKI_MARK.stat, 0, 7);
      o.fillStyle = tal ? ink : papier;
      o.fill();
      o.lineWidth = 2;
      o.strokeStyle = tal ? papier : ink;
      o.stroke();
      gez.push({art: tal ? "tal" : "berg", nr: g.nr, x: p[0], y: p[1], r: SKI_MARK.stat});
    });
  }
  const zeichneKreis = (p, r, text, fuell, rand, schrift, alpha, art, nr) => {
    o.globalAlpha = alpha;
    o.beginPath();
    o.arc(p[0], p[1], r, 0, 7);
    o.fillStyle = fuell;
    o.fill();
    o.lineWidth = 2;
    o.strokeStyle = rand;
    o.stroke();
    o.fillStyle = schrift;
    o.fillText(text, p[0], p[1] + 0.5);
    bel.push({x: p[0], y: p[1], r});
    gez.push({art, nr, x: p[0], y: p[1], r});
  };
  const zeichneKapsel = (p, text, alpha, nr, w) => {
    o.globalAlpha = alpha;
    o.beginPath();
    if (o.roundRect) o.roundRect(p[0] - w / 2, p[1] - 8, w, 16, 8);
    else o.rect(p[0] - w / 2, p[1] - 8, w, 16);
    o.fillStyle = nacht ? "#dfe4ec" : "#323a47";
    o.fill();
    o.lineWidth = 2;
    o.strokeStyle = nacht ? "#16202b" : "#ffffff";
    o.stroke();
    o.fillStyle = nacht ? "#16202b" : "#ffffff";
    o.fillText(text, p[0], p[1] + 0.5);
    bel.push({x: p[0], y: p[1], r: Math.max(w / 2, 9)});
    gez.push({art: "lift", nr, x: p[0], y: p[1], r: w / 2});
  };
  const farbeKreis = (s, ziel) => {
    const gew = sel === s.nr - 1;
    if (gew) return ziel ? ["#fff3b0", "#16202b", "#16202b"] : ["#ffd400", "#16202b", "#16202b"];
    const pf = s.osm && s.osm.stufe >= 0 ? SkiRechnung.FARBEN_GEF[s.osm.stufe] : null; // Rand in der Farbe der Piste (OpenStreetMap), sonst hell bzw. dunkel
    return ziel ? [papier, pf || ink, ink] : [ink, pf || papier, papier];
  };
  const abfahrt = (s, ziel) => {
    const i = ziel ? s.e : s.a,
      p0 = api.pt(i);
    if (!p0) return;
    const gew = sel === s.nr - 1,
      r = ziel ? SKI_MARK.ring : SKI_MARK.kreis,
      p = platz(p0, r, gew);
    if (!p) return;
    const [fu, ra, sc] = farbeKreis(s, ziel);
    zeichneKreis(p, r, String(s.nr), fu, ra, sc, (api.sichtbar(i) ? 1 : 0.5) * (sel >= 0 && !gew ? 0.7 : 1), ziel ? "ziel" : "start", s.nr);
    // Name der gewählten Abfahrt neben dem Start (nur dort, sonst wird das Bild unruhig)
    const nm = !ziel && gew ? skiAbName(s) : "";
    if (nm) {
      const t = skiKurz(nm, 26),
        w = o.measureText(t).width + 12;
      o.globalAlpha = 1;
      o.beginPath();
      const lx = p[0] + r + 4 + w > api.W - 2 ? p[0] - r - 4 - w : p[0] + r + 4;
      if (o.roundRect) o.roundRect(lx, p[1] - 9, w, 18, 9);
      else o.rect(lx, p[1] - 9, w, 18);
      o.fillStyle = papier;
      o.fill();
      o.lineWidth = 1.5;
      o.strokeStyle = s.osm && s.osm.stufe >= 0 ? SkiRechnung.FARBEN_GEF[s.osm.stufe] : ink;
      o.stroke();
      o.fillStyle = ink;
      o.textAlign = "left";
      o.fillText(t, lx + 6, p[1] + 0.5);
      o.textAlign = "center";
    }
  };
  // 1. die gewählte Abfahrt (immer), 2. Starts, 3. Lifte, 4. Ziele
  if (sel >= 0) {
    abfahrt(A.abfahrten[sel], false);
    abfahrt(A.abfahrten[sel], true);
  }
  for (const s of A.abfahrten) if (s.nr - 1 !== sel) abfahrt(s, false);
  for (const g of A.liftGruppen) {
    const l = g.erste,
      i = (l.a + l.e) >> 1,
      p0 = api.pt(i);
    if (!p0) continue;
    const nm = g.osm && g.osm.name ? skiKurz(g.osm.name, 16) : "",
      text = nm ? `L${g.nr} ${nm}` : `L${g.nr}`,
      w = o.measureText(text).width + 8,
      p = platz(p0, Math.max(10, w / 2), false);
    if (p) zeichneKapsel(p, text, (api.sichtbar(i) ? 1 : 0.5) * (sel >= 0 ? 0.7 : 1), g.nr, w);
  }
  for (const s of A.abfahrten) if (s.nr - 1 !== sel) abfahrt(s, true);
  o.restore();
  S.marken = gez;
}

/* ---------- 3D (Bausteine der Flug-Seite: GsTerrain3D, GsView3D, AnsichtVollbild) ---------- */
function skiStage() {
  const S = SKI,
    A = S.A,
    box = $("#gs3d"),
    st = $("#gsstage"),
    ov = $("#gsov"),
    msg = $("#gsmsg");
  let inst = null,
    gl = $("#gsgl"),
    glBenutzt = false;
  const sumo = {takeoffIdx: A.startIdx, landingIdx: A.endeIdx},
    hooks = {
      spur: S.spur,
      zeichne: skiMarken,
      onTap: hit => skiTipp(hit),
      style: skiLookWert() === "sat" ? "sat" : "map",
      // Ansicht am Boden: Spur auf dem Schnee, Lifte am Seil, Kamera über dem Gelände mit freier Sicht, Winterdarstellung (Schnee oder Karte, bei dunklem Modus Nacht)
      boden: {
        art: A.kindIdx,
        nr: A.abNr,
        ueberhoehung: 1.3,
        dunkel: () => S.dunkel,
        get look() {
          return skiLookWert();
        },
      },
    };
  const melde = (text, retry) => {
    msg.hidden = !text;
    msg.innerHTML = text ? `<span>${text}</span>${retry ? '<button type="button" class="btn alt sm" id="gsretry">Noch einmal versuchen</button>' : ""}` : "";
    if (retry && $("#gsretry")) $("#gsretry").onclick = () => starteGelaende();
  };
  const exag = () => {
    const ok = !!inst && inst.kind === "terrain";
    $("#gsexup").hidden = $("#gsexdn").hidden = !ok;
  };
  const uebernehmen = neu => {
    if (inst) {
      try {
        inst.destroy();
      } catch (e) {
        /* egal */
      }
    }
    inst = neu;
    GS_STAGE = inst;
    window.GS_STAGE = inst;
    exag();
    st.dataset.ansicht = inst.kind === "terrain" ? "gelaende" : "einfach";
    skiQuelle(inst);
    inst.setStartansicht(S.start);
    inst.setUebersicht({sel: S.sel >= 0 ? [A.abfahrten[S.sel].a, A.abfahrten[S.sel].e] : null, fliegen: false});
    if (inst.kind === "terrain") $("#skilook").disabled = false;
    else $("#skilook").disabled = true; // Schnee, Kartenbild oder Satellit gibt es nur mit Gelände
  };
  const einfach = (grund, retry) => {
    gl.hidden = true;
    const v = new GsView3D(ov, A.fixes, A.vz, sumo, hooks);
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
    const g = new GsTerrain3D(gl, ov, A.fixes, A.vz, sumo, {
      ...hooks,
      onReady: texOk => {
        fertig = true;
        uebernehmen(g);
        if (texOk) melde("", false);
        else if (skiLookWert() === "sat") {
          // Satellitenbild nicht erreichbar: ehrlich melden und mit dem Kartenbild weitermachen (die gespeicherte Wahl bleibt)
          melde("Das Satellitenbild ist nicht erreichbar. Es gilt das Kartenbild.", false);
          skiSatZurueck(g);
        } else melde("Das Kartenbild ist nicht erreichbar. Das Gelände wird ohne Karte gezeigt.", false);
        g.now();
      },
      onStyleFail: st => {
        if (st !== "sat") return melde("Das Kartenbild ist nicht erreichbar. Das Gelände wird ohne Karte gezeigt.", false);
        melde("Das Satellitenbild ist nicht erreichbar. Es gilt das Kartenbild.", false);
        skiSatZurueck(g);
      },
      onFail: e => {
        if (fertig) return;
        console.warn("Gelände:", e && e.message);
        g.destroy();
        einfach("Die Höhendaten sind nicht erreichbar. Es gilt die einfache Ansicht ohne Gelände.", true);
      },
    });
    GS_STAGE = g;
  }
  starteGelaende();

  $("#gszoomin").onclick = () => inst && inst.zoomBy(1.3);
  $("#gszoomout").onclick = () => inst && inst.zoomBy(1 / 1.3);
  $("#gsreset").onclick = () => inst && inst.resetView();
  $("#gsexup").onclick = () => inst && inst.exaggerate && inst.exaggerate(1.3);
  $("#gsexdn").onclick = () => inst && inst.exaggerate && inst.exaggerate(1 / 1.3);
  /* Vollbild (Baustein AnsichtVollbild): Fullscreen-API, sonst fixierte Ebene; die Bedienung liegt im Vollbild über dem Bild und blendet sich aus */
  const fsb = $("#gsfs");
  const voll = AnsichtVollbild({
    box,
    stage: st,
    ctl: [$("#gsctl"), $("#gstools")],
    cls: "gsfull",
    htmlCls: "gsfs",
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
    const k = e.key,
      m = {ArrowLeft: [-0.12, 0], ArrowRight: [0.12, 0], ArrowUp: [0, -0.06], ArrowDown: [0, 0.06]}[k];
    if (m) return (e.preventDefault(), inst.turn(m[0], m[1]));
    if (k === "+" || k === "=") return (e.preventDefault(), inst.zoomBy(1.2));
    if (k === "-" || k === "_") return (e.preventDefault(), inst.zoomBy(1 / 1.2));
    if (k === "Home") return (e.preventDefault(), inst.resetView());
  });
  if (window.ResizeObserver) {
    let fr = 0;
    new ResizeObserver(() => {
      cancelAnimationFrame(fr);
      fr = requestAnimationFrame(() => inst && !inst.isDead() && st.isConnected && inst.resize());
    }).observe(st);
  }
  // Wechsel zwischen hellem und dunklem Modus: Lifte und Marken in der passenden Farbe
  if (window.matchMedia) {
    const mq = matchMedia("(prefers-color-scheme: dark)"),
      wechsel = () => {
        if (SKI !== S) return mq.removeEventListener("change", wechsel);
        S.dunkel = skiDunkel();
        S.spur = SkiRechnung.spur(A, S.modus, S.dunkel);
        skiFarbe(S.modus);
      };
    mq.addEventListener("change", wechsel);
  }
}

/* ---------- Bedienung ---------- */
function skiBedienung() {
  const S = SKI;
  $("#skimodus").addEventListener("click", e => {
    const b = e.target.closest(".skimb");
    if (b) skiFarbe(b.dataset.m);
  });
  const lk = document.getElementById("skilook");
  lk.value = skiLookWert();
  lk.onchange = () => {
    gsLsSet("skilook", lk.value);
    const g = window.GS_STAGE;
    if (g && g.setLook) g.setLook(lk.value);
    if (g && g.setStyle) Promise.resolve(g.setStyle(lk.value === "sat" ? "sat" : "map")).then(() => skiQuelle(g)); // Kartenstil folgt dem Look, Quelle wird nachgezogen
  };
  $("#skiall").onclick = () => {
    S.sel = -1;
    skiHebe(true);
    if (window.GS_STAGE) window.GS_STAGE.resetView();
  };
  $("#gsbody").addEventListener("click", e => {
    const b = e.target.closest(".skiab");
    if (b) return skiWaehle(+b.dataset.i, "liste");
    if (e.target.closest("#skikx")) {
      S.sel = -1;
      skiHebe(true);
      return;
    }
    const li = e.target.closest(".skili");
    if (li) {
      // ein Lift: die Kamera fliegt hin, die Karte zeigt ihn
      const l = S.A.lifte[+li.dataset.i],
        g = window.GS_STAGE;
      if (g && g.fliegeZu && g.ansichtFuer) g.fliegeZu(g.ansichtFuer([l.a, l.e]), 700);
      if (map) map.fitBounds(L.latLngBounds([[S.A.fixes[l.a].lat, S.A.fixes[l.a].lon], [S.A.fixes[l.e].lat, S.A.fixes[l.e].lon]]).pad(0.3), {maxZoom: 17});
      const st = document.getElementById("gsstage");
      if (st) {
        const r = st.getBoundingClientRect();
        if (r.top < 0 || r.bottom > innerHeight) st.scrollIntoView({block: "nearest", behavior: skiLeise() ? "auto" : "smooth"});
      }
    }
  });
}
