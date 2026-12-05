/* =====================  3.102.0 Eigener Wanderführer  =====================
   Assistent „Eigenen Wanderführer anlegen“ (Wanderführer-Seite, neben „Buch anlegen …“): Region (Gebiet, Land, Bundesland), Sportart (auch mehrere), Mindestbewertung (Sterne, Vorgabe 4)
   -> Vorschlagsliste (beste Bewertung zuerst, dann neueste; einzeln abwählbar, weitere Touren per Suche hinzufügbar) -> Buchname („Beste <Sportart> – <Region>“) und Ordner -> ein ganz normales Buch
   (Buchtouren mit Beschreibung aus Eckdaten und Notiz, bis zu 6 Bilder aus den Tourfotos; Server: app/wf_eigen.py).
   „Neue Touren hinzufügen …“ am Buch (nur Bücher mit Auswahlkriterien): zeigt neue, passende Touren; nie löschen oder überschreiben.
   „Aus Tourfotos wählen …“ im Dialog „Beschreibung bearbeiten“ (Buchtour mit verknüpfter Tour). Dialoge: uiModal, Abbrechen links, Hauptaktion rechts, Meldungen an der Stelle (#gfmsg). */
const GFE_MAX = 300;                                      // Buchtouren je Buch beim Anlegen (wie der Server)
const GFE_MIN = [[5, "★★★★★"], [4, "ab ★★★★"], [3, "ab ★★★"], [2, "ab ★★"], [1, "ab ★"]];
const gfeTr = s => (typeof TL === "function" ? TL(s) : s);
const gfeStars = n => "★".repeat(Math.max(0, Math.min(5, n | 0)));
const gfeMinText = n => (GFE_MIN.find(x => x[0] === n) || GFE_MIN[1])[1];
const gfeSportKeys = () => [...new Set(TOURS.map(t => sNorm(t.sport)).filter(Boolean))];
/* Kurzname einer Region („g:pfaelzerwald“, „c|Deutschland“, „s|Deutschland|Saarland“) */
function gfeRegionName(v, fallback) {
  if (!v) return "";
  if (v.startsWith("g:")) {
    const g = gebietListe().find(x => x.id === v.slice(2));
    return g ? g.name : fallback || "";
  }
  return fallback || v.split("|").pop();
}
const gfeSportText = l => (l.length === 1 ? sName(l[0]) : l.length ? l.map(sName).join(", ") : "");
/* Auswahlfeld „Region“: Alle Regionen, Gebiete nach Typ, Länder und Bundesländer (Werte wie der Server sie liest: g:<Gebiet>, c|<Land>, s|<Land>|<Bundesland>) */
function gfeRegionOpts() {
  const L = gebietListe(),
    geb = GEB_TYPEN.map(([k, l]) => {
      const a = L.filter(x => x.typ === k);
      return a.length ? `<optgroup label="${esc(l)}">${a.map(x => `<option value="g:${esc(x.id)}">${esc(x.name)} (${x.n})</option>`).join("")}</optgroup>` : "";
    }).join(""),
    reg = regionOpts();
  return `<option value="">Alle Regionen</option>${geb}${reg ? `<optgroup label="Länder und Bundesländer">${reg}</optgroup>` : ""}`;
}
/* Eine Tour als Zeile mit Häkchen (Anlegen und Hinzufügen): Name, darunter Bewertung · Strecke · Aufstieg · Datum · Fotos · Notiz */
function gfeRow(c, checked, extra) {
  const row = document.createElement("label");
  row.className = "gfnr gfer";
  row.dataset.t = c.tour;
  row.innerHTML = `<input type="checkbox"${checked ? " checked" : ""}><span class="gfnt"><span class="gfnb2" translate="no"><b class="gfnneu"></b></span><small></small></span>`;
  row.querySelector("b").textContent = c.name || "(ohne Namen)";
  const parts = [c.stars ? gfeStars(c.stars) : "", fmtKm(c.km), c.up != null ? fmtAuf(c.up) : "", gfDatum(c.ts), c.fotos ? fmtAnzahl(c.fotos, "Foto", "Fotos") : "", c.note ? "mit Notiz" : "", extra || ""].filter(Boolean),
    sm = row.querySelector("small");
  parts.forEach((t, i) => {                                           // jeder Teil ein eigener Textknoten (die Übersetzung arbeitet je Knoten)
    if (i) sm.append(" · ");
    sm.append(Object.assign(document.createElement("span"), {textContent: t}));
  });
  row.querySelector("input").setAttribute("aria-label", `„${c.name}“ wählen`);
  return row;
}
const gfeQs = o => new URLSearchParams({region: o.region || "", sports: (o.sports || []).join(","), min: String(o.min || 4)}).toString();

