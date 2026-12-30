/* =====================  Daten & Pflege: Detailansichten der Prüfungen und Werkzeuge  =====================
   3.96.0: Die frühere Seite „Prüfen & Aufräumen“ (#/check) gibt es nicht mehr. Ihre Einzelaktionen stehen jetzt in der Detailansicht der jeweiligen Zeile
   unter Verwaltung → Daten & Pflege (68-datenpflege.js ruft die Funktionen hier über „Ansehen“ bzw. „Öffnen“ auf): doppelte Touren je Paar entscheiden,
   unplausible Touren (Sportart ändern, Track korrigieren, nicht mehr anzeigen, löschen), Namen vergeben, Höhe korrigieren; dazu die Werkzeuge
   „Ausgeblendete Touren“ und „Läufe von der Uhr“ (Kamerauhr: 16-uhrcheck.js, Umbenennen nach Regeln: 10-auswertung.js).
   Alle Daten kommen aus /api/datenpflege… (eine Quelle, eine Zahl je Prüfung); die alte Adresse #/check leitet der Router (01-grundlagen.js) auf den Reiter um.
   Jede Funktion bekommt den Bereich `l`, die Antwort `r` der Liste und `ctx` = {box, neu(), zahlen()}: neu() lädt Touren und Seite neu (offene Zeilen bleiben offen),
   zahlen() frischt nur die Zahlen auf (die Zeile bleibt stehen, z. B. nach „Speichern“ eines Namens). */
const pflPost = (url, body) => api(url, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body || {})});
const pflLink = t => `<a href="#/tour/${encodeURIComponent(t.id)}">${esc(t.name || t.id)}</a>`;
const pflMeta = (...a) => `<span class="mut fs13">${a.filter(Boolean).join(" · ")}</span>`;
const pflMehr = r => (r.mehr ? `<p class="mut fs13">${fmtZahl(r.mehr, 0)} weitere nicht angezeigt</p>` : "");

/* Tour löschen: ein Dialog für alle Stellen der Seite (Rückfrage, bei Komoot-Touren die Wahl „auch bei Komoot“ mit zweiter Rückfrage) */
function pflLoeschen(t, done) {
  const m = uiModal(`<h3>Tour löschen?</h3><p>„${esc(t.name)}“ (${fmtKm(+t.km)}) wird nach „Zuletzt gelöscht“ verschoben – mit Strecke, Notizen und Schlagwörtern. Dort bleibt sie 30 Tage und lässt sich wiederherstellen, danach ist sie endgültig weg. Zugeordnete Fotos bleiben erhalten.</p>
    ${t.on_komoot ? `<label class="chk"><input type="checkbox" id="dk"> <b>auch bei Komoot endgültig löschen</b> <span class="mut">(lässt sich nicht rückgängig machen)</span></label>` : ""}
    ${!t.local && t.on_komoot ? `<p class="mut fs13">Ohne Häkchen bleibt die Tour bei Komoot und wird beim nächsten Abgleich nicht wieder übernommen.</p>` : ""}
    <div id="dm" class="mut"></div><div class="uifoot"><button class="btn ghost" id="dx">Abbrechen</button><button class="btn alt uidanger" data-danger id="dok">Löschen</button></div>`);
  m.querySelector("#dx").onclick = () => m.remove();
  m.querySelector("#dok").onclick = async e => {
    const k = !!m.querySelector("#dk")?.checked;
    if (k && !(await uiConfirm({text: `„${t.name}“ wirklich auch bei Komoot endgültig löschen?`, danger: true, ok: "Löschen"}))) return;
    e.target.disabled = true;
    m.querySelector("#dm").textContent = "Wird gelöscht …";
    try {
      const r = await pflPost(`/api/tours/${encodeURIComponent(t.id)}/delete`, {komoot: k});
      m.remove();
      if (r.komoot) uiAlert("Gelöscht – " + r.komoot + ".");
      await done();
      if (r.papierkorb) tourGeloescht([t.id]);
    } catch (x) {
      m.querySelector("#dm").innerHTML = `<span class="bad">${esc(x.message)}</span>`;
      e.target.disabled = false;
    }
  };
}

/* ---- Mögliche doppelte Touren: je Paar beide Touren; „Behalten …“ führt die andere Tour hinein (3.123.0), „Löschen …“ legt eine Tour einfach ab ---- */
const PFL_ZF_NOTIZ = {uebernommen: "Notiz wird übernommen", angehaengt: "Notiz wird unter deine Notiz angehängt"};
function pflZfListe(v) {
  const z = [];
  if (PFL_ZF_NOTIZ[v.notiz]) z.push(PFL_ZF_NOTIZ[v.notiz]);
  if (v.fotos) z.push(fmtAnzahl(v.fotos, "Foto", "Fotos") + " (fest zugeordnet)");
  if (v.videos) z.push(v.videos === 1 ? "1 Video" : `${fmtZahl(v.videos, 0)} Videos`);
  if (v.wegpunkte) z.push(v.wegpunkte === 1 ? "1 Wegpunkt" : `${fmtZahl(v.wegpunkte, 0)} Wegpunkte`);
  if (v.tags) z.push(v.tags === 1 ? "1 Schlagwort" : `${fmtZahl(v.tags, 0)} Schlagwörter`);
  if (v.bewertung) z.push("Bewertung");
  if (v.sicherheit) z.push("Sicherheitsangaben");
  if (v.ausruestung) z.push("Ausrüstung");
  if (v.planungen) z.push("Planung und Buchtour-Verknüpfung");
  if (v.freigaben) z.push("Freigabe-Link");
  if (v.reisen) z.push("Zuordnung zu Reisen");
  return z;
}

