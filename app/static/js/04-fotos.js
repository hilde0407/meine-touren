/* ---------- Fotos ---------- */
let PH_LIST = [],
  LB_I = 0;
function openLb(list, i) {
  PH_LIST = list;
  LB_I = i;
  showLb();
  $("#lb").classList.add("on");
}
/* Bildadresse; mit Version (p.v aus /api/photos, 3.51.0) darf der Browser das Bild behalten, ohne jedes Mal nachzufragen */
const picSrc = (p, size) => `/pic/${p.id}?size=${size}${p.v ? `&v=${p.v}` : ""}`;
function showLb() {
  const p = PH_LIST[LB_I];
  if (!p) return;
  lbkFlush();
  lbkShow(p);
  $("#lbi").src = p.src || picSrc(p, 2000);
  $("#lbc").textContent =
    `${p.tour_name ? p.tour_name + " · " : ""}${fmtDatum(p.taken_ts, {zeit: true})} · ${LB_I + 1}/${PH_LIST.length}`;
}
/* 3.93.0 Kommentar im Foto-Viewer. Datenmodell: mehrere Kommentare je Foto (Tabelle photo_comments; Gäste einer geteilten Diashow und die Erzählung legen weitere an).
   Der Viewer bearbeitet EINEN: den neuesten eigenen (nicht von einem Gast) – das ist der, der als Untertitel auf dem Fernseher erscheint, solange kein Gast einen neueren schreibt.
   Betrachter sehen den neuesten Kommentar nur. Tippt jemand und blättert weiter oder schließt, wird der Text gespeichert (leer löscht nie: dafür gibt es „Löschen“). */
const lbT = s => (typeof window.TL === "function" ? window.TL(s) : s);
const LBK = {id: 0, own: null, newest: null, n: 0, open: false, fokus: false, seq: 0, busy: false, max: 500};
const lbkGast = c => / \(Gast\)$/.test((c && c.author) || "");
const lbkHint = t => { const h = $("#lbkh"); if (h) { h.textContent = t; h.title = t; } };
/* 3.94.1 Standard: nur ein schmaler Knopf (Sprechblase, neuester Kommentar einzeilig, Zähler ab 2). Erst Druck klappt Liste/Eingabe auf, erneuter Druck zu (speichert einen getippten Text). */
function lbkPreview() {
  const ro = isViewer(), t = LBK.newest ? LBK.newest.text.replace(/\s+/g, " ") : "", b = $("#lbkb"), p = $("#lbkp"), c = $("#lbkc");
  p.textContent = t || lbT(ro ? "Kein Kommentar" : "Kommentar hinzufügen"); p.classList.toggle("leer", !t);
  c.hidden = LBK.n < 2; c.textContent = LBK.n;
  const a = lbT(LBK.open ? "Kommentar ausblenden" : "Kommentar anzeigen") + (t ? ": " + t : "");
  b.title = lbT(LBK.open ? "Kommentar ausblenden" : "Kommentar anzeigen"); b.setAttribute("aria-label", a.length > 120 ? a.slice(0, 120) + "…" : a);
  b.setAttribute("aria-expanded", LBK.open ? "true" : "false");
}
function lbkOpen(on, fokus) {
  if (!on && LBK.open) lbkFlush();
  LBK.open = on; $("#lb").classList.toggle("ko", on); lbkPreview();
  if (on && fokus !== false && !isViewer()) { if ($("#lbkt").disabled) LBK.fokus = true; else $("#lbkt").focus(); }
  if (!on && document.activeElement === $("#lbkt")) $("#lbkt").blur();
}
function lbkRender() {
  const ta = $("#lbkt"), v = ta.value.trim(), own = LBK.own;
  $("#lbkn").textContent = `${ta.value.length}/${LBK.max}`;
  $("#lbks").disabled = LBK.busy || !v || (!!own && own.text === v);
  $("#lbkd").disabled = LBK.busy || !own;
}
function lbkShow(p) {
  const lb = $("#lb"), box = $("#lbk"), ok = !!(p && p.id && !p.src);
  lb.classList.toggle("mk", ok);
  box.hidden = !ok;
  LBK.id = ok ? +p.id : 0; LBK.own = LBK.newest = null; LBK.n = 0; LBK.fokus = false;
  lb.classList.toggle("ko", ok && LBK.open);
  if (!ok) return;
  const ro = isViewer(), ta = $("#lbkt"), seq = ++LBK.seq;
  box.classList.toggle("ro", ro);
  ta.placeholder = lbT("Kommentar schreiben …"); ta.value = ""; ta.disabled = true; $("#lbkv").textContent = ""; $("#lbkv").dataset.leer = lbT("Kein Kommentar");
  lbkHint(""); lbkRender(); lbkPreview();
  api(`/api/photos/${p.id}/comments`).then(l => {
    if (seq !== LBK.seq) return;                                    // inzwischen anderes Foto
    l = Array.isArray(l) ? l : []; LBK.n = l.length;
    LBK.newest = l[l.length - 1] || null;
    LBK.own = l.filter(c => !lbkGast(c)).pop() || null;
    lbkPreview();
    if (ro) { $("#lbkv").textContent = LBK.newest ? LBK.newest.text : ""; return; }
    ta.value = LBK.own ? LBK.own.text : ""; ta.disabled = false;
    if (LBK.fokus) { LBK.fokus = false; ta.focus(); }          // nur direkt nach dem Aufklappen, nicht beim Blättern (Pfeiltasten)
    lbkHint(LBK.newest && lbkGast(LBK.newest) ? "Auf dem Fernseher steht der neuere Kommentar eines Gastes." : "Der neueste Kommentar erscheint als Untertitel auf dem Fernseher.");
    lbkRender();
  }).catch(() => { if (seq === LBK.seq && !ro) { ta.disabled = false; lbkRender(); } });
}
async function lbkSave(manuell) {
  const id = LBK.id, ta = $("#lbkt");
  if (!id || isViewer() || ta.disabled) return;
  const v = ta.value.trim(), own = LBK.own;
  if (!v || (own && own.text === v)) return;
  LBK.busy = true; lbkRender();
  try {
    const r = own ? await api(`/api/comments/${own.id}`, {method: "PUT", body: JSON.stringify({text: v})}) : await api(`/api/photos/${id}/comments`, {method: "POST", body: JSON.stringify({text: v})});
    if (LBK.id === id) { if (!own) LBK.n++; LBK.own = r; if (!LBK.newest || LBK.newest.id === r.id || !lbkGast(LBK.newest)) LBK.newest = r; ta.value = r.text; lbkHint(lbT("Kommentar gespeichert")); lbkPreview(); }
  } catch (e) { if (manuell) uiAlert({title: lbT("Kommentar nicht gespeichert"), text: e.message || "Fehler"}); }
  LBK.busy = false;
  if (LBK.id === id) lbkRender();
}
function lbkFlush() { if (LBK.id && !LBK.busy) lbkSave(false); }
async function lbkDel() {
  const id = LBK.id, own = LBK.own;
  if (!id || !own) return;
  if (!(await uiConfirm({title: "Kommentar löschen?", text: "Der Kommentar zu diesem Foto wird gelöscht. Das lässt sich nicht rückgängig machen.", ok: "Löschen", danger: true}))) return;
  try { await api(`/api/comments/${own.id}`, {method: "DELETE"}); } catch (e) { uiAlert({title: lbT("Kommentar nicht gelöscht"), text: e.message || "Fehler"}); return; }
  if (LBK.id !== id) return;
  LBK.own = null; $("#lbkt").value = ""; if (LBK.newest && LBK.newest.id === own.id) LBK.newest = null;
  LBK.n = Math.max(0, LBK.n - 1); lbkPreview();
  lbkHint(lbT("Kommentar gelöscht")); lbkRender();
}
function closeLb() { lbkFlush(); LBK.id = 0; LBK.seq++; LBK.open = false; $("#lb").classList.remove("on", "ko"); }
{
  const ta = $("#lbkt");
  ta.oninput = lbkRender;
  $("#lbkb").onclick = () => lbkOpen(!LBK.open);
  $("#lbks").onclick = () => lbkSave(true);
  $("#lbkd").onclick = lbkDel;
}
function bindThumbs(box, list) {
  box.querySelectorAll("img[data-i]").forEach(im => (im.onclick = () => openLb(list, +im.dataset.i)));
}
$("#lb").onclick = e => {
  const a = e.target.closest && e.target.closest("[data-a]") ? e.target.closest("[data-a]").dataset.a : e.target.dataset.a;
  if (a === "next") {
    LB_I = (LB_I + 1) % PH_LIST.length;
    showLb();
  } else if (a === "prev") {
    LB_I = (LB_I - 1 + PH_LIST.length) % PH_LIST.length;
    showLb();
  } else if (a === "close" || e.target.id === "lb") closeLb();
};
addEventListener("keydown", e => {
  if (!$("#lb").classList.contains("on")) return;
  if (e.key === "Escape") { if (document.querySelector(".uidlg")) return; closeLb(); }
  if (e.target && e.target.id === "lbkt") return;                  // im Kommentarfeld bewegen die Pfeiltasten den Cursor
  if (e.key === "ArrowRight") {
    LB_I = (LB_I + 1) % PH_LIST.length;
    showLb();
  }
  if (e.key === "ArrowLeft") {
    LB_I = (LB_I - 1 + PH_LIST.length) % PH_LIST.length;
    showLb();
  }
});

