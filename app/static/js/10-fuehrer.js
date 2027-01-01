/* =====================  3.74.0 Wanderführer: Ordner, Umbenennen, Verschieben, Übertragen, Tournamen angleichen  =====================
   Gehört seit 3.99.0 zu den Touren (Knopf „Wanderführer“ in der Tourenliste; vorher Statistik → Orte & Ausrüstung; gfMount/gfDraw in 10-auswertung.js) und folgt dem Tagebuch (Wanderführer ab 2.4.0, Ordner ab 2.25.0, Datei ab 2.13.0):
   - Ordner enthalten Bücher (anlegen, umbenennen, löschen – nie Bücher; Bücher in Ordner verschieben oder aus dem Ordner entfernen)
   - Buch: umbenennen, GPX-Dateien hinzufügen, löschen; Buchtour: umbenennen, in ein anderes Buch verschieben, löschen
   - Übertragen: Wanderführer exportieren (GET /api/guides/export, Format „tourentagebuch-wanderfuehrer“) und importieren (Vorschau, nichts wird überschrieben)
   - Tournamen angleichen: Vorschlag Buchtour-Titel -> Tourname aus dem Abgleich „gewandert“, Vorschau Alt -> Neu, Protokoll und Rückgängig; optional auch bei Komoot (Vorgabe aus, nur mit Bestätigung)
   Dialoge: uiConfirm/uiPrompt/uiAlert (Abbrechen links, Hauptaktion rechts, klebende Fußzeile .uifoot); Meldungen an der Stelle der Aktion (#gfmsg). */
const gfJson = (u, body, method) => api(u, {method: method || "POST", headers: {"content-type": "application/json"}, body: body === undefined ? undefined : JSON.stringify(body)});
const gfFail = (vorgang, e) => uiAlert({text: `${vorgang} nicht möglich: ${(e && e.message) || e}`});
/* Seite neu aufbauen (Daten frisch, Scrollstand und Filter bleiben), Meldung steht danach an der Stelle der Aktion */
async function gfReload(msg, extra) {
  GF.msg = msg || "";
  GF.msgT = Date.now();
  GF.extra = extra || [];                         // 3.76.0: Knöpfe/Links an der Meldung: [{t, href}] oder [{t, fn}] („Rückgängig machen“, „Planung öffnen“)
  const host = $("#gfx");
  if (!host) return route();
  await gfAuto();                                 // 3.132.0: eben importierte oder angelegte Bücher gleich einsortieren
  const old = $("#gfmsg");
  if (old) old.textContent = "";                  // die Meldung der vorigen Aktion verschwindet, sobald die nächste fertig ist
  const y = window.scrollY;
  const [gp, gfo] = await gfLoad();               // nur Bücher und Ordner neu lesen und nur diesen Teil zeichnen (kein Neuaufbau der Seite)
  if (!$("#gfx")) return;
  GF.plan = gfo.plan !== false;
  GF.rz = gfo.regionZurueck || 0;
  const sub = $("#gfsub");
  if (sub) sub.innerHTML = gp.length ? gfSum(gp) : "";
  gfMount($("#gfx"), gp, new URLSearchParams((location.hash.split("?")[1] || "")), gfo.folders || []);
  window.scrollTo(0, y);
  dispatchEvent(new Event("gf:changed"));         // Wunschliste nachziehen
}
const gfBuch = b => (b && b.book) || "(ohne Buch)";
const gfBTitel = n => fmtAnzahl(n, "Buchtour", "Buchtouren");
/* Auswahl-Menü im Dialog: Eintrag = [Kennung, Symbolschlüssel, Text, gefährlich?]; gibt die gewählte Kennung zurück (oder null) */
async function gfMenu(title, items) {
  let choice = null;
  const btn = ([k, ic, tx, danger]) => `<button type="button" class="btn ghost${danger ? " gfdanger" : ""}" data-m="${k}">${ic.startsWith("ic:") ? symHtml(ic, 17) + " " : ic + " "}${tx}</button>`;
  await uiAlert({
    title,
    html: `<div class="slmenu">${items.filter(Boolean).map(btn).join("")}</div>`,
    ok: "Schließen",
    onOpen: (box, ok) => box.querySelectorAll("[data-m]").forEach(x => (x.onclick = () => ((choice = x.dataset.m), ok.click()))),
  });
  return choice;
}

/* ---------- Ordner ---------- */
async function gfFolderNew() {
  const n = await uiPrompt({title: "Neuer Ordner", label: "Name", ok: "Anlegen", min: 1});
  if (n == null) return;
  try {
    const r = await gfJson("/api/guides/folders", {name: n});
    await gfReload(`Ordner „${r.name}“ gespeichert`);
  } catch (e) {
    gfFail("Ordner anlegen", e);
  }
}
async function gfFolderRename(name) {
  const n = await uiPrompt({title: "Ordner umbenennen", label: "Name", value: name, ok: "Speichern", min: 1});
  if (n == null || n.trim() === name) return;
  try {
    const r = await gfJson("/api/guides/folders/rename", {name, new: n});
    gfLs(gfFKey(r.name), gfLs(gfFKey(name)) === "z" ? "z" : "o");             // Klappzustand wandert mit dem Namen
    gfLs(gfFKey(name), "o");
    await gfReload(`Ordner „${r.name}“ gespeichert`);
  } catch (e) {
    gfFail("Ordner umbenennen", e);
  }
}
async function gfFolderDelete(name) {
  const n = GF.books.filter(b => b.folder === name).length;
  const text = n
    ? n === 1
      ? "Das Buch darin bleibt erhalten und kommt zurück nach „Ohne Ordner“."
      : `Die ${n} Bücher darin bleiben erhalten und kommen zurück nach „Ohne Ordner“.`
    : "Der Ordner ist leer.";
  if (!(await uiConfirm({title: `Ordner „${name}“ löschen?`, text, ok: "Löschen", danger: true}))) return;
  try {
    await api("/api/guides/folders?name=" + encodeURIComponent(name), {method: "DELETE"});
    gfLs(gfFKey(name), "o");                                                  // ein später neu angelegter Ordner gleichen Namens beginnt offen
    await gfReload("Ordner gelöscht");
  } catch (e) {
    gfFail("Löschen", e);
  }
}
/* Auswahl „Ordner oder Buch“ für Verschieben: Auswahlfeld mit den vorhandenen Einträgen und „Neu …“ (dann Namensfeld); gibt {name, neu} zurück oder null */
async function gfPickTarget(o) {
  let sel = o.first,
    inp = null;
  const html = `${o.lead || ""}<label class="uiplbl">${o.label}<select class="uipin" id="gfsel">${o.options.map(([v, t]) => `<option value="${esc(v)}"${v === o.first ? " selected" : ""}>${esc(t)}</option>`).join("")}<option value="\u0001"${o.first === "\u0001" ? " selected" : ""}>${o.neuText}</option></select></label>
    <label class="uiplbl" id="gfnl">${o.neuLabel}<input class="uipin" id="gfnn" maxlength="${o.max}" autocomplete="off"></label>`;
  const ok = await uiConfirm({
    title: o.title,
    html,
    ok: "Verschieben",
    onOpen: (box, bOk) => {
      const s = box.querySelector("#gfsel"),
        l = box.querySelector("#gfnl");
      inp = box.querySelector("#gfnn");
      const chk = () => {
        sel = s.value;
        l.hidden = sel !== "\u0001";
        bOk.disabled = sel === "\u0001" && !inp.value.trim();
      };
      s.onchange = chk;
      inp.oninput = chk;
      inp.addEventListener("keydown", e => {
        if (e.key === "Enter" && !bOk.disabled) {
          e.preventDefault();
          bOk.click();
        }
      });
      chk();
      if (sel === "\u0001") setTimeout(() => inp.focus(), 0);
      else s.focus();
    },
  });
  if (!ok) return null;
  return sel === "\u0001" ? {name: inp.value.trim(), neu: true} : {name: sel, neu: false};
}
async function gfBookMove(b) {
  const t = await gfPickTarget({
    title: "In Ordner verschieben",
    lead: `<p class="mut" translate="no">${esc(gfBuch(b))}</p>`,
    label: "Ordner",
    neuText: "Neuer Ordner …",
    neuLabel: "Name des neuen Ordners",
    max: 60,
    options: GF.folders.map(f => [f, f]),
    first: b.folder || GF.folders[0] || "\u0001",
  });
  if (!t) return;
  try {
    await gfJson("/api/guides/folders/move", {books: [b.key], folder: t.name});
    await gfReload(`„${gfBuch(b)}“ in „${t.name}“ verschoben`);
  } catch (e) {
    gfFail("Verschieben", e);
  }
}
async function gfBookUnfolder(b) {
  try {
    await gfJson("/api/guides/folders/move", {books: [b.key], folder: null});
    await gfReload(`„${gfBuch(b)}“ aus dem Ordner entfernt`);
  } catch (e) {
    gfFail("Entfernen", e);
  }
}

