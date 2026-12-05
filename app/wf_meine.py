"""3.103.0 – Wanderführer: eigene Bewertung und Notiz je Buchtour, Soll-Ist-Vergleich, Einkehr-Liste.

Eigene Bewertung und Notiz („Parkplatz früh voll“): Spalten `guide_tours.my_stars` (1–5, leer = keine) und `my_note` (Text), GETRENNT vom Buchtext (`beschr`), den der
Import nie überschreibt. Regel (Leitfaden 36): Ist die Buchtour mit einer eigenen Tour verknüpft (gelaufen, vom Abgleich erkannt oder Buchtour eines eigenen Wanderführers),
gilt die Bewertung und Notiz DER TOUR (`tour_rating`, `tour_notes`); das Bearbeiten ändert die Tour. Ohne Verknüpfung sind es die eigenen Felder der Buchtour. Die eigenen
Felder bleiben bei einer Verknüpfung unverändert gespeichert (sie zählen wieder, falls die Verknüpfung entfällt).

Soll-Ist: Länge, Aufstieg und Dauer laut Buch werden aus dem Beschreibungstext gelesen (nur eindeutige Angaben wie „Länge: 12,3 km“) und neben die echten Werte der
verknüpften Tour gestellt (Abweichung in %). Die GPX-Werte gelten immer; der Buchwert ist nur ein Hinweis. Es wird nichts geändert.

Einkehr: alle Abschnitte „Einkehr …“ der Beschreibungen aller Bücher, durchsuchbar (Filter im Browser)."""
import re

from fastapi import APIRouter, HTTPException

from . import db, wf_beschreibung as wb

router = APIRouter()

NOTIZ_MAX = 1000                       # Zeichen der eigenen Notiz einer Buchtour (ohne Verknüpfung; die Notiz einer Tour hat ihre eigene Grenze)
EINKEHR_MAX = 3000                     # Einträge der Einkehr-Liste (Schutz, praktisch nie erreicht)


# ---------- Verknüpfung Buchtour -> eigene Tour ----------
def verknuepfungen():
    """{Buchtour-ID: eigene Tour-ID} für alle Buchtouren, die zu einer eigenen Tour gehören: vom Abgleich erkannt (neueste passende Tour) oder (Rückfall) die Tour, aus der die
    Buchtour eines eigenen Wanderführers entstand. Wie more.api_guides_progress („gewandert“)."""
    from . import more
    out = {}
    m = more._guide_match()
    for g in db.query("SELECT id,tour_id FROM guide_tours"):
        done = (m.get(g["id"]) or (None, None))[0]
        if done:
            out[g["id"]] = done[0]
        elif g["tour_id"] and db.one("SELECT 1 FROM tours WHERE id=?", (g["tour_id"],)):
            out[g["id"]] = g["tour_id"]
    return out


def tour_von(gid):
    """Eigene Tour der Buchtour (Kennung) oder None."""
    from . import more
    r = db.one("SELECT tour_id FROM guide_tours WHERE id=?", (gid,))
    done = (more._guide_match().get(gid) or (None, None))[0]
    if done:
        return done[0]
    if r and r["tour_id"] and db.one("SELECT 1 FROM tours WHERE id=?", (r["tour_id"],)):
        return r["tour_id"]
    return None


def werte_je_buchtour(zeilen):
    """Für die Fortschrittsliste: zeilen = [(Buchtour-ID, my_stars, my_note, Tour-ID oder None)] -> {Buchtour-ID: (Sterne 0–5, hat Notiz)}.
    Mit Tour zählen deren Bewertung und Notiz, sonst die eigenen Felder der Buchtour."""
    ids = sorted({z[3] for z in zeilen if z[3]})
    stars, notes = {}, set()
    for i in range(0, len(ids), 500):
        part = ids[i:i + 500]
        q = ",".join("?" * len(part))
        for r in db.query(f"SELECT id,stars FROM tour_rating WHERE id IN ({q})", tuple(part)):
            stars[r["id"]] = r["stars"] or 0
        for r in db.query(f"SELECT id FROM tour_notes WHERE id IN ({q}) AND TRIM(COALESCE(note,''))<>''", tuple(part)):
            notes.add(r["id"])
    out = {}
    for gid, ms, mn, tid in zeilen:
        if tid:
            out[gid] = (int(stars.get(tid, 0) or 0), tid in notes)
        else:
            out[gid] = (int(ms or 0), bool((mn or "").strip()))
    return out


