"""3.102.0 – „Eigener Wanderführer“: aus den am besten bewerteten eigenen Touren einer Region und Sportart ein ganz normales Buch zusammenstellen.

Modell (die einfachste, zu den importierten Büchern passende Lösung): Das Ergebnis ist ein NORMALES Buch in `guide_tours` – genau wie ein Buch aus GPX-Dateien:
die Strecke (auf höchstens 400 Punkte ausgedünnt, wie beim Import) steht in der Buchtour selbst, dazu Titel (= Tourname), Strecke (km) und Aufstieg (m). Neu ist nur
die Verknüpfung `guide_tours.tour_id` (die eigene Tour, aus der die Buchtour entstand). Weil die Strecke dieselbe ist, erkennt der vorhandene „gewandert“-Abgleich die
Tour von selbst (Fortschritt, Karte, Planen, Tournamen angleichen, Export/Import im Austauschformat funktionieren unverändert); `tour_id` sichert den Abgleich zusätzlich
ab (more.api_guides_progress) und erkennt beim Aktualisieren, welche Touren schon im Buch sind.

Beschreibung je Buchtour: Eckdaten (Strecke, Aufstieg, Dauer, Bewertung, Datum – in der Sprache der Oberfläche) und darunter die Notiz der Tour. Bilder: bis zu 6 Tourfotos
(das Titelfoto der Tour zuerst, dann die besten, gleichmäßig über die Tour verteilt: photos.pick_best), später änderbar; Text und Bilder sind danach eigene Daten der Buchtour
(`beschr_orig`, „von dir geändert“ wie in 3.101.0). Aktualisieren fügt nur NEUE Touren hinzu und löscht oder überschreibt nie etwas.

Auswahlkriterien am Buch (Tabelle `guide_auswahl`): Region (Gebiet „g:<Kennung>“, Land „c|<Land>“, Bundesland „s|<Land>|<Bundesland>“), Sportarten (Liste einfacher Sportarten;
Statistik-Gruppen werden beim Anlegen aufgelöst), Mindestbewertung (Sterne) und `gesehen` (Touren, die beim Anlegen oder Aktualisieren vorgeschlagen wurden – auch abgewählte –
werden nicht noch einmal als „neu“ angeboten). Die Kriterien gehen optional in die Austauschdatei (`auswahl`, Version 1 bleibt)."""
import json
import re
import time
from datetime import datetime

from fastapi import APIRouter, HTTPException

from . import db, gebiete, photos, routes, stat_gruppen, tracks, wanderfuehrer as wf, wf_beschreibung as wb
from .gpxtools import TZ

router = APIRouter()

MAX_TOUREN = 300                       # Buchtouren je Anlegen/Hinzufügen
MIN_VORGABE = 4
BILDER_JE_TOUR = wb.BILD_MAX
FOTO_SEITE = 700                       # längste Seite des Vorschaubilds, aus dem das Buchbild entsteht
_REGION_RX = re.compile(r"^(g:[A-Za-z0-9_\-.]{1,60}|c\|[^|]{1,80}|s\|[^|]{1,80}\|[^|]{1,80})$")
_SPORT_RX = re.compile(r"^[A-Za-z0-9_]{1,40}$")

# Beschriftung der Eckdaten in der Sprache der Oberfläche (der Text wird einmal gespeichert und ist danach Text der Buchtour)
_L = {
    "de": ("Strecke", "Aufstieg", "Dauer", "Bewertung", "Datum", "{} von 5 Sternen", ","),
    "en": ("Distance", "Ascent", "Duration", "Rating", "Date", "{} of 5 stars", "."),
    "fr": ("Distance", "Dénivelé positif", "Durée", "Note", "Date", "{} étoiles sur 5", ","),
    "es": ("Distancia", "Desnivel positivo", "Duración", "Valoración", "Fecha", "{} de 5 estrellas", ","),
}


def _fehler(code, text):
    raise HTTPException(code, text)