/* Blatt „Dieselbe Tour zusammenführen“: zeigt vorher in Zahlen, was auf die bleibende Tour übernommen wird; Hauptaktion „Zusammenführen“ */
async function pflZusammen(keep, von, done) {
  const m = uiModal(`<h3>Dieselbe Tour zusammenführen</h3><p>„${esc(keep.name || keep.id)}“ bleibt. „${esc(von.name || von.id)}“ wird mit ihr zusammengeführt und danach nach „Zuletzt gelöscht“ verschoben.</p>
    <div id="zfv" class="mut" role="status" aria-live="polite">Wird geprüft …</div>
    <div id="dm" class="fs13" role="status" aria-live="polite"></div>
    <div class="uifoot"><button class="btn ghost" id="dx" type="button">Abbrechen</button><button class="btn" id="dok" type="button" disabled>Zusammenführen</button></div>`);
  const ok = m.querySelector("#dok");
  m.querySelector("#dx").onclick = () => m.remove();
  try {
    const v = await api(`/api/tours/${encodeURIComponent(keep.id)}/zusammenfuehren?von=${encodeURIComponent(von.id)}`);
    const z = pflZfListe(v);
    m.querySelector("#zfv").className = "";
    m.querySelector("#zfv").innerHTML = `${z.length ? `<p class="m0"><b>Das wird übernommen:</b></p><ul class="pflzf">${z.map(x => `<li>${x}</li>`).join("")}</ul>` : `<p class="mut">Es gibt nichts zu übernehmen.</p>`}
      <p class="mut fs13">Nichts Vorhandenes wird überschrieben. Name, Sportart, Gerät und Messwerte der anderen Tour werden nicht übernommen.</p>
      <p class="mut fs13">Unter „Zuletzt gelöscht“ lässt sich die andere Tour 30 Tage lang wiederherstellen; was übernommen wurde, bleibt dann auch bei der bleibenden Tour.</p>
      ${v.tagebuch ? `<p class="mut fs13">Die andere Tour hängt am Tourentagebuch (Handy). Dort ist sie danach nicht mehr bekannt – behalte dann lieber diese Tour.</p>` : ""}`;
    ok.disabled = false;
  } catch (x) {
    m.querySelector("#zfv").innerHTML = `<span class="bad">${esc(x.message)}</span>`;
    return;
  }
  ok.onclick = async () => {
    ok.disabled = true;
    m.querySelector("#dm").textContent = "Wird zusammengeführt …";
    try {
      const r = await pflPost(`/api/tours/${encodeURIComponent(keep.id)}/zusammenfuehren`, {von: von.id});
      m.remove();
      await done();
      tourZusammengefuehrt(r.id);
    } catch (x) {
      m.querySelector("#dm").innerHTML = `<span class="bad">${esc(x.message)}</span>`;
      ok.textContent = "Noch einmal versuchen";
      ok.disabled = false;
    }
  };
}

function pflDuplikate(l, r, ctx) {
  const tour = t => `<div class="pflt" data-id="${esc(t.id)}"><span class="pfln">${pflLink(t)}${pflMeta(t.ts ? fmtDatumKurz(t.ts) : "", fmtKm(t.km), `<span>${t.local ? "lokale Tour" : "Komoot-Tour"}</span>`)}</span><span class="row g8 pflbtn"><button class="btn alt sm" type="button" data-pfl-keep>Behalten …</button><button class="btn alt sm" type="button" data-pfl-del data-danger>Löschen …</button></span></div>`;
  l.innerHTML = `<p class="mut fs13">Je Paar: gleiche Zeit, Startort und Strecke. Öffne beide Touren zum Vergleich. Mit „Behalten …“ bleibt diese Tour und übernimmt Notizen, Fotos und mehr von der anderen; mit „Löschen …“ legst du eine Tour einfach ab. Sind es doch zwei verschiedene Touren, lässt du beide stehen.</p>
    <ul class="dpful pflpaare">${r.paare.map(p => `<li class="pfli pflpaar">${tour(p.a)}${tour(p.b)}</li>`).join("")}</ul>${pflMehr(r)}`;
  const by = {};
  r.paare.forEach(p => ((by[p.a.id] = p.a), (by[p.b.id] = p.b)));
  l.querySelectorAll("[data-pfl-del]").forEach(b => (b.onclick = () => pflLoeschen(by[b.closest("[data-id]").dataset.id], ctx.neu)));
  l.querySelectorAll("[data-pfl-keep]").forEach(b => (b.onclick = () => {
    const row = b.closest("[data-id]"), other = [...row.parentNode.querySelectorAll("[data-id]")].find(x => x !== row);
    pflZusammen(by[row.dataset.id], by[other.dataset.id], ctx.neu);
  }));
}