def _sterne(v):
    try:
        n = int(v or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, "Bewertung von 1 bis 5 Sternen")
    if not 0 <= n <= 5:
        raise HTTPException(400, "Bewertung von 1 bis 5 Sternen")
    return n


def meine_lesen(gid):
    """Was die Zeile der Buchtour zeigt und was „Bewertung und Notiz bearbeiten“ ändert."""
    r = db.one("SELECT id,title,my_stars,my_note FROM guide_tours WHERE id=?", (gid,))
    if not r:
        raise HTTPException(404, "Buchtour nicht gefunden")
    tid = tour_von(gid)
    if tid:
        from . import tagebuch_abgleich
        t = db.one("SELECT name FROM tours WHERE id=?", (tid,)) or {}
        s = db.one("SELECT stars FROM tour_rating WHERE id=?", (tid,))
        return {"id": gid, "tour": tid, "tourName": t.get("name") or "", "sterne": int(s["stars"] or 0) if s else 0,
                "notiz": tagebuch_abgleich.notiz_get(tid)["text"], "max": tagebuch_abgleich.NOTIZ_MAX}
    return {"id": gid, "tour": None, "tourName": "", "sterne": int(r["my_stars"] or 0), "notiz": r["my_note"] or "", "max": NOTIZ_MAX}


@router.get("/api/guides/tour/{gid}/meine")
def api_meine_get(gid: int):
    return meine_lesen(gid)


@router.post("/api/guides/tour/{gid}/meine")
def api_meine_set(gid: int, body: dict):
    """Bewertung (`stars`, 0 = keine) und/oder Notiz (`note`) speichern. Fehlt ein Feld, bleibt es unverändert. Mit verknüpfter Tour wird DIE TOUR geändert (wie in der Tourseite),
    sonst die eigenen Felder der Buchtour."""
    cur = meine_lesen(gid)
    stars = _sterne(body["stars"]) if "stars" in body else cur["sterne"]
    if "note" in body:
        if not isinstance(body["note"], str):
            raise HTTPException(400, "Notiz fehlt")
        note = wb.text_sauber(body["note"]) if not cur["tour"] else body["note"].replace("\r\n", "\n").strip()
        if len(note) > cur["max"] and note != cur["notiz"]:
            raise HTTPException(413, f"Die Notiz ist zu lang (höchstens {cur['max']} Zeichen)")
    else:
        note = cur["notiz"]
    if cur["tour"]:
        tid = cur["tour"]
        if stars != cur["sterne"]:
            if stars:
                db.execute("INSERT OR REPLACE INTO tour_rating(id,stars) VALUES(?,?)", (tid, stars))
            else:
                db.execute("DELETE FROM tour_rating WHERE id=?", (tid,))
        if note != cur["notiz"]:
            from . import tagebuch_abgleich
            tagebuch_abgleich.notiz_set(tid, note)
    else:
        db.execute("UPDATE guide_tours SET my_stars=?, my_note=? WHERE id=?", (stars or None, note or None, gid))
    return meine_lesen(gid)


