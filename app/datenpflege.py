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

from . import config, ctx, db, devbatch, devquality, elev, extras, jobs, more, routes, sport_umzug, trackfix, tracks
from .jobs import log, progress

router = APIRouter()

LABEL_PRUEFEN = "Datenpflege: Strecken prüfen"
LABEL_BEHEBEN = "Datenpflege: Sinnvolles beheben"
CAP_AUSREISSER = 200          # je Lauf (die Höhe nimmt die Obergrenze der Sammel-Korrektur: quality_batch_max, Kacheln: quality_tile_max)
CAP_REGION = 100              # je Lauf (eine Anfrage pro Sekunde bei OpenStreetMap)
FAIL_STREAK = 5
LISTE_MAX = 200
PROTOKOLL_MAX = 20
FIX_KINDS = ("ausreisser", "hoehe", "region")
_REQ = {}                     # Benutzer -> {"batch", "kategorien"}
_FETCH = None                 # nur für Tests: Ersatz für die Ortssuche


def ensure():
    db.execute("CREATE TABLE IF NOT EXISTS datenpflege_scan (tour_id TEXT PRIMARY KEY, sig TEXT, n_pos INTEGER, n_alt INTEGER, ts INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS datenpflege_lauf (batch_id TEXT, tour_id TEXT, kind TEXT, ts INTEGER, fix_ts INTEGER, n_pos INTEGER, n_alt INTEGER, sig TEXT, "
               "state TEXT, PRIMARY KEY(batch_id, tour_id, kind))")


# ------------------------------------------------------------------------------------------------ Zählungen (ohne Strecken zu lesen)
def _limits_sig():
    t = json.dumps([trackfix.SPIKE_KMH, trackfix.SPIKE_MIN_M, trackfix.LOOK, trackfix.ALT_MS, trackfix.ALT_MIN_M, trackfix.ALT_NOTIME_M], sort_keys=True)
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


def ids_hoehe(tours=None):
    """Touren mit auffälligem Aufstieg: dieselbe Regel wie Prüfen („Auffälliger Aufstieg“, `elev.suspicious`) plus die offenen Höhen-Auffälligkeiten der Genauigkeit der
    Uhren (gespeicherte Auswertung). Schon korrigierte Touren zählen nicht."""
    tours = tours if tours is not None else db.query("SELECT * FROM tours ORDER BY start_ts DESC")
    fixed = {r["id"] for r in db.query("SELECT id FROM elev_fix")}
    out = {t["id"] for t in tours if t["id"] not in fixed and elev.suspicious(t)}
    try:
        per, _tours, _asg = devquality._current_rows()
        fh, fg = devquality._fixed_sets()
        am = devquality.acked_map()
        for rows in per.values():
            for r in rows:
                if r["tour_id"] not in fixed and any(f["kind"] == "height" for f in devquality.open_flags(r, r["tour_id"] in fh, r["tour_id"] in fg, devquality._ak(am, r["tour_id"]))):
                    out.add(r["tour_id"])
    except Exception:  # noqa  (Auswertung der Uhren noch nie gelaufen o. Ä.: dann zählt nur die einfache Regel)
        pass
    return [t["id"] for t in tours if t["id"] in out]


def ids_region():
    return [r["id"] for r in db.query("SELECT id FROM tours WHERE lat IS NOT NULL AND lng IS NOT NULL AND id NOT IN (SELECT id FROM tour_geo) ORDER BY start_ts DESC")]


