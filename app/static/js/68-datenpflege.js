/* 3.96.0: Verwaltung → Daten & Pflege ist die EINE Seite für alle Prüfungen (vorher zusätzlich „Prüfen & Aufräumen“ unter #/check mit eigenen Zahlen).
   Aufbau von oben nach unten: (a) Kopf mit Stand, „Neu prüfen“ und „Alles Sinnvolle beheben …“, (b) eine Liste aller Prüfungen – je Zeile Zahl, Titel, ein Satz und
   „Ansehen“ mit der Detailansicht samt Einzelaktionen (09-pruefen.js), (c) „Werkzeuge“ (Kamerauhr, Umbenennen nach Regeln, Ausgeblendete Touren, bei Bedarf Nicht mehr angezeigt und Läufe von der Uhr),
   (d) „Letzte Läufe“ mit „Rückgängig machen“. Eine Quelle: alle Zahlen kommen aus /api/datenpflege (app/datenpflege.py), auch die Zeile im Zustand (Allgemein).
   Behoben wird gesammelt nur, was sicher und rückgängig machbar ist (Ausreißer angleichen, Höhe korrigieren, Region ergänzen). Der Auftrag läuft im Hintergrund
   (Fortschritt wie bei der Genauigkeit der Uhren: dvJobBar/dvWatch aus 44-geraete.js), lässt sich abbrechen und schreibt ein Protokoll.
   Texte stehen deutsch im Markup (Übersetzungsschicht 00-i18n.js, Zeilen in 00-i18n-neu.js). */
const DPF_TEXT = {
  ausreisser: ["Ausreißer in der Strecke", "GPS-Punkte, die kurz weit von der Strecke wegspringen, und Höhensprünge. Beheben legt die Punkte auf die Linie dazwischen; das Original bleibt und lässt sich wiederherstellen."],
  hoehe: ["Auffällige Höhe", "Der Aufstieg passt nicht zur Strecke (viel zu steil oder laut Uhr deutlich anders als das Gelände). Beheben berechnet die Höhe aus dem Geländemodell (braucht Internet); das Original bleibt."],
  region: ["Touren ohne Region", "Land, Bundesland und Ort fehlen noch. Beheben ergänzt sie (braucht Internet); vorhandene Angaben bleiben."],
  duplikate: ["Mögliche doppelte Touren", "Paare von Touren zur selben Zeit mit ähnlicher Länge. Nichts wird automatisch gelöscht; du entscheidest je Paar."],
  unplausibel: ["Unplausible Touren", "Fehlaufzeichnungen, Tempo, das nicht zur Sportart passt, und Fahrten am Track (Auto, Bus). Du änderst die Sportart, schneidest die Fahrt ab oder blendest die Tour aus."],
  namen: ["Noch mit Standardname", "Der Name ist noch das Datum. „Ansehen“ zeigt die Touren mit Vorschlägen für einen Namen."],
  ohne_strecke: ["Touren ohne gespeicherte Strecke", "Die Strecke fehlt lokal. Holen: Verwaltung → Touren holen → Komoot → „Fehlende Strecken holen“."],      // 3.105.3: nur Touren ohne Strecke UND ohne Original-GPX; für lokale Touren DPF_OHNE_LOKAL
  fotos_ohne_tour: ["Fotos ohne Tour", "Kein Foto wird gelöscht. Unbenutzte Fotos räumst du auf der Seite „Fotos“ auf."],
  fotos_ohne_ort: ["Fotos ohne Ort", "Keine GPS-Position in diesen Fotos. Das lässt sich nachträglich nicht ergänzen; die Fotos werden trotzdem normal verwendet."],
};
/* 3.105.3: Hilfe je Fall – Komoot-Touren holen die Strecke bei Komoot (DPF_TEXT), lokale Touren ohne Original-GPX nur aus einer Datei */
const DPF_OHNE_LOKAL = "Strecke und Original-GPX fehlen. Die GPX-Datei neu importieren: Verwaltung → Touren holen → Dateien importieren.";
const DPF_MASSNAHME = {
  fahrt: ["Fahrt am Ende oder Anfang abschneiden", "Nur eindeutige Fahrten (danach bleibt kaum Weg); in der Mitte entscheidest du selbst. Original bleibt, Wiederherstellen möglich."],
  ausreisser: ["Ausreißer angleichen", "Original bleibt, Wiederherstellen möglich."],
  hoehe: ["Höhe aus dem Geländemodell berechnen", "Braucht Internet. Original bleibt, Wiederherstellen möglich."],
  region: ["Region ergänzen", "Braucht Internet. Fügt nur hinzu."],
  namen_sport: ["Namen an die Sportart anpassen", "Nur der Standardname lokaler Touren (z. B. „Wanderung …“ bei Gleitschirm); eigene Namen und Komoot-Touren bleiben. Wiederherstellen möglich."],
};
/* Detailansicht je Prüfung (09-pruefen.js); ohne Eintrag: einfache Liste der Touren */
const DPF_DETAIL = {duplikate: (...a) => pflDuplikate(...a), unplausibel: (...a) => pflUnplausibel(...a), namen: (...a) => pflNamen(...a), hoehe: (...a) => pflHoehe(...a)};
/* Werkzeuge: Kennung, Titel, ein Satz, Funktion (füllt den Bereich der Zeile beim Öffnen), nach Änderungen neu laden?, nur anzeigen wenn */
const DPF_WERKZEUG = [
  ["kamerauhr", "Kamerauhr", "Findet Touren, deren Foto-Zeiten nicht zum Aufnahmeort passen, und verschiebt die Fotos um den Unterschied.", (l, ctx) => pflKamerauhr(l, ctx), false],
  ["umbenennen", "Umbenennen nach Regeln", "Benennt viele Touren auf einmal um: Vorsilbe, Nachsilbe, Text ersetzen oder Datum am Ende entfernen. Immer mit Vorschau.", (l, ctx) => pflUmbenennen(l, ctx), false],
  ["ausgeblendet", "Ausgeblendete Touren", "Ausgeblendete Touren zählen nirgends mit, ihre Daten bleiben erhalten. Hier blendest du sie wieder ein.", (l, ctx) => pflAusgeblendet(l, ctx), true],
  ["still", "Nicht mehr angezeigt", "Touren, die in der Datenpflege nicht mehr gemeldet werden. Sie bleiben sichtbar, ihre Fotos bleiben zugeordnet. Hier stellst du die Meldung wieder her.", (l, ctx) => pflStill(l, ctx), true, w => w.still > 0],
  ["laeufe", "Läufe von der Uhr", "Touren, die laut Zepp-Uhr ein Lauf sind, hier aber noch „Wandern“ heißen.", (l, ctx) => pflLaeufe(l, ctx), true, w => w.laeufe > 0],
];
let _dpfRun = false;

