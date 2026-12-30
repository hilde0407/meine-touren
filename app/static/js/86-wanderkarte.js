/* =====================  3.136.0 Eigene Wanderkarte  =====================
   Wer möchte, trägt auf seinem Gerät den eigenen Schlüssel eines Kartenanbieters ein. Die Karte erscheint dann unter „Kartenart“ als „Wanderkarte“.
   Schlüssel und Wahl liegen nur in diesem Browser; die Kacheln kommen direkt vom Anbieter (nicht über den Server, nicht in den Offline-Speicher:
   mehrere Anbieter verbieten das Zwischenspeichern). Nur die Anbieter dieser Liste sind möglich (sie stehen in der Content-Security-Policy, main.py). */
const Wanderkarte = {
  VORLAGEN: {
    thunderforest: {name: "Thunderforest Outdoors", url: "https://tile.thunderforest.com/outdoors/{z}/{x}/{y}.png?apikey={key}", quelle: "© Thunderforest, © OpenStreetMap", seite: "https://www.thunderforest.com/pricing/"},
    maptiler: {name: "MapTiler Outdoor", url: "https://api.maptiler.com/maps/outdoor-v2/256/{z}/{x}/{y}.png?key={key}", quelle: "© MapTiler, © OpenStreetMap", seite: "https://www.maptiler.com/cloud/pricing/"},
    ign: {name: "IGN Plan (Frankreich, ohne Schlüssel)", url: "https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&TILEMATRIXSET=PM&FORMAT=image/png&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}", quelle: "© IGN", ohne: true},
  },
  MERK: "mt-wanderkarte",
  lesen() {
    try {
      const w = JSON.parse(localStorage.getItem(Wanderkarte.MERK) || "null");
      return w && Wanderkarte.VORLAGEN[w.v] && (Wanderkarte.VORLAGEN[w.v].ohne || w.key) ? w : null;
    } catch (e) {
      return null;
    }
  },
  setzen(v, key) {
    try {
      if (!v) {
        localStorage.removeItem(Wanderkarte.MERK);
      } else {
        localStorage.setItem(Wanderkarte.MERK, JSON.stringify({v, key: key || "", an: true})); // gleich anzeigen
      }
    } catch (e) {}
  },
  /* Ob die eigene Karte gerade gewählt ist, steht bewusst hier und nicht in „mapstyle“: das wird zwischen den Geräten abgeglichen, der Schlüssel nicht. */
  zeigen(an) {
    const w = Wanderkarte.lesen();
    if (!w) return;
    try {
      localStorage.setItem(Wanderkarte.MERK, JSON.stringify({...w, an}));
    } catch (e) {}
  },
  ebene() {
    const w = Wanderkarte.lesen();
    if (!w) return null;
    const p = Wanderkarte.VORLAGEN[w.v];
    return L.tileLayer(p.url.replace("{key}", encodeURIComponent(w.key)), {maxZoom: 19, attribution: p.quelle, referrerPolicy: "strict-origin-when-cross-origin"});
  },
  dialog() {
    document.querySelectorAll(".uimod").forEach(m => m.remove());
    const w = Wanderkarte.lesen();
    let v = w ? w.v : "";
    const m = uiModal(`<h3>Eigene Wanderkarte</h3><p class="mut">Gilt nur auf diesem Gerät. Die Karte steht danach unter „Kartenart“ als „Wanderkarte“.</p>
      <div class="chips chwrap" role="group" aria-label="Anbieter">${[["", "Aus"], ...Object.entries(Wanderkarte.VORLAGEN).map(([k, p]) => [k, p.name])].map(([k, l]) => choiceChip("wkv", k, l, v === k)).join("")}</div>
      <div class="field" id="wkkw"><label for="wkk">Dein Schlüssel</label><input id="wkk" autocomplete="off" autocapitalize="off" spellcheck="false" value="${esc((w && w.key) || "")}">
        <p class="mut fs13">Den Schlüssel bekommst du beim Anbieter; dort stehen auch Preise und Bedingungen. <a id="wka" target="_blank" rel="noopener">Zur Seite des Anbieters</a></p></div>
      <p class="mut" id="wkm" role="status"></p>
      <div class="uifoot"><button class="btn ghost" id="wkx">Abbrechen</button><button class="btn" id="wks">Speichern</button></div>`);
    const q = s => m.querySelector(s),
      zeig = () => {
        const p = Wanderkarte.VORLAGEN[v];
        q("#wkkw").hidden = !p || !!p.ohne;
        if (p && p.seite) q("#wka").href = p.seite;
        m.querySelectorAll("[data-wkv]").forEach(b => {
          b.classList.toggle("on", b.dataset.wkv === v);
          b.setAttribute("aria-pressed", String(b.dataset.wkv === v));
        });
      };
    m.querySelectorAll("[data-wkv]").forEach(b => (b.onclick = () => ((v = b.dataset.wkv), (q("#wkm").textContent = ""), zeig())));
    zeig();
    q("#wkx").onclick = () => m.remove();
    q("#wks").onclick = () => {
      const p = Wanderkarte.VORLAGEN[v],
        key = q("#wkk").value.trim();
      if (p && !p.ohne && !/^[A-Za-z0-9._-]{8,128}$/.test(key)) {
        q("#wkm").textContent = "Bitte den Schlüssel vollständig eintragen (Buchstaben und Ziffern, ohne Leerzeichen).";
        return;
      }
      Wanderkarte.setzen(v, p && !p.ohne ? key : "");
      m.remove();
      route();
    };
  },
};
const wkZeile = () => `<div class="row mt8"><button type="button" class="btn alt sm" data-wk>Eigene Wanderkarte …</button></div>`;
document.addEventListener("click", e => e.target.closest && e.target.closest("[data-wk]") && Wanderkarte.dialog());
