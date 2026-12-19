"""Datenpflege (3.87.0; seit 3.96.0 die EINE Seite für alle Prüfungen): Verwaltung → Daten & Pflege.

Eine Quelle für jede Zahl: `_lage()` zählt jede Prüfung genau einmal (doppelte Touren, unplausible Touren, Standardnamen, fehlende Strecken: `more`;
auffällige Höhe: `elev.suspicious` plus die offenen Höhen-Auffälligkeiten der Genauigkeit der Uhren; Regionen; Fotos). Die frühere Seite „Prüfen & Aufräumen“ (#/check)
gibt es nicht mehr; ihr Endpunkt /api/check bleibt für alte Clients und rechnet mit denselben Funktionen (auch die Höhe kommt von hier: `ids_hoehe`).
Beheben ruft dieselben Funktionen auf wie die Einzelknöpfe (trackfix.apply, elev.fix, extras.geo_fill) – nur gesammelt, als Hintergrundauftrag mit Fortschritt, abbrechbar und mit Protokoll.

* Nur sicher und rückgängig: Ausreißer angleichen (Original bleibt, trackfix), Höhe korrigieren (Geländemodell, Original bleibt, elev), fehlende Orte ergänzen (fügt nur hinzu).
  Nie wird eine Tour oder ein Foto gelöscht; doppelte Touren, unplausible Touren, Standardnamen usw. werden nur angezeigt, entschieden wird einzeln in der Detailansicht der Zeile
  (`liste()` liefert dafür je Prüfung, was die Einzelaktionen brauchen: Paare, Grund und Vorschlag, Sportart).
* Leistung: Die Zählungen lesen keine Strecke. Nur „Ausreißer“ braucht die Strecken; das rechnet der Auftrag „Strecken prüfen“ im Hintergrund, je Tour einmal (wieder nur,
  wenn sich die Datei oder die Grenzen ändern), und speichert das Ergebnis in `datenpflege_scan` (Anzeige „zuletzt geprüft“). Die Zählung ist das gespeicherte Ergebnis;
  vor dem Ändern wird jede Tour noch einmal frisch erkannt.
* Rückgängig: `datenpflege_lauf` merkt sich je Tour und Lauf, was geändert wurde (mit dem Zeitstempel der Korrektur). Rückgängig stellt nur Touren wieder her, deren Korrektur
  noch genau die dieses Laufs ist (hat jemand sie inzwischen von Hand geändert oder zurückgenommen, bleibt sie unberührt)."""
import hashlib
import json
import time
import uuid

from fastapi import APIRouter, HTTPException

from . import config, ctx, db, devbatch, devquality, elev, extras, jobs, more, routes, sport_umzug, sportnamen, trackfix, tracks
from .jobs import log, progress

router = APIRouter()

LABEL_PRUEFEN = "Datenpflege: Strecken prüfen"
LABEL_BEHEBEN = "Datenpflege: Sinnvolles beheben"
CAP_AUSREISSER = 200          # je Lauf (die Höhe nimmt die Obergrenze der Sammel-Korrektur: quality_batch_max, Kacheln: quality_tile_max)
CAP_NAMEN = 500               # je Lauf (kein Netz, nur die Namen)
CAP_REGION = 100              # je Lauf (eine Anfrage pro Sekunde bei OpenStreetMap)
FAIL_STREAK = 5
GRUND_NAME = {"nicht_gefunden": "Tour nicht gefunden", "komoot": "Komoot-Tour: wird nie automatisch umbenannt", "eigener_name": "Name ist inzwischen ein eigener oder passt schon"}
GRUND_LOG = {"ohne_strecke": "keine gespeicherte Strecke", "wenig_punkte": "Strecke hat zu wenige Punkte", "kein_dem": "Geländekacheln fehlen oder kein Internet",
             "steil_echt": "Aufstieg trotz Geländemodell hoch (wahrscheinlich echt)", "fehler": "Berechnung nicht möglich"}
LISTE_MAX = 200
PROTOKOLL_MAX = 20
FIX_KINDS = ("ausreisser", "hoehe", "region", "namen_sport", "fahrt")
_REQ = {}                     # Benutzer -> {"batch", "kategorien"}
_FETCH = None                 # nur für Tests: Ersatz für die Ortssuche


def ensure():
    db.execute("CREATE TABLE IF NOT EXISTS datenpflege_scan (tour_id TEXT PRIMARY KEY, sig TEXT, n_pos INTEGER, n_alt INTEGER, ts INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS datenpflege_lauf (batch_id TEXT, tour_id TEXT, kind TEXT, ts INTEGER, fix_ts INTEGER, n_pos INTEGER, n_alt INTEGER, sig TEXT, "
               "state TEXT, PRIMARY KEY(batch_id, tour_id, kind))")
    if "fahrt" not in {r["name"] for r in db.query("PRAGMA table_info(datenpflege_scan)")}:        # 3.126.0: gefundene Fahrten am Track (JSON, leer = keine)
        db.execute("ALTER TABLE datenpflege_scan ADD COLUMN fahrt TEXT")
    db.execute("CREATE TABLE IF NOT EXISTS datenpflege_hoehe (tour_id TEXT PRIMARY KEY, art TEXT, grund TEXT, detail TEXT, sig INTEGER, ts INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS datenpflege_still (tour_id TEXT, kat TEXT, ts INTEGER, PRIMARY KEY(tour_id, kat))")        # 3.127.0: „Nicht mehr anzeigen“ (dauerhaft, je Prüfung)


# ------------------------------------------------------------------------------------------------ Zählungen (ohne Strecken zu lesen)
def _limits_sig():
    t = json.dumps([trackfix.SPIKE_KMH, trackfix.SPIKE_MIN_M, trackfix.LOOK, trackfix.ALT_MS, trackfix.ALT_MIN_M, trackfix.ALT_NOTIME_M, trackfix.LIMITS, trackfix.FAHRT_REGEL], sort_keys=True)      # 3.126.0: auch die Regeln der Fahrt-Erkennung
    return hashlib.md5(t.encode()).hexdigest()[:6]


def _sig(tid, sport):
    """Kennung der Strecke einer Tour: Art, Größe und Zeit der Datei, die die Erkennung liest, dazu die Grenzen. Ändert sich eines, wird neu geprüft."""
    p = tracks.gpx_file(tid)
    if not p.exists():
        p = routes.path_full(tid)
    if not p.exists():
        return "ohne"
    st = p.stat()
    return f"{trackfix.kind(sport)}:{st.st_size}:{int(st.st_mtime)}:{_limits_sig()}"


def ids_ausreisser():
    """[(tour_id, n_pos, n_alt)] laut gespeicherter Prüfung, noch nicht angeglichen, neueste zuerst."""
    return [(r["tour_id"], r["n_pos"] or 0, r["n_alt"] or 0) for r in db.query(
        "SELECT s.tour_id, s.n_pos, s.n_alt FROM datenpflege_scan s JOIN tours t ON t.id=s.tour_id "
        "WHERE COALESCE(s.n_pos,0)+COALESCE(s.n_alt,0)>0 AND s.tour_id NOT IN (SELECT id FROM track_fix) ORDER BY t.start_ts DESC")]


def fahrten_gespeichert():
    """{tour_id: [Fahrt, …]} laut gespeicherter Prüfung (3.126.0), nur Touren ohne Korrektur (track_fix) – schon korrigierte werden nicht erneut gemeldet."""
    out = {}
    for r in db.query("SELECT s.tour_id, s.fahrt FROM datenpflege_scan s JOIN tours t ON t.id=s.tour_id WHERE s.fahrt IS NOT NULL AND s.tour_id NOT IN (SELECT id FROM track_fix)"):
        try:
            fl = json.loads(r["fahrt"])
        except ValueError:
            continue
        if fl:
            out[r["tour_id"]] = fl
    return out