VIEWS.photos = async (_, q) => {
  PHINFO = await api("/api/photo-info");
  if (!PHINFO.count) {
    $("#main").innerHTML =
      `<div class="empty"><h2>Noch keine Fotos</h2><p>Importiere einen Ordner mit Fotos – sie werden nach Aufnahmezeit und Aufnahmeort deinen Touren zugeordnet.</p><p><button class="btn" id="pimp">Fotos importieren …</button></p></div>`;
    $("#pimp").onclick = () => photoImportModal();
    return;
  }
  /* 3.68.0 Filter „Gebiet“ (wie in der Tourenliste: Auswahlfeld mit Blatt, Adresse ?g=<Kennung>): die Fotos der Touren, die im Gebiet liegen (Gebiete.von der Tour; ein Foto ohne Tour hat kein Gebiet).
     Ohne gewähltes Jahr öffnet die Seite das neueste Jahr, in dem es dort Fotos gibt; Jahre ohne Fotos im Gebiet sind blasser. */
  const gl = gebietListe(), G = gl.some(x => x.id === q.get("g")) ? q.get("g") : "", GX = G && Gebiete.nach[G],
    gy = G ? new Set(TOURS.filter(t => t.photos > 0 && inGebiet(t, G)).map(t => t.y)) : null,
    Y = +(q.get("y") || (G && PHINFO.years.find(y => gy.has(y))) || PHINFO.years[0]),
    gq = G ? `&g=${encodeURIComponent(G)}` : "";
  $("#main").innerHTML =
    `<div class="sec mt0"><h2>Fotos</h2><span class="sub">${fmtAnzahl(PHINFO.count, "Foto", "Fotos")}, ${nf(PHINFO.assigned, 0)} einer Tour zugeordnet</span>${PHINFO.undated ? `<span class="chip" style="cursor:default;background:#f6e3b4;color:#5a4300" title="Diese Fotos enthalten keine Aufnahmezeit im Foto. Es wird das Dateidatum benutzt (meist der Exportzeitpunkt); sie werden deshalb nicht automatisch einer Tour zugeordnet. Mit dem Foto-Zeit-Abgleich (mac/foto_zeit_abgleich.py) lässt sich die echte Zeit aus den RAW-Originalen nachtragen." data-sym>⚠ ${nf(PHINFO.undated, 0)} ohne Aufnahmezeit</span>` : ""}<span class="sp"></span><button class="btn" id="pimp">Fotos importieren …</button><a class="btn alt" target="_blank" href="slideshow.html?year=${Y}">Diashow ${Y}</a><a class="btn ghost" target="_blank" href="slideshow.html?random=1">Zufall</a>${gl.length ? `<div class="filters pgflt" id="pgfl"><select data-gsheet id="pgg" title="Gebiet" aria-label="Gebiet">${gebietOpts(G)}</select>${G ? `<a class="gblink" id="pggsee" href="#/area/${encodeURIComponent(G)}">Gebiet ansehen ›</a>` : ""}</div>` : ""}</div>
   <div class="years">${PHINFO.years.map(y => `<button data-y="${y}" class="${y === Y ? "on" : ""}${gy && !gy.has(y) ? " pgoff" : ""}"${gy && !gy.has(y) ? ' title="Keine Fotos in diesem Gebiet"' : ""}>${y}</button>`).join("")}</div><div id="pg" class="mt26"></div>`;
  $("#pimp").onclick = () => photoImportModal();
  $(".years").onclick = e => e.target.dataset.y && (location.hash = `#/photos?y=${e.target.dataset.y}${gq}`);
  const pgg = $("#pgg");
  if (pgg) pgg.onchange = () => (location.hash = `#/photos?y=${Y}${pgg.value ? "&g=" + encodeURIComponent(pgg.value) : ""}`);
  let ph = await api(`/api/photos?year=${Y}&limit=4000`);
  if (G) ph = ph.filter(p => BY[p.tour_id] && inGebiet(BY[p.tour_id], G));
  PH_LIST = ph;
  if (G && !ph.length) {
    $("#pg").innerHTML = `<p class="mut pgnone" role="status">Im Jahr ${Y} gibt es keine Fotos in ${esc(GX ? GX.name : "diesem Gebiet")}. Fotos ohne Tour haben kein Gebiet. <a href="#/photos?y=${Y}">Alle Gebiete</a></p>`;
    return;
  }
  const groups = new Map();
  ph.forEach(p => {
    const k = p.tour_id || "-";
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(p);
  });
  $("#pg").innerHTML = [...groups.entries()]
    .map(([k, a]) => {
      const t = BY[k];
      return `<div class="pgroup"><div class="ph"><h3>${t ? `<a href="#/tour/${k}">${esc(t.name)}</a>` : "Ohne Tour"}</h3><span>${t ? fmtDatum(t.date) : fmtDatumKurz(a[0].taken_ts)}, ${fmtAnzahl(a.length, "Foto", "Fotos")}</span><span class="sp"></span>${t ? `<a class="btn ghost sm" target="_blank" href="slideshow.html?tour=${k}">Diashow</a>` : ""}</div>
    <div class="thumbs">${a.map(p => `<div class="th"><img loading="lazy" src="${picSrc(p, 400)}" data-i="${ph.indexOf(p)}"><span class="cap">${fmtDatumKurz(p.taken_ts, {zeit: true})}${p.manual === 1 ? " " + symHtml("📌", 14) : ""}</span></div>`).join("")}</div></div>`;
    })
    .join("");
  bindThumbs($("#pg"), ph);
  photoSelect(ph, Y);
};

