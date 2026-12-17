/* =====================  3.112.0 Touren: Seite „Tagesübersicht“ (#/tour/<id>/uebersicht) für Wandern, Rad und andere Touren  =====================
   Gilt für alle Touren mit Strecke außer Skitagen (eigene Ansicht „Ski“) und Gleitschirmflügen (eigene Ansicht „Flug“) und nur mit Zeit und Höhe in der Strecke. Die Tourseite (#/tour/<id>) bekommt bei solchen Touren die
   Einstiegskarte „Tagesübersicht“ (waEintragHtml, aufgerufen in 03-tour.js); die Unterseite lädt die Strecke in voller Auflösung (GET /api/tours/<id>/flug-gpx, app/flug.py, ohne Prüfung der Sportart) und rechnet im Browser
   (js/80-wander-rechnung.js). Aufbau von oben nach unten: Kennzahlen (ab 3.115.1 nur Etappen, Pausen, Höchste Geschwindigkeit; der Rest steht in der Tourbilanz) · Tagesübersicht (3D-Gelände im Sommer-
   oder Winterlook, die Spur als Linie mit Schatten, Färben nach Tempo, Steigung, Höhe oder Tageszeit mit Legende, Etappen als Nummernmarken, Gipfel, Pausen; darunter die Wertekarte der gewählten Etappe mit Höhenprofil) ·
   Etappen (Liste in der Reihenfolge der Tour, bei Mehrtagestouren je Tag, mit Balken; Antippen hebt hervor und die Kamera fliegt hin) · Höhenprofil · Tourbilanz. Die Bühne (3D, Zoom, Vollbild) nutzt dieselben Bausteine wie die
   Seiten „Flug“ und „Ski“ (GsTerrain3D / GsView3D, AnsichtVollbild); ohne WebGL gilt die einfache Ansicht. Leitfaden Regel 42. Alles Ausgewertete ist eine Schätzung aus den GPS-Daten. */
const waIstTour = t => !!t && +t.km > 0 && !(typeof skiIstSki === "function" && skiIstSki(t)) && !(typeof gsIstFlug === "function" && gsIstFlug(t));
Object.assign(TL_ICON, {
  waet: '<path d="M4 20V5M4 5h11l-2 3.500 2 3.500H4"/><path d="M14 20l3-4 3 4"/>',
});
const WA_KEINE = {
  "keine-zeit": "Die Strecke dieser Tour hat keine Zeitangaben. Ohne Zeit lässt sich die Tour nicht auswerten.",
  "keine-hoehe": "Die Strecke dieser Tour hat keine Höhenangaben. Ohne Höhe lässt sich die Tour nicht auswerten.",
  "zu-wenig": "Die Strecke dieser Tour hat zu wenige Punkte für eine Tagesübersicht.",
  "zu-kurz": "Die Aufzeichnung ist zu kurz für eine Tagesübersicht.",
  keine: "Für diese Tour liegt keine Strecke vor.",
};
const WA_MODI = [
  ["tempo", "Tempo"],
  ["steigung", "Steigung"],
  ["hoehe", "Höhe"],
  ["zeit", "Tageszeit"],
];
const WA_STEIG = ["steil bergab", "bergab", "flach", "bergauf", "steil bergauf"];
const WA_ENDE = {pause: "Pause", gipfel: "Gipfel", wende: "Wendepunkt", tag: "Tagesende", ziel: "Ziel"};
const WA_LOOKS = [
  ["sommer", "Sommer"],
  ["schnee", "Winter"],
  ["karte", "Kartenbild"],
];
const WA_HINT = "Ziehen dreht, zwei Finger oder das Mausrad zoomen. Eine Etappe antippen hebt sie hervor, ein Doppeltipp setzt die Ansicht zurück.";
const WA_MARK = {kreis: 8, ring: 7, gipfel: 7};

/* Einstiegskarte auf der Tourseite: kein Laden der Daten, nur der Weg zur Unterseite (ab 3.115.0 ohne Zweitknopf; die 3D-Strecke liegt nur im Menü „Ansehen“, dort steht auch dieser Eintrag) */
function waEintragHtml(t) {
  if (!waIstTour(t)) return "";
  const id = encodeURIComponent(String(t.id)),
    sym = (typeof symSvg === "function" && symSvg("sp:" + sNorm(String(t.sport || "").split(/[,;|+]/)[0].trim()), 26, "ic ics")) || symHtml("sp:hike", 26);
  return `<section class="gsein waein" id="waein" aria-labelledby="waeh"><span class="gseic">${sym}</span><div class="gseb"><h2 class="gseh" id="waeh">Tagesübersicht</h2>
    <p class="gset">Etappen, Pausen, Geschwindigkeit, Steigung und Gelände in 3D dieser Tour</p></div><a class="btn alt gsego" id="wago" href="#/tour/${id}/uebersicht">Tagesübersicht ansehen ›</a></section>`;
}

let WA = null; // Zustand der geöffneten Seite: {A, t, modus, sel, spur, start, marken, ...}
async function waLade(id) {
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
    throw new Error(m || "Die Tourdaten konnten nicht geladen werden.");
  }
  return {text: await r.text(), quelle: r.headers.get("X-Flug-Quelle") || ""};
}