const dpfWert = (k, t) =>
  k === "ausreisser" && t.n ? fmtAnzahl(t.n, "Ausreißer", "Ausreißer")
    : k === "hoehe" && t.up_m != null ? `${fmtHm(t.up_m, {pfeil: "↑"})} · ${fmtKm(t.km)}`
      : t.km ? fmtKm(t.km) : "";

/* Zahl und Farbe einer Zeile: eine Stelle für das erste Zeichnen und das Auffrischen */
function dpfZahl(k, j) {
  const offen = k.id === "ausreisser" && !j.zuletzt && j.ungeprueft > 0;       // noch nie geprüft: ehrlich „–“ statt „0“
  return {offen, text: offen ? "–" : fmtZahl(k.n, 0), klasse: offen || k.info ? "mut" : k.n ? "bad" : "ok"};     // 3.94.3: Hinweise (info) nie rot/grün
}

/* 3.105.1: ehrlich getrennt – die Zahl vorn zählt nur, was „Beheben“ angehen kann; hier steht, was nicht automatisch geht (Grund je Tour unter „Ansehen“) und was als geprüft markiert ist */
const dpfSub = k => [k.n_sport ? `<b class="bad">${fmtZahl(k.n_sport, 0)} ${k.n_sport === 1 ? "Name passt" : "Namen passen"} nicht zur Sportart</b>` : "", k.n_sport_komoot ? `<span class="mut">${fmtZahl(k.n_sport_komoot, 0)} bei Komoot (werden nie automatisch umbenannt)</span>` : "", k.n_nicht ? `<b class="bad">${fmtZahl(k.n_nicht, 0)} nicht automatisch behebbar</b>` : "", k.n_geprueft ? `<span class="mut">${fmtZahl(k.n_geprueft, 0)} als geprüft markiert</span>` : "", k.n_ausgeblendet ? `<span class="mut">${fmtZahl(k.n_ausgeblendet, 0)} ${k.n_ausgeblendet === 1 ? "davon gehört zu einer ausgeblendeten Tour – Einblenden holt es zurück" : "davon gehören zu ausgeblendeten Touren – Einblenden holt sie zurück"}</span>` : ""].filter(Boolean).join(" · ");