/* ---- Unplausible Touren: Sportart ändern, Fahrt abschneiden, Track korrigieren, nicht mehr anzeigen, löschen ----
   3.126.0: Auch Touren, an deren Track eine Fahrt hängt (Auto, Bus; besonders am Ende, wenn die Aufzeichnung nicht beendet wurde). Je Tour eine Zeile zur Fahrt; „Fahrt abschneiden“ nur,
   wenn sie eindeutig am Ende oder Anfang liegt (Original bleibt); in der Mitte entscheidet der Dialog „Track korrigieren“ (Lücke). */
function pflFahrtZeile(f) {
  const km = fmtKm(f.m / 1000), uhr = fmtUhrzeit(f.ts, {uhr: false}), v = fmtTempo(f.avg, {d: 0});
  const w = f.wert != null ? fmtTempo(f.wert) : "";
  const t = f.art === "ende" ? (w ? `Fahrt am Ende: ${km}, ab ${uhr}, ${v} (Wertung ${w})` : `Fahrt am Ende: ${km}, ab ${uhr}, ${v}`)
    : f.art === "anfang" ? (w ? `Fahrt am Anfang: ${km}, ab ${uhr}, ${v} (Wertung ${w})` : `Fahrt am Anfang: ${km}, ab ${uhr}, ${v}`)
      : w ? `Fahrt in der Mitte: ${km}, ab ${uhr}, ${v} (Wertung ${w})` : `Fahrt in der Mitte: ${km}, ab ${uhr}, ${v}`;
  return `<div class="fs13 bad pflfahrt"><span>${esc(t)}</span>${f.weitere ? ` <span class="mut"> · ${fmtAnzahl(f.weitere, "weitere Fahrt", "weitere Fahrten")}</span>` : ""}${f.kuerzen ? "" : ` <span class="mut"> · Das entscheidest du im Dialog „Track korrigieren“.</span>`}</div>`;
}
function pflUnplausibel(l, r, ctx) {
  const SP = Object.keys(SPORT);                  // alle Sportarten des Katalogs (01-grundlagen.js)
  const by = {};
  r.touren.forEach(t => (by[t.id] = t));
  l.innerHTML = `<p class="mut fs13">Fehlaufzeichnungen (fast keine Strecke), Touren, deren Tempo nicht zur Sportart passt, und Touren mit einer Fahrt am Track (Auto, Bus – oft nach der Wanderung vergessen, die Aufzeichnung zu beenden). Sie zählen in Bestwerten und Statistiken mit. Du kannst die Sportart ändern (bleibt auch nach dem Komoot-Abgleich) oder die Tour mit „Nicht mehr anzeigen“ aus dieser Liste nehmen (sie bleibt sichtbar, ihre Fotos bleiben zugeordnet; zurück unter „Werkzeuge“).</p>
    <ul class="dpful pflu">${r.touren
      .map(
        t => `<li class="pfli" data-id="${esc(t.id)}"><div class="pflkopf">${pflLink(t)}${pflMeta(t.ts ? fmtDatumKurz(t.ts) : "", esc(sName(t.sport)), fmtKm(t.km))}</div>
        ${t.why ? `<div class="bad fs13 pflwhy">${esc(t.why)}</div>` : ""}${t.fahrt ? pflFahrtZeile(t.fahrt) : ""}
        ${t.diag ? (t.diag.length ? `<div class="fs13 pfldiag"><b>Mögliche Ursache:</b> ${t.diag.map(esc).join(" · ")} <span class="mut">– „Track korrigieren“ hilft dabei.</span></div>` : `<div class="mut fs13 pfldiag">Der Track selbst ist unauffällig – wahrscheinlich ist nur die Sportart falsch.</div>`) : ""}
        <div class="row g8 pflakt"><select class="isp" aria-label="Sportart">${SP.map(x => `<option value="${x}" ${x === (t.suggest || t.sport) ? "selected" : ""}>${esc(sName(x))}</option>`).join("")}</select><button class="btn alt sm" type="button" data-isp>Sportart ändern</button>${t.on_komoot ? `<label class="chk m0 pflko"><input type="checkbox" class="iko" checked> auch bei Komoot</label>` : ""}</div>
        <div class="row g8 pflakt">${t.fahrt && t.fahrt.kuerzen ? `<button class="btn sm" type="button" data-ifahrt title="Schneidet die Fahrt am Ende oder Anfang ab – das Original bleibt erhalten">Fahrt abschneiden</button>` : ""}<button class="btn ${t.diag && t.diag.length && !(t.fahrt && t.fahrt.kuerzen) ? "" : "alt "}sm" type="button" data-itf title="Ausreißer im Track entfernen, Seilbahn-/Autofahrten herausrechnen">🧹 Track korrigieren</button><button class="btn alt sm" type="button" data-istill title="Die Tour bleibt sichtbar, ihre Fotos bleiben zugeordnet. Sie wird in der Datenpflege nicht mehr gemeldet.">Nicht mehr anzeigen</button><button class="btn alt sm" type="button" data-idel data-danger>Löschen …</button></div></li>`
      )
      .join("")}</ul>${pflMehr(r)}`;
  const row = b => b.closest("[data-id]");
  l.querySelectorAll("[data-idel]").forEach(b => (b.onclick = () => pflLoeschen(by[row(b).dataset.id], ctx.neu)));
  l.querySelectorAll("[data-isp]").forEach(
    b =>
      (b.onclick = async () => {
        const li = row(b);
        b.disabled = true;
        try {
          const x = await pflPost(`/api/tours/${encodeURIComponent(li.dataset.id)}/sport`, {sport: li.querySelector(".isp").value, komoot: !!li.querySelector(".iko")?.checked});
          if (x.komoot && !/geändert$/.test(x.komoot)) uiAlert(x.komoot);
          await ctx.neu();
          const m = document.querySelector("#dpfwmsg") || document.querySelector("#dpfmsg");
          if (m && x.name) m.innerHTML = `<span>Name angepasst:</span> <b data-notr>${esc(x.name.neu)}</b>`;
        } catch (e) {
          uiAlert(e.message);
          b.disabled = false;
        }
      })
  );
  l.querySelectorAll("[data-ifahrt]").forEach(
    b =>
      (b.onclick = async () => {
        b.disabled = true;
        try {
          await pflPost(`/api/datenpflege/fahrt/${encodeURIComponent(row(b).dataset.id)}/abschneiden`);
          await ctx.neu();
          const m = document.querySelector("#dpfmsg");
          if (m) m.innerHTML = `<b class="ok">Fahrt abgeschnitten</b> <span class="mut">– Original bleibt erhalten; unter „Letzte Läufe“ lässt es sich rückgängig machen.</span>`;
        } catch (e) {
          uiAlert(e.message);
          b.disabled = false;
        }
      })
  );
  l.querySelectorAll("[data-itf]").forEach(b => (b.onclick = () => trackFixDialog(row(b).dataset.id, ctx.neu)));
  l.querySelectorAll("[data-istill]").forEach(
    b =>
      (b.onclick = async () => {
        b.disabled = true;
        try {
          await pflPost(`/api/datenpflege/still/${encodeURIComponent(row(b).dataset.id)}`);      // 3.127.0: Tour und Fotos bleiben unberührt
          await ctx.neu();
        } catch (e) {
          uiAlert(e.message);
          b.disabled = false;
        }
      })
  );
}