VIEWS.tourwander = async id => {
  gsAufraeumen();
  WA = null;
  const t = BY[id];
  if (!t) throw notFound("Tour", "#/tours", "Alle Touren");
  const tok = window._rt,
    zurueck = `#/tour/${encodeURIComponent(String(t.id))}`;
  $("#main").innerHTML =
    `<div class="row"><a class="back" id="gsback" href="${zurueck}">‹ Zurück zur Tour</a></div>
   <div class="tlsubhead"><span class="tlsubeb">Tagesübersicht</span><h1 class="tlsubt">${esc(t.name)}</h1>
   <p class="tlsubfig"><span class="tag" data-c="${sCol(t.sport)}">${sName(t.sport)}</span> <span>${fmtDatum(t.date)}</span></p></div>
   <p class="mut tlload" id="gsload" role="status">Tour wird geladen …</p><div id="gsbody" class="gsbody" hidden></div>`;
  waStile($("#main"));
  const stopp = (titel, text, extra = "") => {
    $("#gsload").hidden = true;
    $("#gsbody").hidden = false;
    $("#gsbody").innerHTML = `<div class="empty gskeine" id="gskeine" role="status"><h2>${titel}</h2><p class="mut">${text}</p>${extra}<p><a class="btn alt" href="${zurueck}">‹ Zurück zur Tour</a></p></div>`;
  };
  if (typeof skiIstSki === "function" && skiIstSki(t)) return stopp("Keine Tagesübersicht", "Für Skitage gibt es die Ansicht „Ski“ auf der Tourseite.");
  if (typeof gsIstFlug === "function" && gsIstFlug(t)) return stopp("Keine Tagesübersicht", "Für Gleitschirmflüge gibt es die Ansicht „Flug“ auf der Tourseite.");
  const geladen = await waLade(t.id);
  if (tok !== window._rt) return;
  let p = null,
    pr;
  if (geladen.keine) pr = {ok: false, grund: "keine"};
  else {
    p = WanderRechnung.parseGpx(geladen.text);
    pr = WanderRechnung.pruefe(p);
  }
  if (!pr.ok) return stopp("Keine Tourdaten", WA_KEINE[pr.grund] || WA_KEINE.keine);
  const a = WanderRechnung.analyze(p.fixes);
  if (tok !== window._rt) return;
  waBauen(t, a, geladen.quelle);
};

/* ---------- Bausteine der Seite ---------- */
const waDunkel = () => !!(window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches);
const waLeise = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
const waZahl = v => fmtZahl(v, Number.isInteger(v) ? 0 : 1);
/* Sommer oder Winter nach Datum und Halbkugel der Tour (November bis März im Norden Winter) */
function waStandardLook(t, A) {
  const m = +String((t && t.date) || "").slice(5, 7) || new Date().getMonth() + 1,
    sued = A && A.fixes[A.startIdx].lat < 0,
    winter = m >= 11 || m <= 3;
  return winter !== !!sued ? "schnee" : "sommer";
}
const waLook = (t, A) => {
  const g = gsLs("wanderlook");
  return WA_LOOKS.some(l => l[0] === g) ? g : waStandardLook(t, A);
};
const waUhrTag = (A, ms) => (A.tage.length > 1 ? `${fmtTagKurz(new Date(ms))}, ${gsUhr(ms)}` : gsUhr(ms));
const waFarbSym = (f, cls = "waswt") => `<i class="${cls}" data-c="${f}" aria-hidden="true"></i>`;

/* Beschriftung der Stufen einer Färbung */
function waStufeText(modus, L, k, n) {
  const von = L.von,
    bis = L.bis;
  if (modus === "tempo") return von == null ? `unter ${waZahl(bis)} km/h` : bis == null ? `ab ${waZahl(von)} km/h` : `${waZahl(von)} bis ${waZahl(bis)} km/h`;
  if (modus === "hoehe") return von == null ? `unter ${fmtZahl(bis, 0)} m` : bis == null ? `ab ${fmtZahl(von, 0)} m` : `${fmtZahl(von, 0)} bis ${fmtZahl(bis, 0)} m`;
  return von == null ? `unter ${fmtPct(bis)}` : bis == null ? `ab ${fmtPct(von)}` : `${fmtPct(von)} bis ${fmtPct(bis)}`;
}
function waLegendeHtml(modus, S) {
  const A = S.A,
    R = WanderRechnung;
  let li = "";
  if (modus === "zeit") {
    const t0 = A.tAkt[A.startIdx],
      dt = Math.max(1, A.tAkt[A.endeIdx] - t0);
    li = R.FARBEN.zeit
      .map((c, i) => {
        const ziel = t0 + (dt * i) / 5;
        let j = A.startIdx;
        while (j < A.endeIdx && A.tAkt[j] < ziel) j++;
        return `<li>${waFarbSym(c, "waswt waswz")}<span class="walt"><small>${waUhrTag(A, A.t[j])}</small></span></li>`;
      })
      .join("");
  } else {
    li = R.stufenListe(A, modus)
      .map(L => {
        const nm = modus === "steigung" ? `<b>${WA_STEIG[L.k]}</b> ` : "";
        return `<li>${waFarbSym(L.farbe, "waswt waswb" + L.k)}<span class="walt">${nm}<small>${waStufeText(modus, L)}</small></span></li>`;
      })
      .join("");
  }
  li += `<li><i class="wamk wamk1" aria-hidden="true"></i><span class="walt"><small>Start einer Etappe</small></span><i class="wamk wamk2" aria-hidden="true"></i><span class="walt"><small>Ende einer Etappe</small></span></li>`;
  li += `<li><i class="wamk wamk3" aria-hidden="true"></i><span class="walt"><small>Höchster Punkt</small></span><i class="wamk wamk4" aria-hidden="true"></i><span class="walt"><small>Pause</small></span></li>`;
  return li;
}
const waModusHtml = () =>
  `<div class="wamodus" id="wamodus" role="group" aria-label="Färben nach"><span class="waml">Färben nach</span>${WA_MODI.map(([k, l]) => `<button type="button" class="gstb wamb" data-m="${k}" aria-pressed="false">${l}</button>`).join("")}</div>`;
const waLookHtml = () => `<label class="gsol walook"><span>Darstellung</span><select id="walook">${WA_LOOKS.map(([k, l]) => `<option value="${k}">${l}</option>`).join("")}</select></label>`;