function dpfZeile(k, z, j) {
  const [titel, text0] = DPF_TEXT[k.id];
  const lokal = k.id === "ohne_strecke" ? k.n_lokal || 0 : 0;            // 3.105.3: alle lokal -> nur der Satz für lokale Touren; gemischt -> beide
  const text = lokal && lokal === k.n ? DPF_OHNE_LOKAL : text0;
  const {offen, text: n, klasse} = dpfZahl(k, j);
  const knoepfe = [];
  if (k.liste && (k.n || k.n_nicht || k.n_geprueft)) knoepfe.push(`<button class="btn alt sm" type="button" data-dpf-ans="${k.id}" aria-expanded="false" aria-controls="dpfl-${k.id}">Ansehen</button>`);
  if (k.link && k.n) knoepfe.push(`<a class="btn alt sm" href="${k.link}">Zu den Fotos</a>`);
  if (k.info && k.n) knoepfe.push(`<button class="btn alt sm" type="button" data-dpf-aus="${k.id}">Nicht mehr melden</button>`);
  return `<div class="dpfr${k.info ? " dpfinfo" : ""}" data-k="${k.id}">
    <div class="dpfk"><b class="dpfn ${klasse}">${n}</b><span class="dpft">${titel}</span></div>
    <p class="mut fs13 dpfe">${text}</p>
    ${lokal && lokal < k.n ? `<p class="mut fs13 dpfstr">${DPF_OHNE_LOKAL}</p>` : ""}
    <p class="fs13 dpfsub" ${dpfSub(k) ? "" : "hidden"}>${dpfSub(k)}</p>
    ${offen ? `<p class="mut fs13 dpfe">Noch nicht geprüft: „Neu prüfen“ liest dazu einmal alle Strecken, im Hintergrund.</p>` : ""}
    ${knoepfe.length ? `<div class="row g8">${knoepfe.join("")}</div>` : ""}
    <div class="dpfl" id="dpfl-${k.id}" hidden></div></div>`;
}

function dpfProtokoll(p) {
  if (!p || !p.length) return `<p class="mut fs13">Noch kein Lauf. Hier steht später, was „Alles Sinnvolle beheben“ geändert hat, mit „Rückgängig machen“.</p>`;
  return `<ul class="dpful dpfpl">${p.map(x => `<li data-b="${esc(x.batch)}">
    <span class="mut">${fmtDatumKurz(x.ts, {zeit: true})}</span><b>${fmtAnzahl(x.angepasst, "Tour", "Touren")} angepasst</b>
    <span class="mut fs13">${[x.fahrt ? `<span>Fahrten</span> <span>${x.fahrt}</span>` : "", x.ausreisser ? `<span>Ausreißer</span> <span>${x.ausreisser}</span>` : "", x.hoehe ? `<span>Höhe</span> <span>${x.hoehe}</span>` : "", x.region ? `<span>Orte</span> <span>${x.region}</span>` : "", x.namen_sport ? `<span>Namen</span> <span>${x.namen_sport}</span>` : "", x.nicht ? `<span>nicht behebbar</span> <span>${x.nicht}</span>` : "", x.abgebrochen ? `<span>abgebrochen</span>` : ""].filter(Boolean).join(" · ")}</span>
    ${x.kann_zurueck ? `<button class="btn alt sm" type="button" data-dpf-undo="${esc(x.batch)}">Rückgängig machen</button>` : ""}</li>`).join("")}</ul>`;
}