/* ---------- Assistent ---------- */
async function gfeAnlegen() {
  const E = {region: "", sports: [], min: 4, items: [], sel: new Set(), ab: new Set(), extra: new Map(), nameEdit: false, seq: 0, busy: false};
  const keys = gfeSportKeys();
  const orSel = '<option value="">Ohne Ordner</option>' + (GF.folders || []).map(f => `<option value="${esc(f)}">${esc(f)}</option>`).join("") + '<option value="\u0001">Neuer Ordner …</option>';
  const m = uiModal(`<h3>Eigenen Wanderführer anlegen</h3>
    <p class="mut fs14 gfeintro">Wähle Region, Sportart und Mindestbewertung. Deine am besten bewerteten Touren kommen als Buchtouren in ein neues Buch, mit Beschreibung (Eckdaten und deine Notiz) und Bildern aus deinen Fotos. Alles lässt sich danach ändern.</p>
    <div class="gfefil">
      <label class="uiplbl">Region<select class="uipin" id="gfergn" aria-label="Region">${gfeRegionOpts()}</select></label>
      <label class="uiplbl">Sportart<select class="uipin" data-spsheet id="gfesp" aria-label="Sportart"></select></label>
      <label class="uiplbl">Mindestbewertung<select class="uipin" id="gfemin" aria-label="Mindestbewertung">${GFE_MIN.map(([n, t]) => `<option value="${n}"${n === 4 ? " selected" : ""}>${t}</option>`).join("")}</select></label>
    </div>
    <h3 class="gfh3 sub">Touren</h3>
    <div class="row gfnbar"><button type="button" class="btn sm ghost" data-all>Alle</button><button type="button" class="btn sm ghost" data-none>Keine</button><span class="mut" id="gfecnt" role="status"></span></div>
    <div class="gfnl gfel" id="gfel" role="group" aria-label="Touren" aria-busy="true"></div>
    <p class="mut fs13" id="gfeinfo" role="status" hidden></p>
    <div class="row gfeplus"><button type="button" class="btn alt sm" id="gfeplus" aria-haspopup="dialog">${symHtml("ic:plus", 17)} Weitere Tour hinzufügen …</button></div>
    <h3 class="gfh3 sub">Buch</h3>
    <label class="uiplbl">Name des Buchs<input class="uipin" id="gfenm" maxlength="80" autocomplete="off"></label>
    <label class="uiplbl">Ordner<select class="uipin" id="gfeor" aria-label="Ordner">${orSel}</select></label>
    <label class="uiplbl" id="gfenl" hidden>Name des neuen Ordners<input class="uipin" id="gfenn" maxlength="60" autocomplete="off"></label>
    <p class="bad" id="gfeerr" role="alert" hidden></p>
    <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfego" disabled>Wanderführer anlegen</button></div>`);
  m.classList.add("gfedlg");
  const $m = s => m.querySelector(s),
    list = $m("#gfel"),
    go = $m("#gfego"),
    err = t => {
      const e = $m("#gfeerr");
      e.textContent = t || "";
      e.hidden = !t;
    },
    all = () => [...E.items, ...[...E.extra.values()].filter(x => !E.items.some(y => y.tour === x.tour))];
  const sportSel = () => {
    const s = $m("#gfesp"),
      sp = sportFilterOptions(keys, E.sports.length === 1 ? E.sports[0] : "");
    s.innerHTML = (E.sports.length > 1 ? `<option value="__multi" selected>${esc(gfeSportText(E.sports))}</option>` + sp.replace('<option value="" selected>', '<option value="">') : sp) + (keys.length > 1 ? `<option value="__pick">Mehrere Sportarten …</option>` : "");
  };
  const nameSuggest = () => {
    if (E.nameEdit) return;
    const sp = E.sports.length === 1 ? sName(E.sports[0]) : "Touren",
      rg = gfeRegionName(E.region);
    $m("#gfenm").value = gfeTr(rg ? `Beste ${sp} – ${rg}` : `Beste ${sp}`).slice(0, 80);
    upd();
  };
  const upd = () => {
    const n = [...list.querySelectorAll("input:checked")].length,
      tot = list.querySelectorAll("input").length,
      nm = $m("#gfenm").value.trim(),
      nl = $m("#gfeor").value === "\u0001";
    $m("#gfecnt").textContent = tot ? `${n} von ${tot} gewählt` : "";
    $m("#gfenl").hidden = !nl;
    go.disabled = E.busy || !n || !nm || (nl && !$m("#gfenn").value.trim());
  };
  const draw = () => {
    const rows = all().sort((a, b) => (b.stars || 0) - (a.stars || 0) || (b.ts || 0) - (a.ts || 0));
    list.innerHTML = "";
    list.removeAttribute("aria-busy");
    if (!rows.length) list.innerHTML = `<p class="mut gfenone" role="status">Keine Tour passt. Senke die Mindestbewertung oder wähle eine andere Region oder Sportart. Mit „Weitere Tour hinzufügen …“ kannst du auch einzelne Touren wählen.</p>`;
    rows.forEach((c, i) => {
      const zus = E.extra.has(c.tour) && !E.items.some(y => y.tour === c.tour);
      const r = gfeRow(c, !E.ab.has(c.tour) && (zus || i < GFE_MAX), zus ? "zusätzlich" : "");
      r.querySelector("input").onchange = e => (e.target.checked ? E.ab.delete(c.tour) : E.ab.add(c.tour), upd());
      list.append(r);
    });
    const info = $m("#gfeinfo"),
      txt = [E.ohne ? (E.ohne === 1 ? "1 Tour ohne Strecke ist nicht dabei." : `${E.ohne} Touren ohne Strecke sind nicht dabei.`) : "", E.total > GFE_MAX ? `Höchstens ${GFE_MAX} Touren je Buch: die am besten bewerteten sind gewählt.` : ""].filter(Boolean).join(" ");
    info.textContent = txt;
    info.hidden = !txt;
    upd();
  };
  const load = async () => {
    const my = ++E.seq;
    list.setAttribute("aria-busy", "true");
    $m("#gfecnt").textContent = "Wird geladen …";
    try {
      const d = await api("/api/guides/eigen/vorschlag?" + gfeQs(E));
      if (my !== E.seq || !m.isConnected) return;
      E.items = d.items;
      E.ohne = d.ohneStrecke;
      E.total = d.total;
      draw();
    } catch (e) {
      if (my === E.seq && m.isConnected) {
        list.innerHTML = "";
        err(`Touren laden nicht möglich: ${e.message}`);
        list.removeAttribute("aria-busy");
      }
    }
  };
  sportSel();
  nameSuggest();
  $m("#gfergn").onchange = e => ((E.region = e.target.value), E.ab.clear(), nameSuggest(), load());
  $m("#gfemin").onchange = e => ((E.min = +e.target.value), E.ab.clear(), load());
  $m("#gfesp").onchange = e => {
    const s = e.target;
    if (s.value === "__pick" || s.value === "__multi") {
      sportSel();
      sportMultiSheet(keys, E.sports, l => {
        E.sports = sgPlain(sgClean(sNormList(l))).slice(0, 20);
        sportSel();
        E.ab.clear();
        nameSuggest();
        load();
      });
      return;
    }
    E.sports = s.value ? sgPlain([s.value]) : [];
    E.ab.clear();
    sportSel();
    nameSuggest();
    load();
  };
  $m("[data-all]").onclick = () => (E.ab.clear(), list.querySelectorAll("input").forEach(c => (c.checked = true)), upd());
  $m("[data-none]").onclick = () => (list.querySelectorAll("input").forEach(c => ((c.checked = false), E.ab.add(c.closest("label").dataset.t))), upd());
  $m("#gfenm").oninput = () => ((E.nameEdit = true), upd());
  $m("#gfeor").onchange = () => (upd(), !$m("#gfenl").hidden && $m("#gfenn").focus());
  $m("#gfenn").oninput = upd;
  $m("[data-x]").onclick = () => m.remove();
  $m("#gfeplus").onclick = async () => {
    const add = await gfeWeitere(all().map(c => c.tour));
    if (!add || !add.length) return;
    add.forEach(c => (E.extra.set(c.tour, c), E.ab.delete(c.tour)));
    draw();
  };
  go.onclick = async () => {
    err("");
    const ids = [...list.querySelectorAll("input:checked")].map(c => c.closest("label").dataset.t),
      nl = $m("#gfeor").value === "\u0001",
      ordner = nl ? $m("#gfenn").value.trim() : $m("#gfeor").value,
      name = $m("#gfenm").value.trim();
    E.busy = true;
    go.disabled = true;
    go.textContent = "Wird angelegt …";
    $m("#gfel").setAttribute("aria-busy", "true");
    try {
      const r = await gfJson("/api/guides/eigen", {name, ordner, region: E.region, sports: E.sports, min: E.min, tours: ids, lang: window.LANG || "de"});
      m.remove();
      gfLs("o_" + r.book, "1");                                                       // das neue Buch ist aufgeklappt
      if (ordner) gfLs(gfFKey(ordner), "o");
      await gfReload([`Wanderführer „${r.book}“ angelegt`, gfBTitel(r.touren), r.bilder ? fmtAnzahl(r.bilder, "Bild", "Bilder") : ""].filter(Boolean).join(" · "));
    } catch (e) {
      E.busy = false;
      go.textContent = "Wanderführer anlegen";
      $m("#gfel").removeAttribute("aria-busy");
      err(`Anlegen nicht möglich: ${e.message}`);
      upd();
    }
  };
  load();
  setTimeout(() => $m("#gfergn") && $m("#gfergn").focus({preventScroll: true}), 0);
}

