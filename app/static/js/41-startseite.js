/* =====================  Startseite: zuletzt unterwegs, das laufende Jahr, letzte Touren, an diesem Tag, Erinnerungen (seit 3.32.0 ein einstellbarer Baustein: 60-bausteine-erinnerungen.js, die Layout-Engine setzt ihn ein).
   Die bisherige Übersicht (alle Zahlen, Diagramme, Ziele) ist jetzt der erste Reiter der Statistik (#/stats).  ===================== */
const homeRoute = pts => {
  if (!pts || pts.length < 2) return "";
  const la = pts.map(p => p[0]),
    lo = pts.map(p => p[1]),
    k = Math.cos((la[0] * Math.PI) / 180),
    x0 = Math.min(...lo),
    y1 = Math.max(...la),
    w = (Math.max(...lo) - x0) * k || 1e-6,
    h = y1 - Math.min(...la) || 1e-6,
    sc = Math.min(700 / w, 400 / h),
    ox = (800 - w * sc) / 2,
    oy = (500 - h * sc) / 2,
    P = p => [(ox + (p[1] - x0) * k * sc).toFixed(1), (oy + (y1 - p[0]) * sc).toFixed(1)],
    d = pts.map((p, i) => (i && !isGap(p) ? "L" : "M") + P(p).join(",")).join(""),
    a = P(pts[0]),
    z = P(pts[pts.length - 1]);
  return `<svg viewBox="0 0 800 500" preserveAspectRatio="xMidYMid meet" aria-hidden="true"><path d="${d}" fill="none" stroke="#0b1d1e" stroke-opacity=".35" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}" fill="none" stroke="var(--yellow)" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${a[0]}" cy="${a[1]}" r="8" fill="#fff" stroke="#0b1d1e" stroke-width="3"/><circle cx="${z[0]}" cy="${z[1]}" r="8" fill="var(--yellow)" stroke="#0b1d1e" stroke-width="3"/></svg>`;
};

/* --- Ziele des Jahres (höchstens zwei), Verwaltung der Ziele in der Statistik; steht im Baustein „Dein Jahr“ (Standard-Instanz) --- */
function homeGoals(box, ys, now) {
  api("/api/goals")
    .then(all => {
      const gs = all.filter(g => g.year === ys).slice(0, 2),
        cy = now.getFullYear();
      if (!box.isConnected || !gs.length || typeof goalVal !== "function") return;
      const frac = ys === cy ? Math.max(0, (now - new Date(cy, 0, 1)) / (new Date(cy + 1, 0, 1) - new Date(cy, 0, 1))) : 1;
      box.innerHTML = gs
        .map(g => {
          const v = goalVal(g, TOURS),
            p = Math.min(100, (v / g.target) * 100);
          return `<a class="hgoal" href="#/stats"><span>${GM[g.metric][1]}${g.sport ? " " + goalSportName(g.sport) : ""}</span><div class="gb"><i style="width:${p}%"></i><u style="left:${frac * 100}%" title="Soll heute"></u></div><b>${nf(v, 0)} / ${nf(g.target, 0)} ${GM[g.metric][0]}</b></a>`;
        })
        .join("");
    })
    .catch(() => {});
}