/* ---------- Buch ---------- */
async function gfBookMenu(b) {
  const k = await gfMenu(gfBuch(b), [
    ["ren", "✎", "Umbenennen …"],
    ["binfo", "ic:text", "Beschreibung des Buchs bearbeiten …"],
    ["mv", "ic:folder", "In Ordner verschieben …"],
    b.folder ? ["un", "✕", "Aus Ordner entfernen"] : null,
    ["add", "ic:plus", "GPX-Dateien hinzufügen …"],
    b.locked ? null : ["lock", "🔒", "Nicht weitergeben …"],
    ["del", "🗑", "Buch löschen …", true],
  ]);
  if (k === "ren") return gfBookRename(b);
  if (k === "binfo") return gfBookInfoEdit(b);
  if (k === "mv") return gfBookMove(b);
  if (k === "un") return gfBookUnfolder(b);
  if (k === "add") return gfBookAdd(b);
  if (k === "del") return gfBookDelete(b);
  if (k === "lock") return gfBookLock(b);
}
/* 3.140.0: einmalige Sperre gegen Weitergabe (wf_sperre.py) – bewusst ohne Zurücknehmen */
async function gfBookLock(b) {
  const text = "Das Buch kommt nie in die Wanderführer-Datei, und sein Buchtext nie in ein PDF. Ansehen, Planen und Sicherungen bleiben. Das lässt sich nicht zurücknehmen.";
  if (!(await uiConfirm({title: `„${b.key}“ nicht weitergeben?`, text, ok: "Dauerhaft sperren", danger: true}))) return;
  try {
    await gfJson("/api/guides/book/lock", {book: b.key});
    await gfReload("Buch gesperrt");
  } catch (e) {
    gfFail("Sperren", e);
  }
}
async function gfBookRename(b) {
  const n = await uiPrompt({title: "Buch umbenennen", label: "Name des Buchs", value: b.key, ok: "Speichern", min: 1});
  if (n == null || n.trim() === b.key) return;
  try {
    await gfJson("/api/guides/book/rename", {book: b.key, name: n});
    await gfReload("Name gespeichert");
  } catch (e) {
    gfFail("Umbenennen", e);
  }
}
/* 3.76.0: Buchtouren als geplante Touren übernehmen (vorhandenes Planungssystem, #/plan); Entfernen setzt die Planung auf „verworfen“ */
async function gfPlanTours(list, trotzdem) {
  list = (list || []).filter(Boolean);
  if (!list.length) return;
  const nm = x => `„${x.title}“`;
  let r;
  try {
    r = await gfJson("/api/guides/plan", {ids: list.map(x => x.id), trotzdem: !!trotzdem});
  } catch (e) {
    return gfFail("Planen", e);
  }
  const parts = [],
    extra = [];
  if (r.angelegt.length) {
    parts.push(r.angelegt.length === 1 ? `${nm(list.find(x => x.id === r.angelegt[0].id) || list[0])} als Planung übernommen` : `${fmtAnzahl(r.angelegt.length, "Buchtour", "Buchtouren")} geplant`);
    if (r.angelegt.length === 1) extra.push({t: "Planung öffnen", href: "#/plan/" + r.angelegt[0].plan});
    const ids = r.angelegt.map(a => a.id);
    extra.push({t: "Rückgängig machen", fn: async () => {
      try {
        await gfJson("/api/guides/plan/remove", {ids});
        await gfReload("Planung entfernt");
      } catch (e) {
        gfFail("Rückgängig machen", e);
      }
    }});
  }
  if (r.schon.length) {
    parts.push(r.schon.length === 1 ? `${nm(list.find(x => x.id === r.schon[0].id) || list[0])} ist schon geplant` : `${r.schon.length} schon geplant`);
    if (r.schon.length === 1 && !r.angelegt.length) extra.push({t: "Planung öffnen", href: "#/plan/" + r.schon[0].plan});
  }
  if (r.gewandert.length) parts.push(r.gewandert.length === 1 ? "1 Buchtour ist schon gewandert und wurde nicht geplant" : `${r.gewandert.length} Buchtouren sind schon gewandert und wurden nicht geplant`);
  if (r.fehlt.length) parts.push(r.fehlt.length === 1 ? "1 Buchtour nicht gefunden" : `${r.fehlt.length} Buchtouren nicht gefunden`);
  await gfReload(parts.join(" · ") || "Nichts geplant", extra);
}
async function gfPlanRemove(list) {
  list = (list || []).filter(Boolean);
  const x = list[0];
  if (!x || !(await uiConfirm({title: "Planung entfernen?", text: `Die Planung von „${x.title}“ wird auf „verworfen“ gesetzt. Notizen und Links bleiben in der Planung erhalten; die Buchtour bleibt im Buch.`, ok: "Entfernen", danger: true}))) return;
  try {
    await gfJson("/api/guides/plan/remove", {ids: list.map(y => y.id)});
    await gfReload("Planung entfernt", [{t: "Rückgängig machen", fn: () => gfPlanTours(list.filter(Boolean))}]);
  } catch (e) {
    gfFail("Planung entfernen", e);
  }
}
/* Mehrfachauswahl: offene, noch nicht geplante Buchtouren eines Buchs, nichts vorgewählt; „n Buchtouren planen“ nach Bestätigung */
async function gfPlanOpen(b) {
  const cand = b.tours.filter(x => !x.tour && !x.plan);
  if (!cand.length) return gfMsg("Alle offenen Buchtouren dieses Buchs sind schon geplant.");
  const m = uiModal(`<h3>Buchtouren planen</h3><p class="mut gfnlead" translate="no">${esc(gfBuch(b))}</p><p class="mut gfnlead">Offene Buchtouren werden als geplante Touren übernommen (Strecke, Titel, Länge, Aufstieg).</p>
    <div class="row gfnbar"><button type="button" class="btn sm ghost" data-all>Alle</button><button type="button" class="btn sm ghost" data-none>Keine</button><span class="mut" id="gfpcnt" role="status"></span></div>
    <div class="gfnl" id="gfpl"></div>
    <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfpgo" disabled>Planen</button></div>`);
  const sel = new Set(),
    list = m.querySelector("#gfpl"),
    go = m.querySelector("#gfpgo"),
    upd = () => {
      go.disabled = !sel.size;
      go.textContent = sel.size ? (sel.size === 1 ? "1 Buchtour planen" : `${sel.size} Buchtouren planen`) : "Planen";
      m.querySelector("#gfpcnt").textContent = `${sel.size} von ${cand.length} gewählt`;
      list.querySelectorAll("input").forEach(c => (c.checked = sel.has(+c.dataset.i)));
    };
  cand.forEach((x, i) => {
    const row = document.createElement("label");
    row.className = "gfnr";
    row.innerHTML = `<input type="checkbox" data-i="${i}"${sel.has(i) ? " checked" : ""}><span class="gfnt"><span class="gfnb2" translate="no"><b class="gfnneu"></b></span><small></small></span>`;
    row.querySelector("b").textContent = x.neu || x.title;
    row.querySelector("small").textContent = [x.km != null ? fmtKm(x.km) : "", x.up != null ? fmtAuf(x.up) : ""].filter(Boolean).join(" · ");
    row.querySelector("small").hidden = !row.querySelector("small").textContent;
    row.querySelector("input").setAttribute("aria-label", `„${x.title}“ planen`);
    row.querySelector("input").onchange = e => (e.target.checked ? sel.add(i) : sel.delete(i), upd());
    list.append(row);
  });
  m.querySelector("[data-all]").onclick = () => (cand.forEach((_, i) => sel.add(i)), upd());
  m.querySelector("[data-none]").onclick = () => (sel.clear(), upd());
  m.querySelector("[data-x]").onclick = () => m.remove();
  go.onclick = async () => {
    const chosen = [...sel].map(i => cand[i]);
    const ok = await uiConfirm({title: chosen.length === 1 ? "1 Buchtour planen?" : `${chosen.length} Buchtouren planen?`, text: "Die Buchtouren werden als geplante Touren angelegt. Du kannst das danach rückgängig machen.", ok: "Planen"});
    if (!ok) return;
    m.remove();
    await gfPlanTours(chosen);
  };
  upd();
}
async function gfBookDelete(b) {
  const text = `Das Buch mit ${gfBTitel(b.total)} wird gelöscht, samt Titelbild. Deine eigenen Touren bleiben. Zurückholen lässt es sich nur aus einer Sicherung oder mit den GPX-Dateien.`;
  if (!(await uiConfirm({title: `Buch „${gfBuch(b)}“ löschen?`, text, ok: "Löschen", danger: true}))) return;
  try {
    await api("/api/guides/" + encodeURIComponent("book:" + b.key), {method: "DELETE"});
    await gfReload("Buch gelöscht");
  } catch (e) {
    gfFail("Löschen", e);
  }
}
/* „Buch anlegen …“ (b = null) und „GPX-Dateien hinzufügen …“ (b = Buch): Name und Dateien im selben Dialog (die Dateiwahl braucht einen Klick im Dialog, nicht danach) */
async function gfBookAdd(b) {
  let name = null,
    files = null;
  const html = `${b ? `<p class="mut" translate="no">${esc(gfBuch(b))}</p>` : `<label class="uiplbl">Name des Buchs<input class="uipin" id="gfbn" maxlength="80" autocomplete="off" placeholder="z. B. Rother Wanderführer Gran Canaria"></label>`}
    <label class="uiplbl">GPX- oder ZIP-Dateien<input class="uipin" id="gfbf" type="file" accept=".gpx,.zip,application/gpx+xml,text/xml,application/zip" multiple></label>
    <p class="mut fs14">Wähle die GPX-Dateien des Buchs (bei Rother im Download-Bereich zum Buch) oder eine ZIP-Datei mit GPX-Dateien; ein Bild in der ZIP wird das Titelbild, wenn das Buch noch keins hat. Liegt bei jeder GPX-Datei im Ordner eine Beschreibung.txt und ein Bild (Titelbild.jpg), kommen sie zur Buchtour; vorhandene Texte und Bilder werden nie überschrieben. Du kannst mehrere auf einmal wählen. Eine Buchtour mit gleichem Titel und gleicher Länge wird nicht doppelt angelegt.</p>`;
  const ok = await uiConfirm({
    title: b ? "GPX-Dateien hinzufügen" : "Buch anlegen",
    html,
    ok: b ? "Hinzufügen" : "Anlegen",
    onOpen: (box, bOk) => {
      const nn = box.querySelector("#gfbn"),
        ff = box.querySelector("#gfbf"),
        chk = () => ((name = nn ? nn.value : null), (files = ff.files), (bOk.disabled = !files.length || (nn && !nn.value.trim() && ![...files].every(f => /\.zip$/i.test(f.name)))));
      if (nn) nn.oninput = chk;
      ff.onchange = chk;
      chk();
      setTimeout(() => (nn || ff).focus(), 0);
    },
  });
  if (!ok || !files || !files.length) return;
  const fs = [...files],
    book = b ? b.key : name.trim(),
    zips = fs.filter(f => /\.zip$/i.test(f.name)),
    gpxs = fs.filter(f => !/\.zip$/i.test(f.name));
  let added = 0,
    schon = 0,
    cover = 0,
    covbad = 0,
    beschr = 0,
    bilder = 0,
    bilderBad = 0,
    buchtext = false,
    bad = [];
  try {
    for (let i = 0; i < gpxs.length; i += 25) {
      gfMsg(`Lese Datei ${Math.min(i + 25, gpxs.length)} von ${gpxs.length} …`);
      const items = await Promise.all(gpxs.slice(i, i + 25).map(f => f.text().then(gpx => ({name: f.name, gpx}))));
      const r = await gfJson("/api/guides", {book, items});
      added += r.added;
      schon += r.schon || 0;
      bad = bad.concat(r.failed || []);
    }
    for (const f of zips) {
      gfMsg(`Lese ${f.name} …`);
      const fd = new FormData();
      fd.append("file", f, f.name);
      const r = await api("/api/guides/zip?book=" + encodeURIComponent(book), {method: "POST", body: fd});
      added += r.added;
      schon += r.schon || 0;
      bad = bad.concat(r.failed || []);
      if (r.cover === true) cover++;
      else if (r.cover === false) covbad++;
      beschr += r.beschreibungen || 0;
      bilder += r.bilder || 0;
      bilderBad += r.bilderDefekt || 0;
      buchtext = buchtext || !!r.buchtext;
    }
  } catch (e) {
    gfMsg(`${b ? "GPX-Dateien hinzufügen" : "Buch anlegen"} nicht möglich: ${e.message}`, true);
    return;
  }
  const teile = [`${gfBTitel(added)} ${b ? "hinzugefügt" : "angelegt"}`];
  if (schon) teile.push(`${schon} schon vorhanden`);
  if (cover) teile.push("Titelbild übernommen");
  if (covbad) teile.push("Titelbild nicht lesbar");
  if (beschr) teile.push(fmtAnzahl(beschr, "Beschreibung", "Beschreibungen") + " übernommen");
  if (bilder) teile.push(fmtAnzahl(bilder, "Bild", "Bilder") + " übernommen");
  if (bilderBad) teile.push(bilderBad === 1 ? "1 Bild nicht lesbar" : `${bilderBad} Bilder nicht lesbar`);
  if (buchtext) teile.push("Beschreibung des Buchs übernommen");
  if (bad.length) teile.push(`${bad.length} nicht lesbar (${bad.slice(0, 2).map(x => x.split(":")[0]).join(", ")}${bad.length > 2 ? " …" : ""})`);
  await gfReload(added || b || schon ? teile.join(" · ") : `Keine Buchtour gefunden: ${bad.length ? bad[0] : "die Dateien enthalten keine Strecke"}`);
}

