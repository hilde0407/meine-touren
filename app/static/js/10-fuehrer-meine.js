/* =====================  3.103.0 Wanderführer: eigene Bewertung und Notiz, Buch und Tour im Vergleich, Einkehr  =====================
   - Bewertung und Notiz je Buchtour (Server: app/wf_meine.py): Sterne klein in der Zeile, Notiz hinter dem Notiz-Symbol (einklappbar). Mit verknüpfter eigener Tour gelten Bewertung und Notiz
     der TOUR (Bearbeiten ändert die Tour), sonst die eigenen Felder der Buchtour (Leitfaden 36). Der Buchtext (Beschreibung) bleibt davon getrennt; der Import überschreibt nichts.
   - Buch und deine Tour im Vergleich: Länge, Aufstieg, Dauer laut Buch (aus dem Text, nur eindeutige Angaben) neben deinen Werten, Abweichung in %. Nur Anzeige; die GPX-Werte gelten.
   - Einkehr: Blatt mit allen Abschnitten „Einkehr …“ der Beschreibungen, durchsuchbar, Filter Buch/Ordner, Link zur Buchtour. Dialoge: uiModal, Abbrechen links, Hauptaktion rechts. */
const GFM_STERN = '<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2.8l2.8 6 6.5.7-4.9 4.4 1.4 6.4L12 17l-5.8 3.3 1.4-6.4L2.700 9.500l6.500-.7z"/></svg>';
const gfmSterne = n => "★".repeat(Math.max(0, Math.min(5, n | 0)));
/* Kleine Sterne unter dem Titel der Buchtour (nur mit Bewertung) */
const gfmZeile = x => (x.ms ? `<small class="gfms" role="img" aria-label="Meine Bewertung: ${x.ms} von 5 Sternen"><span class="stars" aria-hidden="true">${gfmSterne(x.ms)}</span></small>` : "");

/* ---------- Notiz unter der Zeile (lädt beim ersten Öffnen) ---------- */
async function gfNotizToggle(x, b, root, open) {
  const w = root.querySelector(`.gfnw[data-t="${x.id}"]`),
    btn = root.querySelector(`.gfnotb[data-t="${x.id}"]`);
  if (!w || !btn) return;
  const auf = open === undefined ? w.hidden : open;
  w.hidden = !auf;
  btn.setAttribute("aria-expanded", String(auf));
  (GF.nopen = GF.nopen || new Set())[auf ? "add" : "delete"](x.id);
  if (!auf || w.dataset.r) return;
  w.innerHTML = '<p class="mut" role="status">Wird geladen …</p>';
  try {
    const m = await api(`/api/guides/tour/${x.id}/meine`);
    w.dataset.r = "1";
    w.innerHTML = `<div class="gfdt gfnt" translate="no">${gfText(m.notiz)}</div>
      <p class="mut fs13 gfdnote">${m.tour ? `Notiz aus deiner Tour: <a href="#/tour/${esc(m.tour)}" translate="no">${esc(m.tourName || "Tour")}</a>` : "Deine Notiz zu dieser Buchtour. Sie steht nicht im Buch."}</p>
      ${GF.ro ? "" : '<div class="row gfdacts"><button type="button" class="btn alt sm gfnedit" aria-haspopup="dialog">Bewertung und Notiz bearbeiten …</button></div>'}`;
    const eb = w.querySelector(".gfnedit");
    if (eb) eb.onclick = () => gfMeineEdit(b, x);
  } catch (e) {
    w.innerHTML = errCard(e);
  }
}