/* „Weitere Tour hinzufügen …“: Suche über alle eigenen Touren mit Strecke (auch ohne Bewertung oder außerhalb der Auswahl); gibt die gewählten Touren zurück (oder null) */
function gfeWeitere(haben) {
  return new Promise(res => {
    const sel = new Map();
    const m = uiModal(`<h3>Weitere Tour hinzufügen</h3>
      <input type="search" class="gfq gfeq" id="gfewq" placeholder="Tour suchen" aria-label="Tour suchen" autocomplete="off">
      <div class="gfnl gfel" id="gfewl" role="group" aria-label="Touren"></div>
      <p class="bad" id="gfewe" role="alert" hidden></p>
      <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfewok" disabled>Hinzufügen</button></div>`);
    let seq = 0,
      done = false;
    const l = m.querySelector("#gfewl"),
      ok = m.querySelector("#gfewok"),
      fin = v => {
        if (done) return;
        done = true;
        m.remove();
        res(v);
      };
    m.onClose = () => fin(null);
    const upd = () => {
      ok.disabled = !sel.size;
      ok.textContent = sel.size ? `${sel.size} hinzufügen` : "Hinzufügen";
    };
    const search = async () => {
      const my = ++seq;
      try {
        const d = await api("/api/guides/eigen/suche?q=" + encodeURIComponent(m.querySelector("#gfewq").value.trim()));
        if (my !== seq || !m.isConnected) return;
        l.innerHTML = "";
        const rows = d.items.filter(c => !haben.includes(c.tour));
        if (!rows.length) l.innerHTML = '<p class="mut gfenone" role="status">Keine weitere Tour gefunden.</p>';
        rows.forEach(c => {
          const r = gfeRow(c, sel.has(c.tour));
          r.querySelector("input").onchange = e => (e.target.checked ? sel.set(c.tour, c) : sel.delete(c.tour), upd());
          l.append(r);
        });
      } catch (e) {
        const x = m.querySelector("#gfewe");
        x.textContent = `Suchen nicht möglich: ${e.message}`;
        x.hidden = false;
      }
    };
    let t = 0;
    m.querySelector("#gfewq").oninput = () => (clearTimeout(t), (t = setTimeout(search, 200)));
    m.querySelector("[data-x]").onclick = () => fin(null);
    ok.onclick = () => fin([...sel.values()]);
    search();
    setTimeout(() => m.querySelector("#gfewq") && m.querySelector("#gfewq").focus({preventScroll: true}), 0);
  });
}