/* ---- Auffällige Höhe (3.105.1: ehrlich getrennt) ----
   Drei Gruppen: (1) behebbar = die Vorschläge („Korrigieren“ je Tour, „Alle n korrigieren“ als Auftrag der Datenpflege mit Fortschritt, Protokoll, rückgängig),
   (2) nicht automatisch behebbar = je Tour der GRUND und was möglich ist („Noch einmal versuchen“, wenn es am Netz oder an einem Fehler lag; „Als geprüft markieren“),
   (3) als geprüft markiert = zählt nirgends mit, „Zurücknehmen“ stellt die Meldung wieder her. Die Markierung ändert nichts an der Tour. */
const PFL_GRUND = {
  ohne_strecke: ["Keine gespeicherte Strecke", "Ohne Strecke lässt sich die Höhe nicht berechnen. Hole die Strecke unter Verwaltung → Touren holen → Komoot → „Fehlende Strecken holen“; danach steht die Tour wieder bei den Vorschlägen."],
  wenig_punkte: ["Strecke hat zu wenige Punkte", "Mit weniger als 5 Punkten lässt sich keine Höhe berechnen. Die Tour bleibt, wie sie ist; stimmt der Aufstieg, markiere sie als geprüft."],
  kein_dem: ["Geländekacheln fehlen oder kein Internet", "Die Höhendaten des Geländemodells konnten nicht geladen werden. Prüfe die Internetverbindung des Servers und versuche es noch einmal."],
  steil_echt: ["Aufstieg trotz Geländemodell hoch – wahrscheinlich echt (z. B. Seilbahn)", "Auch das Geländemodell zeigt hier einen sehr hohen Aufstieg, eine Korrektur würde daran nichts verbessern. Stimmt der Aufstieg, markiere die Tour als geprüft."],
  ohne_strecke_lokal: ["Keine gespeicherte Strecke", "Strecke und Original-GPX fehlen, die Höhe lässt sich nicht berechnen. Die GPX-Datei neu importieren: Verwaltung → Touren holen → Dateien importieren; danach steht die Tour wieder bei den Vorschlägen."],
  fehler: ["Berechnung nicht möglich", "Die Höhe ließ sich aus dem Geländemodell nicht berechnen. Du kannst es noch einmal versuchen oder die Tour als geprüft markieren."],
};