/* Der Stand in Worten: dieselbe Zahl und derselbe Wortlaut im Kopf der Seite und in der Zeile im Zustand (Allgemein) */
function dpfStand(j) {
  const n = j.vorschlaege, offen = !j.zuletzt && j.ungeprueft > 0;
  return `<span class="dpfsw"><b class="dpfsum ${n ? "bad" : offen ? "mut" : "ok"}" data-n="${n}">${n ? fmtAnzahl(n, "Vorschlag", "Vorschläge") : offen ? "noch nicht geprüft" : "nichts zu tun"}</b>${j.nicht_behebbar ? ` <span class="mut"> · ${fmtZahl(j.nicht_behebbar, 0)} nicht automatisch behebbar</span>` : ""}</span>`;
}

/* 3.90.1 Reiter „Daten & Pflege“ (Reihenfolge siehe ADM_TABS in 13-start.js); 3.96.0: drei Karten – Datenpflege (Kopf und Liste), Werkzeuge, Letzte Läufe.
   Für alle, die die Verwaltung benutzen (jeder Benutzer pflegt seine eigenen Touren, wie vorher unter #/check); Betrachter haben keine Verwaltung. */
{
  const v0 = VIEWS.admin;
  VIEWS.admin = async (...a) => {
    await v0(...a);
    const tab = document.querySelector('.atab[data-t="pflege"]');
    if (!tab || $("#dpfp")) return;
    if (isViewer()) {
      tab.remove();
      document.querySelector('#atabs [data-t="pflege"]')?.remove();
      return;
    }
    const karte = (id, titel, inhalt) => {
      const c = document.createElement("div");
      c.className = "panel acard";
      c.id = id;
      c.style.setProperty("margin-top", "0", "important");
      c.innerHTML = `<h2>${titel}</h2>${inhalt}`;
      tab.querySelector(".gbody").appendChild(c);
      return c;
    };
    const card = karte("dpfp", "Datenpflege", `<div id="dpf" class="dpf"></div>`);
    karte("dpfwp", "Werkzeuge", `<p id="dpfwmsg" class="fs13" role="status" aria-live="polite"></p><div id="dpfw" class="dpf dpfrows"></div>`);
    karte("dpfhp", "Letzte Läufe", `<p id="dpfhmsg" class="fs13" role="status" aria-live="polite"></p><div id="dpfh" class="dpf"></div>`);
    const box = card.querySelector("#dpf");
    await dpfLoad(box);
    const p = a[1] && a[1].get && a[1].get("p");                    // #/admin?tab=pflege&p=<Kennung>: Zeile gleich öffnen (Prüfung oder Werkzeug)
    const b = p && tab.querySelector(`[data-dpf-ans="${CSS.escape(p)}"], [data-dpf-w="${CSS.escape(p)}"]`);
    if (b) {
      if (b.getAttribute("aria-expanded") !== "true") b.click();
      b.closest(".dpfr").scrollIntoView({block: "start"});
    }
  };
}

/* 3.90.1 Allgemein → Zustand: nur eine Zeile „Datenpflege: n Vorschläge“ mit Link; dieselbe Zahl wie im Kopf der Seite (dpfStand) */
async function dpfKurz(host) {
  if (!host || isViewer() || host.querySelector(".dpfkurz")) return;
  let j;
  try {
    j = await api("/api/datenpflege");
  } catch (e) {
    return;
  }
  if (host.querySelector(".dpfkurz")) return;
  const el = document.createElement("div");
  el.className = "dpfkurz";
  el.innerHTML = `<span>Datenpflege:</span> ${dpfStand(j)} <a class="btn alt sm" href="#/admin?tab=pflege">Zur Datenpflege</a>`;
  const rows = host.querySelector(".rows");
  if (rows) rows.after(el); else host.appendChild(el);
}

const dpfCtx = box => ({
  box,
  neu: async () => {                                                   // nach einer Einzelaktion: Touren und Seite neu, offene Zeilen bleiben offen
    await loadTours();
    if (box.isConnected) await dpfLoad(box);
  },
  zahlen: () => box.isConnected && dpfZahlen(box),
});