/* ---------- Aktualisieren: „Neue Touren der Auswahl hinzufügen?“ ---------- */
function gfeAuswahlText(a) {
  return [gfeRegionName(a.region, a.regionName) || "Alle Regionen", gfeSportText(a.sports) || "Alle Sportarten"];
}
/* Zeile „Auswahl: Region · Sportart · ab ★★★★“ im aufgeklappten Buch (nur Bücher mit Auswahlkriterien); jeder Teil ein eigener Knoten für die Übersetzung */
function gfeAuswahlZeile(a) {
  const [rg, sp] = gfeAuswahlText(a);
  return `<p class="mut fs13 gfeai"><span>Auswahl:</span> <span translate="no">${esc(rg)} · ${esc(sp)}</span> · <span>${esc(gfeMinText(a.min))}</span></p>`;
}
async function gfeNeu(b) {
  const m = uiModal(`<h3>Neue Touren der Auswahl hinzufügen?</h3><p class="mut gfnlead" translate="no">${esc(gfBuch(b))}</p>
    <div id="gfenb"><p class="mut" role="status">Wird geladen …</p></div>
    <div class="uifoot" id="gfenf"><button type="button" class="btn ghost" data-x>Später</button><button type="button" class="btn" id="gfenok" disabled>Hinzufügen</button></div>`);
  const body = m.querySelector("#gfenb"),
    ok = m.querySelector("#gfenok"),
    close = () => m.remove();
  m.querySelector("[data-x]").onclick = close;
  let d;
  try {
    d = await api("/api/guides/eigen/neu?book=" + encodeURIComponent(b.key));
  } catch (e) {
    body.innerHTML = errCard(e);
    return;
  }
  const crit = gfeAuswahlZeile(d);
  if (!d.items.length) {
    body.innerHTML = `${crit}<p id="gfenone">Keine neuen Touren, die zur Auswahl passen.</p><p class="mut fs14">Hier erscheinen Touren, die seit dem Anlegen dazugekommen sind oder inzwischen zur Auswahl passen.</p>`;
    m.querySelector("#gfenf").innerHTML = '<button type="button" class="btn" data-x>Schließen</button>';
    m.querySelector("[data-x]").onclick = close;
    return;
  }
  body.innerHTML = `${crit}<p class="mut fs14">Diese Touren passen zur Auswahl und sind noch nicht im Buch.</p>
    <div class="row gfnbar"><button type="button" class="btn sm ghost" data-all>Alle</button><button type="button" class="btn sm ghost" data-none>Keine</button><span class="mut" id="gfecnt" role="status"></span></div>
    <div class="gfnl gfel" id="gfel" role="group" aria-label="Touren"></div>
    <p class="mut fs13">Nicht gewählte Touren werden nicht noch einmal vorgeschlagen. Vorhandene Buchtouren bleiben unverändert.</p>
    <p class="bad" id="gfeerr" role="alert" hidden></p>`;
  const list = body.querySelector("#gfel"),
    upd = () => {
      const n = list.querySelectorAll("input:checked").length;
      body.querySelector("#gfecnt").textContent = `${n} von ${d.items.length} gewählt`;
      ok.disabled = !n;
    };
  d.items.forEach(c => {
    const r = gfeRow(c, true);
    r.querySelector("input").onchange = upd;
    list.append(r);
  });
  body.querySelector("[data-all]").onclick = () => (list.querySelectorAll("input").forEach(c => (c.checked = true)), upd());
  body.querySelector("[data-none]").onclick = () => (list.querySelectorAll("input").forEach(c => (c.checked = false)), upd());
  upd();
  ok.onclick = async () => {
    ok.disabled = true;
    try {
      const ids = [...list.querySelectorAll("input:checked")].map(c => c.closest("label").dataset.t),
        r = await gfJson("/api/guides/eigen/hinzu", {book: b.key, tours: ids, lang: window.LANG || "de"});
      m.remove();
      await gfReload([`${gfBTitel(r.touren)} hinzugefügt`, r.bilder ? fmtAnzahl(r.bilder, "Bild", "Bilder") : ""].filter(Boolean).join(" · "));
    } catch (e) {
      const x = body.querySelector("#gfeerr");
      x.textContent = `Hinzufügen nicht möglich: ${e.message}`;
      x.hidden = false;
      ok.disabled = false;
    }
  };
}

