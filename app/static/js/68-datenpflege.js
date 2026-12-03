/* 3.87.0 (ab 3.90.1: Verwaltung → Daten & Pflege → „Datenpflege“; im Zustand unter Allgemein steht nur noch eine Zeile mit Link, dpfKurz): eine Zeile je Kategorie (Zahl, Erklärung, „Ansehen“), dazu „Alles Sinnvolle beheben …“ mit Vorschau.
   Keine zweite Prüfwelt: Die Zahlen kommen vom Server (app/datenpflege.py) aus den vorhandenen Prüfungen; behoben wird nur, was sicher und rückgängig machbar ist
   (Ausreißer angleichen, Höhe korrigieren, Region ergänzen). Gelöscht wird nie etwas. Der Auftrag läuft im Hintergrund (Fortschritt wie bei der Genauigkeit der Uhren: dvJobBar/dvWatch
   aus 44-geraete.js), lässt sich abbrechen und schreibt ein Protokoll mit „Rückgängig machen“. Texte stehen deutsch im Markup (Übersetzungsschicht 00-i18n.js, Zeilen in 00-i18n-neu.js). */
const DPF_TEXT = {
  ausreisser: ["Ausreißer in der Strecke", "GPS-Punkte, die kurz weit von der Strecke wegspringen, und Höhensprünge. Beheben legt die Punkte auf die Linie dazwischen; das Original bleibt und lässt sich wiederherstellen."],
  hoehe: ["Auffällige Höhe", "Der Aufstieg passt nicht zur Strecke (viel zu steil oder laut Uhr deutlich anders als das Gelände). Beheben berechnet die Höhe aus dem Geländemodell (braucht Internet); das Original bleibt."],
  region: ["Touren ohne Region", "Land, Bundesland und Ort fehlen noch. Beheben ergänzt sie (braucht Internet); vorhandene Angaben bleiben."],
  duplikate: ["Mögliche doppelte Touren", "Touren zur selben Zeit mit ähnlicher Länge. Nichts wird automatisch gelöscht; du entscheidest je Paar."],
  unplausibel: ["Unplausible Touren", "Fehlaufzeichnungen und Tempo, das nicht zur Sportart passt. Du änderst die Sportart oder blendest die Tour aus."],
  namen: ["Noch mit Standardname", "Der Name ist noch das Datum. Namen vergibst du je Tour, Vorschläge gibt es unter „Prüfen & Aufräumen“."],
  ohne_strecke: ["Touren ohne gespeicherte Strecke", "Die Strecke fehlt lokal. Holen: Verwaltung → Touren holen → Komoot → „Fehlende Strecken holen“."],
  fotos_ohne_tour: ["Fotos ohne Tour", "Kein Foto wird gelöscht. Unbenutzte Fotos räumst du auf der Seite „Fotos“ auf."],
  fotos_ohne_ort: ["Fotos ohne Ort", "Keine GPS-Position in diesen Fotos. Das lässt sich nachträglich nicht ergänzen; die Fotos werden trotzdem normal verwendet."],
};
const DPF_MASSNAHME = {
  ausreisser: ["Ausreißer angleichen", "Original bleibt, Wiederherstellen möglich."],
  hoehe: ["Höhe aus dem Geländemodell berechnen", "Braucht Internet. Original bleibt, Wiederherstellen möglich."],
  region: ["Region ergänzen", "Braucht Internet. Fügt nur hinzu."],
};
let _dpfRun = false;

const dpfWert = (k, t) =>
  k === "ausreisser" && t.n ? fmtAnzahl(t.n, "Ausreißer", "Ausreißer")
    : k === "hoehe" && t.up_m != null ? `${fmtHm(t.up_m, {pfeil: "↑"})} · ${fmtKm(t.km)}`
      : t.km ? fmtKm(t.km) : "";