def still_ids(kat="unplausibel"):
    """3.127.0: Touren, die der Nutzer in der Datenpflege auf „Nicht mehr anzeigen“ gestellt hat (dauerhaft, ändert nichts an der Tour, ihren Fotos oder ihrer Sichtbarkeit)."""
    return {r["tour_id"] for r in db.query("SELECT tour_id FROM datenpflege_still WHERE kat=?", (kat,))}


def still_liste(kat="unplausibel"):
    """Die Touren dazu (nur noch vorhandene), zuletzt markierte zuerst – für das Werkzeug „Nicht mehr angezeigt“."""
    out = []
    for r in db.query("SELECT s.tour_id, s.ts mark, t.name, t.sport, t.start_ts, t.dist_m FROM datenpflege_still s JOIN tours t ON t.id=s.tour_id WHERE s.kat=? ORDER BY s.ts DESC", (kat,)):
        out.append({"id": r["tour_id"], "name": r["name"] or r["tour_id"], "sport": r["sport"], "ts": r["start_ts"], "km": round((r["dist_m"] or 0) / 1000, 1)})
    return out


def still_setzen(tid, ja, kat="unplausibel"):
    ensure()
    if ja:
        if not db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)):
            raise HTTPException(404, "Tour nicht gefunden")
        db.execute("INSERT OR REPLACE INTO datenpflege_still(tour_id,kat,ts) VALUES(?,?,?)", (tid, kat, int(time.time())))
    else:
        if not db.one("SELECT 1 x FROM datenpflege_still WHERE tour_id=? AND kat=?", (tid, kat)):
            raise HTTPException(404, "Diese Tour ist nicht auf „Nicht mehr anzeigen“ gestellt")
        db.execute("DELETE FROM datenpflege_still WHERE tour_id=? AND kat=?", (tid, kat))
    return {"ok": True, "tour": tid, "still": bool(ja)}


def ids_fahrt(fz=None):
    """Touren, bei denen der Sammelknopf die Fahrt abschneiden darf: alle gefundenen Fahrten liegen eindeutig am Ende oder Anfang (nie in der Mitte)."""
    return [i for i, fl in (fahrten_gespeichert() if fz is None else fz).items() if trackfix.fahrt_eindeutig(fl)]


# Gründe, warum eine Tour mit auffälligem Aufstieg NICHT automatisch behebbar ist (3.105.1). Die Texte stehen in der Oberfläche (68-datenpflege.js, DPF_GRUND).
GRUENDE = ("ohne_strecke", "wenig_punkte", "kein_dem", "steil_echt", "fehler")
MIN_PUNKTE = 5                # wie elev.fix: darunter gibt es keine Höhe zu berechnen


def _punkte(tid):
    """Anzahl der gespeicherten Streckenpunkte (0 = keine Datei oder unlesbar)."""
    try:
        pts = routes.load_or_restore(tid)
    except (OSError, ValueError):
        return 0
    return len(pts) if isinstance(pts, list) else 0


def _hoehe_stand(tid):
    return db.one("SELECT * FROM datenpflege_hoehe WHERE tour_id=?", (tid,))


def hoehe_lage(tours=None):
    """Touren mit auffälligem Aufstieg, getrennt nach dem, was Beheben ausrichten kann (3.105.1; vorher zählte alles als „Vorschlag“, auch was nie ging):
    {"behebbar": [id], "nicht": [(id, grund, detail)], "geprueft": [id]} – jede Liste neueste Tour zuerst.

    Kandidaten wie bisher: nicht in elev_fix und `elev.suspicious` (Gleitschirmflüge nie, siehe dort) oder ein offenes Höhen-Flag der Genauigkeit der Uhren.
    * geprueft: der Nutzer hat die Tour als geprüft markiert (und der Aufstieg ist seitdem derselbe geblieben).
    * nicht behebbar: keine/zu wenige Streckenpunkte, das Geländemodell zeigt selbst einen hohen Aufstieg (Beheben änderte nichts: wahrscheinlich echt, z. B. Seilbahn)
      oder ein früherer Versuch ist gescheitert (Kacheln fehlen/kein Internet, Fehler; gemerkt in `datenpflege_hoehe`, bis es klappt oder jemand es neu versucht).
    * behebbar: alles andere. Nur das zählt als Vorschlag und wird von „Alles Sinnvolle beheben“ angefasst."""
    ensure()
    tours = tours if tours is not None else db.query("SELECT * FROM tours ORDER BY start_ts DESC")
    by = {t["id"]: t for t in tours}
    fixed = {r["id"] for r in db.query("SELECT id FROM elev_fix")}
    cand = {t["id"] for t in tours if t["id"] not in fixed and elev.suspicious(t)}
    dem = {}                                              # Aufstieg laut Gelände aus der gespeicherten Auswertung der Uhren (kein Netz)
    try:
        per, _tours, _asg = devquality._current_rows()
        fh, fg = devquality._fixed_sets()
        am = devquality.acked_map()
        for rows in per.values():
            for r in rows:
                tid = r["tour_id"]
                if r["h_state"] == "ok" and r["up_dem"] is not None:
                    dem[tid] = r["up_dem"]
                if tid in by and tid not in fixed and not elev.ohne_gelaende(by[tid].get("sport")) and any(
                        f["kind"] == "height" for f in devquality.open_flags(r, tid in fh, tid in fg, devquality._ak(am, tid))):
                    cand.add(tid)
    except Exception:  # noqa  (Auswertung der Uhren noch nie gelaufen o. Ä.: dann zählt nur die einfache Regel)
        pass
    marks = {r["tour_id"]: r for r in db.query("SELECT * FROM datenpflege_hoehe")}
    for tid in [k for k, m in marks.items() if m["art"] == "fehlgeschlagen" and (k in fixed or k not in by)]:      # geklappt (oder Tour weg): der Vermerk ist erledigt
        db.execute("DELETE FROM datenpflege_hoehe WHERE tour_id=? AND art='fehlgeschlagen'", (tid,))
        marks.pop(tid)
    out = {"behebbar": [], "nicht": [], "geprueft": []}
    for t in tours:
        tid = t["id"]
        if tid not in cand:
            continue
        m = marks.get(tid)
        if m and m["art"] == "geprueft" and m["sig"] == round(t["up_m"] or 0):
            out["geprueft"].append(tid)
            continue
        n = _punkte(tid)
        if n < MIN_PUNKTE:
            out["nicht"].append((tid, "ohne_strecke" if n == 0 else "wenig_punkte", str(n)))
        elif tid in dem and elev.suspicious({"dist_m": t["dist_m"], "up_m": dem[tid], "sport": t.get("sport")}):
            out["nicht"].append((tid, "steil_echt", str(round(dem[tid]))))
        elif m and m["art"] == "fehlgeschlagen":
            out["nicht"].append((tid, m["grund"], m["detail"] or ""))
        else:
            out["behebbar"].append(tid)
    return out


def ids_hoehe(tours=None):
    """Touren mit auffälligem Aufstieg, die „Beheben“ wirklich angehen kann (= die Vorschläge der Zeile „Auffällige Höhe“). Schon korrigierte, als geprüft markierte und nicht
    behebbare Touren zählen hier nicht (die nicht behebbaren zeigt `hoehe_lage` mit Grund)."""
    return hoehe_lage(tours)["behebbar"]


def hoehe_merken(tid, grund, detail=""):
    """Gescheiterten Versuch merken: die Tour ist ab jetzt „nicht automatisch behebbar“ mit diesem Grund, bis „Noch einmal versuchen“ klappt."""
    ensure()
    db.execute("INSERT OR REPLACE INTO datenpflege_hoehe(tour_id,art,grund,detail,sig,ts) VALUES(?,'fehlgeschlagen',?,?,0,?)", (tid, grund, str(detail)[:120], int(time.time())))


