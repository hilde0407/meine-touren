/* Verwaltung: einheitliche Gliederung – jeder Bereich ist eine gleich gestaltete Karte (Titel, Erklärung, Inhalt) */
const _admV = VIEWS.admin;
VIEWS.admin = async (...a) => {
  await _admV(...a);
  if ($("#save") && !$("#castbox") && !(typeof isViewer === "function" && isViewer())) {
    // 3.82.1: Heimnetz-Adresse für den Fernseher (Diashow → Auf Fernseher streamen): Einstellung „cast_basis“ und Prüfung
    $("#save").closest(".row").insertAdjacentHTML("beforebegin", `<div class="panel" id="castbox"><h2>Fernseher (Diashow)</h2>
      <p class="mut fs13">Adresse, unter der dein Fernseher den Server erreicht, z. B. http://192.168.178.230:8000. Leer = automatisch</p>
      <p class="mut fs13">Die Adresse gilt auch für das Streamen im Browser. Im Browser nur Chrome oder Edge (mit HTTPS-Adresse), im selben WLAN wie der Fernseher.</p>
      <div class="field"><label for="castb-in">Heimnetz-Adresse für den Fernseher</label><input id="castb-in" type="url" inputmode="url" autocomplete="off" placeholder="http://192.168.178.230:8000"></div>
      <div class="row g8"><button class="btn" id="castb-save" type="button">Speichern</button><button class="btn alt" id="castb-test" type="button">Adresse für den Fernseher prüfen</button></div>
      <p class="mut fs13" id="castb-msg" role="status" aria-live="polite"></p></div>`);
    const cfg = await api("/api/settings").catch(() => ({})), inp = $("#castb-in"), msg = $("#castb-msg");
    inp.value = cfg.cast_basis || "";
    $("#castb-save").onclick = async () => {
      try {
        await api("/api/settings", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({cast_basis: inp.value.trim()})});
        msg.textContent = "Adresse gespeichert";
      } catch (e) { msg.textContent = "Speichern nicht möglich: " + e.message; }
    };
    $("#castb-test").onclick = async () => {
      msg.textContent = "Prüfe …";
      try {
        if (inp.value.trim() !== (cfg.cast_basis || "")) { await $("#castb-save").onclick(); cfg.cast_basis = inp.value.trim(); }
        const r = await api("/api/cast/pruefen");
        if (!r.basis) { msg.textContent = r.quelle === "ungueltig" ? "Die eingetragene Adresse ist ungültig (erwartet: http://Adresse:Port) und im Heimnetz konnte keine ermittelt werden." : "Es konnte keine Heimnetz-Adresse des Servers ermittelt werden. Trage sie oben ein."; return; }
        const woher = r.quelle === "einstellung" ? "eingetragen" : "automatisch ermittelt";
        msg.textContent = r.erreichbar ? `Adresse für den Fernseher: ${r.basis} (${woher}). Der Server antwortet dort (${r.ms} ms). Ob der Fernseher sie erreicht, zeigt erst das Streamen.`
          : r.hinweis === "nur-lokal" ? `Adresse für den Fernseher: ${r.basis} (${woher}). Der Server antwortet dort nicht: Er lauscht nur auf diesem Rechner (127.0.0.1). Trage die Adresse ein, unter der er im Heimnetz erreichbar ist.`
          : `Adresse für den Fernseher: ${r.basis} (${woher}). Der Server antwortet dort nicht. Stimmen Adresse und Port?`;
      } catch (e) { msg.textContent = "Die Prüfung ist gerade nicht möglich (" + e.message + ")"; }
    };
  }
  if (!$("#atabs") || $("#atabs").dataset.v) return;
  $("#atabs").dataset.v = "1";
  // Reihenfolge im Reiter „Handy & App“
  const hb = document.querySelector('.atab[data-t="handy"] .gbody');
  if (hb) {
    ["appbox", "livebox", "rescue", "handy"].forEach(id => $("#" + id) && hb.appendChild($("#" + id)));
  }
  // Protokoll: eingeklappt (selten gebraucht)
  const lg = $("#log");
  if (lg && !lg.closest("details")) {
    const card = lg.closest(".panel"),
      h = card && card.querySelector(":scope > h2");
    if (card && h) {
      const d = document.createElement("details");
      d.innerHTML = "<summary>Protokoll anzeigen</summary>";
      d.appendChild(lg);
      card.appendChild(d);
    }
  }
  // jede Karte bekommt die gleiche Klasse
  document.querySelectorAll(".atab .gbody > *").forEach(c => c.classList.add("acard"));
};
