/* =====================  3.120.0 Papierkorb für Touren: „Zuletzt gelöscht“  =====================
   Löschen legt eine Tour 30 Tage in den Papierkorb (Server: app/papierkorb.py); danach erscheint die Meldung „Tour gelöscht · Rückgängig“ (mtToast).
   Verwaltung → Sicherung & Zugang → „Zuletzt gelöscht“: Liste mit „Wiederherstellen“, „Endgültig löschen …“ und „Papierkorb leeren …“ (Leitfaden Regel 71).
   Betrachter haben weder Löschen noch diese Liste. */
const pkPost = (url, body) => api(url, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body || {})});

/* Meldung am unteren Rand (über der Leiste am Handy): Text, optional Knöpfe; verschwindet nach ein paar Sekunden, bleibt über Seitenwechsel stehen */
function mtToast(text, aktionen, dauer) {
  let host = document.getElementById("mttoast");
  if (!host) {
    host = document.createElement("div");
    host.id = "mttoast";
    host.className = "mtt";
    host.setAttribute("role", "status");
    host.setAttribute("aria-live", "polite");
    document.body.appendChild(host);
  }
  clearTimeout(host._t);
  host.textContent = "";
  const s = document.createElement("span");
  s.className = "mtt-t";
  s.textContent = text;
  host.appendChild(s);
  (aktionen || []).forEach(a => {
    const sep = document.createElement("span");
    sep.className = "mtt-s";
    sep.setAttribute("aria-hidden", "true");
    sep.textContent = "·";
    const b = document.createElement("button");
    b.type = "button";
    b.className = "mtt-b";
    b.textContent = a.t;
    b.onclick = async () => {
      b.disabled = true;
      try {
        await a.fn();
      } finally {
        if (host.contains(b)) host.hidden = true;
      }
    };
    host.append(sep, b);
  });
  host.hidden = false;
  host._t = setTimeout(() => (host.hidden = true), dauer || 12000);
  return host;
}

/* Nach dem Löschen: „Tour gelöscht · Rückgängig“ bzw. „3 Touren gelöscht · Rückgängig“; Rückgängig stellt sofort wieder her */
function tourGeloescht(ids) {
  ids = [...new Set((ids || []).map(String))];
  if (!ids.length) return;
  mtToast(ids.length === 1 ? "Tour gelöscht" : `${fmtZahl(ids.length, 0)} Touren gelöscht`, [{t: "Rückgängig", fn: async () => {
    try {
      const r = await pkPost("/api/papierkorb/wiederherstellen", {ids});
      ROUTES = null;
      await loadTours();
      await route();
      if (r.fehler && r.fehler.length) uiAlert({text: `Wiederherstellen nicht möglich: ${r.fehler[0].fehler}`});
      else mtToast(r.n === 1 ? "Tour wiederhergestellt" : `${fmtZahl(r.n, 0)} Touren wiederhergestellt`);
    } catch (e) {
      uiAlert({text: `Wiederherstellen nicht möglich: ${(e && e.message) || e}`});
    }
  }}]);
}

/* 3.123.0: nach „Zusammenführen“ (doppelte Touren): Meldung mit „Andere Tour wiederherstellen“ – das Übernommene bleibt auf der bleibenden Tour */
function tourZusammengefuehrt(id) {
  mtToast("Touren zusammengeführt", [{t: "Andere Tour wiederherstellen", fn: async () => {
    try {
      const r = await pkPost("/api/papierkorb/wiederherstellen", {ids: [String(id)]});
      ROUTES = null;
      await loadTours();
      await route();
      if (r.fehler && r.fehler.length) uiAlert({text: `Wiederherstellen nicht möglich: ${r.fehler[0].fehler}`});
      else mtToast("Tour wiederhergestellt");
    } catch (e) {
      uiAlert({text: `Wiederherstellen nicht möglich: ${(e && e.message) || e}`});
    }
  }}]);
}

function pkZeile(t) {
  const meta = [t.sport ? esc(sName(t.sport)) : "", t.km ? esc(fmtKm(t.km)) : "", t.start_ts ? `Tour vom ${fmtDatumKurz(t.start_ts)}` : "", `gelöscht am ${fmtDatumKurz(t.geloescht)}`, `noch ${fmtAnzahl(t.rest_tage, "Tag", "Tage")}`].filter(Boolean);
  return `<li class="pkz" data-id="${esc(t.id)}"><div class="pkn"><b class="pkname">${esc(t.name)}</b><span class="mut fs13 pkmeta">${meta.map(m => `<span>${m}</span>`).join("")}</span></div>
    <div class="row g8 pkakt"><button class="btn alt sm" type="button" data-pk-back>Wiederherstellen</button><button class="btn alt sm" type="button" data-pk-del data-danger>Endgültig löschen …</button></div></li>`;
}

