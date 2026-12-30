/* =====================  3.135.0 Karte: eine Leiste und Gebiete als Ansicht der Karte  =====================
   Die Bedienfelder bleiben dieselben Knoten wie bisher (64-kartenseite.js); hier werden sie nur neu angeordnet:
   Leiste oben links (Touren | Gebiete, Zeit, „Sportarten“, „Anzeige“), Zoom und Standort rechts, „Touren im Ausschnitt“ unten. Sportarten und Anzeige öffnen sich darunter.
   Am Handy bleibt das Blatt „Filter & Ebenen“, dazu kommt der Umschalter. „Seite anpassen“ (ausblenden, umordnen) gilt weiter: im Bearbeitungsmodus stehen die Felder wie bisher. */
const KL_MERK = "mt_karte_modus";
const klModus = () => {
  try {
    return sessionStorage.getItem(KL_MERK) === "gebiete" ? "gebiete" : "touren";
  } catch (e) {
    return "touren";
  }
};
const klId = id => document.getElementById(id);
const klHandy = () => document.documentElement.classList.contains("mob");
let klUmriss = null;

function klZu() {
  const ui = document.querySelector(".mapui");
  if (!ui) return;
  ui.classList.remove("kl-sport", "kl-anzeige");
  ["klsp", "klan"].forEach(i => klId(i) && klId(i).setAttribute("aria-expanded", "false"));
}

/* Beschriftung des Sportarten-Knopfs: nennt, wenn etwas abgewählt ist */
function klBeschriften() {
  const b = klId("klsp");
  if (!b) return;
  const alle = document.querySelectorAll("#ms .chip[data-s]").length,
    an = document.querySelectorAll("#ms .chip[data-s].on").length,
    t = an === alle ? "Sportarten: alle" : `Sportarten: ${an} von ${alle}`;
  b.querySelector("span").textContent = typeof window.TL === "function" ? window.TL(t) : t;
  b.classList.toggle("klaktiv", an !== alle);
}

/* ---------- Gebiete neben der Karte ---------- */
function klGebiete() {
  const box = klId("klgl");
  if (!box) return;
  const ts = kaState().tours,
    st = gbStats(ts),
    such = Gebiete.fold(klId("klgq").value),
    rows = gbRows()
      .filter(r => st[r.id] && (!such || r.s.split("|").some(x => x.includes(such))))
      .sort((a, b) => st[b.id].n - st[a.id].n || a.name.localeCompare(b.name, "de"));
  box.innerHTML = rows.length
    ? rows
        .map(
          r =>
            `<div class="klgr"><button type="button" class="klgz" data-g="${esc(r.id)}" aria-pressed="false"><b>${esc(r.name)}</b><small>${esc(fmtAnzahl(st[r.id].n, "Tour", "Touren"))}${r.land ? " · " + esc(r.land) : ""}</small></button>` +
            `<a class="klga" href="#/area/${encodeURIComponent(r.id)}" title="Gebietsseite" aria-label="Gebietsseite ${esc(r.name)}">›</a></div>`
        )
        .join("")
    : `<p class="klleer">${such ? "Kein Gebiet gefunden." : "In dieser Auswahl liegt keine Tour in einem bekannten Gebiet."}</p>`;
  box.querySelectorAll(".klgz").forEach(b => (b.onclick = () => klZeigen(b, ts)));
}
/* Auf das Gebiet zoomen: Ausschnitt nach den Tourstarts, Grenze (falls das Gebiet eine eigene hat) gestrichelt */
function klZeigen(knopf, ts) {
  const id = knopf.dataset.g,
    g = Gebiete.nach[id],
    punkte = ts.filter(t => inGebiet(t, id) && okPt([t.lat, t.lng])).map(t => [t.lat, t.lng]);
  klOhneUmriss();
  document.querySelectorAll(".klgz").forEach(x => x.setAttribute("aria-pressed", String(x === knopf)));
  klUmriss = L.layerGroup().addTo(map);
  const stil = {color: "#f2c230", weight: 3, dashArray: "8 6", fill: false, interactive: false};
  ((g && g.boxen) || []).forEach(b => L.rectangle([[b[0], b[1]], [b[2], b[3]]], stil).addTo(klUmriss));
  ((g && g.poly) || []).forEach(p => L.polygon(p, stil).addTo(klUmriss));
  map._kaUser = true;
  if (punkte.length) map.fitBounds(punkte, {maxZoom: 13, paddingTopLeft: klHandy() ? [20, 80] : [340, 80], paddingBottomRight: klHandy() ? [20, map.getSize().y * 0.45] : [60, 40]});
}
function klOhneUmriss() {
  if (klUmriss) klUmriss.remove();
  klUmriss = null;
}