# ---------- Kriterien ----------
def _region_ok(region):
    r = str(region or "").strip()
    if not r:
        return ""
    if not _REGION_RX.match(r):
        _fehler(400, "Ungültige Region")
    return r


def _sports_ok(sports):
    """Liste der Sportarten (einfache Sportarten oder „sgrp:<id>“) -> Liste einfacher Sportarten (leer = alle Sportarten)."""
    if isinstance(sports, str):
        sports = [x for x in sports.split(",") if x]
    if not isinstance(sports, list) or len(sports) > 40:
        _fehler(400, "Ungültige Sportart")
    sp = []
    for x in sports:
        if not isinstance(x, str) or not (stat_gruppen.FILTER_RE.match(x)):
            _fehler(400, "Ungültige Sportart")
        sp.append(x)
    m = stat_gruppen.expand(sp)
    return sorted(m) if m else []


def _min_ok(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        n = MIN_VORGABE
    return max(1, min(5, n))


def region_name(region):
    """Anzeigename einer Region (Gebiet, Land, Bundesland) oder ""."""
    r = str(region or "")
    try:
        if r.startswith("g:"):
            return gebiete.name(r[2:])
    except KeyError:
        return ""
    if r.startswith("c|"):
        return r[2:]
    if r.startswith("s|"):
        return r.split("|")[2]
    return ""


def _region_ids(region):
    """Menge der Tour-Kennungen in der Region; None = keine Einschränkung."""
    r = str(region or "")
    if not r:
        return None
    if r.startswith("g:"):
        return set(gebiete.tour_ids(r[2:]))
    p = r.split("|")
    if p[0] == "c":
        return {x["id"] for x in db.query("SELECT id FROM tour_geo WHERE country=?", (p[1],))}
    return {x["id"] for x in db.query("SELECT id FROM tour_geo WHERE country=? AND state=?", (p[1], p[2]))}


def _strecke(tid):
    """Strecke einer Tour als [(lat, lng)] (Zwischenspeicher, sonst die gespeicherte GPX-Datei); leer ohne Strecke."""
    try:
        d = routes.load(tid)
        if not d:
            gf = tracks.gpx_file(tid)
            d = tracks.points_from_gpx(gf.read_text(encoding="utf-8")) if gf.exists() else None
    except Exception:  # noqa
        d = None
    return [(float(p[0]), float(p[1])) for p in (d or []) if abs(p[0]) <= 90 and abs(p[1]) <= 180]


_SELECT = ("SELECT t.id,t.name,t.sport,t.start_ts,t.dist_m,t.dur_s,t.up_m,r.stars,(SELECT note FROM tour_notes n WHERE n.id=t.id) note,"
           "(SELECT COUNT(*) FROM photos p WHERE p.tour_id=t.id AND COALESCE(p.manual,0)!=2) fotos FROM tours t LEFT JOIN tour_rating r ON r.id=t.id WHERE t.start_ts IS NOT NULL")
_ORDER = " ORDER BY COALESCE(r.stars,0) DESC, t.start_ts DESC, t.id"


def _hat_strecke(tid):
    return routes.path_full(tid).exists() or tracks.gpx_file(tid).exists()


def _eintrag(r):
    return {"tour": r["id"], "name": r["name"] or "", "sport": r["sport"], "ts": r["start_ts"], "stars": r["stars"] or 0,
            "km": round((r["dist_m"] or 0) / 1000, 1), "up": round(r["up_m"]) if r["up_m"] is not None else None,
            "dauer": r["dur_s"], "note": bool((r["note"] or "").strip()), "fotos": r["fotos"]}


def kandidaten(region="", sports=(), mn=MIN_VORGABE):
    """Passende Touren (Region, Sportart, Mindestbewertung), beste Bewertung zuerst, dann neueste. -> (Liste, Zahl ohne Strecke)."""
    ids = _region_ids(region)
    menge = stat_gruppen.expand(list(sports)) if sports else None
    rows = db.query(_SELECT + " AND r.stars>=?" + _ORDER, (_min_ok(mn),))
    out, ohne = [], 0
    for r in rows:
        if ids is not None and r["id"] not in ids:
            continue
        if not stat_gruppen.passt(r["sport"], menge):
            continue
        if not _hat_strecke(r["id"]):
            ohne += 1
            continue
        out.append(_eintrag(r))
    return out, ohne


def eintraege(ids):
    """Die gewählten Touren (beliebige eigene Touren mit Strecke, auch außerhalb der Kriterien: „weitere hinzufügen“) in der Reihenfolge des Vorschlags; Unbekanntes fällt weg."""
    ids = list(dict.fromkeys(str(i) for i in ids)) if isinstance(ids, list) else []
    out = []
    for i in range(0, len(ids), 500):
        part = ids[i:i + 500]
        out += [r for r in db.query(_SELECT + f" AND t.id IN ({','.join('?' * len(part))})", tuple(part)) if _hat_strecke(r["id"])]
    out.sort(key=lambda r: (-(r["stars"] or 0), -(r["start_ts"] or 0), r["id"]))
    return [_eintrag(r) for r in out]


def _schon_im_buch(book):
    """(Tour-Kennungen mit Verknüpfung, [(Titelschlüssel, km)]) der vorhandenen Buchtouren."""
    rows = db.query("SELECT tour_id,title,km FROM guide_tours WHERE COALESCE(book,'')=?", (book,))
    return {r["tour_id"] for r in rows if r["tour_id"]}, [(wf._key(r["title"]), r["km"]) for r in rows]


def _drin(c, ids, da):
    return c["tour"] in ids or any(k == wf._key(c["name"]) and t is not None and abs(t - c["km"]) < 0.05 for k, t in da)


# ---------- Beschreibung und Bilder ----------
def _zeit(s):
    s = int(round(s or 0))
    return f"{s // 3600}:{s % 3600 // 60:02d} h"


def beschreibung(t, lang="de"):
    """Vorbelegte Beschreibung: Eckdaten (eine Zeile) und darunter die Notiz der Tour."""
    lang = _lang(lang)
    sa, au, da, be, dt, st, dez = _L[lang]
    num = lambda x, n=1: (f"{x:.{n}f}".replace(".", dez))
    teile = [f"{sa}: {num(t['km'])} km"]
    if t.get("up") is not None:
        teile.append(f"{au}: {t['up']} m")
    if t.get("dauer"):
        teile.append(f"{da}: {_zeit(t['dauer'])}")
    if t.get("stars"):
        teile.append(f"{be}: {st.format(t['stars'])}")
    if t.get("ts"):
        d = datetime.fromtimestamp(t["ts"], tz=TZ)
        teile.append(f"{dt}: " + (d.strftime("%Y-%m-%d") if lang == "en" else d.strftime("%d.%m.%Y") if lang in ("de",) else d.strftime("%d/%m/%Y")))
    text = " | ".join(teile)
    note = (db.one("SELECT note FROM tour_notes WHERE id=?", (t["tour"],)) or {}).get("note") or ""
    return wb.text_sauber(text + ("\n\n" + note.strip() if note.strip() else ""))


def foto_auswahl(tid, n=BILDER_JE_TOUR):
    """Foto-Kennungen der Tour für die Buchtour: das Titelfoto der Tour zuerst, dann die besten (Sterne, Schärfe, gleichmäßig über die Tour), höchstens n."""
    rows = db.query("SELECT id,taken_ts,rating,sharp FROM photos WHERE tour_id=? AND COALESCE(manual,0)!=2 ORDER BY taken_ts,id", (str(tid),))
    if not rows:
        return []
    cover = photos.cover_pick(rows)
    best = [r["id"] for r in photos.pick_best(rows, n)]
    out = [cover["id"]] if cover else []
    out += [i for i in best if i not in out]
    if len(out) < n:                                    # ausgesonderte (unscharfe) Fotos nur, wenn sonst zu wenig da sind
        out += [r["id"] for r in rows if r["id"] not in out and (r.get("rating") if r.get("rating") is not None else 0) >= 0][:n - len(out)]
    return out[:n]


def _foto_roh(pid):
    p = photos.thumb(pid, FOTO_SEITE)
    return p.read_bytes() if p else None


def bild_aus_foto(gid, pid):
    """Ein Tourfoto als Bild ans Ende der Buchtour. ValueError mit verständlichem Grund (voll, Foto nicht lesbar)."""
    raw = None
    try:
        raw = _foto_roh(pid)
    except Exception:  # noqa
        raw = None
    if not raw:
        raise ValueError("Das Foto ist nicht lesbar")
    bid = wb.bild_anfuegen(gid, raw)
    db.execute("UPDATE guide_images SET photo_id=? WHERE id=?", (pid, bid))
    return bid


# ---------- Anlegen und Hinzufügen ----------
def _buchtour_neu(book, c, lang):
    """Eine Buchtour aus der eigenen Tour c (Eintrag aus `kandidaten`) anlegen. -> (Kennung, Beschreibung übernommen?, Zahl Bilder) oder None ohne Strecke."""
    line = _strecke(c["tour"])
    if len(line) < 3:
        return None
    pts = wf._duenne([[round(a, 5), round(b, 5)] for a, b in line])
    km = round(c["km"], 3) if c["km"] else wf.guide_stats("<x/>", [(p[0], p[1]) for p in pts])[0]
    text = beschreibung(c, lang)
    gid = db.execute("INSERT INTO guide_tours(book,title,pts,km,up,tour_id,beschr,beschr_orig,beschr_edit) VALUES(?,?,?,?,?,?,?,?,0)",
                     (book, (c["name"] or "Tour")[:wf.MAX_TITLE], json.dumps(pts), km, c["up"], c["tour"], text or None, text or None))
    n = 0
    for pid in foto_auswahl(c["tour"]):
        try:
            bild_aus_foto(gid, pid)
            n += 1
        except ValueError as e:
            if "Speicher" in str(e):
                break                                   # voll: weitere Bilder gar nicht erst versuchen
    return gid, bool(text), n


def _lang(v):
    return v if v in _L else "de"


@router.get("/api/guides/eigen/vorschlag")
def api_vorschlag(region: str = "", sports: str = "", min: int = MIN_VORGABE, book: str = ""):
    """Vorschlagsliste für den Assistenten: passende Touren, beste Bewertung zuerst, dann neueste. `book`: vorhandenes Buch (zeigt „im Buch“ je Tour)."""
    region, sp, mn = _region_ok(region), _sports_ok(sports), _min_ok(min)
    cand, ohne = kandidaten(region, sp, mn)
    ids, da = _schon_im_buch(book) if book else (set(), [])
    for c in cand:
        c["imBuch"] = bool(book) and _drin(c, ids, da)
    return {"items": cand[:MAX_TOUREN * 2], "total": len(cand), "ohneStrecke": ohne, "regionName": region_name(region), "sports": sp, "min": mn, "region": region}


@router.get("/api/guides/eigen/suche")
def api_suche(q: str = "", limit: int = 40):
    """„Weitere Tour hinzufügen“: eigene Touren mit Strecke, deren Name `q` enthält (ohne Rücksicht auf Groß-/Kleinschreibung und Akzente), beste Bewertung zuerst, dann neueste."""
    from . import suche
    q = (q or "").strip()[:80]
    out = []
    for r in db.query(_SELECT + _ORDER):
        if q and not suche.smatch(r["name"] or "", q):
            continue
        if _hat_strecke(r["id"]):
            out.append(_eintrag(r))
            if len(out) >= max(1, min(limit, 100)):
                break
    return {"items": out}


@router.post("/api/guides/eigen")
def api_anlegen(body: dict):
    """Eigenen Wanderführer anlegen: {name, ordner?, region?, sports?, min?, tours: [Tour-Kennungen], lang?}. Das Buch muss neu sein (kein vorhandener Name)."""
    name = wf._pruefe_name(body.get("name"), "Buch", wf.MAX_BOOK)
    if wf._existing_book(name) is not None:
        _fehler(409, f"Ein Buch „{name}“ gibt es schon")
    region, sp, mn = _region_ok(body.get("region")), _sports_ok(body.get("sports") or []), _min_ok(body.get("min"))
    gew, cand = eintraege(body.get("tours")), kandidaten(region, sp, mn)[0]
    if not gew:
        _fehler(400, "Keine Tour gewählt")
    if len(gew) > MAX_TOUREN:
        _fehler(400, f"Zu viele Touren (höchstens {MAX_TOUREN} je Buch)")
    ordner = None
    if str(body.get("ordner") or "").strip():
        ordner = wf._pruefe_name(body.get("ordner"), "Ordner", wf.MAX_FOLDER)
        if wf._key(ordner) == wf._key(wf.OHNE_ORDNER):
            _fehler(400, f"„{wf.OHNE_ORDNER}“ ist kein Ordnername")
    lang = _lang(body.get("lang"))
    n, bt, bi = 0, 0, 0
    for c in gew:
        r = _buchtour_neu(name, c, lang)
        if r:
            n += 1
            bt += 1 if r[1] else 0
            bi += r[2]
    if not n:
        _fehler(400, "Keine der Touren hat eine Strecke")
    gesehen = sorted({c["tour"] for c in cand})
    db.execute("INSERT OR REPLACE INTO guide_auswahl(book,region,region_name,sports,min_stars,ts,gesehen) VALUES(?,?,?,?,?,?,?)",
               (name, region, region_name(region), json.dumps(sp), mn, int(time.time()), json.dumps(gesehen)))
    if ordner is not None:
        k = wf._key(ordner)
        db.execute("INSERT OR IGNORE INTO guide_folders(k,name) VALUES(?,?)", (k, ordner))
        db.execute("INSERT OR REPLACE INTO guide_book_folder(book,fk) VALUES(?,?)", (name, k))
    return {"ok": True, "book": name, "touren": n, "beschreibungen": bt, "bilder": bi}


def _auswahl(book):
    r = db.one("SELECT region,region_name,sports,min_stars,ts,gesehen FROM guide_auswahl WHERE book=?", (book,))
    if not r:
        return None
    try:
        sp = json.loads(r["sports"] or "[]")
    except ValueError:
        sp = []
    try:
        ge = set(json.loads(r["gesehen"] or "[]"))
    except ValueError:
        ge = set()
    return {"region": r["region"] or "", "regionName": r["region_name"] or "", "sports": sp, "min": r["min_stars"] or MIN_VORGABE, "ts": r["ts"], "gesehen": ge}


@router.get("/api/guides/eigen/auswahl")
def api_auswahl(book: str = ""):
    a = _auswahl(book)
    if not a:
        _fehler(404, "Dieses Buch hat keine Auswahlkriterien")
    a.pop("gesehen")
    return a


@router.get("/api/guides/eigen/neu")
def api_neu(book: str = ""):
    """„Neue Touren der Auswahl hinzufügen?“: passende Touren, die noch nicht im Buch sind und bisher nicht vorgeschlagen wurden."""
    a = _auswahl(book)
    if not a or not db.one("SELECT 1 FROM guide_tours WHERE COALESCE(book,'')=? LIMIT 1", (book,)):
        _fehler(404, "Dieses Buch hat keine Auswahlkriterien")
    cand, ohne = kandidaten(a["region"], a["sports"], a["min"])
    ids, da = _schon_im_buch(book)
    neu = [c for c in cand if c["tour"] not in a["gesehen"] and not _drin(c, ids, da)]
    return {"items": neu[:MAX_TOUREN], "total": len(neu), "ohneStrecke": ohne, "region": a["region"], "regionName": a["regionName"], "sports": a["sports"], "min": a["min"]}


@router.post("/api/guides/eigen/hinzu")
def api_hinzu(body: dict):
    """Gewählte neue Touren zum Buch hinzufügen (nie etwas löschen oder überschreiben). Die übrigen Vorschläge (`gesehen`) werden nicht noch einmal angeboten."""
    book = str(body.get("book") if body.get("book") is not None else "")
    a = _auswahl(book)
    if not a or not db.one("SELECT 1 FROM guide_tours WHERE COALESCE(book,'')=? LIMIT 1", (book,)):
        _fehler(404, "Dieses Buch hat keine Auswahlkriterien")
    gew, cand = eintraege(body.get("tours")), kandidaten(a["region"], a["sports"], a["min"])[0]
    ids, da = _schon_im_buch(book)
    gew = [c for c in gew if not _drin(c, ids, da)][:MAX_TOUREN]
    lang = _lang(body.get("lang"))
    n, bt, bi = 0, 0, 0
    for c in gew:
        r = _buchtour_neu(book, c, lang)
        if r:
            n += 1
            bt += 1 if r[1] else 0
            bi += r[2]
    ge = a["gesehen"] | {c["tour"] for c in cand if c["tour"] not in ids}        # alles, was jetzt vorgeschlagen war (auch Abgewähltes), wird nicht noch einmal gefragt
    db.execute("UPDATE guide_auswahl SET gesehen=? WHERE book=?", (json.dumps(sorted(ge)), book))
    return {"ok": True, "touren": n, "beschreibungen": bt, "bilder": bi}


# ---------- Fotos der Tour für den Bilder-Dialog ----------
def _tour_von(gid):
    r = db.one("SELECT id,tour_id FROM guide_tours WHERE id=?", (gid,))
    if not r:
        _fehler(404, "Buchtour nicht gefunden")
    return r


@router.get("/api/guides/tour/{gid}/fotos")
def api_tour_fotos(gid: int):
    """Fotos der verknüpften eigenen Tour für den Foto-Auswahl-Dialog (zeitlich geordnet); `schon`: ist als Bild in der Buchtour. Ohne verknüpfte Tour: leer."""
    r = _tour_von(gid)
    if not r["tour_id"]:
        return {"fotos": [], "verknuepft": False, "max": BILDER_JE_TOUR}
    have = {x["photo_id"] for x in db.query("SELECT photo_id FROM guide_images WHERE gid=? AND photo_id IS NOT NULL", (gid,))}
    rows = db.query("SELECT id,taken_ts,rating,path,mtime,size FROM photos WHERE tour_id=? AND COALESCE(manual,0)!=2 AND COALESCE(rating,0)>=0 ORDER BY taken_ts,id", (str(r["tour_id"]),))
    return {"fotos": [{"id": p["id"], "v": photos.ver(p["path"], p["mtime"], p["size"]), "rating": p["rating"] or 0, "schon": p["id"] in have} for p in rows[:400]],
            "verknuepft": True, "max": BILDER_JE_TOUR}


@router.post("/api/guides/tour/{gid}/bilder/fotos")
def api_tour_fotos_neu(gid: int, body: dict):
    """Gewählte Tourfotos als Bilder ans Ende der Buchtour ({"ids": [Foto-Kennungen]}); höchstens bis zur Grenze, nur Fotos der verknüpften Tour."""
    r = _tour_von(gid)
    if not r["tour_id"]:
        _fehler(400, "Diese Buchtour gehört zu keiner eigenen Tour")
    ids = body.get("ids")
    if not isinstance(ids, list) or not ids or any(isinstance(i, bool) or not isinstance(i, int) for i in ids):
        _fehler(400, "Kein Foto gewählt")
    mine = {x["id"] for x in db.query("SELECT id FROM photos WHERE tour_id=?", (str(r["tour_id"]),))}
    have = {x["photo_id"] for x in db.query("SELECT photo_id FROM guide_images WHERE gid=? AND photo_id IS NOT NULL", (gid,))}
    for pid in list(dict.fromkeys(ids)):
        if pid not in mine:
            _fehler(400, "Das Foto gehört nicht zur Tour")
        if pid in have:
            continue
        try:
            bild_aus_foto(gid, pid)
        except ValueError as e:
            m = str(e)
            _fehler(409 if ("Bilder" in m or "Speicher" in m) else 400, m)
    return wb._info(wb._tour_or_404(gid))
