/* =====================  GPS-Track korrigieren  ===================== */
function trackFixDialog(id, done) {
  const m = uiModal(`<h2>GPS-Track korrigieren</h2><div id="tfb" class="mut">Track wird untersucht …</div>`);
  m.querySelector(".uibox").classList.add("tfbox");
  (async () => {
    const b = m.querySelector("#tfb");
    let a;
    try {
      a = await api(`/api/tours/${encodeURIComponent(id)}/trackfix`);
    } catch (e) {
      b.innerHTML = `<p class="bad">${esc(e.message)}</p><div class="uifoot"><button class="btn ghost" id="tfx">Schließen</button></div>`;
      b.querySelector("#tfx").onclick = () => m.remove();
      return;
    }
    const lim = a.limit_sustain;
    const fmtMin = s => fmtDauer(s);
    const clock = s => {
      const t = BY[id];
      return t ? fmtUhrzeit(t.start_ts + s, {uhr: false}) : "";
    };
    const nOut = a.n_spikes + (a.n_alt || 0),
      places = a.spikes.length + (a.alt_spikes || []).length,
      none = !nOut && !a.fast.length;
    const hm = ts => fmtUhrzeit(ts, {uhr: false});
    const avg = a.dur_s > 0 ? a.dist_km / (a.dur_s / 3600) : 0;
    const showT = a.timing.uniform || !!(a.photos && avg > a.limit_sustain * 0.6);
    const initS = a.photos ? a.photos.last - a.photos.first : a.timing.est_s || a.dur_s;
    b.className = "";
    b.innerHTML = `
     <p class="mut fs14 mt0">Gesucht wird nach <b>Ausreißern</b> (Punkte, die mit unmöglichem Tempo vom Weg wegspringen) und nach <b>schnellen Abschnitten</b> (dauerhaft über ${lim}\u00a0km/h, z. B. Seilbahn, Bus oder Auto) sowie nach <b>GPS-Zittern</b>, das die Strecke künstlich verlängert. Das Original bleibt erhalten und lässt sich zurückholen.</p>
     <div id="tfm" class="br6 m8-0" style="height:280px"></div>
     ${a.fixed ? `<p class="ok">✓ Bereits korrigiert: ${a.applied.spikes + (a.applied.alt || 0)} Ausreißer angeglichen, ${fmtAnzahl(a.applied.excluded, "Abschnitt", "Abschnitte")} herausgerechnet${a.applied.rm ? `, davon ${fmtAnzahl(a.applied.rm, "Fahrt", "Fahrten")} auch aus dem Track entfernt` : ""} (Strecke vorher ${fmtKm(a.dist_km)}, jetzt ${fmtKm(a.now_km)}). Die Liste unten zeigt, was vom Original aus gefunden wird.</p>` : ""}
     ${none && !a.timing.uniform ? `<p class="ok">✓ Im Track wurde nichts Auffälliges gefunden.</p><div id="tfack" class="panel p10-14 m10-0" hidden></div>` : ""}
     ${showT ? `<div class="panel p10-14 m10-0" style="border-left:4px solid var(--yellow)">${a.timing.uniform ? `<b>Die Zeitangaben stammen nicht von einer echten Aufzeichnung.</b> In jedem Abschnitt der Tour ist das Tempo exakt gleich (Ø ${fmtTempo(a.dist_km / (a.dur_s / 3600))}) – die Zeitpunkte sind nur gleichmäßig über die Strecke verteilt, z. B. bei einer geplanten Route. Die Dauer von ${fmtMin(a.dur_s)} ist deshalb nicht glaubwürdig.` : `<b>Das Durchschnittstempo (${fmtTempo(a.dist_km / (a.dur_s / 3600))}) ist für diese Sportart ungewöhnlich hoch.</b> Vielleicht stimmt die Dauer nicht.`}
       <label class="chk mt8"><input type="checkbox" id="tfd" ${a.timing.uniform ? "checked" : ""}> <b>Dauer korrigieren auf</b> <input id="tfdh" type="number" min="0" max="99" style="width:64px" value="${hmParts(initS)[0]}"> Std. <input id="tfdm" type="number" min="0" max="59" style="width:64px" value="${hmParts(initS)[1]}"> Min.</label>
       ${a.photos ? `<div class="row m4-0 g6 aic"><button class="btn alt sm" type="button" id="tfph">Aus den Fotos übernehmen</button><span class="mut fs13">${fmtAnzahl(a.photos.n, "Foto", "Fotos")} von ${hm(a.photos.first)} bis ${hm(a.photos.last)} Uhr = ${fmtMin(a.photos.last - a.photos.first)}</span></div><label class="chk m2-0"><input type="checkbox" id="tfst"> Start der Tour auf die Zeit des ersten Fotos (${hm(a.photos.first)} Uhr) setzen</label>` : ""}
       <span class="mut fs13">${a.timing.est_s ? "Vorschlag nach Strecke und Aufstieg (Wanderzeit nach SAC-Formel, ohne Pausen); du kannst den Wert ändern. " : ""}Die Zeitpunkte im Track werden entsprechend gestreckt, schnelle Abschnitte werden bei solchen Zeiten nicht gesucht.</span></div>` : ""}
     ${a.anchors ? `<div class="panel p10-14 m10-0" style="border-left:4px solid var(--green,#2a7f62)"><label class="chk m0"><input type="checkbox" id="tfa" ${a.timing.uniform || avg > a.limit_sustain * 0.6 ? "checked" : ""}> <b>Zeit aus den Foto-Positionen ableiten</b></label>
       <span class="mut fs13">${fmtAnzahl(a.anchors.n, "Foto", "Fotos")} mit Aufnahmeort liegen auf dem Track. Ihre Aufnahmezeiten legen fest, wann du wo warst (Pausen eingeschlossen): Start ${hm(a.anchors.start)} Uhr, Ende ${hm(a.anchors.end)} Uhr, Dauer ${fmtMin(a.anchors.dur_s)}. Das ist genauer als eine Schätzung und ersetzt „Dauer korrigieren“.</span></div>` : ""}
     ${nOut ? `<div class="panel p10-14 m10-0" style="border-left:4px solid var(--run)"><label class="chk m0"><input type="checkbox" id="tfs" checked> <b>Ausreißer angleichen (${nOut})</b></label>
       <span class="mut fs13" style="display:block">Als Ausreißer gilt nur, was gleich zur Strecke zurückkehrt; bleibt der neue Ort, ist es keiner.</span>
       ${a.n_spikes ? `<span class="mut fs13" style="display:block">Lagesprünge (rot auf der Karte): ${a.n_spikes} (über ${a.limit_peak}\u00a0km/h)</span>` : ""}
       ${a.n_alt ? `<span class="mut fs13" style="display:block">Höhensprünge (orange auf der Karte): ${a.n_alt}. Die Höhe wird zwischen den Nachbarpunkten geglättet, die Lage bleibt.</span>` : ""}
       ${a.n_spikes ? `<div class="m8-0" role="radiogroup" aria-label="Ausreißer angleichen"><label class="chk m0" style="display:flex;gap:8px;align-items:center"><input type="radio" name="tfmode" value="remove" checked> Punkte entfernen</label>
       <label class="chk m4-0" style="display:flex;gap:8px;align-items:center"><input type="radio" name="tfmode" value="interpolate"> Punkte auf die Verbindungslinie legen (Anzahl der Punkte bleibt)</label></div>` : ""}
       ${a.elev_fixed && a.n_alt ? `<span class="mut fs13" style="display:block">Der Aufstieg bleibt unverändert, weil die Höhe schon korrigiert wurde (Höhe korrigieren).</span>` : ""}</div>` : ""}
     ${a.fast.length ? `<h3 class="m16-0-4">Schnelle Abschnitte</h3><p class="mut fs13 m0-0-6">Nichts ist vorgewählt. Anhaken = als Fahrt aus Strecke und Dauer herausrechnen. Danach wählst du, ob der Weg auch aus dem Track verschwindet (Auto, Bus) oder sichtbar bleibt (Seilbahn). Bitte Karte und Uhrzeit prüfen: Nur echte Fahrten anhaken, keine Wegstücke, die du gelaufen bist.</p>
      <div class="rows">${a.fast
        .map(
          f => `<div class="tfx"><label class="r cp g8 aic" style="display:flex"><input type="checkbox" class="cb" data-f="${f.id}"><span>${a.has_time ? clock(f.t0) + " Uhr · " : ""}${fmtKm(f.m / 1000)} in ${fmtMin(f.s)}<small class="mut"> · Ø ${fmtTempo(f.avg)}, bis ${fmtTempo(f.max, {d: 0})}</small></span></label><label class="slck tfrm" hidden><input type="checkbox" data-rm="${f.id}" checked><span>Auch aus dem Track entfernen</span></label></div>`
        )
        .join("")}</div>` : ""}
     ${a.jitter_m >= 200 && a.jitter_m >= a.raw_m * 0.03 ? `<label class="chk"><input type="checkbox" id="tfj"> <b>GPS-Zittern glätten:</b> der Track ist durch Messrauschen etwa ${fmtKm(a.jitter_m / 1000)} (${Math.round((a.jitter_m / a.raw_m) * 100)}\u00a0%) zu lang. Die Strecke wird entsprechend verringert, der Weg bleibt unverändert.</label>` : ""}
     <p id="tfp" class="panel p10-14 m14-0-0 fs14"></p>
     ${!a.has_time ? `<p class="mut fs13">Dieser Track hat keine Zeitstempel – schnelle Abschnitte lassen sich daher nicht erkennen.</p>` : ""}
     <div id="tfer" class="bad"></div><div class="uifoot"><button class="btn ghost" id="tfno">Schließen</button>${a.fixed ? `<button class="btn alt" id="tfre">Original wiederherstellen</button>` : ""}${none && !a.fixed && !a.timing.uniform ? "" : `<button class="btn" id="tfok">${a.fixed ? "Erneut anwenden" : "Korrigieren"}</button>`}</div>`;
    const preview = () => {
      let d = a.dist_km * 1000,
        s = a.dur_s;
      if (b.querySelector("#tfa")?.checked) s = a.anchors.dur_s;
      else if (b.querySelector("#tfd")?.checked) s = (+b.querySelector("#tfdh").value || 0) * 3600 + (+b.querySelector("#tfdm").value || 0) * 60;
      if (b.querySelector("#tfs")?.checked) d -= a.spike_m;
      let upD = b.querySelector("#tfs")?.checked ? a.up_delta || 0 : 0,
        nRm = 0;
      b.querySelectorAll("[data-f]").forEach(x => {
        const f = a.fast[+x.dataset.f],
          rm = b.querySelector(`[data-rm="${f.id}"]`);
        if (rm) rm.closest("label").hidden = !x.checked;
        if (!x.checked) return;
        d -= f.m;
        s -= f.s;
        if (rm && rm.checked) {
          nRm++;
          upD += f.up_d || 0;
        }
      });
      if (b.querySelector("#tfj")?.checked) d -= a.jitter_m;
      const v = (km, sec) => (sec > 0 ? nf(km / (sec / 3600), 1) : "–");
      b.querySelector("#tfp").innerHTML = `Original: <b>${fmtKm(a.dist_km)}</b> in ${fmtMin(a.dur_s)} (Ø ${v(a.dist_km, a.dur_s)}\u00a0km/h)<br>Nach der Korrektur: <b>${fmtKm(Math.max(0, d) / 1000)}</b> in ${fmtMin(Math.max(0, s))} (Ø ${v(Math.max(0, d) / 1000, s)}\u00a0km/h)${upD && !a.elev_fixed ? `<br>Aufstieg: ${fmtHm(a.up_m)} →&nbsp;<b>${fmtHm(Math.max(0, a.up_m - upD))}</b>` : ""}${nRm ? `<br>Aus dem Track entfernt: ${fmtAnzahl(nRm, "Fahrt", "Fahrten")} (an der Lücke bleibt eine gerade Linie)` : ""}${nRm && a.elev_fixed ? `<br>Der Aufstieg bleibt unverändert, weil die Höhe schon korrigiert wurde (Höhe korrigieren).` : ""}`;
    };
    const ph = b.querySelector("#tfph");
    if (ph)
      ph.onclick = () => {
        const d = a.photos.last - a.photos.first;
        b.querySelector("#tfdh").value = hmParts(d)[0];
        b.querySelector("#tfdm").value = hmParts(d)[1];
        b.querySelector("#tfd").checked = true;
        b.querySelector("#tfst").checked = true;
        preview();
      };
    b.querySelectorAll("input").forEach(x => (x.onchange = x.oninput = preview));
    preview();
    // Karte
    try {
      const mp = L.map(b.querySelector("#tfm"), {zoomControl: true});
      tileL("osm", "https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 18, attribution: "© OpenStreetMap"}).addTo(mp);
      const base = L.polyline(a.line, {color: "#2a7f62", weight: 4}).addTo(mp);
      a.fast.forEach(f => L.polyline(f.line, {color: "#e8a200", weight: 6, opacity: 0.9}).addTo(mp).bindTooltip(`${fmtTempo(f.avg, {d: 0})}`));
      a.spikes.forEach(s => L.circleMarker(s.at, {radius: 7, color: "#c0392b", fillColor: "#c0392b", fillOpacity: 0.8}).addTo(mp).bindTooltip(`${s.n} Ausreißer`));
      (a.alt_spikes || []).forEach(s => L.circleMarker(s.at, {radius: 7, color: "#d97706", fillColor: "#d97706", fillOpacity: 0.8}).addTo(mp).bindTooltip(`Höhensprung ${s.dh}\u00a0m`));
      mp.fitBounds(base.getBounds(), {padding: [20, 20]});
      setTimeout(() => mp.invalidateSize(), 50);
    } catch (e) {}
    const close = () => m.remove();
    b.querySelector("#tfno").onclick = close;
    // 3.16.1: Steht die Tour noch in „Auffällige Touren“ (z. B. nur wegen Pausen), kann sie hier als geprüft markiert werden.
    const ackBox = b.querySelector("#tfack");
    if (ackBox)
      api(`/api/tours/${encodeURIComponent(id)}/quality-flags`)
        .then(q => {
          if (!q.flags || !q.flags.length) return;
          ackBox.innerHTML = `<p class="m0">Diese Tour steht noch in der Liste „Auffällige Touren“. Als geprüft markieren?</p><div class="row mt8"><button class="btn alt sm" type="button" id="tfack1">Als geprüft markieren</button><span id="tfacke" class="bad"></span></div>`;
          ackBox.hidden = false;
          ackBox.querySelector("#tfack1").onclick = async ev => {
            ev.target.disabled = true;
            try {
              await api(`/api/tours/${encodeURIComponent(id)}/quality-ack`, {method: "POST"});
              await loadTours().catch(() => {});
              close();
              if (done) done();
            } catch (e) {
              ev.target.disabled = false;
              ackBox.querySelector("#tfacke").textContent = e.message;
            }
          };
        })
        .catch(() => {});
    const run = async fn => {
      b.querySelectorAll("button").forEach(x => (x.disabled = true));
      try {
        await fn();
        await loadTours();
        close();
        if (done) done(); else location.reload();
      } catch (e) {
        b.querySelectorAll("button").forEach(x => (x.disabled = false));
        b.querySelector("#tfer").textContent = e.message;
      }
    };
    const ok = b.querySelector("#tfok");
    if (ok)
      ok.onclick = () =>
        run(() =>
          api(`/api/tours/${encodeURIComponent(id)}/trackfix`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({spikes: b.querySelector("#tfs") ? b.querySelector("#tfs").checked : false, exclude: [...b.querySelectorAll("[data-f]:checked")].map(x => +x.dataset.f), remove_track: [...b.querySelectorAll("[data-rm]:checked")].map(x => +x.dataset.rm).filter(i => b.querySelector(`[data-f="${i}"]`)?.checked), smooth: !!b.querySelector("#tfj")?.checked, mode: b.querySelector("[name=tfmode]:checked")?.value || "remove", start_ts: b.querySelector("#tfst")?.checked && !b.querySelector("#tfa")?.checked ? a.photos.first : null, anchors: !!b.querySelector("#tfa")?.checked, dur_s: b.querySelector("#tfd")?.checked && !b.querySelector("#tfa")?.checked ? (+b.querySelector("#tfdh").value || 0) * 3600 + (+b.querySelector("#tfdm").value || 0) * 60 : null}),
          })
        );
    const re = b.querySelector("#tfre");
    if (re) re.onclick = () => run(() => api(`/api/tours/${encodeURIComponent(id)}/trackfix-restore`, {method: "POST"}));
  })();
}

