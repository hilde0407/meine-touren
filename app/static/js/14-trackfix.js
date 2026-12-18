/* =====================  GPS-Track korrigieren  ===================== */
/* 3.125.0 „Stück entfernen“ (Blatt, endet mit „Schließen“): Der Nutzer legt selbst fest, was aus dem Track fällt. Drei Arten – Ende kürzen (der Normalfall: die Aufzeichnung wurde nach der Wanderung
   nicht beendet), Anfang kürzen, Stück in der Mitte (dort entsteht eine Lücke ohne Linie). Gewählt wird auf Stützstellen entlang der Strecke (a.cut: Punktnummer, km, Sekunden, Lage); der Server rechnet mit den echten
   Punktnummern. Ergebnis: {r0, r1} = entfernte Punktnummern des Originals (beide enthalten). */
function trackCutSheet(a, clock, onAdd) {
  const cu = a.cut,
    M = cu.idx.length,
    last = M - 1;
  const near = pt => cu.idx.reduce((b, v, i) => (Math.abs(v - pt) < Math.abs(cu.idx[b] - pt) ? i : b), 0);
  const fe = a.fast.find(f => f.trim === "end"),
    fs = a.fast.find(f => f.trim === "start"),
    fm = a.fast.find(f => !f.trim);
  const st = {mode: fs && !fe ? "start" : "end", e: fe ? near(fe.o0) : Math.max(0, last - 1), s: fs ? near(fs.o1) : Math.min(1, last), a: fm ? near(fm.o0) : Math.round(last / 3), b: fm ? near(fm.o1) : Math.round((last * 2) / 3)};
  const m = uiModal(`<h2>Stück entfernen</h2><div class="tfc">
    <p class="mut fs14 mt0">Wähle, was aus dem Track fallen soll. Das Original bleibt erhalten. Rot ist das Stück, das entfernt wird.</p>
    <div role="radiogroup" aria-label="Art">
      <label class="chk"><input type="radio" name="tfcm" value="end"> <b>Ende kürzen</b> <span class="mut fs13">(z. B. die Aufzeichnung lief nach der Wanderung weiter)</span></label>
      <label class="chk"><input type="radio" name="tfcm" value="start"> <b>Anfang kürzen</b></label>
      <label class="chk"><input type="radio" name="tfcm" value="mid"> <b>Stück in der Mitte</b> <span class="mut fs13">(es entsteht eine Lücke ohne Linie)</span></label></div>
    <div id="tfcm1"><label class="tfcl" for="tfcr1" id="tfcl1"></label><input type="range" id="tfcr1" min="0" max="${last}" step="1"><div class="tfcv" id="tfcv1"></div></div>
    <div id="tfcm2"><label class="tfcl" for="tfcr2" id="tfcl2">Bis</label><input type="range" id="tfcr2" min="0" max="${last}" step="1"><div class="tfcv" id="tfcv2"></div></div>
    <div id="tfcmap" class="br6 m8-0"></div>
    <p id="tfcs" class="panel p10-14 fs14"></p><div id="tfce" class="bad"></div>
    <div class="uifoot"><button class="btn ghost" id="tfcno" type="button">Schließen</button><button class="btn" id="tfcok" type="button">Stück vormerken</button></div></div>`);
  m.querySelector(".uibox").classList.add("tfbox");
  const q = x => m.querySelector(x);
  let mp = null,
    gKept = null,
    gCut = null;
  const where = k => `${fmtKm(cu.km[k])}${cu.t[k] != null ? " · " + clock(cu.t[k]) + " Uhr" : ""}${cu.alt[k] != null ? " · " + fmtHm(cu.alt[k]) : ""}`;
  const range = () => {
    const n = cu.n;
    if (st.mode === "end") return st.e < last ? {r0: cu.idx[st.e] + 1, r1: n - 1, ia: st.e, ib: -1} : null;
    if (st.mode === "start") return st.s > 0 ? {r0: 0, r1: cu.idx[st.s] - 1, ia: -1, ib: st.s} : null;
    return cu.idx[st.b] - cu.idx[st.a] >= 2 ? {r0: cu.idx[st.a] + 1, r1: cu.idx[st.b] - 1, ia: st.a, ib: st.b} : null;
  };
  const info = r => {
    const k0 = r.ia >= 0 ? cu.km[r.ia] : 0,
      k1 = r.ib >= 0 ? cu.km[r.ib] : cu.km[last],
      t0 = r.ia >= 0 ? cu.t[r.ia] : cu.t[0],
      t1 = r.ib >= 0 ? cu.t[r.ib] : cu.t[last];
    return {n: r.r1 - r.r0 + 1, m: Math.max(0, (k1 - k0) * 1000), s: t0 != null && t1 != null ? Math.max(0, t1 - t0) : 0};
  };
  const draw = () => {
    const r = range(),
      ia = r ? (r.ia >= 0 ? r.ia : 0) : 0,
      ib = r ? (r.ib >= 0 ? r.ib : last) : 0;
    if (!mp) return;
    if (gKept) mp.removeLayer(gKept);
    if (gCut) mp.removeLayer(gCut);
    const P = cu.pos;
    const keptSegs = r ? [r.ia >= 0 ? P.slice(0, ia + 1) : null, r.ib >= 0 ? P.slice(ib) : null].filter(x => x && x.length > 1) : [P];
    gKept = L.polyline(keptSegs, {color: "#2a7f62", weight: 4}).addTo(mp);
    gCut = r ? L.polyline(P.slice(ia, ib + 1), {color: "#c0392b", weight: 6, opacity: 0.9}).addTo(mp) : null;
  };
  const upd = () => {
    const mode = st.mode;
    m.querySelectorAll("[name=tfcm]").forEach(x => (x.checked = x.value === mode));
    q("#tfcm2").hidden = mode !== "mid";
    q("#tfcl1").textContent = mode === "end" ? "Der Track endet hier" : mode === "start" ? "Der Track beginnt hier" : "Von";
    const k1 = mode === "end" ? st.e : mode === "start" ? st.s : st.a;
    q("#tfcr1").value = k1;
    q("#tfcv1").textContent = where(k1);
    q("#tfcr2").value = st.b;
    q("#tfcv2").textContent = where(st.b);
    const r = range();
    const ok = q("#tfcok");
    if (!r) {
      q("#tfcs").textContent = mode === "mid" ? "Wähle Anfang und Ende so, dass dazwischen Punkte liegen." : "Hier wird nichts entfernt. Verschiebe den Regler.";
      ok.disabled = true;
    } else if (cu.n - (r.r1 - r.r0 + 1) < 5) {
      q("#tfcs").textContent = "Es müssen mindestens 5 Punkte übrig bleiben.";
      ok.disabled = true;
    } else {
      const i = info(r);
      q("#tfcs").textContent = `Rot: ${fmtAnzahl(i.n, "Punkt", "Punkte")}, ${fmtKm(i.m / 1000)}${i.s ? `, ${fmtDauer(i.s)}` : ""} werden entfernt – Original bleibt erhalten.`;
      ok.disabled = false;
    }
    draw();
  };
  m.querySelectorAll("[name=tfcm]").forEach(x => (x.onchange = () => ((st.mode = x.value), upd())));
  q("#tfcr1").oninput = e => {
    const v = +e.target.value;
    if (st.mode === "end") st.e = v;
    else if (st.mode === "start") st.s = v;
    else st.a = Math.min(v, st.b);
    upd();
  };
  q("#tfcr2").oninput = e => {
    st.b = Math.max(+e.target.value, st.a);
    upd();
  };
  q("#tfcno").onclick = () => m.remove();
  q("#tfcok").onclick = () => {
    const r = range();
    if (!r) return;
    m.remove();
    onAdd({r0: r.r0, r1: r.r1});
  };
  try {
    mp = L.map(q("#tfcmap"), {zoomControl: true});
    tileL("osm", "https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 18, attribution: "© OpenStreetMap"}).addTo(mp);
    mp.fitBounds(L.latLngBounds(cu.pos), {padding: [16, 16]});
    setTimeout(() => mp.invalidateSize(), 50);
  } catch (e) {
    mp = null;
  }
  upd();
}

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
    /* 3.125.0: eigene Stücke (entfernte Punktbereiche des Originals); bei schon korrigierten Touren die gespeicherten */
    const cu = a.cut,
      cuts = (a.cuts || []).map(c => ({r0: c[0], r1: c[1]}));
    const near = pt => (cu ? cu.idx.reduce((q, v, i) => (Math.abs(v - pt) < Math.abs(cu.idx[q] - pt) ? i : q), 0) : 0);
    const cutInfo = c => {
      const ia = c.r0 > 0 ? near(c.r0 - 1) : -1,
        ib = c.r1 < cu.n - 1 ? near(c.r1 + 1) : -1,
        z = cu.idx.length - 1,
        k0 = ia >= 0 ? cu.km[ia] : 0,
        k1 = ib >= 0 ? cu.km[ib] : cu.km[z],
        t0 = ia >= 0 ? cu.t[ia] : cu.t[0],
        t1 = ib >= 0 ? cu.t[ib] : cu.t[z];
      return {n: c.r1 - c.r0 + 1, m: Math.max(0, (k1 - k0) * 1000), s: t0 != null && t1 != null ? Math.max(0, t1 - t0) : 0, head: ia < 0, tail: ib < 0, at: ia >= 0 ? ia : ib};
    };
    b.innerHTML = `
     <p class="mut fs14 mt0">Gesucht wird nach <b>Ausreißern</b> (Punkte, die mit unmöglichem Tempo vom Weg wegspringen) und nach <b>schnellen Abschnitten</b> (dauerhaft über ${lim}\u00a0km/h, z. B. Seilbahn, Bus oder Auto) sowie nach <b>GPS-Zittern</b>, das die Strecke künstlich verlängert. Das Original bleibt erhalten und lässt sich zurückholen.</p>
     <div id="tfm" class="br6 m8-0" style="height:280px"></div>
     ${a.fixed ? `<p class="ok">✓ Bereits korrigiert: ${a.applied.spikes + (a.applied.alt || 0)} Ausreißer angeglichen, ${fmtAnzahl(a.applied.excluded, "Abschnitt", "Abschnitte")} herausgerechnet${a.applied.rm ? `, davon ${fmtAnzahl(a.applied.rm, "Fahrt", "Fahrten")} auch aus dem Track entfernt` : ""}${a.applied.cuts ? `, ${fmtAnzahl(a.applied.cuts, "Stück", "Stücke")} selbst entfernt` : ""} (Strecke vorher ${fmtKm(a.dist_km)}, jetzt ${fmtKm(a.now_km)}). Die Liste unten zeigt, was vom Original aus gefunden wird.</p>` : ""}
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
     ${a.fast.length ? `<h3 class="m16-0-4">Schnelle Abschnitte</h3><p class="mut fs13 m0-0-6">Vorgewählt sind nur sichere Fahrten (schnell, lang genug). Anhaken = als Fahrt aus Strecke und Dauer herausrechnen. Danach wählst du, ob der Weg auch aus dem Track verschwindet (Auto, Bus) oder sichtbar bleibt (Seilbahn). Bitte Karte und Uhrzeit prüfen: Nur echte Fahrten anhaken, keine Wegstücke, die du gelaufen bist.</p>
      <div class="rows">${a.fast
        .map(
          f => `<div class="tfx"><label class="r cp g8 aic" style="display:flex"><input type="checkbox" class="cb" data-f="${f.id}"${f.fahrt ? " checked" : ""}><span>${a.has_time ? clock(f.t0) + " Uhr · " : ""}${fmtKm(f.m / 1000)} in ${fmtMin(f.s)}<small class="mut"> · Ø ${fmtTempo(f.avg)}, bis ${fmtTempo(f.max, {d: 0})}</small></span></label>${f.fahrt ? "" : `<p class="mut fs13 m0-0-6">langsam/kurz – vermutlich keine Fahrt</p>`}<label class="slck tfrm" hidden><input type="checkbox" data-rm="${f.id}" checked><span>Auch aus dem Track entfernen</span></label>${f.trim ? `<p class="mut fs13 tfrm tfhint" data-hint="${f.id}" hidden>${f.trim === "end" ? "Die Fahrt reicht bis zum Ende: Der Track endet dann am letzten gelaufenen Punkt (ohne Lücke)." : "Die Fahrt steht am Anfang: Der Track beginnt dann am ersten gelaufenen Punkt (ohne Lücke)."}</p>` : ""}</div>`
        )
        .join("")}</div>` : ""}
     ${a.cut && a.cut.idx.length >= 3 ? `<h3 class="m16-0-4">Stück entfernen</h3><p class="mut fs13 m0-0-6">Lief die Aufzeichnung nach der Wanderung weiter (z. B. Autofahrt nach Hause), kürzt du hier das Ende. Auch den Anfang oder ein Stück in der Mitte kannst du selbst wählen; in der Mitte entsteht eine Lücke ohne Linie.</p><div id="tfcl"></div><div class="row m8-0"><button class="btn alt" type="button" id="tfca">Stück entfernen …</button></div>` : ""}
     ${a.jitter_m >= 200 && a.jitter_m >= a.raw_m * 0.03 ? `<label class="chk"><input type="checkbox" id="tfj"> <b>GPS-Zittern glätten:</b> der Track ist durch Messrauschen etwa ${fmtKm(a.jitter_m / 1000)} (${Math.round((a.jitter_m / a.raw_m) * 100)}\u00a0%) zu lang. Die Strecke wird entsprechend verringert, der Weg bleibt unverändert.</label>` : ""}
     <p id="tfp" class="panel p10-14 m14-0-0 fs14"></p>
     ${!a.has_time ? `<p class="mut fs13">Dieser Track hat keine Zeitstempel – schnelle Abschnitte lassen sich daher nicht erkennen.</p>` : ""}
     <div id="tfer" class="bad"></div><div class="uifoot"><button class="btn ghost" id="tfno">Schließen</button>${a.fixed ? `<button class="btn alt" id="tfre">Original wiederherstellen</button>` : ""}<button class="btn" id="tfok"${none && !a.fixed && !a.timing.uniform && !cuts.length ? " hidden" : ""}>${a.fixed ? "Erneut anwenden" : "Korrigieren"}</button></div>`;
    const preview = () => {
      let d = a.dist_km * 1000,
        s = a.dur_s;
      if (b.querySelector("#tfa")?.checked) s = a.anchors.dur_s;
      else if (b.querySelector("#tfd")?.checked) s = (+b.querySelector("#tfdh").value || 0) * 3600 + (+b.querySelector("#tfdm").value || 0) * 60;
      if (b.querySelector("#tfs")?.checked) d -= a.spike_m;
      let upD = b.querySelector("#tfs")?.checked ? a.up_delta || 0 : 0,
        nRm = 0,
        nTrim = 0;
      b.querySelectorAll("[data-f]").forEach(x => {
        const f = a.fast[+x.dataset.f],
          rm = b.querySelector(`[data-rm="${f.id}"]`);
        if (rm) rm.closest("label").hidden = !x.checked;
        if (!x.checked) return;
        const ho = b.querySelector(`[data-hint="${f.id}"]`),
          rmOn = !!(rm && rm.checked);
        if (ho) ho.hidden = !rmOn;
        d -= rmOn && f.m_rm != null ? f.m_rm : f.m;
        s -= rmOn && f.s_rm != null ? f.s_rm : f.s;
        if (rmOn) {
          nRm++;
          upD += f.up_d || 0;
          if (f.trim) nTrim++;
        }
      });
      if (b.querySelector("#tfj")?.checked) d -= a.jitter_m;
      cuts.forEach(c => {
        const i = cutInfo(c);
        d -= i.m;
        s -= i.s;
      });
      const v = (km, sec) => (sec > 0 ? nf(km / (sec / 3600), 1) : "–");
      const okB = b.querySelector("#tfok");
      if (okB) okB.hidden = none && !a.fixed && !a.timing.uniform && !cuts.length;
      b.querySelector("#tfp").innerHTML = `Original: <b>${fmtKm(a.dist_km)}</b> in ${fmtMin(a.dur_s)} (Ø ${v(a.dist_km, a.dur_s)}\u00a0km/h)<br>Nach der Korrektur: <b>${fmtKm(Math.max(0, d) / 1000)}</b> in ${fmtMin(Math.max(0, s))} (Ø ${v(Math.max(0, d) / 1000, s)}\u00a0km/h)${upD && !a.elev_fixed ? `<br>Aufstieg: ${fmtHm(a.up_m)} →&nbsp;<b>${fmtHm(Math.max(0, a.up_m - upD))}</b>` : ""}${nRm ? `<br>Aus dem Track entfernt: ${fmtAnzahl(nRm, "Fahrt", "Fahrten")}${nRm > nTrim ? "<br>In der Mitte entsteht eine Lücke (keine Linie, keine Strecke)." : ""}` : ""}${cuts.length ? `<br>Eigene Stücke entfernt: ${fmtAnzahl(cuts.length, "Stück", "Stücke")}` : ""}${nRm && a.elev_fixed ? `<br>Der Aufstieg bleibt unverändert, weil die Höhe schon korrigiert wurde (Höhe korrigieren).` : ""}`;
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
    const renderCuts = () => {
      const bx = b.querySelector("#tfcl");
      if (!bx) return;
      bx.innerHTML = cuts
        .map((c, k) => {
          const i = cutInfo(c),
            kind = i.tail ? "Ende gekürzt" : i.head ? "Anfang gekürzt" : "Stück in der Mitte entfernt";
          return `<div class="tfcrow"><span class="tfct"><b>${kind}</b><small class="mut"> · ${fmtAnzahl(i.n, "Punkt", "Punkte")}, ${fmtKm(i.m / 1000)}${i.s ? `, ${fmtDauer(i.s)}` : ""}</small></span><button class="btn ghost sm" type="button" data-cx="${k}">Zurücknehmen</button></div>`;
        })
        .join("");
      bx.querySelectorAll("[data-cx]").forEach(x => (x.onclick = () => (cuts.splice(+x.dataset.cx, 1), renderCuts(), preview())));
    };
    const ca = b.querySelector("#tfca");
    if (ca) ca.onclick = () => trackCutSheet(a, clock, c => (cuts.push(c), cuts.sort((p, q) => p.r0 - q.r0), renderCuts(), preview()));
    renderCuts();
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
      ok.onclick = async () => {
        if (cuts.length) {
          const tot = cuts.reduce((q, c) => {
            const i = cutInfo(c);
            return {n: q.n + i.n, m: q.m + i.m};
          }, {n: 0, m: 0});
          if (!(await uiConfirm({title: "Stück entfernen?", text: `${fmtAnzahl(tot.n, "Punkt", "Punkte")}, ${fmtKm(tot.m / 1000)} werden entfernt – Original bleibt erhalten.`, ok: "Entfernen", cancel: "Abbrechen"}))) return;
        }
        run(() =>
          api(`/api/tours/${encodeURIComponent(id)}/trackfix`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({spikes: b.querySelector("#tfs") ? b.querySelector("#tfs").checked : false, exclude: [...b.querySelectorAll("[data-f]:checked")].map(x => +x.dataset.f), remove_track: [...b.querySelectorAll("[data-rm]:checked")].map(x => +x.dataset.rm).filter(i => b.querySelector(`[data-f="${i}"]`)?.checked), cuts: cuts.map(c => [c.r0, c.r1]), smooth: !!b.querySelector("#tfj")?.checked, mode: b.querySelector("[name=tfmode]:checked")?.value || "remove", start_ts: b.querySelector("#tfst")?.checked && !b.querySelector("#tfa")?.checked ? a.photos.first : null, anchors: !!b.querySelector("#tfa")?.checked, dur_s: b.querySelector("#tfd")?.checked && !b.querySelector("#tfa")?.checked ? (+b.querySelector("#tfdh").value || 0) * 3600 + (+b.querySelector("#tfdm").value || 0) * 60 : null}),
          })
        );
      };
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
    nCut = ap.cuts || 0,
    done = !!(o.fixed && o.applied && ap.spikes + ap.alt + nFahrt + nCut > 0);
  if (!done && !o.n) return;
  const n = done ? ap.spikes + ap.alt : o.n;
  w2.insertAdjacentHTML(
    "beforebegin",
    done
      ? `<div id="ausnote" class="panel mb14 p12-16" role="status"><span class="ok"><b>${[n ? `${n} Ausreißer angeglichen.` : "", nFahrt ? `${fmtAnzahl(nFahrt, "Fahrt", "Fahrten")} herausgerechnet${ap.rm ? ` (${fmtAnzahl(ap.rm, "Fahrt", "Fahrten")} auch aus dem Track entfernt)` : ""}.` : "", nCut ? `${fmtAnzahl(nCut, "Stück", "Stücke")} entfernt.` : ""].filter(Boolean).join(" ")}</b></span> <span class="mut">Das Original bleibt erhalten.</span> <span class="row mt8 m0"><button class="btn alt sm" id="ausre">Original wiederherstellen</button></span></div>`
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