/* ---------- Buchtour ---------- */
async function gfTourMenu(b, x) {
  if (!x) return;
  const plan = GF.plan ? (x.plan ? [["pop", "🗺", "Planung öffnen"], ["prm", "🗺", "Planung entfernen …"]] : x.tour ? [["ptz", "🗺", "Trotzdem planen …"]] : [["plan", "🗺", "Als Planung übernehmen"]]) : [];
  const k = await gfMenu(x.title, [...plan, ["meine", "ic:stern", "Bewertung und Notiz bearbeiten …"], ["desc", "ic:text", "Beschreibung und Bilder bearbeiten …"], ["ren", "✎", "Umbenennen …"], ["mv", "ic:folder", "In ein anderes Buch verschieben …"], ["del", "🗑", "Buchtour löschen …", true]]);
  if (k === "plan") return gfPlanTours([x]);
  if (k === "desc") return gfDescEdit(b, x);
  if (k === "meine") return gfMeineEdit(b, x);
  if (k === "pop") return void (location.hash = "#/plan/" + x.plan);
  if (k === "prm") return gfPlanRemove([x]);
  if (k === "ptz") {
    if (!(await uiConfirm({title: "Trotzdem planen?", text: `„${x.title}“ ist schon gewandert. Trotzdem als geplante Tour übernehmen?`, ok: "Trotzdem planen"}))) return;
    return gfPlanTours([x], true);
  }
  if (k === "ren") {
    const n = await uiPrompt({title: "Buchtour umbenennen", label: "Name der Buchtour", value: x.title, ok: "Speichern", min: 1});
    if (n == null || n.trim() === x.title) return;
    try {
      await gfJson("/api/guides/tour/" + x.id, {title: n});
      await gfReload("Name gespeichert");
    } catch (e) {
      gfFail("Umbenennen", e);
    }
  } else if (k === "mv") {
    const others = GF.books.filter(y => y !== b && y.key);
    const last = b.total === 1 ? `<p class="mut fs14">Das ist die einzige Buchtour von „${esc(gfBuch(b))}“. Das Buch ist danach leer und verschwindet samt Titelbild.</p>` : "";
    const t = await gfPickTarget({
      title: "Buchtour verschieben",
      lead: `<p class="mut" translate="no">${esc(x.title)}</p>${last}`,
      label: "In dieses Buch",
      neuText: "Neues Buch …",
      neuLabel: "Name des neuen Buchs",
      max: 80,
      options: others.map(y => [y.key, y.key]),
      first: others.length ? others[0].key : "\u0001",
    });
    if (!t) return;
    try {
      const r = await gfJson("/api/guides/tour/" + x.id, {book: t.name});
      await gfReload(`„${x.title}“ in „${r.book}“ verschoben`);
    } catch (e) {
      gfFail("Verschieben", e);
    }
  } else if (k === "del") {
    const text = "Die Buchtour wird aus dem Buch gelöscht. Deine eigenen Touren bleiben. Zurückholen lässt sie sich nur aus einer Sicherung oder mit der GPX-Datei.";
    if (!(await uiConfirm({title: `Buchtour „${x.title}“ löschen?`, text, ok: "Löschen", danger: true}))) return;
    try {
      await api("/api/guides/" + x.id, {method: "DELETE"});
      await gfReload("Buchtour gelöscht");
    } catch (e) {
      gfFail("Löschen", e);
    }
  }
}