/* 3.84.0: Hinweis auf der Tourseite „n Ausreißer erkannt“, Markierung auf der Karte, Aktion „Ausreißer angleichen …“ (öffnet den Dialog) und „Original wiederherstellen“.
   Die Erkennung läuft im Server (app/trackfix.py, Grenzen dort begründet); die Abfrage ist leicht und verändert nichts. */
async function trackFixHint(id) {
  const w = $("#ewarn");
  if (!w || $("#ausnote") || (typeof isViewer === "function" && isViewer())) return;
  let o;
  try {
    o = await api(`/api/tours/${encodeURIComponent(id)}/ausreisser`);
  } catch (e) {
    return;
  }
  const w2 = $("#ewarn");
  if (!w2 || $("#ausnote") || !o) return;
  const ap = o.applied || {},
    nFahrt = ap.excluded || 0,
    done = !!(o.fixed && o.applied && ap.spikes + ap.alt + nFahrt > 0);
  if (!done && !o.n) return;
  const n = done ? ap.spikes + ap.alt : o.n;
  w2.insertAdjacentHTML(
    "beforebegin",
    done
      ? `<div id="ausnote" class="panel mb14 p12-16" role="status"><span class="ok"><b>${[n ? `${n} Ausreißer angeglichen.` : "", nFahrt ? `${fmtAnzahl(nFahrt, "Fahrt", "Fahrten")} herausgerechnet${ap.rm ? ` (${fmtAnzahl(ap.rm, "Fahrt", "Fahrten")} auch aus dem Track entfernt)` : ""}.` : ""].filter(Boolean).join(" ")}</b></span> <span class="mut">Das Original bleibt erhalten.</span> <span class="row mt8 m0"><button class="btn alt sm" id="ausre">Original wiederherstellen</button></span></div>`
      : `<div id="ausnote" class="panel mb14 p12-16" role="status" style="border-left:4px solid var(--run)"><b>${n} Ausreißer erkannt.</b>${o.n_pos ? ` <span class="mut">Lagesprünge (rot markiert): ${o.n_pos}</span>` : ""}${o.n_alt ? ` <span class="mut">Höhensprünge (orange markiert): ${o.n_alt}</span>` : ""} <span class="row mt8 m0"><button class="btn alt sm" id="ausfix">Ausreißer angleichen …</button></span></div>`
  );
  const f = $("#ausfix");
  if (f) f.onclick = () => trackFixDialog(id);
  const re = $("#ausre");
  if (re)
    re.onclick = async () => {
      re.disabled = true;
      try {
        await api(`/api/tours/${encodeURIComponent(id)}/trackfix-restore`, {method: "POST"});
        await loadTours();
        route();
      } catch (e) {
        re.disabled = false;
        uiRetry({vorgang: "Wiederherstellen", error: e, retry: () => re.click()});
      }
    };
  if (!done && typeof map !== "undefined" && map && window.L) {
    try {
      o.pos.forEach(s => L.circleMarker(s.at, {radius: 7, color: "#c0392b", fillColor: "#c0392b", fillOpacity: 0.85}).addTo(map).bindTooltip(`${s.n} Ausreißer`));
      o.alt.forEach(s => L.circleMarker(s.at, {radius: 7, color: "#d97706", fillColor: "#d97706", fillOpacity: 0.85}).addTo(map).bindTooltip(`Höhensprung ${s.dh}\u00a0m`));
    } catch (e) {}
  }
}

// Knopf im Tourdetail
const _tourTF = VIEWS.tour;
VIEWS.tour = async (id, q) => {
  await _tourTF(id, q);
  trackFixHint(id);
  const ef = $("#efix");
  if (!ef || $("#etfix")) return;
  const b = document.createElement("button");
  b.className = "btn ghost sm";
  b.id = "etfix";
  b.title = "Ausreißer im GPS-Track entfernen, Seilbahn-/Autofahrten aus der Wertung nehmen";
  b.textContent = "🧹 Track korrigieren";
  b.onclick = () => trackFixDialog(id);
  ef.after(b);
};