/* CSS-Werte aus data-Attributen setzen (die Seite hat keine Inline-Stile; die Content-Security-Policy erlaubt das Setzen über das Objektmodell) */
function waStile(root) {
  root.querySelectorAll("[data-c]").forEach(e => e.style.setProperty("--c", e.dataset.c));
  root.querySelectorAll("[data-f]").forEach(e => e.style.setProperty("--f", e.dataset.f));
  root.querySelectorAll("[data-x]").forEach(e => {
    e.style.left = e.dataset.x + "%";
    if (e.dataset.y) e.style.top = e.dataset.y + "%";
  });
  root.querySelectorAll("[data-b]").forEach(e => {
    e.style.left = e.dataset.b + "%";
    e.style.width = e.dataset.w + "%";
  });
}

/* Farbe des Balkens einer Etappe: Klasse ihres Mittelwerts in der gewählten Färbung */
function waBalkenFarbe(e, modus, A) {
  const R = WanderRechnung,
    K = R.FARBEN[modus],
    st = (v, s) => {
      let k = 0;
      while (k < s.length && v >= s[k]) k++;
      return K[k];
    };
  if (modus === "tempo") return st(e.vAvgKmh, A.skalen.tempo);
  if (modus === "steigung") return st(e.streckeM > 0 ? ((e.hEnde - e.hStart) / e.streckeM) * 100 : 0, A.skalen.steig);
  if (modus === "hoehe") return st((e.hMin + e.hMax) / 2, A.skalen.hoehe);
  const t0 = A.tAkt[A.startIdx],
    dt = Math.max(1, A.tAkt[A.endeIdx] - t0);
  return K[Math.max(0, Math.min(4, Math.floor(((A.tAkt[(e.a + e.e) >> 1] - t0) / dt) * 5)))];
}

