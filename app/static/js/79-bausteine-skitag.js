/* =====================  3.113.0 „Letzter Skitag“ (Typ skitag)  =====================
   Baustein der Übersicht: die jüngste Tour der Sportart Ski alpin (auch in einer Liste wie „Wandern, Ski alpin“), nur wenn sie nicht älter als 12 Monate ist. Es gibt keine Skitour in dieser Zeit = der Baustein ist unsichtbar
   (data-hn, wie „Vor einem Jahr in dieser Gegend“ und die Hinweis-Bausteine; im Bearbeitungsmodus ein Platzhalter). Standard-Abschnitt der Übersicht (SL_REG.uebersicht, „skitag“), Katalog „Rückblick“.
   Inhalt: Titel und Datum der Tour, vier Kennzahlen (Abfahrten, Abstieg, Höchste Geschwindigkeit, Dauer) und eine schmale Zeitverteilungs-Leiste (Auf der Piste, Im Lift, Warten am Lift, Übrige Zeit). Antippen öffnet die Ski-Seite
   der Tour (#/tour/<id>/ski, Regel 41). Kein 3D, kein WebGL, kein Netzzugriff außer der eigenen Strecke der Tour (GET /api/tours/<id>/ski-gpx), keine Pistennamen.
   Gerechnet wird mit der Rechnung der Ski-Seite (js/75-ski-rechnung.js, SkiRechnung.analyze) erst, wenn die Kachel im sichtbaren Bereich liegt (IntersectionObserver); das kleine Ergebnis (Zahlen, nicht die Strecke)
   bleibt im Speicher (SKT_CACHE, höchstens 4 Tage), so rechnet ein erneutes Zeichnen der Seite nicht noch einmal. Ein Fehler beim Laden wird nicht gemerkt (erneut versuchen beim nächsten Zeichnen).
   „Übrige Zeit“ fasst hier Pausen, Aufstieg zu Fuß und Übriges der Ski-Seite zusammen (die Leiste ist schmal, die Ski-Seite nennt sie einzeln). Alles Ausgewertete ist eine Schätzung aus den GPS-Daten. */
const SKT_MONATE = 12;
const SKT_ROLLEN = [
  ["piste", "Auf der Piste"],
  ["lift", "Im Lift"],
  ["warten", "Warten am Lift"],
  ["sonst", "Übrige Zeit"],
];
const SKT_CACHE = new Map();                                                                  // Schlüssel (Tour, Zeiten) → Zahlen des Skitags; nur im Speicher
const sktIso = d => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
/* Die jüngste Skitour, höchstens SKT_MONATE alt (nach dem Datum der Tour); sonst null. Rein: tours = Liste wie TOURS, now = Date. */
function sktLetzter(tours, now = new Date()) {
  const ab = sktIso(new Date(now.getFullYear(), now.getMonth() - SKT_MONATE, now.getDate())), bis = sktIso(now);
  let best = null;
  for (const t of tours || []) {
    if (!t || !t.date || !skiIstSki(t) || t.date < ab || t.date > bis) continue;
    if (!best || t.date > best.date || (t.date === best.date && (t.start_ts || 0) > (best.start_ts || 0))) best = t;
  }
  return best;
}
/* Anteile der vier Rollen aus summary.zeit der Ski-Rechnung: Pausen, Aufstieg zu Fuß und Übriges zählen zur „Übrigen Zeit“ */
function sktZeit(Z) {
  const piste = Math.max(0, Z.piste || 0), lift = Math.max(0, Z.lift || 0), warten = Math.max(0, Z.warten || 0), sonst = Math.max(0, (Z.pause || 0) + (Z.aufstieg || 0) + (Z.sonst || 0));
  return {piste, lift, warten, sonst, gesamt: piste + lift + warten + sonst};
}
/* Zahlen eines Skitags aus der Analyse A (SkiRechnung.analyze) */
function sktZahlen(A) {
  const S = A.summary, t0 = A.fixes[A.startIdx].t, t1 = A.fixes[A.endeIdx].t;
  return {abfahrten: S.abfahrtAnzahl, abstiegM: S.abstiegM, vMaxKmh: S.vMaxKmh, dauerS: t1 - t0 > 0 ? (t1 - t0) / 1000 : 0, zeit: sktZeit(S.zeit)};
}
const sktKey = t => [t.id, t.start_ts, t.dur_s, t.dist_m].join("|");
async function sktLade(t) {
  const k = sktKey(t);
  if (SKT_CACHE.has(k)) return SKT_CACHE.get(k);
  let r;
  try {
    r = await fetch(`/api/tours/${encodeURIComponent(t.id)}/ski-gpx`);
  } catch (e) {
    return {fehler: true};                                                                    // keine Verbindung: nicht merken
  }
  if (r.status === 404) return merke(k, {keine: true});
  if (!r.ok) return {fehler: true};
  const text = await r.text();
  await new Promise(f => setTimeout(f, 0));                                                    // die Rechnung läuft nach dem Zeichnen der Seite
  const p = SkiRechnung.parseGpx(text);
  if (!SkiRechnung.pruefe(p).ok) return merke(k, {keine: true});
  const A = SkiRechnung.analyze(p.fixes);
  if (!A.abfahrten.length) return merke(k, {keine: true});
  return merke(k, {z: sktZahlen(A)});
  function merke(key, v) {
    SKT_CACHE.set(key, v);
    while (SKT_CACHE.size > 4) SKT_CACHE.delete(SKT_CACHE.keys().next().value);
    return v;
  }
}
const sktFig = (v, u, l) => `<div class="fig"><div class="v">${v}${u ? `<span class="u">${u}</span>` : ""}</div><div class="l">${l}</div></div>`;
function sktFigsHtml(z) {
  const d = fmtDauerTeile(z.dauerS);
  return `<div class="figs sm sktfigs">${sktFig(fmtZahl(z.abfahrten, 0), "", "Abfahrten")}${sktFig(fmtZahl(z.abstiegM, 0), "m", "Abstieg")}${sktFig(fmtZahl(z.vMaxKmh, 0), "km/h", "Höchste Geschwindigkeit")}${sktFig(d.v, d.u, "Dauer")}</div>`;
}
function sktZeitHtml(Z) {
  const G = Math.max(1, Z.gesamt), teile = SKT_ROLLEN.filter(r => Z[r[0]] >= 1);
  if (!teile.length) return "";
  const bar = teile.map(r => `<i class="skiz skiz-${r[0]}" data-fl="${Z[r[0]].toFixed(1)}"></i>`).join("");
  const leg = teile.map(r => `<li><i class="skiz sktsw skiz-${r[0]}" aria-hidden="true"></i><span class="sktn">${r[1]}</span><b class="sktv">${fmtDauer(Z[r[0]])}</b><span class="mut sktp">${fmtZahl((100 * Z[r[0]]) / G, 0)} %</span></li>`).join("");
  return `<div class="skizbar sktbar" role="img" aria-label="Anteile der Zeit am Tag">${bar}</div><ul class="sktleg" aria-label="Zeitverteilung">${leg}</ul>`;
}
/* Breiten der Leiste als Eigenschaft setzen: kein Inline-Stil im Quelltext (data-fl) */
const sktStile = el => el.querySelectorAll("[data-fl]").forEach(e => (e.style.flex = e.dataset.fl));

