/* 3.112.0 Gerätecheck (nur im Entwicklermodus): Seite #/geraetecheck. Misst WebGL, Bildrate in einer 3D-Geländeszene, Gerät, Fehler, Browser, Verbindung und Speicher;
   Ergebnis mit Ampel und „Ergebnis kopieren“ (ohne persönliche Daten). Rechnung: 82-geraetecheck-rechnung.js.
   Test-Haken: window.GC_MESS = {dauerMs: 5000, szene: async () => Bildabstände in ms} (nur Tests ändern ihn). */
window.GC_MESS = window.GC_MESS || {dauerMs: 5000, szene: null};
const GC = {erg: null, text: ""};
const gcAmpelText = {gruen: "In Ordnung", gelb: "Eingeschränkt", rot: "Problem", grau: "Unbekannt"};

/* Eintrag nur mit Entwicklermodus: Verwaltung (Feld unter dem Schalter) und „Mehr“ am Handy; ohne den Modus steht nichts davon da und die Seite zeigt nur den Hinweis. */
function gcEintragHtml() {
  if (!dbgOn()) return "";
  return `<div class="panel" id="gcpanel"><h2>Gerätecheck</h2><p class="mut">Prüft, ob das Handy die 3D-Ansichten schafft: Grafik, Bildrate, Speicher, Fehler. Das Ergebnis lässt sich kopieren und weitergeben.</p>
    <div class="row"><a class="btn alt" href="#/geraetecheck">Gerätecheck öffnen</a></div></div>`;
}
if (typeof MORE !== "undefined" && dbgOn() && !MORE.some(x => x[0] === "geraetecheck")) MORE.push(["geraetecheck", "Gerätecheck"]);
if (typeof MORE_SET !== "undefined" && !MORE_SET.includes("geraetecheck")) MORE_SET.push("geraetecheck");
{
  const a0 = VIEWS.admin;
  if (a0)
    VIEWS.admin = async (...a) => {
      await a0(...a);
      const host = document.querySelector('.atab[data-t="allgemein"] .gbody');
      if (host && dbgOn() && !$("#gcpanel")) host.insertAdjacentHTML("beforeend", gcEintragHtml());
    };
}

function gcWebglInfo() {
  const c = document.createElement("canvas");
  let gl = null, v = 0;
  try {
    gl = c.getContext("webgl2");
    if (gl) v = 2;
    else {
      gl = c.getContext("webgl") || c.getContext("experimental-webgl");
      if (gl) v = 1;
    }
  } catch (e) {}
  if (!gl) return null;
  const dbg = gl.getExtension("WEBGL_debug_renderer_info");
  const r = {
    version: v,
    derivatives: v === 2 || !!gl.getExtension("OES_standard_derivatives"),
    maxTex: gl.getParameter(gl.MAX_TEXTURE_SIZE),
    renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : "",
    anbieter: dbg ? gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL) : "",
  };
  const l = gl.getExtension("WEBGL_lose_context");
  if (l) l.loseContext();
  return r;
}

/* Standardszene: 3D-Gelände aus 96×96 Rasterpunkten, drehende Kamera, Schattierung nach Neigung; je Bild wird ein Pixel gelesen, damit die Grafik wirklich fertig ist.
   Gibt die Abstände der Bilder in ms zurück (null, wenn kein WebGL). Abbruch bei verdeckter Seite. */
