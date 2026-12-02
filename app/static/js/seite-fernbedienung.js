/* Skript der Seite fernbedienung.html (3.92.0, eigene Datei wegen der Content-Security-Policy). Der Code steht im Fragment des Links (/f/<Code> leitet auf /fernbedienung.html#<Code> um; auch ?c=<Code> geht).
   Befehle: POST /api/public/fernbedienung/befehl (feste Liste, app/fernbedienung.py); Zustand: GET /api/public/fernbedienung/zustand alle 2 s. Zeigt nur „Foto n von m“, Pause und Untertitel. */
(() => {
  const $ = id => document.getElementById(id);
  const code = (() => { const h = (location.hash || "").slice(1) || new URLSearchParams(location.search).get("c") || ""; return /^[a-z0-9-]{10,40}$/.test(h) ? h : ""; })();
  const nr = $("nr"), zu = $("zu"), msg = $("msg"), tasten = $("tasten");
  const sagen = (t, fehler) => { msg.textContent = t || ""; msg.classList.toggle("fehler", !!fehler); };
  let z = {pause: false, untertitel: false, nr: 0, von: 0}, aus = false, endeT = 0, pollT = null;
  const zeige = () => {
    const pp = $("fpp"), sub = $("fsub"), t = z.pause ? "Abspielen" : "Pause";
    nr.textContent = z.von > 0 ? `Foto ${z.nr} von ${z.von}` : "Verbinde …";
    zu.textContent = z.von > 0 ? (z.pause ? "Die Diashow ist angehalten" : "Die Diashow läuft") : "";
    pp.innerHTML = (z.pause ? sbIcon("play") : sbIcon("pause")) + "<span>" + t + "</span>"; pp.setAttribute("aria-label", t);
    sub.setAttribute("aria-pressed", z.untertitel ? "true" : "false");
  };
  const beendet = (text, fehler) => { aus = true; clearTimeout(pollT); tasten.querySelectorAll("button").forEach(b => { b.disabled = true; }); nr.textContent = ""; zu.textContent = ""; sagen(text, fehler); };
  const ENDE = {abgelaufen: "Der Code ist abgelaufen. Zeige in der Diashow „Mit Handy steuern“ erneut an.", beendet: "Streamen beendet. Du kannst dieses Fenster schließen.", getrennt: "Fernbedienung beendet. Du kannst dieses Fenster schließen.", ersetzt: "Fernbedienung beendet. Du kannst dieses Fenster schließen."};
  const holen = async () => {
    if (aus) return;
    try {
      const r = await fetch("/api/public/fernbedienung/zustand?code=" + encodeURIComponent(code), {cache: "no-store"});
      if (r.status === 404) { beendet("Der Code ist ungültig. Scanne den QR-Code in der Diashow noch einmal.", true); return; }
      if (r.status === 410) { beendet(ENDE.abgelaufen, true); return; }
      if (!r.ok) throw new Error(r.status);
      const j = await r.json();
      z = {pause: !!j.pause, untertitel: !!j.untertitel, nr: j.nr | 0, von: j.von | 0};
      zeige();
      if (j.ende) { beendet(ENDE[j.ende] || ENDE.abgelaufen, j.ende === "abgelaufen"); return; }
      if (msg.dataset.netz) { sagen(""); delete msg.dataset.netz; }
    } catch (e) { sagen("Keine Verbindung zum Server. Neuer Versuch …", true); msg.dataset.netz = "1"; }
    pollT = setTimeout(holen, 2000);
  };
  const senden = async befehl => {
    if (aus) return;
    try { navigator.vibrate && navigator.vibrate(15); } catch (e) {}
    try {
      const r = await fetch("/api/public/fernbedienung/befehl", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({code, befehl})});
      if (r.status === 404 || r.status === 410) { clearTimeout(pollT); holen(); return; }          // der Zustand sagt, warum (abgelaufen, beendet, …)
      if (r.status === 429) { sagen("Zu viele Befehle – bitte kurz warten.", true); setTimeout(() => { if (!aus && !msg.dataset.netz) sagen(""); }, 2500); return; }
      if (!r.ok) throw new Error(r.status);
      if (!msg.dataset.netz && msg.classList.contains("fehler")) sagen("");
      if (befehl === "beenden") { beendet(ENDE.beendet); return; }
      clearTimeout(pollT); pollT = setTimeout(holen, 350);      // Zustand bald nachladen
    } catch (e) { sagen("Keine Verbindung zum Server. Neuer Versuch …", true); }
  };
  $("fprv").onclick = () => senden("vorheriges");
  $("fnxt").onclick = () => senden("naechstes");
  $("fpp").onclick = () => { z.pause = !z.pause; zeige(); senden(z.pause ? "pause" : "abspielen"); };         // sofort sichtbar, der nächste Zustand korrigiert
  $("fsub").onclick = () => { z.untertitel = !z.untertitel; zeige(); senden(z.untertitel ? "untertitel_an" : "untertitel_aus"); };
  $("fend").onclick = () => {        // Beenden braucht einen zweiten Tipp (kein Versehen mit dem Daumen)
    if (!endeT) { sagen("Zum Beenden noch einmal tippen"); endeT = setTimeout(() => { endeT = 0; if (!aus) sagen(""); }, 4000); return; }
    clearTimeout(endeT); endeT = 0; senden("beenden");
  };
  zeige();
  if (!code) beendet("Kein Code. Scanne den QR-Code in der Diashow.", true); else holen();
})();
