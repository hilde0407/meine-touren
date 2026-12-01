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
  let castAn = false, castSend = () => {};   // 3.81.0: Fernseher verbunden (siehe Abschnitt „Auf Fernseher streamen“ weiter unten)
  // 3.79.0 Zufalls-Diashow: endlos, ohne Wiederholung bis alle gezeigt sind; danach neu gemischt (hat der Server mehr Fotos als die 1500 der Abfrage, kommt eine frische Zufallsauswahl)
  const rnd = !!q.get("random"), mix = a => { for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
  let more = null;
  const prefetch = () => { if (rnd && !more && list.length >= 1500) fetch("/api/photos?" + u).then(r => r.json()).then(l => { const seen = new Set(list.map(p => p.id)); more = l.filter(p => !seen.has(p.id)); if (more.length < 3) more = null; }).catch(() => {}); };
  const wrap = () => { const last = list[list.length - 1]; if (more) { list = more; more = null; } else mix(list); if (list.length > 1 && list[0].id === last.id) list.push(list.shift()); };
  const show = n => { if (rnd && n >= list.length && list.length > 1) { wrap(); n = 0; } if (rnd && n === list.length - 4) prefetch(); i = (n + list.length) % list.length; document.getElementById("prog").firstChild.style.width = ((i + 1) / list.length * 100) + "%"; const p = list[i], el = document.getElementById(cur === "a" ? "b" : "a"), old = document.getElementById(cur);
    const img = new Image(); img.onload = () => { el.style.backgroundImage = `url(${img.src})`; el.classList.add("on"); old.classList.remove("on"); cur = cur === "a" ? "b" : "a"; };
    img.src = pic(p);
    document.getElementById("cap").innerHTML = (p.tour_name ? `<b>${p.tour_id ? `<a href="/#/tour/${encodeURIComponent(p.tour_id)}" target="_blank" rel="noopener" title="Tour öffnen">` : ""}${p.tour_name.replace(/</g, "&lt;")}${p.tour_id ? "</a>" : ""}</b>` : "") + fmtDatum(p.taken_ts, {zeit: true}) + `  (${i + 1}/${list.length})`;
    const nx = new Image(); nx.src = pic(list[(i + 1) % list.length]);
    if (castAn) castSend(); };
  const setPP = () => { const b = document.getElementById("bpp"), t = paused ? "Abspielen" : "Pause"; b.innerHTML = ico(paused ? "play" : "pause"); b.title = t; b.setAttribute("aria-label", t); };
  const loop = () => { clearTimeout(timer); if (!paused) timer = setTimeout(() => { show(i + 1); loop(); }, sec); };
  addEventListener("keydown", e => { if (e.key === " ") { e.preventDefault(); paused = !paused; setPP(); loop(); } else if (e.key === "ArrowRight") { show(i + 1); loop(); } else if (e.key === "ArrowLeft") { show(i - 1); loop(); } else if (e.key.toLowerCase() === "f") toggleFs(); });
  // Bedienelemente (auch für Touchgeräte): Vollbild, Pause, Schließen; blenden sich nach 3 s aus
  const ctl = document.getElementById("ctl"), de = document.documentElement;
  let hideT, swiped = 0;
  const poke = () => { ctl.classList.remove("off"); clearTimeout(hideT); hideT = setTimeout(() => ctl.classList.add("off"), 3000); };
  const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement;
  const canFs = !!(de.requestFullscreen || de.webkitRequestFullscreen);
  const setFs = () => { const b = document.getElementById("bfs"), t = fsEl() ? "Vollbild beenden" : "Vollbild"; b.innerHTML = ico(fsEl() ? "fsx" : "fs"); b.title = t; b.setAttribute("aria-label", t); };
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
  const CAST_SDK = "https://www.gstatic.com/cv/js/sender/v1/cast_sender.js?loadCastFramework=1";
  const castWebHostOk = url => {   // gleiche Regel wie in der App: nie localhost, Tailscale (100.64–127.x, .ts.net) oder 169.254.x
    let h = ""; try { h = new URL(url).hostname.toLowerCase(); } catch (err) { return false; }
    if (!h || h === "localhost" || h === "[::1]" || h.endsWith(".ts.net") || /^127\./.test(h) || /^169\.254\./.test(h)) return false;
    const m = /^100\.(\d+)\./.exec(h); return !(m && +m[1] >= 64 && +m[1] <= 127);
  };
  const castWeb = (() => {
    let laden = null, ctx = null, sess = null, geraet = "", laeuft = false, wartend = null;
    const ev = d => dispatchEvent(new CustomEvent("mtcast", {detail: d}));
    const sdk = () => laden || (laden = new Promise((ok, fail) => {
      const t = setTimeout(() => fail(new Error("zeit")), 20000);
      window.__onGCastApiAvailable = av => { clearTimeout(t); av ? ok() : fail(new Error("sdk")); };
      const sc = document.createElement("script"); sc.src = CAST_SDK; sc.onerror = () => { clearTimeout(t); fail(new Error("laden")); }; document.head.appendChild(sc);
    }).catch(err => { laden = null; throw err; }));
    const grund = e => String((e && (e.code || e.message)) || e || "").replace(/[^A-Za-z0-9_$]/g, "").slice(0, 60);
    const bereit = () => {
      if (ctx) return;
      ctx = window.cast.framework.CastContext.getInstance();
      ctx.setOptions({receiverApplicationId: chrome.cast.media.DEFAULT_MEDIA_RECEIVER_APP_ID, autoJoinPolicy: chrome.cast.AutoJoinPolicy.ORIGIN_SCOPED});
      const T = window.cast.framework.SessionState;
      ctx.addEventListener(window.cast.framework.CastContextEventType.SESSION_STATE_CHANGED, e => {
        if (e.sessionState === T.SESSION_STARTED || e.sessionState === T.SESSION_RESUMED) verbunden(e.session || ctx.getCurrentSession());
        else if (e.sessionState === T.SESSION_START_FAILED) { sess = null; ev({zustand: "fehler", fehler: "verbinden", detail: grund(e.errorCode)}); }
        else if (e.sessionState === T.SESSION_ENDED && sess) { sess = null; geraet = ""; ev({zustand: "aus"}); }
      });
    };
    const verbunden = s => {
      if (!s || s === sess) return;
      const g = (s.getCastDevice && s.getCastDevice()) || (s.getSessionObj && (s.getSessionObj() || {}).receiver) || {}, caps = g.capabilities;
      if (Array.isArray(caps) && caps.length && !caps.includes("video_out")) {   // Lautsprecher/Audio-Gruppe: nur Geräte mit Bildschirm (ohne Angabe wird nichts blockiert)
        sess = null; try { ctx.endCurrentSession(true); } catch (err) {} ev({zustand: "fehler", fehler: "kein-bildschirm"}); return;
      }
      sess = s; geraet = String(g.friendlyName || ""); ev({zustand: "verbunden", geraet, fehler: ""});
    };
    const lade = async j => {
      laeuft = true; let code = "";
      try {
        const mi = new chrome.cast.media.MediaInfo(j.url, "image/jpeg"); mi.streamType = chrome.cast.media.StreamType.NONE;
        const md = new chrome.cast.media.PhotoMediaMetadata(); if (j.titel) md.title = j.titel; mi.metadata = md;
        const lr = new chrome.cast.media.LoadRequest(mi); lr.autoplay = true;
        code = (await sess.loadMedia(lr)) || "";
      } catch (err) { code = grund(err) || "laden"; }
      laeuft = false;
      if (wartend) { const n = wartend; wartend = null; if (sess) lade(n); return; }   // schnelles Weiterschalten: nur das letzte Foto wird noch geschickt, ohne Fehler für das übersprungene
      if (code && sess) ev({zustand: "verbunden", geraet, fehler: "laden", detail: code});
    };
    return {
      verfuegbar: () => !!(window.isSecureContext && typeof PresentationRequest !== "undefined" && /(Chrome|Chromium|Edg)\//.test(navigator.userAgent) && !/CriOS/.test(navigator.userAgent)),
      status: () => JSON.stringify(sess ? {zustand: "verbunden", geraet} : {zustand: "aus"}),
      start() {
        ev({zustand: "verbinde"});
        sdk().then(async () => {
          bereit();
          const cur = ctx.getCurrentSession(); if (cur) { verbunden(cur); return; }
          const code = await ctx.requestSession();
          if (code === "cancel") { ev({zustand: "aus"}); return; }
          if (code) { ev({zustand: "fehler", fehler: "verbinden", detail: grund(code)}); return; }
          verbunden(ctx.getCurrentSession());
        }).catch(err => ev({zustand: "fehler", fehler: "nicht-moeglich", detail: grund(err)}));
      },
      senden(url, titel) {
        if (!sess) return "nicht-verbunden";
        if (!castWebHostOk(url)) return "adresse:";
        const j = {url, titel};
        if (laeuft) wartend = j; else lade(j);
        return "ok";
      },
      stop() { const war = !!sess; sess = null; geraet = ""; wartend = null; try { ctx && ctx.endCurrentSession(true); } catch (err) {} if (war) ev({zustand: "aus"}); }
    };
  })();
  const cast = window.MTCast || castWeb, bcast = document.getElementById("bcast"), castb = document.getElementById("castb");
  let castOk = false; try { castOk = !!(cast && cast.verfuegbar()); } catch (err) {}
  if (castOk) {
    let castGeraet = "", castBusy = false, castSeq = 0, castMsgT = 0; const castCache = {};
    const castUi = z => {
      const t = z === "verbunden" ? `Streamen beenden${castGeraet ? " (" + castGeraet + ")" : ""}` : z === "verbinde" ? "Verbinde mit dem Fernseher …" : "Auf Fernseher streamen";
      bcast.title = t; bcast.setAttribute("aria-label", t); bcast.setAttribute("aria-pressed", castAn ? "true" : "false");
      castb.textContent = z === "verbunden" ? (castGeraet ? `Fernseher: ${castGeraet}` : "Fernseher") : z === "verbinde" ? "Verbinde mit dem Fernseher …" : ""; castb.style.display = z === "verbunden" || z === "verbinde" ? "" : "none";
    };
    const castNote = (txt, ms) => { fsh.textContent = txt; fsh.style.display = "block"; setTimeout(() => { if (fsh.textContent === txt) fsh.style.display = "none"; }, ms || 7000); };
    // Der Fernseher lädt die Fotos selbst vom Server, und zwar unter der Heimnetz-Adresse, die der Server liefert (3.82.1; unabhängig von der Adresse, mit der die App verbunden ist).
    // Nicht erreichbar -> verständliche Meldung mit dieser Adresse, höchstens alle 20 s
    let castBasis = "", castOhneBasis = false;
    // 3.82.2: mit dem Code der App („S2100/E905/…“: Status-Code, Fehlercode des Empfängers, Grund), damit die Ursache sichtbar ist; nur harmlose Zeichen
    const castFehler = detail => {
      if (Date.now() - castMsgT < 20000) return; castMsgT = Date.now();
      const code = String(detail || "").replace(/[^A-Za-z0-9_$.:\/-]/g, "").slice(0, 60), adr = castBasis || location.origin;
      castNote(castOhneBasis ? "Für den Fernseher konnte keine Heimnetz-Adresse des Servers ermittelt werden. Trage sie in der Verwaltung ein (Handy & App → Fernseher)."
        : code ? `Der Fernseher erreicht den Server unter ${adr} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse. (Code: ${code})`
        : `Der Fernseher erreicht den Server unter ${adr} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse.`, 12000);
    };
    const castUrl = async idx => {
      const jetzt = Date.now() / 1000, id = list[idx].id, c = castCache[id];
      if (c && c.exp - jetzt > 600) return c.url;
      const ids = []; for (let k = 0; k < 10; k++) { const x = list[(idx + k) % list.length].id; if (!ids.includes(x)) ids.push(x); }
      const r = await fetch("/api/cast/urls", {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify({ids})});
      if (!r.ok) throw new Error(r.status);
      const j = await r.json();
      castBasis = String(j.basis || ""); castOhneBasis = !castBasis;
      // der App die Heimnetz-Adresse nennen (sie nimmt nur private Adressen bzw. die in der Verwaltung eingestellte an); ältere Apps kennen basis() nicht und nehmen die Server-Adresse
      if (typeof cast.basis === "function") { try { cast.basis(castBasis, String(j.basis_quelle || "")); } catch (err) {} }
      const vorn = castBasis || location.origin;
      Object.keys(j.urls || {}).forEach(k => { castCache[k] = {url: vorn + j.urls[k], exp: j.exp}; });
      return (castCache[id] || {}).url || null;
    };
    castSend = async () => {
      if (i < 0) return;      // noch kein Foto gewählt (Start): show(0) schickt das erste Foto selbst
      const mein = ++castSeq, idx = i, p = list[idx];
      let url = null;
      try { url = await castUrl(idx); } catch (err) { castNote("Foto für den Fernseher konnte nicht vorbereitet werden: " + err.message, 4000); return; }
      if (mein !== castSeq || !castAn || !url) return;
      let r = ""; try { r = String(cast.senden(url, p.tour_name || "")); } catch (err) { r = "nicht-verfuegbar"; }
      if (r.startsWith("adresse:")) castFehler();
      else if (r === "nicht-verbunden") { castAn = false; castUi("aus"); }
    };
    const castStatus = d => {
      const z = d.zustand || "aus";
      if (z === "verbunden") {
        const neu = !castAn; castAn = true; castGeraet = d.geraet || ""; castUi("verbunden");
        if (d.fehler === "laden" || d.fehler === "adresse") castFehler(d.detail);
        else if (neu) { castNote(castGeraet ? `Läuft auf dem Fernseher: ${castGeraet}` : "Läuft auf dem Fernseher", 4000); castSend(); }
      } else if (z === "verbinde") castUi("verbinde");
      else if (z === "fehler") {
        castAn = false; castUi("aus");
        // 3.81.3: bei „nicht möglich“ der Grund aus der App (nur Klassenname der Ausnahme, keine Daten) als Zusatz – zum Weitersagen bei Problemen
        const grund = String(d.detail || "").replace(/[^A-Za-z0-9_$]/g, "").slice(0, 60);
        castNote(d.fehler === "kein-bildschirm" ? "Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher." : d.fehler === "verbinden" ? "Verbindung zum Fernseher fehlgeschlagen" : grund ? `Streamen auf den Fernseher ist auf diesem Gerät nicht möglich. (Grund: ${grund})` : "Streamen auf den Fernseher ist auf diesem Gerät nicht möglich.");
      } else { const war = castAn; castAn = false; castSeq++; castGeraet = ""; castUi("aus"); if (war) castNote("Fernseher getrennt", 4000); }
    };
    addEventListener("mtcast", e => castStatus((e && e.detail) || {}));
    bcast.style.display = "";
    bcast.onclick = e => { e.stopPropagation(); poke(); try { if (castAn) cast.stop(); else cast.start(); } catch (err) { castNote("Streamen auf den Fernseher ist auf diesem Gerät nicht möglich."); } };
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
