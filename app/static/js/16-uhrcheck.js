/* =====================  Kamerauhr (Werkzeug unter Verwaltung → Daten & Pflege, bis 3.95 Abschnitt der Seite „Prüfen“)  =====================
   3.96.0: wird erst beim Öffnen der Zeile geladen (68-datenpflege.js ruft pflKamerauhr mit dem Bereich der Zeile auf). */
async function pflKamerauhr(panel) {
  let list = await api("/api/clock-check");
  const fmt = s => {
    const a = Math.abs(s),
      [h, m] = hmParts(a);
    return (s > 0 ? "+" : "−") + (h ? h + " Std. " : "") + (m ? m + " Min." : "");
  };
  const draw = () => {
    panel.innerHTML = `${
      list.length
        ? `<p class="mut fs13">Bei diesen Touren passen die Foto-Zeiten nicht zum Aufnahmeort (Kamerauhr falsch gestellt, z. B. Zeitzone der Reise). Mit „Korrigieren“ werden die Fotos um den Unterschied verschoben und der Tour zugeordnet.</p><ul class="dpful">${list
            .map(
              x => `<li class="pfli" data-t="${esc(x.tour_id)}"><div class="pflkopf"><a href="#/tour/${encodeURIComponent(x.tour_id)}">${esc(x.name)}</a><span class="mut fs13">${fmtDatumKurz(x.start_ts)}</span></div>
        <div class="bad fs13 pflwhy">Foto-Zeiten müssen um ${fmt(x.delta_s)} korrigiert werden (${x.n} von ${fmtAnzahl(x.of, "Foto", "Fotos")} mit Aufnahmeort stimmen überein)</div>
        <div class="row g8 pflakt"><button class="btn sm" type="button" data-ck>Korrigieren (${fmt(x.delta_s)})</button><button class="btn alt sm" type="button" data-ci>Ignorieren</button></div></li>`
            )
            .join("")}</ul>`
        : '<p class="ok fs13">✓ Die Kamerauhr passt zu den Strecken der letzten Touren.</p>'
    }`;
    panel.querySelectorAll("[data-ck]").forEach(
      btn =>
        (btn.onclick = async () => {
          const id = btn.closest("[data-t]").dataset.t,
            x = list.find(y => y.tour_id === id);
          btn.disabled = true;
          try {
            await api("/api/photo-offset", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({tour_id: id, delta_s: x.delta_s, ids: x.ids})});
            list = list.filter(y => y.tour_id !== id);
            draw();
          } catch (e) {
            uiAlert(e.message);
            btn.disabled = false;
          }
        })
    );
    panel.querySelectorAll("[data-ci]").forEach(
      btn =>
        (btn.onclick = async () => {
          const id = btn.closest("[data-t]").dataset.t;
          await api("/api/clock-check/ignore", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({tour_id: id})});
          list = list.filter(y => y.tour_id !== id);
          draw();
        })
    );
  };
  draw();
}