function gcSzene(cv, dauerMs) {
  return new Promise(res => {
    const gl = cv.getContext("webgl", {antialias: false, preserveDrawingBuffer: false});
    if (!gl) return res({abstaende: null, verdeckt: false});
    const N = 96, pos = new Float32Array(N * N * 3), idx = [];
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        const x = i / (N - 1) * 2 - 1, z = j / (N - 1) * 2 - 1;
        const h = 0.22 * Math.sin(x * 5) * Math.cos(z * 4) + 0.12 * Math.sin(x * 11 + z * 7) + 0.06 * Math.cos(z * 17);
        pos.set([x, h, z], (j * N + i) * 3);
      }
    for (let j = 0; j < N - 1; j++)
      for (let i = 0; i < N - 1; i++) {
        const a = j * N + i;
        idx.push(a, a + N, a + 1, a + 1, a + N, a + N + 1);
      }
    const vs = "attribute vec3 p;uniform mat4 m;varying vec3 q;void main(){q=p;gl_Position=m*vec4(p,1.);}";
    const fs = "precision mediump float;varying vec3 q;void main(){float s=.5+.5*sin(q.x*40.)*sin(q.z*40.);vec3 c=mix(vec3(.25,.5,.25),vec3(.8,.78,.72),smoothstep(.0,.3,q.y));gl_FragColor=vec4(c*(.6+.4*s)*(.7+q.y),1.);}";
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
    const pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, vs));
    gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(pr);
    gl.useProgram(pr);
    const vb = gl.createBuffer(), ib = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(pr, "p");
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0);
    const um = gl.getUniformLocation(pr, "m");
    gl.enable(gl.DEPTH_TEST);
    gl.viewport(0, 0, cv.width, cv.height);
    const ab = [], t0 = performance.now();
    let last = 0, verdeckt = false;
    const bild = t => {
      if (document.hidden) verdeckt = true;
      if (last) ab.push(t - last);
      last = t;
      const w = (t - t0) / 1000 * 0.6, c = Math.cos(w), s = Math.sin(w), a = cv.width / cv.height;
      const f = 1 / Math.tan(0.5), zn = 0.1, zf = 10, ca = Math.cos(0.9), sa = Math.sin(0.9);
      /* Modell → Sicht: Drehung y (w), dann Neigung x (0.9), dann Abstand 2.6 */
      const R = (x, y, z) => {
        const x1 = c * x + s * z, z1 = -s * x + c * z;
        const y2 = ca * y - sa * z1, z2 = sa * y + ca * z1 - 2.6;
        return [x1 * f / a, y2 * f, (z2 * (zf + zn) + 2 * zf * zn) / (zn - zf), -z2];
      };
      const ex = R(1, 0, 0), ey = R(0, 1, 0), ez = R(0, 0, 1), eo = R(0, 0, 0);
      const mm = new Float32Array([
        ex[0] - eo[0], ex[1] - eo[1], ex[2] - eo[2], ex[3] - eo[3],
        ey[0] - eo[0], ey[1] - eo[1], ey[2] - eo[2], ey[3] - eo[3],
        ez[0] - eo[0], ez[1] - eo[1], ez[2] - eo[2], ez[3] - eo[3],
        eo[0], eo[1], eo[2], eo[3],
      ]);
      gl.uniformMatrix4fv(um, false, mm);
      gl.clearColor(0.7, 0.8, 0.9, 1);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.drawElements(gl.TRIANGLES, idx.length, gl.UNSIGNED_SHORT, 0);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
      if (t - t0 < dauerMs) requestAnimationFrame(bild);
      else res({abstaende: ab, verdeckt});
    };
    requestAnimationFrame(bild);
  });
}

async function gcSammeln(cv, fort) {
  const G = Geraetecheck, ua = navigator.userAgent || "", Z = window.__fz || {anzahl: 0, abgelehnt: 0, ressource: 0, letzte: []};
  const m = {webgl: gcWebglInfo(), ungueltig: false, fps: null};
  fort("Messe die Bildrate …");
  if (typeof GC_MESS.szene === "function") {
    const r = await GC_MESS.szene();
    m.fps = G.bildStat(r.abstaende || r);
    m.ungueltig = !!(r && r.verdeckt);
  } else if (m.webgl) {
    const r = await gcSzene(cv, GC_MESS.dauerMs || 5000);
    m.ungueltig = r.verdeckt;
    m.fps = r.abstaende ? G.bildStat(r.abstaende) : null;
  }
  fort("Prüfe Gerät und Verbindung …");
  m.geraet = {speicherGB: navigator.deviceMemory || null, kerne: navigator.hardwareConcurrency || null, breite: screen.width, hoehe: screen.height, dpr: window.devicePixelRatio || 1};
  let appZ = null;
  try {
    const A = typeof recApp === "function" ? recApp() : null;
    if (A && A.logText) appZ = String(A.logText() || "").split("\n").filter(l => /fehler|error|exception|abgest/i.test(l)).length;
  } catch (e) {}
  m.fehler = {anzahl: Z.anzahl, abgelehnt: Z.abgelehnt, ressource: Z.ressource, appZeilen: appZ, serverZeilen: null};
  m.browser = {ua};
  m.online = navigator.onLine !== false;
  let ping = null, ver = "";
  try {
    const t = performance.now();
    const r = await fetch("/api/version", {cache: "no-store"});
    ping = performance.now() - t;
    ver = ((await r.json()) || {}).version || "";
  } catch (e) {}
  m.pingMs = ping;
  try {
    m.speicher = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate().then(e => ({quota: e.quota, belegt: e.usage})) : null;
  } catch (e) {
    m.speicher = null;
  }
  let handy = G.handyAusUa(ua);
  try {
    const A = typeof recApp === "function" ? recApp() : null;
    if (A && A.diagnose) {
      const d = JSON.parse(A.diagnose());
      const dv = typeof d.device === "string" ? d.device : d.device && (d.device.model || d.device.name);
      if (dv) handy = String(dv).slice(0, 50) + (d.android ? " (Android " + d.android + ")" : "");
    }
  } catch (e) {}
  return {m, ctx: {version: ((/^\d+\.\d+\.\d+/.exec(ver) || [])[0]) || (typeof SL_APPV !== "undefined" ? SL_APPV : ""), handy, zeit: new Date(), fehlerTexte: (Z.letzte || []).map(x => x.text)}};
}