function pflHoehe(l, r, ctx) {
  const gruppe = z => r.touren.filter(t => t.stand === z);
  const beh = gruppe("behebbar"), nicht = gruppe("nicht"), gep = gruppe("geprueft");
  const kopf = t => `<div class="pflkopf">${pflLink(t)}${pflMeta(t.ts ? fmtDatumKurz(t.ts) : "", t.up_m != null ? fmtHm(t.up_m, {pfeil: "↑"}) : "", fmtKm(t.km))}</div>`;
  const grund = t => {
    const g = PFL_GRUND[t.grund === "ohne_strecke" && t.local ? "ohne_strecke_lokal" : t.grund] || PFL_GRUND.fehler;
    return `<div class="bad fs13 pflwhy"><b>${g[0]}</b></div><div class="mut fs13 pfldiag">${g[1]}</div>${t.grund === "steil_echt" && t.detail ? `<div class="mut fs13 pfldiag"><span>Laut Geländemodell:</span> ${fmtHm(+t.detail, {pfeil: "↑"})}</div>` : ""}`;
  };
  const markieren = `<button class="btn alt sm" type="button" data-pfl-ok>Als geprüft markieren</button>`;
  const li = (t, innen) => `<li class="pfli" data-id="${esc(t.id)}">${kopf(t)}${innen}<div class="fs13 pflmsg" role="status" aria-live="polite"></div></li>`;
  l.innerHTML = `${beh.length ? `<p class="mut fs13">Diese Touren behebt „Alles Sinnvolle beheben“ (Höhe aus dem Geländemodell, das Original bleibt).</p>
    <div class="row g8"><button class="btn sm" type="button" data-pfl-fixall>Alle ${fmtZahl(beh.length, 0)} korrigieren</button></div>
    <ul class="dpful pflu">${beh.map(t => li(t, `<div class="row g8 pflakt"><button class="btn alt sm" type="button" data-fix>Korrigieren</button>${markieren}</div>`)).join("")}</ul>` : ""}
    ${nicht.length ? `<p class="fs13 pflgr"><b>${fmtZahl(nicht.length, 0)} nicht automatisch behebbar</b></p>
    <p class="mut fs13">Hier hilft „Beheben“ nicht. Je Tour steht, warum. Eine Tour, deren Aufstieg stimmt, nimmst du mit „Als geprüft markieren“ aus der Zählung; die Tour selbst bleibt unverändert.</p>
    <ul class="dpful pflu">${nicht.map(t => li(t, `${grund(t)}<div class="row g8 pflakt">${t.versuch ? `<button class="btn alt sm" type="button" data-fix>Noch einmal versuchen</button>` : ""}${markieren}</div>`)).join("")}</ul>` : ""}
    ${gep.length ? `<p class="fs13 pflgr"><b>${fmtZahl(gep.length, 0)} als geprüft markiert</b></p>
    <p class="mut fs13">Diese Touren werden hier nicht mehr gezählt. Ändert sich ihr Aufstieg, melden sie sich von selbst wieder.</p>
    <ul class="dpful pflu">${gep.map(t => li(t, `<div class="row g8 pflakt"><button class="btn alt sm" type="button" data-pfl-undo>Zurücknehmen</button></div>`)).join("")}</ul>` : ""}${pflMehr(r)}`;
  const fa = l.querySelector("[data-pfl-fixall]");
  if (fa) fa.onclick = () => dpfStart(ctx.box, "/api/datenpflege/beheben", {kategorien: ["hoehe"]});
  const tour = b => r.touren.find(x => x.id === b.closest("li").dataset.id);
  const msg = (b, h) => (b.closest("li").querySelector(".pflmsg").innerHTML = h);
  l.querySelectorAll("[data-fix]").forEach(
    b =>
      (b.onclick = async () => {
        const t = tour(b), li = b.closest("li");
        l.querySelectorAll("button").forEach(x => (x.disabled = true));
        msg(b, `<span class="mut">Wird berechnet …</span>`);
        try {
          const x = await pflPost(`/api/datenpflege/hoehe/${encodeURIComponent(t.id)}/versuchen`);
          if (x.ok) {
            li.innerHTML = `<span class="pfln">${pflLink(t)}<span class="ok fs13">korrigiert: ${fmtHm(x.up_m)} Aufstieg (vorher ${fmtHm(x.orig_up)})</span></span>`;
            loadTours();
            ctx.zahlen();
            l.querySelectorAll("button").forEach(y => (y.disabled = false));
            return;
          }
          li.querySelectorAll(".pflwhy,.pfldiag").forEach(e => e.remove());
          li.querySelector(".pflkopf").insertAdjacentHTML("afterend", grund({...t, grund: x.grund, detail: x.detail}));
          msg(b, `<span class="bad">Wieder nicht möglich.</span>`);
          ctx.zahlen();
        } catch (e) {
          msg(b, `<span class="bad">Nicht möglich: ${esc(e.message || e)}</span>`);
        }
        l.querySelectorAll("button").forEach(y => (y.disabled = false));
      })
  );
  l.querySelectorAll("[data-pfl-ok],[data-pfl-undo]").forEach(
    b =>
      (b.onclick = async () => {
        const t = tour(b);
        l.querySelectorAll("button").forEach(x => (x.disabled = true));
        try {
          await api(`/api/datenpflege/hoehe/${encodeURIComponent(t.id)}/geprueft`, {method: b.hasAttribute("data-pfl-ok") ? "POST" : "DELETE"});
          await ctx.neu();
        } catch (e) {
          l.querySelectorAll("button").forEach(x => (x.disabled = false));
          msg(b, `<span class="bad">Speichern nicht möglich: ${esc(e.message || e)}</span>`);
        }
      })
  );
}