def notiz_treffer(n):
    """Kennungen der Buchtouren, in deren eigener Notiz (mit Tour: Notiz der Tour) der normalisierte Suchtext `n` vorkommt."""
    ids = set()
    ver = verknuepfungen()
    for r in db.query("SELECT id,my_note FROM guide_tours WHERE my_note IS NOT NULL AND my_note<>''"):
        if r["id"] not in ver and n in wb.normal(r["my_note"]):
            ids.add(r["id"])
    if ver:
        gid_je_tour = {}
        for g, t in ver.items():
            gid_je_tour.setdefault(t, []).append(g)
        for r in db.query("SELECT id,note FROM tour_notes WHERE note IS NOT NULL AND note<>''"):
            if r["id"] in gid_je_tour and n in wb.normal(r["note"]):
                ids.update(gid_je_tour[r["id"]])
    return ids


# ---------- Soll-Ist ----------
_ZAHL = r"(\d{1,3}(?:[.,]\d{1,2})?)"
_VOR = r"\s*[:=]?\s*(?:ca\.?|circa|etwa|rund|~)?\s*"
_LABEL_KM = r"(?<![\wäöüß])(?:länge|laenge|weglänge|weglaenge|streckenlänge|streckenlaenge|strecke|gesamtstrecke|distanz)(?:\s+laut\s+\w+)?"
_LABEL_UP = r"(?<![\wäöüß/-])(?:höhenmeter|hoehenmeter|aufstieg|anstieg)(?:\s+laut\s+\w+)?"
_LABEL_T = r"(?<![\wäöüß])(?:gehzeit|wanderzeit|laufzeit|gesamtzeit|gesamtdauer|dauer)(?:\s+laut\s+\w+)?"
RX_KM = re.compile(_LABEL_KM + _VOR + _ZAHL + r"\s*km\b", re.I)
RX_UP = re.compile(_LABEL_UP + _VOR + r"(\d{1,2}\.\d{3}|\d{1,4})\s*(?:hm|m|höhenmeter)(?![\wäöü])", re.I)
RX_T = re.compile(_LABEL_T + _VOR + r"(?:(\d{1,2}):(\d{2})\s*(?:h|std\.?|stunden)?(?![\wäöü:])|(\d{1,2})\s*(?:h|std\.?|stunden?)(?:\s*(\d{1,2})\s*(?:min\.?|minuten)?)?(?![\wäöü])|(\d{1,2},\d)\s*(?:h|std\.?|stunden?)(?![\wäöü])|(\d{2,3})\s*min(?:\.|uten)?(?![\wäöü]))", re.I)
TOLERANZ = 1.06                          # mehrere Angaben im Text, die sich um höchstens 6 % unterscheiden, gelten als dieselbe Angabe (Website 8,04 km, Broschüre 8,1 km)


def _eindeutig(werte, lo, hi):
    """Erster Wert, wenn alle gefundenen Werte (im sinnvollen Bereich) höchstens um TOLERANZ auseinanderliegen; sonst None (widersprüchlich, also nicht sicher)."""
    w = [x for x in werte if lo <= x <= hi]
    if not w or max(w) / min(w) > TOLERANZ:
        return None
    return w[0]


def buchwerte(text):
    """Länge (km), Aufstieg (m) und Dauer (Sekunden) laut Beschreibungstext; nicht Gefundenes oder Widersprüchliches ist None."""
    t = str(text or "")
    km = [float(m.group(1).replace(",", ".")) for m in RX_KM.finditer(t)]
    up = [float(m.group(1).replace(".", "")) for m in RX_UP.finditer(t)]
    du = []
    for m in RX_T.finditer(t):
        h1, m1, h2, m2, dez, mi = m.groups()
        if h1 is not None:
            if int(m1) > 59:
                continue
            du.append(int(h1) * 3600 + int(m1) * 60)
        elif h2 is not None:
            if m2 is not None and int(m2) > 59:
                continue
            du.append(int(h2) * 3600 + int(m2 or 0) * 60)
        elif dez is not None:
            du.append(round(float(dez.replace(",", ".")) * 3600))
        elif mi is not None:
            du.append(int(mi) * 60)
    return {"km": _eindeutig(km, 0.3, 300), "up": _eindeutig(up, 5, 9000), "dauer": _eindeutig(du, 300, 48 * 3600)}


