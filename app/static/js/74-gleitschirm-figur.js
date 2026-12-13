/* =====================  3.107.0 Gleitschirm als gezeichnetes 3D-Symbol (Figur für den Kino-Modus des 3D-Flugs)  =====================
   Übernommen aus der Begleit-App „Flugbuch“ (js/glider.js): Kappe mit Zellen, Leinen, Pilot; Schräglage bank (rad), Größenfaktor k. Meine Touren kennt keine Ausrüstung mit Farben:
   es gilt die Vorgabe DEF. Die Ansicht ruft die Figur über hooks.figur = {draw(ctx, proj, look, bank, k), look} auf; eine andere Sportart (Skifahrer bei Ski Alpin) liefert ihr eigenes Objekt
   mit derselben Schnittstelle. Koordinaten der Figur: [rechts, vorn, oben] in Metern, Ursprung beim Piloten. */
// Gleitschirm als gezeichnetes 3D-Symbol (Kappe mit Zellen, Leinen, Pilot) in den Farben des eigenen Schirms.
// Reine Geometrie und Zeichnen über eine übergebene Projektion – für die Kamerafahrt im 3D-Flug und die Vorschau in der Ausrüstung.
// Koordinaten des Schirms: [rechts, vorn, oben] in Metern, Ursprung beim Piloten.
;(function (root) {
  'use strict'
  const DEF = { c1: '#ffb703', c2: '#1d3557', pat: 'tips' }
  const PATS = ['solid', 'tips', 'center', 'edge', 'bands']
  const isHex = (c) => /^#[0-9a-f]{6}$/i.test(String(c || ''))
  /** Angaben prüfen und ergänzen: { c1, c2, pat } */
  function look(o) {
    o = o || {}
    return { c1: isHex(o.c1) ? o.c1 : DEF.c1, c2: isHex(o.c2) ? o.c2 : DEF.c2, pat: PATS.includes(o.pat) ? o.pat : DEF.pat }
  }
  /** Farbe abdunkeln (k < 1) oder aufhellen (k > 1) */
  function shade(hex, k) {
    const n = parseInt(hex.slice(1), 16), f = (v) => Math.max(0, Math.min(255, Math.round(k <= 1 ? v * k : v + (255 - v) * (k - 1))))
    return 'rgb(' + f(n >> 16) + ',' + f((n >> 8) & 255) + ',' + f(n & 255) + ')'
  }

  const CELLS = 16, LINE = 7.2, ARC = 6.5, TH = 58 * Math.PI / 180, CHORD = 2.7
  /** Punkt der Kappe: s = -1 (linkes Ende) … 1 (rechtes Ende), c = 0 (Vorderkante) … 1 (Hinterkante) */
  function canopy(s, c) {
    const th = s * TH, ch = CHORD * (1 - 0.62 * Math.pow(Math.abs(s), 2.6))
    return [ARC * Math.sin(th), 0.38 * ch - c * ch - 0.55 * s * s, LINE - ARC * (1 - Math.cos(th))]
  }
  const colAt = (L, sm, front) => {
    const a = Math.abs(sm)
    if (L.pat === 'tips') return a > 0.7 ? L.c2 : L.c1
    if (L.pat === 'center') return a < 0.26 ? L.c2 : L.c1
    if (L.pat === 'bands') return a > 0.36 && a < 0.6 ? L.c2 : L.c1
    if (L.pat === 'edge') return front ? L.c2 : L.c1
    return L.c1
  }
  /** Schräglage: Drehung um die Flugrichtung durch den Piloten (rechts positiv: Kappe neigt sich nach rechts) */
  const roll = (p, b) => { const cs = Math.cos(b), sn = Math.sin(b); return [p[0] * cs + p[2] * sn, p[1], -p[0] * sn + p[2] * cs] }

  /**
   * Teile des Schirms: { cells: [{ pts: 4 Ecken, col }], rim: Umriss der Kappe, lines: [[von, bis]], pilot: [Sitz, Kopf, Füße] }.
   * o: Aussehen, bank: Schräglage in rad, k: Größenfaktor.
   */
  function parts(o, bank, k) {
    const L = look(o), b = bank || 0, sc = k || 1, T = (p) => { const q = roll(p, b); return [q[0] * sc, q[1] * sc, q[2] * sc] }
    const cells = [], lead = [], trail = []
    for (let i = 0; i < CELLS; i++) {
      const s0 = -1 + 2 * i / CELLS, s1 = -1 + 2 * (i + 1) / CELLS, sm = (s0 + s1) / 2, lit = 0.8 + 0.2 * Math.cos(sm * TH)
      const split = L.pat === 'edge' ? [[0, 0.3, true], [0.3, 1, false]] : [[0, 1, false]]
      for (const [c0, c1, front] of split) cells.push({ pts: [T(canopy(s0, c0)), T(canopy(s1, c0)), T(canopy(s1, c1)), T(canopy(s0, c1))], col: shade(colAt(L, sm, front), lit), s: sm })
    }
    for (let i = 0; i <= CELLS; i++) { const s = -1 + 2 * i / CELLS; lead.push(T(canopy(s, 0))); trail.push(T(canopy(s, 1))) }
    const lines = []
    for (const sd of [-1, 1]) {
      const riser = [0.28 * sd, 0.05, 1.05]
      for (const s of [0.16, 0.42, 0.68, 0.9]) lines.push([T(riser), T(canopy(s * sd, 0.28))])
      for (const s of [0.3, 0.75]) lines.push([T(riser), T(canopy(s * sd, 0.95))])
    }
    return { look: L, cells, rim: lead.concat(trail.reverse()), lines, pilot: [T([0, 0, 0.25]), T([0, -0.12, 0.95]), T([0, 0.95, 0.05])], top: T([0, 0, LINE]) }
  }

  /**
   * Zeichnen. proj([rechts, vorn, oben]) → [x, y, Tiefe] oder null (hinter der Kamera).
   * Liegt die Kappe näher an der Kamera als der Pilot (Blick von oben), verdeckt sie Leinen und Pilot; sonst umgekehrt.
   */
  function draw(ctx, proj, o, bank, k) {
    const P = parts(o, bank, k), rim = P.rim.map(proj), top = proj(P.top), seat = proj(P.pilot[0]), head = proj(P.pilot[1]), feet = proj(P.pilot[2])
    if (!top || !seat || rim.some((p) => !p)) return false
    const one = proj([P.top[0] + (k || 1), P.top[1], P.top[2]]), pxm = one ? Math.max(0.5, Math.hypot(one[0] - top[0], one[1] - top[1]) / (k || 1)) : 4 // Bildpunkte je Meter
    const below = () => {
      ctx.lineCap = 'round'; ctx.strokeStyle = 'rgba(20,24,30,.75)'; ctx.lineWidth = Math.max(0.6, Math.min(1.6, pxm * 0.05)); ctx.beginPath()
      for (const [a, b] of P.lines) { const p = proj(a), q = proj(b); if (p && q) { ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]) } }
      ctx.stroke()
      const r = Math.max(2, pxm * 0.42 * (k || 1))
      if (feet) { ctx.strokeStyle = '#16181d'; ctx.lineWidth = r * 1.1; ctx.beginPath(); ctx.moveTo(seat[0], seat[1]); ctx.lineTo(feet[0], feet[1]); ctx.stroke() } // Beine bzw. Liegegurt
      ctx.fillStyle = '#16181d'; ctx.strokeStyle = '#fff'; ctx.lineWidth = Math.max(0.8, r * 0.3); ctx.beginPath(); ctx.arc(seat[0], seat[1], r, 0, 7); ctx.fill(); ctx.stroke()
      if (head) { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(head[0], head[1], Math.max(1.4, r * 0.62), 0, 7); ctx.fill() }
    }
    const wing = () => {
      ctx.lineJoin = 'round'; ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 2.6; ctx.beginPath(); rim.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath(); ctx.stroke()
      const cs = P.cells.map((c) => ({ c, q: c.pts.map(proj) })).filter((x) => x.q.every(Boolean))
      cs.sort((a, b) => (b.q[0][2] + b.q[2][2]) - (a.q[0][2] + a.q[2][2])) // hintere Zellen zuerst
      ctx.lineWidth = 0.6
      for (const { c, q } of cs) { ctx.fillStyle = c.col; ctx.strokeStyle = 'rgba(0,0,0,.28)'; ctx.beginPath(); ctx.moveTo(q[0][0], q[0][1]); for (let i = 1; i < 4; i++) ctx.lineTo(q[i][0], q[i][1]); ctx.closePath(); ctx.fill(); ctx.stroke() }
    }
    if (top[2] < seat[2]) { below(); wing() } else { wing(); below() }
    return true
  }

  root.GsGlider = { DEF, PATS, look, parts, draw, shade }
  if (typeof module !== 'undefined') module.exports = root.GsGlider
})(typeof window !== 'undefined' ? window : globalThis)