/* Kopf der Seite: Stand, die beiden Knöpfe, Fortschritt und Meldung */
function dpfKopf(j) {
  const fix = j.kategorien.filter(k => k.fix && k.n).length;
  return `<div class="dpfst"><span class="dpfstand">${dpfStandZeile(j)}</span>
     <span class="row g8 dpfkn"><button class="btn alt sm" type="button" id="dpfnew">Neu prüfen</button><button class="btn sm" type="button" id="dpfgo" ${fix ? "" : "disabled"}>Alles Sinnvolle beheben …</button>${fix ? "" : `<span class="mut fs13">Nichts zu beheben</span>`}</span></div>`;
}
/* Was früher im „Überblick“ der Seite „Prüfen“ stand und keine Prüfung ist: eine ruhige Zeile unter der Liste */
const dpfFakt = j => `<span>${fmtAnzahl(j.touren, "Tour", "Touren")} insgesamt</span> · <span>${fmtZahl(j.ohne_fotos || 0, 0)} ohne Fotos</span>`;
const dpfStandZeile = j =>
  `${dpfStand(j)} <span class="mut"> · ${j.zuletzt ? `<span>Zuletzt geprüft:</span> <b>${fmtDatumKurz(j.zuletzt, {zeit: true})}</b>` : `<span>Strecken noch nicht geprüft</span>`}${j.ungeprueft && j.zuletzt ? ` · <span>${fmtAnzahl(j.ungeprueft, "Tour", "Touren")} noch nicht geprüft</span>` : ""}</span>`;

async function dpfLoad(box, keep) {
  let j;
  try {
    j = await api("/api/datenpflege");
  } catch (e) {
    box.innerHTML = `<p class="bad fs13">Die Datenpflege ist gerade nicht erreichbar: ${esc(e.message || e)}</p>`;
    return;
  }
  box.dataset.batch = (j.protokoll[0] || {}).batch || "";
  const open = keep || [...box.querySelectorAll("[data-dpf-ans][aria-expanded=true]")].map(b => b.dataset.dpfAns);
  const y = scrollY;
  box.style.minHeight = box.offsetHeight + "px";                       // beim Neuzeichnen nicht springen: Höhe halten, bis die offenen Detailansichten wieder da sind
  box.innerHTML = `<p class="mut fs13">„Ansehen“ zeigt die betroffenen Touren und was du je Tour tun kannst. „Alles Sinnvolle beheben“ erledigt nur, was sicher ist und sich rückgängig machen lässt; gelöscht wird dabei nie etwas.</p>
    ${dpfKopf(j)}
    <div id="dpfjob" class="dvjob" hidden></div><p id="dpfmsg" class="fs13" role="status" aria-live="polite"></p>
    <div class="dpfrows">${j.kategorien.filter(k => !k.aus).map(k => dpfZeile(k, null, j)).join("")}</div>
    ${j.kategorien.filter(k => k.aus).map(k => `<p class="mut fs13 dpfaus" data-k="${k.id}"><span>${DPF_TEXT[k.id][0]}: nicht mehr gemeldet.</span> <button class="btn alt sm" type="button" data-dpf-ein="${k.id}">Wieder anzeigen</button></p>`).join("")}
    <p class="mut fs13 dpffakt">${dpfFakt(j)}</p>`;
  box.querySelector("#dpfnew").onclick = () => dpfStart(box, "/api/datenpflege/pruefen");
  box.querySelector("#dpfgo").onclick = () => dpfVorschau(box);
  box.querySelectorAll("[data-dpf-aus],[data-dpf-ein]").forEach(b => (b.onclick = async () => {
    b.disabled = true;
    try {
      await api("/api/datenpflege/hinweis", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({id: b.dataset.dpfAus || b.dataset.dpfEin, aus: !!b.dataset.dpfAus})});
    } catch (e) {
      b.disabled = false;
      box.querySelector("#dpfmsg").innerHTML = `<span class="bad">Speichern nicht möglich: ${esc(e.message || e)}</span>`;
      return;
    }
    dpfLoad(box);
  }));
  box.querySelectorAll("[data-dpf-ans]").forEach(b => (b.onclick = () => dpfAnsehen(box, b)));
  await Promise.all([dpfNeben(box, j), ...open.map(k => { const b = box.querySelector(`[data-dpf-ans="${k}"]`); return b && dpfAnsehen(box, b); })]);
  box.style.minHeight = "";
  if (open.length && Math.abs(scrollY - y) > 2) scrollTo(0, y);
  if (j.laeuft && !_dpfRun) dpfWatch(box);
  return j;
}