function waBauen(t, A, quelle) {
  const R = WanderRechnung,
    S = A.summary,
    fixes = A.fixes,
    sec = (id, icon, title, badge, body, def = true) => tlSecHtml({id: "wa" + id, key: "wa_" + id, icon, title, badge, body, def});
  const t0 = A.t[A.startIdx],
    t1 = A.t[A.endeIdx];
  const fig = (v, u, l) => `<div class="fig"><div class="v">${v}${u ? `<span class="u">${u}</span>` : ""}</div><div class="l">${l}</div></div>`;
  /* 3.115.1: Kopf wie im Tourentagebuch: Etappen, Pausen, Höchste Geschwindigkeit; Strecke, Aufstieg, Abstieg, Dauer, Bewegungszeit, Höchster Punkt und Ø Tempo stehen in der Tourbilanz (und auf der Tourseite) */
  const figs = `<div class="figs sm gsfigs wafigs" id="wafigs">${fig(fmtZahl(S.etappenAnzahl, 0), "", "Etappen")}${fig(fmtZahl(S.pausenAnzahl, 0), "", "Pausen")}${fig(fmtZahl(S.vMaxKmh, 1), "km/h", "Höchste Geschwindigkeit")}</div>`;
  const row = (l, v, k = "") => `<div class="gsr"><dt>${l}</dt><dd>${v}${k ? `<small>${k}</small>` : ""}</dd></div>`;

  /* --- Tagesübersicht (Bühne, Färbung, Legende, Wertekarte) --- */
  const stage = `<div class="gs3d wabuehne" id="gs3d"><div class="gsstage" id="gsstage" tabindex="0" role="group" aria-label="Tagesübersicht in 3D" data-ansicht="laedt">
    <canvas class="gsgl" id="gsgl" hidden></canvas><canvas class="gsov" id="gsov"></canvas>
    <div class="gshud wawahl" id="gshud" hidden></div>
    <div class="gstools" id="gstools">${gsKnopf("gszoomin", "Vergrößern", gsIcon(GS_PFAD.plus))}${gsKnopf("gszoomout", "Verkleinern", gsIcon(GS_PFAD.minus))}${gsKnopf("gsreset", "Ansicht zurücksetzen", sbIcon("reload"))}${gsKnopf("gsexup", "Gelände stärker überhöhen", gsIcon(GS_PFAD.hoeher))}${gsKnopf(
      "gsexdn",
      "Gelände weniger überhöhen",
      gsIcon(GS_PFAD.flacher)
    )}${gsKnopf("gsfs", "Vollbild", sbIcon("fs"))}</div>
    <div class="gsmsg" id="gsmsg" role="status" hidden></div><div class="gsattr" id="gsattr"></div></div>
    <div class="gsctl wactl" id="gsctl"><div class="gsopt waopt">${waModusHtml()}${waLookHtml()}</div><ul class="waleg" id="waleg" aria-label="Legende"></ul></div></div>
    <p class="mut gshint" id="gshint"><span>${WA_HINT}</span> <span>${GS_HINT_HOEHE}</span> <button type="button" class="btn alt sm" id="gsdiag" title="Gelände-Diagnose in die Zwischenablage kopieren">Diagnose</button> <button type="button" class="btn alt sm" id="gsgitter" aria-pressed="false" title="Netze, Kanten und Kachelgrenzen im Bild zeigen">Gitter zeigen</button></p>
    <div class="wakarte" id="wakarte" hidden></div><p class="mut wakarte0" id="wakarte0">Eine Etappe antippen zeigt ihre Werte.</p>`;

  /* --- Etappen (Reihenfolge der Tour, Balken nach der Strecke) --- */
  const sMax = Math.max(1, ...A.etappen.map(e => e.streckeM)),
    laengste = A.etappen.reduce((b, e) => (e.streckeM > b.streckeM ? e : b), A.etappen[0]),
    hoechste = A.etappen.find(e => A.summary.hoechstIdx >= e.a && A.summary.hoechstIdx <= e.e);
  let liste = `<ol class="gsthl waetl" id="waetl">`;
  let tagAlt = 0;
  A.etappen.forEach((e, i) => {
    if (A.tage.length > 1 && e.tag !== tagAlt) {
      tagAlt = e.tag;
      const d = A.tage[e.tag - 1];
      liste += `<li class="watagk" id="watagk-${d.nr}"><b>Tag ${d.nr}</b> <span>${fmtDatum(d.t0, {wochentag: true})}</span> <small>${fmtKm(d.streckeM / 1000)} · ${fmtAuf(d.aufM)} · ${fmtAb(d.abM)}</small></li>`;
    }
    const ende = e.ende === "pause" && e.pauseDanachS ? `Pause ${fmtDauer(e.pauseDanachS)}` : WA_ENDE[e.ende] || "";
    liste += `<li><button type="button" class="gsth waet" id="waet-${e.nr}" data-i="${i}" aria-pressed="false" aria-label="Etappe ${e.nr}: hervorheben"><span class="gsthn">${e.nr}</span>
      <span class="gsthm"><b>${gsUhr(e.t0)}</b><span class="gsthv">${fmtKm(e.streckeM / 1000)} · ${fmtAuf(e.aufM)} · ${fmtAb(e.abM)}</span>${laengste === e && A.etappen.length > 2 ? '<span class="gsbest">längste</span>' : ""}${
      hoechste === e && A.etappen.length > 1 ? '<span class="gsbest">Höchster Punkt</span>' : ""
    }</span>
      <span class="watb"><span class="watbar" aria-hidden="true"><i data-f="${(e.streckeM / sMax).toFixed(3)}" data-c="${waBalkenFarbe(e, "tempo", A)}"></i></span><span class="watv">${fmtDauer(e.dauerS)}</span></span>
      <small class="gsths"><span>Ø Tempo ${fmtTempo(e.vAvgKmh, {d: 1})}</span> · <span>Höhe ${fmtHm(e.hStart)} → ${fmtHm(e.hEnde)}</span>${ende ? ` · <span class="waende">${ende}</span>` : ""}</small></button></li>`;
  });
  liste += `</ol>`;

  /* --- Höhenprofil --- */
  const prof = `<div class="gsprof waprof" id="gsprof" role="img" aria-label="Höhenprofil der Tour"><svg id="gsps" viewBox="0 0 1000 150" preserveAspectRatio="none" focusable="false"></svg><div class="wapm" id="wapm"></div>
    <span class="gsax gsax-hi" id="gsaxhi"></span><span class="gsax gsax-lo" id="gsaxlo"></span><span class="gsax gsax-t0" id="gsaxt0"></span><span class="gsax gsax-t1" id="gsaxt1"></span></div>
    <ul class="waleg" id="waleg2" aria-label="Legende"></ul>`;

  /* --- Tourbilanz --- */
  const mehr = A.tage.length > 1;
  const daten =
    `<dl class="gsdl" id="wadaten">` +
    row("Dauer", fmtDauer(S.dauerS), mehr ? `<span>${fmtAnzahl(A.tage.length, "Tag", "Tage")}</span>` : `${gsUhr(t0)} <span>bis</span> ${gsUhr(t1)}`) +
    row("Bewegungszeit", fmtDauer(S.bewegS), "<span>Dauer ohne Halte</span>") +
    row("Pausen", fmtDauer(S.pauseS), `<span>${fmtAnzahl(S.pausenAnzahl, "Pause", "Pausen")}</span>`) +
    row("Etappen", fmtZahl(S.etappenAnzahl, 0)) +
    row("Strecke", fmtKm(S.streckeM / 1000)) +
    row("Aufstieg", fmtHm(S.aufM)) +
    row("Abstieg", fmtHm(S.abM)) +
    row("Höchster Punkt", fmtHm(S.hoechstM)) +
    row("Tiefster Punkt", fmtHm(S.tiefstM)) +
    row("Ø Tempo", fmtTempo(S.vAvgKmh), "<span>Strecke durch Bewegungszeit</span>") +
    row("Höchste Geschwindigkeit", fmtTempo(S.vMaxKmh)) +
    row("Aufzeichnung", `${fmtZahl(fixes.length, 0)} <span>Messpunkte</span>`, `${quelle === "original" ? "<span>Originaldatei</span>" : "<span>gespeicherte Strecke</span>"}${S.mitGeschwindigkeit ? " · <span>mit Geschwindigkeit der Uhr</span>" : ""}`) +
    `</dl>`;
  const hinweise =
    (S.luecken ? '<p class="mut gsnote" id="wanote-luecke">In der Aufzeichnung fehlen Stücke. Dort sind Strecke und Geschwindigkeit nur geschätzt.</p>' : "") +
    '<p class="mut gsnote">Alle Werte sind aus den GPS-Daten berechnet (Schätzung). Eine Pause ist ein Halt von mindestens 10 Minuten; kürzere Halte bleiben in der Etappe, zählen aber nicht zur Bewegungszeit. Weitere Etappen entstehen an Gipfeln und am Wendepunkt einer Tour hin und zurück. Ab 5 Stunden Stillstand beginnt ein neuer Tag.</p>' +
    '<p class="mut gsnote">Es gilt die Höhe aus der Datei (Uhr). Aufstieg und Abstieg zählen Höhenänderungen ab 3 m.</p>';

  $("#gsload").hidden = true;
  const body = $("#gsbody");
  body.hidden = false;
  body.innerHTML =
    figs +
    `<div class="gsgrp">` +
    sec("tag", "gs3d", "Tagesübersicht", "", stage) +
    sec("et", "waet", "Etappen", fmtAnzahl(S.etappenAnzahl, "Etappe", "Etappen"), liste) +
    sec("prof", "prof", "Höhenprofil", fmtKm(S.streckeM / 1000), prof) +
    sec("bilanz", "gswert", "Tourbilanz", "", daten + hinweise, false) +
    `</div>`;
  waStile(body);

  const m0 = gsLs("wafarbe");
  WA = {A, t, t0, t1, modus: R.MODI.includes(m0) ? m0 : "tempo", spur: null, sel: -1, marken: [], start: waStartansicht(A), dunkel: waDunkel(), look: waLook(t, A)};
  WA.spur = R.spur(A, WA.modus);
  waFarbe(WA.modus, true);
  waStage();
  waBedienung();
  waHebe();
}

