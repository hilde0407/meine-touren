/* =====================  Tagebuch: Sterne · Sicherheitsnotiz (Ski/Schneeschuh) · Vergleich derselben Strecke  ===================== */
const SAFE_GEAR = [["lvs", "LVS"], ["sonde", "Sonde"], ["schaufel", "Schaufel"], ["helm", "Helm"], ["airbag", "Airbag"], ["erste-hilfe", "Erste Hilfe"], ["biwaksack", "Biwaksack"], ["stirnlampe", "Stirnlampe"]];
const AVAL = {1: ["#5cb85c", "gering"], 2: ["#ffeb3b", "mäßig"], 3: ["#ff9800", "erheblich"], 4: ["#f44336", "groß"], 5: ["#7b1111", "sehr groß"]};
const safetySport = (s, t) => ["skitour", "skialpin", "snowshoe", "mountaineering"].includes(s) || isSnowshoe(t);      // Schneeschuh (ab 3.59.0 wieder Sportart) oder Wandern mit Schlagwort (3.50.0)
const post26 = o => ({method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(o)});

/* Größe eines Textfelds merken (pro Gerät/Browser) und beim nächsten Öffnen wiederherstellen */
function rememberSize(el, key) {
  if (!el || el.dataset.rs) return;
  el.dataset.rs = "1";
  const K = "size2:" + key;   // 3.47.1: neuer Schlüssel, alte Werte enthielten automatisch vergrößerte Höhen
  let saved = 0;              // 3.97.0: ein eingeklapptes Feld (Notiz zur Tour) hat beim Aufbau keine Höhe – dann gilt die gemerkte Höhe als Untergrenze
  try {
    const v = JSON.parse(localStorage.getItem(K) || "null");
    if (v && v.h >= 40) el.style.height = (saved = v.h) + "px";
    if (v && v.w >= 120) el.style.width = Math.min(v.w, el.parentElement ? el.parentElement.clientWidth || v.w : v.w) + "px";
  } catch (e) {}
  // Box so hoch machen, dass der ganze Text zu lesen ist (nie kleiner als die gemerkte Größe)
  // Mindesthöhe = gemerkte/vom Nutzer gezogene Höhe; wächst nur, wenn der Text mehr Platz braucht
  let floor = el.offsetHeight || saved || 80,
    lastFit = 0;
  const fit = () => {
    if (!el.offsetHeight && !el.offsetParent) return;
    el.style.height = "1px";
    const need = el.scrollHeight + (el.offsetHeight - el.clientHeight) + 2;
    const nh = Math.max(need, floor);
    el.style.height = nh + "px";
    lastFit = nh;
  };
  fit();
  el.addEventListener("input", fit);
  let last = el.offsetHeight + "x" + el.offsetWidth,
    tm = null;
  if (!window.ResizeObserver) return;
  new ResizeObserver(() => {
    clearTimeout(tm);
    tm = setTimeout(() => {
      const cur = el.offsetHeight + "x" + el.offsetWidth;
      if (cur === last || !el.offsetHeight) return;
      const wChanged = el.offsetWidth !== +last.split("x")[1];
      last = cur;
      const hUser = el.offsetHeight !== lastFit;   // nur vom Nutzer gezogene Größen merken, nie die automatisch angepasste Höhe
      if (hUser) floor = el.offsetHeight;
      else if (!wChanged) return;
      try {
        localStorage.setItem(K, JSON.stringify({h: floor, w: el.offsetWidth}));
      } catch (e) {}
    }, 400);
  }).observe(el);
}