/* ---------- Übertragen: exportieren und importieren ---------- */
async function gfExport() {
  let cover = false,
    bilder = false;
  const zu = (GF.books || []).filter(b => b.locked).map(b => b.key);
  if (zu.length && zu.length === GF.books.length) return gfMsg("Alle Bücher sind gesperrt und werden nicht weitergegeben.");
  const ok = await uiConfirm({
    title: "Wanderführer exportieren",
    html: `<p>Speichert deine Bücher mit allen Buchtouren (Titel, Strecke, Aufstieg, Ordner, Beschreibungen) als Datei – zum Übertragen auf ein anderes Gerät oder zum Aufheben.</p>
      <p class="mut fs14">Keine Spuren deiner Touren, keine Fotos, keine Zugangsdaten. Texte und Bilder aus Wanderführern sind nur für deinen privaten Gebrauch.</p>
      ${zu.length ? `<p class="fs14">Nicht enthalten (gesperrt):</p><p class="mut fs14" translate="no">${zu.map(esc).join(", ")}</p>` : ""}
      <label class="chk"><input type="checkbox" id="gfexc"> Titelbilder mitnehmen (deine eigenen Bilder, größere Datei)</label>
      <label class="chk"><input type="checkbox" id="gfexb"> Bilder der Buchtouren mitnehmen (klein, deutlich größere Datei)</label>`,
    ok: "Exportieren",
    onOpen: box => {
      box.querySelector("#gfexc").onchange = e => (cover = e.target.checked);
      box.querySelector("#gfexb").onchange = e => (bilder = e.target.checked);
    },
  });
  if (!ok) return;
  try {
    const d = await api("/api/guides/export?cover=" + (cover ? 1 : 0) + "&bilder=" + (bilder ? 1 : 0));
    if (!d.buecher || !d.buecher.length) return gfMsg("Noch kein Buch angelegt.");
    const t = new Date(),
      p2 = n => String(n).padStart(2, "0"),
      name = `Meine-Touren-Wanderfuehrer-${t.getFullYear()}-${p2(t.getMonth() + 1)}-${p2(t.getDate())}.json`;
    // 3.75.2: echte Adresse mit Dateinamen vom Server (Content-Disposition) statt blob:-Adresse – so lädt sie auch die Android-App (DownloadManager mit Sitzungs-Cookie)
    saveUrl("/api/guides/export?download=1" + (cover ? "&cover=1" : "") + (bilder ? "&bilder=1" : ""), name);
    gfMsg(`Wanderführer exportiert: ${name}${isApp() ? " · Ordner „Downloads“" : ""}`);
  } catch (e) {
    gfMsg(`Export nicht möglich: ${e.message}`, true);
  }
}
/* Zusammenfassung der Vorschau – dieselben Sätze wie im Tagebuch („1 neues Buch · 3 neue Buchtouren in vorhandenen Büchern · 2 Buchtouren sind schon da“) */
function gfPlanText(p) {
  const t = [],
    erg = p.neueTourenInVorhandenen;
  if (p.neueBuecher) t.push(p.neueBuecher === 1 ? "1 neues Buch" : `${p.neueBuecher} neue Bücher`);
  if (erg) t.push(erg === 1 ? "1 neue Buchtour in einem vorhandenen Buch" : `${erg} neue Buchtouren in vorhandenen Büchern`);
  if (p.schon) t.push(p.schon === 1 ? "1 Buchtour ist schon da" : `${p.schon} Buchtouren sind schon da`);
  if (p.titelbilder) t.push(p.titelbilder === 1 ? "1 Titelbild" : `${p.titelbilder} Titelbilder`);
  if (p.beschreibungen) t.push(p.beschreibungen === 1 ? "1 Beschreibung" : `${p.beschreibungen} Beschreibungen`);
  if (p.bilder) t.push(p.bilder === 1 ? "1 Bild" : `${p.bilder} Bilder`);
  if (p.meine) t.push(p.meine === 1 ? "1 eigene Bewertung oder Notiz" : `${p.meine} eigene Bewertungen oder Notizen`);
  if (p.neueOrdner) t.push(p.neueOrdner === 1 ? "1 neuer Ordner" : `${p.neueOrdner} neue Ordner`);
  if (p.ordnerZugeordnet) t.push(p.ordnerZugeordnet === 1 ? "1 vorhandenes Buch kommt in einen Ordner" : `${p.ordnerZugeordnet} vorhandene Bücher kommen in einen Ordner`);
  return t.length ? t.join(" · ") : "Nichts Neues in der Datei";
}
const gfKm = km => fmtKm(km);
function gfKonflikt(k) {
  return k.art === "cover" ? `Titelbild von „${k.buch}“: deines bleibt.` : `„${k.titel}“ in „${k.buch}“: in der Datei ${gfKm(k.km_datei)}, bei dir ${gfKm(k.km_hier)} – nicht übernommen.`;
}
async function gfImport() {
  let text = null,
    plan = null;
  const html = `<p>Wähle eine Wanderführer-Datei (aus Meine Touren oder aus Mein Tourentagebuch). Vor dem Importieren siehst du, was dazukommt.</p>
    <label class="uiplbl">Datei<input class="uipin" id="gfif" type="file" accept=".json,application/json"></label>
    <div id="gfip" role="status" aria-live="polite"></div>
    <p class="mut fs14">Vorhandenes bleibt, wie es ist: Es kommen nur neue Bücher und neue Buchtouren dazu, dazu Beschreibungen und Bilder, wo noch keine sind. Welche Buchtouren gewandert sind, rechnet Meine Touren danach selbst mit deinen Touren aus.</p>`;
  const ok = await uiConfirm({
    title: "Wanderführer importieren",
    html,
    ok: "Importieren",
    onOpen: (box, bOk) => {
      const ff = box.querySelector("#gfif"),
        out = box.querySelector("#gfip");
      bOk.disabled = true;
      ff.onchange = async () => {
        plan = text = null;
        bOk.disabled = true;
        out.innerHTML = "";
        if (!ff.files.length) return;
        out.textContent = "Datei wird geprüft …";
        try {
          text = await ff.files[0].text();
          plan = await api("/api/guides/import/preview", {method: "POST", headers: {"content-type": "application/json"}, body: text});
        } catch (e) {
          text = plan = null;
          out.innerHTML = `<p class="bad" role="alert"></p>`;
          out.firstChild.textContent = `Import nicht möglich: ${e.message}`;
          return;
        }
        const kon = plan.konflikte;
        out.innerHTML = `<p id="gfisum"><b></b></p>${plan.defekt ? `<p class="mut fs14" id="gfidef"></p>` : ""}${
          kon.length ? `<h3 class="gfh3 sub"></h3><ul class="gfkonf"></ul>` : ""
        }`;
        out.querySelector("#gfisum b").textContent = gfPlanText(plan) + ".";
        if (plan.defekt) out.querySelector("#gfidef").textContent = plan.defekt === 1 ? "1 Eintrag ist nicht lesbar und bleibt draußen." : `${plan.defekt} Einträge sind nicht lesbar und bleiben draußen.`;
        if (kon.length) {
          out.querySelector("h3").textContent = kon.length === 1 ? "1 Unterschied" : `${kon.length} Unterschiede`;
          const ul = out.querySelector("ul");
          kon.slice(0, 30).forEach(k => ul.append(Object.assign(document.createElement("li"), {textContent: gfKonflikt(k)})));
          if (kon.length > 30) ul.append(Object.assign(document.createElement("li"), {className: "mut", textContent: `… und ${kon.length - 30} weitere.`}));
        }
        bOk.disabled = !(plan.neueBuecher || plan.neueTourenInVorhandenen || plan.titelbilder || plan.neueOrdner || plan.ordnerZugeordnet || plan.beschreibungen || plan.bilder || plan.meine);
      };
    },
  });
  if (!ok || !text || !plan) return;
  try {
    const r = await api("/api/guides/import", {method: "POST", headers: {"content-type": "application/json"}, body: text});
    await gfReload(`Importiert: ${gfPlanText(r)}`);
  } catch (e) {
    gfMsg(`Import nicht möglich: ${e.message}`, true);
  }
}

