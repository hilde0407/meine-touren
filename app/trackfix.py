"""GPS-Track korrigieren: Ausreißer (Sprünge) entfernen und schnelle Abschnitte (Seilbahn, Bus, Auto) aus der Wertung nehmen.

* Ausreißer: Punkte, die mit unmöglichem Tempo vom vorigen guten Punkt „wegspringen“ – sie werden aus dem Track gelöscht.
* Schnelle Abschnitte: längere Strecken mit Tempo weit über dem, was zur Sportart passt. Ihre Strecke und Zeit werden aus Länge und Dauer
  der Tour herausgerechnet („Fahrt“). Je Abschnitt lässt sich zusätzlich wählen, ob der Weg auch aus dem Track verschwindet (3.124.0: Auto,
  Bus – die Punkte dazwischen werden gelöscht, Einstieg und Ausstieg bleiben, die Lücke ist eine gerade Linie); sonst bleibt er sichtbar
  (Seilbahn).
Das Original bleibt erhalten (Wiederherstellen jederzeit möglich)."""
import json
import math
import time

from . import config, db, gpxtools, routes, tracks

WALK = ("hike", "nordicwalking", "snowshoe", "mountaineering", "walk", "climbing")
# ---- Grenzwerte der Ausreißer-Erkennung (3.84.0; eine Tabelle für Track korrigieren, Tourseite, Prüfen und Genauigkeit der Uhren) ----
# Begründung: Die Grenzen sind bewusst großzügig („das ist physisch kaum möglich“), damit echte Tour-Spitzen nie als Ausreißer gelten.
# Sie sind aus Alltagswissen gewählt, nicht an echten Aufzeichnungen gemessen oder gefittet.
#   Lage  walk 25 km/h : schnellster Mensch kurz ca. 44 km/h, Dauerlauf-Weltklasse ca. 21 km/h; Gehen/Wandern/Klettern bleibt weit darunter;
#                        über einen Messpunkt-Abstand (meist 1–10 s) gilt > 25 km/h daher als Sprung.
#         run  35 km/h : Sprint über einen einzelnen Abstand möglich, 35 km/h ist über mehrere Sekunden kaum zu halten.
#         bike 90 km/h : Abfahrt auf dem Rad (Straße) bis ca. 90 km/h realistisch, darüber nur mit Windschatten/Extremfällen.
#         other 150 km/h: Ski, Auto-ähnliche Sportarten und alles ohne eigene Zeile; Abfahrtsski im Rennen ca. 140 km/h.
#   Mindestabstand SPIKE_MIN_M = 40 m: bei 1-s-Aufzeichnung erzeugt normales GPS-Rauschen (±5–10 m) sonst scheinbare Sprünge.
#   Höhe (m/s)  walk 5, run 6, bike 12, other 30 (zugleich mindestens ALT_MIN_M = 30 m Unterschied): schnellster Aufstieg zu Fuß ca. 0,5 m/s
#   (Vertikalrekorde), Abstieg beim Laufen bis ca. 3–5 m/s, Rad bis ca. 8 m/s bei Steilabfahrt; Barometer/GPS-Höhe streuen um einige Meter, ein
#   Unterschied unter 30 m wird nie als Sprung gewertet. Ohne Zeitstempel: Höhensprung erst ab ALT_NOTIME_M = 100 m.
#   Wiederkehr: Ein Punkt (oder eine kurze Folge) ist nur dann ein Ausreißer, wenn die Spur innerhalb von LOOK = 12 Messpunkten wieder auf den
#   letzten guten Punkt zurückkehrt (Lage: näher als die halbe Sprungweite; Höhe: näher als der halbe Höhenunterschied). Bleibt der neue Ort
#   (Pause, GPS-Verlust mit Weiterlauf an anderer Stelle, Seilbahn, Barometer-Neueichung), ist es kein Ausreißer.
SPIKE_KMH = {"walk": 25, "run": 35, "bike": 90, "other": 150}
SPIKE_MIN_M = 40
LOOK = 12
ALT_MS = {"walk": 5.0, "run": 6.0, "bike": 12.0, "other": 30.0}
ALT_MIN_M = 30.0
ALT_NOTIME_M = 100.0
# (Spitzentempo in km/h für Sprung-Erkennung, Dauertempo in km/h für „schneller Abschnitt“)
LIMITS = {"walk": (SPIKE_KMH["walk"], 12), "run": (SPIKE_KMH["run"], 22), "bike": (SPIKE_KMH["bike"], 50), "other": (SPIKE_KMH["other"], 60)}


def kind(sport):
    s = gpxtools.norm(sport or "hike")[0]          # 3.60.0: entfernte Aktivitäten wie ihre Rückfall-Aktivität
    if s in WALK:
        return "walk"
    if s in ("jogging", "nordic", "trailrun"):
        return "run"
    if s in ("touringbicycle", "e_touringbicycle", "racebike", "mtb", "e_mtb", "mtb_easy", "bikepacking"):
        return "bike"
    return "other"


def hav(a, b):
    p = math.pi / 180
    dl = (b[1] - a[1]) * p
    h = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin(dl / 2) ** 2
    return 12742000 * math.asin(min(1, math.sqrt(h)))


def orig_path(tid):
    return routes.D / f"{tid}.orig-track.json"


def orig_gpx(tid):
    return config.TRACK_DIR / f"{tid}.orig.gpx"


def _load(tid, fixed=False, gaps=True):
    """Punkte [lat,lng,alt,t_ms] – bei lokalen Touren aus der GPX-Datei (volle Auflösung), sonst aus dem Routen-Cache.
    Ist die Tour schon korrigiert, wird vom Original ausgegangen."""
    tid = str(tid)
    cut = (lambda p: list(p)) if gaps else (lambda p: list(p)[:4])      # 3.125.0: Lückenmarke (fünfter Wert 1) bleibt für Leser, die sie kennen
    if fixed and orig_gpx(tid).exists():
        return [list(p)[:4] for p in tracks.points_from_gpx(orig_gpx(tid).read_text(encoding="utf-8"))]
    if fixed and orig_path(tid).exists():
        return [list(p)[:4] for p in json.loads(orig_path(tid).read_text())]
    f = tracks.gpx_file(tid)
    if f.exists():
        return [cut(p) for p in tracks.points_from_gpx(f.read_text(encoding="utf-8"))]
    r = routes.load_or_restore(tid)
    return [cut(p) for p in r] if r else r


