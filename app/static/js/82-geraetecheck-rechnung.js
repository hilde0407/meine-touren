/* 3.112.0 Gerätecheck: reine Rechnung (ohne DOM, in Node testbar) – window.Geraetecheck
   Eingabe von bewerte(m): m = {
     webgl:  {version: 0|1|2, derivatives: bool, maxTex: Zahl, renderer: Text, anbieter: Text} | null,
     fps:    {n, medianMs, p95Ms} | null           (aus bildStat), ungueltig: true wenn die Seite verdeckt war,
     geraet: {speicherGB, kerne, breite, hoehe, dpr},
     fehler: {anzahl, abgelehnt, ressource, appZeilen, serverZeilen},   (Zähler seit dem Start; appZeilen/serverZeilen = null, wenn unbekannt)
     browser: {ua},  online: bool,  pingMs: Zahl|null,
     speicher: {quota, belegt} | null }
   Ausgabe: {zeilen:[{k, titel, wert, s: "gruen"|"gelb"|"rot"|"grau", hinweis}], gesamt: "gruen"|"gelb"|"rot"}
   Es kommen keine Namen, Orte, Tournamen oder Serveradressen vor. */
(function (root) {
  "use strict";
  const S = {GRUEN: "gruen", GELB: "gelb", ROT: "rot", GRAU: "grau"};
  const WORT = {gruen: "In Ordnung", gelb: "Eingeschränkt", rot: "Problem", grau: "Unbekannt"};
  const SCHLECHT = {gruen: 0, grau: 0, gelb: 1, rot: 2};

  function perzentil(werte, p) {
    const a = (werte || []).filter(x => typeof x === "number" && isFinite(x)).sort((x, y) => x - y);
    if (!a.length) return null;
    const pos = (a.length - 1) * p, lo = Math.floor(pos), hi = Math.ceil(pos);
    return a[lo] + (a[hi] - a[lo]) * (pos - lo);
  }
  const median = w => perzentil(w, 0.5);

  /* Bildabstände (ms) → {n, medianMs, p95Ms, medianFps, p5Fps}. Die ersten 3 Bilder und Ausreißer über 1 s (Tabwechsel) zählen nicht. */
  function bildStat(abstaendeMs) {
    const a = (abstaendeMs || []).slice(3).filter(x => x > 0 && x < 1000);
    if (a.length < 5) return null;
    const m = median(a), p95 = perzentil(a, 0.95);
    return {n: a.length, medianMs: m, p95Ms: p95, medianFps: 1000 / m, p5Fps: 1000 / p95};
  }

  function browserAusUa(ua) {
    ua = String(ua || "");
    let m;
    if ((m = /\b(?:Edg|EdgA|EdgiOS)\/(\d+)/.exec(ua))) return {name: "Edge", major: +m[1], art: "chromium"};
    if ((m = /\b(?:OPR|Opera)\/(\d+)/.exec(ua))) return {name: "Opera", major: +m[1], art: "chromium"};
    if ((m = /\b(?:Firefox|FxiOS)\/(\d+)/.exec(ua))) return {name: "Firefox", major: +m[1], art: "firefox"};
    if ((m = /(?:Chrome|CriOS)\/(\d+)/.exec(ua))) return {name: /; wv\)/.test(ua) || /Version\/\d/.test(ua) && /Android/.test(ua) ? "WebView (Chromium)" : "Chrome", major: +m[1], art: "chromium"};
    if ((m = /Version\/(\d+)[^]*Safari/.exec(ua))) return {name: "Safari", major: +m[1], art: "safari"};
    return {name: "unbekannt", major: 0, art: "?"};
  }

  /* Gerätename aus dem User-Agent („Android 13; Pixel 7“); sonst Betriebssystem. */
  function handyAusUa(ua) {
    ua = String(ua || "");
    let m = /Android\s[\d.]+;\s*([^;)]+?)(?:\sBuild\/[^;)]*)?[;)]/.exec(ua);
    if (m) return m[1].trim().slice(0, 40) + " (Android " + (/Android\s([\d.]+)/.exec(ua) || [])[1] + ")";
    if (/iPhone|iPad/.test(ua)) return /iPad/.test(ua) ? "iPad" : "iPhone";
    if (/Windows/.test(ua)) return "Windows-Computer";
    if (/Macintosh/.test(ua)) return "Mac";
    if (/Linux/.test(ua)) return "Linux-Computer";
    return "unbekannt";
  }

  /* Fehlertext ohne Adressen, Zahlenfolgen mit Namen oder lange Texte */
  function kuerzeFehler(t) {
    return String(t == null ? "" : t)
      .replace(/https?:\/\/[^\s)'"]+/g, u => u.replace(/[?#].*$/, "").split("/").pop() || "Adresse")
      .replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "(E-Mail)")
      .replace(/\s+/g, " ").trim().slice(0, 120);
  }

  const fmtMB = b => (b >= 1e9 ? (b / 1e9).toFixed(1).replace(".", ",") + " GB" : Math.round(b / 1e6) + " MB");
  const zahl = (x, d) => (x == null || !isFinite(x) ? "–" : x.toFixed(d || 0).replace(".", ","));

  function zWebgl(w) {
    if (!w || !w.version) return {k: "webgl", titel: "3D-Grafik (WebGL)", wert: "nicht verfügbar", s: S.ROT, hinweis: "Die 3D-Ansichten laufen nur in der einfachen Ansicht."};
    const teile = ["WebGL " + w.version];
    let s = S.GRUEN, h = "";
    const schwach = f => (s === S.ROT ? s : f);
    if (!w.derivatives) { s = S.GELB; h = "Erweiterung OES_standard_derivatives fehlt: Höhenlinien und Schattierung der 3D-Karte fallen weg."; teile.push("ohne Ableitungen"); }
    if (w.maxTex) {
      teile.push("Textur " + w.maxTex + " px");
      if (w.maxTex < 2048) { s = S.ROT; h = "Texturen unter 2048 px: das Gelände wird nicht dargestellt."; }
      else if (w.maxTex < 4096) { s = schwach(S.GELB); h = h || "Kleine Texturgröße: Geländebilder werden verkleinert."; }
    }
    if (/swiftshader|llvmpipe|software|softpipe|basic render/i.test((w.renderer || "") + " " + (w.anbieter || ""))) { s = schwach(S.GELB); h = h || "Softwaregrafik: die 3D-Ansichten laufen langsam."; teile.push("Software"); }
    if (w.renderer) teile.push(String(w.renderer).slice(0, 60));
    return {k: "webgl", titel: "3D-Grafik (WebGL)", wert: teile.join(" · "), s, hinweis: h};
  }

  function zFps(f, ungueltig) {
    if (ungueltig) return {k: "fps", titel: "Bildrate (3D-Test)", wert: "nicht gemessen", s: S.GRAU, hinweis: "Die Seite war während des Tests nicht sichtbar. Bitte wiederholen und im Vordergrund lassen."};
    if (!f) return {k: "fps", titel: "Bildrate (3D-Test)", wert: "nicht gemessen", s: S.GRAU, hinweis: ""};
    const med = f.medianFps != null ? f.medianFps : 1000 / f.medianMs, p5 = f.p5Fps != null ? f.p5Fps : 1000 / f.p95Ms;
    let s = S.ROT;
    if (med >= 40 && p5 >= 20) s = S.GRUEN; else if (med >= 24 && p5 >= 12) s = S.GELB;
    const h = s === S.GRUEN ? "" : s === S.GELB ? "Die 3D-Ansichten ruckeln zeitweise." : "Die 3D-Ansichten laufen zu langsam; die einfache Ansicht ist besser.";
    return {k: "fps", titel: "Bildrate (3D-Test)", wert: zahl(med) + " Bilder/s im Mittel · " + zahl(p5) + " Bilder/s in den schwächsten 5 %", s, hinweis: h};
  }

  function zGeraet(g) {
    g = g || {};
    const teile = [];
    let s = S.GRUEN, h = "";
    const arg = x => { if (x === S.ROT || (x === S.GELB && s === S.GRUEN)) s = x; };
    if (g.speicherGB != null) {
      teile.push("RAM ≥ " + String(g.speicherGB).replace(".", ",") + " GB");
      if (g.speicherGB <= 1) { arg(S.ROT); h = "Sehr wenig Arbeitsspeicher."; }
      else if (g.speicherGB <= 2) { arg(S.GELB); h = "Wenig Arbeitsspeicher."; }
    } else teile.push("RAM unbekannt");
    if (g.kerne) {
      teile.push(g.kerne + " Kerne");
      if (g.kerne <= 2) { arg(S.GELB); h = h || "Wenige Prozessorkerne."; }
    }
    if (g.breite && g.hoehe) teile.push(g.breite + "×" + g.hoehe + " px");
    if (g.dpr) teile.push("Dichte " + String(Math.round(g.dpr * 100) / 100).replace(".", ","));
    return {k: "geraet", titel: "Gerät", wert: teile.join(" · "), s, hinweis: h};
  }

  function zFehler(f) {
    f = f || {};
    const n = (f.anzahl || 0) + (f.abgelehnt || 0);
    const teile = [n + " Skriptfehler"];
    if (f.ressource) teile.push(f.ressource + " nicht ladbar");
    if (f.appZeilen != null) teile.push(f.appZeilen + " Fehlerzeilen im App-Protokoll");
    if (f.serverZeilen != null) teile.push(f.serverZeilen + " im Server-Protokoll");
    const mehr = (f.appZeilen || 0) + (f.serverZeilen || 0);
    let s = n === 0 ? S.GRUEN : n < 5 ? S.GELB : S.ROT;
    if (s === S.GRUEN && mehr > 0) s = S.GELB;
    return {k: "fehler", titel: "Fehler seit dem Start", wert: teile.join(" · "), s, hinweis: s === S.GRUEN ? "" : "Es sind Fehler aufgetreten; siehe Protokoll."};
  }

  function zBrowser(b) {
    const x = browserAusUa((b || {}).ua);
    if (!x.major) return {k: "browser", titel: "Browser / WebView", wert: "unbekannt", s: S.GRAU, hinweis: ""};
    const gr = x.art === "safari" ? [16, 14] : [110, 90];
    const s = x.major >= gr[0] ? S.GRUEN : x.major >= gr[1] ? S.GELB : S.ROT;
    return {k: "browser", titel: "Browser / WebView", wert: x.name + " " + x.major, s, hinweis: s === S.GRUEN ? "" : "Veraltet: bitte WebView bzw. Browser aktualisieren."};
  }

  function zNetz(online, ping) {
    if (online === false) return {k: "netz", titel: "Verbindung", wert: "offline", s: S.GELB, hinweis: "Ohne Verbindung fehlen Karten, Wetter und Server."};
    if (ping == null) return {k: "netz", titel: "Verbindung", wert: online ? "online · Server nicht erreicht" : "unbekannt", s: online ? S.ROT : S.GRAU, hinweis: online ? "Der Server hat nicht geantwortet." : ""};
    const s = ping <= 800 ? S.GRUEN : ping <= 2500 ? S.GELB : S.ROT;
    return {k: "netz", titel: "Verbindung", wert: "online · Server " + Math.round(ping) + " ms", s, hinweis: s === S.GRUEN ? "" : "Langsame Verbindung zum Server."};
  }

  function zSpeicher(sp) {
    if (!sp || !sp.quota) return {k: "speicher", titel: "Speicherplatz", wert: "unbekannt", s: S.GRAU, hinweis: ""};
    const frei = Math.max(0, sp.quota - (sp.belegt || 0));
    const s = frei < 50e6 ? S.ROT : frei < 300e6 ? S.GELB : S.GRUEN;
    return {k: "speicher", titel: "Speicherplatz", wert: fmtMB(sp.belegt || 0) + " belegt · " + fmtMB(frei) + " frei", s, hinweis: s === S.GRUEN ? "" : "Wenig freier Platz für Offline-Karten und Aufzeichnungen."};
  }

  function bewerte(m) {
    m = m || {};
    const zeilen = [zWebgl(m.webgl), zFps(m.fps, m.ungueltig), zGeraet(m.geraet), zFehler(m.fehler), zBrowser(m.browser), zNetz(m.online, m.pingMs), zSpeicher(m.speicher)];
    let g = S.GRUEN;
    zeilen.forEach(z => { if (SCHLECHT[z.s] > SCHLECHT[g]) g = z.s; });
    return {zeilen, gesamt: g};
  }

  /* Text zum Kopieren; kein Name, kein Ort, keine Serveradresse. ctx = {version, handy, zeit: Date|null, fehlerTexte: []} */
  function bericht(erg, ctx) {
    ctx = ctx || {};
    const z = ctx.zeit instanceof Date ? ctx.zeit : null;
    const L = ["Gerätecheck Meine Touren", "App: " + (ctx.version || "unbekannt"), "Handy: " + (ctx.handy || "unbekannt")];
    if (z) L.push("Zeit: " + z.toISOString().slice(0, 16).replace("T", " ") + " UTC");
    L.push("Gesamt: " + WORT[erg.gesamt] + " (" + erg.gesamt + ")", "");
    erg.zeilen.forEach(r => L.push("[" + WORT[r.s] + "] " + r.titel + ": " + r.wert + (r.hinweis ? " – " + r.hinweis : "")));
    const ft = (ctx.fehlerTexte || []).map(kuerzeFehler).filter(Boolean).slice(-5);
    if (ft.length) { L.push("", "Letzte Fehler:"); ft.forEach(t => L.push("- " + t)); }
    return L.join("\n");
  }

  root.Geraetecheck = {S, WORT, perzentil, median, bildStat, browserAusUa, handyAusUa, kuerzeFehler, bewerte, bericht, fmtMB};
})(typeof window !== "undefined" ? window : globalThis);
