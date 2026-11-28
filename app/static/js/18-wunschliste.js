/* 3.75.0: die Wunschliste gehört zur eigenen Seite „Wanderführer“ (#/wanderfuehrer) und wird nach einer Änderung an den Büchern dort in place aktualisiert (Ereignis „gf:changed“). */
const _placesW = VIEWS.wanderfuehrer;
VIEWS.wanderfuehrer = async (...a) => {
  await _placesW(...a);
  await wlMount();
};
addEventListener("gf:changed", () => {
  if ($("#gfx")) wlMount(true).catch(() => {});
});
async function wlMount(again) {
  const sec = $("#gfx");
  if (!sec) return;
  let all = [];
  try {
    all = await api("/api/wishlist");
  } catch (e) {
    return;
  }
  if (again && all.length && !$("#wlist")) return route();         // erste Wunschliste entsteht erst jetzt: Seite einmal neu aufbauen (damit alle Erweiterungen greifen)
  if (!$("#wlist")) {
    if (!all.length) return;
    sec.insertAdjacentHTML("beforebegin", '<div id="wlist"></div>');
  }
  if (!all.length) {
    $("#wlist").innerHTML = "";
    return;
  }
  const draw = () => {
    const w = all.filter(x => x.wish),
      open = w.filter(x => !x.tour),
      sum = (l, k) => l.reduce((c, x) => c + (x[k] || 0), 0);
    const cand = all.filter(x => !x.wish && !x.tour);
    $("#wlist").innerHTML = `<div class="sec mt0"><h2>Wunschliste</h2><span class="sub">${w.length ? `${open.length} offen · ${fmtKm(sum(open, "km"), {d: 0})}${sum(open, "up") ? " · " + nf(sum(open, "up"), 0) + " m Aufstieg" : ""}` : "noch leer"}</span></div>
     <div class="panel mb16">${w.length ? `<div class="rows">${w
       .map(
         x => `<div class="r"><span data-sym>${x.tour ? "✓" : "○"} ${esc(x.title)}<small>${GF.covers[x.book] ? `<img class="wlcv" src="${GF.covers[x.book]}" alt="" loading="lazy" decoding="async">` : ""}${esc(x.book)} · ${fmtKm(x.km)}${x.up != null ? " · ↑ " + fmtHm(x.up) : ""}</small></span><span>${x.tour ? `<a href="#/tour/${x.tour}">${BY[x.tour] ? fmtDatumKurz(BY[x.tour].date) : "gegangen"}</a> ` : ""}<button class="btn ghost sm" data-w="${x.id}" title="Von der Wunschliste entfernen">✕</button></span></div>`
       )
       .join("")}</div>` : '<p class="mut">Noch keine Touren vorgemerkt.</p>'}
     ${cand.length ? `<div class="row mt12"><select id="wsel" style="max-width:100%">${cand.map(x => `<option value="${x.id}">${esc(x.book ? x.book + " – " : "")}${esc(x.title)} (${fmtKm(x.km)}${x.up != null ? ", ↑ " + fmtHm(x.up) : ""})</option>`).join("")}</select><button class="btn alt" id="wadd">Zur Wunschliste</button></div>` : ""}</div>`;
    $("#wlist").querySelectorAll("[data-w]").forEach(b => (b.onclick = async () => {
      await api("/api/wishlist", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({id: +b.dataset.w, on: false})});
      all.find(x => x.id === +b.dataset.w).wish = 0;
      draw();
    }));
    if ($("#wadd")) $("#wadd").onclick = async () => {
      const id = +$("#wsel").value;
      await api("/api/wishlist", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({id, on: true})});
      all.find(x => x.id === id).wish = 1;
      draw();
    };
  };
  draw();
}
