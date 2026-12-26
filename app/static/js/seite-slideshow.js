/* Skript der Seite slideshow.html (eigene Datei, damit die Content-Security-Policy Inline-Skripte verbieten kann) */
const q = new URLSearchParams(location.search);
const pic = p => `/pic/${p.id}?size=2000${p.v ? `&v=${p.v}` : ""}`;          // 3.54.0: mit Bildversion (der Browser behält das Bild); die Freigabe-Diashow (/spic) bleibt ohne
const ico = sbIcon;   // 3.79.1: gemeinsames Symbol-Set (js/00-sbtn.js), Knöpfe .sbtn (sbtn.css)
(async () => {
  const info = await (await fetch("/api/photo-info")).json();
  let sec = (+q.get("sec") || +(() => { try { return localStorage.getItem("showSec"); } catch (e) { return 0; } })() || info.slideshow_seconds || 6) * 1000;
  const u = new URLSearchParams({limit: 1500}); ["tour","year"].forEach(k => q.get(k) && u.set(k === "tour" ? "tour_id" : k, q.get(k))); if (q.get("random")) u.set("random", "true");
  // 3.32.0 (Kachel „Erinnerungen“): Sportart, Zeitraum, Kalendertag, neueste und beste Fotos – der Server prüft jeden Wert (app/fotofilter.py)
  [["sport", "sport"], ["from", "date_from"], ["to", "date_to"], ["day", "day"], ["before", "before"], ["gebiet", "gebiet"]].forEach(([a, b]) => q.get(a) && u.set(b, q.get(a)));
  if (q.get("recent")) u.set("recent", "true");
  if (q.get("best") && !q.get("tour")) { u.set("best", "true"); u.set("limit", Math.max(3, Math.min(300, +q.get("best") || 60))); }
  let list = await (await fetch("/api/photos?" + u)).json();
  if (q.get("best") && q.get("tour")) { const b = await (await fetch(`/api/tours/${encodeURIComponent(q.get("tour"))}/best-photos?n=${+q.get("best") || 10}`)).json(); const nm = (list[0] || {}).tour_name; list = b.photos.map(p => ({...p, tour_name: nm})); }
  if (!list.length) { document.getElementById("msg").style.display = "flex"; return; }
  if (q.get("shuffle")) list.sort(() => Math.random() - .5);
  let i = -1, cur = "a", paused = false, timer;
  let castAn = false, castSend = () => {}, fbSync = () => {};   // 3.81.0: Fernseher verbunden (siehe Abschnitt „Auf Fernseher streamen“ weiter unten)
  // 3.79.0 Zufalls-Diashow: endlos, ohne Wiederholung bis alle gezeigt sind; danach neu gemischt (hat der Server mehr Fotos als die 1500 der Abfrage, kommt eine frische Zufallsauswahl)
  const rnd = !!q.get("random"), mix = a => { for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
  let more = null;
  const prefetch = () => { if (rnd && !more && list.length >= 1500) fetch("/api/photos?" + u).then(r => r.json()).then(l => { const seen = new Set(list.map(p => p.id)); more = l.filter(p => !seen.has(p.id)); if (more.length < 3) more = null; }).catch(() => {}); };
  const wrap = () => { const last = list[list.length - 1]; if (more) { list = more; more = null; } else mix(list); if (list.length > 1 && list[0].id === last.id) list.push(list.shift()); };
  const cmtC = new Map();      // Foto-Nr. → neuester Kommentar (Text) – nur Anzeige, per textContent (nie als HTML)
  const capCmt = p => { if (!p || !p.id) return; const put = t => { const e = document.getElementById("capc"); if (e && list[i] && list[i].id === p.id) e.textContent = t; };
    if (cmtC.has(p.id)) return put(cmtC.get(p.id));
    fetch(`/api/photos/${p.id}/comments`).then(r => r.ok ? r.json() : []).then(l => { const c = (Array.isArray(l) && l.length ? l[l.length - 1].text : "") || ""; cmtC.set(p.id, c); put(c); }).catch(() => {}); };
  const show = n => { if (rnd && n >= list.length && list.length > 1) { wrap(); n = 0; } if (rnd && n === list.length - 4) prefetch(); i = (n + list.length) % list.length; document.getElementById("prog").firstChild.style.width = ((i + 1) / list.length * 100) + "%"; const p = list[i], el = document.getElementById(cur === "a" ? "b" : "a"), old = document.getElementById(cur);
    const img = new Image(); img.onload = () => { el.style.backgroundImage = `url(${img.src})`; el.classList.add("on"); old.classList.remove("on"); cur = cur === "a" ? "b" : "a"; };
    img.src = pic(p);
    document.getElementById("cap").innerHTML = (p.tour_name ? `<b>${p.tour_id ? `<a href="/#/tour/${encodeURIComponent(p.tour_id)}" target="_blank" rel="noopener" title="Tour öffnen">` : ""}${p.tour_name.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")}${p.tour_id ? "</a>" : ""}</b>` : "") + fmtDatum(p.taken_ts, {zeit: true}) + `  (${i + 1}/${list.length})` + '<span id="capc"></span>';
    capCmt(p);   // 3.93.0: neuester Kommentar als Unterzeile (feste Zeile, kein Springen)
    const nx = new Image(); nx.src = pic(list[(i + 1) % list.length]);
    if (castAn) castSend(); fbSync(); };
  const setPP = () => { const b = document.getElementById("bpp"), t = paused ? "Abspielen" : "Pause"; b.innerHTML = ico(paused ? "play" : "pause"); if (b.title !== t) { b.removeAttribute("title"); b.title = t; } b.setAttribute("aria-label", t); fbSync(); };
  const loop = () => { clearTimeout(timer); if (!paused) timer = setTimeout(() => { show(i + 1); loop(); }, sec); };
  addEventListener("keydown", e => { if (e.key === " ") { e.preventDefault(); paused = !paused; setPP(); loop(); } else if (e.key === "ArrowRight") { show(i + 1); loop(); } else if (e.key === "ArrowLeft") { show(i - 1); loop(); } else if (e.key.toLowerCase() === "f") toggleFs(); });
  // Bedienelemente (auch für Touchgeräte): Vollbild, Pause, Schließen; blenden sich nach 3 s aus
  const ctl = document.getElementById("ctl"), de = document.documentElement;
  let hideT, swiped = 0;
  const poke = () => { ctl.classList.remove("off"); clearTimeout(hideT); hideT = setTimeout(() => ctl.classList.add("off"), 3000); };
  const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement;
  const canFs = !!(de.requestFullscreen || de.webkitRequestFullscreen);
  const setFs = () => { const b = document.getElementById("bfs"), t = fsEl() ? "Vollbild beenden" : "Vollbild"; b.innerHTML = ico(fsEl() ? "fsx" : "fs"); if (b.title !== t) { b.removeAttribute("title"); b.title = t; } b.setAttribute("aria-label", t); };
  const toggleFs = async () => {
    try {
      if (fsEl()) await (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      else if (canFs) await (de.requestFullscreen || de.webkitRequestFullscreen).call(de);
      else { const h = document.getElementById("fsh"); h.innerHTML = "Dieses Gerät (iPhone) erlaubt keinen Vollbildmodus im Browser.<br>Tipp: Teilen ▸ „Zum Home-Bildschirm“ – dann öffnet die App ohne Leiste."; h.style.display = "block"; setTimeout(() => (h.style.display = "none"), 7000); }
    } catch (err) {}
    setFs();
  };
  document.addEventListener("fullscreenchange", setFs); document.addEventListener("webkitfullscreenchange", setFs);
  document.getElementById("bfs").onclick = e => { e.stopPropagation(); toggleFs(); poke(); };
  document.getElementById("bpp").onclick = e => { e.stopPropagation(); paused = !paused; setPP(); loop(); poke(); };
  document.getElementById("bx").onclick = e => { e.stopPropagation(); if (fsEl()) toggleFs(); if (history.length > 1 && document.referrer) history.back(); else window.close(); };
  addEventListener("keydown", e => { if (e.key === "Escape") poke(); });
  addEventListener("mousemove", poke);
  // Zurück/Weiter und Tempo (3 · 6 · 10 · 15 s, wird gemerkt)
  document.getElementById("bprv").onclick = e => { e.stopPropagation(); show(i - 1); loop(); poke(); };
  document.getElementById("bnxt").onclick = e => { e.stopPropagation(); show(i + 1); loop(); poke(); };
  const bspd = document.getElementById("bspd"), spdTxt = () => { bspd.textContent = Math.round(sec / 1000) + " s"; };
  bspd.onclick = e => { e.stopPropagation(); const o = [3, 6, 10, 15], n = o[(o.indexOf(Math.round(sec / 1000)) + 1) % o.length]; sec = n * 1000; try { localStorage.setItem("showSec", n); } catch (err) {} spdTxt(); loop(); poke(); };
  spdTxt();
  // Teilen (Tour, Jahr oder alle Fotos; nicht bei der Zufalls-Diashow): Link ohne Konto, 24 Stunden gültig, ohne Kommentare; Jahr/alle: Fotos mit Tourname (seit 3.31.1), höchstens 300 beste
  const bshr = document.getElementById("bshr"), fsh = document.getElementById("fsh");
  // 3.32.0: ein Link teilt nur „Tour“, „Jahr“ oder „alle“, keine gefilterte Auswahl; 3.61.5 auch einen Zeitraum (from und to, z. B. die Reise), aber ohne weiteren Filter
  const zeitraum = !!(q.get("from") && q.get("to")) && !["tour", "year", "sport", "day", "recent", "before"].some(k => q.get(k));
  const gefiltert = ["sport", "day", "recent", "gebiet"].some(k => q.get(k)) || (["from", "to"].some(k => q.get(k)) && !zeitraum);
  if (!gefiltert && (zeitraum || q.get("tour") || q.get("year") || !q.get("random"))) bshr.style.display = "";
  const note = txt => { fsh.textContent = txt; fsh.style.display = "block"; setTimeout(() => { fsh.style.display = "none"; }, 4000); };
  bshr.onclick = async e => {
    e.stopPropagation(); paused = true; clearTimeout(timer); setPP(); poke(); bshr.disabled = true;
    try {
      const best = q.get("best") ? +q.get("best") || 10 : 0;
      const r = q.get("tour") ? await fetch(`/api/tours/${encodeURIComponent(q.get("tour"))}/share`, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({show: true, trim: true, days: 1, best, comments: false})})
        : await fetch("/api/diashow/share", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(zeitraum ? {from: q.get("from"), to: q.get("to"), days: 1, best} : {year: +q.get("year") || 0, days: 1, best})});
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.status);
      const j = await r.json(), url = location.origin + j.url, title = j.title || (list[0] || {}).tour_name || document.title, hinweis = !q.get("tour");   // Jahr/alle: Tournamen stehen im Link (ein Name kann einen Ort verraten)
      if (navigator.share) { try { await navigator.share({title, url}); } catch (err) { /* abgebrochen */ } if (hinweis) note("Tournamen sind im Link sichtbar"); }
      else { await navigator.clipboard.writeText(url); note(hinweis ? "Link kopiert (24 Stunden gültig, ohne Konto ansehbar; Tournamen sind sichtbar)" : "Link kopiert (24 Stunden gültig, ohne Konto ansehbar)"); }
    } catch (err) { note("Link erstellen nicht möglich: " + err.message); }
    bshr.disabled = false;
  };
  // 3.81.0 Auf Fernseher streamen (Chromecast), in der Android-App (window.MTCast, siehe CastBridge.java) und seit 3.83.0 im Browser (Web-Sender, s. u.): Die Seite gibt den Takt vor – jedes angezeigte Foto (Weiter, Zurück, Pause, Tempo, Wischen) geht
  // mit einer vom Server signierten, 6 Stunden gültigen Adresse (POST /api/cast/urls, ohne Anmeldung ladbar, 1920 px) an den Fernseher. Ohne Brücke und ohne Chromium-Browser mit HTTPS gibt es weder Knopf noch Aufruf.
  // 3.83.0: dieselbe Schnittstelle (verfuegbar/start/senden/stop/status/basis, Zustände als Ereignis „mtcast“) für die Android-Brücke und für den Web-Sender im Browser (Chrome/Edge); der Rest des Codes weiß nicht, welcher es ist.
  // Web-Sender: Das Skript von Google (Google-Cast-Sender-SDK) wird erst beim Tippen auf den Knopf geladen, nie beim Seitenaufbau (Datenschutz). Nur auf Chromium-Browsern in einem sicheren Kontext (HTTPS oder localhost):
  // Google verlangt HTTPS für Web-Sender (Presentation API gibt es nur dort); Firefox und Safari bekommen weder Knopf noch Skript.
  const CAST_SDK = "https://www.gstatic.com/cv/js/sender/v1/cast_sender.js";
  const castWebHostOk = url => {   // gleiche Regel wie in der App: nie localhost, Tailscale (100.64–127.x, .ts.net) oder 169.254.x
    let h = ""; try { h = new URL(url).hostname.toLowerCase(); } catch (err) { return false; }
    if (!h || h === "localhost" || h === "[::1]" || h.endsWith(".ts.net") || /^127\./.test(h) || /^169\.254\./.test(h)) return false;
    const m = /^100\.(\d+)\./.exec(h); return !(m && +m[1] >= 64 && +m[1] <= 127);
  };
  // 3.87.1 Cast-Protokoll (Diagnose): Ringpuffer der letzten 40 Schritte, nur im Speicher dieser Seite (nichts wird gesendet oder gespeichert). Keine Foto-Adressen, keine Signaturen, keine Server-Adressen: Adressen erscheinen nur als Art („Heimnetz-IP“ / „fremd“).
  const clogZ = [], clogT0 = performance.now(); let clogUpdate = null;
  const clogTxt = t => String(t == null ? "" : t).replace(/[^\p{L}\p{N} _.:,()'\/-]/gu, "").trim().slice(0, 80);
  const clog = t => { clogZ.push(String(Math.round(performance.now() - clogT0)).padStart(6) + " ms  " + t); if (clogZ.length > 40) clogZ.shift(); if (clogUpdate) try { clogUpdate(); } catch (err) {} };
  const hostTyp = url => { let h = ""; try { h = new URL(url, location.href).hostname; } catch (err) { return "unbekannt"; }
    const m = /^(\d+)\.(\d+)\.\d+\.\d+$/.exec(h); return m && (+m[1] === 10 || (+m[1] === 192 && +m[2] === 168) || (+m[1] === 172 && +m[2] >= 16 && +m[2] <= 31)) ? "Heimnetz-IP" : "fremd"; };
  const castWeb = (() => {
    let laden = null, laden_init = null, sreq = null, sess = null, geraet = "", laeuft = false, wartend = null;
    const ev = d => dispatchEvent(new CustomEvent("mtcast", {detail: d}));
    const sdk = () => laden || (laden = new Promise((ok, fail) => {
      clog("Skript von Google wird geladen");
      const t = setTimeout(() => { clog("Skript: keine Rückmeldung nach 20 s"); fail(new Error("zeit")); }, 20000);
      window.__onGCastApiAvailable = av => { clearTimeout(t); clog("Skript geladen, Cast verfügbar: " + (av ? "ja" : "nein")); av ? ok() : fail(new Error("sdk")); };
      const sc = document.createElement("script"); sc.src = CAST_SDK; sc.onerror = () => { clearTimeout(t); clog("Skript nicht ladbar"); fail(new Error("laden")); }; document.head.appendChild(sc);
    }).catch(err => { laden = null; throw err; }));
    const grund = e => String((e && (e.code || e.message)) || e || "").replace(/[^A-Za-z0-9_$]/g, "").slice(0, 60);
    // 3.85.1: klassische Cast-API (chrome.cast.initialize/requestSession) statt CAF-CastContext: Nur dort kann die Geräteauswahl nach Fähigkeiten filtern
    // (SessionRequest(appId, [Capability.VIDEO_OUT]) = „Fähigkeiten, die das Gerät haben muss“); cast.framework.CastOptions hat kein capabilities-Feld. Deshalb auch ohne ?loadCastFramework=1.
    const bereit = () => laden_init || (laden_init = new Promise((ok, fail) => {
      const c = chrome.cast;
      sreq = new c.SessionRequest(c.media.DEFAULT_MEDIA_RECEIVER_APP_ID, [c.Capability.VIDEO_OUT]);
      clog("initialize gestartet");
      c.initialize(new c.ApiConfig(sreq, s => { clog("Sitzung automatisch beigetreten (sessionListener)"); verbunden(s); }, a => clog("Empfänger-Verfügbarkeit: " + clogTxt(a)), c.AutoJoinPolicy.ORIGIN_SCOPED),
        () => { clog("initialize ok"); ok(); }, e => { clog("initialize Fehler: " + clogTxt(grund(e))); fail(e); });
    }).catch(err => { laden_init = null; throw err; }));
    // 3.85.2: mehrstufige Sicherung gegen Geräte ohne Bildschirm (Chrome bietet im Dialog trotz VIDEO_OUT auch Lautsprecher an; beim Google Home Mini kam nie eine Rückmeldung, die Anzeige blieb bei „Verbinde …“).
    // Nur belegte Felder der Cast-Referenz (chrome.cast.Receiver: label, friendlyName, capabilities, volume, displayStatus, receiverType). Zeiten sind für Tests über window.__castZeit verkürzbar.
    let versuch = 0, tGesamt = null, tProbe = null, pruef = false;
    const zeit = k => { const z = window.__castZeit; return (z && +z[k]) || (k === "gesamt" ? 25000 : 8000); };
    const sauber = (t, n) => String(t == null ? "" : t).replace(/[^\p{L}\p{N} _.()'-]/gu, "").trim().slice(0, n || 40);
    const bezeichnung = g => {   // „Google Home Mini (audio_out)“ für die Meldung (Diagnose per Screenshot)
      g = g || {}; const n = sauber(g.friendlyName), c = Array.isArray(g.capabilities) ? g.capabilities.map(x => sauber(x, 20)).filter(Boolean).join(", ") : "";
      return n + (c ? (n ? " (" + c + ")" : c) : "");
    };
    const empfaenger = g => {   // Empfängerdaten fürs Protokoll (nur belegte Felder, nur harmlose Zeichen)
      g = g || {}; const l = [["Name", g.friendlyName], ["Fähigkeiten", Array.isArray(g.capabilities) ? "[" + g.capabilities.map(x => clogTxt(x)).join(",") + "]" : g.capabilities], ["Typ", g.receiverType], ["Bildschirm", g.displayStatus]];
      return l.map(([k, v]) => k + "=" + (v === undefined || v === null ? "-" : clogTxt(v))).join(", ");
    };
    const timer = () => { clearTimeout(tGesamt); clearTimeout(tProbe); tGesamt = tProbe = null; };
    const abbruch = (art, detail, s) => {   // Sitzung beenden (falls da), Knopf zurück auf „aus“, Meldung mit Gerätebezeichnung
      timer(); const x = s || sess, info = bezeichnung(x && x.receiver);
      clog("Abbruch: " + clogTxt(art) + (detail ? " (" + clogTxt(detail) + ")" : "") + (x ? ", Sitzung wird beendet" : ", keine Sitzung"));
      sess = null; geraet = ""; wartend = null; pruef = false; versuch++;
      try { x && x.stop(() => {}, () => {}); } catch (err) {}
      ev({zustand: "fehler", fehler: art, geraet: info, detail: sauber(detail, 60)});
    };
    const verbunden = (s, tok) => {
      if (!s || s === sess) return;
      if (tok !== undefined && tok !== versuch) { try { s.stop(() => {}, () => {}); } catch (err) {} return; }   // verspätete Rückmeldung nach Abbruch: Sitzung gleich wieder beenden
      const g = s.receiver || {}, caps = g.capabilities;
      clog("Sitzung da: " + empfaenger(g) + ", Status=" + clogTxt(s.status));
      try { console.info("Cast-Empfänger", {label: g.label, friendlyName: g.friendlyName, capabilities: g.capabilities, receiverType: g.receiverType, displayStatus: g.displayStatus, volume: g.volume, sitzungStatus: s.status}); } catch (err) {}
      if (Array.isArray(caps) && caps.length && !caps.includes("video_out")) { abbruch("kein-bildschirm", "", s); return; }   // (a) Gerät meldet Fähigkeiten, aber keinen Bildschirm: Lautsprecher/Audio-Gruppe
      sess = s; geraet = sauber(g.friendlyName);
      try { s.addUpdateListener(lebt => { if (!lebt && sess === s) { timer(); sess = null; geraet = ""; wartend = null; pruef = false; ev({zustand: "aus"}); } }); } catch (err) {}
      if (Array.isArray(caps) && caps.length) { timer(); clog("Fähigkeiten melden Bildschirm: verbunden"); ev({zustand: "verbunden", geraet, fehler: ""}); return; }
      // 3.87.1: Die Probe-Zeitgrenze läuft ab der Verbindung, nicht erst ab loadMedia (vorher hing sie an castSend → /api/cast/urls → lade und startete nie, wenn davor etwas hing)
      pruef = true; clearTimeout(tProbe); tProbe = setTimeout(() => { if (pruef && sess === s) { clog("Zeitgrenze Foto-Probe (" + zeit("probe") + " ms) ausgelöst"); abbruch("kein-foto", "zeit"); } }, zeit("probe"));
      clog("Keine Fähigkeiten gemeldet: Foto-Probe, Zeitgrenze " + zeit("probe") + " ms");
      ev({zustand: "verbunden", geraet, pruefen: true});   // (b) keine Angabe: erst das erste Foto laden; nur wenn das klappt, gilt es als Fernseher
    };
    const lade = async j => {
      laeuft = true; let code = ""; const s = sess, probe = pruef;
      if (probe && !tProbe) tProbe = setTimeout(() => { if (pruef && sess === s) { clog("Zeitgrenze Foto-Probe ausgelöst"); abbruch("kein-foto", "zeit"); } }, zeit("probe"));
      try {
        const mi = new chrome.cast.media.MediaInfo(j.url, "image/jpeg"); mi.streamType = chrome.cast.media.StreamType.NONE;
        const md = new chrome.cast.media.PhotoMediaMetadata(); if (j.titel) md.title = j.titel; mi.metadata = md;
        const lr = new chrome.cast.media.LoadRequest(mi); lr.autoplay = true;
        clog("loadMedia gesendet" + (probe ? " (Probe)" : "") + " an Adresse (" + hostTyp(j.url) + ", /cast/<Nr>.jpg)");
        code = await new Promise(ok => s.loadMedia(lr, () => ok(""), e => ok(grund(e) || "laden")));
      } catch (err) { code = grund(err) || "laden"; }
      clog(code ? "loadMedia Fehler: " + clogTxt(code) : "loadMedia ok"); laeuft = false;
      if (probe) {
        if (sess !== s || !pruef) return;   // schon abgebrochen
        if (code) { abbruch("kein-foto", code); return; }
        clearTimeout(tProbe); tProbe = null; pruef = false; timer(); ev({zustand: "verbunden", geraet, fehler: ""});
      }
      if (wartend) { const n = wartend; wartend = null; if (sess) lade(n); return; }   // schnelles Weiterschalten: nur das letzte Foto wird noch geschickt, ohne Fehler für das übersprungene
      if (code && sess) ev({zustand: "verbunden", geraet, fehler: "laden", detail: code});
    };
    return {
      verfuegbar: () => !!(window.isSecureContext && typeof PresentationRequest !== "undefined" && /(Chrome|Chromium|Edg)\//.test(navigator.userAgent) && !/CriOS/.test(navigator.userAgent)),
      status: () => JSON.stringify(sess ? {zustand: "verbunden", geraet} : {zustand: "aus"}),
      start() {
        ev({zustand: "verbinde"});
        const tok = ++versuch; timer();
        clog("Verbinden gestartet (Versuch " + tok + "), Gesamt-Zeitgrenze " + zeit("gesamt") + " ms");
        tGesamt = setTimeout(() => { if (tok === versuch && (!sess || pruef)) { clog("Gesamt-Zeitgrenze ausgelöst"); abbruch("zeitgrenze", ""); } else clog("Gesamt-Zeitgrenze ignoriert (Versuch " + tok + "/" + versuch + ", Sitzung " + (sess ? "da" : "fehlt") + ")"); }, zeit("gesamt"));   // (c) Gesamt-Zeitgrenze für „verbinde“
        sdk().then(bereit).then(() => {
          if (tok !== versuch) { clog("Versuch " + tok + " überholt, kein requestSession"); return; }
          if (sess) { timer(); ev({zustand: "verbunden", geraet, fehler: ""}); return; }
          clog("requestSession gestartet (Geräteauswahl von Chrome)");
          chrome.cast.requestSession(s => { clog("requestSession Rückmeldung: Sitzung" + (tok !== versuch ? " (verspätet, wird beendet)" : "")); verbunden(s, tok); }, e => {
            clog("requestSession Fehler: " + clogTxt(grund(e)) + (tok !== versuch ? " (verspätet, ignoriert)" : ""));
            if (tok !== versuch) return;
            const code = grund(e); timer();
            // 3.89.2: Chrome beendet die Auswahl bei einem Lautsprecher selbst („cancel“ nach 7–10 s); ob der Nutzer schloss, ist nicht unterscheidbar -> neutraler Hinweis
            if (code === "cancel") ev({zustand: "aus", hinweis: "abbruch"}); else ev({zustand: "fehler", fehler: "verbinden", detail: code});
          }, sreq);
        }).catch(err => { clog("Fehler vor der Geräteauswahl: " + clogTxt(grund(err))); if (tok !== versuch) return; timer(); ev({zustand: "fehler", fehler: "nicht-moeglich", detail: grund(err)}); });
      },
      senden(url, titel) {
        if (!sess) return "nicht-verbunden";
        if (!castWebHostOk(url)) { clog("Foto nicht gesendet: Adresse nicht erlaubt (" + hostTyp(url) + ")"); return "adresse:"; }
        const j = {url, titel};
        if (laeuft) wartend = j; else lade(j);
        return "ok";
      },
      zeitGesamt: () => zeit("gesamt"), zeitProbe: () => zeit("probe"), zeitWach: () => { const z = window.__castZeit; return (z && +z.wach) || zeit("gesamt") + 5000; },
      stop() { clog("Beenden (stop)" + (sess ? "" : ", keine Sitzung")); timer(); versuch++; pruef = false; const war = !!sess, s = sess; sess = null; geraet = ""; wartend = null; try { s && s.stop(() => {}, () => {}); } catch (err) {} if (war) ev({zustand: "aus"}); }
    };
  })();
  const cast = window.MTCast || castWeb, bcast = document.getElementById("bcast"), castb = document.getElementById("castb");
  let castOk = false; try { castOk = !!(cast && cast.verfuegbar()); } catch (err) {}
  if (castOk) {
    // 3.91.0 „Familien-Abend“: Schalter „Untertitel“ (merkt sich die Einstellung): der Server blendet Ort, Datum und Kommentar als Balken in das gestreamte Bild ein (signierter Parameter t=1)
    const bsub = document.getElementById("bsub"); let castSub = false; try { castSub = localStorage.getItem("showSub") === "1"; } catch (err) {}
    const subUi = () => { bsub.setAttribute("aria-pressed", castSub ? "true" : "false"); bsub.classList.toggle("on", castSub); fbSync(); };
    bsub.style.display = ""; subUi();
    let castPruef = false, castGeraet = "", castBusy = false, castSeq = 0, castMsgT = 0; const castCache = {};
    // 3.87.1: Notbremse unabhängig vom Web-Sender: Steht die Anzeige länger als Gesamt-Zeitgrenze + 5 s auf „Verbinde …“ (egal warum), wird sie beendet, Meldung und Zustand „aus“. Nur im Browser (der App-Weg hat eigene Abläufe).
    let castWach = null;
    const castUi = z => {
      clearTimeout(castWach); castWach = null;
      if (cast === castWeb) { bfb.style.display = z === "verbunden" ? "" : "none"; if (z !== "verbunden" && fb) fbEnde(true, ""); }   // 3.92.0: „Mit Handy steuern“ nur beim Streamen im Browser; mit dem Streamen endet die Fernbedienung
      if (z === "verbinde" && cast === castWeb) castWach = setTimeout(() => {
        castWach = null; clog("Notbremse: Anzeige stand zu lange auf „Verbinde“");
        castStatus({zustand: "fehler", fehler: "zeitgrenze", geraet: ""}); try { cast.stop(); } catch (err) {}
      }, castWeb.zeitWach());
      const t = z === "verbunden" ? `Streamen beenden${castGeraet ? " (" + castGeraet + ")" : ""}` : z === "verbinde" ? "Verbinde mit dem Fernseher …" : "Auf Fernseher streamen";
      // 3.90.2: Im Zustand „verbinde“ bleibt der Tooltip (title) unverändert: Ein schon geöffneter Tooltip zieht Titeländerungen nicht nach und blieb nach abgebrochener Verbindung mitten im Fenster stehen. Der Zustand steht in aria-label und in #castb. Wechselt der Tooltip, wird title kurz entfernt und neu gesetzt.
      const tt = z === "verbunden" ? t : "Auf Fernseher streamen";
      if (bcast.title !== tt) { bcast.removeAttribute("title"); bcast.title = tt; }
      bcast.setAttribute("aria-label", t); bcast.setAttribute("aria-pressed", castAn ? "true" : "false");
      castb.textContent = z === "verbunden" ? (castGeraet ? `Fernseher: ${castGeraet}` : "Fernseher") : z === "verbinde" ? "Verbinde mit dem Fernseher …" : ""; castb.style.display = z === "verbunden" || z === "verbinde" ? "" : "none";
    };
    let castVer = ""; try { fetch("/api/version").then(r => r.json()).then(j => { castVer = String(j.version || "").split(" ")[0].replace(/[^0-9.]/g, ""); }).catch(() => {}); } catch (err) {}   // 3.89.2: Version fürs Cast-Protokoll aus der App (nicht fest verdrahtet)
    const castNote = (txt, ms) => { fsh.textContent = txt; fsh.style.display = "block"; setTimeout(() => { if (fsh.textContent === txt) fsh.style.display = "none"; }, ms || 7000); };
    // Der Fernseher lädt die Fotos selbst vom Server, und zwar unter der Heimnetz-Adresse, die der Server liefert (3.82.1; unabhängig von der Adresse, mit der die App verbunden ist).
    // Nicht erreichbar -> verständliche Meldung mit dieser Adresse, höchstens alle 20 s
    let castBasis = "", castOhneBasis = false;
    // 3.82.2: mit dem Code der App („S2100/E905/…“: Status-Code, Fehlercode des Empfängers, Grund), damit die Ursache sichtbar ist; nur harmlose Zeichen
    const castFehler = detail => {
      if (Date.now() - castMsgT < 20000) return; castMsgT = Date.now();
      const code = String(detail || "").replace(/[^A-Za-z0-9_$.:\/-]/g, "").slice(0, 60), adr = castBasis || location.origin;
      if (code.startsWith("dlna") || (cast !== castWeb && typeof cast.weitergabe === "function")) { castNote(`Der Fernseher zeigt das Foto nicht. (Code: ${code || "-"})`, 12000); return; }      // 3.129.0: in der App kommt das Foto vom Gerät, nicht vom Server
      castNote(castOhneBasis ? "Für den Fernseher konnte keine Heimnetz-Adresse des Servers ermittelt werden. Trage sie in der Verwaltung ein (Fotos → Fernseher (Diashow))."
        : code ? `Der Fernseher erreicht den Server unter ${adr} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse. (Code: ${code})`
        : `Der Fernseher erreicht den Server unter ${adr} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse.`, 12000);
    };
    const castUrl = async idx => {
      const jetzt = Date.now() / 1000, id = list[idx].id, ck = id + (castSub ? "t" : ""), c = castCache[ck];
      if (c && c.exp - jetzt > 600) return c.url;
      const ids = []; for (let k = 0; k < 10; k++) { const x = list[(idx + k) % list.length].id; if (!ids.includes(x)) ids.push(x); }
      const ac = typeof AbortController === "function" ? new AbortController() : null, tz = setTimeout(() => { clog("Foto-Adressen (/api/cast/urls): keine Antwort nach 10 s"); if (ac) ac.abort(); }, (window.__castZeit && +window.__castZeit.urls) || 10000);
      let j; clog("Foto-Adressen werden beim Server geholt");
      try {
        const r = await fetch("/api/cast/urls", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(castSub ? {ids, untertitel: true} : {ids}), signal: ac ? ac.signal : undefined});
        if (!r.ok) throw new Error(r.status);
        j = await r.json();
      } catch (err) { clog("Foto-Adressen Fehler: " + clogTxt(err && (err.name || err.message))); throw err; } finally { clearTimeout(tz); }
      clog("Foto-Adressen erhalten, Heimnetz-Adresse: " + (j.basis ? hostTyp(j.basis) : "keine"));
      castBasis = String(j.basis || ""); castOhneBasis = !castBasis;
      // der App die Heimnetz-Adresse nennen (sie nimmt nur private Adressen bzw. die in der Verwaltung eingestellte an); ältere Apps kennen basis() nicht und nehmen die Server-Adresse
      if (typeof cast.basis === "function") { try { cast.basis(castBasis, String(j.basis_quelle || "")); } catch (err) {} }
      const vorn = castBasis || location.origin;
      Object.keys(j.urls || {}).forEach(k => { castCache[k + (castSub ? "t" : "")] = {url: vorn + j.urls[k], exp: j.exp}; });
      return (castCache[ck] || {}).url || null;
    };
    castSend = async () => {
      if (i < 0) return;      // noch kein Foto gewählt (Start): show(0) schickt das erste Foto selbst
      const mein = ++castSeq, idx = i, p = list[idx];
      let url = null;
      try { url = await castUrl(idx); } catch (err) { castNote("Foto für den Fernseher konnte nicht vorbereitet werden: " + err.message, 4000); return; }
      if (mein !== castSeq || !castAn || !url) return;
      let r = ""; try { r = String(cast.senden(url, p.tour_name || "")); } catch (err) { r = "nicht-verfuegbar"; }
      if (r !== "ok") clog("senden: " + clogTxt(r));
      if (r.startsWith("adresse:")) castFehler();
      else if (r === "nicht-verbunden") { castAn = false; castUi("aus"); }
    };
    // 3.92.0 „Mit Handy steuern“ (nur Streamen im Browser): Sitzung am Server (kurzlebiger signierter Code, app/fernbedienung.py), Kurzlink + QR-Code im Fenster, das Handy öffnet /fernbedienung.html.
    // Befehle (feste Liste) holt die Seite per Long-Polling ab; ihren Zustand (Foto n von m, Pause, Untertitel) meldet sie dem Server, damit das Handy ihn anzeigt.
    const bfb = document.getElementById("bfb"); let fb = null, fbT = null, fbTok = 0;
    const fbJson = (url, body) => fetch(url, {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body), keepalive: true});
    fbSync = () => { if (!fb) return; const s = fb; clearTimeout(fbT); fbT = setTimeout(() => { if (fb === s) fbJson("/api/fernbedienung/zustand", {code: s.code, pause: paused, untertitel: castSub, nr: Math.max(0, i + 1), von: list.length}).catch(() => {}); }, 100); };
    const fbUi = () => {
      bfb.setAttribute("aria-pressed", fb ? "true" : "false");
      const st = document.getElementById("fbst"); if (st && fb) st.textContent = fb.handy ? "Handy verbunden" : "Warte auf das Handy …";
    };
    const fbPanelZu = () => { const p = document.getElementById("fbp"); if (p) p.remove(); };
    const fbEnde = (melden, grund) => {
      const s = fb; if (!s) return; fb = null; clearTimeout(fbT); fbPanelZu();
      try { s.ac && s.ac.abort(); } catch (err) {}
      if (melden) fbJson("/api/fernbedienung/beenden", {code: s.code}).catch(() => {});
      fbUi(); clog("Fernbedienung beendet" + (grund ? " (" + clogTxt(grund) + ")" : ""));
      if (grund) castNote("Fernbedienung beendet", 4000);
    };
    const fbBefehl = b => {
      clog("Fernbedienung: " + clogTxt(b));
      if (b === "naechstes") { show(i + 1); loop(); } else if (b === "vorheriges") { show(i - 1); loop(); }
      else if (b === "pause") { if (!paused) { paused = true; setPP(); loop(); } } else if (b === "abspielen") { if (paused) { paused = false; setPP(); loop(); } }
      else if (b === "untertitel_an" || b === "untertitel_aus") setSub(b === "untertitel_an")
      else if (b === "beenden") { try { cast.stop(); } catch (err) {} }
      poke();
    };
    const fbLoop = async s => {
      let fehler = 0;
      while (fb === s) {
        try {
          s.ac = typeof AbortController === "function" ? new AbortController() : null;
          const r = await fetch(`/api/fernbedienung/befehle?code=${encodeURIComponent(s.code)}&nach=${s.nach}&warte=20&handy=${s.handy ? 1 : 0}`, {cache: "no-store", signal: s.ac ? s.ac.signal : undefined});
          if (fb !== s) return;
          if ([403, 404, 410].includes(r.status)) { fbEnde(false, "abgelaufen"); return; }
          if (!r.ok) throw new Error(r.status);
          const j = await r.json(); fehler = 0;
          if (fb !== s) return;
          s.handy = !!j.handy; fbUi();
          for (const c of j.befehle || []) if (c.n > s.nach) { s.nach = c.n; fbBefehl(c.befehl); if (fb !== s) return; }
          if (j.ende && fb === s) { fbEnde(false, j.ende === "beendet" ? "" : j.ende); return; }
        } catch (err) {
          if (fb !== s) return;
          if (++fehler >= 8) { fbEnde(true, "netz"); return; }
          await new Promise(ok => setTimeout(ok, Math.min(5000, 800 * fehler)));
        }
      }
    };
    const fbQr = async (host, link) => {
      try {
        if (!window.qrcode) await new Promise((ok, fail) => { const sc = document.createElement("script"); sc.src = "/vendor/qrcode.js"; sc.onload = ok; sc.onerror = fail; document.head.appendChild(sc); });
        const q = qrcode(0, "M"); q.addData(link); q.make(); host.innerHTML = q.createSvgTag(4, 0);
      } catch (err) { host.textContent = "QR-Code nicht verfügbar – bitte den Link eintippen."; }
    };
    const fbPanel = () => {
      if (!fb) return;
      if (document.getElementById("fbp")) { fbPanelZu(); return; }
      const p = document.createElement("div"); p.id = "fbp"; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "Mit Handy steuern");
      const el = (tag, txt, cls) => { const e = document.createElement(tag); if (txt) e.textContent = txt; if (cls) e.className = cls; p.appendChild(e); return e; };
      el("h2", "Mit Handy steuern"); const qr = el("div", "", "qr"); el("p", "Scanne den QR-Code mit dem Handy oder öffne den Link."); el("code", fb.link).id = "fbl";
      el("p", "", "").id = "fbst"; el("p", "Der Code gilt höchstens 6 Stunden und endet mit dem Streamen.", "mut");
      const z = el("div", "", "z"), knopf = (t, f) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; b.onclick = e => { e.stopPropagation(); f(); }; z.appendChild(b); return b; };
      knopf("Fernbedienung beenden", () => fbEnde(true, "")).id = "fbx"; knopf("Schließen", fbPanelZu).id = "fbc";
      ["click", "touchstart", "touchend", "pointerdown"].forEach(n => p.addEventListener(n, e => e.stopPropagation(), n.startsWith("touch") ? {passive: true} : false));
      document.body.appendChild(p); fbUi(); fbQr(qr, fb.link); poke();
    };
    const fbStart = async () => {
      const r = await fetch("/api/fernbedienung/sitzung", {method: "POST"}); if (!r.ok) throw new Error(r.status);
      const j = await r.json(), lokal = /^(localhost|127\.|\[::1\])/i.test(location.hostname);   // Handy erreicht „localhost“ nie: dann die Heimnetz-Adresse des Servers
      const s = {code: j.code, nach: 0, handy: false, ac: null, link: ((lokal && j.basis) || location.origin) + j.pfad, tok: ++fbTok};
      fb = s; clog("Fernbedienung gestartet"); fbLoop(s); fbSync(); fbUi();
    };
    bfb.onclick = async e => {
      e.stopPropagation(); poke();
      if (!fb) { try { await fbStart(); } catch (err) { castNote("Die Fernbedienung ist gerade nicht möglich."); return; } }
      fbPanel();
    };
    const castStatus = d => {
      const z = d.zustand || "aus";
      clog("Ereignis: " + clogTxt(z) + (d.pruefen ? " (Probe)" : "") + (d.fehler ? ", " + clogTxt(d.fehler) : "") + (d.detail ? ", " + clogTxt(d.detail) : "") + (d.geraet ? ", Gerät " + clogTxt(d.geraet) : ""));
      if (z === "verbunden" && d.pruefen) {   // 3.85.2: Gerät meldet keine Fähigkeiten: erstes Foto als Probe schicken, bis dahin weiter „Verbinde …“
        castAn = true; castPruef = true; castGeraet = d.geraet || ""; castUi("verbinde"); castSend();
      } else if (z === "verbunden") {
        const neu = !castAn || castPruef, probe = castPruef; castPruef = false; castAn = true; castGeraet = d.geraet || ""; castUi("verbunden");
        if (d.fehler === "laden" || d.fehler === "adresse") castFehler(d.detail);
        else if (neu) { castNote(castGeraet ? `Läuft auf dem Fernseher: ${castGeraet}` : "Läuft auf dem Fernseher", 4000); if (!probe) castSend(); }
      } else if (z === "verbinde") castUi("verbinde");
      else if (z === "fehler") {
        castAn = false; castPruef = false; castUi("aus");
        // 3.81.3: bei „nicht möglich“ der Grund aus der App (nur Klassenname der Ausnahme, keine Daten) als Zusatz – zum Weitersagen bei Problemen
        const grund = String(d.detail || "").replace(/[^A-Za-z0-9_$]/g, "").slice(0, 60);
        // 3.85.2: Gerätebezeichnung und Fähigkeiten (und Code) in Klammern, damit per Screenshot sichtbar ist, was der Browser meldet
        const zus = t => { const inf = [d.geraet || "", d.detail && d.fehler !== "nicht-moeglich" && d.fehler !== "verbinden" ? "Code: " + grund : ""].filter(Boolean).join(", "); return inf ? `${t} (${inf})` : t; };
        if (d.fehler === "kein-bildschirm") castNote(zus("Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher."), 12000);
        else if (d.fehler === "kein-foto") castNote(zus("Dieses Gerät kann keine Fotos zeigen. Wähle einen Fernseher."), 12000);
        else if (d.fehler === "zeitgrenze") castNote(zus("Verbindung zum Gerät nicht möglich."), 12000);
        else castNote(d.fehler === "verbinden" ? "Verbindung zum Fernseher fehlgeschlagen" : grund ? `Streamen auf den Fernseher ist auf diesem Gerät nicht möglich. (Grund: ${grund})` : "Streamen auf den Fernseher ist auf diesem Gerät nicht möglich.");
      } else { const war = castAn; castAn = false; castPruef = false; castSeq++; castGeraet = ""; castUi("aus"); if (war) castNote("Fernseher getrennt", 4000); else if (d.hinweis === "abbruch") castNote("Kein Fernseher verbunden. Wähle ein Gerät mit Bildschirm.", 6000); }
    };
    addEventListener("mtcast", e => castStatus((e && e.detail) || {}));
    bcast.style.display = "";
    // 3.87.1 Cast-Protokoll: langer Druck (800 ms) oder Rechtsklick auf den Cast-Knopf blendet unten das Protokoll ein (nur im Speicher, wird nirgends hingeschickt)
    let castLang = 0, castLangT = null;
    const castLogZu = () => { const p = document.getElementById("castlog"); if (p) p.remove(); clogUpdate = null; };
    const castLogAuf = () => {
      if (document.getElementById("castlog")) { castLogZu(); return; }
      const p = document.createElement("div"); p.id = "castlog"; p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "Cast-Protokoll");
      const kopf = document.createElement("div"), h = document.createElement("b"), pre = document.createElement("pre"); h.textContent = "Cast-Protokoll (Diagnose)"; kopf.appendChild(h);
      const knopf = (t, f) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; b.onclick = e => { e.stopPropagation(); f(b); }; kopf.appendChild(b); return b; };
      const text = () => {
        let app = "nein"; try { app = matchMedia("(display-mode: standalone)").matches || matchMedia("(display-mode: window-controls-overlay)").matches ? "ja" : "nein"; } catch (err) {}
        const ch = /(Chrome|Edg)\/(\d+)/.exec(navigator.userAgent), kopfz = [`Meine Touren ${castVer || "?"} · ${ch ? ch[1] + " " + ch[2] : "Browser unbekannt"} · installierte App: ${app} · Seite: ${location.protocol.replace(":", "")}, Adresse ${hostTyp(location.href)}`,
          `Cast: ${cast === castWeb ? "Browser" : "Android-App"} · sicherer Kontext: ${window.isSecureContext ? "ja" : "nein"} · Zeitgrenzen ${castWeb.zeitGesamt()} ms / Probe ${castWeb.zeitProbe()} ms`, "-----"];
        return kopfz.concat(clogZ.length ? clogZ : ["(noch nichts aufgezeichnet – Cast-Knopf antippen)"]).join("\n");
      };
      clogUpdate = () => { pre.textContent = text(); pre.scrollTop = pre.scrollHeight; };
      if (navigator.clipboard && navigator.clipboard.writeText) knopf("Kopieren", b => { navigator.clipboard.writeText(text()).then(() => { b.textContent = "Kopiert"; setTimeout(() => { b.textContent = "Kopieren"; }, 1500); }, () => { b.textContent = "Nicht möglich"; setTimeout(() => { b.textContent = "Kopieren"; }, 1500); }); });
      knopf("Schließen", castLogZu);
      p.appendChild(kopf); p.appendChild(pre); document.body.appendChild(p);
      ["click", "touchstart", "touchend", "pointerdown"].forEach(n => p.addEventListener(n, e => e.stopPropagation(), n.startsWith("touch") ? {passive: true} : false));
      clogUpdate(); poke();
    };
    const setSub = v => { castSub = v; try { localStorage.setItem("showSub", castSub ? "1" : "0"); } catch (err) {} subUi(); castNote(castSub ? "Untertitel an" : "Untertitel aus", 3000); if (castAn) castSend(); };
    bsub.onclick = e => { e.stopPropagation(); setSub(!castSub); poke(); };
    bcast.addEventListener("pointerdown", () => { clearTimeout(castLangT); castLangT = setTimeout(() => { castLang = Date.now(); castLangT = null; if (!document.getElementById("castlog")) castLogAuf(); }, 800); });
    ["pointerup", "pointerleave", "pointercancel"].forEach(n => bcast.addEventListener(n, () => { clearTimeout(castLangT); castLangT = null; }));
    bcast.addEventListener("contextmenu", e => { e.preventDefault(); e.stopPropagation(); castLang = Date.now(); if (!document.getElementById("castlog")) castLogAuf(); });
    bcast.onclick = e => { e.stopPropagation(); poke(); if (Date.now() - castLang < 1000) return; clog("Knopf getippt (" + (castAn ? "beenden" : "verbinden") + ")"); try { if (castAn) cast.stop(); else cast.start(); } catch (err) { castNote("Streamen auf den Fernseher ist auf diesem Gerät nicht möglich."); } };
    // Diashow verlassen (Schließen, Zurück, Seite neu laden): Sitzung beenden – sonst bliebe das letzte Foto auf dem Fernseher stehen und der Chromecast für andere belegt
    addEventListener("pagehide", () => { if (castAn) try { cast.stop(); } catch (err) {} });
    try { const st = JSON.parse(cast.status()); if (st.zustand === "verbunden") castStatus(st); } catch (err) {}
  }
  // Wischen: links/rechts = nächstes/vorheriges Foto; Tippen: linkes Drittel zurück, rechtes Drittel weiter, Mitte zeigt die Bedienelemente
  let tx = null, ty = null;
  addEventListener("touchstart", e => { tx = e.touches[0].clientX; ty = e.touches[0].clientY; }, {passive: true});
  addEventListener("touchend", e => {
    if (tx == null) return;
    const dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty; tx = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > 1.5 * Math.abs(dy)) { swiped = Date.now(); show(dx < 0 ? i + 1 : i - 1); loop(); poke(); }
  }, {passive: true});
  addEventListener("click", e => {
    if (e.target.closest && e.target.closest("#cap a")) return;   // Link zur Tour (öffnet in neuem Tab): kein Weiterschalten
    if (Date.now() - swiped < 500) return;
    const x = e.clientX / innerWidth;
    if (x > 1 / 3 && x < 2 / 3) { poke(); return; }
    show(x < 1 / 3 ? i - 1 : i + 1); loop(); poke();
  });
  // Bildschirm während der Diashow wach halten (wo unterstützt)
  let wl = null; const keepAwake = async () => { try { wl = await navigator.wakeLock.request("screen"); } catch (err) {} };
  keepAwake(); document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") keepAwake(); });
  poke(); show(0); loop();
})();
