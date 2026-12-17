/* 3.40.0 Verwaltung → Sicherung & Zugang: „Sicherung zurückspielen“ (nur Administratoren).
   Schritt 1 (im Bereich, einklappbar): Quelle wählen – Sicherung des Servers aus der Liste oder ZIP hochladen.
   Schritt 2 (Dialog): Ergebnis der Vorprüfung, was ersetzt wird und was nicht, Häkchen, dann erst der Knopf „Jetzt zurückspielen“.
   Der Server spielt nur zurück, was er unmittelbar vorher geprüft hat (Token aus der Vorprüfung). Kein window.confirm.
   Texte stehen deutsch im Markup und werden von der Übersetzungsschicht (00-i18n.js, Zeilen in 00-i18n-neu.js) ersetzt; Zahlen und Namen stehen in eigenen Elementen. */
const rsAlter = h => (h == null ? "" : h < 1 ? "(weniger als eine Stunde alt)" : h < 48 ? `(vor ${Math.round(h)} Stunden)` : `(vor ${Math.round(h / 24)} Tagen)`);
const RS_ZEILEN = [["touren", "Touren"], ["fotos", "Fotos"], ["notizen", "Notizen"], ["ziele", "Ziele"], ["fuehrer", "Wanderführer"], ["strecken", "Strecken (GPX-Dateien)"], ["reisen", "Reisen"], ["plaene", "Geplante Touren"], ["layouts", "Ansichten"]];
const rsZahl = v => (v == null ? "–" : String(v));

function rsTabelle(kopfA, a, kopfB, b) {
  return `<table class="rstab"><thead><tr><td></td><th scope="col">${kopfA}</th><th scope="col">${kopfB}</th></tr></thead><tbody>${RS_ZEILEN.map(
    ([k, t]) => `<tr><th scope="row">${t}</th><td>${rsZahl(a[k])}</td><td>${rsZahl(b[k])}</td></tr>`
  ).join("")}${rsNeueste(a, b)}</tbody></table>`;
}

/* Zeile „Neueste Tour“: Datum der jüngsten Tour in der Sicherung bzw. heute (Tabelle Sicherung | Heute) */
function rsNeueste(a, b) {
  const t = x => (x && x.neueste && x.neueste.ts ? fmtDatumKurz(x.neueste.ts) : "–");
  if (!(a && a.neueste) && !(b && b.neueste)) return "";
  return `<tr><th scope="row">Neueste Tour</th><td>${t(a)}</td><td>${t(b)}</td></tr>`;
}

/* Warnung, wenn die Sicherung weniger/älter ist als der heutige Stand (Zahlen aus der Vorprüfung; keine Technik) */
function rsWarnung(w, z) {
  if (!w || !w.warnen) return "";
  const zeilen = [];
  if (w.leer) zeilen.push(`<li>Die Sicherung enthält keine Touren, heute sind es ${z.jetzt.touren}.</li>`);
  else if (w.neuer === 1) zeilen.push(`<li>Aktuell ist 1 Tour neuer als diese Sicherung und geht verloren.</li>`);
  else if (w.neuer > 1) zeilen.push(`<li>Aktuell sind ${w.neuer} Touren neuer als diese Sicherung und gehen verloren.</li>`);
  RS_ZEILEN.forEach(([k, t]) => { const x = (w.weniger || {})[k]; if (x && !(k === "touren" && (w.leer || w.neuer > 0))) zeilen.push(`<li><span>${t}</span>: <span>${x[0]} statt ${x[1]}</span></li>`); });
  return `<div class="rswarn" role="alert"><p><b><span aria-hidden="true">⚠</span> <span>Achtung: Diese Sicherung ist nicht auf dem neuesten Stand.</span></b></p><ul class="rsul">${zeilen.join("")}</ul></div>`;
}

