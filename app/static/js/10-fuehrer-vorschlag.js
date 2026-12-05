/* =====================  3.104.0 Wanderführer: Vorschläge („Drei Touren für Samstag“)  =====================
   Knopf „Vorschläge …“ neben „Einkehr …“ → Blatt mit bis zu drei Buchtouren, die noch nicht gewandert sind (Server: app/wf_vorschlag.py, GET /api/guides/vorschlaege, reine Berechnung).
   Es zählen Entfernung vom Ausgangsort, Strecke (Obergrenze), Sportart, Jahreszeit (nur als Hinweis aus der Beschreibung) und die eigene Bewertung. „Anders würfeln“ zieht neu und zeigt nichts
   noch einmal, solange es andere gibt. Ausgangsort: zuletzt gewählter Ort (nur dieser Browser), sonst der Heimatort aus Verwaltung → Allgemein; ändern per Ortssuche (wie beim Heimatort)
   oder „Mein Standort“ (nur auf Tippen, wird nicht gespeichert). Der Server ändert nichts. Dialog: uiModal, „Schließen“ links, Hauptaktion rechts. */
const GFV_KM = [[0, "Beliebig"], [10, "Bis 10 km"], [15, "Bis 15 km"], [20, "Bis 20 km"]];
const GFV_ZEIT = {winter: "Winter", fruehling: "Frühling", sommer: "Sommer", herbst: "Herbst"};
const gfvOrtOk = o => !!o && isFinite(o.la) && isFinite(o.lo) && Math.abs(o.la) <= 90 && Math.abs(o.lo) <= 180 && !!(o.la || o.lo);
async function gfVorschlaege() {
  const st = await api("/api/settings").catch(() => ({})),
    heim = gfvOrtOk({la: parseFloat(st.home_lat), lo: parseFloat(st.home_lng)}) ? {n: st.home_name || "", la: parseFloat(st.home_lat), lo: parseFloat(st.home_lng)} : null;
  let merk = null;
  try {
    merk = JSON.parse(gfLs("vs_ort") || "null");
  } catch (e) {}
  const km0 = +gfLs("vs_km") || 0,
    S = {ort: gfvOrtOk(merk) ? merk : heim, km: GFV_KM.some(k => k[0] === km0) ? km0 : 0, sp: "", seed: 1 + Math.floor(Math.random() * 1e9), ausser: [], req: 0, sportarten: []};
  const m = uiModal(`<h3>Vorschläge</h3>
    <p class="mut fs14" id="gfvlead">Bis zu drei Buchtouren, die du noch nicht gewandert bist. Es zählen Entfernung, Strecke, Jahreszeit und deine Bewertung.</p>
    <div class="gfvf">
      <div class="gfvo"><span class="gfvl">Ausgangsort</span><b id="gfvon" translate="no"></b><button type="button" class="btn ghost sm" id="gfvoc" aria-expanded="false" aria-controls="gfvoed">Ändern …</button></div>
      <div class="gfvoed" id="gfvoed" hidden>
        <div class="row g6"><input type="search" id="gfvq" class="fx1" placeholder="Ort oder Adresse suchen …" aria-label="Ort oder Adresse suchen" autocomplete="off"><button type="button" class="btn sm" id="gfvsb">Suchen</button></div>
        <div class="row g6 gfvwo"><button type="button" class="btn alt sm" id="gfvgeo">Mein Standort</button>${heim ? '<button type="button" class="btn alt sm" id="gfvheim">Heimatort</button>' : ""}</div>
        <div id="gfvres" role="status" aria-live="polite"></div>
      </div>
      <div class="gfvsel"><label class="gfvlb">Strecke<select id="gfvkm">${GFV_KM.map(([v, t]) => `<option value="${v}"${v === S.km ? " selected" : ""}>${t}</option>`).join("")}</select></label>
        <label class="gfvlb" id="gfvspw" hidden>Sportart<select id="gfvsp"></select></label></div>
    </div>
    <p class="mut fs13" id="gfvcnt" role="status" aria-live="polite"></p>
    <div id="gfvl" class="gfvl2"></div>
    <div class="uifoot"><button type="button" class="btn ghost" data-x>Schließen</button><button type="button" class="btn" id="gfvdice">Anders würfeln</button></div>`);
  const $m = s => m.querySelector(s);
  m.querySelector("[data-x]").onclick = () => m.remove();
  const ortText = () => {
    const el = $m("#gfvon");
    if (S.ort) el.textContent = S.ort.n || "Heimatort";
    else el.innerHTML = '<span class="mut">Kein Ausgangsort gewählt</span>';
  };
  const lade = async () => {
    const my = ++S.req,
      q = new URLSearchParams({seed: String(S.seed)});
    if (S.ort) (q.set("lat", String(S.ort.la)), q.set("lng", String(S.ort.lo)));
    if (S.km) q.set("km", String(S.km));
    if (S.sp) q.set("sport", S.sp);
    if (S.ausser.length) q.set("ausser", S.ausser.join(","));
    const list = $m("#gfvl");
    let d;
    try {
      d = await api("/api/guides/vorschlaege?" + q);
    } catch (e) {
      if (my !== S.req) return;
      list.innerHTML = errCard(e);
      return;
    }
    if (my !== S.req || !m.isConnected) return;
    S.sportarten = d.sportarten || [];
    const spw = $m("#gfvspw");
    spw.hidden = S.sportarten.length < 2 && !S.sp;
    if (!spw.hidden) $m("#gfvsp").innerHTML = `<option value="">Alle Sportarten</option>` + S.sportarten.map(s => `<option value="${esc(s.k)}"${s.k === S.sp ? " selected" : ""}>${esc(sName(s.k))}</option>`).join("");
    S.ausser = [...new Set([...S.ausser, ...d.touren.map(t => t.id)])].slice(-45);
    $m("#gfvcnt").innerHTML =
      (d.touren.length ? `<span>${fmtAnzahl(d.touren.length, "Vorschlag", "Vorschläge")}</span> · <span>${d.passend === 1 ? "Aus 1 passenden Buchtour" : `Aus ${fmtZahl(d.passend, 0)} passenden Buchtouren`}</span> · ` : "") +
      `<span>Jahreszeit:</span> <span>${GFV_ZEIT[d.jahreszeit] || ""}</span>${S.ort ? "" : ' · <span>Ohne Ausgangsort zählt die Entfernung nicht.</span>'}`;
    list.innerHTML = d.touren.length
      ? d.touren
          .map(t => {
            const meta = [t.km != null ? fmtKm(t.km) : "", t.up != null ? fmtAuf(t.up) : ""].filter(Boolean).join(" · ");
            return `<article class="gfvi"><b class="gfvt" translate="no">${esc(t.title)}</b><small class="mut" translate="no">${esc(t.book || "(ohne Buch)")}${t.ordner ? " · " + esc(t.ordner) : ""}</small>
      ${t.d != null ? `<small class="gfdist">${fmtKm(t.d)} entfernt</small>` : ""}${meta ? `<small class="gfvm">${meta}</small>` : ""}${gfmZeile({ms: t.ms})}
      ${t.hinweis ? `<small class="gfvh"><span>Hinweis aus der Beschreibung:</span> <q translate="no">${esc(t.hinweis.text)}</q></small>` : ""}
      <div class="row gfvact"><a class="btn ghost sm gfvgo" href="#/wanderfuehrer?wt=${t.id}" data-id="${t.id}">${t.beschr ? "Beschreibung ansehen" : "Zur Buchtour"}</a></div></article>`;
          })
          .join("") +
        (d.passend <= d.touren.length ? '<p class="mut fs13 gfvalle">Das sind alle passenden Buchtouren.</p>' : "")
      : `<p class="mut gfvnone">Keine Buchtour passt. Wähle eine längere Strecke oder eine andere Sportart.</p>`;
    list.querySelectorAll(".gfvgo").forEach(a => (a.onclick = e => (e.preventDefault(), m.remove(), gfZeigeBuchtour(+a.dataset.id))));
  };
  const neu = () => ((S.seed = 1 + Math.floor(Math.random() * 1e9)), (S.ausser = []), lade());
  const setOrt = (o, merken) => {
    S.ort = o;
    if (merken) {
      try {
        gfLs("vs_ort", JSON.stringify(o));
      } catch (e) {}
    }
    ortText();
    $m("#gfvoed").hidden = true;
    $m("#gfvoc").setAttribute("aria-expanded", "false");
    $m("#gfvres").textContent = "";
    neu();
  };
  $m("#gfvoc").onclick = () => {
    const ed = $m("#gfvoed"),
      auf = ed.hidden;
    ed.hidden = !auf;
    $m("#gfvoc").setAttribute("aria-expanded", String(auf));
    if (auf) $m("#gfvq").focus();
  };
  const suche = async () => {
    const q = $m("#gfvq").value.trim(),
      res = $m("#gfvres");
    if (q.length < 2) return;
    res.innerHTML = '<p class="mut">Suche …</p>';
    try {
      const r = await api("/api/geo/search?q=" + encodeURIComponent(q));
      res.innerHTML = r.length ? r.map((e, i) => `<div><button type="button" class="gfvr" data-i="${i}" translate="no">${esc(e.name.split(",").slice(0, 3).join(","))}</button></div>`).join("") : '<p class="mut">Nichts gefunden.</p>';
      res.querySelectorAll(".gfvr").forEach(b => (b.onclick = () => {
        const e = r[+b.dataset.i];
        setOrt({n: e.name.split(",").slice(0, 2).join(",").trim(), la: +e.lat.toFixed(5), lo: +e.lng.toFixed(5)}, true);
      }));
    } catch (e) {
      res.innerHTML = `<p class="mut">${esc((e && e.message) || "Fehler")}</p>`;
    }
  };
  $m("#gfvsb").onclick = suche;
  $m("#gfvq").onkeydown = e => {
    if (e.key === "Enter") (e.preventDefault(), suche());
  };
  $m("#gfvgeo").onclick = async () => {
    const res = $m("#gfvres");
    res.innerHTML = '<p class="mut">Standort wird gesucht …</p>';
    const g = await gfGeo();
    if (!m.isConnected) return;
    if (g.la != null && isFinite(g.la) && isFinite(g.lo)) return setOrt({n: "Mein Standort", la: g.la, lo: g.lo}, false);        // wird nicht gespeichert und nicht gesendet außer als Zahlen der Anfrage
    res.innerHTML = `<p class="mut">${g.e ? "Der Standort ist nicht erlaubt." : "Der Standort ist nicht verfügbar."}</p>`;
  };
  if (heim) $m("#gfvheim").onclick = () => setOrt({n: heim.n || "Heimatort", la: heim.la, lo: heim.lo}, false);
  $m("#gfvkm").onchange = e => {
    S.km = +e.target.value;
    gfLs("vs_km", String(S.km));
    neu();
  };
  m.addEventListener("change", e => {
    if (e.target.id === "gfvsp") ((S.sp = e.target.value), neu());
  });
  $m("#gfvdice").onclick = () => ((S.seed = 1 + Math.floor(Math.random() * 1e9)), lade());
  ortText();
  lade();
}