/* ---- Noch mit Standardname: Namen vergeben, mit Vorschlägen aus Karte, Routen und Wanderführern ---- */
function pflNamen(l, r, ctx) {
  const DEFAULT_RX = /\d{2}\.\d{2}\.\d{4}/;
  const sp = r.sport || [], spLok = sp.filter(t => !t.grund);
  /* 3.105.4: Name passt nicht zur Sportart – „Alt → Neu“; lokale Touren per Knopf oder gesammelt über „Alles Sinnvolle beheben“, Komoot-Touren nie automatisch */
  const spHtml = sp.length ? `<div class="pflsp"><p class="fs13 pflgr">${spLok.length ? `<b>${fmtZahl(spLok.length, 0)} ${spLok.length === 1 ? "Name passt" : "Namen passen"} nicht zur Sportart</b>` : `<b class="mut">${fmtZahl(sp.length, 0)} bei Komoot (werden nie automatisch umbenannt)</b>`}</p>
    <p class="mut fs13">Der Name trägt noch das Wort einer anderen Sportart, z. B. „Wanderung 19.05.2024 08:57“ bei Gleitschirm. „Anpassen“ tauscht nur das Wort; Datum und Uhrzeit bleiben, eigene Namen werden nie geändert.</p>
    ${spLok.length > 1 ? `<div class="row g8"><button class="btn sm" type="button" id="spall">Alle ${fmtZahl(spLok.length, 0)} anpassen</button></div>` : ""}
    <ul class="dpful pflu pflspl">${sp
      .map(
        t => `<li class="pfli sp" data-id="${esc(t.id)}"><div class="pflkopf">${pflLink(t)}${pflMeta(t.ts ? fmtDatumKurz(t.ts) : "", esc(sName(t.sport)), fmtKm(t.km))}</div>
        <div class="pflsab fs13"><span data-notr>${esc(t.name)}</span> → <b data-notr>${esc(t.neu)}</b></div>
        ${t.grund ? `<div class="mut fs13">Komoot-Tour: wird nie automatisch umbenannt. Zum Umbenennen die Tour öffnen.</div>` : `<div class="row g8 pflakt"><button class="btn alt sm" type="button" data-spfix>Anpassen</button></div>`}
        <div class="fs13 pflmsg" role="status" aria-live="polite"></div></li>`
      )
      .join("")}</ul></div>` : "";
  l.innerHTML = `${spHtml}<p class="mut fs13">Mit „Vorschläge laden“ werden Namen aus Karte, Routen und Wanderführern vorbelegt; gespeichert wird erst mit „Speichern“.</p>
    <div class="row g8"><button class="btn sm" type="button" id="sugall">Vorschläge für die nächsten 10 laden</button><label class="chk m0"><input type="checkbox" id="rkomall"> auch bei Komoot umbenennen</label><span id="sugm" class="mut fs13" role="status"></span></div>
    <ul class="dpful pflnamen" id="nml">${r.touren
      .map(
        t => `<li class="pfli nm" data-id="${esc(t.id)}"><div class="mut fs13">${[t.ts ? fmtDatumKurz(t.ts) : "", esc(sName(t.sport)), fmtKm(t.km)].filter(Boolean).join(" · ")} · <a href="#/tour/${encodeURIComponent(t.id)}">öffnen</a></div>
        <div class="row g8 pflakt"><input class="nin" value="${esc(t.name)}" aria-label="Name der Tour"><button class="btn alt sm" type="button" data-sug title="Vorschläge laden" aria-label="Vorschläge laden">💡</button><button class="btn sm" type="button" data-save>Speichern</button></div><div class="chips sugs"></div></li>`
      )
      .join("")}</ul>${pflMehr(r)}`;
  const spAll = l.querySelector("#spall");
  if (spAll) spAll.onclick = () => dpfStart(ctx.box, "/api/datenpflege/beheben", {kategorien: ["namen_sport"]});
  l.querySelectorAll("[data-spfix]").forEach(
    b =>
      (b.onclick = async () => {
        const li = b.closest(".sp"), id = li.dataset.id, msg = li.querySelector(".pflmsg");
        b.disabled = true;
        try {
          const x = await pflPost(`/api/datenpflege/namen/${encodeURIComponent(id)}/anpassen`);
          if (BY[id]) BY[id].name = x.neu;
          const inp = l.querySelector(`.nm[data-id="${CSS.escape(id)}"] .nin`);
          if (inp) inp.value = x.neu;
          li.querySelector(".pflsab").innerHTML = `<span class="ok">Name angepasst:</span> <b data-notr>${esc(x.neu)}</b>`;
          li.querySelector(".pflakt").innerHTML = `<button class="btn alt sm" type="button" data-spundo>Rückgängig machen</button>`;
          li.querySelector("[data-spundo]").onclick = async u => {
            u.currentTarget.disabled = true;
            try {
              await pflPost("/api/datenpflege/rueckgaengig", {batch: x.batch});
              if (BY[id]) BY[id].name = x.alt;
              await ctx.neu();
            } catch (e) {
              u.currentTarget.disabled = false;
              msg.innerHTML = `<span class="bad">Rückgängig machen nicht möglich: ${esc(e.message || e)}</span>`;
            }
          };
          ctx.zahlen();
        } catch (e) {
          b.disabled = false;
          msg.innerHTML = `<span class="bad">Anpassen nicht möglich: ${esc(e.message || e)}</span>`;
        }
      })
  );
  const kom = () => l.querySelector("#rkomall").checked;
  const sug = async row => {
    const box = row.querySelector(".sugs"),
      inp = row.querySelector(".nin");
    box.innerHTML = '<span class="mut">Suche …</span>';
    try {
      const s = (await api(`/api/tours/${encodeURIComponent(row.dataset.id)}/name-suggestions?part=all`)).suggestions;
      box.innerHTML = "";
      if (!s.length) {
        box.innerHTML = '<span class="mut">Keine Vorschläge.</span>';
        return;
      }
      if (DEFAULT_RX.test(inp.value)) inp.value = s[0];
      s.forEach(x => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn alt sm";
        b.textContent = x;
        b.dataset.notr = "";                      // Namen werden nie übersetzt
        b.onclick = () => {
          inp.value = x;
        };
        box.appendChild(b);
      });
    } catch (e) {
      box.innerHTML = `<span class="mut">Keine Vorschläge (${esc(e.message)})</span>`;
    }
  };
  l.querySelectorAll("[data-sug]").forEach(b => (b.onclick = () => sug(b.closest(".nm"))));
  l.querySelectorAll("[data-save]").forEach(
    b =>
      (b.onclick = async () => {
        const row = b.closest(".nm"),
          id = row.dataset.id,
          nn = row.querySelector(".nin").value.trim();
        if (!nn) return;
        b.disabled = true;
        try {
          const x = await pflPost(`/api/tours/${encodeURIComponent(id)}/rename`, {name: nn, komoot: kom()});
          row.innerHTML = `<span class="ok" data-notr>✓ ${esc(nn)}</span>${kom() && !x.komoot && x.warning ? ` <span class="bad">(bei Komoot nicht geklappt: ${esc(x.warning)})</span>` : ""}`;
          if (BY[id]) BY[id].name = nn;
          ctx.zahlen();
        } catch (e) {
          b.disabled = false;
          uiAlert("Umbenennen nicht möglich: " + e.message);
        }
      })
  );
  l.querySelector("#sugall").onclick = async e => {
    e.target.disabled = true;
    const rows = [...l.querySelectorAll(".nm")].filter(x => x.querySelector(".sugs") && !x.querySelector(".sugs").children.length).slice(0, 10);
    let n = 0;
    const q = rows.slice(),
      msg = l.querySelector("#sugm"),
      done = () => {
        msg.textContent = `Lade ${n}/${rows.length} …`;
      };
    done();
    await Promise.all(
      [0, 1, 2].map(async () => {
        while (q.length) {
          await sug(q.shift());
          n++;
          done();
        }
      })
    ); // 3 Touren gleichzeitig: Wartezeiten der Dienste überlappen
    msg.textContent = rows.length ? "Fertig – bitte prüfen und speichern." : "Alle schon geladen.";
    e.target.disabled = false;
  };
}

