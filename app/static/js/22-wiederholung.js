/* =====================  Wie oft bin ich diese Strecke gegangen?  ===================== */
let REP = {};
const _loadToursR = loadTours;
loadTours = async (...a) => {
  await _loadToursR(...a);
  // Die Auswertung kann bei großen Bibliotheken ein paar Sekunden dauern: nicht darauf warten, sondern nachreichen
  window.REPP = api("/api/repeats", {keep: true})
    .then(r => {
      REP = r;
      if (location.hash.startsWith("#/tours") && $("#q") && window.scrollY < 40) $("#q").dispatchEvent(new Event("input")); // Liste mit 🔁 neu zeichnen
    })
    .catch(() => (REP = {}));
};
const _tourRowR = tourRow;
/* 3.77.1: Sind nicht alle Touren einer Strecke in der Liste (Filter, Suche, Zeitraum), sagt das Badge es: „🔁 2× (1 weitere nicht in der Liste)“; der Tooltip nennt Datum und Namen
   der ausgeblendeten Touren (aus der vollständigen Liste BY, höchstens 5, dann „und n weitere“). TL_VIS = Ids der gerade gerenderten Liste (nur während tlRows gesetzt, sonst bleibt „🔁 n×“). */
let TL_VIS = null;
const repT = s => (typeof window.TL === "function" ? window.TL(s) : s);
const repHidden = (ts, vis) => {
  const h = new Set(),
    own = new Set(ts.map(t => t.id));
  for (const t of ts) for (const w of (REP[t.id] && REP[t.id].with) || []) if (!vis.has(w.id) && !own.has(w.id)) h.add(w.id);
  return [...h];
};
function repBadge(n, hid, baseTitle) {
  if (!hid.length) return `<span class="rep" data-sym title="${esc(baseTitle)}">🔁 ${n}×</span>`;
  const k = hid.length,
    known = hid.map(id => BY[id]).filter(Boolean).sort((a, b) => b.start_ts - a.start_ts).slice(0, 5);
  let title;
  if (!known.length) title = repT(k === 1 ? "1 weitere Tour dieser Strecke ist nicht in der Liste" : `${k} weitere Touren dieser Strecke sind nicht in der Liste`);
  else {
    const rest = k - known.length;
    title = `${repT("Weitere Touren dieser Strecke:")} ${known.map(t => `${fmtDatumKurz(t.date)} (${t.name})`).join("; ")}${rest > 0 ? " " + repT(`und ${rest} weitere`) : ""}`;
  }
  return `<span class="rep repw" data-sym title="${esc(title)}">🔁 ${n}× <span class="repl">(${k} weitere nicht in der Liste)</span><span class="reps">+${k} ausgeblendet</span></span>`;
}
tourRow = t => {
  const h = _tourRowR(t),
    r = REP[t.id];
  if (!r) return h;
  const hid = TL_VIS ? repHidden([t], TL_VIS) : [];
  return h.replace(/(<div class="nm">[\s\S]*?)(<\/div>)/, `$1 ${repBadge(r.n, hid, `Diese Strecke bist du ${r.n}-mal gegangen`)}$2`);
};
/* 3.77.0: Tourenliste – mehrfach gelaufene Strecken als EINE Zeile („Name · 4× · zuletzt 04.08.2025“), aufklappbar zu den einzelnen Touren.
   Gruppe = Vereinigung aus Tour und ihrer „with“-Liste (/api/repeats); gezählt werden nur Touren, die in der aktuell gefilterten Liste stehen
   (bei nur einem sichtbaren Treffer bleibt es die normale Zeile). Sortierung/Filter/Suche bleiben unberührt: die Zeile steht an der Stelle ihrer ersten sichtbaren Tour,
   „Mehr anzeigen“ zählt Zeilen. Die Liste hat keine Mehrfachauswahl; aufgeklappt sind es die normalen Zeilen. Schalter „Wiederholungen bündeln“ (Standard an) je Gerät (localStorage „mt_tlbuendel“). */