const HL_PX = 1200;                       // 3.54.0: Hauptbild des Kopfbereichs (bis 1200 px breit); warm_thumbs erzeugt es für die letzten Touren vorab (photos.warm_home)
async function homeView() {
  const main = $("#main");
  main.className = "home";
  loadRoutesLater();
  const now = new Date(),
    cy = now.getFullYear(),
    md = `${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`,
    otd = TOURS.filter(t => t.date.slice(5, 10) === md && t.y !== cy),
    recent = TOURS.slice(0, 9);
  const card = t => `<a class="hcard" href="#/tour/${t.id}" data-t="${t.id}">
      <div class="hcm" data-m="${t.id}">${miniRoute(t.id, t.sport)}</div>
      <div class="hcb"><b>${esc(t.name)}</b><span class="mut">${fmtDatum(t.date)}</span>
      <span class="hcf">${fmtKm(t.km)}<i></i>${fmtAuf(t.up_m || 0)}<i></i>${fmtDauer(t.h * 3600)}${t.has_hr ? `<span class="hrt" title="Mit Herzfrequenz">❤</span>` : ""}</span></div></a>`;
  /* „Dein Jahr“ (#hyear) setzt die Layout-Engine als Baustein ein (49-seitenlayout.js, 52-bausteine-uebersicht.js: slYearShell); ohne eigenes Layout steht er an der alten Stelle */
  main.innerHTML = `
  <section class="hlast" id="hlast"></section>
  ${recent.length > 1 ? `<section id="hrecent"><div class="hsh"><h2>Zuletzt unterwegs</h2><span class="sp"></span><a class="hmore" href="#/tours">Alle ${fmtAnzahl(TOURS.length, "Tour", "Touren")}</a></div><div class="hcards">${recent.slice(1).map(card).join("")}</div></section>` : ""}
  <div class="hcols" id="hcols">
    ${otd.length ? `<section id="htag"><div class="hsh"><h2>An diesem Tag</h2><span class="sub">in früheren Jahren</span></div><div class="tl">${otd.map(tourRow).join("")}</div></section>` : ""}
  </div>`;

  /* --- Aufmacher: die letzten Touren zum Durchblättern --- */
  const N = Math.min(8, TOURS.length);
  let cur = 0,
    tok = 0;
  const show = async i => {
    cur = (i + N) % N;
    const t = TOURS[cur],
      my = ++tok,
      box = $("#hlast");
    if (!box) return;
    box.innerHTML = `
      <div class="hlm" id="hlm"><div class="hlr" id="hlr"></div></div>
      <div class="hli">
        <div class="hlk">${cur ? `${cur + 1}. letzte Tour` : "Zuletzt unterwegs"}<span class="tag" style="background:${sCol(t.sport)}">${sName(t.sport)}</span></div>
        <h1>${esc(t.name)}</h1>
        <div class="hlw">${fmtDatum(t.date, {zeit: true})}</div>
        <div class="signs"><div class="sign">${fmtSignWert(fmtKm(t.km, {einheit: false}), "km")}<small>Strecke</small></div><div class="sign l">${fmtSignWert(fmtHm(t.up_m || 0, {einheit: false}), "m")}<small>Aufstieg</small></div><div class="sign">${(p => fmtSignWert(p.v, p.u))(fmtDauerTeile(t.h * 3600))}<small>Dauer</small></div></div>
        <div class="hlx" id="hlx">${t.has_hr ? `<span><span class="hrt">❤</span> <span id="hlhr">Puls aufgezeichnet</span></span>` : ""}${t.stars ? `<span class="stars">${"★".repeat(t.stars)}</span>` : ""}</div>
        <div class="btns"><a class="btn" href="#/tour/${t.id}">Tour ansehen</a>${t.photos ? `<a class="btn alt" href="#/story/${t.id}">Erzählung</a>` : ""}<a class="btn alt" href="#/flight/${encodeURIComponent(t.id)}">3D-Strecke</a></div>
        ${N > 1 ? `<div class="hlnav"><button id="hprev" aria-label="Neuere Tour" title="Neuere Tour"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15.5 5l-7 7 7 7"/></svg></button><span>${cur + 1} / ${N}</span><button id="hnext" aria-label="Ältere Tour" title="Ältere Tour"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8.5 5l7 7-7 7"/></svg></button></div>` : ""}
      </div>`;
    if ($("#hprev")) {
      $("#hprev").onclick = () => show(cur - 1);
      $("#hnext").onclick = () => show(cur + 1);
    }
    const ph = t.photos ? await api(`/api/photos?tour_id=${t.id}&limit=4`).catch(() => []) : [];
    if (my !== tok || !$("#hlm")) return;
    if (ph.length) {
      $("#hlm").classList.add("ph");
      /* 3.54.0: Bildadressen mit Version (der Browser behält die Bilder; beim nächsten Besuch keine Anfrage), feste Kästchen ohne Layoutsprung */
      $("#hlm").insertAdjacentHTML("afterbegin", `<img class="hlp" src="${picSrc(ph[0], HL_PX)}" alt="" decoding="async" data-i="0">${ph.length > 1 ? `<div class="hlt">${ph.slice(1).map((p, j) => `<img loading="lazy" decoding="async" src="${picSrc(p, PH_STRIP_PX)}" width="84" height="60" alt="" data-i="${j + 1}">`).join("")}</div>` : ""}`);
      bindThumbs($("#hlm"), ph);
    }
    api(`/api/tours/${t.id}/coords`)
      .then(c => {
        if (my === tok && $("#hlr")) $("#hlr").innerHTML = homeRoute(cleanPts(c));
      })
      .catch(() => {});
    if (t.has_hr)
      api(`/api/tours/${encodeURIComponent(t.id)}/hr`)
        .then(h => {
          if (my === tok && h && h.n && $("#hlhr")) $("#hlhr").textContent = `Ø ${h.avg}\u00a0bpm, max ${h.max}`;
        })
        .catch(() => {});
  };
  show(0);

  /* --- Streckenformen nachtragen, sobald die Strecken geladen sind; Titelbilder der letzten Touren --- */
  if (!ROUTES)
    loadRoutes()
      .then(() => document.querySelectorAll(".hcm:not(.ph)").forEach(el => BY[el.dataset.m] && (el.innerHTML = miniRoute(el.dataset.m, BY[el.dataset.m].sport))))
      .catch(() => {});
  /* 3.52.0: dasselbe Titelfoto wie in der Tourenliste, aus einem Aufruf für alle Touren und mit Bildversion (der Browser behält das Bild) statt je Karte einer Anfrage */
  if (recent.slice(1).some(t => t.photos))
    homeCovers()
      .then(cv =>
        recent.slice(1).forEach(t => {
          const c = t.photos && cv && cv[t.id],
            el = c && document.querySelector(`.hcm[data-m="${t.id}"]`);
          if (!el) return;
          el.classList.add("ph");
          el.innerHTML = `<img loading="lazy" decoding="async" src="${picSrc({id: +c.id, v: esc(c.v || "")}, 500)}" alt="">`;
        })
      )
      .catch(() => {});
}

{
  const dashOld = VIEWS.dash;
  VIEWS.stats = async (n, q) => {
    const rt = window._rt;
    await dashOld(n, q || new URLSearchParams(""));
    if (rt === window._rt && TOURS.length) statTabs("stats");
  };
  VIEWS.dash = async (n, q) => {
    if (!TOURS.length) return dashOld(n, q);
    if (q && [...q.keys()].some(k => !["z", "von", "bis"].includes(k))) return VIEWS.stats(n, q);        // Jahr/Sportart gewählt: das ist die Statistik-Übersicht
    await homeView();
  };
}