/* ---------- Fotos manuell zuordnen ---------- */
function photoSelect(ph, Y, o = {box: "#pg", anchor: ".sec .sp"}) {
  const BOX = o.box;
  const sel = new Set();
  let on = false;
  document.body.classList.remove("selmode");
  document.querySelectorAll(".seltb").forEach(x => x.remove());
  const tb = document.createElement("div");
  tb.className = "seltb";
  tb.style.display = "none";
  document.body.appendChild(tb);
  const btn = document.createElement("button");
  btn.className = "btn ghost";
  btn.textContent = "Fotos zuordnen";
  btn.title = "Fotos auswählen: Klick auf ein Foto wählt dieses und alle späteren des Tages, mit Umschalttaste dieses und alle früheren; danach einzelne Fotos per Klick an- oder abwählen";
  $(o.anchor).after(btn);
  if (o.tour) {
    btn.textContent = "Fotos bearbeiten";
    btn.style.marginLeft = "12px";
  }
  const paint = () => {
    document.querySelectorAll(BOX + " img[data-i]").forEach(im => im.classList.toggle("sel", sel.has(ph[+im.dataset.i].id)));
    tb.style.display = on ? "" : "none";
    tb.innerHTML = `<b>${sel.size}</b> ausgewählt ${sel.size ? "" : `<span class="mut fs13">Foto anklicken: dieses und alle späteren des Tages · mit ⇧ Umschalttaste: dieses und alle früheren</span> `}<button class="btn sm" data-a="assign" ${sel.size ? "" : "disabled"}>${o.tour ? "Andere Tour …" : "Einer Tour zuordnen …"}</button>${o.tour ? `<button class="btn alt sm" data-a="rm" ${sel.size ? "" : "disabled"}>Aus dieser Tour entfernen</button>` : `<button class="btn alt sm" data-a="un" ${sel.size ? "" : "disabled"}>Zuordnung lösen</button>`}<button class="btn alt sm" data-a="shift" ${sel.size ? "" : "disabled"} title="Aufnahmezeit der gewählten Fotos verschieben, z. B. Zeitzone einer Reise korrigieren">Zeit verschieben …</button><button class="btn alt sm" data-a="del" ${sel.size ? "" : "disabled"} data-danger>Löschen …</button><button class="btn alt sm" data-a="off">Fertig</button>`;
    btn.classList.toggle("on", on);
  };
  btn.onclick = () => {
    on = !on;
    if (!on) sel.clear();
    document.body.classList.toggle("selmode", on);
    if (o.onMode) o.onMode(on);          // Tourseite: Auswahl öffnet das volle Raster
    paint();
  };
  $(BOX)._selPaint = paint;               // nachgeladene Rasterseiten zeigen die Auswahl gleich mit
  $(BOX).addEventListener(
    "click",
    e => {
      if (!on) return;
      const im = e.target.closest("img[data-i]");
      if (im) {
        e.stopPropagation();
        e.preventDefault();
        const p0 = ph[+im.dataset.i],
          id = p0.id;
        if (!sel.size) {
          // erstes Foto: alle Fotos desselben Tages ab diesem (einschließlich) vorauswählen – mit Umschalttaste alle bis zu diesem
          const dk = x => fmtDatumKurz(x.taken_ts),
            k = dk(p0),
            i0 = +im.dataset.i,
            after = (x, i) => x.taken_ts > p0.taken_ts || (x.taken_ts === p0.taken_ts && i >= i0),
            before = (x, i) => x.taken_ts < p0.taken_ts || (x.taken_ts === p0.taken_ts && i <= i0);
          ph.forEach((x, i) => {
            if (dk(x) === k && (e.shiftKey ? before(x, i) : after(x, i))) sel.add(x.id);
          });
        } else sel.has(id) ? sel.delete(id) : sel.add(id);
        paint();
        return;
      }
      const g = e.target.closest("[data-g]");
      if (g) {
        const grp = g.closest(".pgroup");
        const ids = [...grp.querySelectorAll("img[data-i]")].map(i => ph[+i.dataset.i].id);
        const all = ids.every(i => sel.has(i));
        ids.forEach(i => (all ? sel.delete(i) : sel.add(i)));
        paint();
      }
    },
    true
  );
  if (!o.tour)
    document.querySelectorAll("#pg .pgroup .ph").forEach(h => {
      const b = document.createElement("button");
      b.className = "btn ghost sm gsel";
      b.dataset.g = "1";
      b.textContent = "Gruppe wählen";
      h.appendChild(b);
    });
  tb.onclick = async e => {
    const a = e.target.closest && e.target.closest("[data-a]") ? e.target.closest("[data-a]").dataset.a : e.target.dataset.a;
    if (!a) return;
    if (a === "off") return btn.click();
    const ids = [...sel];
    if (a === "shift") return shiftDialog(ids.map(i => ph.find(p => p.id === i)).filter(Boolean), () => route());
    if (a === "del") {
      if (
        !await uiConfirm({text: `${fmtAnzahl(ids.length, "Foto", "Fotos")} endgültig löschen?\n\nGelöscht wird die Kopie in Meine Touren (nicht dein Original auf dem Rechner). Die Fotos werden beim nächsten Import nicht erneut übernommen.`, danger: true, ok: "Löschen"})
      )
        return;
      await api("/api/photo-delete", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({ids})});
      PHINFO = await api("/api/photo-info").catch(() => PHINFO);
      return route();
    }
    if (a === "rm") {
      if (
        !await uiConfirm({text: `${fmtAnzahl(ids.length, "Foto", "Fotos")} aus dieser Tour entfernen?\n\nSie werden keiner Tour mehr zugeordnet (auch nicht automatisch) und erscheinen unter „Fotos“ bei „Ohne Tour“.`, danger: true, ok: "Entfernen"})
      )
        return;
      await api("/api/photo-unassign", {
        method: "POST",
        headers: {"content-type": "application/json"},
        body: JSON.stringify({ids, exclude: true}),
      });
      return route();
    }
    if (a === "un") {
      const rs = await uiConfirm({title: "Zeitkorrektur ebenfalls zurücksetzen?", text: "Zeitkorrektur dieser Fotos ebenfalls zurücksetzen?\n\nWer „Nur Zuordnung lösen“ wählt oder abbricht, löst nur die Zuordnung; danach werden die Fotos wieder automatisch nach Zeit zugeordnet.", ok: "Zuordnung lösen und Zeitkorrektur zurücksetzen", cancel: "Nur Zuordnung lösen"});
      await api("/api/photo-unassign", {
        method: "POST",
        headers: {"content-type": "application/json"},
        body: JSON.stringify({ids, reset_time: rs}),
      });
      return route();
    }
    assignDialog(
      ids.map(i => ph.find(p => p.id === i)),
      async () => route()
    );
  };
  paint();
}
function shiftDialog(sp, done) {
  const first = sp.slice().sort((a, b) => a.taken_ts - b.taken_ts)[0];
  const m = uiModal(`<h2>Zeit von ${sp.length} Foto${sp.length > 1 ? "s" : ""} verschieben</h2>
   <p class="mut fs14">Alle gewählten Fotos wandern um denselben Betrag, ihre Abstände bleiben gleich. Typischer Fall: Kamera stand auf deutscher Zeit, die Reise lag in einer anderen Zeitzone (z. B. Kanaren: 1 Stunde früher).<br>Das erste gewählte Foto hat jetzt: <b>${fmtDatumKurz(first.taken_ts, {zeit: true})}</b></p>
   <div class="row m8-0"><button class="btn alt sm" data-p="-3600">−1 Std.</button><button class="btn alt sm" data-p="3600">+1 Std.</button><button class="btn alt sm" data-p="-7200">−2 Std.</button><button class="btn alt sm" data-p="7200">+2 Std.</button></div>
   <div class="row aic g8"><select id="shs"><option value="1">später (+)</option><option value="-1">früher (−)</option></select><input id="shh" type="number" min="0" value="0" style="width:70px"> Std. <input id="shm" type="number" min="0" max="59" value="0" style="width:70px"> Min.</div>
   <p class="mut fs14 mt8" id="shp"></p>
   <div id="sher" class="bad"></div><div class="uifoot"><button class="btn ghost" id="shno">Abbrechen</button><button class="btn" id="shok">Verschieben</button></div>`);
  const delta = () => (+m.querySelector("#shs").value || 1) * ((+m.querySelector("#shh").value || 0) * 3600 + (+m.querySelector("#shm").value || 0) * 60);
  const upd = () => {
    const d = delta();
    m.querySelector("#shp").textContent = d ? `Neue Zeit des ersten Fotos: ${fmtDatumKurz((first.taken_ts + d), {zeit: true})}` : "";
  };
  m.querySelectorAll("[data-p]").forEach(b => (b.onclick = () => {
    const v = +b.dataset.p;
    m.querySelector("#shs").value = v < 0 ? "-1" : "1";
    m.querySelector("#shh").value = Math.floor(Math.abs(v) / 3600);
    m.querySelector("#shm").value = Math.floor((Math.abs(v) % 3600) / 60);
    upd();
  }));
  ["shs", "shh", "shm"].forEach(i => (m.querySelector("#" + i).oninput = upd));
  m.querySelector("#shno").onclick = () => m.remove();
  m.querySelector("#shok").onclick = async () => {
    const d = delta();
    if (!d) return (m.querySelector("#sher").textContent = "Bitte einen Zeitversatz eingeben.");
    try {
      await api("/api/photo-shift-ids", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({ids: sp.map(p => p.id), delta_s: d})});
      m.remove();
      await done();
    } catch (e) {
      m.querySelector("#sher").textContent = e.message;
    }
  };
  upd();
}
let assignDialog = function (sp, done) {
  const first = sp.slice().sort((a, b) => a.taken_ts - b.taken_ts)[0];
  const tours = TOURS.slice().sort((a, b) => Math.abs(a.start_ts - first.taken_ts) - Math.abs(b.start_ts - first.taken_ts));
  const m = uiModal(`<h2>${sp.length} Foto${sp.length > 1 ? "s" : ""} zuordnen</h2>
   <div class="field"><label>Tour (nächstgelegene zuerst)</label><select id="at">${tours.map(t => `<option value="${t.id}">${fmtDatumKurz(t.date)} · ${esc(t.name)} (${sName(t.sport)})</option>`).join("")}</select></div>
   <label class="chk"><input type="checkbox" id="as"> Zeit der Fotos anpassen: Das erste gewählte Foto (${fmtDatumKurz(first.taken_ts, {zeit: true})}) wurde</label>
   <div id="aso" class="m6-0-0-24" style="display:none"><input id="am" type="number" value="0" step="5" style="width:80px"> Minuten nach dem Start der Tour aufgenommen.
     <div class="field"><label>Zeitversatz anwenden auf</label><select id="asc"><option value="selected">nur die gewählten Fotos</option><option value="day">alle Fotos desselben Aufnahmetags</option><option value="unassigned">alle noch nicht zugeordneten Fotos</option></select></div>
     <div class="mut fs14" id="ap"></div></div>
   <div id="aer" class="bad"></div><div class="uifoot"><button class="btn ghost" id="ano">Abbrechen</button><button class="btn" id="aok">Zuordnen</button></div>`);
  const upd = () => {
    $("#aso").style.display = $("#as").checked ? "" : "none";
    const t = BY[$("#at").value];
    const off = Math.round(t.start_ts + (+$("#am").value || 0) * 60 - first.taken_ts);
    const a = Math.abs(off),
      [h, mi] = hmParts(a);
    $("#ap").textContent = `Zeitversatz: ${off < 0 ? "−" : "+"}${h > 23 ? Math.floor(h / 24) + " Tage " + (h % 24) : h}\u00a0Std. ${mi}\u00a0Min.`;
  };
  ["at", "as", "am", "asc"].forEach(i => ($("#" + i).oninput = upd));
  upd();
  $("#ano").onclick = () => m.remove();
  $("#aok").onclick = async () => {
    try {
      const r = await api("/api/photo-assign", {
        method: "POST",
        headers: {"content-type": "application/json"},
        body: JSON.stringify({
          ids: sp.map(p => p.id),
          tour_id: $("#at").value,
          shift: $("#as").checked,
          minutes: +$("#am").value || 0,
          scope: $("#asc").value,
        }),
      });
      m.remove();
      await done(r);
    } catch (e) {
      $("#aer").textContent = e.message;
    }
  };
};