def _lage():
    """Alle Zählungen und die Listen dahinter (nur Zeilen der Tabellen; keine Strecke wird gelesen)."""
    tours = db.query("SELECT * FROM tours ORDER BY start_ts DESC")
    by = {t["id"]: t for t in tours}
    aus = ids_ausreisser()
    dup = more.duplicates(tours)
    dup_ids = list(dict.fromkeys(x for p in dup for x in (p["a"], p["b"])))
    imp = [t["id"] for t in more.implausible(tours, diag=False)]
    namen = [t["id"] for t in tours if more.DEFAULT_NAME.search(t["name"] or "")]
    ohne = [t["id"] for t in tours if not routes.path_full(t["id"]).exists()]
    ph = db.one("SELECT COUNT(*) n, SUM(tour_id IS NULL) o, SUM(lat IS NULL OR lng IS NULL) l FROM photos")
    return tours, by, {
        "ausreisser": {"ids": [i for i, _a, _b in aus], "n_je": {i: a + b for i, a, b in aus}},
        "hoehe": {"ids": ids_hoehe(tours)},
        "region": {"ids": ids_region()},
        "duplikate": {"ids": dup_ids, "paare": dup, "n": len(dup)},          # 3.96.0: gezählt werden die Paare (je Paar eine Entscheidung), wie früher unter „Prüfen“
        "unplausibel": {"ids": imp},
        "namen": {"ids": namen},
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
        if k in INFO_KATEGORIEN:        # 3.94.3: reiner Hinweis, kein Problem (zählt nicht als Vorschlag); darf ausgeblendet werden
            z["info"] = True
            z["aus"] = bool(db.get_int(_aus_key(k), 0))
        zeilen.append(z)
    total = db.one("SELECT COUNT(*) n FROM tours")["n"]
    ungeprueft = db.one("SELECT COUNT(*) n FROM tours t WHERE t.id NOT IN (SELECT tour_id FROM datenpflege_scan) AND t.id NOT IN (SELECT id FROM track_fix)")["n"]
    ts = db.get_int("datenpflege_scan_ts", 0)
    run = jobs.get_state().get("running") or ""
    return {"kategorien": zeilen, "vorschlaege": sum(z["n"] for z in zeilen if not z.get("info")),        # 3.96.0: die eine Zahl für „Datenpflege: n Vorschläge“ (Allgemein → Zustand und Kopf der Seite)
            "touren": total, "ohne_fotos": db.one("SELECT COUNT(*) n FROM tours t WHERE NOT EXISTS (SELECT 1 FROM photos p WHERE p.tour_id=t.id)")["n"],
            "zuletzt": ts or None, "ungeprueft": ungeprueft, "laeuft": run if run.startswith("Datenpflege") else None,
            "werkzeuge": {"ausgeblendet": len(ausgeblendet()), "laeufe": _laeufe()}, "protokoll": protokoll()}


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
        imp = more.implausible(tours, diag=False)
        items = []
        for x in imp[:LISTE_MAX]:
            items.append({**x, "ts": x["start_ts"], "diag": trackfix.diagnose(x["id"])})
        return {"kategorie": kat, "n": len(imp), "touren": items, "mehr": max(0, len(imp) - LISTE_MAX)}
    items = []
    for tid in ids[:LISTE_MAX]:
        t = by.get(tid)
        if not t:
            continue
        items.append({**_kurz(t), "n": lage[kat].get("n_je", {}).get(tid)})
    return {"kategorie": kat, "n": len(ids), "touren": items, "mehr": max(0, len(ids) - LISTE_MAX)}


def vorschau():
    ensure()
    _tours, _by, lage = _lage()
    cap_h = devbatch._cap()
    m = []
    for k, cap, netz in (("ausreisser", CAP_AUSREISSER, False), ("hoehe", cap_h, True), ("region", CAP_REGION, True)):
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
    n = bad = 0
    for i, (tid, s) in enumerate(todo, 1):
        if jobs.cancelled():
            log(f"Datenpflege: abgebrochen nach {n} von {len(todo)} Touren (das Ergebnis bis hierher bleibt gespeichert)")
            progress(f"{n} von {len(todo)} Touren geprüft", n, len(todo))
            return {"geprueft": n, "abgebrochen": True}
        progress(f"{i - 1} von {len(todo)} Touren geprüft", i - 1, len(todo))
        try:
            o = trackfix.outliers(tid)
            n_pos, n_alt = o.get("n_pos", 0), o.get("n_alt", 0)
        except Exception as e:  # noqa
            log(f"  {tid}: nicht geprüft ({type(e).__name__})")
            continue
        db.execute("INSERT OR REPLACE INTO datenpflege_scan(tour_id,sig,n_pos,n_alt,ts) VALUES(?,?,?,?,?)", (tid, s, n_pos, n_alt, int(time.time())))
        n += 1
        bad += 1 if n_pos + n_alt else 0
    progress(f"{n} von {len(todo)} Touren geprüft", len(todo), len(todo))
    db.put("datenpflege_scan_ts", int(time.time()))
    log(f"Datenpflege: {n} Touren geprüft, {bad} davon mit Ausreißern")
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
    z = {"ausreisser": 0, "hoehe": 0, "region": 0, "uebersprungen": 0, "fehler": 0, "rest": 0, "abgebrochen": False}
    ausr = ids_ausreisser() if "ausreisser" in kats else []
    hoe = ids_hoehe() if "hoehe" in kats else []
    reg = ids_region() if "region" in kats else []
    cap_h = devbatch._cap()
    plan = {"ausreisser": ausr[:CAP_AUSREISSER], "hoehe": hoe[:cap_h], "region": reg[:CAP_REGION]}
    z["rest"] = max(0, len(ausr) - CAP_AUSREISSER) + max(0, len(hoe) - cap_h) + max(0, len(reg) - CAP_REGION)
    total = sum(len(v) for v in plan.values())
    done = 0
    log(f"Datenpflege: {total} Schritte geplant (Ausreißer {len(plan['ausreisser'])}, Höhe {len(plan['hoehe'])}, Orte {len(plan['region'])})")
    try:
        # 1. Ausreißer angleichen: die Punkte werden auf die Verbindungslinie gelegt (Punktzahl und Zeiten bleiben); das Original bleibt
        for tid, _np, _na in ausr[:CAP_AUSREISSER]:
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
                try:
                    r = elev.fix(tid, tile=tile)
                except devquality.NoDem:
                    z["uebersprungen"] += 1
                    log(f"  {tid}: Höhe übersprungen – Geländekacheln fehlen (höchstens {devquality._cfg('quality_tile_max', 60, 0, 600)} neue Kacheln je Lauf, oder kein Internet)")
                    continue
                except Exception as e:  # noqa
                    z["fehler"] += 1
                    streak += 1
                    log(f"  {tid}: Höhe nicht korrigiert ({type(e).__name__})")
                    if streak >= FAIL_STREAK:
                        log(f"Datenpflege: {FAIL_STREAK} Fehler in Folge bei der Höhe – übersprungen, schon Korrigiertes bleibt")
                        break
                    continue
                streak = 0
                _lauf_row(batch, tid, "hoehe", _fix_ts("elev_fix", tid))
                z["hoehe"] += 1
                log(f"  Höhe korrigiert: {tid}: Aufstieg {round(r['orig_up'] or 0)} m → {round(r['up_m'])} m")
        # 3. Fehlende Orte ergänzen (fügt nur hinzu)
        if plan["region"] and not z["abgebrochen"]:
            def step(i, n):
                progress(f"{done + i - 1} von {total} Schritten erledigt", done + i - 1, total)
            z["region"] = extras.geo_fill(limit=len(plan["region"]), fetch=_FETCH, step=step) or 0
            done += len(plan["region"])
            if jobs.cancelled():
                z["abgebrochen"] = True
    finally:
        angepasst = len({r["tour_id"] for r in db.query("SELECT tour_id FROM datenpflege_lauf WHERE batch_id=?", (batch,))})
        z.update(batch=batch, ts=int(t0), angepasst=angepasst)
        _protokoll_add(z)
        progress(f"{angepasst} Touren angepasst", total if not z["abgebrochen"] else done, total)
        log(f"Datenpflege: {angepasst} Touren angepasst (Ausreißer {z['ausreisser']}, Höhe {z['hoehe']}); {z['region']} Orte ergänzt"
            + (f"; {z['uebersprungen']} übersprungen" if z["uebersprungen"] else "") + (f"; {z['fehler']} nicht möglich" if z["fehler"] else "")
            + (f"; {z['rest']} weitere folgen beim nächsten Lauf" if z["rest"] else "") + ("; abgebrochen" if z["abgebrochen"] else ""))
    return z


# ------------------------------------------------------------------------------------------------ Protokoll
def _protokoll_add(z):
    try:
        lst = json.loads(db.get("datenpflege_protokoll") or "[]")
    except ValueError:
        lst = []
    lst.insert(0, {k: z[k] for k in ("batch", "ts", "angepasst", "ausreisser", "hoehe", "region", "uebersprungen", "fehler", "rest", "abgebrochen")})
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
            if t:                                                      # die Strecke ist wieder die alte: ihr früheres Prüfergebnis gilt wieder
                db.execute("INSERT OR REPLACE INTO datenpflege_scan(tour_id,sig,n_pos,n_alt,ts) VALUES(?,?,?,?,?)",
                           (tid, _sig(tid, t["sport"]), r["n_pos"], r["n_alt"], int(time.time())))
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


@router.post("/api/datenpflege/abbrechen")
def api_abbrechen():
    run = jobs.get_state().get("running") or ""
    if not run.startswith("Datenpflege"):
        return {"abbruch": False}
    return {"abbruch": jobs.request_cancel()}


@router.post("/api/datenpflege/rueckgaengig")
def api_rueckgaengig(body: dict):
    return rueckgaengig(body.get("batch") or "")