def find_spikes(pts, vmax_kmh, look=LOOK):
    """Indizes von Punkten, die vom letzten guten Punkt mit unmöglichem Tempo wegspringen und innerhalb der nächsten Punkte wieder
    auf die Strecke zurückkehren. Bleibt der neue Ort dauerhaft (Lücke, Fahrt), ist das kein Ausreißer.
    Ein ausreißender erster Punkt wird erkannt, wenn die folgenden Punkte zusammenpassen; ein ausreißender letzter Punkt nicht
    (er lässt sich nicht von einem echten Ende nach GPS-Verlust unterscheiden)."""
    def jumps(a, b):
        d = hav(pts[a], pts[b])
        t0, t1 = pts[a][3], pts[b][3]
        if t0 is not None and t1 is not None:
            return d > SPIKE_MIN_M and d / max(1.0, (t1 - t0) / 1000) * 3.6 > vmax_kmh
        return d > 300                                     # ohne Zeit: nur große Sprünge
    n = len(pts)
    bad, last, i = [], 0, 1
    if n >= 4 and jumps(0, 1) and not jumps(1, 2) and not jumps(2, 3):        # Startpunkt ist der Ausreißer
        bad.append(0)
        last, i = 1, 2
    while i < n:
        if jumps(last, i):
            k = next((k for k in range(i + 1, min(n, i + look + 1)) if not jumps(last, k) and hav(pts[last], pts[k]) < 0.5 * hav(pts[last], pts[i])), None)
            if k is not None:
                bad.extend(range(i, k))
                i = k
                continue
        last = i
        i += 1
    return bad


def find_alt_spikes(pts, kind_, skip=(), look=LOOK):
    """Indizes von Punkten, deren Höhe vom letzten guten Punkt unmöglich schnell wegspringt (mehr als ALT_MIN_M und mehr als das Höhentempo der
    Sportart) und innerhalb von `look` Punkten wieder zurückkehrt (näher als der halbe Unterschied). Dauerhafte Stufen sind keine Ausreißer.
    skip = Indizes, die schon als Lageausreißer gelten (werden übergangen). Punkte ohne Höhe zählen nicht."""
    vmax = ALT_MS[kind_]
    skip = set(skip)
    idx = [i for i, p in enumerate(pts) if i not in skip and p[2] is not None]
    bad, a, q = [], 0, 1
    def limit(x, y):
        t0, t1 = pts[idx[x]][3], pts[idx[y]][3]
        if t0 is None or t1 is None:
            return ALT_NOTIME_M
        return max(ALT_MIN_M, vmax * max(1.0, (t1 - t0) / 1000))
    def dh(x, y):
        return abs(pts[idx[y]][2] - pts[idx[x]][2])
    while q < len(idx):
        if dh(a, q) > limit(a, q):
            k = next((k for k in range(q + 1, min(len(idx), q + look + 1)) if dh(a, k) <= limit(a, k) and dh(a, k) < 0.5 * dh(a, q)), None)
            if k is not None:
                bad.extend(idx[q:k])
                q = k
                continue
        a = q
        q += 1
    return bad


def interpolate(pts, bad, alt_only=False):
    """Kopie der Punkte, in der die Punkte `bad` zwischen ihren guten Nachbarn linear angeglichen sind (nach Zeit, ohne Zeit nach Punktnummer).
    alt_only=True ändert nur die Höhe (Lage bleibt). Zeitstempel bleiben unverändert. Am Rand (kein guter Nachbar auf einer Seite) wird der
    nächste gute Nachbar übernommen."""
    out = [list(p) for p in pts]
    bset = set(bad)
    n = len(pts)
    i = 0
    while i < n:
        if i not in bset:
            i += 1
            continue
        k = i
        while k + 1 < n and k + 1 in bset:
            k += 1
        a, b = i - 1, k + 1
        for x in range(i, k + 1):
            if a < 0 and b >= n:
                break
            if a < 0 or b >= n:
                src = pts[b] if a < 0 else pts[a]
                f = 0.0
                lo = hi = src
            else:
                lo, hi = pts[a], pts[b]
                if lo[3] is not None and hi[3] is not None and pts[x][3] is not None and hi[3] > lo[3]:
                    f = (pts[x][3] - lo[3]) / (hi[3] - lo[3])
                else:
                    f = (x - a) / (b - a)
            if not alt_only:
                out[x][0] = round(lo[0] + (hi[0] - lo[0]) * f, 6)
                out[x][1] = round(lo[1] + (hi[1] - lo[1]) * f, 6)
            if lo[2] is not None and hi[2] is not None:
                out[x][2] = round(lo[2] + (hi[2] - lo[2]) * f, 1)
        i = k + 1
    return out


# ---- Fahrt oder nur schneller Abschnitt? (3.126.1) ----
# find_fast liefert alle Abschnitte über dem Dauertempo (LIMITS, walk 12 km/h über 120 s): das sind Kandidaten, im Dialog „Track korrigieren“ sichtbar.
# Als „Fahrt“ (f["fahrt"]) gilt davon nur, was sicher motorisiert ist; nur Fahrten sind vorgewählt und zählen in der Datenpflege. Begründung aus Volkers Touren (Wandern):
#   Ø >= FAHRT_FAKTOR x Dauertempo (1,7 x 12 = 20,4 km/h; Laufen 37, Rad 85): Wanderer erreichen im Laufschritt/Trailrunning bis ca. 19 km/h über Minuten (falsch
#     positiv waren 15 bis 19 km/h, 21 und mehr km/h waren immer Fahrten).
#   Mitte: mind. 1500 m und 240 s (kurze Stücke mitten im Track sind Rauschen, Laufen, kurzer Bus: falsch positiv waren 445 bis 1444 m); Ende/Anfang: mind. 800 m und 90 s
#     (dort spricht die Lage für eine Fahrt; falsch positiv war nur 463 m / 83 s).
#   mind. 8 Punkte (zwei, drei Punkte weit auseinander sind Sprung, keine Fahrt); ein Stück unter 60 s mit Spitze über 100 km/h ist ein Ausreißer.
FAHRT_FAKTOR = 1.7
FAHRT_MITTE = (1500, 240)
FAHRT_RAND = (800, 90)
FAHRT_PUNKTE = 8
SPRUNG_KMH = 100
SPRUNG_S = 60


def _ist_fahrt(pts, f, vmax_kmh, faktor):
    """True, wenn der Abschnitt f (aus find_fast) eine Fahrt ist (Regel siehe oben)."""
    if f["avg"] < vmax_kmh * faktor or f["i1"] - f["i0"] + 1 < FAHRT_PUNKTE:
        return False
    if f["s"] < SPRUNG_S and f["max"] > SPRUNG_KMH:
        return False
    m_min, s_min = FAHRT_RAND if trim_kind(pts, f) else FAHRT_MITTE
    return f["m"] >= m_min and f["s"] >= s_min