/* Was außerhalb der Liste dieselben Daten zeigt: Werkzeuge, Letzte Läufe und die Zeile im Zustand (Allgemein) */
function dpfNeben(box, j) {
  const h = $("#dpfh");
  if (h) {
    if ($("#dpfhmsg")) $("#dpfhmsg").textContent = "";
    h.innerHTML = dpfProtokoll(j.protokoll);
    h.querySelectorAll("[data-dpf-undo]").forEach(b => (b.onclick = () => dpfUndo(box, b)));
  }
  const kurz = document.querySelector("#hlt .dpfkurz .dpfsw");
  if (kurz) kurz.outerHTML = dpfStand(j);
  return dpfWerkzeuge(box, j);
}

/* Nur die Zahlen auffrischen (Zeilen und ihre offenen Detailansichten bleiben stehen) */
async function dpfZahlen(box) {
  let j;
  try {
    j = await api("/api/datenpflege");
  } catch (e) {
    return;
  }
  j.kategorien.forEach(k => {
    const b = box.querySelector(`.dpfr[data-k="${k.id}"] .dpfn`);
    if (!b) return;
    const z = dpfZahl(k, j);
    b.textContent = z.text;
    b.className = "dpfn " + z.klasse;
    const sub = b.closest(".dpfr").querySelector(".dpfsub");
    if (sub) {
      sub.innerHTML = dpfSub(k);
      sub.hidden = !sub.innerHTML;
    }

  });
  const st = box.querySelector(".dpfstand");
  if (st) st.innerHTML = dpfStandZeile(j);
  const f = box.querySelector(".dpffakt");
  if (f) f.innerHTML = dpfFakt(j);
  await dpfNeben(box, j);
}

/* Werkzeuge: Zeilen einmal zeichnen (Eingaben in offenen Werkzeugen bleiben), danach nur Anzahl und Listen auffrischen */
function dpfWerkzeuge(box, j) {
  const host = $("#dpfw");
  if (!host) return;
  const w = j.werkzeuge || {};
  const da = DPF_WERKZEUG.filter(x => !x[5] || x[5](w) || host.querySelector(`[data-dpf-w="${x[0]}"][aria-expanded=true]`));
  const sig = da.map(x => x[0]).join(",");
  let lauf = [];
  if (host.dataset.sig !== sig) {
    const open = [...host.querySelectorAll("[data-dpf-w][aria-expanded=true]")].map(b => b.dataset.dpfW);
    host.dataset.sig = sig;
    host.innerHTML = da.map(([id, titel, text]) => `<div class="dpfr dpfwz" data-w="${id}">
      <div class="dpfk"><span class="dpft">${titel}</span><span class="mut dpfwn" data-wn="${id}"></span></div>
      <p class="mut fs13 dpfe">${text}</p>
      <div class="row g8"><button class="btn alt sm" type="button" data-dpf-w="${id}" aria-expanded="false" aria-controls="dpfw-${id}">Öffnen</button></div>
      <div class="dpfl" id="dpfw-${id}" hidden></div></div>`).join("");
    host.querySelectorAll("[data-dpf-w]").forEach(b => (b.onclick = () => dpfWerkzeug(box, b)));
    lauf = open.map(id => { const b = host.querySelector(`[data-dpf-w="${id}"]`); return b && dpfWerkzeug(box, b); });
  } else {
    lauf = [...host.querySelectorAll("[data-dpf-w][aria-expanded=true]")].map(b =>       // offene Listen zeigen den neuen Stand; Formulare (Umbenennen) behalten ihre Eingaben
      DPF_WERKZEUG.find(x => x[0] === b.dataset.dpfW)[4] && dpfWerkzeugFuellen(box, b.dataset.dpfW));
  }
  [["ausgeblendet", w.ausgeblendet], ["still", w.still], ["laeufe", w.laeufe]].forEach(([id, n]) => {
    const el = host.querySelector(`[data-wn="${id}"]`);
    if (el) el.textContent = n ? `(${fmtZahl(n, 0)})` : "";
  });
  return Promise.all(lauf);
}

async function dpfWerkzeugFuellen(box, id) {
  const l = $(`#dpfw-${id}`);
  if (!l) return;
  if (!l.children.length) l.innerHTML = `<p class="mut fs13">Wird geladen …</p>`;
  try {
    await DPF_WERKZEUG.find(x => x[0] === id)[3](l, dpfCtx(box));
  } catch (e) {
    l.innerHTML = `<p class="bad fs13">Öffnen nicht möglich: ${esc(e.message || e)}</p>`;
  }
}