/* ---- Werkzeug „Ausgeblendete Touren“: wieder einblenden (auch gleich mit Track-Korrektur) ---- */
async function pflAusgeblendet(l, ctx) {
  const r = await api("/api/datenpflege/ausgeblendet");
  l.innerHTML = r.touren.length
    ? `<ul class="dpful">${r.touren.map(t => `<li data-id="${esc(t.id)}"><span class="pfln"><b data-notr>${esc(t.name)}</b>${pflMeta(t.ts ? fmtDatumKurz(t.ts) : "", t.sport ? esc(sName(t.sport)) : "", fmtKm(t.km))}</span><span class="row g8"><button class="btn alt sm" type="button" data-ishow>Wieder einblenden</button><button class="btn alt sm" type="button" data-ishowfix title="Tour einblenden und gleich den GPS-Track korrigieren">Einblenden &amp; Track korrigieren</button></span></li>`).join("")}</ul>`
    : `<p class="ok fs13">✓ Keine Tour ist ausgeblendet.</p>`;
  const show = async b => {
    const id = b.closest("[data-id]").dataset.id;
    b.disabled = true;
    try {
      await pflPost(`/api/tours/${encodeURIComponent(id)}/hide`, {hide: false});
      return id;
    } catch (e) {
      uiAlert(e.message);
      b.disabled = false;
    }
  };
  l.querySelectorAll("[data-ishow]").forEach(b => (b.onclick = async () => (await show(b)) && ctx.neu()));
  l.querySelectorAll("[data-ishowfix]").forEach(
    b =>
      (b.onclick = async () => {
        const id = await show(b);
        if (!id) return;
        await ctx.neu();
        trackFixDialog(id, ctx.neu);
      })
  );
}