/* Dialog über uiModal (00-dialog.js, 3.46.0; vorher eine Kopie von uiConfirm): Hintergrund inert, Tab bleibt im Dialog, Esc schließt (außer während des Zurückspielens: host.noClose), Fokus danach zurück zum Auslöser. */
function rsDialog(v, trigger, onDone, undo) {
  let busy = false, fertig = false;
  const z = v.zahlen, b = v.benutzer || {};
  const wem = b.ohne_angabe
    ? `<p class="rshin"><span aria-hidden="true">ℹ</span> <span>Die Sicherung nennt keinen Benutzer. Sie wird in dein Konto zurückgespielt.</span></p>`
    : b.name
      ? `<div class="rsk"><span>Gehört zu</span><b>${esc(b.name)}</b></div>`
      : "";
  const host = uiModal(`<h2 id="rsdt">${undo ? "Wiederherstellung rückgängig machen" : "Sicherung zurückspielen"}</h2>
  <div class="uitext" id="rsdd">
   <div id="rsv">
    <p class="rsgut"><span aria-hidden="true">✓</span> <span>Geprüft: Die Sicherung ist lesbar und vollständig.</span></p>
    <div class="rsk"><span>Sicherung vom</span><b>${v.erstellt_ts ? fmtDatumKurz(v.erstellt_ts, {zeit: true}) : "–"}</b><span class="mut">${rsAlter(v.alter_h)}</span></div>
    <div class="rsk"><span>Datei</span><code class="rsfn">${esc(v.name)}</code><span class="mut">${fmtGroesse(v.groesse)}</span></div>
    ${wem}
    ${undo ? `<p class="rshin"><span aria-hidden="true">ℹ</span> <span>Das stellt den Stand wieder her, der vor dem Zurückspielen galt.</span></p>` : ""}
    ${rsWarnung(v.warnung, z)}
    ${v.sicherheitskopie && !undo ? `<p class="rshin"><span aria-hidden="true">ℹ</span> <span>Das ist eine Sicherheitskopie, die vor einem früheren Zurückspielen angelegt wurde.</span></p>` : ""}
    ${rsTabelle("In der Sicherung", z.sicherung, "Heute", z.jetzt)}
    <h3>Das wird ersetzt</h3>
    <p>Touren, Notizen, Ziele, geplante Touren, Ansichten und Einstellungen. Alles, was seit dieser Sicherung dazugekommen ist oder geändert wurde, geht verloren.</p>
    <h3>Das bleibt, wie es ist</h3>
    <ul class="rsul"><li>Fotodateien – sie sind nicht in der Sicherung.</li><li>Zwischenspeicher (geladene Strecken, Vorschaubilder).</li><li>Der Schlüssel für gespeicherte Zugangsdaten (secret.key).</li><li>Benutzer, Passwörter und Anmeldungen.</li><li>Vorhandene Strecken-Dateien: Fehlende werden ergänzt, keine wird überschrieben.</li></ul>
    ${v.zugangsdaten === "bleiben" ? `<p class="rshin"><span aria-hidden="true">ℹ</span> <span>Die Sicherung enthält keine Zugangsdaten. Die heute gespeicherten bleiben erhalten.</span></p>` : ""}
    <p class="rshin"><span aria-hidden="true">ℹ</span> <span>Vorher wird der heutige Stand automatisch gesichert. Damit kannst du diesen Schritt hier wieder rückgängig machen.</span></p>
    <label class="rschk"><input type="checkbox" id="rsok"><span>Ich habe verstanden, dass der heutige Stand ersetzt wird</span></label>
   </div>
   <div id="rsr" role="status" aria-live="polite"></div>
  </div>
  <div class="uifoot"><button type="button" class="btn ghost" id="rsno">Abbrechen</button><button type="button" class="btn alt uidanger" id="rsyes" data-danger disabled>${undo ? "Jetzt rückgängig machen" : "Jetzt zurückspielen"}</button></div>`);
  const box = host.querySelector(".uibox");
  box.classList.add("danger", "rsbox");
  box.setAttribute("aria-describedby", "rsdd");
  const q = s => box.querySelector(s);
  const ok = q("#rsok"), yes = q("#rsyes"), no = q("#rsno"), res = q("#rsr");
  host.noClose = () => busy;
  host.onClose = () => {                                       // nach dem Schließen (Esc, Klick daneben, „Abbrechen“)
    if (fertig) { location.reload(); return; }
    onDone();                                                  // gibt den Auslöser wieder frei (er war während der Prüfung gesperrt) – der Fokus geht danach an den Auslöser zurück
    if (trigger && trigger.isConnected && typeof trigger.focus === "function") { try { trigger.focus(); } catch (e) {} }
  };
  ok.onchange = () => (yes.disabled = !ok.checked);
  no.onclick = () => { if (!busy) host.remove(); };
  yes.onclick = async () => {
    if (!ok.checked || busy) return;
    busy = true;
    yes.disabled = no.disabled = ok.disabled = true;
    box.setAttribute("aria-busy", "true");
    res.innerHTML = `<p class="rslauf"><span>Wird zurückgespielt … Bitte die Seite nicht schließen.</span></p>`;
    let r = null, err = "";
    try {
      r = await api("/api/restore/run", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({id: v.id, token: v.token, bestaetigt: true})});
    } catch (e) {
      err = String(e.message || e);
    }
    busy = false;
    box.removeAttribute("aria-busy");
    q("#rsv").hidden = true;
    yes.hidden = true;
    no.disabled = false;
    if (r) {
      fertig = true;
      box.classList.remove("danger");
      res.innerHTML = `<p class="rsgut" id="rsdone"><span aria-hidden="true">✓</span> <span>${undo ? "Fertig: Der vorherige Stand ist wieder da." : "Fertig: Die Sicherung wurde zurückgespielt."}</span></p>
       ${rsTabelle("Vorher", r.vorher, "Jetzt", r.nachher)}
       ${r.strecken_neu ? `<div class="rsk"><span>Ergänzte Strecken-Dateien</span><b>${r.strecken_neu}</b></div>` : ""}
       <p><span>Der vorherige Stand liegt als Sicherheitskopie in der Liste:</span> <code class="rsfn">${esc(r.sicherheitskopie)}</code></p>
       ${(r.hinweise || []).map(h => `<p class="bad"><span aria-hidden="true">⚠</span> <span>${esc(h)}</span></p>`).join("")}
       <p class="mut">Mit „Seite neu laden“ siehst du überall den neuen Stand.</p>`;
      no.textContent = "Seite neu laden";
      no.className = "btn";
    } else {
      res.innerHTML = `<p class="bad" id="rsfail" role="alert"><span aria-hidden="true">✗</span> <span>${esc(err)}</span></p>`;
      no.textContent = "Schließen";
    }
    no.focus();
  };
  no.focus();
}