def _kachelgrenze(e, budget):
    """Ist der Versuch nur an der Obergrenze neuer Kacheln je Lauf gescheitert (kein Defekt)? Dann kommt die Tour beim nächsten Lauf wieder dran: die geladenen Kacheln bleiben im Zwischenspeicher."""
    return budget["tiles"] <= 0 and str(e) == "Kachel nicht im Zwischenspeicher"


def hoehe_versuchen(tid):
    """Eine Tour noch einmal aus dem Geländemodell korrigieren (Einzelversuch aus „Ansehen“). -> {"ok": True, up_m, orig_up} oder {"ok": False, grund, detail}; merkt den Ausgang."""
    ensure()
    if not db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)):
        raise HTTPException(404, "Tour nicht gefunden")
    if db.one("SELECT 1 x FROM elev_fix WHERE id=?", (tid,)):
        raise HTTPException(409, "Die Höhe dieser Tour ist schon korrigiert")
    if jobs.get_state().get("running"):
        raise HTTPException(409, "Es läuft gerade ein Job – bitte warten")
    if elev.ohne_gelaende((db.one("SELECT sport FROM tours WHERE id=?", (tid,)) or {}).get("sport")):
        raise HTTPException(409, elev.GELAENDE_GESPERRT)               # 3.106.0: Gleitschirm: die gemessene Flughöhe gilt
    n = _punkte(tid)
    if n < MIN_PUNKTE:
        g = "ohne_strecke" if n == 0 else "wenig_punkte"
        hoehe_merken(tid, g, n)
        return {"ok": False, "grund": g, "detail": str(n)}
    budget = {"tiles": devquality._cfg("quality_tile_max", 60, 0, 600)}
    try:
        r = elev.fix(tid, tile=devquality._tile_factory(budget))
    except devquality.NoDem as e:
        g = ("kein_dem", "Kachelgrenze" if _kachelgrenze(e, budget) else str(e))
        hoehe_merken(tid, *g)
        return {"ok": False, "grund": g[0], "detail": g[1]}
    except Exception as e:  # noqa
        hoehe_merken(tid, "fehler", f"{type(e).__name__}: {e}")
        return {"ok": False, "grund": "fehler", "detail": f"{type(e).__name__}: {str(e)[:80]}"}
    db.execute("DELETE FROM datenpflege_hoehe WHERE tour_id=? AND art='fehlgeschlagen'", (tid,))
    return {"ok": True, "up_m": r["up_m"], "orig_up": r["orig_up"]}


def hoehe_geprueft(tid, ja):
    """Tour dauerhaft aus der Zählung „Auffällige Höhe“ nehmen (ja) oder wieder aufnehmen. Ändert nichts an der Tour; die Markierung gilt, solange der Aufstieg derselbe bleibt."""
    ensure()
    t = db.one("SELECT * FROM tours WHERE id=?", (tid,))
    if not t:
        raise HTTPException(404, "Tour nicht gefunden")
    if ja:
        lage = hoehe_lage()
        if tid not in lage["behebbar"] and tid not in {x[0] for x in lage["nicht"]}:
            raise HTTPException(409, "Diese Tour ist nicht als „Auffällige Höhe“ gemeldet")
        db.execute("INSERT OR REPLACE INTO datenpflege_hoehe(tour_id,art,grund,detail,sig,ts) VALUES(?,'geprueft','','',?,?)", (tid, round(t["up_m"] or 0), int(time.time())))
    else:
        if not db.one("SELECT 1 x FROM datenpflege_hoehe WHERE tour_id=? AND art='geprueft'", (tid,)):
            raise HTTPException(404, "Diese Tour ist nicht als geprüft markiert")
        db.execute("DELETE FROM datenpflege_hoehe WHERE tour_id=?", (tid,))
    return {"ok": True, "tour": tid, "geprueft": bool(ja)}


def namen_sport(tours):
    """3.105.4: Erweiterung von „Noch mit Standardname“: Touren, deren Name genau dem Standardmuster mit dem Wort einer ANDEREN Sportart entspricht (z. B. „Wanderung 19.05.2024 08:57“
    bei Gleitschirm). {"ids": [lokale Touren: Beheben passt den Namen an], "komoot": [Komoot-Touren: werden nie automatisch umbenannt], "neu": {id: Vorschlag}}."""
    ids, komoot, neu = [], [], {}
    for t, v in sportnamen.unpassend(tours):
        neu[t["id"]] = v
        (ids if t.get("source") == "local" else komoot).append(t["id"])
    return {"ids": ids, "komoot": komoot, "neu": neu}


def ids_region():
    return [r["id"] for r in db.query("SELECT id FROM tours WHERE lat IS NOT NULL AND lng IS NOT NULL AND id NOT IN (SELECT id FROM tour_geo) ORDER BY start_ts DESC")]


def strecken_herstellen():
    """3.105.3: Vor dem Zählen fehlende Anzeige-Strecken lokaler Touren still aus der Original-GPX wiederherstellen (kein Netz, schreibt nur die abgeleitete Datei).
    Steht einmal im Protokoll des Auftrags; danach fehlt nichts mehr, es folgt also keine Wiederholung. -> Anzahl."""
    try:
        n = len(tracks.restore_missing_routes())
    except Exception as e:  # noqa  (die Zählung darf daran nie scheitern)
        log(f"Datenpflege: Strecken nicht wiederhergestellt ({type(e).__name__})")
        return 0
    if n:
        log(f"Datenpflege: {n} {'Strecke' if n == 1 else 'Strecken'} aus der Original-GPX wiederhergestellt")
    return n


def _lage():
    """Alle Zählungen und die Listen dahinter (nur Zeilen der Tabellen; keine Strecke wird gelesen – außer dem Aufbau fehlender Anzeige-Strecken aus der Original-GPX, siehe strecken_herstellen)."""
    strecken_herstellen()
    tours = db.query("SELECT * FROM tours ORDER BY start_ts DESC")
    by = {t["id"]: t for t in tours}
    aus = ids_ausreisser()
    hl = hoehe_lage(tours)
    dup = more.duplicates(tours)
    dup_ids = list(dict.fromkeys(x for p in dup for x in (p["a"], p["b"])))
    still = still_ids()                              # 3.127.0: „Nicht mehr anzeigen“ – zählt weder hier noch bei „Alles Sinnvolle beheben“
    imp = [t["id"] for t in more.implausible([t for t in tours if t["id"] not in still], diag=False)]
    fz = {i: fl for i, fl in fahrten_gespeichert().items() if i not in still}
    plus = set(fz) - set(imp)                        # 3.126.0: dieselbe Prüfung – auch Touren, an deren Track eine Fahrt hängt (Auto, Bus), zählen als eine zu entscheidende Tour
    imp = imp + [t["id"] for t in tours if t["id"] in plus]
    namen = [t["id"] for t in tours if more.DEFAULT_NAME.search(t["name"] or "")]
    ns = namen_sport(tours)
    ohne = [t["id"] for t in tours if not routes.path_full(t["id"]).exists() and not tracks.gpx_file(t["id"]).exists()]     # 3.105.3: mit Original-GPX fehlt nichts (sie wurde oben wiederhergestellt)
    ph = db.one("SELECT COUNT(*) n, SUM(tour_id IS NULL) o, SUM(lat IS NULL OR lng IS NULL) l FROM photos")
    return tours, by, {
        "ausreisser": {"ids": [i for i, _a, _b in aus], "n_je": {i: a + b for i, a, b in aus}},
        "hoehe": {"ids": hl["behebbar"], "nicht": hl["nicht"], "geprueft": hl["geprueft"]},      # 3.105.1: „ids“ = nur die wirklich behebbaren (die Vorschläge)
        "region": {"ids": ids_region()},
        "duplikate": {"ids": dup_ids, "paare": dup, "n": len(dup)},          # 3.96.0: gezählt werden die Paare (je Paar eine Entscheidung), wie früher unter „Prüfen“
        "unplausibel": {"ids": imp, "fahrt": fz, "fahrt_fix": ids_fahrt(fz)},
        "namen": {"ids": namen, "sport": ns},
        "ohne_strecke": {"ids": ohne},
        "fotos_ohne_tour": {"n": ph["o"] or 0},
        "fotos_ohne_ort": {"n": ph["l"] or 0},
    }