function gcZeigen(erg, ctx) {
  GC.erg = erg;
  GC.text = Geraetecheck.bericht(erg, ctx);
  const zeilen = erg.zeilen.map(z => `<div class="gczeile" data-s="${esc(z.s)}"><span class="gcl" data-s="${esc(z.s)}">${esc(gcAmpelText[z.s])}</span><div><b>${esc(z.titel)}</b><div data-notr>${esc(z.wert)}</div>${z.hinweis ? `<div class="mut">${esc(z.hinweis)}</div>` : ""}</div></div>`).join("");
  $("#gcres").innerHTML = `<div class="gcgesamt" data-s="${esc(erg.gesamt)}" role="status"><span class="gcl" data-s="${esc(erg.gesamt)}">${esc(gcAmpelText[erg.gesamt])}</span> Gesamtergebnis</div>${zeilen}
    <div class="row"><button type="button" class="btn" id="gccopy">Ergebnis kopieren</button><span class="ok" id="gcok" role="status" aria-live="polite"></span></div>
    <textarea id="gctext" class="gctext" readonly rows="10" aria-label="Ergebnis als Text"></textarea>`;
  $("#gctext").value = GC.text;
  $("#gccopy").onclick = async () => {
    let ok = false;
    try {
      await navigator.clipboard.writeText(GC.text);
      ok = true;
    } catch (e) {
      const t = $("#gctext");
      t.focus();
      t.select();
      try {
        ok = document.execCommand("copy");
      } catch (e2) {}
    }
    $("#gcok").textContent = ok ? "Kopiert" : "Text markiert, bitte kopieren";
  };
}

VIEWS.geraetecheck = async () => {
  if (!dbgOn()) {
    $("#main").innerHTML = `<div class="empty"><h2>Nur im Entwicklermodus</h2><p class="mut">Den Gerätecheck schaltest du unter Verwaltung → Allgemein → Entwicklermodus ein.</p><a class="btn" href="#/admin">Zur Verwaltung</a></div>`;
    return;
  }
  $("#main").innerHTML = `<div class="inner"><div class="panel"><h2>Gerätecheck</h2>
    <p class="mut">Misst in etwa 5 Sekunden, ob dieses Gerät die 3D-Ansichten schafft. Bitte die Seite währenddessen im Vordergrund lassen. Im Ergebnis stehen keine Namen, Orte oder Serveradressen.</p>
    <div class="row"><button type="button" class="btn" id="gcgo">Prüfen</button><span class="mut" id="gcst" role="status" aria-live="polite"></span></div>
    <canvas id="gccv" class="gccv" width="320" height="200" aria-hidden="true" hidden></canvas></div>
    <div class="panel" id="gcres" hidden></div></div>`;
  $("#gcgo").onclick = async () => {
    const b = $("#gcgo"), cv = $("#gccv");
    b.disabled = true;
    $("#gcres").hidden = true;
    cv.hidden = false;
    try {
      const {m, ctx} = await gcSammeln(cv, t => ($("#gcst").textContent = t));
      gcZeigen(Geraetecheck.bewerte(m), ctx);
      $("#gcres").hidden = false;
      $("#gcst").textContent = "Fertig";
    } catch (e) {
      $("#gcst").textContent = "Der Check ist fehlgeschlagen";
    }
    cv.hidden = true;
    b.disabled = false;
  };
};