function dpfWerkzeug(box, b) {
  const id = b.dataset.dpfW, l = $(`#dpfw-${id}`);
  if (b.getAttribute("aria-expanded") === "true") {
    b.setAttribute("aria-expanded", "false"); b.textContent = "Öffnen"; l.hidden = true; return;
  }
  b.setAttribute("aria-expanded", "true"); b.textContent = "Schließen"; l.hidden = false;
  return dpfWerkzeugFuellen(box, id);
}

async function dpfAnsehen(box, b) {
  const k = b.dataset.dpfAns, l = box.querySelector(`#dpfl-${k}`);
  if (b.getAttribute("aria-expanded") === "true") {
    b.setAttribute("aria-expanded", "false"); b.textContent = "Ansehen"; l.hidden = true; return;
  }
  b.setAttribute("aria-expanded", "true"); b.textContent = "Schließen"; l.hidden = false;
  l.innerHTML = `<p class="mut fs13">Wird geladen …</p>`;
  try {
    const r = await api(`/api/datenpflege/liste/${k}`);
    if (DPF_DETAIL[k]) DPF_DETAIL[k](l, r, dpfCtx(box));
    else l.innerHTML = `<ul class="dpful">${r.touren.map(t => `<li><a href="#/tour/${encodeURIComponent(t.id)}">${esc(t.name)}</a><span class="mut fs13">${t.ts ? fmtDatumKurz(t.ts) : ""}${dpfWert(k, t) ? ` · ${dpfWert(k, t)}` : ""}${k === "ohne_strecke" && t.local ? ` · <span>lokal, ohne Original-GPX</span>` : ""}</span></li>`).join("")}</ul>${r.mehr ? `<p class="mut fs13">${fmtZahl(r.mehr, 0)} weitere nicht angezeigt</p>` : ""}`;
  } catch (e) {
    l.innerHTML = `<p class="bad fs13">Ansehen nicht möglich: ${esc(e.message || e)}</p>`;
  }
}

/* Vorschau „Das passiert: …“ mit Anzahl je Maßnahme, erst dann der Knopf „Beheben“ */
async function dpfVorschau(box) {
  let v;
  try {
    v = await api("/api/datenpflege/vorschau");
  } catch (e) {
    box.querySelector("#dpfmsg").innerHTML = `<span class="bad">Vorschau nicht möglich: ${esc(e.message || e)}</span>`;
    return;
  }
  if (!v.massnahmen.length) return dpfLoad(box);
  const rest = v.massnahmen.reduce((c, m) => c + m.rest, 0);
  const m = uiModal(`<h2>Alles Sinnvolle beheben?</h2><div class="uitext">
    <p><b>Das passiert:</b></p>
    <ul class="dpfvl">${v.massnahmen.map(x => `<li><b>${fmtAnzahl(x.jetzt, "Tour", "Touren")}</b> <span>${DPF_MASSNAHME[x.id][0]}</span><br><span class="mut fs13">${DPF_MASSNAHME[x.id][1]}</span>${x.rest ? `<br><span class="mut fs13">${fmtAnzahl(x.rest, "weitere Tour", "weitere Touren")} folgen beim nächsten Lauf.</span>` : ""}</li>`).join("")}</ul>
    <p class="mut">Nichts wird gelöscht. Touren und Fotos bleiben, wie sie sind. Du kannst den Lauf abbrechen und danach jeden Schritt rückgängig machen.</p>
    ${v.ungeprueft ? `<p class="mut fs13">${fmtAnzahl(v.ungeprueft, "Tour", "Touren")} noch nicht auf Ausreißer geprüft und hier nicht mitgezählt: erst „Neu prüfen“.</p>` : ""}</div>
    <div class="uifoot"><button type="button" class="btn ghost" id="dpfno">Abbrechen</button><button type="button" class="btn" id="dpfyes">Beheben</button></div>`);
  m.querySelector("#dpfno").onclick = () => m.remove();
  m.querySelector("#dpfyes").onclick = () => {
    m.remove();
    dpfStart(box, "/api/datenpflege/beheben", {kategorien: v.massnahmen.map(x => x.id)});
  };
}