/* ---- Werkzeug „Nicht mehr angezeigt“ (3.127.0): Touren, die in der Datenpflege nicht mehr gemeldet werden; „Wieder anzeigen“ nimmt die Markierung zurück (Tour und Fotos waren nie berührt) ---- */
async function pflStill(l, ctx) {
  const r = await api("/api/datenpflege/still");
  l.innerHTML = r.touren.length
    ? `<ul class="dpful">${r.touren.map(t => `<li data-id="${esc(t.id)}"><span class="pfln"><b data-notr>${esc(t.name)}</b>${pflMeta(t.ts ? fmtDatumKurz(t.ts) : "", t.sport ? esc(sName(t.sport)) : "", fmtKm(t.km))}</span><span class="row g8"><button class="btn alt sm" type="button" data-istillaus>Wieder anzeigen</button></span></li>`).join("")}</ul>`
    : `<p class="ok fs13">✓ Keine Tour ist auf „Nicht mehr anzeigen“ gestellt.</p>`;
  l.querySelectorAll("[data-istillaus]").forEach(
    b =>
      (b.onclick = async () => {
        b.disabled = true;
        try {
          await api(`/api/datenpflege/still/${encodeURIComponent(b.closest("[data-id]").dataset.id)}`, {method: "DELETE"});
          await ctx.neu();
        } catch (e) {
          uiAlert(e.message);
          b.disabled = false;
        }
      })
  );
}

/* ---- Werkzeug „Läufe von der Uhr“ (3.50.0): Läufe der Zepp-Uhr, die noch „Wandern“ heißen. Sicher zuordenbare Touren hat der Umzug selbst umgestellt (app/sport_umzug.py);
   diese hier stammen von Komoot oder passen nur über Startzeit und Länge zu einem Lauf der Uhr – sie werden nicht geraten, sondern zur Wahl gestellt.
   Die Zeile erscheint nur, wenn es solche Touren gibt. ---- */
async function pflLaeufe(l, ctx) {
  const k = ((await api("/api/sport-umzug")) || {}).kandidaten || [];
  if (!k.length) {
    l.innerHTML = `<p class="ok fs13">✓ Keine Läufe mehr umzustellen.</p>`;
    return;
  }
  l.innerHTML = `<p class="mut fs13">Laufen ist eine eigene Sportart. Diese Touren sind laut Zepp-Uhr ein Lauf, heißen hier aber noch „Wandern“. Sie stammen von Komoot oder passen nur über Startzeit und Länge zu einem Lauf der Uhr und wurden deshalb nicht von selbst umgestellt.</p>
    <div class="row g8"><button class="btn sm" type="button" id="zlall">Alle ${k.length} auf Laufen umstellen</button><span id="zlm" class="mut fs13" role="status"></span></div>
    <ul class="dpful" id="zlauf">${k
      .map(
        t =>
          `<li data-id="${esc(t.id)}"><span class="pfln">${pflLink(t)}${pflMeta(fmtDatumKurz(t.start_ts), fmtKm(t.km), t.kmh ? fmtTempo(t.kmh) : "", `<span>${t.wie === "zeit" ? "passt über die Startzeit" : "Komoot-Tour"}</span>`)}</span><button class="btn alt sm" type="button" data-zl>Auf Laufen umstellen</button></li>`
      )
      .join("")}</ul>`;
  const go = async (ids, b) => {
    b.disabled = true;
    try {
      const x = await pflPost("/api/sport-umzug/laufen", {ids});
      await ctx.neu();
      const m = document.querySelector("#zlm") || document.querySelector("#dpfwmsg");
      if (m) m.innerHTML = `<span>${x.n === 1 ? "1 Tour umgestellt." : `${fmtAnzahl(x.n, "Tour", "Touren")} umgestellt.`}</span>` + (x.namen ? ` <span>${x.namen === 1 ? "1 Name angepasst." : `${fmtZahl(x.namen, 0)} Namen angepasst.`}</span>` : "");
    } catch (e) {
      uiAlert(e.message);
      b.disabled = false;
    }
  };
  l.querySelectorAll("[data-zl]").forEach(b => (b.onclick = () => go([b.closest("[data-id]").dataset.id], b)));
  l.querySelector("#zlall").onclick = async e => {
    const b = e.currentTarget;
    if (!(await uiConfirm({text: `Alle ${fmtAnzahl(k.length, "Tour", "Touren")} auf „Laufen“ umstellen? Die Sportart gilt dann als von dir gewählt und bleibt auch nach dem Komoot-Abgleich.`, ok: "Umstellen"}))) return;
    go(k.map(t => t.id), b);
  };
}
