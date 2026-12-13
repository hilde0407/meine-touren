/* =====================  3.108.0 Skifahrer als gezeichnetes 3D-Symbol (Figur für den Kino-Modus der Ski-Ansicht)  =====================
   Gleiche Schnittstelle wie die Gleitschirm-Figur (js/74-gleitschirm-figur.js): draw(ctx, proj, look, bank, k) mit hooks.figur = SkiFigur.hook. Kleine geometrische Figur: rote Jacke, Helm mit Skibrille,
   Skier, Stöcke; neigt sich in Kurven (bank in rad, rechts positiv). Koordinaten der Figur: [rechts, vorn, oben] in Metern, Ursprung zwischen den Skiern auf dem Schnee.
   Größe: groesse = 1,8 m; die Ansicht skaliert so, dass die Figur auch aus der Ferne etwa 60 Bildpunkte hoch bleibt (ziel). Reine Geometrie ohne Browser-Abhängigkeit: unter Node prüfbar. */
;(function (root) {
  'use strict'
  const DEF = { jacke: '#d62828', hose: '#1d2a44', helm: '#f3f4f6', ski: '#23262d' }
  const isHex = (c) => /^#[0-9a-f]{6}$/i.test(String(c || ''))
  /** Angaben prüfen und ergänzen: { jacke, hose, helm, ski } */
  function look(o) {
    o = o || {}
    const r = {}
    for (const k of Object.keys(DEF)) r[k] = isHex(o[k]) ? o[k] : DEF[k]
    return r
  }
  /** Farbe abdunkeln (k < 1) */
  function shade(hex, k) {
    const n = parseInt(hex.slice(1), 16), f = (v) => Math.max(0, Math.min(255, Math.round(v * k)))
    return 'rgb(' + f(n >> 16) + ',' + f((n >> 8) & 255) + ',' + f(n & 255) + ')'
  }
  /** Schräglage: Drehung um die Fahrtrichtung durch den Ursprung (rechts positiv: der Körper neigt sich nach rechts) */
  const roll = (p, b) => { const cs = Math.cos(b), sn = Math.sin(b); return [p[0] * cs + p[2] * sn, p[1], -p[0] * sn + p[2] * cs] }

  /**
   * Teile der Figur: { look, prims: [{ t: 'poly' | 'line' | 'dot', pts | a, b | p, w (m) | r (m), col, edge }], schatten: Umriss auf dem Boden, kopf, hoehe (m, ohne Skalierung) }.
   * o: Aussehen, bank: Schräglage in rad (die Figur neigt sich höchstens 0,7 rad), k: Größenfaktor.
   */
  function parts(o, bank, k) {
    const L = look(o), sc = k || 1, b = Math.max(-0.7, Math.min(0.7, bank || 0)) * 0.9, hk = Math.max(0, Math.min(1, +(o && o.hocke) || 0)), lp = (a, c) => a + (c - a) * hk // Hocke 0 (aufrecht) … 1 (tief, Arme angelegt)
    const T = (p) => { const q = roll(p, b); return [q[0] * sc, q[1] * sc, q[2] * sc] }
    const P = []
    const sx = (x) => [x, 1]
    // Skier: schmale Streifen, vorn leicht aufgebogen
    for (const x of [-0.16, 0.16]) {
      const h = 0.045
      P.push({ t: 'poly', col: L.ski, edge: 'rgba(255,255,255,.55)', pts: [T([x - h, -0.78, 0.02]), T([x + h, -0.78, 0.02]), T([x + h, 0.5, 0.03]), T([x + h * 0.7, 1.0, 0.13]), T([x - h * 0.7, 1.0, 0.13]), T([x - h, 0.5, 0.03])] })
    }
    // Beine (Hose), Knie nach vorn gebeugt; Stiefel
    const hz = lp(0.92, 0.66), hip = [[-0.13, lp(-0.1, -0.2), hz], [0.13, lp(-0.1, -0.2), hz]], kn = [lp(0.3, 0.46), lp(0.55, 0.46)], knee = [[-0.17, kn[0], kn[1]], [0.17, kn[0], kn[1]]], ank = [[-0.16, 0.0, 0.2], [0.16, 0.0, 0.2]]
    for (let i = 0; i < 2; i++) {
      P.push({ t: 'line', a: T(ank[i]), b: T(knee[i]), w: 0.14 * sc, col: L.hose })
      P.push({ t: 'line', a: T(knee[i]), b: T(hip[i]), w: 0.17 * sc, col: L.hose })
      P.push({ t: 'line', a: T([ank[i][0], 0.0, 0.04]), b: T(ank[i]), w: 0.15 * sc, col: '#15171c' })
    }
    // Rumpf: Jacke (Rechteck von den Schultern zur Hüfte), nach vorn geneigt
    const sy = lp(0.22, 0.56), sz = lp(1.38, 0.9), sh = [[-0.23, sy, sz], [0.23, sy, sz]], hp = [[0.16, lp(-0.1, -0.2), hz], [-0.16, lp(-0.1, -0.2), hz]]
    P.push({ t: 'poly', col: L.jacke, edge: shade(L.jacke, 0.55), pts: [T(sh[0]), T(sh[1]), T(hp[0]), T(hp[1])] })
    // Arme (Jacke) mit Handschuhen, Stöcke nach hinten unten
    for (const s of [-1, 1]) {
      const shl = [0.24 * s, sy, sz - 0.04], el = [lp(0.4, 0.3) * s, lp(0.4, 0.52), lp(1.1, 0.74)], ha = [lp(0.34, 0.16) * s, lp(0.68, 0.98), lp(0.98, 0.7)], tip = [lp(0.46, 0.3) * s, lp(-0.2, -0.85), 0.02]
      P.push({ t: 'line', a: T(ha), b: T(tip), w: 0.02 * sc, col: '#6b7078' })
      P.push({ t: 'dot', p: T([tip[0], tip[1], 0.05]), r: 0.05 * sc, col: '#3a3d44' })
      P.push({ t: 'line', a: T(shl), b: T(el), w: 0.11 * sc, col: L.jacke })
      P.push({ t: 'line', a: T(el), b: T(ha), w: 0.1 * sc, col: L.jacke })
      P.push({ t: 'dot', p: T(ha), r: 0.065 * sc, col: '#15171c' })
    }
    // Kopf: Helm (hell, mit Rand) und Skibrille vorn
    const kopf = T([0, lp(0.27, 0.72), lp(1.57, 1.1)])
    P.push({ t: 'dot', p: kopf, r: 0.125 * sc, col: L.helm, edge: 'rgba(20,24,30,.8)' })
    P.push({ t: 'dot', p: T([0, lp(0.38, 0.83), lp(1.575, 1.115)]), r: 0.058 * sc, col: '#e8590c', edge: '#15171c' })
    // Schatten auf dem Schnee
    const schatten = []
    for (let i = 0; i < 14; i++) { const a = (i / 14) * 2 * Math.PI; schatten.push([Math.cos(a) * 0.45 * sc, Math.sin(a) * 0.95 * sc + 0.1 * sc, 0]) }
    return { look: L, prims: P, schatten, kopf, hoehe: lp(1.7, 1.25), ski: 1.0 }
  }

  /**
   * Zeichnen. proj([rechts, vorn, oben]) → [x, y, Tiefe] oder null (hinter der Kamera). Teile werden von hinten nach vorn gezeichnet (Tiefe).
   */
  function draw(ctx, proj, o, bank, k) {
    const sc = k || 1, P = parts(o, bank, sc), O = proj([0, 0, 0]), U = proj([1, 0, 0])
    if (!O || !U) return false
    const pxm = Math.max(0.3, Math.hypot(U[0] - O[0], U[1] - O[1])) // Bildpunkte je Meter an der Figur
    // Schatten
    const sp = P.schatten.map(proj)
    if (sp.every(Boolean)) {
      ctx.fillStyle = 'rgba(10,20,30,.28)'; ctx.beginPath(); sp.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill()
    }
    const items = []
    for (const q of P.prims) {
      if (q.t === 'poly') { const pp = q.pts.map(proj); if (pp.every(Boolean)) items.push({ q, pp, z: pp.reduce((s, p) => s + p[2], 0) / pp.length }) }
      else if (q.t === 'line') { const a = proj(q.a), b = proj(q.b); if (a && b) items.push({ q, a, b, z: (a[2] + b[2]) / 2 }) }
      else { const p = proj(q.p); if (p) items.push({ q, p, z: p[2] }) }
    }
    items.sort((x, y) => y.z - x.z)
    ctx.lineCap = 'round'; ctx.lineJoin = 'round'
    for (const it of items) {
      const q = it.q
      if (q.t === 'poly') {
        ctx.fillStyle = q.col; ctx.strokeStyle = q.edge || 'rgba(0,0,0,.4)'; ctx.lineWidth = Math.max(0.8, 0.03 * sc * pxm)
        ctx.beginPath(); it.pp.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill(); ctx.stroke()
      } else if (q.t === 'line') {
        const w = Math.max(1, q.w * pxm)
        ctx.strokeStyle = 'rgba(0,0,0,.45)'; ctx.lineWidth = w + Math.max(1, 0.025 * sc * pxm); ctx.beginPath(); ctx.moveTo(it.a[0], it.a[1]); ctx.lineTo(it.b[0], it.b[1]); ctx.stroke()
        ctx.strokeStyle = q.col; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(it.a[0], it.a[1]); ctx.lineTo(it.b[0], it.b[1]); ctx.stroke()
      } else {
        const r = Math.max(1, q.r * pxm)
        ctx.fillStyle = q.col; ctx.strokeStyle = q.edge || 'rgba(0,0,0,.4)'; ctx.lineWidth = Math.max(0.8, r * 0.22)
        ctx.beginPath(); ctx.arc(it.p[0], it.p[1], r, 0, 7); ctx.fill(); ctx.stroke()
      }
    }
    return true
  }

  /**
   * Fahrt im Lift: Sessel (langsam) oder Gondelkabine (schnell, art "kabine"), am Seil aufgehängt. Koordinaten [rechts, vorn, oben] in Metern, Ursprung am Seil (Aufhängepunkt), nach unten negativ.
   * Der Fahrer sitzt (Rumpf, Oberschenkel waagerecht, Unterschenkel und Ski nach vorn unten) bzw. ist in der Kabine nur durch Fenster und Helm angedeutet. k: Größenfaktor.
   */
  function drawLift(ctx, proj, o, bank, k, art) {
    const L = look(o), sc = k || 1, P = (a, b, c) => proj([a * sc, b * sc, c * sc])
    const poly = (pts, col, edge) => { const pp = pts.map((q) => P(q[0], q[1], q[2])); if (!pp.every(Boolean)) return; ctx.fillStyle = col; ctx.strokeStyle = edge || 'rgba(0,0,0,.5)'; ctx.lineWidth = 1; ctx.beginPath(); pp.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.fill(); ctx.stroke() }
    const line = (a, b, w, col) => { const p = P(a[0], a[1], a[2]), q = P(b[0], b[1], b[2]); if (!p || !q) return; ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke() }
    ctx.lineCap = 'round'; ctx.lineJoin = 'round'
    const pxm = (() => { const a = P(0, 0, 0), b = P(1 / sc, 0, 0); return a && b ? Math.max(0.3, Math.hypot(a[0] - b[0], a[1] - b[1])) * sc : 1 })()
    if (art === 'kabine') {
      line([0, 0, 0], [0, 0, -0.5], Math.max(1.5, 0.05 * pxm), '#30343b')
      const x = 0.75, y = 0.7, t = -0.5, b = -2.1
      poly([[-x, -y, b], [x, -y, b], [x, y, b], [-x, y, b]], '#8e1c1c')                       // Boden
      poly([[-x, -y, b], [-x, y, b], [-x, y, t], [-x, -y, t]], '#c92a2a')                     // links
      poly([[-x, -y, b], [x, -y, b], [x, -y, t], [-x, -y, t]], '#a61e1e')                     // hinten
      poly([[x, -y, b], [x, y, b], [x, y, t], [x, -y, t]], '#c92a2a')                         // rechts
      poly([[-x, y, b], [x, y, b], [x, y, t], [-x, y, t]], '#d94a4a')                         // vorn
      poly([[-x, y, t - 0.55], [x, y, t - 0.55], [x, y, t - 0.15], [-x, y, t - 0.15]], 'rgba(190,225,245,.85)')   // Fenster vorn
      poly([[x, -y * 0.6, t - 0.55], [x, y * 0.6, t - 0.55], [x, y * 0.6, t - 0.15], [x, -y * 0.6, t - 0.15]], 'rgba(190,225,245,.85)')
      const h = P(0, 0.1, t - 0.62); if (h) { ctx.fillStyle = L.helm; ctx.strokeStyle = 'rgba(20,24,30,.8)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(h[0], h[1], Math.max(1.5, 0.14 * pxm), 0, 7); ctx.fill(); ctx.stroke() }
      return true
    }
    // Sessel: Bügel zum Seil, Sitz, Lehne, Fußraste; Fahrer sitzend
    line([0, 0, 0], [0, 0, -1.55], Math.max(1.5, 0.05 * pxm), '#30343b')
    line([-0.45, 0, -1.55], [0.45, 0, -1.55], Math.max(1.5, 0.05 * pxm), '#30343b')
    poly([[-0.5, -0.45, -2.05], [0.5, -0.45, -2.05], [0.5, 0.1, -2.05], [-0.5, 0.1, -2.05]], '#3a3f48')                      // Sitz
    poly([[-0.5, -0.45, -2.05], [0.5, -0.45, -2.05], [0.5, -0.45, -1.25], [-0.5, -0.45, -1.25]], '#4a505a')                  // Lehne
    for (const s of [-1, 1]) {
      line([0.16 * s, -0.2, -1.98], [0.17 * s, 0.5, -2.0], Math.max(2, 0.16 * pxm), L.hose)                                  // Oberschenkel
      line([0.17 * s, 0.5, -2.0], [0.16 * s, 0.62, -2.75], Math.max(2, 0.14 * pxm), L.hose)                                   // Unterschenkel
      poly([[0.16 * s - 0.05, 0.4, -2.78], [0.16 * s + 0.05, 0.4, -2.78], [0.16 * s + 0.05, 1.45, -2.9], [0.16 * s - 0.05, 1.45, -2.9]], L.ski)   // Ski
    }
    poly([[-0.24, -0.25, -1.99], [0.24, -0.25, -1.99], [0.22, -0.3, -1.22], [-0.22, -0.3, -1.22]], L.jacke, shade(L.jacke, 0.55))   // Rumpf
    for (const s of [-1, 1]) line([0.24 * s, -0.28, -1.3], [0.3 * s, 0.15, -1.75], Math.max(2, 0.1 * pxm), L.jacke)                    // Arme
    const h = P(0, -0.27, -0.98)
    if (h) { ctx.fillStyle = L.helm; ctx.strokeStyle = 'rgba(20,24,30,.8)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(h[0], h[1], Math.max(1.5, 0.13 * pxm), 0, 7); ctx.fill(); ctx.stroke() }
    return true
  }

  /** Hook für die 3D-Ansicht (hooks.figur): Größe 1,8 m, etwa 60 Bildpunkte hoch, Maßstab von 1 bis 14 */
  const hook = { draw, drawLift, look: DEF, groesse: 1.8, ziel: 60, kmin: 1, kmax: 14 }

  root.SkiFigur = { DEF, look, parts, draw, drawLift, shade, hook }
  if (typeof module !== 'undefined') module.exports = root.SkiFigur
})(typeof window !== 'undefined' ? window : globalThis)