/* ---------- Foto-Upload im Browser ---------- */
function exifDate(buf) {
  // liest DateTimeOriginal aus dem JPEG-Kopf
  const v = new DataView(buf);
  if (v.getUint16(0) !== 0xffd8) return null;
  let o = 2;
  while (o + 4 < v.byteLength) {
    const m = v.getUint16(o),
      len = v.getUint16(o + 2);
    if (m === 0xffe1 && v.getUint32(o + 4) === 0x45786966) {
      const t = o + 10,
        le = v.getUint16(t) === 0x4949,
        g16 = x => v.getUint16(x, le),
        g32 = x => v.getUint32(x, le);
      const ifd = (off, tag) => {
        const n = g16(t + off);
        for (let i = 0; i < n; i++) {
          const e = t + off + 2 + i * 12;
          if (g16(e) === tag) return e;
        }
        return null;
      };
      const e1 = ifd(g32(t + 4), 0x8769);
      if (e1 === null) return null;
      const e2 = ifd(g32(e1 + 8), 0x9003) ?? ifd(g32(e1 + 8), 0x9004);
      if (e2 === null) return null;
      const so = t + g32(e2 + 8);
      let r = "";
      for (let i = 0; i < 19; i++) r += String.fromCharCode(v.getUint8(so + i));
      return r;
    }
    if ((m & 0xff00) !== 0xff00) break;
    o += 2 + len;
  }
  return null;
}
function exifOffset(buf) {
  // Zeitzonen-Versatz der Aufnahme (OffsetTimeOriginal/OffsetTime, z. B. "+00:00") – ohne ihn wäre die Kamerazeit mehrdeutig
  const v = new DataView(buf);
  if (v.getUint16(0) !== 0xffd8) return null;
  let o = 2;
  while (o + 4 < v.byteLength) {
    const m = v.getUint16(o),
      len = v.getUint16(o + 2);
    if (m === 0xffe1 && v.getUint32(o + 4) === 0x45786966) {
      const t = o + 10,
        le = v.getUint16(t) === 0x4949,
        g16 = x => v.getUint16(x, le),
        g32 = x => v.getUint32(x, le);
      const ifd = (off, tag) => {
        const n = g16(t + off);
        for (let i = 0; i < n; i++) {
          const e = t + off + 2 + i * 12;
          if (g16(e) === tag) return e;
        }
        return null;
      };
      const e1 = ifd(g32(t + 4), 0x8769);
      if (e1 === null) return null;
      for (const tag of [0x9011, 0x9010]) {
        const e = ifd(g32(e1 + 8), tag);
        if (e === null) continue;
        const cnt = g32(e + 4),
          so = cnt > 4 ? t + g32(e + 8) : e + 8;
        let r = "";
        for (let i = 0; i < Math.min(6, cnt); i++) r += String.fromCharCode(v.getUint8(so + i));
        if (/^[+-]\d\d:\d\d$/.test(r)) return r;
      }
      return null;
    }
    if ((m & 0xff00) !== 0xff00) break;
    o += 2 + len;
  }
  return null;
}
function exifGps(buf) {
  // Aufnahmeort (Breite, Länge) aus dem JPEG-Kopf
  const v = new DataView(buf);
  if (v.getUint16(0) !== 0xffd8) return null;
  let o = 2;
  while (o + 4 < v.byteLength) {
    const m = v.getUint16(o),
      len = v.getUint16(o + 2);
    if (m === 0xffe1 && v.getUint32(o + 4) === 0x45786966) {
      const t = o + 10,
        le = v.getUint16(t) === 0x4949,
        g16 = x => v.getUint16(x, le),
        g32 = x => v.getUint32(x, le);
      const find = (off, tag) => {
        const n = g16(t + off);
        for (let i = 0; i < n; i++) {
          const e = t + off + 2 + i * 12;
          if (g16(e) === tag) return e;
        }
        return null;
      };
      const eg = find(g32(t + 4), 0x8825);
      if (eg === null) return null;
      const go = g32(eg + 8);
      const ref = tag => {
        const e = find(go, tag);
        return e === null ? null : String.fromCharCode(v.getUint8(e + 8));
      };
      const rat = tag => {
        const e = find(go, tag);
        if (e === null) return null;
        const p = t + g32(e + 8),
          r = i => g32(p + i * 8) / (g32(p + i * 8 + 4) || 1);
        return r(0) + r(1) / 60 + r(2) / 3600;
      };
      const la = rat(2),
        lo = rat(4);
      if (la === null || lo === null || isNaN(la + lo)) return null;
      return [ref(1) === "S" ? -la : la, ref(3) === "W" ? -lo : lo];
    }
    if ((m & 0xff00) !== 0xff00) break;
    o += 2 + len;
  }
  return null;
}
/* ---------- Foto-Import: ein Dialog (auswählen oder ablegen → Vorschau je Aufnahmetag → importieren) ---------- */
const photoExt = heic => (heic ? /\.(jpe?g|png|webp|hei[cf])$/i : /\.(jpe?g|png|webp)$/i);
async function filesFromDrop(dt) {
  const ents = [...(dt.items || [])].map(i => (i.webkitGetAsEntry ? i.webkitGetAsEntry() : null)).filter(Boolean); // sofort, danach ist dt leer
  const out = [];
  const walk = async (en, path) => {
    if (en.isFile) await new Promise(r => en.file(f => ((f._rp = path + f.name), out.push(f), r()), r));
    else if (en.isDirectory) {
      const rd = en.createReader();
      let all = [];
      for (;;) {
        const b = await new Promise(r => rd.readEntries(r, () => r([])));
        if (!b.length) break;
        all = all.concat(b);
      }
      for (const c of all) await walk(c, path + en.name + "/");
    }
  };
  if (ents.length) for (const e of ents) await walk(e, "");
  else out.push(...dt.files);
  return out;
}
const shiftTxt = s => {
  if (!s) return "";
  const a = Math.abs(Math.round(s / 60)),
    h = Math.floor(a / 60),
    mi = a % 60;
  return `${s < 0 ? "−" : "+"}${h ? h + " Std. " : ""}${mi ? mi + " Min." : h ? "" : "0 Min."}`.trim();
};
function photoImportModal(o = {}) {
  const m = uiModal(`<h2 id="pih"></h2><div id="pib"></div>`);
  const q = s => m.querySelector(s);
  let busy = false,
    stop = false;
  m.noClose = () => busy;
  q(".uibox").classList.add("pimbox");
  const close = async () => {
    if (busy && !(await uiConfirm({title: "Import beenden?", text: "Der Import läuft noch. Bereits importierte Fotos bleiben in der Bibliothek.", ok: "Import beenden", cancel: "Weiterlaufen lassen", danger: true}))) return;
    stop = true;
    m.remove();
    if (/^#\/(photos|tour|admin)/.test(location.hash))
      try {
        route();
      } catch (e) {}
  };
  const body = html => (q("#pib").innerHTML = html);
  const relOf = f => {
    const full = f._rp || f.webkitRelativePath || "",
      p = full.includes("/") ? full.split("/").slice(1).join("/") : `einzeln/${Math.floor(f.lastModified / 1000)}_${f.name}`,
      mm = p.match(/^(.*)\.([^.]+)$/),
      base = mm ? mm[1] : p,
      ext = mm ? mm[2].toLowerCase() : "";
    return /^jpe?g$/.test(ext) || !ext ? base : `${base}~${ext}`; // andere Endungen bekommen einen eigenen Namen (keine Kollision mit gleichnamigem JPG)
  };
  const start = () => {
    q("#pih").textContent = o.tour ? `Fotos zu „${o.tour.name}“ hinzufügen` : "Fotos importieren";
    body(`<div id="pdz" class="br8 p30-16 tac m12-0" style="border:2px dashed var(--ink)"><b>Ordner oder Fotos hierher ziehen</b>
      <div class="mut m8-0-16 fs14">JPG, PNG oder WebP – du musst nichts vorsortieren. Die Fotos werden nach Aufnahmezeit und Aufnahmeort den Touren zugeordnet; du siehst vor dem Import, was wohin kommt. Deine Originale bleiben unverändert, importiert wird eine verkleinerte Kopie.</div>
      <div class="row jcc"><button class="btn" id="pdirb">Ordner wählen …</button><button class="btn alt" id="pfilb">Einzelne Fotos wählen …</button></div></div>
      <input type="file" id="pdir" webkitdirectory multiple hidden><input type="file" id="pfil" accept="image/jpeg,image/png,image/webp" multiple hidden>
      <div class="uifoot"><button class="btn ghost" id="pcx">Schließen</button></div>`);
    const dz = q("#pdz");
    q("#pdirb").onclick = () => q("#pdir").click();
    q("#pfilb").onclick = () => q("#pfil").click();
    q("#pcx").onclick = close;
    q("#pdir").onchange = q("#pfil").onchange = e => {
      const fs = [...e.target.files];
      e.target.value = "";
      if (fs.length) analyse(fs);
    };
    ["dragenter", "dragover"].forEach(ev =>
      dz.addEventListener(ev, e => {
        e.preventDefault();
        dz.style.background = "#f6e3b455";
      })
    );
    dz.addEventListener("dragleave", () => (dz.style.background = ""));
    dz.addEventListener("drop", async e => {
      e.preventDefault();
      dz.style.background = "";
      const fs = await filesFromDrop(e.dataTransfer);
      if (fs.length) analyse(fs);
    });
  };
  const analyse = async (all, withGone = false) => {
    busy = true;
    try {
      const pi = await api("/api/photo-info").catch(() => ({})),
        files = all.filter(f => photoExt(pi.heic).test(f.name) && !f.name.startsWith(".")),
        other = all.length - files.length,
        heic = pi.heic ? 0 : all.filter(f => /\.hei[cf]$/i.test(f.name)).length;
      if (!files.length) {
        busy = false;
        body(`<p>Es wurden keine JPG-, PNG- oder WebP-Fotos gefunden${heic ? ` (${heic} HEIC-Fotos: dieser Server kann sie nicht umwandeln – bitte als JPG exportieren oder auf dem Server <code>pip install pillow-heif</code> ausführen)` : ""}.</p><div class="row"><button class="btn" id="pback">Zurück</button></div>`);
        q("#pback").onclick = start;
        return;
      }
      body(`<p id="ptxt0">Fotos werden geprüft …</p>`);
      const lib = await api("/api/photo-library?split=1"),
        have = new Set(lib.have),
        gone = new Set(lib.deleted),
        fresh = files.filter(f => !have.has(relOf(f)) && (withGone || !gone.has(relOf(f)))),
        deleted = withGone ? 0 : files.filter(f => !have.has(relOf(f)) && gone.has(relOf(f))).length,
        items = [];
      let nodate = 0;
      for (let i = 0; i < fresh.length; i++) {
        if (i % 40 === 0) {
          q("#ptxt0").textContent = `Aufnahmezeiten werden gelesen … ${i} / ${fresh.length}`;
          await new Promise(r => setTimeout(r));
        }
        const f = fresh[i],
          hd = f.type === "image/jpeg" ? await f.slice(0, 262144).arrayBuffer() : null,
          d = new Date(f.lastModified);
        let ed = null,
          gp = null;
        f._o = "";
        f._heic = /\.hei[cf]$/i.test(f.name);
        try {
          ed = hd ? exifDate(hd) : null;
          f._o = (ed && hd && exifOffset(hd)) || "";
        } catch (e) {}
        try {
          gp = hd ? exifGps(hd) : null;
        } catch (e) {}
        if (f._heic) {
          try {
            const fd = new FormData();
            fd.append("file", f, f.name);
            const mt = await api("/api/photo-meta", {method: "POST", body: fd});
            if (mt.ok) {
              ed = mt.t || null;
              f._o = mt.o || "";
              gp = mt.lat != null ? [mt.lat, mt.lng] : null;
            }
          } catch (e) {}
        }
        if (!ed) nodate++;
        f._t = ed || `${d.getFullYear()}:${pad2(d.getMonth() + 1)}:${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`;
        f._gps = gp;
        items.push({k: i, t: f._t, o: f._o, lat: gp ? gp[0] : null, lng: gp ? gp[1] : null});
      }
      const info = {total: files.length, dup: files.length - fresh.length - deleted, deleted, other, heic, nodate, all};
      if (!fresh.length) {
        busy = false;
        body(`<p><b>Nichts zu importieren:</b> ${info.dup ? (info.dup === 1 ? "1 Foto ist schon in der Bibliothek" : `${fmtAnzahl(info.dup, "Foto", "Fotos")} sind schon in der Bibliothek`) : ""}${info.dup && deleted ? " und " : ""}${deleted ? `${fmtAnzahl(deleted, "Foto", "Fotos")} hast du früher gelöscht – ${deleted === 1 ? "es wird" : "sie werden"} deshalb nicht erneut übernommen` : ""}.</p>
          <div class="uifoot"><button class="btn ghost" id="pcx">Schließen</button><button class="btn alt" id="pback">Anderen Ordner wählen</button>${deleted ? `<button class="btn" id="pre">Die ${deleted} gelöschten Fotos erneut importieren</button>` : ""}</div>`);
        if (deleted) q("#pre").onclick = () => analyse(all, true);
        q("#pback").onclick = start;
        q("#pcx").onclick = close;
        return;
      }
      q("#ptxt0").textContent = "Passende Touren werden gesucht …";
      const plan = await api("/api/photo-plan", {
        method: "POST",
        headers: {"content-type": "application/json"},
        body: JSON.stringify({items, tour: o.tour ? o.tour.id : null}),
      });
      busy = false;
      preview(fresh, plan, info);
    } catch (e) {
      busy = false;
      console.error(e);
      body(`<p class="bad">Fehler beim Prüfen: ${esc((e && e.message) || String(e))}</p><div class="row"><button class="btn" id="pback">Zurück</button></div>`);
      q("#pback").onclick = start;
    }
  };
  const preview = (fresh, plan, info) => {
    const days = plan.days,
      rows = days.map((d, i) => {
        const ch = [];
        if (d.status === "ok" && !o.tour) ch.push({v: "time", t: `Nach Uhrzeit zuordnen${d.names && d.names.length ? " → " + d.names.join(", ") : ""}${d.matched < d.n ? ` (${d.matched} von ${d.n} passen zeitlich)` : ""}`});
        d.options.forEach((p, j) =>
          ch.push({
            v: "o" + j,
            t: `${p.name} · ${p.start} · ${p.matched} von ${d.n} passen${p.shift_s ? ` · Zeit ${shiftTxt(p.shift_s)}${p.by_gps ? " (per GPS)" : ""}` : ""}${p.gap_min ? ` · nächstes Foto ${p.gap_min} min außerhalb` : ""}${p.dist_km != null ? ` · ${p.dist_km}\u00a0km vom Aufnahmeort` : ""}`,
          })
        );
        ch.push({v: "none", t: "Ohne Tour importieren (erscheint unter „Ohne Tour“)"});
        ch.push({v: "skip", t: "Nicht importieren"});
        let def = ch.some(c => c.v === "time") ? "time" : null;
        if (!def && d.options.length && (o.tour || d.options[0].matched >= d.n * 0.5)) def = "o0";
        if (!def) def = plan.only ? "skip" : "none";
        return {d, ch, def};
      });
    q("#pih").textContent = o.tour ? `Fotos zu „${o.tour.name}“ hinzufügen` : "Fotos importieren";
    body(`<p>${fmtAnzahl(info.total, "Foto", "Fotos")} gefunden, davon <b>${fresh.length}</b> zu importieren${info.dup ? ` (${info.dup} schon vorhanden)` : ""}${info.deleted ? ` · <a href="#" id="pre">${info.deleted} früher gelöschte ebenfalls importieren</a>` : ""}.${info.nodate ? ` <span class="mut">${info.nodate} ohne Aufnahmezeit im Foto – dort gilt das Dateidatum.</span>` : ""}${info.heic ? ` <span class="mut">${info.heic} HEIC-Fotos werden übersprungen (Server ohne pillow-heif; bitte als JPG exportieren).</span>` : ""}</p>
      <p class="mut fs14">So werden die Fotos nach Aufnahmetag zugeordnet. Pro Tag kannst du die Auswahl ändern.</p>
      ${rows
        .map(
          (r, i) => `<div class="panel m10-0"><div class="g12 fxw aib dfx"><b>${r.d.day.split("-").reverse().join(".")}</b><span>${r.d.n} Foto${r.d.n > 1 ? "s" : ""}</span>${r.d.gps ? `<span class="mut fs13">${r.d.gps} mit Aufnahmeort</span>` : ""}${r.d.status === "ask" && r.d.reason ? `<span class="mut fs13">· ${esc(r.d.reason)}</span>` : ""}</div>
          <select data-r="${i}" class="w100 mt6">${r.ch.map(c => `<option value="${c.v}" ${c.v === r.def ? "selected" : ""}>${esc(c.t)}</option>`).join("")}</select>
          <div class="mt6"><button class="btn ghost sm" data-mp="${i}">Auf der Karte ansehen</button></div><div data-map="${i}" class="mt8 br6 ovh" style="display:none;height:230px"></div></div>`
        )
        .join("")}
      <div class="uifoot"><span class="mut" id="pisum"></span><span class="sp"></span><button class="btn ghost" id="pcx">Abbrechen</button><button class="btn" id="pigo">Importieren</button></div>`);
    if (q("#pre"))
      q("#pre").onclick = e => {
        e.preventDefault();
        analyse(info.all, true);
      };
    const val = i => q(`select[data-r="${i}"]`).value;
    // Kartenvorschau: Strecke der gewählten Tour und die Stellen, an denen die Fotos nach ihrer Zeit lägen
    const maps = {};
    const photoTs = f => {
      const t = f._t,
        n = [+t.slice(0, 4), +t.slice(5, 7) - 1, +t.slice(8, 10), +t.slice(11, 13), +t.slice(14, 16), +t.slice(17, 19)];
      if (f._o) {
        const sg = f._o[0] === "-" ? -1 : 1;
        return Date.UTC(...n) / 1000 - sg * (+f._o.slice(1, 3) * 3600 + +f._o.slice(4, 6) * 60);
      }
      // Aufnahmezeit ohne Zeitzonenangabe: in der Zeitzone des Servers lesen (nicht in der des Browsers, z. B. auf Reisen)
      const z = window._srvTz;
      if (z) {
        const off = ms => {
          const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", {timeZone: z, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", second: "numeric"}).formatToParts(new Date(ms)).map(x => [x.type, +x.value]));
          return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - ms;
        };
        const g = Date.UTC(...n);
        return (g - off(g - off(g))) / 1000;
      }
      return new Date(...n).getTime() / 1000;
    };
    const drawMap = async i => {
      if (!window._srvTz) window._srvTz = (await api("/api/photo-info").catch(() => ({}))).tz || "";
      const box = q(`[data-map="${i}"]`),
        v = val(i),
        d = rows[i].d;
      if (box.style.display === "none") return;
      let tid = null,
        shift = 0;
      if (v === "time") tid = (d.tour_ids || [])[0];
      else if (v[0] === "o") {
        const p = d.options[+v.slice(1)];
        tid = p.tour;
        shift = p.shift_s || 0;
      }
      if (maps[i]) {
        maps[i].remove();
        maps[i] = null;
      }
      box.innerHTML = "";
      if (!tid) {
        box.innerHTML = `<div class="mut p14">Ohne Tour gibt es nichts auf der Karte anzuzeigen.</div>`;
        return;
      }
      const t = BY[tid];
      let c = null;
      try {
        c = cleanPts(await api(`/api/tours/${tid}/coords`));
      } catch (e) {}
      if (!c || !c.length) {
        box.innerHTML = `<div class="mut p14">Zu dieser Tour gibt es keine Strecke.</div>`;
        return;
      }
      const mp = (maps[i] = mkMap(box, {attr: false}));
      const ln = L.polyline(c.map(p => [p[0], p[1]]), {color: "#2f8f5b", weight: 4}).addTo(mp);
      mp.fitBounds(ln.getBounds(), {padding: [20, 20]});
      const tp = c.filter(p => p[3] != null).sort((a, b) => a[3] - b[3]),
        T = tp.map(p => p[3]);
      const at = ms => {
        if (ms < T[0] - 1800000 || ms > T[T.length - 1] + 1800000) return null;
        if (ms <= T[0]) return tp[0];
        if (ms >= T[T.length - 1]) return tp[tp.length - 1];
        let lo = 0,
          hi = T.length - 1;
        while (hi - lo > 1) {
          const mm = (lo + hi) >> 1;
          T[mm] <= ms ? (lo = mm) : (hi = mm);
        }
        const u = (ms - T[lo]) / (T[hi] - T[lo] || 1);
        return [tp[lo][0] + (tp[hi][0] - tp[lo][0]) * u, tp[lo][1] + (tp[hi][1] - tp[lo][1]) * u];
      };
      let on = 0;
      if (tp.length > 1)
        d.keys.forEach(k => {
          const f = fresh[k],
            ms = (photoTs(f) + shift - t.start_ts) * 1000,
            pt = at(ms);
          if (!pt) return;
          on++;
          L.circleMarker([pt[0], pt[1]], {radius: 5, color: "#fff", weight: 1.5, fillColor: "#f0a020", fillOpacity: 1}).addTo(mp);
          if (f._gps) L.circleMarker(f._gps, {radius: 7, color: "#1d6fb8", weight: 2, fill: false}).addTo(mp);
        });
      const note = L.control({position: "topright"});
      note.onAdd = () => {
        const dv = L.DomUtil.create("div");
        dv.style.cssText = "background:#000b;color:#fff;font-size:12px;padding:3px 8px;border-radius:4px;max-width:260px";
        dv.innerHTML = tp.length > 1 ? `${d.n === 1 ? "1 von 1 Foto liegt" : `${on} von ${fmtAnzahl(d.n, "Foto", "Fotos")} liegen`} nach ihrer Zeit auf der Strecke (orange${d.gps ? ", blau = Aufnahmeort" : ""})` : "Die Strecke hat keine Zeitangaben";
        return dv;
      };
      note.addTo(mp);
      setTimeout(() => mp.invalidateSize(), 50);
    };
    m.querySelectorAll("[data-mp]").forEach(b => (b.onclick = () => {
      const box = q(`[data-map="${b.dataset.mp}"]`);
      box.style.display = box.style.display === "none" ? "" : "none";
      b.textContent = box.style.display === "none" ? "Auf der Karte ansehen" : "Karte ausblenden";
      drawMap(+b.dataset.mp);
    }));
    const count = () => {
      const n = rows.reduce((a, r, i) => a + (val(i) === "skip" ? 0 : r.d.n), 0);
      q("#pisum").textContent = (fresh.length === 1 ? `${n} von 1 Foto wird importiert` : `${n} von ${fresh.length} Fotos werden importiert`);
      q("#pigo").disabled = !n;
      q("#pigo").textContent = n ? `${n} Foto${n > 1 ? "s" : ""} importieren` : "Nichts ausgewählt";
    };
    m.querySelectorAll("select[data-r]").forEach(se => (se.onchange = () => (count(), drawMap(+se.dataset.r))));
    count();
    q("#pcx").onclick = close;
    q("#pigo").onclick = () => {
      const todo = [];
      rows.forEach((r, i) => {
        const v = val(i);
        r.d.keys.forEach(k => {
          const f = fresh[k];
          f._tour = "";
          f._shift = 0;
          f._force = false;
          if (v === "skip") return;
          if (v === "none") f._force = true;
          else if (v[0] === "o") {
            const p = r.d.options[+v.slice(1)];
            f._tour = p.tour;
            f._shift = p.shift_s || 0;
          }
          todo.push(f);
        });
      });
      upload(todo);
    };
  };
  const upload = async todo => {
    busy = true;
    stop = false;
    q("#pih").textContent = "Fotos werden importiert …";
    body(`<div class="stack" style="height:10px"><div id="pbar" style="width:0;background:var(--acc)"></div></div>
      <div class="row mt8"><span id="ptxt" class="mut"></span><span class="sp"></span><button class="btn alt sm" id="pstop">Abbrechen</button></div>`);
    q("#pstop").onclick = () => (stop = true);
    const before = PHINFO ? PHINFO.assigned : 0;
    let done = 0,
      dup = 0,
      skipped = 0,
      fail = 0;
    const failed = [],
      why = e => {
        const t = (e && e.message) || String(e);
        return /Failed to fetch|NetworkError/.test(t) ? "Verbindung zum Server unterbrochen" : t;
      },
      mx = +s_max() || 2200,
      qu = (+s_q() || 82) / 100,
      t0 = Date.now();
    const one = async f => {
      try {
        let blob = null,
          rawMode = false;
        if (!f._heic) {
          try {
            const bmp = await createImageBitmap(f, {imageOrientation: "from-image"}),
              k = Math.min(1, mx / Math.max(bmp.width, bmp.height));
            const c = document.createElement("canvas");
            c.width = Math.round(bmp.width * k);
            c.height = Math.round(bmp.height * k);
            c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
            bmp.close();
            blob = await new Promise(r => c.toBlob(r, "image/jpeg", qu));
          } catch (e) {
            blob = null; // Browser kann das Bild nicht lesen: der Server versucht es mit dem Original
          }
        }
        if (!blob) {
          blob = f;
          rawMode = true;
        }
        const fd = new FormData();
        if (rawMode) fd.append("raw_mode", "1");
        fd.append("file", blob, "x.jpg");
        fd.append("rel", relOf(f));
        fd.append("taken", f._t);
        if (f._o) fd.append("offset", f._o);
        if (f._tour) {
          fd.append("tour", f._tour);
          fd.append("shift_s", f._shift || 0);
        }
        if (f._force) fd.append("force", "1");
        if (f._gps) {
          fd.append("lat", f._gps[0]);
          fd.append("lng", f._gps[1]);
        }
        fd.append("mtime", Math.floor(f.lastModified / 1000));
        const r = await api("/api/photo-upload", {method: "POST", body: fd});
        if (r && r.duplicate) dup++;
        else if (r && r.skipped) skipped++;
        else done++;
      } catch (e) {
        fail++;
        failed.push({name: f.name, reason: why(e)});
      }
      const n = done + dup + skipped + fail,
        eta = n ? Math.round((((Date.now() - t0) / n) * (todo.length - n)) / 1000) : 0;
      if (!q("#pbar")) return;
      q("#pbar").style.width = (n / todo.length) * 100 + "%";
      q("#ptxt").textContent = `${n} / ${todo.length}${fail ? ` · ${fail} Fehler` : ""} · noch ca. ${Math.floor(eta / 60)} min`;
    };
    const queue = todo.slice();
    await Promise.all(
      [0, 1, 2].map(async () => {
        while (queue.length && !stop) await one(queue.shift());
      })
    );
    const sum = `${done} importiert${dup ? `, ${dup} doppelt (schon vorhanden)` : ""}${skipped ? `, ${skipped} ohne passende Strecke übersprungen` : ""}${fail ? `, ${fail} Fehler` : ""}${stop ? " – abgebrochen" : ""}`;
    if (!q("#ptxt")) return;
    q("#ptxt").textContent = `${sum}. Bibliothek wird durchsucht …`;
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    let started = false;
    for (let i = 0; i < 30 && !started; i++) {
      try {
        await api("/api/jobs/photos", {method: "POST"});
        started = true;
      } catch (e) {
        await sleep(2000);
      }
    }
    let ok = started;
    if (started)
      for (let i = 0; i < 900; i++) {
        await sleep(1500);
        if (!q("#ptxt")) return;
        const j = await api("/api/jobs").catch(() => null);
        if (j && j.running) {
          q("#ptxt").textContent = `${sum}. Bibliothek wird durchsucht … ${j.progress || ""}`;
          continue;
        }
        break;
      }
    busy = false;
    PHINFO = await api("/api/photo-info").catch(() => PHINFO);
    const gain = PHINFO ? PHINFO.assigned - before : 0;
    q("#pih").textContent = ok ? "Import abgeschlossen" : "Import fast abgeschlossen";
    body(`<p data-sym>${ok ? "✓" : "⚠"} <b>${sum}.</b></p>${failed.length ? `<details open><summary>${failed.length} Foto${failed.length > 1 ? "s" : ""} konnte${failed.length > 1 ? "n" : ""} nicht importiert werden</summary><ul class="fs14 ova m6-0" style="max-height:200px">${failed.slice(0, 200).map(x => `<li><b>${esc(x.name)}</b> – ${esc(x.reason)}</li>`).join("")}${failed.length > 200 ? `<li>… und ${failed.length - 200} weitere</li>` : ""}</ul></details>` : ""}${ok ? `<p>${gain > 0 ? `<b>${gain}</b> Fotos wurden Touren zugeordnet.` : "Es wurden keine Fotos automatisch einer Tour zugeordnet."}${PHINFO && PHINFO.count - PHINFO.assigned > 0 ? ` ${nf(PHINFO.count - PHINFO.assigned, 0)} Fotos sind „ohne Tour“ – unter Fotos → „Fotos zuordnen“ lassen sie sich Touren zuweisen, in der Tour per „Zeit per GPS prüfen“ korrigieren.` : ""}</p>` : `<p>Das Durchsuchen der Bibliothek konnte nicht starten – bitte unter Verwaltung → Fotos → Fotos „Bibliothek neu durchsuchen“ ausführen.</p>`}
      <div class="uifoot"><button class="btn ghost" id="pcx">Schließen</button><a class="btn" href="#/photos" id="pgo">Fotos ansehen</a></div>`);
    q("#pcx").onclick = close;
    q("#pgo").onclick = () => {
      stop = true;
      m.remove();
    };
  };
  start();
  return m;
}
async function folderUpload() {
  const b = $("#photoimp");
  if (b) b.onclick = () => photoImportModal();
}
const s_max = () => document.querySelector('[data-k="photo_max_side"]')?.value,
  s_q = () => document.querySelector('[data-k="photo_quality"]')?.value;