function klSetze(modus) {
  try {
    sessionStorage.setItem(KL_MERK, modus);
  } catch (e) {}
  const ui = document.querySelector(".mapui");
  if (!ui) return;
  klZu();
  ui.classList.toggle("kl-gebiete", modus === "gebiete");
  document.querySelectorAll("[data-klm]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.klm === modus)));
  if (modus === "gebiete") klGebiete();
  else klOhneUmriss();
}

/* ---------- Leiste aufbauen; läuft nach jedem Neuordnen der Seite (kaAfter) ---------- */
function klBau(edit) {
  const ui = document.querySelector("#kax .mapui");
  if (!ui) return;
  let bar = klId("klbar");
  if (!bar) {
    bar = document.createElement("div");
    bar.id = "klbar";
    bar.className = "box klbar";
    bar.innerHTML = `<div class="klseg" role="group" aria-label="Ansicht der Karte"><button type="button" data-klm="touren">Touren</button><button type="button" data-klm="gebiete">Gebiete</button></div>
      <button type="button" class="chip mact" id="klsp" aria-expanded="false"><span>Sportarten: alle</span> ▾</button>
      <button type="button" class="chip mact" id="klan" aria-expanded="false"><span>Anzeige</span> ▾</button>`;
    ui.prepend(bar);
    const geb = document.createElement("div");
    geb.id = "klgeb";
    geb.className = "box klgeb";
    geb.innerHTML = `<input type="search" id="klgq" placeholder="Gebiet suchen" aria-label="Gebiet suchen" autocomplete="off"><div id="klgl"></div><a class="klalle" href="#/areas">Alle Gebiete mit Zahlen und eigene Gebiete ›</a>`;
    ui.appendChild(geb);
    L.DomEvent.disableScrollPropagation(geb);
    bar.querySelectorAll("[data-klm]").forEach(b => (b.onclick = () => klSetze(b.dataset.klm)));
    [["klsp", "kl-sport"], ["klan", "kl-anzeige"]].forEach(([i, k]) => {
      klId(i).onclick = () => {
        const auf = !ui.classList.contains(k);
        closePanels();
        klZu();
        ui.classList.toggle(k, auf);
        klId(i).setAttribute("aria-expanded", String(auf));
      };
    });
    klId("klgq").oninput = klGebiete;
    ui.addEventListener("click", () => setTimeout(klBeschriften, 0));
    klId("my") && klId("my").addEventListener("change", () => klModus() === "gebiete" && klGebiete());
    klId("ms") && klId("ms").addEventListener("click", () => setTimeout(() => klModus() === "gebiete" && klGebiete(), 0));
    map.on("click", klZu);
    if (map.zoomControl) map.zoomControl.setPosition("topright");
    // Kartenart in dieselbe Spalte rechts: der Knoten wird umgehängt (setPosition baute ihn neu, die Schließ-Regeln hingen dann am alten)
    if (map._lc && !klHandy() && map._controlCorners.topright) map._controlCorners.topright.appendChild(map._lc.getContainer());
  }
  /* Sportarten/Anzeige nur anbieten, wenn das Feld nicht über „Seite anpassen“ ausgeblendet ist */
  const fehlt = id => {
    const w = klId("kap-" + id);
    return !w || w.classList.contains("sl-off");
  };
  klId("klsp").hidden = fehlt("sport");
  klId("klan").hidden = fehlt("stil") && fehlt("ebenen");
  ui.classList.toggle("kl", !edit);
  const jahr = klId("kap-jahr");
  if (jahr && !edit) bar.insertBefore(jahr, klId("klsp"));
  klSetze(klModus());
  klBeschriften();
}
{
  const nachher = kaAfter;
  window.kaAfter = (root, edit, pres) => {
    nachher(root, edit, pres);
    klBau(edit);
  };
  const vorher = kaBefore;
  window.kaBefore = (root, edit) => {
    const jahr = klId("kap-jahr"),
      ui = root.querySelector(".mapui");
    if (jahr && ui && jahr.parentElement !== ui) ui.appendChild(jahr); // zurück, damit „Seite anpassen“ es wie bisher findet
    vorher(root, edit);
  };
}
document.addEventListener("keydown", e => e.key === "Escape" && !document.querySelector(".tpanel, .uimod, .uidlg") && klZu(), true); // ein offenes Fenster darin schließt zuerst allein
/* Ein Tipp daneben schließt „Sportarten“ und „Anzeige“ (wie bei allen Bedienfeldern der Karte) */
document.addEventListener("pointerdown", e => {
  if (e.target.closest && !e.target.closest("#klbar, .kapw[data-kp=sport], .kapw[data-kp=stil], .kapw[data-kp=ebenen], .tpanel, .uidlg, .uimod")) klZu();
}, true);