window.SL_WT.skitag = {
  fam: "uebersicht", cat: "rueck", icon: "skiab", name: "Letzter Skitag", title: () => "Letzter Skitag", w: "halb", seiten: ["uebersicht"], defaults: {},
  desc: "Bilanz deines letzten Skitags (Sportart Ski alpin, höchstens 12 Monate her): Abfahrten, Abstieg, Höchste Geschwindigkeit und Dauer sowie die Zeitverteilung auf der Piste, im Lift, beim Warten am Lift und übrige Zeit. Antippen öffnet die Ski-Seite der Tour. Gibt es keinen Skitag in den letzten 12 Monaten, ist der Baustein unsichtbar.",
  fields: [{kind: "title"}],
  preview: () => slPrev('<ul class="sllist"><li><b>Letzter Skitag</b><span>14 Abfahrten, 6 120 m Abstieg</span></li></ul>'),
  render(c, b, cfg) {
    const t = sktLetzter(TOURS);
    if (!t) {
      b.innerHTML = `<p class="mut slnone"><span>Sobald du einen Skitag aufgezeichnet hast, siehst du hier seine Bilanz.</span> <span>Der Baustein ist dann unsichtbar.</span></p>`;
      slBadge(c, "");
      return hnState(c, "aus");
    }
    const k = sktKey(t), href = `#/tour/${encodeURIComponent(String(t.id))}/ski`;
    const kopf = `<div class="sktkopf"><b class="sktname">${esc(t.name)}</b><span class="mut sktdat">${fmtDatum(t.date)}</span></div>`;
    const zeichne = v => {
      const inner = v && v.z ? sktFigsHtml(v.z) + sktZeitHtml(v.z.zeit) : v ? `<p class="mut sktnote">Für diesen Skitag liegt keine Auswertung vor.</p>` : `<p class="mut sktnote" role="status">Skitag wird geladen …</p>`;
      b.innerHTML = `<a class="sktag" href="${href}" title="Ski-Seite dieses Skitags öffnen" data-skt="${esc(String(t.id))}">${kopf}<div class="sktinh">${inner}</div></a>`;
      sktStile(b);
    };
    const fertig = SKT_CACHE.get(k);
    zeichne(fertig || null);
    slBadge(c, "");
    hnState(c, "an");
    if (fertig) return;
    const start = () => {
      sktLade(t).then(v => {
        if (!b.isConnected) return;
        zeichne(v.fehler ? {keine: true} : v);                                               // Fehler: ruhiger Hinweis, nicht gemerkt
      });
    };
    if (typeof IntersectionObserver === "function") {
      const io = new IntersectionObserver(es => {
        if (!es.some(e => e.isIntersecting)) return;
        io.disconnect();
        start();
      }, {rootMargin: "200px"});
      io.observe(c);
    } else start();
  },
};