/* Zeit der Fotos per Aufnahmeort mit der Strecke abgleichen (Kamerauhr falsch gestellt) */
async function gpsAlign(t) {
  const r = await api(`/api/photo-offset?tour_id=${encodeURIComponent(t.id)}`);
  if (!r.ok) return uiAlert("Zeiten prüfen nicht möglich:\n\n" + r.reason);
  if (r.aligned) return uiAlert(`Die Zeiten der Fotos passen zur Strecke (${r.n} von ${fmtAnzahl(r.of, "Foto", "Fotos")} mit Aufnahmeort geprüft).`);
  if (
    !await uiConfirm({title: "Zeiten der Fotos korrigieren?", ok: "Korrigieren", text: `Die Kamerauhr scheint ${shiftTxt(Math.abs(r.delta_s)).replace("+", "")} ${r.delta_s > 0 ? "nachzugehen" : "vorzugehen"}.\n\nAus dem Aufnahmeort von ${r.n} von ${r.of} Fotos ergibt sich eine Korrektur von ${shiftTxt(r.delta_s)}. Die Fotos aus diesem Zeitraum werden korrigiert und dieser Tour zugeordnet.`})
  )
    return;
  await api("/api/photo-offset", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({tour_id: t.id, delta_s: r.delta_s, ids: r.ids})});
  route();
}