async function dpfStart(box, url, body) {
  if (_dpfRun) return;
  const msg = box.querySelector("#dpfmsg");
  msg.textContent = "";
  try {
    await api(url, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body || {})});
  } catch (e) {
    msg.innerHTML = `<span class="bad">${/läuft bereits/.test(e.message || "") ? "Es läuft bereits ein Job" : "Start nicht möglich: " + esc(e.message || e)}</span>`;
    return;
  }
  dpfWatch(box);
}

/* Fortschritt in der Karte „Datenpflege“; „Lauf abbrechen“ bittet den Server, nach dem aktuellen Schritt aufzuhören */
async function dpfWatch(box) {
  _dpfRun = true;
  const vor = box.dataset.batch || "";
  const job = box.querySelector("#dpfjob");
  const btns = [...box.querySelectorAll("#dpfnew, #dpfgo, [data-pfl-fixall]")];
  btns.forEach(b => (b.disabled = true));
  job.hidden = false;
  {
    const r = job.getBoundingClientRect();                          // aus einer Detailansicht gestartet: den Fortschritt im Kopf zeigen
    if (r.top < 0 || r.bottom > innerHeight) job.scrollIntoView({block: "center"});
  }
  const upd = dvJobBar(job);
  job.insertAdjacentHTML("beforeend", `<div class="row mt8"><button class="btn alt sm" type="button" id="dpfstop">Lauf abbrechen</button></div>`);
  const stop = job.querySelector("#dpfstop");
  stop.onclick = async () => {
    stop.disabled = true;
    stop.textContent = "Wird abgebrochen …";
    await api("/api/datenpflege/abbrechen", {method: "POST"}).catch(() => null);
  };
  upd("Wird gestartet …", 0, 0);
  const j = await dvWatch(s => {
    if (s.running) upd(s.running.replace(/^Datenpflege: /, ""), s.done || 0, s.total || 0, s.progress || "");
  });
  _dpfRun = false;
  if (!box.isConnected) return;
  loadTours();                                                      // Höhe, Strecke und Ort der Touren können sich geändert haben
  const d = await dpfLoad(box);
  const m = box.querySelector("#dpfmsg");
  const p = d && d.protokoll && d.protokoll[0];
  if (!j) m.innerHTML = `<span class="bad">Der Server antwortet nicht mehr. Der Lauf kann trotzdem weiterlaufen.</span>`;
  else if (j.ok === false) m.innerHTML = `<span class="bad">Der Lauf ist fehlgeschlagen. Details stehen im Protokoll der Verwaltung.</span>`;
  else if (p && p.batch !== vor) m.innerHTML = `<b class="ok">${fmtAnzahl(p.angepasst, "Tour", "Touren")} angepasst</b>${p.fahrt ? ` · <span>${fmtAnzahl(p.fahrt, "Fahrt", "Fahrten")} abgeschnitten</span>` : ""}${p.abgebrochen ? ` · <span>abgebrochen</span>` : ""}${d.nicht_behebbar ? `<br><b class="bad">${fmtZahl(d.nicht_behebbar, 0)} nicht automatisch behebbar</b> <span class="mut">– „Ansehen“ bei „Auffällige Höhe“ zeigt je Tour den Grund und was du tun kannst.</span>` : ""}`;
}

async function dpfUndo(box, b) {
  b.disabled = true;
  const msg = () => $("#dpfhmsg") || box.querySelector("#dpfmsg");               // Meldung an der Stelle der Aktion (Karte „Letzte Läufe“)
  try {
    const r = await api("/api/datenpflege/rueckgaengig", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({batch: b.dataset.dpfUndo})});
    await dpfLoad(box);
    msg().innerHTML = `<span class="ok">${fmtAnzahl(r.zurueck, "Korrektur", "Korrekturen")} wiederhergestellt</span>${r.geaendert ? ` · <span class="mut">${fmtAnzahl(r.geaendert, "Tour", "Touren")} blieben unverändert, weil du sie inzwischen selbst geändert hast</span>` : ""}`;
  } catch (e) {
    b.disabled = false;
    msg().innerHTML = `<span class="bad">Rückgängig machen nicht möglich: ${esc(e.message || e)}</span>`;
  }
}