async function rsInit() {
  const slot = $("#rsbox");
  if (!slot || slot.dataset.init) return;
  slot.dataset.init = "1";
  slot.innerHTML = `<details class="rsd" id="rsd"><summary>Sicherung zurückspielen</summary>
   <div class="rsb">
    <div id="rsun"></div>
    <p class="mut">Setzt deine Touren, Notizen, geplante Touren und Einstellungen auf den Stand einer Sicherung zurück. Die Sicherung wird zuerst geprüft, und der heutige Stand wird vorher automatisch gesichert.</p>
    <fieldset class="rsl"><legend>Sicherung auf diesem Server</legend><div id="rsls" class="rsls"><span class="mut">Lade …</span></div></fieldset>
    <div class="rsup"><label for="rsf">Oder eine Sicherungsdatei (ZIP) hochladen</label><input type="file" id="rsf" accept=".zip,application/zip"><small class="mut" id="rsmax"></small></div>
    <div class="row g8"><button class="btn alt" id="rsgo" type="button" disabled>Vorschau und Zurückspielen …</button><span id="rsmsg" class="mut" role="status" aria-live="polite"></span></div>
    <p class="bad" id="rserr" role="alert" hidden></p>
    <p class="mut fs13">Ein Umzugspaket lässt sich hier nicht zurückspielen – dafür bleibt das Skript auf dem Server.</p>
   </div></details>`;
  const ls = $("#rsls"), file = $("#rsf"), go = $("#rsgo"), msg = $("#rsmsg"), err = $("#rserr");
  let maxMb = 2048;
  const fail = t => { err.innerHTML = `<span aria-hidden="true">✗</span> <span>${esc(t)}</span>`; err.hidden = false; };
  const sel = () => ls.querySelector("input[name=rsq]:checked");
  const upd = () => (go.disabled = !(sel() || (file.files && file.files.length)));
  const load = async () => {
    let d;
    try {
      d = await api("/api/restore/list");
    } catch (e) {
      if (ls.isConnected) ls.innerHTML = `<span class="bad">${esc(e.message || e)}</span>`;
      return;
    }
    if (!ls.isConnected) return;
    const gewaehlt = sel() ? sel().value : null;             // Auswahl über das Neuladen der Liste hinweg behalten
    maxMb = d.max_mb || maxMb;
    const un = d.rueckgaengig;
    $("#rsun").innerHTML = un ? `<div class="rsund"><p><span>Zuletzt wurde der Stand gesichert, bevor zurückgespielt wurde:</span> <b>${fmtDatumKurz(un.ts, {zeit: true})}</b></p><button type="button" class="btn alt" id="rsundo" data-id="${esc(un.id)}">Wiederherstellung rückgängig machen</button><small class="mut">Rückgängig möglich bis ${fmtDatumKurz(un.bis_ts)}</small></div>` : "";
    const ub = $("#rsundo");
    if (ub) ub.onclick = async () => {
      err.hidden = true; ub.disabled = true;
      try {
        const v = await api("/api/restore/check", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({id: ub.dataset.id})});
        rsDialog(v, ub, () => { load(); }, true);
      } catch (e) {
        fail(String(e.message || e)); ub.disabled = false;
      }
    };
    $("#rsmax").innerHTML = `<span>Höchstens</span> <span>${maxMb} MB</span>`;
    ls.innerHTML = d.sicherungen.length
      ? d.sicherungen.map((x, i) => `<label class="rsi"><input type="radio" name="rsq" value="${esc(x.id)}" aria-describedby="rsi${i}"><span class="rsn">${fmtDatumKurz(x.ts, {zeit: true})}</span><span class="mut rsg">${fmtGroesse(x.groesse)}</span><span class="rsx" id="rsi${i}">${x.sicherheitskopie ? `<span class="rstag">Sicherheitskopie vor dem Zurückspielen</span>` : ""}<code class="mut rsfn">${esc(x.name)}</code></span></label>`).join("")
      : `<span class="mut">Auf diesem Server liegt noch keine Sicherung.</span>`;
    ls.querySelectorAll("input[name=rsq]").forEach(r => {
      if (r.value === gewaehlt) r.checked = true;
      r.onchange = () => { file.value = ""; err.hidden = true; upd(); };
    });
    upd();
  };
  file.onchange = () => {
    const s = sel();
    if (s && file.files.length) s.checked = false;
    err.hidden = true;
    upd();
  };
  go.onclick = async () => {
    err.hidden = true;
    go.disabled = true;
    let id = sel() ? sel().value : null, hochgeladen = false;
    try {
      if (!id) {
        const f = file.files[0];
        if (f.size > maxMb * 1e6) throw new Error(`Die Datei ist zu groß (höchstens ${maxMb} MB). Größere Sicherungen bitte in den Sicherungsordner des Servers legen.`);
        msg.textContent = "Wird hochgeladen …";
        id = (await api("/api/restore/upload?name=" + encodeURIComponent(f.name), {method: "POST", headers: {"content-type": "application/zip"}, body: f})).id;
        hochgeladen = true;
      }
      msg.textContent = "Prüfe …";
      const v = await api("/api/restore/check", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({id})});
      msg.textContent = "";
      rsDialog(v, go, () => {
        if (hochgeladen) { api("/api/restore/upload", {method: "DELETE"}).catch(() => {}); file.value = ""; }
        upd();
        load();
      });
    } catch (e) {
      msg.textContent = "";
      fail(String(e.message || e));
      if (hochgeladen) { api("/api/restore/upload", {method: "DELETE"}).catch(() => {}); file.value = ""; }
      upd();
    }
  };
  $("#rsd").addEventListener("toggle", e => { if (e.target.open) load(); });
  load();
}