/* ---------- Fotos der Tour wählen (aus „Beschreibung bearbeiten“) ---------- */
async function gfeFotos(x, info) {
  let d;
  try {
    d = await api(`/api/guides/tour/${x.id}/fotos`);
  } catch (e) {
    gfFail("Fotos öffnen", e);
    return null;
  }
  const frei = Math.max(0, info.max - info.bilder.length),
    nur = d.fotos.filter(f => !f.schon);
  return new Promise(res => {
    const m = uiModal(`<h3>Fotos der Tour wählen</h3><p class="mut gfnlead" translate="no">${esc(x.title)}</p>
      <p class="mut fs14" id="gfpinfo" role="status"></p>
      ${d.fotos.length ? `<div class="gfpg" id="gfpg" role="group" aria-label="Fotos der Tour"></div>` : '<p class="mut" id="gfpnone">Zu dieser Tour gibt es keine Fotos.</p>'}
      <p class="bad" id="gfpe" role="alert" hidden></p>
      <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfpok" disabled>Hinzufügen</button></div>`);
    let done = false;
    const sel = new Set(),
      ok = m.querySelector("#gfpok"),
      fin = v => {
        if (done) return;
        done = true;
        m.remove();
        res(v);
      },
      upd = () => {
        const g = m.querySelector("#gfpg");
        m.querySelector("#gfpinfo").textContent = !d.fotos.length ? "" : !frei ? `Die Buchtour hat schon ${info.max} Bilder. Entferne zuerst ein Bild.` : !nur.length ? "Alle Fotos der Tour sind schon dabei." : `${sel.size} von ${frei} möglichen Bildern gewählt`;
        if (g) g.querySelectorAll(".gfpf:not([data-schon])").forEach(b => (b.disabled = !sel.has(+b.dataset.id) && sel.size >= frei));
        ok.disabled = !sel.size;
      };
    m.onClose = () => fin(null);
    const g = m.querySelector("#gfpg");
    if (g)
      d.fotos.forEach((f, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "gfpf";
        b.dataset.id = f.id;
        b.innerHTML = `<img src="/pic/${f.id}?size=240&v=${encodeURIComponent(f.v || "")}" alt="" loading="lazy" decoding="async"><span class="gfpk" aria-hidden="true">✓</span>${f.rating > 0 ? `<span class="gfps" aria-hidden="true">${gfeStars(f.rating)}</span>` : ""}${f.schon ? "<small>schon dabei</small>" : ""}`;
        b.setAttribute("aria-label", `Foto ${i + 1} von ${d.fotos.length}${f.schon ? ", schon dabei" : ""}`);
        if (f.schon || !frei) {
          b.disabled = true;
          if (f.schon) b.dataset.schon = "1";
        } else {
          b.setAttribute("aria-pressed", "false");
          b.onclick = () => {
            const on = !sel.has(f.id);
            on ? sel.add(f.id) : sel.delete(f.id);
            b.setAttribute("aria-pressed", String(on));
            b.classList.toggle("on", on);
            upd();
          };
        }
        g.append(b);
      });
    m.querySelector("[data-x]").onclick = () => fin(null);
    ok.onclick = async () => {
      ok.disabled = true;
      try {
        const r = await gfJson(`/api/guides/tour/${x.id}/bilder/fotos`, {ids: [...sel]});
        fin(r);
      } catch (e) {
        const el = m.querySelector("#gfpe");
        el.textContent = `Fotos hinzufügen nicht möglich: ${e.message}`;
        el.hidden = false;
        ok.disabled = false;
      }
    };
    upd();
  });
}