# (Kennung, behebbar, Ziel eines Links auf eine andere Seite, mit Liste = Detailansicht in der Zeile)
KATEGORIEN = [
    ("ausreisser", True, None, True),
    ("hoehe", True, None, True),
    ("region", True, None, True),
    ("duplikate", False, None, True),
    ("unplausibel", False, None, True),
    ("namen", False, None, True),
    ("ohne_strecke", False, None, True),
    ("fotos_ohne_tour", False, "#/photos", False),
    ("fotos_ohne_ort", False, "#/photos", False),
]


INFO_KATEGORIEN = ("fotos_ohne_ort",)     # 3.94.3: nichts zu beheben, nur ein Hinweis (GPS lässt sich in Fotos nicht nachtragen)


def _aus_key(k):
    return f"datenpflege_hinweis_aus_{k}"     # global in den Einstellungen (wie die übrigen Einstellungen der Verwaltung)


def uebersicht():
    ensure()
    _tours, by, lage = _lage()
    zeilen = []
    for k, fix, link, liste in KATEGORIEN:
        d = lage[k]
        z = {"id": k, "n": d["n"] if "n" in d else len(d["ids"]), "fix": fix, "link": link, "liste": liste}
        if k == "hoehe":                # 3.105.1: ehrlich getrennt – „n“ sind nur die behebbaren Vorschläge; die übrigen stehen mit Grund unter „Ansehen“
            z["n_nicht"], z["n_geprueft"] = len(d["nicht"]), len(d["geprueft"])
            z["liste"] = bool(z["n"] or z["n_nicht"] or z["n_geprueft"])
        if k == "namen":                # 3.105.4: davon passen n Namen nicht zur Sportart (lokal: Beheben passt sie an; Komoot: nie automatisch)
            z["n_sport"], z["n_sport_komoot"] = len(d["sport"]["ids"]), len(d["sport"]["komoot"])
            z["fix"] = bool(z["n_sport"])        # „Alles Sinnvolle beheben“ passt diese Namen an
        if k == "unplausibel":          # 3.126.0: davon n mit Fahrt am Track; Beheben kürzt nur die eindeutigen (Ende/Anfang), nie in der Mitte
            z["n_fahrt"], z["n_fahrt_fix"] = len(d["fahrt"]), len(d["fahrt_fix"])
            z["fix"] = bool(z["n_fahrt_fix"])
        if k == "fotos_ohne_tour":      # 3.127.0: davon gehören n zu ausgeblendeten Touren (Aufnahmezeit im Zeitfenster einer ausgeblendeten Tour) – Einblenden holt sie zurück
            z["n_ausgeblendet"] = fotos_ausgeblendet()
        if k == "ohne_strecke":         # 3.105.3: Komoot-Touren holen die Strecke bei Komoot, lokale Touren ohne Original-GPX nur über eine Datei (zwei Hilfetexte)
            z["n_lokal"] = sum(1 for i in d["ids"] if (by.get(i) or {}).get("source") == "local")
        if k in INFO_KATEGORIEN:        # 3.94.3: reiner Hinweis, kein Problem (zählt nicht als Vorschlag); darf ausgeblendet werden
            z["info"] = True
            z["aus"] = bool(db.get_int(_aus_key(k), 0))
        zeilen.append(z)
    total = db.one("SELECT COUNT(*) n FROM tours")["n"]
    ungeprueft = db.one("SELECT COUNT(*) n FROM tours t WHERE t.id NOT IN (SELECT tour_id FROM datenpflege_scan) AND t.id NOT IN (SELECT id FROM track_fix)")["n"]
    ts = db.get_int("datenpflege_scan_ts", 0)
    run = jobs.get_state().get("running") or ""
    return {"kategorien": zeilen, "vorschlaege": sum(z["n"] for z in zeilen if not z.get("info")), "nicht_behebbar": sum(z.get("n_nicht", 0) for z in zeilen),        # 3.96.0: die eine Zahl für „Datenpflege: n Vorschläge“ (Allgemein → Zustand und Kopf der Seite)
            "touren": total, "ohne_fotos": db.one("SELECT COUNT(*) n FROM tours t WHERE NOT EXISTS (SELECT 1 FROM photos p WHERE p.tour_id=t.id)")["n"],
            "zuletzt": ts or None, "ungeprueft": ungeprueft, "laeuft": run if run.startswith("Datenpflege") else None,
            "werkzeuge": {"ausgeblendet": len(ausgeblendet()), "still": len(still_liste()), "laeufe": _laeufe()}, "protokoll": protokoll()}


def ausgeblendet():
    """Ausgeblendete Touren (nicht die nur hier gelöschten Komoot-Touren), neueste Ausblendung zuerst."""
    out = []
    for r in db.query("SELECT id, js FROM tour_hidden ORDER BY ts DESC"):
        try:
            t = json.loads(r["js"])
        except ValueError:
            continue
        if not t.get("deleted"):
            out.append({"id": r["id"], "name": t.get("name") or r["id"], "sport": t.get("sport"), "ts": t.get("start_ts"), "km": round((t.get("dist_m") or 0) / 1000, 1)})
    return out


def fotos_ausgeblendet():
    """3.127.0: Fotos ohne Tour, deren Aufnahmezeit im Zeitfenster (mit Toleranz wie bei der Zuordnung) einer ausgeblendeten Tour liegt. Nur Zeilen der Tabellen."""
    margin = db.get_int("photo_margin_min", 30) * 60
    fenster = []
    for r in db.query("SELECT js FROM tour_hidden"):
        try:
            t = json.loads(r["js"])
        except ValueError:
            continue
        if not t.get("deleted") and t.get("start_ts"):
            fenster.append((t["start_ts"] - margin, (t.get("end_ts") or t["start_ts"]) + margin))
    if not fenster:
        return 0
    return sum(1 for p in db.query("SELECT taken_ts FROM photos WHERE tour_id IS NULL AND COALESCE(dated,1)=1 AND taken_ts IS NOT NULL") if any(a <= p["taken_ts"] <= b for a, b in fenster))


def _laeufe():
    """Anzahl der Touren für das Werkzeug „Läufe von der Uhr“ (nur Zeilen der Tabellen)."""
    try:
        return len(sport_umzug.kandidaten())
    except Exception:  # noqa
        return 0


def _on_komoot(t):
    """Wie in `more.implausible`: die Tour stammt von Komoot oder ihre Kopie wurde dorthin hochgeladen (der Lösch-Dialog bietet dann „auch bei Komoot“ an)."""
    return t.get("source") != "local" or bool(db.one("SELECT 1 x FROM tour_uploads WHERE tour_id=? AND portal='komoot' AND remote_id!=''", (t["id"],)))


def _kurz(t):
    return {"id": t["id"], "name": t["name"] or t["id"], "ts": t["start_ts"], "km": round((t["dist_m"] or 0) / 1000, 1), "up_m": t["up_m"], "sport": t["sport"],
            "local": t.get("source") == "local"}


def _fahrt_zeile(fl):
    """3.126.0: die Fahrt, die in „Ansehen“ genannt wird (Ende vor Anfang vor Mitte, dann die längste), dazu Anzahl der weiteren und ob der Sammelknopf kürzen darf."""
    if not fl:
        return None
    rang = {"ende": 0, "anfang": 1, "mitte": 2}
    f = sorted(fl, key=lambda x: (rang.get(x["art"], 2), -x["m"]))[0]
    return {**f, "weitere": len(fl) - 1, "kuerzen": trackfix.fahrt_eindeutig(fl)}