/* Startansicht: Kamera talwärts vom Tour-Mittel (Ebene durch die Höhen der Etappen: bergab zeigt −(b, c)); bei flachen Touren quer zur Hauptrichtung der Strecke; 49° Blickwinkel, zoom 0 = der ganze Weg füllt das Bild */
function waStartansicht(A) {
  const fx = A.fixes,
    lat0 = fx[A.startIdx].lat,
    lon0 = fx[A.startIdx].lon,
    kx = 111320 * Math.cos((lat0 * Math.PI) / 180),
    ky = 111320,
    P = [];
  let n = 0,
    sx = 0,
    sy = 0,
    sz = 0;
  const schritt = Math.max(1, Math.floor((A.endeIdx - A.startIdx) / 3000));
  for (let i = A.startIdx; i <= A.endeIdx; i += schritt)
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
    let b = 0,
      c = 0;
    if (Math.abs(det) > 1e-6) {
      b = (xz * yy - yz * xy) / det;
      c = (yz * xx - xz * xy) / det;
    }
    if (Math.hypot(b, c) > 0.05) yaw = Math.atan2(-b, c);
    else {
      // flach: quer zur Hauptrichtung der Strecke schauen, Blick möglichst nach Norden
      const ph = 0.5 * Math.atan2(2 * xy, xx - yy);
      let lb = -Math.sin(ph),
        lc = Math.cos(ph);
      if (lc < 0) {
        lb = -lb;
        lc = -lc;
      }
      yaw = Math.atan2(-lb, lc);
    }
  }
  return {yaw, pitch: 0.85, zoom: 0};
}

/* ---------- Farbe ---------- */
function waFarbe(modus, erst) {
  const S = WA;
  if (!S) return;
  S.modus = modus;
  gsLsSet("wafarbe", modus);
  S.spur = WanderRechnung.spur(S.A, modus);
  document.querySelectorAll("#wamodus .wamb").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.m === modus)));
  for (const id of ["waleg", "waleg2"]) {
    const e = document.getElementById(id);
    if (e) {
      e.innerHTML = waLegendeHtml(modus, S);
      waStile(e);
    }
  }
  document.querySelectorAll("#waetl .watbar i").forEach((i, k) => i.style.setProperty("--c", waBalkenFarbe(S.A.etappen[k], modus, S.A)));
  if (!erst) {
    const g = window.GS_STAGE;
    if (g && g.setSpur) g.setSpur(S.spur);
    else if (g) g.redraw();
    waHebe(false);
  }
  waProfil();
}