const tlBuendelOn = () => {
  try {
    return localStorage.getItem("mt_tlbuendel") !== "0";
  } catch (e) {
    return true;
  }
};
const tlBxLoad = () => {
  try {
    return new Set(JSON.parse(sessionStorage.getItem("mt_tlbx")) || []);
  } catch (e) {
    return new Set();
  }
};
let TLBX = tlBxLoad();
const tlBxSave = () => {
  try {
    sessionStorage.setItem("mt_tlbx", JSON.stringify([...TLBX].slice(-200)));
  } catch (e) {}
};
function tlGroups(a) {
  const vis = new Map(a.map(t => [t.id, t])),
    par = new Map();
  const find = x => {
    while (par.get(x) !== x) {
      par.set(x, par.get(par.get(x)));
      x = par.get(x);
    }
    return x;
  };
  for (const t of a) if (REP[t.id]) par.set(t.id, t.id);
  for (const t of a) {
    const r = REP[t.id];
    if (!r) continue;
    for (const w of r.with || []) if (vis.has(w.id) && par.has(w.id)) par.set(find(w.id), find(t.id));
  }
  const g = new Map();
  for (const id of par.keys()) {
    const k = find(id);
    if (!g.has(k)) g.set(k, []);
    g.get(k).push(vis.get(id));
  }
  return g;                                                                                    // Wurzel -> Touren (nur Touren aus REP; Gruppen mit nur einer sichtbaren Tour werden unten wie normale Zeilen behandelt)
}
function tlGroupRow(ts) {
  const m = [...ts].sort((x, z) => z.start_ts - x.start_ts),                                    // neueste zuerst
    t = m[0],
    pic = m.find(x => x.photos > 0) || t,
    key = t.id,
    open = TLBX.has(key),
    inner = _tourRowR(t).replace(/^<a[^>]*>|<\/a>\s*$/g, "");
  let h = inner.replace(/(<div class="nm">[\s\S]*?)(<\/div>)/, `$1 ${repBadge(m.length, repHidden(m, TL_VIS || new Set(m.map(x => x.id))), `${m.length} Touren dieser Strecke in der Liste`)}$2`);
  h = h.replace(/(<div class="s">)<span>[^<]*<\/span>/, `$1<span class="trgz">zuletzt ${fmtDatumKurz(t.date)}</span>`);
  if (pic !== t) h = h.replace(trThumb(t), trThumb(pic));
  return `<div class="trg${open ? " open" : ""}" data-g="${esc(key)}"><button type="button" class="tr trgb${trfOn() ? " trf" : ""}" data-tid="${esc(pic.id)}" aria-expanded="${open}" aria-controls="trg-${esc(key)}" title="Einzelne Touren dieser Strecke ein-/ausklappen">${h}<span class="trgc" aria-hidden="true"></span></button>
    <div class="trgl" id="trg-${esc(key)}" role="group" aria-label="Touren dieser Strecke"${open ? "" : " hidden"}>${m.map(_tourRowR).join("")}</div></div>`;
}
function tlRows(a, lim) {
  TL_VIS = new Set(a.map(t => t.id));
  try {
    return tlRows0(a, lim);
  } finally {
    TL_VIS = null;
  }
}
function tlRows0(a, lim) {
  const on = tlBuendelOn() && Object.keys(REP).length > 0;
  if (!on) return {html: a.slice(0, lim).map(tourRow).join(""), more: a.length > lim, groups: 0};
  const g = tlGroups(a),
    root = new Map();
  g.forEach((ts, k) => ts.length > 1 && ts.forEach(t => root.set(t.id, k)));
  const rows = [],
    done = new Set();
  let groups = 0;
  for (const t of a) {
    const k = root.get(t.id);
    if (k === undefined) rows.push(() => tourRow(t));
    else if (!done.has(k)) {
      done.add(k);
      groups++;
      rows.push(() => tlGroupRow(g.get(k)));
    }
  }
  return {html: rows.slice(0, lim).map(f => f()).join(""), more: rows.length > lim, groups};
}
function tlBundleBar(R) {
  const b = $("#tlbd");
  if (!b) return;
  const any = Object.keys(REP).length > 0;
  b.hidden = !any;
  if (!any) return;
  if (!b.firstChild) {
    b.innerHTML = `<label class="chk" title="Mehrfach gelaufene Strecken als eine Zeile zeigen (gilt nur auf diesem Gerät)"><input type="checkbox" id="tlbdc"> <span>Wiederholungen bündeln</span></label>`;
    $("#tlbdc").onchange = e => {
      try {
        localStorage.setItem("mt_tlbuendel", e.target.checked ? "1" : "0");
      } catch (err) {}
      if ($("#q")) $("#q").dispatchEvent(new Event("input"));
    };
  }
  $("#tlbdc").checked = tlBuendelOn();
}
document.addEventListener("click", e => {
  const b = e.target.closest && e.target.closest("button.trgb");
  if (!b) return;
  const g = b.closest(".trg"),
    o = b.getAttribute("aria-expanded") !== "true";
  b.setAttribute("aria-expanded", String(o));
  g.classList.toggle("open", o);
  g.querySelector(".trgl").hidden = !o;
  o ? TLBX.add(g.dataset.g) : TLBX.delete(g.dataset.g);
  tlBxSave();
});
const _tourRep = VIEWS.tour;
VIEWS.tour = async (id, q) => {
  await _tourRep(id, q);
  const go = () => {
    if (location.hash.includes(id)) showRepNote(id);
  };
  if (window.REPP) window.REPP.then(go);   // nicht warten: die Auswertung kann bei großen Bibliotheken dauern
  else go();
};
function showRepNote(id) {
  const t = BY[id],
    r = REP[id],
    w = $("#ewarn");
  if (!t || !r || !w || $("#repnote")) return;
  const rank = 1 + r.with.filter(x => x.start_ts < r.start_ts).length,
    ds = ts => fmtDatumKurz(ts);
  w.insertAdjacentHTML(
    "beforebegin",
    `<div id="repnote" class="mn4-0-10" data-sym>🔁 Diese Strecke bist du schon <b>${r.n}-mal</b> gegangen – diese Tour war das <b>${rank}. Mal</b>. <span class="mut">Weitere: ${r.with
      .map(x => `<a href="#/tour/${esc(x.id)}">${ds(x.start_ts)}</a>`)
      .join(", ")}</span></div>`
  );
}