def liste(kat):
    ensure()
    if kat not in {k for k, _f, _l, li in KATEGORIEN if li}:
        raise HTTPException(404, "Unbekannte Kategorie")
    tours, by, lage = _lage()
    ids = lage[kat]["ids"]
    if kat == "duplikate":            # 3.96.0: je Paar eine Zeile (beide Touren, „local“ = lässt sich hier löschen)
        paare = [p for p in lage[kat]["paare"] if p["a"] in by and p["b"] in by]
        return {"kategorie": kat, "n": len(paare), "touren": [], "mehr": max(0, len(paare) - LISTE_MAX),
                "paare": [{"a": {**_kurz(by[p["a"]]), "on_komoot": _on_komoot(by[p["a"]])}, "b": {**_kurz(by[p["b"]]), "on_komoot": _on_komoot(by[p["b"]])}} for p in paare[:LISTE_MAX]]}
    if kat == "unplausibel":          # 3.96.0: Grund, Vorschlag und mögliche Ursache (liest die Strecken nur der gezeigten Touren, wie früher /api/check)
        still = still_ids()
        imp = more.implausible([t for t in tours if t["id"] not in still], diag=False)
        fz = lage[kat]["fahrt"]
        have = {x["id"] for x in imp}
        for t in tours:                                 # 3.126.0: Touren nur mit Fahrt am Track (kein unplausibles Tempo): ohne Grund-Zeile, dafür mit der Zeile zur Fahrt
            if t["id"] in fz and t["id"] not in have and t["id"] not in still:
                sp = t["sport"]
                imp.append({"id": t["id"], "name": t["name"], "sport": sp, "start_ts": t["start_ts"], "km": round((t["dist_m"] or 0) / 1000, 2), "kmh": None, "why": None, "suggest": None,
                            "local": t.get("source") == "local", "on_komoot": _on_komoot(t)})
        imp.sort(key=lambda x: -(x["start_ts"] or 0))
        items = []
        for x in imp[:LISTE_MAX]:
            fl = fz.get(x["id"]) or []
            items.append({**x, "ts": x["start_ts"], "diag": trackfix.diagnose(x["id"]), "fahrt": _fahrt_zeile(fl)})
        return {"kategorie": kat, "n": len(imp), "touren": items, "mehr": max(0, len(imp) - LISTE_MAX)}
    if kat == "hoehe":                # 3.105.1: je Tour der Zustand (behebbar | nicht | geprueft) und bei „nicht“ der Grund
        d = lage[kat]
        st = [(i, "behebbar", None, None) for i in d["ids"]] + [(i, "nicht", g, de) for i, g, de in d["nicht"]] + [(i, "geprueft", None, None) for i in d["geprueft"]]
        order = {tid: k for k, tid in enumerate(by)}
        st.sort(key=lambda x: (0 if x[1] != "geprueft" else 1, order.get(x[0], 0)))
        items = [{**_kurz(by[i]), "stand": z, "grund": g, "detail": de, "versuch": z == "nicht" and g in ("kein_dem", "fehler")} for i, z, g, de in st[:LISTE_MAX] if i in by]
        return {"kategorie": kat, "n": len(d["ids"]), "n_nicht": len(d["nicht"]), "n_geprueft": len(d["geprueft"]), "touren": items, "mehr": max(0, len(st) - LISTE_MAX)}
    items = []
    for tid in ids[:LISTE_MAX]:
        t = by.get(tid)
        if not t:
            continue
        items.append({**_kurz(t), "n": lage[kat].get("n_je", {}).get(tid)})
    if kat == "namen":                # 3.105.4: dazu die Touren, deren Name zu einer anderen Sportart gehört (Alt → Neu; Komoot-Touren mit Grund, nie automatisch)
        ns = lage["namen"]["sport"]
        sp = [{**_kurz(by[i]), "neu": ns["neu"][i], "grund": None if by[i].get("source") == "local" else "komoot"} for i in ns["ids"] + ns["komoot"] if i in by]
        sp.sort(key=lambda x: -(x["ts"] or 0))
        return {"kategorie": kat, "n": len(ids), "touren": items, "mehr": max(0, len(ids) - LISTE_MAX), "sport": sp[:LISTE_MAX], "n_sport": len(ns["ids"]), "n_sport_komoot": len(ns["komoot"])}
    return {"kategorie": kat, "n": len(ids), "touren": items, "mehr": max(0, len(ids) - LISTE_MAX)}


def vorschau():
    ensure()
    _tours, _by, lage = _lage()
    cap_h = devbatch._cap()
    m = []
    lage = {**lage, "namen_sport": {"ids": lage["namen"]["sport"]["ids"]}}
    lage = {**lage, "fahrt": {"ids": lage["unplausibel"]["fahrt_fix"]}}
    for k, cap, netz in (("fahrt", CAP_AUSREISSER, False), ("ausreisser", CAP_AUSREISSER, False), ("hoehe", cap_h, True), ("region", CAP_REGION, True), ("namen_sport", CAP_NAMEN, False)):
        n = len(lage[k]["ids"])
        if n:
            m.append({"id": k, "n": n, "jetzt": min(n, cap), "rest": max(0, n - cap), "netz": netz, "rueckgaengig": k != "region"})
    ungeprueft = db.one("SELECT COUNT(*) n FROM tours t WHERE t.id NOT IN (SELECT tour_id FROM datenpflege_scan) AND t.id NOT IN (SELECT id FROM track_fix)")["n"]
    return {"massnahmen": m, "ungeprueft": ungeprueft, "kacheln": devquality._cfg("quality_tile_max", 60, 0, 600)}


# ------------------------------------------------------------------------------------------------ Auftrag 1: Strecken prüfen (Hintergrund, Ergebnis gespeichert)
def run_pruefen():
    ensure()
    todo = []
    fixed = {r["id"] for r in db.query("SELECT id FROM track_fix")}
    have = {r["tour_id"]: r["sig"] for r in db.query("SELECT tour_id, sig FROM datenpflege_scan")}
    for t in db.query("SELECT id, sport FROM tours ORDER BY start_ts DESC"):
        if t["id"] in fixed:
            continue
        s = _sig(t["id"], t["sport"])
        if have.get(t["id"]) != s:
            todo.append((t["id"], s))
    log(f"Datenpflege: {len(todo)} Strecken zu prüfen")
    n = bad = fahrt = 0
    for i, (tid, s) in enumerate(todo, 1):
        if jobs.cancelled():
            log(f"Datenpflege: abgebrochen nach {n} von {len(todo)} Touren (das Ergebnis bis hierher bleibt gespeichert)")
            progress(f"{n} von {len(todo)} Touren geprüft", n, len(todo))
            return {"geprueft": n, "abgebrochen": True}
        progress(f"{i - 1} von {len(todo)} Touren geprüft", i - 1, len(todo))
        try:
            o = trackfix.outliers(tid)
            n_pos, n_alt = o.get("n_pos", 0), o.get("n_alt", 0)
            fl = trackfix.fahrten(tid)                      # 3.126.0: Fahrt am Track (Auto, Bus, Seilbahn); Sportarten mit hohem Tempo und schon korrigierte Touren liefern nichts
        except Exception as e:  # noqa
            log(f"  {tid}: nicht geprüft ({type(e).__name__})")
            continue
        db.execute("INSERT OR REPLACE INTO datenpflege_scan(tour_id,sig,n_pos,n_alt,ts,fahrt) VALUES(?,?,?,?,?,?)", (tid, s, n_pos, n_alt, int(time.time()), json.dumps(fl) if fl else None))
        n += 1
        bad += 1 if n_pos + n_alt else 0
        fahrt += 1 if fl else 0
    progress(f"{n} von {len(todo)} Touren geprüft", len(todo), len(todo))
    db.put("datenpflege_scan_ts", int(time.time()))
    log(f"Datenpflege: {n} Touren geprüft, {bad} davon mit Ausreißern, {fahrt} mit einer Fahrt am Track")
    return {"geprueft": n, "abgebrochen": False}