/* ---------- Auswahl einer Etappe (Liste, Bild) ---------- */
/* i = Index in A.etappen (−1 = keine). aus: "liste" (nochmal antippen hebt die Wahl auf), "bild" */
function waWaehle(i, aus) {
  const S = WA;
  if (!S || i < -1 || i >= S.A.etappen.length) return;
  S.sel = S.sel === i && aus === "liste" ? -1 : i;
  waHebe(true);
  if (S.sel >= 0 && aus === "liste") {
    const st = document.getElementById("gsstage");
    if (st) {
      const r = st.getBoundingClientRect();
      if (r.top < 0 || r.bottom > innerHeight) st.scrollIntoView({block: "nearest", behavior: waLeise() ? "auto" : "smooth"});
    }
  }
}
function waHebe(fliegen) {
  const S = WA;
  if (!S) return;
  document.querySelectorAll("#waetl .waet").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.i === S.sel)));
  const e = S.sel >= 0 ? S.A.etappen[S.sel] : null,
    k = document.getElementById("wakarte"),
    k0 = document.getElementById("wakarte0"),
    hud = document.getElementById("gshud");
  if (k && k0) {
    k.hidden = !e;
    k0.hidden = !!e;
    if (e) {
      k.innerHTML = waKarteHtml(e);
      waStile(k);
    }
  }
  if (hud) {
    hud.hidden = !e;
    hud.innerHTML = e ? `<span><i>Etappe</i> <b>${e.nr}</b></span><span><i>Strecke</i> <b>${fmtKm(e.streckeM / 1000)}</b></span><span><i>Dauer</i> <b>${fmtDauer(e.dauerS)}</b></span>` : "";
  }
  const g = window.GS_STAGE;
  if (g && g.setUebersicht) g.setUebersicht({sel: e ? [e.a, e.e] : null, fliegen: fliegen === false ? false : undefined});
  else if (g) g.redraw();
  waProfil();
}
/* Tipp ins Bild: hit = {nr, i, d} der Etappe unter dem Finger oder null (Wahl aufheben) */
function waTipp(hit) {
  const S = WA;
  if (!S) return;
  const neu = hit && hit.nr ? hit.nr - 1 : -1;
  if (neu === S.sel) return;
  S.sel = neu;
  waHebe(true);
}
const waEndeText = e => (e.ende === "pause" && e.pauseDanachS ? `Pause ${fmtDauer(e.pauseDanachS)}` : WA_ENDE[e.ende] || "");
/* Wertekarte der gewählten Etappe: Werte und Höhenprofil (nach der gewählten Färbung) */
function waKarteHtml(e) {
  const dl = (l, v) => `<div class="wakr"><dt>${l}</dt><dd>${v}</dd></div>`,
    end = waEndeText(e);
  return `<div class="wakh"><span class="wakn" aria-hidden="true">${e.nr}</span><b>Etappe ${e.nr}</b><span class="wakz">${gsUhr(e.t0)}</span>${end ? `<span class="waende">${end}</span>` : ""}<button type="button" class="wakx" id="wakx" aria-label="Auswahl aufheben" title="Auswahl aufheben">${sbIcon("x")}</button></div>
    <dl class="wakdl">${dl("Strecke", fmtKm(e.streckeM / 1000))}${dl("Dauer", `${fmtDauer(e.dauerS)} <small>(Bewegungszeit ${fmtDauer(e.bewegS)})</small>`)}${dl("Aufstieg und Abstieg", `${fmtAuf(e.aufM)} · ${fmtAb(e.abM)}`)}${dl("Höhe", `${fmtHm(e.hStart)} → ${fmtHm(e.hEnde)} <small>(max. ${fmtHm(e.hMax)})</small>`)}${dl(
    "Geschwindigkeit",
    `Ø ${fmtTempo(e.vAvgKmh)} · max. ${fmtTempo(e.vMaxKmh)}`
  )}${dl("Steigung", `max. ${fmtPct(e.steigMaxPct)} bergauf · ${fmtPct(e.gefMaxPct)} bergab`)}</dl>
    <div class="wakprof" id="wakprof" role="img" aria-label="Höhenprofil der Etappe">${waProfilEt(e)}<span class="wakpa">${fmtHm(e.hStart)}</span><span class="wakpb">${fmtHm(e.hEnde)}</span></div>`;
}
/* Höhenprofil einer Etappe (SVG, x = Strecke, Farbe nach der gewählten Färbung) */
function waProfilEt(e) {
  const S = WA,
    A = S.A,
    sp = S.spur,
    cols = WanderRechnung.profil(A, e.a, e.e, 110),
    W = 300,
    H = 64,
    pad = 5;
  let mn = 1e9,
    mx = -1e9;
  for (const c of cols) {
    mn = Math.min(mn, c.lo);
    mx = Math.max(mx, c.hi);
  }
  const L0 = Math.max(1, A.cum[e.e] - A.cum[e.a]),
    rg = Math.max(10, mx - mn),
    pts = cols.map(c => [((A.cum[c.i] - A.cum[e.a]) / L0) * W, H - pad - (((c.lo + c.hi) / 2 - mn) / rg) * (H - 2 * pad), sp.cls[c.i]]);
  if (pts.length < 2) return "";
  let svg = `<path class="wafa2" d="M${pts[0][0].toFixed(1)},${H} L${pts.map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")} L${pts[pts.length - 1][0].toFixed(1)},${H}Z"/>`;
  let k = 0;
  while (k < pts.length - 1) {
    const c = pts[k][2];
    let j = k;
    while (j + 1 < pts.length - 1 && pts[j + 1][2] === c) j++;
    svg += `<path class="wal" stroke="${sp.farben[c]}" stroke-width="3" d="M${pts.slice(k, j + 2).map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")}"/>`;
    k = j + 1;
  }
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" focusable="false" aria-hidden="true">${svg}</svg>`;
}