/* ---------- Tournamen an die Buchtouren angleichen ---------- */
const gfDatum = ts => (ts ? fmtDatumKurz(new Date(ts * 1000).toISOString().slice(0, 10)) : "");
async function gfNamesOpen() {
  const m = uiModal(`<h3>Tournamen angleichen</h3><div id="gfnb" class="gfnb"><p class="mut" role="status">Wird geladen …</p></div><div class="uifoot" id="gfnf"><button type="button" class="btn ghost" data-x>Abbrechen</button></div>`);
  const body = m.querySelector("#gfnb"),
    foot = m.querySelector("#gfnf"),
    close = () => m.remove();
  foot.querySelector("[data-x]").onclick = close;
  let d;
  try {
    d = await api("/api/guides/rename-suggestions");
  } catch (e) {
    body.innerHTML = errCard(e);                    // Fehlerkarte mit Titel, Grund und Rückweg
    return;
  }
  if (!d.items.length) {
    body.innerHTML = `<p id="gfnone">Alle Touren, die zu einer Buchtour passen, heißen schon wie die Buchtour.</p><p class="mut fs14">Hier erscheinen deine gewanderten Touren, deren Name vom Titel der Buchtour abweicht.</p>`;
    foot.innerHTML = `<button type="button" class="btn ghost" data-log>Protokoll …</button><button type="button" class="btn" data-x>Schließen</button>`;
    foot.querySelector("[data-x]").onclick = close;
    foot.querySelector("[data-log]").onclick = () => gfLogOpen(m);
    return;
  }
  const sel = new Set(),
    teil = x => (x.abdeckung ?? 100) < 85;           // 3.76.6: unter 85 % der Buchtour abgedeckt = nur teilweise, nicht vorgewählt
  d.items.forEach((x, i) => teil(x) || sel.add(i));
  body.innerHTML = `<p class="mut gfnlead">Alle gewanderten Touren einer Buchtour bekommen deren Titel. Nur teilweise gelaufene Touren bekommen den Titel mit „(gekürzt)“ und sind nicht vorgewählt. Nichts geschieht vor „Umbenennen“.</p>
    <div class="row gfnbar"><button type="button" class="btn sm ghost" data-all>Alle</button><button type="button" class="btn sm ghost" data-none>Keine</button><span class="mut" id="gfncnt" role="status"></span><button type="button" class="btn sm link gfnlog" data-log>Protokoll …</button></div>
    <div class="gfnl" id="gfnl"></div>
    <label class="chk gfnk"><input type="checkbox" id="gfnkom"${d.komoot_moeglich ? "" : " disabled"}> Auch bei Komoot umbenennen</label>
    <p class="mut fs14" id="gfnkh"></p>`;
  const list = body.querySelector("#gfnl");
  d.items.forEach((x, i) => {
    const row = document.createElement("label");
    row.className = "gfnr";
    row.innerHTML = `<input type="checkbox" data-i="${i}"${sel.has(i) ? " checked" : ""}><span class="gfnt"><span class="gfnb2" translate="no"><span class="gfnlbl">Alt</span><s class="gfnalt"></s></span><span class="gfnb2" translate="no"><span class="gfnlbl">Neu</span><b class="gfnneu"></b></span><small translate="no"></small></span>`;
    row.querySelector("s").textContent = x.name;
    row.querySelector("b").textContent = x.neu || x.title;
    row.querySelector("small").textContent = [
      x.book || "(ohne Buch)",
      gfDatum(x.ts),
      x.abdeckung != null ? `deckt ${x.abdeckung} % der Buchtour ab` : "",
      teil(x) ? "nur teilweise – Name mit „(gekürzt)“" : "",
      x.anzahl > 1 ? `${x.anzahl} Touren zu „${x.title}“` : "",
      x.mehrere ? "passt auch zu weiteren Buchtouren" : "",
    ]
      .filter(Boolean)
      .join(" · ");
    if (teil(x)) row.classList.add("gfnteil");
    row.querySelector("input").setAttribute("aria-label", `„${x.name}“ in „${x.neu || x.title}“ umbenennen`);
    row.querySelector("input").onchange = e => {
      e.target.checked ? sel.add(i) : sel.delete(i);
      upd();
    };
    list.append(row);
  });
  const go = document.createElement("button");
  go.type = "button";
  go.className = "btn";
  go.id = "gfngo";
  go.textContent = "Umbenennen";
  foot.innerHTML = `<button type="button" class="btn ghost" data-x>Abbrechen</button>`;
  foot.append(go);
  foot.querySelector("[data-x]").onclick = close;
  body.querySelector("[data-log]").onclick = () => gfLogOpen(m);
  const kom = () => body.querySelector("#gfnkom").checked && d.komoot_moeglich,
    nK = () => [...sel].filter(i => d.items[i].komoot).length;
  function upd() {
    go.disabled = !sel.size;
    body.querySelector("#gfncnt").textContent = `${sel.size} von ${d.items.length} gewählt`;
    list.querySelectorAll("input").forEach(c => (c.checked = sel.has(+c.dataset.i)));
    body.querySelector("#gfnkh").textContent = !d.komoot_moeglich
      ? "Komoot ist nicht verbunden: Verwaltung → Touren holen → Komoot."
      : kom()
        ? nK() === 1
          ? "1 Tour liegt bei Komoot und wird dort umbenannt, du bestätigst das vor dem Umbenennen."
          : `${nK()} Touren liegen bei Komoot und werden dort umbenannt, du bestätigst das vor dem Umbenennen.`
        : "Ändert die Namen nur hier. Bei Komoot bleiben sie, wie sie sind.";
  }
  body.querySelector("[data-all]").onclick = () => (d.items.forEach((_, i) => sel.add(i)), upd());
  body.querySelector("[data-none]").onclick = () => (sel.clear(), upd());
  body.querySelector("#gfnkom").onchange = upd;
  upd();
  go.onclick = async () => {
    const items = [...sel].map(i => ({tour: d.items[i].tour, name: d.items[i].neu || d.items[i].title})),
      k = kom(),
      n = nK();
    if (k && n) {
      const ok = await uiConfirm({
        title: "Bei Komoot umbenennen?",
        text: `${n === 1 ? "1 Tour wird" : n + " Touren werden"} auch bei Komoot umbenannt. Das ändert die Namen in deinem Komoot-Konto. Die alten Namen stehen vorher im Protokoll.`,
        ok: "Bei Komoot umbenennen",
      });
      if (!ok) return;
    }
    go.disabled = true;
    body.querySelector("#gfncnt").textContent = "Wird umbenannt …";
    try {
      const r = await gfJson("/api/guides/rename-tours", Object.assign({items}, k ? {komoot: true, bestaetigt: n} : {}));
      gfNamesResult(m, r, d, k);
    } catch (e) {
      go.disabled = false;
      body.querySelector("#gfncnt").textContent = "";
      gfFail(k ? "Bei Komoot umbenennen" : "Umbenennen", e);
    }
  };
}
function gfNamesResult(m, r, d, k) {
  const body = m.querySelector("#gfnb"),
    foot = m.querySelector("#gfnf"),
    name = {};
  d.items.forEach(x => (name[x.tour] = x.name));
  const lines = [];
  r.ergebnisse.forEach(e => {
    if (!e.ok) lines.push(`„${name[e.tour] || e.tour}“: Umbenennen nicht möglich: ${e.fehler}`);
    else if (e.komoot_fehler) lines.push(`„${e.alt}“: Bei Komoot umbenennen nicht möglich: ${e.komoot_fehler}`);
  });
  body.innerHTML = `<p id="gfnres"><b></b></p>${k ? `<p id="gfnkres"></p>` : ""}${lines.length ? `<h3 class="gfh3 sub">Das hat nicht geklappt</h3><ul class="gfkonf bad" id="gfnerr"></ul>` : ""}`;
  body.querySelector("#gfnres b").textContent = `${r.umbenannt === 1 ? "1 Tour" : r.umbenannt + " Touren"} umbenannt`;
  if (k) body.querySelector("#gfnkres").textContent = `Bei Komoot umbenannt: ${r.bei_komoot}`;
  lines.forEach(t => body.querySelector("#gfnerr").append(Object.assign(document.createElement("li"), {textContent: t})));
  foot.innerHTML = `<button type="button" class="btn ghost" data-undo${r.umbenannt ? "" : " hidden"}>Rückgängig machen</button><button type="button" class="btn" data-x>Schließen</button>`;
  foot.querySelector("[data-x]").onclick = () => (m.remove(), gfReload(r.umbenannt ? "Namen gespeichert" : ""));
  foot.querySelector("[data-undo]").onclick = async () => {
    if (await gfUndo({batch: r.batch}, r.bei_komoot)) (m.remove(), gfReload("Alte Namen wiederhergestellt"));
  };
}
/* Namen aus dem Protokoll wiederherstellen; war ein Name auch bei Komoot geändert, fragt der Dialog (Vorgabe aus) nach dem Rückgängigmachen dort. Gibt true zurück, wenn etwas rückgängig gemacht wurde. */
async function gfUndo(sel, nKom) {
  let kom = false;
  const ok = await uiConfirm({
    title: "Umbenennung rückgängig machen?",
    html: `<p>Die Touren bekommen ihre alten Namen zurück. Eine Tour, die inzwischen anders heißt, bleibt, wie sie ist.</p>${
      nKom ? `<label class="chk"><input type="checkbox" id="gfuk"> Auch bei Komoot rückgängig machen (${nKom === 1 ? "1 Tour" : nKom + " Touren"})</label>` : ""
    }`,
    ok: "Rückgängig machen",
    onOpen: box => {
      const c = box.querySelector("#gfuk");
      if (c) c.onchange = () => (kom = c.checked);
    },
  });
  if (!ok) return false;
  try {
    const r = await gfJson("/api/guides/rename-undo", Object.assign({}, sel, kom ? {komoot: true, bestaetigt: nKom} : {}));
    if (r.fehler) {
      const t = r.ergebnisse.filter(e => !e.ok || e.komoot_fehler).map(e => (e.fehler ? e.fehler : `Bei Komoot rückgängig machen nicht möglich: ${e.komoot_fehler}`));
      await uiAlert({title: "Rückgängig machen nicht überall möglich", text: t.slice(0, 5).join("\n\n")});
    }
    return r.zurueckgesetzt > 0;
  } catch (e) {
    gfFail("Rückgängig machen", e);
    return false;
  }
}
async function gfLogOpen(parent) {
  const m = uiModal(`<h3>Protokoll der Tournamen</h3><div id="gflb" class="gfnb"><p class="mut" role="status">Wird geladen …</p></div><div class="uifoot"><button type="button" class="btn" data-x>Schließen</button></div>`);
  m.querySelector("[data-x]").onclick = () => m.remove();
  const body = m.querySelector("#gflb");
  let d;
  try {
    d = await api("/api/guides/rename-log");
  } catch (e) {
    body.innerHTML = errCard(e);
    return;
  }
  if (!d.items.length) {
    body.innerHTML = '<p id="gflnone">Noch keine Tour umbenannt.</p>';
    return;
  }
  const by = new Map();
  d.items.forEach(x => (by.get(x.batch) || by.set(x.batch, []).get(x.batch)).push(x));
  body.innerHTML = "";
  [...by.entries()].slice(0, 20).forEach(([batch, es]) => {
    const sec = document.createElement("section"),
      open = es.filter(x => !x.undone),
      nK = open.filter(x => x.komoot).length;
    sec.className = "gflb";
    sec.dataset.batch = batch;
    sec.innerHTML = `<div class="gflh"><b></b><button type="button" class="btn sm ghost" data-undo></button></div><ul class="gfkonf gflist"></ul>`;
    sec.querySelector("b").textContent = `${gfDatum(es[0].ts)} · ${es.length === 1 ? "1 Tour" : es.length + " Touren"}`;
    const ub = sec.querySelector("[data-undo]");
    ub.textContent = "Rückgängig machen";
    ub.hidden = !open.length;
    ub.onclick = async () => {
      if (await gfUndo({batch}, nK)) (m.remove(), parent && parent.remove(), gfReload("Alte Namen wiederhergestellt"));
    };
    es.forEach(x => {
      const li = document.createElement("li");
      li.className = "gfnr gfnrl";
      li.setAttribute("translate", "no");
      li.innerHTML = `<span class="gfnt"><span class="gfnb2"><span class="gfnlbl">Alt</span><s class="gfnalt"></s></span><span class="gfnb2"><span class="gfnlbl">Neu</span><b class="gfnneu"></b></span><small></small></span>`;
      li.querySelector("s").textContent = x.old;
      li.querySelector("b").textContent = x.new;
      li.querySelector("small").textContent = [x.komoot ? "bei Komoot" : "", x.undone ? "zurückgesetzt" : ""].filter(Boolean).join(" · ");
      li.querySelector("small").hidden = !li.querySelector("small").textContent;
      sec.querySelector("ul").append(li);
    });
    body.append(sec);
  });
}