# ------------------------------------------------------------------------------------------------ Auftrag 2: Beheben
def _fix_ts(tab, tid):
    r = db.one(f"SELECT ts FROM {tab} WHERE id=?", (tid,))
    return r["ts"] if r else None


def _lauf_row(batch, tid, kind, fix_ts, n_pos=0, n_alt=0, sig=""):
    db.execute("INSERT OR REPLACE INTO datenpflege_lauf(batch_id,tour_id,kind,ts,fix_ts,n_pos,n_alt,sig,state) VALUES(?,?,?,?,?,?,?,?,'done')",
               (batch, tid, kind, int(time.time()), fix_ts, n_pos, n_alt, sig))


def run_beheben():
    ensure()
    req = _REQ.pop(ctx.uid() or "", None)
    if not req:
        log("Datenpflege: Es liegt keine Anforderung vor – nichts geändert")
        return {}
    batch, kats = req["batch"], req["kategorien"]
    t0 = time.time()
    z = {"ausreisser": 0, "hoehe": 0, "region": 0, "namen_sport": 0, "fahrt": 0, "uebersprungen": 0, "fehler": 0, "rest": 0, "abgebrochen": False, "nicht": 0, "gruende": {}, "spaeter": 0}

    def nicht_ok(tid, grund, detail=""):
        """3.105.1: nicht behoben – merken (die Tour steht dann mit Grund unter „nicht automatisch behebbar“ statt wieder als Vorschlag), zählen, ins Protokoll schreiben."""
        hoehe_merken(tid, grund, detail)
        z["nicht"] += 1
        z["gruende"][grund] = z["gruende"].get(grund, 0) + 1
    fah = [i for i in ids_fahrt() if i not in still_ids()] if "fahrt" in kats else []
    ausr = ids_ausreisser() if "ausreisser" in kats else []
    hoe = ids_hoehe() if "hoehe" in kats else []
    reg = ids_region() if "region" in kats else []
    nsp = namen_sport(db.query("SELECT * FROM tours ORDER BY start_ts DESC"))["ids"] if "namen_sport" in kats else []
    cap_h = devbatch._cap()
    plan = {"fahrt": fah[:CAP_AUSREISSER], "ausreisser": ausr[:CAP_AUSREISSER], "hoehe": hoe[:cap_h], "region": reg[:CAP_REGION], "namen_sport": nsp[:CAP_NAMEN]}
    z["rest"] = max(0, len(fah) - CAP_AUSREISSER) + max(0, len(ausr) - CAP_AUSREISSER) + max(0, len(hoe) - cap_h) + max(0, len(reg) - CAP_REGION) + max(0, len(nsp) - CAP_NAMEN)
    total = sum(len(v) for v in plan.values())
    done = 0
    fertig = set()
    log(f"Datenpflege: {total} Schritte geplant (Fahrten {len(plan['fahrt'])}, Ausreißer {len(plan['ausreisser'])}, Höhe {len(plan['hoehe'])}, Orte {len(plan['region'])}, Namen {len(plan['namen_sport'])})")
    try:
        # 0. Fahrt am Ende/Anfang abschneiden (3.126.0; nur eindeutige, nie in der Mitte; Original bleibt). Zuerst, weil `apply` dabei auch die Ausreißer der Tour angleicht.
        for tid in plan["fahrt"]:
            if jobs.cancelled():
                z["abgebrochen"] = True
                break
            progress(f"{done} von {total} Schritten erledigt", done, total)
            done += 1
            try:
                t = db.one("SELECT sport FROM tours WHERE id=?", (tid,))
                fl = trackfix.fahrten(tid)                       # vor dem Ändern frisch erkennen
                if not trackfix.fahrt_eindeutig(fl):
                    z["uebersprungen"] += 1
                    db.execute("UPDATE datenpflege_scan SET fahrt=? WHERE tour_id=?", (json.dumps(fl) if fl else None, tid))
                    log(f"  {tid}: Fahrt nicht abgeschnitten (nicht mehr eindeutig am Ende oder Anfang)")
                    continue
                o = trackfix.outliers(tid)
                r = trackfix.fahrt_kuerzen(tid)
                _lauf_row(batch, tid, "fahrt", _fix_ts("track_fix", tid), o.get("n_pos", 0), o.get("n_alt", 0), json.dumps(fl))
                fertig.add(tid)
                z["fahrt"] += 1
                km = f"{sum(f['m'] for f in fl) / 1000:.1f}".replace(".", ",")
                log(f"  Fahrt abgeschnitten: {tid}: {km} km, {r['dropped']} Punkte aus dem Track entfernt")
            except Exception as e:  # noqa
                z["fehler"] += 1
                log(f"  {tid}: Fahrt nicht abgeschnitten ({type(e).__name__}: {str(e)[:80]})")
        # 1. Ausreißer angleichen: die Punkte werden auf die Verbindungslinie gelegt (Punktzahl und Zeiten bleiben); das Original bleibt
        for tid, _np, _na in ausr[:CAP_AUSREISSER]:
            if tid in fertig:                                    # schon mit der Fahrt zusammen angeglichen
                done += 1
                continue
            if jobs.cancelled():
                z["abgebrochen"] = True
                break
            progress(f"{done} von {total} Schritten erledigt", done, total)
            done += 1
            try:
                o = trackfix.outliers(tid)
                if not o.get("n") or o.get("fixed"):
                    z["uebersprungen"] += 1
                    db.execute("UPDATE datenpflege_scan SET n_pos=?, n_alt=? WHERE tour_id=?", (o.get("n_pos", 0), o.get("n_alt", 0), tid))
                    continue
                t = db.one("SELECT sport FROM tours WHERE id=?", (tid,))
                r = trackfix.apply(tid, True, [], False, None, None, False, "interpolate")
                _lauf_row(batch, tid, "ausreisser", _fix_ts("track_fix", tid), o.get("n_pos", 0), o.get("n_alt", 0), _sig(tid, t["sport"]) if t else "")
                z["ausreisser"] += 1
                log(f"  Ausreißer angeglichen: {tid}: {r['removed']} Lage, {r['alt_fixed']} Höhe")
            except Exception as e:  # noqa
                z["fehler"] += 1
                log(f"  {tid}: Ausreißer nicht angeglichen ({type(e).__name__}: {str(e)[:80]})")
        # 2. Höhe aus dem Geländemodell (nur Touren mit auffälligem Aufstieg; Original bleibt)
        if plan["hoehe"] and not z["abgebrochen"]:
            budget = {"tiles": devquality._cfg("quality_tile_max", 60, 0, 600)}
            tile = devquality._tile_factory(budget)
            streak = 0
            for tid in plan["hoehe"]:
                if jobs.cancelled():
                    z["abgebrochen"] = True
                    break
                progress(f"{done} von {total} Schritten erledigt", done, total)
                done += 1
                if not db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)) or db.one("SELECT 1 x FROM elev_fix WHERE id=?", (tid,)):
                    z["uebersprungen"] += 1
                    continue
                n_pkt = _punkte(tid)
                if n_pkt < MIN_PUNKTE:
                    nicht_ok(tid, "ohne_strecke" if n_pkt == 0 else "wenig_punkte", n_pkt)
                    log(f"  {tid}: Höhe nicht korrigiert – {'keine gespeicherte Strecke' if n_pkt == 0 else f'Strecke hat zu wenige Punkte ({n_pkt})'}")
                    continue
                try:
                    r = elev.fix(tid, tile=tile)
                except elev.GelaendeGesperrt:              # 3.106.0: Gleitschirm (Absicherung; sie sind nie Kandidat)
                    z["uebersprungen"] += 1
                    log(f"  {tid}: Höhe nicht korrigiert – bei Gleitschirmflügen gilt die gemessene Flughöhe, keine Geländehöhe")
                    continue
                except devquality.NoDem as e:
                    if _kachelgrenze(e, budget):          # nur die Obergrenze für diesen Lauf: die Tour bleibt ein Vorschlag, geladene Kacheln bleiben gespeichert
                        z["spaeter"] += 1
                        log(f"  {tid}: Höhe noch nicht – Obergrenze von {devquality._cfg('quality_tile_max', 60, 0, 600)} neuen Geländekacheln je Lauf erreicht; folgt beim nächsten Lauf")
                        continue
                    nicht_ok(tid, "kein_dem", str(e))
                    log(f"  {tid}: Höhe nicht korrigiert – Geländekacheln fehlen oder kein Internet ({str(e)[:80]})")
                    continue
                except Exception as e:  # noqa
                    nicht_ok(tid, "fehler", f"{type(e).__name__}: {str(e)[:80]}")
                    z["fehler"] += 1
                    streak += 1
                    log(f"  {tid}: Höhe nicht korrigiert ({type(e).__name__}: {str(e)[:80]})")
                    if streak >= FAIL_STREAK:
                        rest_h = len(plan["hoehe"]) - plan["hoehe"].index(tid) - 1
                        z["spaeter"] += rest_h
                        log(f"Datenpflege: {FAIL_STREAK} Fehler in Folge bei der Höhe – {rest_h} weitere nicht versucht (bleiben Vorschläge), schon Korrigiertes bleibt")
                        break
                    continue
                streak = 0
                _lauf_row(batch, tid, "hoehe", _fix_ts("elev_fix", tid))
                z["hoehe"] += 1
                hoch = elev.suspicious({"dist_m": db.one("SELECT dist_m FROM tours WHERE id=?", (tid,))["dist_m"], "up_m": r["up_m"]})
                log(f"  Höhe korrigiert: {tid}: Aufstieg {round(r['orig_up'] or 0)} m → {round(r['up_m'])} m"
                    + (" (laut Geländemodell weiterhin hoch: wahrscheinlich echt, z. B. Seilbahn)" if hoch else ""))
        # 3. Fehlende Orte ergänzen (fügt nur hinzu)
        if plan["region"] and not z["abgebrochen"]:
            def step(i, n):
                progress(f"{done + i - 1} von {total} Schritten erledigt", done + i - 1, total)
            z["region"] = extras.geo_fill(limit=len(plan["region"]), fetch=_FETCH, step=step) or 0
            done += len(plan["region"])
            if jobs.cancelled():
                z["abgebrochen"] = True
        # 4. Namen an die Sportart anpassen (nur lokale Touren mit Standardname einer anderen Sportart; kein Netz; Rückgängig über den Lauf)
        for tid in plan["namen_sport"]:
            if jobs.cancelled():
                z["abgebrochen"] = True
                break
            progress(f"{done} von {total} Schritten erledigt", done, total)
            done += 1
            r = sportnamen.anpassen(tid, batch)
            if r["ok"]:
                z["namen_sport"] += 1
                log(f"  Name angepasst: {r['alt']} → {r['neu']}")
            else:
                z["uebersprungen"] += 1
                log(f"  {tid}: Name nicht angepasst ({GRUND_NAME.get(r['grund'], r['grund'])})")
    finally:
        angepasst = len({r["tour_id"] for r in db.query("SELECT tour_id FROM datenpflege_lauf WHERE batch_id=?", (batch,))})
        z.update(batch=batch, ts=int(t0), angepasst=angepasst)
        _protokoll_add(z)
        progress(f"{angepasst} Touren angepasst", total if not z["abgebrochen"] else done, total)
        log(f"Datenpflege: {angepasst} Touren angepasst (Fahrten {z['fahrt']}, Ausreißer {z['ausreisser']}, Höhe {z['hoehe']}); {z['region']} Orte ergänzt; {z['namen_sport']} Namen an die Sportart angepasst"
            + (f"; {z['uebersprungen']} übersprungen" if z["uebersprungen"] else "") + (f"; {z['fehler']} nicht möglich" if z["fehler"] else "")
            + (f"; {z['rest'] + z['spaeter']} weitere folgen beim nächsten Lauf" if z["rest"] + z["spaeter"] else "") + ("; abgebrochen" if z["abgebrochen"] else ""))
        if z["nicht"]:      # 3.105.1: ehrlich sagen, was nicht ging und warum (steht auch unter „Ansehen“ bei „Auffällige Höhe“)
            log(f"Datenpflege: {z['nicht']} Touren nicht automatisch behebbar – " + "; ".join(f"{GRUND_LOG[g]}: {n}" for g, n in z["gruende"].items()) + " (Grund je Tour unter „Ansehen“; dort auch „Als geprüft markieren“ und „Noch einmal versuchen“)")
    return z