def abweichung(buch, echt):
    """Abweichung der echten Tour vom Buchwert in ganzen Prozent (positiv = die Tour ist größer/länger als im Buch); None ohne gültige Werte."""
    if not buch or echt is None or buch <= 0:
        return None
    return round((echt - buch) / buch * 100)


def soll_ist(gid):
    """Zeilen [{"k": "km"|"up"|"dauer", "buch": …, "echt": …, "abw": %}] für eine Buchtour mit verknüpfter eigener Tour, deren Beschreibung die Werte verlässlich nennt.
    Leer, wenn es keine Tour gibt, die Buchtour ihren Text aus der eigenen Tour hat (eigener Wanderführer) oder nichts sicher lesbar ist. Nur Anzeige."""
    r = db.one("SELECT beschr,tour_id,COALESCE(book,'') book FROM guide_tours WHERE id=?", (gid,))
    if not r or not (r["beschr"] or "").strip() or r["tour_id"]:
        return []
    if db.one("SELECT 1 FROM guide_auswahl WHERE book=?", (r["book"],)):
        return []                                   # Buch aus eigenen Touren: der Text nennt die eigenen Werte, kein Buchwert
    tid = tour_von(gid)
    if not tid:
        return []
    t = db.one("SELECT dist_m,up_m,dur_s FROM tours WHERE id=?", (tid,))
    if not t:
        return []
    b = buchwerte(r["beschr"])
    echt = {"km": (t["dist_m"] or 0) / 1000 if t["dist_m"] else None, "up": t["up_m"] if t["up_m"] is not None else None, "dauer": t["dur_s"] or None}
    out = []
    for k in ("km", "up", "dauer"):
        a = abweichung(b[k], echt[k])
        if a is not None:
            out.append({"k": k, "buch": b[k], "echt": round(echt[k], 3) if k == "km" else echt[k], "abw": a})
    return out


# ---------- Einkehr ----------
_LEER = re.compile(r"^(?:[-•*]\s*)?(?:einkehr\s*:?\s*)?(?:nicht angegeben|keine(?: angabe| angaben| genannt| angegeben)?|k\.\s?a\.|-)\.?$", re.I)


def einkehr_titel(titel):
    n = wb.normal(titel)
    return "einkehr" in n or n.startswith("rast ") or n == "rast"


def einkehr_liste():
    """Alle Buchtouren mit Abschnitt „Einkehr …“: [{"id", "book", "ordner", "title", "tour", "abschnitte": [{"titel", "text"}]}], nach Buch und Titel."""
    from . import wanderfuehrer
    ordner = wanderfuehrer.book_folders()
    ver = verknuepfungen()
    out = []
    for r in db.query("SELECT id,COALESCE(book,'') book,title,beschr FROM guide_tours WHERE beschr LIKE '%inkehr%' OR beschr LIKE '%rast%' ORDER BY book,title,id"):
        ab = []
        for a in wb.abschnitte(r["beschr"], r["title"]):
            if not a["titel"] or not einkehr_titel(a["titel"]) or a["quellen"]:
                continue
            zeilen = [z for z in a["text"].split("\n") if z.strip() and not _LEER.match(z.strip())]
            if zeilen:
                ab.append({"titel": a["titel"], "text": "\n".join(zeilen)})
        if ab:
            out.append({"id": r["id"], "book": r["book"], "ordner": ordner.get(r["book"]) or "", "title": r["title"] or "", "tour": ver.get(r["id"]), "abschnitte": ab})
        if len(out) >= EINKEHR_MAX:
            break
    return out


@router.get("/api/guides/einkehr")
def api_einkehr():
    return {"eintraege": einkehr_liste()}