/* ---------- Bewertung und Notiz bearbeiten ---------- */
async function gfMeineEdit(b, x) {
  let m0;
  try {
    m0 = await api(`/api/guides/tour/${x.id}/meine`);
  } catch (e) {
    return gfFail("Bewertung öffnen", e);
  }
  let stars = m0.sterne;
  const lead = m0.tour
    ? `<p class="mut fs14">Diese Buchtour gehört zu deiner Tour. Bewertung und Notiz gelten für die Tour und erscheinen auch dort.</p><p class="gfmtour" translate="no"><b>${esc(m0.tourName || "Tour")}</b></p>`
    : '<p class="mut fs14">Deine eigene Bewertung und Notiz zu dieser Buchtour. Sie stehen nicht im Buch. Wenn du die Tour gewandert bist, gelten Bewertung und Notiz deiner Tour.</p>';
  const m = uiModal(`<h3>Bewertung und Notiz</h3><p class="mut gfnlead" translate="no">${esc(x.title)}</p>${lead}
    <div class="gfmst"><span id="gfmlbl">Meine Bewertung</span><span class="starrow" id="gfmst" role="group" aria-labelledby="gfmlbl"></span></div>
    <label class="uiplbl">Notiz<textarea class="uipin gfta" id="gfmta" rows="4" maxlength="${m0.max}" translate="no" placeholder="z. B. Parkplatz früh voll"></textarea></label>
    <p class="bad" id="gfmerr" role="alert" hidden></p>
    <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfmsave">Speichern</button></div>`);
  const ta = m.querySelector("#gfmta"),
    err = t => {
      const e = m.querySelector("#gfmerr");
      e.textContent = t || "";
      e.hidden = !t;
    },
    draw = () => {
      m.querySelector("#gfmst").innerHTML =
        [1, 2, 3, 4, 5].map(n => `<button type="button" class="st${n <= stars ? " on" : ""}" data-n="${n}" aria-label="${n} ${n > 1 ? "Sterne" : "Stern"}" aria-pressed="${n === stars}" title="${n === stars ? "Bewertung entfernen" : n + " " + (n > 1 ? "Sterne" : "Stern")}">${GFM_STERN}</button>`).join("") +
        (stars ? '<button type="button" class="btn ghost sm" id="gfmclr">Bewertung entfernen</button>' : "");
      m.querySelectorAll("#gfmst .st").forEach(bt => (bt.onclick = () => ((stars = +bt.dataset.n === stars ? 0 : +bt.dataset.n), draw())));
      const c = m.querySelector("#gfmclr");
      if (c) c.onclick = () => ((stars = 0), draw());
    };
  ta.value = m0.notiz;
  draw();
  m.querySelector("[data-x]").onclick = () => m.remove();
  m.querySelector("#gfmsave").onclick = async () => {
    err("");
    try {
      if (stars !== m0.sterne || ta.value.trim() !== m0.notiz.trim()) {
        const r = await gfJson(`/api/guides/tour/${x.id}/meine`, {stars, note: ta.value});
        if (r.tour && typeof BY !== "undefined" && BY[r.tour]) BY[r.tour].stars = r.sterne || null;         // die Tourenliste zeigt dieselbe Bewertung
        m.remove();
        await gfReload("Bewertung und Notiz gespeichert");
        return;
      }
      m.remove();
    } catch (e) {
      err(`Speichern nicht möglich: ${e.message}`);
    }
  };
}

/* ---------- Buch und deine Tour im Vergleich ---------- */
function gfVergleichHtml(si) {
  if (!si || !si.length) return "";
  const nm = {km: "Länge", up: "Aufstieg", dauer: "Dauer"},
    f = (k, v) => (k === "km" ? fmtKm(v) : k === "up" ? fmtHm(v) : fmtDauer(v)),
    a = n => (n === 0 ? fmtPct(0) : (n > 0 ? "+" : "−") + fmtPct(Math.abs(n)));
  return `<section class="gfsi"><h4>Buch und deine Tour im Vergleich</h4>
    <table class="gfsit"><thead><tr><td></td><th scope="col">Laut Buch</th><th scope="col">Deine Tour</th><th scope="col">Abweichung</th></tr></thead><tbody>${si
      .map(r => `<tr><th scope="row">${nm[r.k]}</th><td>${f(r.k, r.buch)}</td><td>${f(r.k, r.echt)}</td><td class="gfsia">${a(r.abw)}</td></tr>`)
      .join("")}</tbody></table>
    <p class="mut fs13">Die Werte deiner Tour (GPX) gelten. Die Angaben aus dem Buch sind nur ein Hinweis.</p></section>`;
}