async function pkPanel(box) {
  let r;
  try {
    r = await api("/api/papierkorb");
  } catch (e) {
    box.innerHTML = `<p class="bad">${esc(e.message || e)}</p>`;
    return;
  }
  const neu = async (msg, extra) => {
    ROUTES = null;
    await loadTours();
    await pkPanel(box);
    if (msg) box.querySelector(".pkmsg").textContent = msg;
  };
  box.innerHTML = `<p class="mut">Gelöschte Touren bleiben ${fmtAnzahl(r.tage, "Tag", "Tage")} hier und lassen sich wiederherstellen – mit Strecke, Notizen, Bewertung, Schlagwörtern und allen Verknüpfungen. Danach werden sie endgültig gelöscht. Die Fotos selbst werden beim Löschen nie entfernt.</p>
    ${r.n ? `<ul class="dpful pkl" id="pkl">${r.touren.map(pkZeile).join("")}</ul>
    <div class="row g8 mt8"><button class="btn alt" type="button" id="pkleer" data-danger>Papierkorb leeren …</button></div>` : `<p class="mut" id="pkleer0">Keine gelöschten Touren.</p>`}
    <p class="mut fs13 pkmsg" role="status" aria-live="polite"></p>`;
  const by = {};
  r.touren.forEach(t => (by[t.id] = t));
  box.querySelectorAll(".pkz").forEach(li => {
    const t = by[li.dataset.id];
    li.querySelector("[data-pk-back]").onclick = async e => {
      e.target.disabled = true;
      try {
        await pkPost(`/api/papierkorb/${encodeURIComponent(t.id)}/wiederherstellen`);
        await neu(`„${t.name}“ wiederhergestellt`);
      } catch (x) {
        e.target.disabled = false;
        box.querySelector(".pkmsg").innerHTML = `<span class="bad">${esc("Wiederherstellen nicht möglich: " + (x.message || x))}</span>`;
      }
    };
    li.querySelector("[data-pk-del]").onclick = async () => {
      if (!(await uiConfirm({title: `„${t.name}“ endgültig löschen?`, text: "Die Tour ist dann weg und lässt sich nicht zurückholen – auch nicht aus „Zuletzt gelöscht“. Zugeordnete Fotos bleiben erhalten.", ok: "Endgültig löschen", danger: true}))) return;
      try {
        await pkPost(`/api/papierkorb/${encodeURIComponent(t.id)}/loeschen`);
        await neu("Tour endgültig gelöscht");
      } catch (x) {
        box.querySelector(".pkmsg").innerHTML = `<span class="bad">${esc("Löschen nicht möglich: " + (x.message || x))}</span>`;
      }
    };
  });
  const le = box.querySelector("#pkleer");
  if (le)
    le.onclick = async () => {
      if (!(await uiConfirm({title: "Papierkorb leeren?", text: `${fmtAnzahl(r.n, "Tour wird", "Touren werden")} endgültig gelöscht und lassen sich nicht zurückholen. Zugeordnete Fotos bleiben erhalten.`, ok: "Papierkorb leeren", danger: true}))) return;
      try {
        await pkPost("/api/papierkorb/leeren");
        await neu("Papierkorb geleert");
      } catch (x) {
        box.querySelector(".pkmsg").innerHTML = `<span class="bad">${esc("Leeren nicht möglich: " + (x.message || x))}</span>`;
      }
    };
}

{
  const v0 = VIEWS.admin;
  VIEWS.admin = async (...a) => {
    await v0(...a);
    if (isViewer() || $("#pkp")) return;
    const g = $("#bkchk") && $("#bkchk").closest(".panel");          // die Karte „Sicherung“ (die Reiter-Umordnung hat die Karten schon einzeln in den Reiter gelegt)
    if (!g) return;
    g.insertAdjacentHTML("afterend", `<div class="panel" id="pkp"><h2>Zuletzt gelöscht</h2><div id="pkbox"><span class="mut">Lade …</span></div></div>`);
    pkPanel($("#pkbox"));
  };
}