# ------------------------------------------------------------------------------------------------ Protokoll
def _protokoll_add(z):
    try:
        lst = json.loads(db.get("datenpflege_protokoll") or "[]")
    except ValueError:
        lst = []
    lst.insert(0, {k: z.get(k, 0 if k in ("nicht", "spaeter", "namen_sport", "fahrt") else None) for k in ("batch", "ts", "angepasst", "fahrt", "ausreisser", "hoehe", "region", "namen_sport", "uebersprungen", "fehler", "rest", "abgebrochen", "nicht")})
    for alt in lst[PROTOKOLL_MAX:]:
        db.execute("DELETE FROM datenpflege_lauf WHERE batch_id=?", (alt["batch"],))
    db.put("datenpflege_protokoll", json.dumps(lst[:PROTOKOLL_MAX]))


def protokoll():
    try:
        lst = json.loads(db.get("datenpflege_protokoll") or "[]")
    except ValueError:
        lst = []
    out = []
    for p in lst[:10]:
        r = db.one("SELECT COUNT(*) n FROM datenpflege_lauf WHERE batch_id=? AND state='done'", (p["batch"],))
        out.append({**p, "kann_zurueck": bool(r and r["n"])})
    return out


def rueckgaengig(batch):
    ensure()
    if jobs.get_state().get("running"):
        raise HTTPException(409, "Es läuft gerade ein Job – bitte warten")
    rows = db.query("SELECT * FROM datenpflege_lauf WHERE batch_id=? AND state='done'", (str(batch),))
    if not rows:
        raise HTTPException(404, "Dieser Lauf hat nichts mehr zum Rückgängigmachen")
    zurueck = geaendert = 0
    # zuerst die Höhe (sie wurde nach den Ausreißern angelegt), dann die Ausreißer
    for r in sorted(rows, key=lambda x: 0 if x["kind"] == "hoehe" else 1):
        tid = r["tour_id"]
        if r["kind"] == "namen_sport":                                 # 3.105.4: der alte Name kommt zurück, wenn die Tour noch genau den neuen trägt (sonst von Hand geändert: nicht anfassen)
            try:
                d = json.loads(r["sig"] or "{}")
            except ValueError:
                d = {}
            t = db.one("SELECT name FROM tours WHERE id=?", (tid,))
            if t and d.get("alt") and t["name"] == d.get("neu"):
                db.execute("UPDATE tours SET name=? WHERE id=?", (d["alt"], tid))
                db.execute("UPDATE datenpflege_lauf SET state='undone' WHERE batch_id=? AND tour_id=? AND kind=?", (r["batch_id"], tid, r["kind"]))
                zurueck += 1
            else:
                db.execute("UPDATE datenpflege_lauf SET state='gone' WHERE batch_id=? AND tour_id=? AND kind=?", (r["batch_id"], tid, r["kind"]))
                geaendert += 1
            continue
        tab = "elev_fix" if r["kind"] == "hoehe" else "track_fix"
        cur = db.one(f"SELECT ts FROM {tab} WHERE id=?", (tid,))
        if not cur or cur["ts"] != r["fix_ts"]:                       # inzwischen von Hand geändert oder zurückgenommen: nicht anfassen
            db.execute("UPDATE datenpflege_lauf SET state='gone' WHERE batch_id=? AND tour_id=? AND kind=?", (r["batch_id"], tid, r["kind"]))
            geaendert += 1
            continue
        if r["kind"] == "hoehe":
            elev.restore(tid)
        else:
            trackfix.restore(tid)
            t = db.one("SELECT sport FROM tours WHERE id=?", (tid,))
            if t:                                                      # die Strecke ist wieder die alte: ihr früheres Prüfergebnis gilt wieder (3.126.0: auch die Fahrt)
                vor = db.one("SELECT fahrt FROM datenpflege_scan WHERE tour_id=?", (tid,))
                fahrt = (r["sig"] if r["kind"] == "fahrt" else (vor["fahrt"] if vor else None)) or None
                db.execute("INSERT OR REPLACE INTO datenpflege_scan(tour_id,sig,n_pos,n_alt,ts,fahrt) VALUES(?,?,?,?,?,?)",
                           (tid, _sig(tid, t["sport"]), r["n_pos"], r["n_alt"], int(time.time()), fahrt))
        db.execute("UPDATE datenpflege_lauf SET state='undone' WHERE batch_id=? AND tour_id=? AND kind=?", (r["batch_id"], tid, r["kind"]))
        zurueck += 1
    log(f"Datenpflege rückgängig: {zurueck} Korrekturen zurückgenommen, {geaendert} inzwischen anders geändert (unberührt)")
    return {"zurueck": zurueck, "geaendert": geaendert}