function dpfZeile(k, z, j) {
  const [titel, text] = DPF_TEXT[k.id];
  const offen = k.id === "ausreisser" && !j.zuletzt && j.ungeprueft > 0;       // noch nie geprüft: ehrlich „–“ statt „0“
  const n = offen ? "–" : fmtZahl(k.n, 0);
  const klasse = offen || k.info ? "mut" : k.n ? "bad" : "ok";     // 3.94.3: Hinweise (info) nie rot/grün
  const knoepfe = [];
  if (k.liste && k.n) knoepfe.push(`<button class="btn alt sm" type="button" data-dpf-ans="${k.id}" aria-expanded="false" aria-controls="dpfl-${k.id}">Ansehen</button>`);
  if (k.link && k.n) knoepfe.push(`<a class="btn alt sm" href="${k.link}">${k.link === "#/photos" ? "Zu den Fotos" : "Zu Prüfen &amp; Aufräumen"}</a>`);
  if (k.info && k.n) knoepfe.push(`<button class="btn alt sm" type="button" data-dpf-aus="${k.id}">Nicht mehr melden</button>`);
  return `<div class="dpfr${k.info ? " dpfinfo" : ""}" data-k="${k.id}">
    <div class="dpfk"><b class="dpfn ${klasse}">${n}</b><span class="dpft">${titel}</span></div>
    <p class="mut fs13 dpfe">${text}</p>
    ${offen ? `<p class="mut fs13 dpfe">Noch nicht geprüft: „Neu prüfen“ liest dazu einmal alle Strecken, im Hintergrund.</p>` : ""}
    ${knoepfe.length ? `<div class="row g8">${knoepfe.join("")}</div>` : ""}
    <div class="dpfl" id="dpfl-${k.id}" hidden></div></div>`;
}

function dpfProtokoll(p) {
  if (!p || !p.length) return "";
  return `<details class="dpfpr"><summary>Letzte Läufe</summary><ul class="dpful dpfpl">${p.map(x => `<li data-b="${esc(x.batch)}">
    <span class="mut">${fmtDatumKurz(x.ts, {zeit: true})}</span><b>${fmtAnzahl(x.angepasst, "Tour", "Touren")} angepasst</b>
    <span class="mut fs13">${[x.ausreisser ? `<span>Ausreißer</span> <span>${x.ausreisser}</span>` : "", x.hoehe ? `<span>Höhe</span> <span>${x.hoehe}</span>` : "", x.region ? `<span>Orte</span> <span>${x.region}</span>` : "", x.abgebrochen ? `<span>abgebrochen</span>` : ""].filter(Boolean).join(" · ")}</span>
    ${x.kann_zurueck ? `<button class="btn alt sm" type="button" data-dpf-undo="${esc(x.batch)}">Rückgängig machen</button>` : ""}</li>`).join("")}</ul></details>`;
}

/* 3.90.1 Reiter „Daten & Pflege“: die Karte „Datenpflege“ kommt in den Reiter (Platzhalter im Reiter, Reihenfolge siehe ADM_TABS in 13-start.js). Nur Administratoren. */
{
  const v0 = VIEWS.admin;
  VIEWS.admin = async (...a) => {
    await v0(...a);
    const tab = document.querySelector('.atab[data-t="pflege"]');
    if (!tab || $("#dpfp")) return;
    if (!isAdmin()) {
      tab.remove();
      document.querySelector('#atabs [data-t="pflege"]')?.remove();
      return;
    }
    const card = document.createElement("div");
    card.className = "panel acard";
    card.id = "dpfp";
    card.style.setProperty("margin-top", "0", "important");
    card.innerHTML = `<h2>Datenpflege</h2><div id="dpf" class="dpf"></div>`;
    tab.querySelector(".gbody").appendChild(card);
    await dpfLoad(card.querySelector("#dpf"));
  };
}

/* 3.90.1 Allgemein → Zustand: nur eine Zeile „Datenpflege: n Vorschläge“ mit Link; die Zahl kommt aus den vorhandenen Zählungen (liest keine Strecken, Regel aus 3.87.0) */
async function dpfKurz(host) {
  if (!host || !isAdmin() || host.querySelector(".dpfkurz")) return;
  let j;
  try {
    j = await api("/api/datenpflege");
  } catch (e) {
    return;
  }
  if (host.querySelector(".dpfkurz")) return;
  const n = j.kategorien.reduce((c, k) => c + (k.info ? 0 : k.n || 0), 0);     // Hinweise (info) sind keine Vorschläge
  const offen = !j.zuletzt && j.ungeprueft > 0;
  const text = n ? fmtAnzahl(n, "Vorschlag", "Vorschläge") : offen ? "noch nicht geprüft" : "nichts zu tun";
  const el = document.createElement("div");
  el.className = "dpfkurz";
  el.innerHTML = `<span>Datenpflege:</span> <b class="${n ? "bad" : offen ? "mut" : "ok"}">${text}</b> <a class="btn alt sm" href="#/admin?tab=pflege">Zur Datenpflege</a>`;
  const rows = host.querySelector(".rows");
  if (rows) rows.after(el); else host.appendChild(el);
}