/* ---------- Einkehr ---------- */
const GFM_BLOCK = 40;
async function gfEinkehr() {
  let d;
  try {
    d = await api("/api/guides/einkehr");
  } catch (e) {
    return gfFail("Einkehr laden", e);
  }
  const items = d.eintraege || [],
    ordner = [...new Set(items.map(i => i.ordner).filter(Boolean))].sort((p, q) => GF_COLL.compare(p, q)),
    buecher = [...new Set(items.map(i => i.book))].sort((p, q) => GF_COLL.compare(p, q)),
    mitOhne = ordner.length && items.some(i => !i.ordner);
  let q = "",
    filt = "",
    lim = GFM_BLOCK;
  const m = uiModal(`<h3>Einkehr und Rast</h3>
    <p class="mut fs14">Öffnungszeiten prüfen, Angaben aus dem Buch.</p>
    ${
      items.length
        ? `<div class="gfebar"><input type="search" id="gfeq" class="gfeq" placeholder="Einkehr suchen" aria-label="Einkehr suchen" autocomplete="off">
      <select id="gfef" class="gfef" aria-label="Buch oder Ordner"><option value="">Alle Bücher</option>${
        ordner.length ? `<optgroup label="Ordner">${ordner.map(o => `<option value="f:${esc(o)}">${esc(o)}</option>`).join("")}${mitOhne ? '<option value="f:">Ohne Ordner</option>' : ""}</optgroup>` : ""
      }<optgroup label="Bücher">${buecher.map(o => `<option value="b:${esc(o)}">${esc(o || "(ohne Buch)")}</option>`).join("")}</optgroup></select></div>
      <p class="mut fs13" id="gfecnt" role="status" aria-live="polite"></p>`
        : ""
    }
    <div class="gfel" id="gfel"></div>
    <div class="uifoot"><button type="button" class="btn" data-x>Schließen</button></div>`);
  m.querySelector("[data-x]").onclick = () => m.remove();
  const list = m.querySelector("#gfel");
  if (!items.length) {
    list.innerHTML = '<p class="mut gfenone">In den Beschreibungen steht noch keine Einkehr. Sie erscheint hier, sobald eine Beschreibung einen Abschnitt „Einkehr …“ hat.</p>';
    return;
  }
  const treffer = () => {
    const n = gfNorm(q);
    return items.filter(i => {
      if (filt.startsWith("f:") && i.ordner !== filt.slice(2)) return false;
      if (filt.startsWith("b:") && i.book !== filt.slice(2)) return false;
      return !n || gfNorm([i.title, i.book, ...i.abschnitte.map(a => a.titel + " " + a.text)].join(" ")).includes(n);
    });
  };
  const draw = () => {
    const t = treffer(),
      show = t.slice(0, lim);
    m.querySelector("#gfecnt").textContent = t.length === items.length && !q && !filt ? fmtAnzahl(t.length, "Buchtour", "Buchtouren") : t.length ? fmtAnzahl(t.length, "Treffer", "Treffer") : "";
    list.innerHTML = t.length
      ? show
          .map(
            i => `<article class="gfei"><div class="gfeh"><a class="gfet" href="#/wanderfuehrer?wt=${i.id}" data-id="${i.id}" translate="no">${esc(i.title)}</a><small class="mut" translate="no">${esc(i.book || "(ohne Buch)")}${i.ordner ? " · " + esc(i.ordner) : ""}</small></div>${i.abschnitte
              .map(a => `<div class="gfes"><b class="fs13 mut" translate="no">${esc(a.titel)}</b><div class="gfdt" translate="no">${gfText(a.text)}</div></div>`)
              .join("")}</article>`
          )
          .join("") + (t.length > lim ? `<div class="row jcc gfmore"><button type="button" class="btn ghost sm" id="gfemore">Mehr anzeigen</button><span class="mut fs13">${show.length} von ${t.length}</span></div>` : "")
      : `<p class="mut gfenone">Keine Einkehr zu „${esc(q)}“ gefunden.</p>`;
    list.querySelectorAll(".gfet").forEach(a => (a.onclick = e => (e.preventDefault(), m.remove(), gfZeigeBuchtour(+a.dataset.id))));
    const mo = list.querySelector("#gfemore");
    if (mo) mo.onclick = () => ((lim += GFM_BLOCK), draw());
  };
  let tq = 0;
  m.querySelector("#gfeq").oninput = e => {
    clearTimeout(tq);
    tq = setTimeout(() => ((q = e.target.value.trim().slice(0, 80)), (lim = GFM_BLOCK), draw()), 150);
  };
  m.querySelector("#gfef").onchange = e => ((filt = e.target.value), (lim = GFM_BLOCK), draw());
  draw();
}
/* Die Buchtour auf der Seite zeigen (Filter und Suche zurücksetzen, damit sie nicht verborgen ist; öffnet Buch und Beschreibung wie der Link der Tourseite) */
function gfZeigeBuchtour(id) {
  GF.f = "";
  GF.q = "";
  GF.fz = {};
  GF.qd = new Set();
  const bar = $("#gfq");
  if (bar) bar.value = "";
  document.querySelectorAll("[data-gff]").forEach(c => {
    c.classList.toggle("on", c.dataset.gff === "");
    c.setAttribute("aria-pressed", String(c.dataset.gff === ""));
  });
  GF.wt = id;
  gfDraw();
  gfZiel();
}