const _tour26 = VIEWS.tour;
VIEWS.tour = async (...a) => {
  await _tour26(...a);
  const t = BY[a[0]],
    w = $("#ewarn");
  if (!t || !w) return;
  rememberSize($("#note"), "note");
  /* ---- Sterne ---- */
  if (!$("#starrow")) {
    /* 3.97.0: Die Sterne stehen kompakt in der Kopfzeile der Tour (Zeile mit Sportart und Datum) – ohne eigenen Block „Meine Bewertung:“; der Name bleibt als aria-label der Gruppe und im Tooltip */
    const tm = $("#tmeta");
    if (tm) tm.insertAdjacentHTML("beforeend", `<span class="starrow" id="starrow" role="group" aria-label="Meine Bewertung" title="Meine Bewertung"></span>`);
    else w.insertAdjacentHTML("beforebegin", `<div class="starrow" id="starrow" role="group" aria-label="Meine Bewertung"></div>`);
    const drawStars = () => {
      $("#starrow").innerHTML = `${[1, 2, 3, 4, 5].map(n => `<button type="button" class="st ${n <= (t.stars || 0) ? "on" : ""}" data-n="${n}" title="${n === t.stars ? "Bewertung entfernen" : `${n} Stern${n > 1 ? "e" : ""}`}" aria-label="${n} ${n > 1 ? "Sterne" : "Stern"}" aria-pressed="${n === t.stars}"><svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2.8l2.8 6 6.5.7-4.9 4.4 1.4 6.4L12 17l-5.8 3.3 1.4-6.4L2.700 9.500l6.500-.7z"/></svg></button>`).join("")}${t.stars ? `<button type="button" class="btn ghost sm" id="stclr" title="Bewertung entfernen" aria-label="Bewertung entfernen">${sbIcon("x")}</button>` : ""}`;
      $("#starrow").querySelectorAll(".st").forEach(b => (b.onclick = () => setStars(+b.dataset.n === t.stars ? 0 : +b.dataset.n)));
      if ($("#stclr")) $("#stclr").onclick = () => setStars(0);
    };
    const setStars = async n => {
      await api(`/api/tours/${encodeURIComponent(t.id)}/rating`, post26({stars: n}));
      t.stars = n || null;
      drawStars();
    };
    drawStars();
  }
  /* ---- Sicherheitsnotiz ---- */
  if (safetySport(t.sport, t) && !$("#safety")) {
    const anchor = $("#tnote") || ($("#note") && $("#note").closest(".field")) || $("#profcard");      // 3.97.0: der Notizblock (#tnote) steht an der Stelle des früheren Felds
    if (anchor) {
      const s = await api(`/api/tours/${encodeURIComponent(t.id)}/safety`).catch(() => null);
      if (s && !$("#safety")) {
        anchor.insertAdjacentHTML(
          "afterend",
          `<details class="panel m0-0-18" id="safety" ${s.set ? "open" : ""}><summary><b>Sicherheit</b> <span class="mut">– Lawinenlage, Begleitung, Notfallausrüstung (nur Notiz)</span></summary>
           <div class="mut m8-0-2">Lawinenwarnstufe (laut Lagebericht des Tages)</div>
           <div class="lvl" id="slvl">${[1, 2, 3, 4, 5].map(n => `<button type="button" data-l="${n}" style="${n <= 2 ? "color:#000;" : n > 3 ? "color:#000;" : ""}border-left:10px solid ${AVAL[n][0]}" title="${AVAL[n][1]}">${n} <small>${AVAL[n][1]}</small></button>`).join("")}</div>
           <div class="chips m8-0" id="sgear">${SAFE_GEAR.map(([k, l]) => `<label class="chip ${s.gear.includes(k) ? "on" : ""} cp"><input type="checkbox" value="${k}" ${s.gear.includes(k) ? "checked" : ""} hidden>${l}</label>`).join("")}</div>
           <label>Begleitung<input id="sgrp" maxlength="200" value="${esc(s.grp)}" placeholder="z. B. zu dritt: Anna, Ben, ich"></label>
           <label>Notiz<textarea id="snote" rows="2" maxlength="1000" placeholder="Schneedecke, Gefahrenstellen, Umkehrpunkt …">${esc(s.note)}</textarea></label>
           <div class="row"><button class="btn sm" id="ssave">Speichern</button><span id="smsg" class="mut"></span><span class="sp"></span><span class="mut fs13">Reine Dokumentation – ersetzt keinen Lawinenlagebericht.</span></div></details>`
        );
        rememberSize($("#snote"), "snote");
        let lvl = s.level;
        const mark = () => $("#slvl").querySelectorAll("button").forEach(b => b.classList.toggle("on", +b.dataset.l === lvl));
        mark();
        $("#slvl").onclick = e => {
          const b = e.target.closest("button");
          if (!b) return;
          lvl = lvl === +b.dataset.l ? null : +b.dataset.l;
          mark();
        };
        $("#sgear").querySelectorAll("input").forEach(i => (i.onchange = () => i.parentElement.classList.toggle("on", i.checked)));
        $("#ssave").onclick = async () => {
          try {
            await api(`/api/tours/${encodeURIComponent(t.id)}/safety`, post26({level: lvl, grp: $("#sgrp").value, note: $("#snote").value, gear: [...$("#sgear").querySelectorAll("input:checked")].map(i => i.value)}));
            $("#smsg").textContent = "Sicherheit gespeichert";
          } catch (e) {
            $("#smsg").innerHTML = `<span class="bad">${esc(e.message)}</span>`;
          }
        };
      }
    }
  }
  /* ---- Vergleich derselben Strecke (sobald die Wiederholungs-Auswertung da ist) ---- */
  const go = () => location.hash.includes(t.id) && showCompare(t);
  if (window.REPP) window.REPP.then(() => setTimeout(go, 0));
  else go();
};

/* Unterseite „Auswertung“: Vergleich dieser Strecke, sobald die Wiederholungs-Auswertung da ist */
tlOnSub(t => (window.REPP || Promise.resolve()).then(() => showCompare(t)));
function showCompare(t) {
  const r = REP[t.id],
    anc = $("#repnote") || $("#tlsubanc");
  if (r && !$("#cmpseg") && anc) {
    const L = [t, ...r.with.map(x => BY[x.id]).filter(Boolean)].sort((x, y) => x.start_ts - y.start_ts).filter(x => x.h > 0.05),
      best = L.reduce((m, x) => (x.h < m.h ? x : m), L[0] || t);
    if (L.length >= 2) {
      const mx = Math.max(...L.map(x => x.h)),
        rank = [...L].sort((x, y) => x.h - y.h).findIndex(x => x.id === t.id) + 1,
        hm = h => fmtDauer(h * 3600);
      const cc = tlCard("cmpseg", {sec: "cmp", key: "tl_cmp", icon: "cmp", title: "Vergleich dieser Strecke", def: false, badge: `diese Tour: ${rank}. schnellste von ${L.length}${best.id === t.id ? " " + symHtml("🏆", 15) : ""}`});
      tlBody(cc).innerHTML = L.map(
        x => `<div class="cmprow ${x.id === t.id ? "me" : ""}"><a href="#/tour/${x.id}">${fmtDatumKurz(x.date)}</a><div class="cmpbar"><i style="width:${(x.h / mx) * 100}%${x.id === best.id ? ";background:#d98a1f" : ""}"></i></div><span>${hm(x.h)} · ${fmtTempo(tempoKmh(x))}${x.id === best.id ? " " + symHtml("🏆", 15) : ""}</span></div>`
      ).join("") + `<div class="mut fs13 mt6">Dauer inkl. Pausen. Bestzeit: ${fmtDatumKurz(best.date)} mit ${hm(best.h)}.</div>`;
      anc.after(cc);
    }
  }
}