async function dpfLoad(box, keep) {
  let j;
  try {
    j = await api("/api/datenpflege");
  } catch (e) {
    box.innerHTML = "";
    return;
  }
  box.dataset.batch = (j.protokoll[0] || {}).batch || "";
  const open = keep || [...box.querySelectorAll("[data-dpf-ans][aria-expanded=true]")].map(b => b.dataset.dpfAns);
  const fix = j.kategorien.filter(k => k.fix && k.n).length;
  box.innerHTML = `<p class="mut fs13">Hier steht, wo deine Daten Pflege brauchen. „Ansehen“ zeigt die betroffenen Touren. „Alles Sinnvolle beheben“ erledigt nur, was sicher ist und sich rückgängig machen lässt; gelöscht wird nie etwas.</p>
    <div class="dpfst"><span class="mut">${j.zuletzt ? `<span>Zuletzt geprüft:</span> <b>${fmtDatumKurz(j.zuletzt, {zeit: true})}</b>` : `<span>Noch nicht geprüft</span>`}${j.ungeprueft && j.zuletzt ? ` · <span>${fmtAnzahl(j.ungeprueft, "Tour", "Touren")} noch nicht geprüft</span>` : ""}</span>
     <button class="btn alt sm" type="button" id="dpfnew">Neu prüfen</button></div>
    <div id="dpfjob" class="dvjob" hidden></div><p id="dpfmsg" class="fs13" role="status" aria-live="polite"></p>
    <div class="dpfrows">${j.kategorien.filter(k => !k.aus).map(k => dpfZeile(k, null, j)).join("")}</div>
    ${j.kategorien.filter(k => k.aus).map(k => `<p class="mut fs13 dpfaus" data-k="${k.id}"><span>${DPF_TEXT[k.id][0]}: nicht mehr gemeldet.</span> <button class="btn alt sm" type="button" data-dpf-ein="${k.id}">Wieder anzeigen</button></p>`).join("")}
    <div class="row g8 mt8"><button class="btn" type="button" id="dpfgo" ${fix ? "" : "disabled"}>Alles Sinnvolle beheben …</button>${fix ? "" : `<span class="mut fs13">Nichts zu beheben</span>`}</div>
    ${dpfProtokoll(j.protokoll)}`;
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
  box.querySelectorAll("[data-dpf-undo]").forEach(b => (b.onclick = () => dpfUndo(box, b)));
  open.forEach(k => { const b = box.querySelector(`[data-dpf-ans="${k}"]`); if (b) dpfAnsehen(box, b); });
  if (j.laeuft && !_dpfRun) dpfWatch(box);
  return j;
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
    l.innerHTML = `<ul class="dpful">${r.touren.map(t => `<li><a href="#/tour/${encodeURIComponent(t.id)}">${esc(t.name)}</a><span class="mut fs13">${t.ts ? fmtDatumKurz(t.ts) : ""}${dpfWert(k, t) ? ` · ${dpfWert(k, t)}` : ""}</span></li>`).join("")}</ul>${r.mehr ? `<p class="mut fs13">${fmtZahl(r.mehr, 0)} weitere nicht angezeigt</p>` : ""}`;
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
  const btns = [...box.querySelectorAll("#dpfnew, #dpfgo")];
  btns.forEach(b => (b.disabled = true));
  job.hidden = false;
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
  const d = await dpfLoad(box);
  const m = box.querySelector("#dpfmsg");
  const p = d && d.protokoll && d.protokoll[0];
  if (!j) m.innerHTML = `<span class="bad">Der Server antwortet nicht mehr. Der Lauf kann trotzdem weiterlaufen.</span>`;
  else if (j.ok === false) m.innerHTML = `<span class="bad">Der Lauf ist fehlgeschlagen. Details stehen im Protokoll der Verwaltung.</span>`;
  else if (p && p.batch !== vor) m.innerHTML = `<b class="ok">${fmtAnzahl(p.angepasst, "Tour", "Touren")} angepasst</b>${p.abgebrochen ? ` · <span>abgebrochen</span>` : ""}`;
}

async function dpfUndo(box, b) {
  b.disabled = true;
  const m = box.querySelector("#dpfmsg");
  try {
    const r = await api("/api/datenpflege/rueckgaengig", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({batch: b.dataset.dpfUndo})});
    await dpfLoad(box);
    box.querySelector("#dpfmsg").innerHTML = `<span class="ok">${fmtAnzahl(r.zurueck, "Korrektur", "Korrekturen")} wiederhergestellt</span>${r.geaendert ? ` · <span class="mut">${fmtAnzahl(r.geaendert, "Tour", "Touren")} blieben unverändert, weil du sie inzwischen selbst geändert hast</span>` : ""}`;
  } catch (e) {
    b.disabled = false;
    m.innerHTML = `<span class="bad">Rückgängig machen nicht möglich: ${esc(e.message || e)}</span>`;
  }
}