/* ---------- Höhenprofil der Tour (x = Strecke, Etappen getrennt, gewählte Etappe hinterlegt) ---------- */
function waProfil() {
  const S = WA,
    e = document.getElementById("gsps");
  if (!S || !e) return;
  const A = S.A,
    sp = S.spur,
    i0 = A.startIdx,
    i1 = A.endeIdx,
    L = Math.max(1, A.cum[i1] - A.cum[i0]),
    cols = WanderRechnung.profil(A, i0, i1, 700);
  let mn = 1e9,
    mx = -1e9;
  for (const c of cols) {
    mn = Math.min(mn, c.lo);
    mx = Math.max(mx, c.hi);
  }
  const H = 150,
    pad = 10,
    rg = Math.max(10, mx - mn),
    X = i => ((A.cum[i] - A.cum[i0]) / L) * 1000,
    Y = alt => H - pad - ((alt - mn) / rg) * (H - 2 * pad);
  const pts = cols.map(c => [X(c.i), Y((c.lo + c.hi) / 2), sp.cls[c.i], c.kind]);
  let svg = "";
  if (S.sel >= 0) {
    const s = A.etappen[S.sel];
    svg += `<rect class="wasel" x="${X(s.a).toFixed(1)}" y="0" width="${Math.max(2, X(s.e) - X(s.a)).toFixed(1)}" height="${H}"/>`;
  }
  svg += `<path class="gsfl" d="M${pts[0][0].toFixed(1)},${H} ${pts.map(p => `L${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")} L${pts[pts.length - 1][0].toFixed(1)},${H}Z"/>`;
  for (const s of A.etappen.slice(1)) svg += `<path class="wasep" d="M${X(s.a).toFixed(1)},0 V${H}"/>`;
  let k = 0;
  while (k < pts.length - 1) {
    const c = pts[k][2];
    let j = k;
    while (j + 1 < pts.length - 1 && pts[j + 1][2] === c) j++;
    svg += `<path class="wal${pts[k][3] === 0 ? "" : " wal2"}" stroke="${sp.farben[c]}" stroke-width="${pts[k][3] === 0 ? 3 : 2}" d="M${pts.slice(k, j + 2).map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" L")}"/>`;
    k = j + 1;
  }
  e.innerHTML = svg;
  // Nummern der Etappen und Gipfel über dem Profil (HTML, damit die Schrift nicht gestreckt wird)
  const pm = document.getElementById("wapm");
  if (pm) {
    pm.innerHTML =
      A.etappen.map(s => `<span class="wapn${S.sel === s.nr - 1 ? " wapsel" : ""}" data-x="${(X(s.a) / 10).toFixed(2)}">${s.nr}</span>`).join("") +
      A.gipfel.filter(g => g.hoechst).map(g => `<span class="wapg" data-x="${(X(g.i) / 10).toFixed(2)}" data-y="${((Y(g.h) / H) * 100).toFixed(1)}" title="${fmtHm(g.h)}"></span>`).join("");
    waStile(pm);
  }
  $("#gsaxhi").textContent = fmtHm(mx);
  $("#gsaxlo").textContent = fmtHm(mn);
  $("#gsaxt0").textContent = fmtKm(0);
  $("#gsaxt1").textContent = fmtKm(L / 1000);
}

/* ---------- Marken im Bild: Start und Ende der Etappen, höchster Punkt und Gipfel, Pausen ----------
   Wird von der 3D-Ansicht nach den Linien aufgerufen (hooks.zeichne). Kollisionsarm: jede Marke sucht einen freien Platz im Ring um ihren Punkt; die gewählte Etappe wird immer gezeichnet, alles andere nur, wo Platz ist
   (zuerst Starts, dann Gipfel, Pausen, zuletzt Enden). Das Ende einer Etappe vor einer Pause, einem Gipfel oder einem Wendepunkt bekommt keine eigene Marke: dort beginnt die nächste Etappe. Verdeckte Punkte sind abgeblendet. */
const WA_OFFS = [[0, 0], [0, -15], [15, 0], [-15, 0], [0, 15], [11, -11], [-11, -11], [11, 11], [-11, 11], [0, -26], [26, 0], [-26, 0], [0, 26], [0, -36], [0, 36], [34, -20], [-34, -20], [34, 20], [-34, 20], [0, -48], [0, 48]];
function waMarken(o, api) {
  const S = WA;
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
    for (const [dx, dy] of WA_OFFS) {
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
  const dimm = (i, gew) => (api.sichtbar(i) ? 1 : 0.5) * (sel >= 0 && !gew ? 0.7 : 1);
  const kapsel = (p, text, alpha, art, nr, fuell, schrift, symbol) => {
    const sw = symbol ? 14 : 0,
      w = o.measureText(text).width + 10 + sw;
    o.globalAlpha = alpha;
    o.beginPath();
    if (o.roundRect) o.roundRect(p[0] - w / 2, p[1] - 9, w, 18, 9);
    else o.rect(p[0] - w / 2, p[1] - 9, w, 18);
    o.fillStyle = fuell;
    o.fill();
    o.lineWidth = 2;
    o.strokeStyle = papier;
    o.stroke();
    o.fillStyle = schrift;
    const x0 = p[0] - w / 2 + 5 + sw;
    if (symbol === "pause") {
      o.fillRect(p[0] - w / 2 + 6, p[1] - 4, 2.5, 8);
      o.fillRect(p[0] - w / 2 + 10.5, p[1] - 4, 2.5, 8);
    } else if (symbol === "gipfel") {
      o.beginPath();
      o.moveTo(p[0] - w / 2 + 11, p[1] - 5);
      o.lineTo(p[0] - w / 2 + 16, p[1] + 4);
      o.lineTo(p[0] - w / 2 + 6, p[1] + 4);
      o.closePath();
      o.fill();
    }
    o.textAlign = "left";
    o.fillText(text, x0, p[1] + 0.5);
    o.textAlign = "center";
    bel.push({x: p[0], y: p[1], r: Math.max(w / 2, 9)});
    gez.push({art, nr, x: p[0], y: p[1], r: w / 2});
  };
  const kreis = (p, r, text, fuell, rand, schrift, alpha, art, nr) => {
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
  const farbe = (gew, ziel) => (gew ? (ziel ? ["#fff3b0", "#16202b", "#16202b"] : ["#ffd400", "#16202b", "#16202b"]) : ziel ? [papier, ink, ink] : [ink, papier, papier]);
  const etappe = (e, ziel) => {
    const i = ziel ? e.e : e.a,
      p0 = api.pt(i);
    if (!p0) return;
    const gew = sel === e.nr - 1,
      r = ziel ? WA_MARK.ring : WA_MARK.kreis,
      p = platz(p0, r, gew);
    if (!p) return;
    const [fu, ra, sc] = farbe(gew, ziel);
    kreis(p, r, String(e.nr), fu, ra, sc, dimm(i, gew), ziel ? "ziel" : "start", e.nr);
  };
  // 1. die gewählte Etappe (immer), 2. Starts, 3. Gipfel, 4. Pausen, 5. Enden am Tagesende und am Ziel
  if (sel >= 0) {
    etappe(A.etappen[sel], false);
    etappe(A.etappen[sel], true);
  }
  for (const e of A.etappen) if (e.nr - 1 !== sel) etappe(e, false);
  const gipfelFarbe = nacht ? "#ffd166" : "#b34700";
  for (const g of A.gipfel) {
    const p0 = api.pt(g.i);
    if (!p0) continue;
    const text = g.hoechst ? fmtHm(g.h) : "",
      p = platz(p0, g.hoechst ? 13 : WA_MARK.gipfel, g.hoechst);
    if (!p) continue;
    if (g.hoechst) kapsel(p, text, dimm(g.i, false), "gipfel", 0, gipfelFarbe, nacht ? "#16202b" : "#ffffff", "gipfel");
    else {
      o.globalAlpha = dimm(g.i, false);
      o.beginPath();
      o.moveTo(p[0], p[1] - 8);
      o.lineTo(p[0] + 7.5, p[1] + 5);
      o.lineTo(p[0] - 7.5, p[1] + 5);
      o.closePath();
      o.fillStyle = gipfelFarbe;
      o.fill();
      o.lineWidth = 2;
      o.strokeStyle = papier;
      o.stroke();
      bel.push({x: p[0], y: p[1], r: 8});
      gez.push({art: "nebengipfel", nr: 0, x: p[0], y: p[1], r: 8});
    }
  }
  for (const pa of A.pausen) {
    const i = (pa.a + pa.e) >> 1,
      p0 = api.pt(i);
    if (!p0) continue;
    const p = platz(p0, 13, false);
    if (p) kapsel(p, fmtDauer(pa.dauerS), dimm(i, false), "pause", pa.nr, nacht ? "#dfe4ec" : "#323a47", nacht ? "#16202b" : "#ffffff", "pause");
  }
  for (const e of A.etappen) if (e.nr - 1 !== sel && (e.ende === "tag" || e.ende === "ziel")) etappe(e, true);
  o.restore();
  S.marken = gez;
}

/* ---------- 3D (Bausteine der Flug-Seite: GsTerrain3D, GsView3D, AnsichtVollbild) ---------- */
function waStage() {
  const S = WA,
    A = S.A,
    box = $("#gs3d"),
    st = $("#gsstage"),
    ov = $("#gsov"),
    msg = $("#gsmsg");
  let inst = null,
    gl = $("#gsgl"),
    glBenutzt = false;
  const sumo = {takeoffIdx: A.startIdx, landingIdx: A.endeIdx},
    vz = new Float32Array(A.n),
    hSpanne = A.summary.hoechstM - A.summary.tiefstM,
    hooks = {
      spur: S.spur,
      zeichne: waMarken,
      onTap: hit => waTipp(hit),
      style: "map",
      // Ansicht am Boden: Spur auf dem Boden (Wiese oder Schnee), Kamera über dem Gelände mit freier Sicht, Sommer-, Winterdarstellung oder Karte
      boden: {
        art: A.kindIdx,
        nr: A.etNr,
        ueberhoehung: hSpanne > 1500 ? 1.2 : hSpanne > 400 ? 1.4 : 1.8,
        dunkel: () => S.dunkel,
        get look() {
          return S.look;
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
    $("#gsattr").textContent = inst.kind === "terrain" ? inst.attribution() : "";
    inst.setStartansicht(S.start);
    const e = S.sel >= 0 ? A.etappen[S.sel] : null;
    inst.setUebersicht({sel: e ? [e.a, e.e] : null, fliegen: false});
    $("#walook").disabled = inst.kind !== "terrain"; // Sommer, Winter oder Karte gibt es nur mit Gelände
  };
  const einfach = (grund, retry) => {
    gl.hidden = true;
    const v = new GsView3D(ov, A.fixes, vz, sumo, hooks);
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
    const g = new GsTerrain3D(gl, ov, A.fixes, vz, sumo, {
      ...hooks,
      onReady: texOk => {
        fertig = true;
        uebernehmen(g);
        melde(texOk ? "" : "Das Kartenbild ist nicht erreichbar. Das Gelände wird ohne Karte gezeigt.", false);
        g.now();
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
  // 3.120.2: „Gitter zeigen“: feines Netz bläulich, Umgebung rötlich, Saum violett, Kanten und Kachelgrenzen als Linien (für Bildschirmfotos bei Geländefehlern)
  $("#gsgitter").onclick = () => {
    const an = $("#gsgitter").getAttribute("aria-pressed") !== "true";
    if (!inst || inst.kind !== "terrain" || !inst.setGitter) return melde("Diagnose nicht möglich: das Gelände ist nicht geladen.", false);
    inst.setGitter(an);
    $("#gsgitter").setAttribute("aria-pressed", String(an));
    $("#gsgitter").classList.toggle("on", an);
  };
  // 3.120.1: Gelände-Diagnose (nur Gittergrößen, Stufen und relative Positionen; keine Orte) in die Zwischenablage
  $("#gsdiag").onclick = async () => {
    const t = inst && inst.kind === "terrain" && inst.diagnose ? inst.diagnose() : "";
    if (!t) return melde("Diagnose nicht möglich: das Gelände ist nicht geladen.", false);
    try {
      await navigator.clipboard.writeText(t);
    } catch (e) {
      const ta = document.createElement("textarea");
      ta.value = t;
      ta.style.cssText = "position:fixed;left:-9999px;top:0";
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try {
        ok = document.execCommand("copy");
      } catch (e2) {}
      ta.remove();
      if (!ok) return melde("Kopieren nicht möglich.", false);
    }
    window.GS_DIAG = t; // (Test) zuletzt kopierter Text
    melde("Diagnose kopiert.", false);
    setTimeout(() => msg.textContent.indexOf("Diagnose kopiert") >= 0 && melde("", false), 3000);
  };
  $("#gsexup").onclick = () => inst && inst.exaggerate && inst.exaggerate(1.3);
  $("#gsexdn").onclick = () => inst && inst.exaggerate && inst.exaggerate(1 / 1.3);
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
  // Wechsel zwischen hellem und dunklem Modus: Marken in der passenden Farbe
  if (window.matchMedia) {
    const mq = matchMedia("(prefers-color-scheme: dark)"),
      wechsel = () => {
        if (WA !== S) return mq.removeEventListener("change", wechsel);
        S.dunkel = waDunkel();
        waFarbe(S.modus);
      };
    mq.addEventListener("change", wechsel);
  }
}

/* ---------- Bedienung ---------- */
function waBedienung() {
  const S = WA;
  $("#wamodus").addEventListener("click", e => {
    const b = e.target.closest(".wamb");
    if (b) waFarbe(b.dataset.m);
  });
  const lk = document.getElementById("walook");
  lk.value = S.look;
  lk.onchange = () => {
    S.look = lk.value;
    gsLsSet("wanderlook", lk.value);
    if (window.GS_STAGE && window.GS_STAGE.setLook) window.GS_STAGE.setLook(lk.value);
  };
  $("#gsbody").addEventListener("click", e => {
    const b = e.target.closest(".waet");
    if (b) return waWaehle(+b.dataset.i, "liste");
    if (e.target.closest("#wakx")) {
      S.sel = -1;
      waHebe(true);
    }
  });
}