/* =====================  3.101.0 Beschreibung und Bilder der Buchtouren  =====================
   Je Buchtour: Beschreibung (Text mit Abschnitten, vom Server geteilt) und Bilder (Liste, das erste ist das Titelbild der Buchtour). Anzeige als einklappbarer Abschnitt unter der Zeile
   der Buchtour (Knopf „Beschreibung“), Bild antippen = vergrößern. Bearbeiten im Dialog „Beschreibung bearbeiten“ (Text, Bilder hinzufügen/entfernen/Reihenfolge;
   Kennzeichen „von dir geändert“; „Aus Import wiederherstellen“ nur auf ausdrücklichen Knopf). Strecke und Aufstieg kommen aus der GPX-Datei und gelten; der Text ist eine Beigabe.
   Nur für den privaten Gebrauch: kein Freigabe-Link, keine Weitergabe außer der ausdrücklichen Austauschdatei. */
const gfBildUrl = b => `/api/guides/bild/${b.id}?v=${encodeURIComponent(b.v || "")}`;
/* Text -> HTML: maskiert, Web-Adressen (http/https) werden Links; Zeilenumbrüche bleiben (CSS white-space: pre-line) */
const gfText = t =>
  esc(t).replace(/https?:\/\/[^\s<>]+/g, m => {
    const tail = (m.match(/(?:[.,;:!?)”“]|&quot;|&#39;)+$/) || [""])[0],
      u = m.slice(0, m.length - tail.length);
    return `<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>${tail}`;
  });
function gfDescHtml(info) {
  const ab = info.abschnitte || [];
  if (!ab.length) return `<p class="mut gfdnone">Noch keine Beschreibung.</p>`;
  return ab
    .map(a =>
      a.quellen
        ? `<section class="gfdq"><h4>${esc(a.titel || "Quellen")}</h4><div class="gfdt">${gfText(a.text)}</div></section>`
        : !a.titel
          ? `<div class="gfdt gfdintro">${gfText(a.text)}</div>`
          : `<details class="gfds"><summary>${esc(a.titel)}</summary><div class="gfdt">${gfText(a.text)}</div></details>`
    )
    .join("");
}
/* Bild vergrößern: Fenster mit dem Bild, bei mehreren Bildern Vorheriges/Nächstes (auch mit den Pfeiltasten) */
function gfBildZeigen(bilder, i, titel) {
  let k = i;
  const m = uiModal(`<h3 translate="no">${esc(titel)}</h3><div class="gfbig"><img alt=""></div><p class="mut fs14 gfbn" role="status"></p>
    <div class="uifoot">${bilder.length > 1 ? '<button type="button" class="btn ghost" data-p>Vorheriges Bild</button><button type="button" class="btn ghost" data-n>Nächstes Bild</button>' : ""}<button type="button" class="btn" data-x>Schließen</button></div>`);
  const img = m.querySelector("img"),
    show = () => {
      k = (k + bilder.length) % bilder.length;
      img.src = gfBildUrl(bilder[k]);
      img.alt = `Bild ${k + 1} von ${bilder.length}: ${titel}`;
      m.querySelector(".gfbn").textContent = bilder.length > 1 ? `Bild ${k + 1} von ${bilder.length}` : "";
    };
  m.querySelector("[data-x]").onclick = () => m.remove();
  const p = m.querySelector("[data-p]"),
    n = m.querySelector("[data-n]");
  if (p) (p.onclick = () => (k--, show())), (n.onclick = () => (k++, show()));
  m.addEventListener("keydown", e => {
    if (bilder.length > 1 && (e.key === "ArrowLeft" || e.key === "ArrowRight")) (k += e.key === "ArrowLeft" ? -1 : 1), show();
  });
  show();
}
/* Beschreibung unter der Zeile einer Buchtour zeigen oder verbergen (lädt beim ersten Öffnen) */
async function gfDescToggle(x, b, root, open) {
  const w = root.querySelector(`.gfdw[data-t="${x.id}"]`),
    btn = root.querySelector(`.gfbs[data-t="${x.id}"]`);
  if (!w || !btn) return;
  const auf = open === undefined ? w.hidden : open;
  w.hidden = !auf;
  btn.setAttribute("aria-expanded", String(auf));
  (GF.dopen = GF.dopen || new Set())[auf ? "add" : "delete"](x.id);
  if (!auf || w.dataset.r) return;
  w.innerHTML = '<p class="mut" role="status">Wird geladen …</p>';
  try {
    const info = await api(`/api/guides/tour/${x.id}/info`);
    w.dataset.r = "1";
    w.innerHTML = `<div class="gfdh">${info.geaendert ? '<small class="gfchg">von dir geändert</small>' : ""}</div>
      ${gfVergleichHtml(info.sollIst)}
      ${info.bilder.length ? `<div class="gfimgs">${info.bilder.map((im, i) => `<button type="button" class="gfth" data-i="${i}" aria-label="Bild ${i + 1} von ${info.bilder.length} vergrößern"><img src="${gfBildUrl(im)}" alt="" loading="lazy" decoding="async"></button>`).join("")}</div>` : ""}
      <div class="gfdbody" translate="no">${gfDescHtml(info)}</div>
      <p class="mut fs13 gfdnote">Strecke und Aufstieg kommen aus der GPX-Datei und gelten; Angaben im Text können abweichen. Text und Bilder stammen aus dem Wanderführer und sind nur für deinen privaten Gebrauch.</p>
      ${GF.ro ? "" : '<div class="row gfdacts"><button type="button" class="btn alt sm gfdedit">Beschreibung bearbeiten …</button></div>'}`;
    w.querySelectorAll(".gfth").forEach(t => (t.onclick = () => gfBildZeigen(info.bilder, +t.dataset.i, x.title)));
    const eb = w.querySelector(".gfdedit");
    if (eb) eb.onclick = () => gfDescEdit(b, x);
  } catch (e) {
    w.innerHTML = errCard(e);
  }
}
const GF_GRIP = '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" style="display:block"><circle cx="9" cy="6" r="1.6"/><circle cx="15" cy="6" r="1.6"/><circle cx="9" cy="12" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="9" cy="18" r="1.6"/><circle cx="15" cy="18" r="1.6"/></svg>';
/* 3.102.0 Bilder per Ziehen sortieren (zusätzlich zu den Pfeilen „nach vorn/hinten“, die für die Tastatur bleiben): am Griff ziehen (Maus, Finger, Stift – Pointer-Ereignisse), die Zeile
   wandert beim Ziehen live in der Liste; beim Loslassen ruft `fertig(ids)` mit der neuen Reihenfolge auf (nur wenn sie sich geändert hat); ein Abbruch des Zeigers stellt die alte Reihenfolge wieder her. */
function gfDrag(row, box, fertig) {
  const grip = row.querySelector(".gfgrip");
  if (!grip) return;
  const ids = () => [...box.querySelectorAll(".gfbr")].map(r => +r.dataset.id);
  grip.addEventListener("pointerdown", e => {
    if (e.button) return;
    e.preventDefault();
    const alt = ids(),
      pid = e.pointerId;
    box.setPointerCapture(pid);                         // Capture am Behälter: die Zeile selbst wird beim Ziehen im DOM verschoben (dabei ginge ein Capture an ihr verloren)
    row.classList.add("gfdrag");
    const bewegt = ev => {
      const rest = [...box.querySelectorAll(".gfbr")].filter(r => r !== row),
        nach = rest.find(r => {
          const b = r.getBoundingClientRect();
          return ev.clientY < b.top + b.height / 2;
        });
      if (nach) {
        if (row.nextElementSibling !== nach) box.insertBefore(row, nach);
      } else if (box.lastElementChild !== row) box.append(row);
    };
    let aus = false;
    const ende = abbruch => {
      if (aus) return;
      aus = true;
      box.removeEventListener("pointermove", bewegt);
      box.removeEventListener("pointerup", hoch);
      box.removeEventListener("pointercancel", abbr);
      box.removeEventListener("lostpointercapture", abbr);
      try { box.releasePointerCapture(pid); } catch (x) {}
      row.classList.remove("gfdrag");
      const neu = ids();
      if (abbruch || neu.join() === alt.join()) {
        if (abbruch) alt.forEach(id => box.append(box.querySelector(`.gfbr[data-id="${id}"]`)));
        return;
      }
      fertig(neu);
    };
    const hoch = () => ende(false),
      abbr = () => ende(true);
    box.addEventListener("pointermove", bewegt);
    box.addEventListener("pointerup", hoch);
    box.addEventListener("pointercancel", abbr);
    box.addEventListener("lostpointercapture", abbr);
  });
}
const GF_UP = '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="display:block"><path d="M6 15l6-6 6 6"/></svg>';
const GF_DOWN = '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="display:block"><path d="M6 9l6 6 6-6"/></svg>';
/* Dialog „Beschreibung bearbeiten“: Text (Speichern) und Bilder (werden sofort gespeichert) */
async function gfDescEdit(b, x) {
  let info;
  try {
    info = await api(`/api/guides/tour/${x.id}/info`);
  } catch (e) {
    return gfFail("Beschreibung öffnen", e);
  }
  let dirty = false,
    msg = "";
  const m = uiModal(`<h3>Beschreibung bearbeiten</h3><p class="mut gfnlead" translate="no">${esc(x.title)}</p>
    <label class="uiplbl">Beschreibung<textarea class="uipin gfta" id="gfdta" rows="10" maxlength="${info.textMax}" translate="no"></textarea></label>
    <div class="row gfdrow"><button type="button" class="btn ghost sm" id="gfdrest" hidden>Aus Import wiederherstellen …</button><small class="mut" id="gfdchg"></small></div>
    <h3 class="gfh3 sub">Bilder</h3>
    <p class="mut fs13">Das erste Bild ist das Titelbild der Buchtour. Änderungen an den Bildern werden sofort gespeichert.</p>
    <div class="gfbl" id="gfdbl"></div>
    <div class="row gfdrow"><button type="button" class="btn alt sm" id="gfdadd">${symHtml("ic:plus", 17)} Bild hinzufügen …</button>${info.tour ? `<button type="button" class="btn alt sm" id="gfdfoto" aria-haspopup="dialog">${symHtml("ic:plus", 17)} Aus Tourfotos wählen …</button>` : ""}<input type="file" id="gfdfile" accept="image/jpeg,image/png,image/webp" hidden></div>
    <p class="bad" id="gfderr" role="alert" hidden></p>
    <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfdsave">Speichern</button></div>`);
  const ta = m.querySelector("#gfdta"),
    err = t => {
      const e = m.querySelector("#gfderr");
      e.textContent = t || "";
      e.hidden = !t;
    },
    flags = () => {
      m.querySelector("#gfdrest").hidden = !info.importiert;
      m.querySelector("#gfdchg").textContent = info.geaendert ? "von dir geändert" : "";
      m.querySelector("#gfdadd").disabled = info.bilder.length >= info.max;
      const fb = m.querySelector("#gfdfoto");
      if (fb) fb.disabled = info.bilder.length >= info.max;
    },
    list = () => {
      const bl = m.querySelector("#gfdbl");
      bl.innerHTML = info.bilder.length ? "" : '<p class="mut fs14">Noch keine Bilder.</p>';
      info.bilder.forEach((im, i) => {
        const r = document.createElement("div");
        r.className = "gfbr";
        r.dataset.id = im.id;
        r.innerHTML = `<span class="gfgrip" title="Zum Sortieren ziehen" aria-hidden="true">${GF_GRIP}</span><img src="${gfBildUrl(im)}" alt="" loading="lazy"><span class="gfbt">Bild ${i + 1}${i ? "" : " (Titelbild)"}</span>
          <button type="button" class="ico" data-a="up" aria-label="Bild ${i + 1} nach vorn" title="Nach vorn"${i ? "" : " disabled"}>${GF_UP}</button>
          <button type="button" class="ico" data-a="down" aria-label="Bild ${i + 1} nach hinten" title="Nach hinten"${i < info.bilder.length - 1 ? "" : " disabled"}>${GF_DOWN}</button>
          <button type="button" class="ico" data-a="del" aria-label="Bild ${i + 1} entfernen" title="Entfernen">${symHtml("🗑", 18)}</button>`;
        r.querySelectorAll("[data-a]").forEach(bt => (bt.onclick = () => bild(bt.dataset.a, i)));
        gfDrag(r, bl, async ids => {                                                // 3.102.0: Ziehen zusätzlich zu den Pfeilen
          err("");
          try {
            info = await gfJson(`/api/guides/tour/${x.id}/bilder/reihenfolge`, {ids});
            dirty = true;
          } catch (e) {
            err(`Bild ändern nicht möglich: ${e.message}`);
          }
          list();
        });
        bl.append(r);
      });
      flags();
    },
    bild = async (a, i) => {
      err("");
      try {
        if (a === "del") {
          if (!(await uiConfirm({title: "Bild entfernen?", text: "Das Bild wird aus der Buchtour gelöscht. Zurückholen lässt es sich nur aus einer Sicherung oder mit der ZIP-Datei.", ok: "Entfernen", danger: true}))) return;
          info = await api(`/api/guides/bild/${info.bilder[i].id}`, {method: "DELETE"});
        } else {
          const ids = info.bilder.map(y => y.id),
            j = a === "up" ? i - 1 : i + 1;
          [ids[i], ids[j]] = [ids[j], ids[i]];
          info = await gfJson(`/api/guides/tour/${x.id}/bilder/reihenfolge`, {ids});
        }
        dirty = true;
        list();
      } catch (e) {
        err(`Bild ändern nicht möglich: ${e.message}`);
      }
    };
  ta.value = info.text;
  list();
  m.onClose = () => dirty && gfReload(msg || "Beschreibung gespeichert");
  m.querySelector("[data-x]").onclick = () => m.remove();
  m.querySelector("#gfdadd").onclick = () => m.querySelector("#gfdfile").click();
  m.querySelector("#gfdfile").onchange = async e => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    err("");
    const add = m.querySelector("#gfdadd");
    add.disabled = true;
    try {
      const fd = new FormData();
      fd.append("file", f, f.name);
      info = await api(`/api/guides/tour/${x.id}/bilder`, {method: "POST", body: fd});
      dirty = true;
    } catch (e2) {
      err(`Bild hinzufügen nicht möglich: ${e2.message}`);
    }
    list();
  };
  const fbt = m.querySelector("#gfdfoto");
  if (fbt)
    fbt.onclick = async () => {
      err("");
      const r = await gfeFotos(x, info);
      if (r) {
        info = r;
        dirty = true;
        list();
      }
    };
  m.querySelector("#gfdrest").onclick = async () => {
    if (!(await uiConfirm({title: "Beschreibung wiederherstellen?", text: "Die Beschreibung aus dem Import ersetzt deinen Text. Deine Änderungen gehen verloren.", ok: "Wiederherstellen", danger: true}))) return;
    try {
      info = await gfJson(`/api/guides/tour/${x.id}/beschreibung/wiederherstellen`);
      ta.value = info.text;
      dirty = true;
      msg = "Beschreibung wiederhergestellt";
      flags();
    } catch (e) {
      err(`Wiederherstellen nicht möglich: ${e.message}`);
    }
  };
  m.querySelector("#gfdsave").onclick = async () => {
    err("");
    try {
      if (ta.value !== info.text) {
        info = await gfJson(`/api/guides/tour/${x.id}/beschreibung`, {text: ta.value});
        dirty = true;
        msg = "Beschreibung gespeichert";
      }
      m.remove();
    } catch (e) {
      err(`Speichern nicht möglich: ${e.message}`);
    }
  };
}
/* Beschreibung des Buchs (z. B. 00-Übersicht.txt aus der ZIP) */
async function gfBookInfoEdit(b) {
  let info;
  try {
    info = await api("/api/guides/bookinfo?book=" + encodeURIComponent(b.key));
  } catch (e) {
    return gfFail("Beschreibung öffnen", e);
  }
  let dirty = false;
  const m = uiModal(`<h3>Beschreibung des Buchs bearbeiten</h3><p class="mut gfnlead" translate="no">${esc(gfBuch(b))}</p>
    <label class="uiplbl">Beschreibung<textarea class="uipin gfta" id="gfbta" rows="10" translate="no"></textarea></label>
    <div class="row gfdrow"><button type="button" class="btn ghost sm" id="gfbrest" hidden>Aus Import wiederherstellen …</button></div>
    <p class="bad" id="gfberr" role="alert" hidden></p>
    <div class="uifoot"><button type="button" class="btn ghost" data-x>Abbrechen</button><button type="button" class="btn" id="gfbsave">Speichern</button></div>`);
  const ta = m.querySelector("#gfbta"),
    err = t => {
      const e = m.querySelector("#gfberr");
      e.textContent = t || "";
      e.hidden = !t;
    };
  ta.value = info.text;
  m.querySelector("#gfbrest").hidden = !info.importiert;
  m.onClose = () => dirty && gfReload("Beschreibung gespeichert");
  m.querySelector("[data-x]").onclick = () => m.remove();
  m.querySelector("#gfbrest").onclick = async () => {
    if (!(await uiConfirm({title: "Beschreibung wiederherstellen?", text: "Die Beschreibung aus dem Import ersetzt deinen Text. Deine Änderungen gehen verloren.", ok: "Wiederherstellen", danger: true}))) return;
    try {
      info = await gfJson("/api/guides/bookinfo/wiederherstellen", {book: b.key});
      ta.value = info.text;
      dirty = true;
      m.querySelector("#gfbrest").hidden = !info.importiert;
    } catch (e) {
      err(`Wiederherstellen nicht möglich: ${e.message}`);
    }
  };
  m.querySelector("#gfbsave").onclick = async () => {
    err("");
    try {
      if (ta.value !== info.text) {
        await gfJson("/api/guides/bookinfo", {book: b.key, text: ta.value});
        dirty = true;
      }
      m.remove();
    } catch (e) {
      err(`Speichern nicht möglich: ${e.message}`);
    }
  };
}

/* ---------- 3.119.0: Nach Region ordnen (Rechnung auf dem Server: wf_region.py, gleiche Regeln wie im Tagebuch 2.63.0) ---------- */
/* Blatt mit Vorschau „Das wird angelegt: …“; links „Abbrechen“, rechts „Ordnen“; erst „Ordnen“ schreibt. Danach Meldung mit „Rückgängig“. Nichts wird gelöscht,
   Bücher, die schon in einem Ordner liegen, werden nie angefasst. Texte aus Daten (Buch- und Ordnernamen) immer mit esc(). */
async function gfRegionBlatt() {
  let p;
  try {
    p = await api("/api/guides/region/plan?lang=" + encodeURIComponent(window.LANG || "de"));
  } catch (e) {
    return gfFail("Ordnen", e);
  }
  const namen = (l, n) => esc(l.slice(0, n).map(b => b.name).join(", ")) + (l.length > n ? " …" : "");
  const zeilen = p.gruppen.map(g => `<li><b translate="no">${esc(g.ordner)}</b> · ${g.neu ? "neu" : "Ordner ist schon da"} · ${fmtAnzahl(g.buecher.length, "Buch", "Bücher")}<br><span class="mut fs14" translate="no">${namen(g.buecher, 6)}</span></li>`).join("");
  const teile = [];
  if (p.gruppen.length) teile.push(`<p>Das wird angelegt:</p><ul class="gfrg">${zeilen}</ul>`);
  else teile.push(`<p id="gfrg-leer">Es gibt nichts zu ordnen.${p.geordnet ? " Alle erkannten Bücher liegen schon in Ordnern." : " Zu keinem Buch ist eine Region erkennbar."}</p>`);
  if (p.unbekannt.length) teile.push(`<p class="mut fs14">Region nicht erkennbar, bleibt ohne Ordner: <span translate="no">${namen(p.unbekannt, 8)}</span></p>`);
  teile.push(`<p class="mut fs14">Die Region kommt aus dem Namen des Buchs oder aus der Lage seiner Buchtouren; es wird nichts aus dem Netz geladen. Bücher in Ordnern werden nie verschoben, kein Buch wird gelöscht. Gleich danach lässt sich alles mit „Rückgängig“ zurücknehmen.</p>`);
  if (!p.gruppen.length) return void (await uiAlert({title: "Nach Region ordnen", html: teile.join(""), ok: "Schließen"}));
  if (!(await uiConfirm({title: "Nach Region ordnen", html: teile.join(""), ok: "Ordnen"}))) return;
  let r;
  try {
    r = await gfJson("/api/guides/region/apply", {lang: window.LANG || "de"});
  } catch (e) {
    return gfFail("Ordnen", e);
  }
  const b = r.nBuecher === 1 ? "1 Buch einsortiert" : `${r.nBuecher} Bücher einsortiert`,
    o = r.nOrdner === 1 ? "1 Ordner gespeichert" : `${r.nOrdner} Ordner gespeichert`;
  await gfReload(r.nOrdner ? `${o} · ${b}` : b, [{t: "Rückgängig", fn: async () => {
    try {
      await gfJson("/api/guides/region/undo", {});
      await gfReload("Ordnung zurückgenommen");
    } catch (e) {
      gfFail("Rückgängig", e);
    }
  }}]);
}
async function gfRegionZurueck() {
  if (!(await uiConfirm({title: "Ordnung nach Region zurücknehmen?", text: "Die Bücher, die zuletzt einsortiert wurden, kommen zurück nach „Ohne Ordner“, soweit du sie nicht inzwischen selbst verschoben hast. Dabei angelegte leere Ordner verschwinden. Bücher werden nie gelöscht.", ok: "Zurücknehmen"}))) return;
  try {
    const r = await gfJson("/api/guides/region/undo", {});
    await gfReload(r.n === 1 ? "1 Buch zurückgelegt" : `${r.n} Bücher zurückgelegt`);
  } catch (e) {
    gfFail("Zurücknehmen", e);
  }
}