def find_fast(pts, vmax_kmh, window_s=120, min_m=400, faktor=FAHRT_FAKTOR):
    """Zusammenhängende Abschnitte (Indexbereiche), in denen das Tempo über ein Zeitfenster dauerhaft über der Grenze liegt. Ø liegt immer über der Grenze
    (3.126.1: die Ränder des Zeitfensters werden auf das Stück mit dem größten Überschuss gekürzt). Je Abschnitt `fahrt`: sicher eine Fahrt (siehe _ist_fahrt)."""
    n = len(pts)
    if n < 3 or pts[0][3] is None or pts[-1][3] is None:
        return []
    flag = [False] * n
    j = 0
    for i in range(n):
        if pts[i][3] is None:
            continue
        while j < n - 1 and (pts[j][3] is None or pts[j][3] - pts[i][3] < window_s * 1000):
            j += 1
        dt = (pts[j][3] - pts[i][3]) / 1000 if pts[j][3] is not None else 0
        if dt >= 10 and j > i:
            d = sum(hav(pts[k], pts[k + 1]) for k in range(i, j))
            if d / dt * 3.6 > vmax_kmh:
                for k in range(i, j + 1):
                    flag[k] = True
    out, i = [], 0
    v0 = vmax_kmh / 3.6
    while i < n:
        if not flag[i]:
            i += 1
            continue
        k = i
        while k + 1 < n and flag[k + 1]:
            k += 1
        i0, i1 = i, k
        def seg_v(x):
            a, b = pts[x], pts[x + 1]
            return hav(a, b) / max(1, (b[3] - a[3]) / 1000) * 3.6 if a[3] is not None and b[3] is not None else 0
        while i0 < i1 and seg_v(i0) <= vmax_kmh:          # Ränder des Zeitfensters auf das tatsächlich schnelle Stück kürzen
            i0 += 1
        while i1 > i0 and seg_v(i1 - 1) <= vmax_kmh:
            i1 -= 1
        best, cur, c0, b0, b1 = 0.0, 0.0, i0, i0, i0          # 3.126.1: Stück mit dem größten Überschuss über die Grenze (Ø > Grenze), langsame Ränder fallen weg
        for x in range(i0, i1):
            a, b = pts[x], pts[x + 1]
            if a[3] is None or b[3] is None:
                cur, c0 = 0.0, x + 1
                continue
            if cur <= 0:
                cur, c0 = 0.0, x
            cur += hav(a, b) - v0 * (b[3] - a[3]) / 1000
            if cur > best:
                best, b0, b1 = cur, c0, x + 1
        if best > 0:
            i0, i1 = b0, b1
        else:
            i = k + 1
            continue
        dist = sum(hav(pts[x], pts[x + 1]) for x in range(i0, i1))
        secs = ((pts[i1][3] or 0) - (pts[i0][3] or 0)) / 1000
        if dist >= min_m and secs > 0:
            mx = max((hav(pts[x], pts[x + 1]) / max(1, (pts[x + 1][3] - pts[x][3]) / 1000) * 3.6 for x in range(i0, i1)
                      if pts[x][3] is not None and pts[x + 1][3] is not None), default=0)
            f = {"i0": i0, "i1": i1, "m": round(dist), "s": round(secs), "avg": round(dist / secs * 3.6, 1), "max": round(mx, 1), "t0": pts[i0][3] // 1000}
            f["fahrt"] = _ist_fahrt(pts, f, vmax_kmh, faktor)
            out.append(f)
        i = k + 1
    return out


def smooth_len(pts, half_s=25):
    """Länge des Tracks, nachdem die Positionen über ±half_s Sekunden (ohne Zeit: ±3 Punkte) gemittelt wurden."""
    n = len(pts)
    timed = all(p[3] is not None for p in pts)
    out, lo, hi = [], 0, 0
    for i in range(n):
        if timed:
            while pts[lo][3] < pts[i][3] - half_s * 1000:
                lo += 1
            while hi + 1 < n and pts[hi + 1][3] <= pts[i][3] + half_s * 1000:
                hi += 1
        else:
            lo, hi = max(0, i - 3), min(n - 1, i + 3)
        seg = pts[lo:hi + 1]
        out.append((sum(p[0] for p in seg) / len(seg), sum(p[1] for p in seg) / len(seg)))
    return sum(hav(out[i], out[i + 1]) for i in range(n - 1))


def jitter_m(pts):
    raw = sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    return max(0.0, raw - smooth_len(pts)), raw


def timing(pts, sport):
    """Prüft die Zeitstempel: Sind sie nur gleichmäßig über die Strecke verteilt (konstantes Tempo in jedem 10-Minuten-Block),
    wurden sie nicht aufgezeichnet (z. B. geplante Route). Liefert auch eine Wanderzeit-Schätzung (SAC: 4,2 km/h, 400 m/h hoch, 800 m/h runter)."""
    from . import elev
    if pts[0][3] is None or pts[-1][3] is None:
        return {"uniform": False, "est_s": None}
    blk = {}
    for i in range(len(pts) - 1):
        b = pts[i][3] // 600000
        x = blk.setdefault(b, [0.0, 0.0])
        x[0] += hav(pts[i], pts[i + 1]); x[1] += max(0, (pts[i + 1][3] - pts[i][3]) / 1000)
    v = [d / s * 3.6 for d, s in blk.values() if s > 60 and d > 100]
    uniform = False
    if len(v) >= 5:
        m = sum(v) / len(v)
        uniform = m > 0 and (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5 / m < 0.03
    est = None
    alts = [p[2] for p in pts if p[2] is not None]
    if kind(sport) == "walk" and len(alts) > 5:
        up, down = elev.ascent(elev.smooth(alts, 3, 3))
        dist = sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        h, vv = dist / 4200, up / 400 + down / 800
        est = int(3600 * (max(h, vv) + min(h, vv) / 2))
    return {"uniform": uniform, "est_s": est}


def _line(pts, i0, i1, n=60):
    seg = pts[i0:i1 + 1]
    step = max(1, len(seg) // n)
    return [[round(p[0], 5), round(p[1], 5)] for p in seg[::step]] + [[round(seg[-1][0], 5), round(seg[-1][1], 5)]]


def asc(pts):
    """Auf-/Abstieg eines Tracks wie beim Import (tracks.adopt): Höhen mit Mittelwert/Median 3 geglättet, Schwelle 4 m. (0, 0) ohne Höhen."""
    from . import elev
    up = down = 0.0
    for seg in routes.segments(pts):                       # 3.125.0: je Teilstück (die Höhe über eine Lücke zählt nicht)
        alts = [p[2] for p in seg if p[2] is not None]
        if len(alts) > 5:
            u, d = elev.ascent(elev.smooth(alts, 3, 3))
            up, down = up + u, down + d
    return up, down


def detect(pts, sport, mode="remove"):
    """Einheitliche Erkennung für Dialog, Tourseite und Anwenden. mode: 'remove' (Lageausreißer entfernen) oder 'interpolate' (auf die
    Verbindungslinie legen). Gibt zurück: pos (Indizes in pts), base (Punkte nach Lagekorrektur), alt (Indizes in base), fixed (base mit
    angeglichener Höhe; Höhenausreißer werden immer interpoliert, die Lage bleibt)."""
    k = kind(sport)
    pos = find_spikes(pts, SPIKE_KMH[k])
    ps = set(pos)
    base = interpolate(pts, pos) if mode == "interpolate" else [p for i, p in enumerate(pts) if i not in ps]
    alt = find_alt_spikes(base, k)
    fixed = interpolate(base, alt, alt_only=True) if alt else base
    return {"pos": pos, "base": base, "alt": alt, "fixed": fixed}


def _runs(idx, pts):
    """Aufeinanderfolgende Indizes zu Stellen zusammenfassen: [{i0,i1,n,at}]."""
    runs, i = [], 0
    while i < len(idx):
        k = i
        while k + 1 < len(idx) and idx[k + 1] == idx[k] + 1:
            k += 1
        runs.append({"i0": idx[i], "i1": idx[k], "n": k - i + 1, "at": [round(pts[idx[i]][0], 5), round(pts[idx[i]][1], 5)]})
        i = k + 1
    return runs


def outliers(tid):
    """Leichte Abfrage für die Tourseite: Stellen mit Ausreißern (Lage und Höhe), ob schon angeglichen. Nichts wird verändert."""
    tid = str(tid)
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    if not t:
        raise KeyError(tid)
    fx = db.one("SELECT * FROM track_fix WHERE id=?", (tid,))
    pts = _load(tid, fixed=bool(fx), gaps=False)
    if not pts or len(pts) < 5:
        return {"n": 0, "pos": [], "alt": [], "fixed": bool(fx)}
    d = detect(pts, t["sport"])
    alt_runs = _runs(d["alt"], d["base"])
    for r in alt_runs:
        r["dh"] = round(max(abs((d["base"][x][2] or 0) - (d["fixed"][x][2] or 0)) for x in range(r["i0"], r["i1"] + 1)))
    return {"n": len(d["pos"]) + len(d["alt"]), "n_pos": len(d["pos"]), "n_alt": len(d["alt"]), "pos": _runs(d["pos"], pts), "alt": alt_runs,
            "fixed": bool(fx), "applied": {"spikes": fx["removed"], "alt": (fx["alt_n"] or 0), "excluded": fx["excluded"] or 0, "rm": fx["rm_n"] or 0, "cuts": len(_saved_cuts(fx))} if fx else None}


def analyse(tid):
    tid = str(tid)
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    if not t:
        raise KeyError(tid)
    fx = db.one("SELECT * FROM track_fix WHERE id=?", (tid,))
    pts = _load(tid, fixed=bool(fx), gaps=False)
    if not pts or len(pts) < 5:
        raise RuntimeError("Für diese Tour liegt keine Strecke vor (Verwaltung → Touren holen → Komoot „Fehlende Strecken holen“).")
    peak, sustain = LIMITS[kind(t["sport"])]
    has_t = pts[0][3] is not None and pts[-1][3] is not None
    det = detect(pts, t["sport"])
    bad = det["pos"]
    keep = det["fixed"]                                    # ohne Lageausreißer, Höhenausreißer angeglichen
    tm = timing(pts, t["sport"])
    fast = find_fast(keep, sustain) if has_t and not tm["uniform"] else []      # bei erfundenen Zeitstempeln lässt sich Tempo nicht beurteilen
    up_keep = asc(keep)[0]
    for k, f in enumerate(fast):
        f["id"] = k
        f["line"] = _line(keep, f["i0"], f["i1"])
        f["up_d"] = round(max(0.0, up_keep - asc(cut_track(keep, [f]))[0]))      # um so viel sinkt der Aufstieg, wenn der Weg aus dem Track entfernt wird
        dr, pr = plan_cut(keep, [f])
        f["trim"] = trim_kind(keep, f) if len(keep) - len(dr) >= 5 else None          # 'end'/'start': wird gekürzt (keine Lücke); sonst Lücke in der Mitte
        f["m_rm"], f["s_rm"] = (round(v) for v in pair_sums(keep, pr))          # Länge und Zeit, die mit „auch aus dem Track entfernen“ wegfallen (bei Kürzen inkl. Parkplatz)
    bset = set(bad)
    oi = [i for i in range(len(pts)) if i not in bset]       # Punktnummer im Original zu jeder Nummer in keep
    for f in fast:
        f["o0"], f["o1"] = oi[f["i0"]], oi[f["i1"]]
    runs = _runs(bad, pts)                                 # Ausreißer zu Gruppen zusammenfassen
    alt_runs = _runs(det["alt"], det["base"])
    up0, down0 = asc(pts)
    up1, down1 = asc(keep)
    step = max(1, len(pts) // 800)
    jit, raw = jitter_m(keep)
    dur_now = (t["dur_s"] or 0)
    from .gpxtools import TZ
    from datetime import datetime
    st = datetime.fromtimestamp(t["start_ts"] or 0, TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    d0 = int(st.timestamp())
    ph = db.one("SELECT COUNT(*) n, MIN(taken_ts) a, MAX(taken_ts) b FROM photos WHERE COALESCE(dated,1)=1 AND taken_ts IS NOT NULL AND "
                "(tour_id=? OR (taken_ts>=? AND taken_ts<?))", (tid, d0, d0 + 86400))
    photos_info = {"n": ph["n"], "first": ph["a"], "last": ph["b"]} if ph and ph["n"] >= 2 and ph["b"] - ph["a"] >= 600 else None
    at, an = anchor_times(pts, _photo_rows(t))
    anchors = {"n": an, "start": int(at[0]), "end": int(at[-1]), "dur_s": int(at[-1] - at[0])} if at else None
    return {"anchors": anchors, "photos": photos_info, "start_ts": t["start_ts"], "timing": tm, "jitter_m": round(jit), "raw_m": round(raw), "spike_m": round(sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) - raw),
            "dur_s": round(fx["orig_dur"] if fx else dur_now),"id": tid, "sport": t["sport"], "kind": kind(t["sport"]), "has_time": has_t, "n": len(pts),
            "limit_peak": peak, "limit_sustain": sustain, "spikes": runs, "n_spikes": len(bad), "fast": fast,
            "alt_spikes": alt_runs, "n_alt": len(det["alt"]), "limit_alt_ms": ALT_MS[kind(t["sport"])], "up_m": (fx["orig_up"] if fx and fx["orig_up"] is not None else t["up_m"]), "up_delta": round(up0 - up1), "down_delta": round(down0 - down1),
            "elev_fixed": bool(db.one("SELECT 1 x FROM elev_fix WHERE id=?", (tid,))),
            "line": [[round(p[0], 5), round(p[1], 5)] for p in pts[::step]],
            "dist_km": round((fx["orig_dist"] if fx else t["dist_m"] or 0) / 1000, 2),
            "now_km": round((t["dist_m"] or 0) / 1000, 2), "fixed": bool(fx),
            "cut": cut_samples(pts, [{"i0": f["o0"], "i1": f["o1"]} for f in fast]), "cuts": _saved_cuts(fx),
            "applied": {"spikes": fx["removed"], "excluded": fx["excluded"], "alt": fx["alt_n"] or 0, "mode": fx["mode"] or "remove", "rm": fx["rm_n"] or 0, "cuts": len(_saved_cuts(fx))} if fx else None}


def _saved_cuts(fx):
    try:
        return [[int(a), int(b)] for a, b in json.loads(fx["cuts"] or "[]")] if fx else []
    except (TypeError, ValueError, KeyError, IndexError):
        return []


PARK_M = 300          # 3.125.0: Bleibt nach einer Fahrt weniger Weg (Parkplatz, Stillstand), gilt sie als am Ende (bzw. Anfang) des Tracks


def trim_kind(pts, f):
    """'end' (die Fahrt reicht bis zum Ende, danach höchstens Stillstand/Parkplatz), 'start' (sie beginnt am Anfang) oder None (mitten im Track)."""
    n = len(pts)
    if sum(hav(pts[x], pts[x + 1]) for x in range(f["i1"], n - 1)) < PARK_M:
        return "end" if f["i0"] >= 4 else None
    if sum(hav(pts[x], pts[x + 1]) for x in range(0, f["i0"])) < PARK_M:
        return "start" if n - f["i1"] >= 5 else None
    return None


def plan_cut(pts, sections=(), marked=(), trim=True):
    """Was beim Entfernen aus dem Track wegfällt: (drop, pairs). drop = Indizes der Punkte, die gelöscht werden; pairs = Nummern x der Strecken
    pts[x]->pts[x+1], die damit aus Länge und Dauer herausfallen (Vereinigung: nichts wird doppelt abgezogen).
    Fahrt in der Mitte: die Punkte zwischen Einstieg und Ausstieg (Lücke). Reicht sie bis zum Ende (oder ab dem Anfang), wird alles danach (davor)
    gekürzt, der Einstieg (Ausstieg) bleibt der letzte (erste) Punkt – ohne Verbindungslinie. marked = Indizes eigener Stücke (manuell)."""
    n = len(pts)
    drop, pairs = set(), set()
    for f in sections:
        k = trim_kind(pts, f) if trim else None
        if k == "end":
            drop.update(range(f["i0"] + 1, n))
            pairs.update(range(f["i0"], n - 1))
        elif k == "start":
            drop.update(range(0, f["i1"]))
            pairs.update(range(0, f["i1"]))
        else:
            drop.update(range(f["i0"] + 1, f["i1"]))
            pairs.update(range(f["i0"], f["i1"]))
    m = set(marked)
    if m:
        drop |= m
        pairs.update(x for x in range(n - 1) if x in m or x + 1 in m)
    return drop, pairs


FAHRT_KINDS = ("walk", "run", "bike")      # 3.126.0: nur Sportarten, bei denen Dauertempo (LIMITS) eine Fahrt verrät; Ski, Gleitschirm & Co. (kind „other“) werden nie als Fahrt gemeldet
FAHRT_REST_M = 1000        # 3.126.0: Nach dem Abschneiden müssen mindestens so viele Meter echter Weg bleiben (sonst ist die ganze Tour eine Fahrt: Sportart prüfen, nicht kürzen)
FAHRT_REGEL = f"fahrt2:{PARK_M}:{FAHRT_REST_M}:{','.join(FAHRT_KINDS)}:{FAHRT_FAKTOR}:{FAHRT_MITTE}:{FAHRT_RAND}:{FAHRT_PUNKTE}:{SPRUNG_KMH}:{SPRUNG_S}"      # fließt in die Cache-Kennung der Datenpflege ein (Regeln geändert -> neu prüfen)


def fahrten(tid, mode="interpolate"):
    """3.126.0: Fahrten (Auto, Bus, Seilbahn) am Track einer Tour für die Datenpflege; nichts wird verändert. Rechnet wie `apply` (gleiche Ausreißer-Bereinigung, gleiche
    Nummern k der schnellen Abschnitte), damit k dort als `exclude`/`remove_track` passt. Leer: Sportart mit hohem Tempo, schon korrigiert (track_fix), keine Zeiten oder erfundene Zeiten.
    Je Fahrt: k, art ('ende' | 'anfang' | 'mitte'), m, s, avg (km/h), ts (Beginn, Unix), wert (km/h der Tour ohne die Fahrt oder None), eindeutig (Ende/Anfang, danach höchstens
    Parkplatz – bleibt Weg übrig)."""
    tid = str(tid)
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    if not t or kind(t["sport"]) not in FAHRT_KINDS or db.one("SELECT 1 x FROM track_fix WHERE id=?", (tid,)):
        return []
    pts = _load(tid, gaps=False)
    if not pts or len(pts) < 5 or pts[0][3] is None or pts[-1][3] is None:
        return []
    if timing(pts, t["sport"])["uniform"]:
        return []
    keep = detect(pts, t["sport"], mode)["fixed"]
    fast = find_fast(keep, LIMITS[kind(t["sport"])][1])
    out = []
    for k, f in enumerate(fast):
        if not f["fahrt"]:                                  # 3.126.1: nur sichere Fahrten; die übrigen bleiben Kandidaten im Dialog (k bleibt die Nummer dort)
            continue
        tk = trim_kind(keep, f)
        dr, pr = plan_cut(keep, [f])
        if len(keep) - len(dr) < 5:
            tk = None
        elif tk == "end" and sum(hav(keep[x], keep[x + 1]) for x in range(0, f["i0"])) < FAHRT_REST_M:
            tk = None
        elif tk == "start" and sum(hav(keep[x], keep[x + 1]) for x in range(f["i1"], len(keep) - 1)) < FAHRT_REST_M:
            tk = None
        m_rm, s_rm = pair_sums(keep, pr)
        d_rest = (t["dist_m"] or 0) - m_rm
        s_rest = (t["dur_s"] or 0) - s_rm
        out.append({"k": k, "art": {"end": "ende", "start": "anfang"}.get(trim_kind(keep, f), "mitte"), "m": f["m"], "s": f["s"], "avg": f["avg"], "ts": (t["start_ts"] or 0) + f["t0"],
                    "wert": round(d_rest / s_rest * 3.6, 1) if d_rest > 0 and s_rest > 60 else None, "eindeutig": tk is not None})
    return out


def fahrt_eindeutig(fl):
    """True, wenn alle Fahrten der Liste eindeutig am Ende/Anfang liegen (nur dann kürzt der Sammelknopf; sonst entscheidet der Nutzer im Dialog)."""
    return bool(fl) and all(f["eindeutig"] for f in fl)


def fahrt_kuerzen(tid, mode="interpolate"):
    """3.126.0: schneidet die eindeutigen Fahrten am Ende/Anfang ab (wie im Dialog: herausgerechnet und aus dem Track entfernt, Original bleibt). Nie eine Fahrt in der Mitte:
    gibt es eine, geschieht nichts. -> Ergebnis von `apply` oder None."""
    fl = fahrten(tid, mode)
    if not fahrt_eindeutig(fl):
        return None
    ks = [f["k"] for f in fl]
    return apply(tid, True, ks, False, None, None, False, mode, remove_track=ks)


def build_out(pts, drop):
    """Punkte ohne `drop`; der erste Punkt hinter einem entfernten Stück (mit einem Punkt davor) bekommt die Lückenmarke (fünfter Wert 1)."""
    out, pending = [], False
    for i, p in enumerate(pts):
        if i in drop:
            pending = pending or bool(out)
            continue
        q = list(p[:4])
        if pending:
            q.append(1)
        pending = False
        out.append(q)
    return out


def pair_sums(pts, pairs):
    """(Meter, Sekunden) der Strecken x->x+1 aus `pairs` (Zeit nur, wo beide Punkte eine haben)."""
    m = sum(hav(pts[x], pts[x + 1]) for x in pairs)
    s = sum((pts[x + 1][3] - pts[x][3]) / 1000 for x in pairs if pts[x][3] is not None and pts[x + 1][3] is not None)
    return m, s


def cut_track(pts, sections):
    """Kopie der Punkte ohne den Weg der Abschnitte (Lücke in der Mitte, gekürzt am Ende/Anfang), mit Lückenmarke (siehe plan_cut/build_out).
    Zeitstempel bleiben unverändert; es wird nichts interpoliert."""
    return build_out(pts, plan_cut(pts, sections)[0])


def valid_cuts(cuts, n):
    """Eigene Stücke prüfen: [[von, bis], …] (Punktnummern des Originals, beide enthalten). -> bereinigte Liste, sortiert."""
    out = []
    for c in cuts or []:
        try:
            a, b = int(c[0]), int(c[1])
        except (TypeError, ValueError, IndexError):
            raise ValueError("Ungültiges Stück")
        if not 0 <= a <= b < n:
            raise ValueError("Ungültiges Stück")
        out.append([a, b])
    if len(out) > 50:
        raise ValueError("Zu viele Stücke")
    return sorted(out)


def cut_samples(pts, fast=(), n=240):
    """Stützstellen für „Stück entfernen“: Punktnummern (höchstens n plus Anfang, Ende und Fahrt-Grenzen) mit Kilometer, Sekunden seit Start,
    Höhe und Lage – der Dialog wählt daraus; der Server rechnet mit den echten Punktnummern."""
    m = len(pts)
    step = max(1, m // n)
    idx = set(range(0, m, step)) | {0, m - 1}
    for f in fast:
        idx.update(x for x in (f["i0"], f["i0"] + 1, f["i1"], f["i1"] - 1) if 0 <= x < m)
    idx = sorted(idx)
    cum, acc = {}, 0.0
    last = 0
    for i in idx:
        acc += sum(hav(pts[x], pts[x + 1]) for x in range(last, i))
        cum[i], last = acc, i
    return {"n": m, "idx": idx, "km": [round(cum[i] / 1000, 3) for i in idx], "t": [None if pts[i][3] is None else round(pts[i][3] / 1000) for i in idx],
            "alt": [None if pts[i][2] is None else round(pts[i][2]) for i in idx], "pos": [[round(pts[i][0], 5), round(pts[i][1], 5)] for i in idx]}


def _photo_rows(t):
    from .gpxtools import TZ
    from datetime import datetime
    d0 = int(datetime.fromtimestamp(t["start_ts"] or 0, TZ).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    return db.query("SELECT taken_ts, lat, lng FROM photos WHERE lat IS NOT NULL AND lng IS NOT NULL AND taken_ts IS NOT NULL AND COALESCE(dated,1)=1 "
                    "AND (tour_id=? OR (taken_ts>=? AND taken_ts<?))", (t["id"], d0, d0 + 86400))


def anchor_times(pts, rows, max_m=150):
    """Zeit jedes Trackpunkts aus Fotos mit Aufnahmeort: Ein Foto, das auf dem Track liegt, verrät, wann man dort war.
    Zwischen den Fotos wird entlang der Strecke linear interpoliert, davor und danach mit dem Tempo des nächsten Abschnitts.
    Gibt (Zeiten absolut in s, Anzahl Anker) oder (None, 0) zurück."""
    n = len(pts)
    cum = [0.0]
    for i in range(n - 1):
        cum.append(cum[-1] + hav(pts[i], pts[i + 1]))
    cand = {}
    for r in rows:
        best, bi = None, None
        for i in range(0, n, max(1, n // 4000)):
            d = hav((r["lat"], r["lng"]), pts[i])
            if best is None or d < best:
                best, bi = d, i
        if best is not None and best <= max_m:
            cand.setdefault(bi, []).append(r["taken_ts"])
    items = sorted((cum[i], min(v)) for i, v in cand.items())
    # nur zeitlich zur Strecke passende Anker behalten (längste wachsende Folge)
    best_seq = []
    seqs = []
    for k, it in enumerate(items):
        seqs.append(max((seqs[j] for j in range(k) if items[j][1] < it[1] and items[j][0] < it[0]), key=len, default=[]) + [it])
        if len(seqs[-1]) > len(best_seq):
            best_seq = seqs[-1]
    if len(best_seq) < 3 or best_seq[-1][1] - best_seq[0][1] < 600:
        return None, len(best_seq)
    A = best_seq
    pace = lambda a, b: min(3.0, max(0.3, (b[1] - a[1]) / max(1.0, b[0] - a[0])))
    p0, p1 = pace(A[0], A[1]), pace(A[-2], A[-1])
    out, k = [], 0
    for c in cum:
        if c <= A[0][0]:
            out.append(A[0][1] - (A[0][0] - c) * p0)
        elif c >= A[-1][0]:
            out.append(A[-1][1] + (c - A[-1][0]) * p1)
        else:
            while A[k + 1][0] < c:
                k += 1
            f = (c - A[k][0]) / max(1e-6, A[k + 1][0] - A[k][0])
            out.append(A[k][1] + f * (A[k + 1][1] - A[k][1]))
    return out, len(A)


def diagnose(tid):
    """Kurze Ursachenliste für eine auffällige Tour (leer = Track unauffällig, dann liegt es wohl an der Sportart)."""
    try:
        t = db.one("SELECT * FROM tours WHERE id=?", (str(tid),))
        pts = _load(tid, fixed=bool(db.one("SELECT 1 x FROM track_fix WHERE id=?", (str(tid),))), gaps=False) if t else None
        if not t or not pts or len(pts) < 5:
            return None
        peak, sustain = LIMITS[kind(t["sport"])]
        out = []
        tm = timing(pts, t["sport"])
        if tm["uniform"]:
            out.append("Zeitangaben nicht aufgezeichnet (überall gleiches Tempo) – Dauer korrigieren")
        det = detect(pts, t["sport"])
        bad = det["pos"]
        if bad:
            out.append(f"{len(bad)} GPS-Ausreißer")
        if det["alt"]:
            out.append(f"{len(det['alt'])} Höhen-Ausreißer")
        if pts[0][3] is not None and not tm["uniform"]:
            keep = det["base"]
            fast = find_fast(keep, sustain)
            nf = sum(1 for f in fast if f.get("fahrt"))                  # 3.126.2: nur sichere Fahrten heißen Fahrt (Regel 77), die übrigen sind Kandidaten
            nk = len(fast) - nf
            if nf:
                out.append(f"{nf} Abschnitt{'e' if nf > 1 else ''} mit Fahrt-Tempo (Seilbahn, Bus, Auto?)")
            if nk:
                out.append(f"{nk} schnelle{'' if nk > 1 else 'r'} Abschnitt{'e' if nk > 1 else ''} (vermutlich keine Fahrt)")
        jit, raw = jitter_m(pts)
        if jit >= 300 and jit >= raw * 0.05:
            out.append(f"GPS-Zittern (Strecke ca. {jit / 1000:.1f}\u00a0km zu lang)".replace(".", ","))
        return out
    except Exception:  # noqa
        return None


def apply(tid, remove_spikes=True, exclude=(), smooth=False, set_dur_s=None, set_start_ts=None, use_anchors=False, mode="remove", remove_track=(), cuts=()):
    """exclude = Nummern der schnellen Abschnitte, die aus Länge und Dauer herausgerechnet werden; remove_track = die davon, deren Weg auch aus dem
    Track (GPX-Datei, Karte) gelöscht wird (nur Abschnitte aus exclude zählen). cuts (3.125.0) = eigene Stücke [[von, bis], …] (Punktnummern des
    Originals, beide enthalten), die als Lücke (Mitte) bzw. durch Kürzen (Anfang/Ende) aus dem Track fallen; sie zählen nicht in Länge und Dauer."""
    tid = str(tid)
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    if not t:
        raise KeyError(tid)
    fx = db.one("SELECT * FROM track_fix WHERE id=?", (tid,))
    local = tracks.gpx_file(tid).exists()
    pts = _load(tid, fixed=bool(fx), gaps=False)
    if not pts or len(pts) < 5:
        raise RuntimeError("Für diese Tour liegt keine Strecke vor")
    cuts = valid_cuts(cuts, len(pts))
    peak, sustain = LIMITS[kind(t["sport"])]
    new_dur = None
    if use_anchors:                                       # Zeit der Trackpunkte aus Fotos mit Aufnahmeort
        at, an = anchor_times(pts, _photo_rows(t))
        if not at:
            raise RuntimeError("Zu wenige Fotos auf dem Track, um die Zeit daraus abzuleiten")
        t0 = at[0]
        pts = [[p[0], p[1], p[2], int((a - t0) * 1000)] for p, a in zip(pts, at)]
        set_start_ts, set_dur_s = int(t0), int(at[-1] - t0)
    if set_dur_s:                                         # Zeitstempel auf die angegebene Dauer strecken (bei nicht aufgezeichneten Zeiten)
        new_dur = int(set_dur_s)
        if not 60 <= new_dur <= 14 * 86400:
            raise ValueError("Unplausible Dauer")
        if pts[-1][3] is None or pts[-1][3] <= 0:
            raise RuntimeError("Der Track hat keine Zeitstempel")
        f = new_dur * 1000 / pts[-1][3]
        pts = [[p[0], p[1], p[2], None if p[3] is None else int(p[3] * f)] for p in pts]
    if mode not in ("remove", "interpolate"):
        raise ValueError("Unbekannte Art der Angleichung")
    marked_src = {i for a, b in cuts for i in range(a, b + 1)}
    work = [p + ["x"] if i in marked_src else p for i, p in enumerate(pts)]        # eigene Stücke vormerken: die Marke wandert mit den Punkten durch die Ausreißer-Korrektur
    if remove_spikes:
        det = detect(work, t["sport"], mode)
        bad, keep, n_alt = set(det["pos"]), det["fixed"], len(det["alt"])
    else:
        bad, keep, n_alt = set(), [list(p) for p in work], 0
    marked = {i for i, p in enumerate(keep) if len(p) > 4 and p[4] == "x"}
    fast = find_fast(keep, sustain) if keep[0][3] is not None else []
    exset = {int(x) for x in exclude}
    ex = [f for k, f in enumerate(fast) if k in exset]
    rm = [f for k, f in enumerate(fast) if k in exset and k in {int(x) for x in remove_track}]
    before = sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    elev_fixed = bool(db.one("SELECT 1 x FROM elev_fix WHERE id=?", (tid,)))      # eine Höhenkorrektur (Geländemodell/Uhr) hat Vorrang: Aufstieg bleibt dann unberührt
    o_up = fx["orig_up"] if fx and fx["orig_up"] is not None else t["up_m"]
    o_down = fx["orig_down"] if fx and fx["orig_down"] is not None else t["down_m"]
    new_up, new_down = o_up, o_down
    drop, _ = plan_cut(keep, rm, marked)                      # nur was aus dem Track fällt …
    _, pairs = plan_cut(keep, ex, (), trim=False)                       # … und was aus Länge und Dauer fällt (Wertung); Vereinigung, nichts doppelt
    pairs |= plan_cut(keep, rm, marked)[1]
    out = build_out(keep, drop)                              # Länge und Dauer unten rechnen mit keep und den Strecken in `pairs`: eine Verbindung über die Lücke zählt nicht
    if len(out) < 5:
        raise RuntimeError("Nach dem Entfernen blieben zu wenige Punkte übrig")
    changed = bool(bad or n_alt or rm or marked)
    if changed and not elev_fixed:                         # Aufstieg/Abstieg um die Wirkung der Ausreißer und des entfernten Wegs verringern (gleiche Rechnung vorher/nachher)
        u0, d0 = asc(pts)
        u1, d1 = asc(out)
        new_up = max(0.0, (o_up or 0) - (u0 - u1))
        new_down = max(0.0, (o_down or 0) - (d0 - d1))
    after = sum(hav(keep[i], keep[i + 1]) for i in range(len(keep) - 1))
    ex_m, ex_s = pair_sums(keep, pairs)
    ex_s = round(ex_s)
    o_dist = fx["orig_dist"] if fx else t["dist_m"]
    o_dur = fx["orig_dur"] if fx else t["dur_s"]
    # Länge: Original-Wert um die entfernten Sprünge und Fahrten verringern (die gespeicherte Länge kann von der Punktesumme abweichen)
    jit = jitter_m(keep)[0] if smooth else 0.0
    dist = max(0.0, (o_dist or 0) - (before - after) - ex_m - jit)
    dur = max(0.0, ((new_dur if new_dur else (o_dur or 0)) - ex_s))
    # Zeit: wird am Anfang gekürzt, beginnt die Tour später (Zeiten neu auf den neuen Start bezogen); am Ende gekürzt endet sie früher
    o_start = fx["orig_start"] if fx and fx["orig_start"] else t["start_ts"]
    o_end = fx["orig_end"] if fx and fx["orig_end"] else t["end_ts"]
    start_eff = int(set_start_ts) if set_start_ts else (o_start if fx and fx["orig_start"] else t["start_ts"])
    head_cut = bool(drop) and min((i for i in range(len(keep)) if i not in drop), default=0) > 0
    tail_cut = bool(drop) and max((i for i in range(len(keep)) if i not in drop), default=0) < len(keep) - 1
    if head_cut and out[0][3]:
        sh = int(out[0][3] // 1000)
        if sh > 0:
            out = [[p[0], p[1], p[2], None if p[3] is None else p[3] - sh * 1000] + p[4:] for p in out]
            start_eff = (start_eff or 0) + sh
    end_eff = None
    if new_dur:
        end_eff = (start_eff or 0) + new_dur
    elif tail_cut and out[-1][3] is not None and start_eff:
        end_eff = start_eff + int(out[-1][3] // 1000)
    elif fx and o_end and ((fx["rm_n"] or 0) or _saved_cuts(fx)):
        end_eff = o_end                                    # vorher am Ende gekürzt, jetzt nicht mehr: Originalende
    if not fx:                                            # Original sichern
        if local:
            orig_gpx(tid).write_text(tracks.gpx_file(tid).read_text(encoding="utf-8"), encoding="utf-8")
        else:
            routes.D.mkdir(parents=True, exist_ok=True)
            orig_path(tid).write_text(json.dumps(pts))
    t = dict(t)
    if start_eff:
        t["start_ts"] = int(start_eff)
    if local:
        hsrc = orig_gpx(tid) if orig_gpx(tid).exists() else tracks.gpx_file(tid)       # Puls der Originaldatei (bei erneutem Anwenden stehen in der Arbeitsdatei die entfernten Stücke nicht mehr)
        hr = tracks.hr_series(tid, hsrc.read_text(encoding="utf-8", errors="ignore"))
        new_gpx = build_gpx(t, out)
        if hr:
            new_gpx = tracks.merge_hr(new_gpx, hr)[0]
        tracks.gpx_file(tid).write_text(new_gpx, encoding="utf-8")
    routes.store(tid, [tuple(p) for p in out])
    cur_t = db.one("SELECT start_ts, end_ts FROM tours WHERE id=?", (tid,))
    o_end = fx["orig_end"] if fx and fx["orig_end"] else cur_t["end_ts"]
    o_start = fx["orig_start"] if fx and fx["orig_start"] else cur_t["start_ts"]
    with db.cur() as c:
        c.execute("INSERT OR REPLACE INTO track_fix(id,orig_dist,orig_dur,dist,dur,removed,excluded,ts,orig_end,orig_start,orig_up,orig_down,mode,alt_n,rm_n,up,down,cuts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (tid, o_dist, o_dur, dist, dur, len(bad), len(ex), int(time.time()), o_end, o_start, o_up, o_down, mode, n_alt, len(rm),
                   new_up if changed and not elev_fixed else None, new_down if changed and not elev_fixed else None, json.dumps(cuts) if cuts else None))
        c.execute("UPDATE tours SET dist_m=?,dur_s=? WHERE id=?", (dist, dur, tid))
        if not elev_fixed and changed:
            c.execute("UPDATE tours SET up_m=?,down_m=? WHERE id=?", (new_up, new_down, tid))
        start_moved = bool(start_eff) and int(start_eff) != cur_t["start_ts"]
        if start_moved:
            c.execute("UPDATE tours SET start_ts=? WHERE id=?", (int(start_eff), tid))
        end_moved = end_eff is not None and int(end_eff) != cur_t["end_ts"]
        if end_moved:
            c.execute("UPDATE tours SET end_ts=? WHERE id=?", (int(end_eff), tid))
    if new_dur or set_start_ts or start_moved or end_moved:
        try:
            from . import photos
            photos.assign_all()
        except Exception:  # noqa
            pass
    return {"dist_m": dist, "orig_dist": o_dist, "dur_s": dur, "orig_dur": o_dur, "removed": len(bad), "alt_fixed": n_alt, "excluded": len(ex), "track_removed": len(rm), "cuts": len(cuts),
            "dropped": len(drop), "gaps": sum(1 for p in out if len(p) > 4 and p[4] == 1), "jitter_m": jit, "up_m": new_up, "orig_up": o_up, "mode": mode}


def build_gpx(t, pts):
    from datetime import datetime, timezone
    from xml.sax.saxutils import escape
    start = t["start_ts"]
    fmt = lambda ts: datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = []
    for p in pts:
        ele = f"<ele>{p[2]}</ele>" if p[2] is not None else ""
        tm = f"<time>{fmt(int(start + p[3] / 1000))}</time>" if p[3] is not None else ""
        if len(p) > 4 and p[4] == 1 and body:               # 3.125.0: Lücke = neues Teilstück (GPX-Standard: mehrere <trkseg>), mit Marke für Meine Touren
            body.append(f"</trkseg>{gpxtools.GAP_MARK}<trkseg>")
        body.append(f'<trkpt lat="{p[0]}" lon="{p[1]}">{ele}{tm}</trkpt>')
    name = escape(t["name"] or str(t["id"]))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Meine Touren" xmlns="http://www.topografix.com/GPX/1/1">\n'
            f"<metadata><name>{name}</name><time>{fmt(start)}</time></metadata>\n"
            f"<trk><name>{name}</name><type>{t['sport'] or 'hike'}</type><trkseg>\n" + "\n".join(body) + "\n</trkseg></trk></gpx>\n")


def restore(tid):
    tid = str(tid)
    fx = db.one("SELECT * FROM track_fix WHERE id=?", (tid,))
    if not fx:
        return False
    pts = None
    if orig_gpx(tid).exists():
        txt = orig_gpx(tid).read_text(encoding="utf-8")
        tracks.gpx_file(tid).write_text(txt, encoding="utf-8")
        pts = [tuple(p) for p in tracks.points_from_gpx(txt)]
        orig_gpx(tid).unlink()
    elif orig_path(tid).exists():
        pts = [tuple(p) for p in json.loads(orig_path(tid).read_text())]
        orig_path(tid).unlink()
    if pts:
        routes.store(tid, pts)
    with db.cur() as c:
        c.execute("UPDATE tours SET dist_m=?,dur_s=? WHERE id=?", (fx["orig_dist"], fx["orig_dur"], tid))
        if fx["orig_up"] is not None and not c.execute("SELECT 1 FROM elev_fix WHERE id=?", (tid,)).fetchone():
            c.execute("UPDATE tours SET up_m=?,down_m=? WHERE id=?", (fx["orig_up"], fx["orig_down"], tid))
        if fx["orig_end"]:
            c.execute("UPDATE tours SET end_ts=? WHERE id=?", (fx["orig_end"], tid))
        if fx["orig_start"]:
            c.execute("UPDATE tours SET start_ts=? WHERE id=?", (fx["orig_start"], tid))
        c.execute("DELETE FROM track_fix WHERE id=?", (tid,))
    return True


def drop(tid):
    """Korrektur verwerfen, ohne Werte zurückzuschreiben (Komoot-Daten werden gerade frisch geladen)."""
    tid = str(tid)
    orig_path(tid).unlink(missing_ok=True)
    db.execute("DELETE FROM track_fix WHERE id=?", (tid,))


def reapply(komoot_tours):
    """Nach dem Neuladen der Tourenliste von Komoot: Korrektur erhalten, solange Komoot die Länge nicht selbst geändert hat."""
    k = {str(t["id"]): t for t in komoot_tours}
    for f in db.query("SELECT * FROM track_fix"):
        t = k.get(f["id"])
        if t is None:
            continue                                      # lokale Tour (nicht von Komoot): bleibt
        if abs((t["dist_m"] or 0) - (f["orig_dist"] or 0)) < 1:
            db.execute("UPDATE tours SET dist_m=?,dur_s=? WHERE id=?", (f["dist"], f["dur"], f["id"]))
            if f["up"] is not None and not db.one("SELECT 1 x FROM elev_fix WHERE id=?", (f["id"],)):      # 3.124.0: Aufstieg aus dem bereinigten Track (Höhenkorrektur hat Vorrang)
                db.execute("UPDATE tours SET up_m=?,down_m=? WHERE id=?", (f["up"], f["down"], f["id"]))
        else:
            drop(f["id"])
            for p in (routes.path_full(f["id"]), routes.path_small(f["id"])):
                p.unlink(missing_ok=True)