# ------------------------------------------------------------------------------------------------ API
@router.get("/api/datenpflege")
def api_datenpflege():
    return uebersicht()


@router.post("/api/datenpflege/hinweis")
def api_hinweis(body: dict):
    k = body.get("id")
    if k not in INFO_KATEGORIEN:
        raise HTTPException(404, "Unbekannter Hinweis")
    db.put(_aus_key(k), 1 if body.get("aus") else 0)
    return {"id": k, "aus": bool(body.get("aus"))}


@router.get("/api/datenpflege/liste/{kat}")
def api_liste(kat: str):
    return liste(kat)


@router.get("/api/datenpflege/ausgeblendet")
def api_ausgeblendet():
    return {"touren": ausgeblendet()}


@router.get("/api/datenpflege/still")
def api_still():
    ensure()
    return {"touren": still_liste()}


@router.post("/api/datenpflege/still/{tid}")
def api_still_an(tid: str):
    """3.127.0: „Nicht mehr anzeigen“ (Unplausible Touren): die Tour bleibt sichtbar, ihre Fotos zugeordnet; sie wird in der Datenpflege nicht mehr gemeldet."""
    return still_setzen(tid, True)


@router.delete("/api/datenpflege/still/{tid}")
def api_still_aus(tid: str):
    return still_setzen(tid, False)


@router.get("/api/datenpflege/vorschau")
def api_vorschau():
    return vorschau()


@router.post("/api/datenpflege/pruefen")
def api_pruefen():
    if not jobs.start(LABEL_PRUEFEN, run_pruefen):
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": LABEL_PRUEFEN}


@router.post("/api/datenpflege/beheben")
def api_beheben(body: dict):
    ensure()
    want = [k for k in (body.get("kategorien") or list(FIX_KINDS)) if k in FIX_KINDS]
    vor = {m["id"] for m in vorschau()["massnahmen"]}
    kats = [k for k in dict.fromkeys(want) if k in vor]
    if not kats:
        raise HTTPException(400, "Es gibt nichts zu beheben")
    batch = uuid.uuid4().hex[:12]
    _REQ[ctx.uid() or ""] = {"batch": batch, "kategorien": kats}
    if not jobs.start(LABEL_BEHEBEN, run_beheben):
        _REQ.pop(ctx.uid() or "", None)
        raise HTTPException(409, "Es läuft bereits ein Job")
    return {"started": LABEL_BEHEBEN, "batch": batch, "kategorien": kats}


@router.post("/api/datenpflege/hoehe/{tid}/versuchen")
def api_hoehe_versuchen(tid: str):
    return hoehe_versuchen(tid)


@router.post("/api/datenpflege/namen/{tid}/anpassen")
def api_namen_anpassen(tid: str):
    """3.105.4: Den Namen EINER lokalen Tour an ihre Sportart anpassen (Einzelaktion aus „Ansehen“ bei „Noch mit Standardname“). Rückgängig: /api/datenpflege/rueckgaengig mit der Lauf-Kennung."""
    ensure()
    if jobs.get_state().get("running"):
        raise HTTPException(409, "Es läuft gerade ein Job – bitte warten")
    batch = uuid.uuid4().hex[:12]
    r = sportnamen.anpassen(tid, batch)
    if not r["ok"]:
        if r["grund"] == "nicht_gefunden":
            raise HTTPException(404, "Tour nicht gefunden")
        raise HTTPException(409, GRUND_NAME[r["grund"]])
    return {**r, "batch": batch}


@router.post("/api/datenpflege/fahrt/{tid}/abschneiden")
def api_fahrt_abschneiden(tid: str):
    """3.126.0: Die Fahrt EINER Tour abschneiden (Einzelaktion aus „Ansehen“ bei „Unplausible Touren“): nur eindeutig am Ende oder Anfang, nie in der Mitte (dort entscheidet der
    Dialog „Track korrigieren“). Original bleibt; Rückgängig über „Letzte Läufe“ oder Wiederherstellen im Dialog."""
    ensure()
    if jobs.get_state().get("running"):
        raise HTTPException(409, "Es läuft gerade ein Job – bitte warten")
    if not db.one("SELECT 1 x FROM tours WHERE id=?", (tid,)):
        raise HTTPException(404, "Tour nicht gefunden")
    fl = trackfix.fahrten(tid)
    if not trackfix.fahrt_eindeutig(fl):
        raise HTTPException(409, "Die Fahrt liegt nicht eindeutig am Ende oder Anfang der Tour – bitte im Dialog „Track korrigieren“ entscheiden.")
    o = trackfix.outliers(tid)
    batch = uuid.uuid4().hex[:12]
    try:
        r = trackfix.fahrt_kuerzen(tid)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(422, str(e))
    _lauf_row(batch, tid, "fahrt", _fix_ts("track_fix", tid), o.get("n_pos", 0), o.get("n_alt", 0), json.dumps(fl))
    _protokoll_add({"batch": batch, "ts": int(time.time()), "angepasst": 1, "fahrt": 1})
    return {"ok": True, "batch": batch, "km": round(sum(f["m"] for f in fl) / 1000, 1), "dist_m": r["dist_m"], "dropped": r["dropped"]}


@router.post("/api/datenpflege/hoehe/{tid}/geprueft")
def api_hoehe_geprueft(tid: str):
    return hoehe_geprueft(tid, True)


@router.delete("/api/datenpflege/hoehe/{tid}/geprueft")
def api_hoehe_ungeprueft(tid: str):
    return hoehe_geprueft(tid, False)


@router.post("/api/datenpflege/abbrechen")
def api_abbrechen():
    run = jobs.get_state().get("running") or ""
    if not run.startswith("Datenpflege"):
        return {"abbruch": False}
    return {"abbruch": jobs.request_cancel()}


@router.post("/api/datenpflege/rueckgaengig")
def api_rueckgaengig(body: dict):
    return rueckgaengig(body.get("batch") or "")
