"""3.101.0 – Wanderführer: Beschreibung (Text) und Bilder je Buchtour, Beschreibung je Buch.

Modell: `guide_tours.beschr` (Text), `beschr_orig` (Stand beim Import, zum ausdrücklichen Wiederherstellen), `beschr_edit` (1 = von dir geändert);
Bilder in `guide_images` (Liste je Buchtour mit Reihenfolge `pos`, das erste ist das Titelbild der Buchtour); Buchtext in `guide_bookinfo`.
Alles liegt in der Datenbank und damit in jeder Sicherung. Der Import (ZIP und Austauschdatei) füllt nur Leeres: ein vorhandener oder bearbeiteter Text,
vorhandene Bilder bleiben, wie sie sind. Die Werte aus der GPX-Datei (Strecke, Aufstieg) bleiben maßgeblich; der Text ist eine Beigabe.

Urheberrecht: Texte und Bilder aus Wanderführern sind nur für den privaten Gebrauch gedacht (siehe Handbuch); die App teilt sie nie öffentlich
(keine Freigabe-Links, kein Tagebuch-Bild-Upload, nur die ausdrückliche Austauschdatei)."""
import hashlib
import io
import re
import time
import unicodedata

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response

from . import db

router = APIRouter()

TEXT_MAX = 20000                       # Zeichen je Beschreibung
ZIP_TEXT_MAX = 400_000                 # Bytes einer Textdatei in der ZIP (größere werden übersprungen)
BILD_MAX = 6                           # Bilder je Buchtour
BILD_SEITE = 600                       # längste Seite nach dem Verkleinern (Pixel)
BILD_ZIEL = 60_000                     # Zielgröße je Bild (Bytes); die Qualität sinkt, bis es passt (typisch 30–60 kB)
BILD_ROH_MAX = 8 * 1024 * 1024         # hochgeladenes Original (Bytes)
BILD_PIXEL_MAX = 40_000_000
BILD_GESAMT_MAX = 200 * 1024 * 1024    # alle Bilder aller Buchtouren zusammen (Bytes in der Datenbank)
EXPORT_BILD_SEITE, EXPORT_BILD_ZIEL = 400, 35_000
EXPORT_BILDER_MAX_ZEICHEN = 60_000_000  # Bilder in der Austauschdatei insgesamt (Zeichen der Base64-Adressen); darüber bleiben weitere Bilder draußen
IMPORT_BILD_ZEICHEN = 300_000          # Daten-Adresse eines Bilds in der Austauschdatei (größere werden übersprungen)
_DATA_RX = re.compile(r"^data:image/(jpeg|png|webp);base64,")


# ---------- Text ----------
def text_lesen(raw):
    """Bytes einer Textdatei -> Text (UTF-8, sonst Windows-1252)."""
    try:
        return bytes(raw).decode("utf-8-sig")
    except UnicodeDecodeError:
        return bytes(raw).decode("cp1252", "replace")


def text_sauber(t):
    """Beschreibung bereinigen: Zeilenenden vereinheitlichen, Steuerzeichen raus, Leerraum am Zeilenende, höchstens eine Leerzeile in Folge, auf TEXT_MAX kürzen."""
    t = str(t if t is not None else "").replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", t)
    t = "\n".join(z.rstrip() for z in t.split("\n"))
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t[:TEXT_MAX].rstrip()


def _ueberschrift(zeile):
    """Überschrift = Zeile in Großbuchstaben (ein Zusatz in Klammern darf klein sein: „START UND ANREISE (laut Broschüre)“)."""
    z = zeile.strip()
    if not z or len(z) > 110 or z[0] in "-•*" or z.endswith((".", ":", ",")):
        return False
    kopf = re.split(r"\s\(", z, maxsplit=1)[0]
    if ":" in kopf:
        return False
    buchst = [c for c in kopf if c.isalpha()]
    return len(buchst) >= 4 and all(c.isupper() for c in buchst)


_KLEIN = {"bedeutet", "und", "von", "laut", "der", "die", "das", "zu", "im", "in", "am", "an", "auf", "mit", "für", "vom", "zum", "zur", "bei", "nach", "oder", "des"}


def _schoen(kopf):
    """Überschrift in Großbuchstaben lesbar machen: „TIPPS UND BESONDERHEITEN“ -> „Tipps und Besonderheiten“ (Wörter mit Punkt, z. B. Adressen, klein)."""
    m0 = re.match(r"^(.*?)(\s\(.*)?$", kopf, re.S)
    rest = m0.group(2) or ""                                         # Zusatz in Klammern bleibt, wie er dasteht
    teile = re.split(r"(\s+)", m0.group(1))
    out = []
    for i, w in enumerate(teile):
        if not w.strip():
            out.append(w)
            continue
        m = re.match(r"^([„“\"(]*)(.*?)([“”\")]*)$", w)
        pre, core, post = m.group(1), m.group(2), m.group(3)
        low = core.lower()
        if "." in core or "/" in core or any(c.isdigit() for c in core):
            core = low if "." in core else core
        elif low in _KLEIN and i:
            core = low
        else:
            core = "-".join(x[:1].upper() + x[1:] for x in low.split("-"))
        out.append(pre + core + post)
    return "".join(out) + rest


def abschnitte(text, titel=""):
    """Text in Abschnitte teilen: [{"titel": …, "text": …, "quellen": bool}]. Ohne erkennbare Überschrift (Fallback): ein Abschnitt mit dem ganzen Text.
    Text vor der ersten Überschrift ist der Einstieg (titel ""); die Kopfzeile „01 – Tourname“ davor entfällt (steht schon als Titel da)."""
    zeilen = str(text or "").split("\n")
    # erste Zeile = Titel der Tour (mit Nummer): überflüssig
    if zeilen and zeilen[0].strip():
        z0 = zeilen[0].strip()
        n0 = re.sub(r"\W+", "", z0).casefold()
        nt = re.sub(r"\W+", "", titel or "").casefold()
        if re.match(r"^\d+\s*[–—-]", z0) or (nt and nt in n0 and len(z0) < len(titel) + 12):
            zeilen = zeilen[1:]
    out, cur = [], {"titel": "", "zeilen": [], "quellen": False}
    for z in zeilen:
        if _ueberschrift(z):
            out.append(cur)
            kopf = z.strip()
            cur = {"titel": _schoen(kopf), "zeilen": [], "quellen": kopf.casefold().startswith("quellen")}
        else:
            cur["zeilen"].append(z)
    out.append(cur)
    # „Quelle: …“ als Schlusszeile ohne eigene Überschrift (Saar-Hunsrück-Texte): ab dieser Zeile ein eigener Abschnitt „Quellen“ (er wird immer offen gezeigt)
    if not any(a["quellen"] for a in out):
        letzte = out[-1]
        for k, z in enumerate(letzte["zeilen"]):
            if re.match(r"^\s*Quellen?\s*:", z):
                out.append({"titel": "Quellen", "zeilen": letzte["zeilen"][k:], "quellen": True})
                letzte["zeilen"] = letzte["zeilen"][:k]
                break
    res = []
    for a in out:
        t = "\n".join(a["zeilen"]).strip("\n").strip()
        if t or a["titel"]:
            res.append({"titel": a["titel"], "text": t, "quellen": a["quellen"]})
    if not res and str(text or "").strip():
        res = [{"titel": "", "text": str(text).strip(), "quellen": False}]
    return res


def normal(s):
    """Vergleichsschlüssel für die Suche: klein, ohne Akzente (ä = a), ß = ss."""
    s = unicodedata.normalize("NFD", str(s or "").casefold())
    return "".join(c for c in s if not unicodedata.combining(c)).replace("ß", "ss")


# ---------- Bilder ----------
def bild_jpeg(raw, seite=BILD_SEITE, ziel=BILD_ZIEL):
    """Bild prüfen und neu kodieren (JPEG, Metadaten fallen weg): längste Seite höchstens `seite` (nie hochgerechnet), Qualität so, dass es etwa `ziel` Bytes
    nicht überschreitet; reicht die Qualität nicht, wird es etwas kleiner. ValueError bei allem, was kein lesbares Bild ist."""
    from PIL import Image, ImageOps
    try:
        im = Image.open(io.BytesIO(bytes(raw)))
        if im.format not in ("JPEG", "PNG", "WEBP", "MPO"):
            raise ValueError("Format nicht unterstützt")
        if im.width * im.height > BILD_PIXEL_MAX:
            raise ValueError("Bild zu groß")
        im.load()
    except ValueError:
        raise
    except Exception as e:  # noqa
        raise ValueError(str(e) or "kein Bild")
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    best = b""
    for _ in range(4):
        w = im.copy()
        w.thumbnail((seite, seite), Image.LANCZOS)
        for q in (82, 76, 70, 64, 58, 52):
            out = io.BytesIO()
            w.save(out, "JPEG", quality=q, optimize=True)
            best = out.getvalue()
            if len(best) <= ziel:
                return best
        seite = int(seite * 0.85)
    return best


def _gesamt_bytes():
    return int(db.one("SELECT COALESCE(SUM(LENGTH(img)),0) n FROM guide_images")["n"])


def bilder_von(gid):
    return [{"id": r["id"], "v": r["v"]} for r in db.query("SELECT id,v FROM guide_images WHERE gid=? ORDER BY pos,id", (gid,))]


def bild_anfuegen(gid, raw):
    """Ein Bild ans Ende der Liste der Buchtour. Gibt die Bildkennung zurück. ValueError mit verständlichem Grund (voll, kein Bild)."""
    if db.one("SELECT COUNT(*) n FROM guide_images WHERE gid=?", (gid,))["n"] >= BILD_MAX:
        raise ValueError(f"Mehr als {BILD_MAX} Bilder je Buchtour sind nicht möglich")
    data = bild_jpeg(raw)
    if _gesamt_bytes() + len(data) > BILD_GESAMT_MAX:
        raise ValueError(f"Der Speicher für Wanderführer-Bilder ist voll (höchstens {BILD_GESAMT_MAX // 1048576} MB)")
    pos = db.one("SELECT COALESCE(MAX(pos),-1)+1 p FROM guide_images WHERE gid=?", (gid,))["p"]
    return db.execute("INSERT INTO guide_images(gid,pos,img,v,ts) VALUES(?,?,?,?,?)", (gid, pos, data, hashlib.sha1(data).hexdigest()[:12], int(time.time())))


def fuelle(gid, text=None, bilder=()):
    """Import: nur Leeres füllen. Text, wenn die Buchtour keinen hat und du ihn nie bearbeitet hast (er wird auch als Stand „aus Import“ gemerkt);
    Bilder, wenn die Buchtour noch gar keins hat. Gibt (Text übernommen?, Zahl übernommener Bilder, Zahl nicht lesbarer Bilder) zurück."""
    r = db.one("SELECT beschr, beschr_edit FROM guide_tours WHERE id=?", (gid,))
    if not r:
        return False, 0, 0
    t_ok = False
    text = text_sauber(text) if text else ""
    if text and not r["beschr_edit"] and not (r["beschr"] or "").strip():
        db.execute("UPDATE guide_tours SET beschr=?, beschr_orig=?, beschr_edit=0 WHERE id=?", (text, text, gid))
        t_ok = True
    n_ok = n_bad = 0
    if bilder and not db.one("SELECT 1 FROM guide_images WHERE gid=? LIMIT 1", (gid,)):
        for raw in list(bilder)[:BILD_MAX]:
            try:
                bild_anfuegen(gid, raw)
                n_ok += 1
            except ValueError:
                n_bad += 1
    return t_ok, n_ok, n_bad


def buchtext_fuellen(book, text):
    text = text_sauber(text)
    if not text:
        return False
    r = db.one("SELECT text, edit FROM guide_bookinfo WHERE book=?", (book,))
    if r and (r["edit"] or (r["text"] or "").strip()):
        return False
    db.execute("INSERT OR REPLACE INTO guide_bookinfo(book,text,orig,edit) VALUES(?,?,?,0)", (book, text, text))
    return True


def aufraeumen():
    """Verwaiste Bilder (Buchtour gelöscht) und Buchtexte (Buch ohne Buchtour) entfernen."""
    db.execute("DELETE FROM guide_images WHERE gid NOT IN (SELECT id FROM guide_tours)")
    db.execute("DELETE FROM guide_bookinfo WHERE book NOT IN (SELECT DISTINCT COALESCE(book,'') FROM guide_tours)")


# ---------- ZIP: Material je Tourordner ----------
_BILD_RX = re.compile(r"\.(jpe?g|png)$", re.I)


def _zn(n):
    return n.replace("\\", "/")


def _skip(n):
    return any(p.startswith(".") or p == "__MACOSX" for p in _zn(n).split("/") if p)


def _natur(s):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s.casefold())]


def zip_material(z, infos, gpx_name):
    """Beschreibung und Bilder im Ordner der GPX-Datei `gpx_name` (nur in einem Unterordner und nur, wenn dort genau eine GPX-Datei liegt – sonst gehört nichts eindeutig dazu).
    -> (Text oder None, [Rohbytes der Bilder, Titelbild zuerst, höchstens BILD_MAX]). Fehler einer einzelnen Datei verschlucken nur diese Datei."""
    d = _zn(gpx_name).rsplit("/", 1)[0] if "/" in _zn(gpx_name) else ""
    if not d:
        return None, []                                  # lose Dateien im Hauptordner gehören dem Buch (Titelbild, Übersicht), keiner einzelnen Buchtour
    mine = [i for i in infos if not i.is_dir() and not _skip(i.filename) and (_zn(i.filename).rsplit("/", 1)[0] if "/" in _zn(i.filename) else "") == d]
    if sum(1 for i in mine if i.filename.lower().endswith(".gpx")) != 1:
        return None, []
    txts = [i for i in mine if i.filename.lower().endswith((".txt", ".md"))]
    txts.sort(key=lambda i: (0 if re.match(r"(?i)^beschreibung", _zn(i.filename).split("/")[-1]) else 1, _natur(_zn(i.filename))))
    text = None
    for i in txts[:1]:
        try:
            if i.file_size <= ZIP_TEXT_MAX:
                text = text_sauber(text_lesen(z.read(i))) or None
        except Exception:  # noqa
            text = None
    bild = [i for i in mine if _BILD_RX.search(i.filename)]
    bild.sort(key=lambda i: (0 if re.search(r"(titel|cover)", _zn(i.filename).split("/")[-1], re.I) else 1, _natur(_zn(i.filename).split("/")[-1])))
    roh = []
    for i in bild[:BILD_MAX]:
        try:
            if i.file_size <= BILD_ROH_MAX:
                roh.append(z.read(i))
        except Exception:  # noqa
            continue
    return text, roh


def zip_buchtext(z, infos):
    """00-Übersicht.txt (o. ä.) als Buchbeschreibung: eine Textdatei, in deren Ordner keine GPX-Datei liegt; Namen mit 00, „Übersicht“ oder „Überblick“ zuerst."""
    gpx_dirs = {(_zn(i.filename).rsplit("/", 1)[0] if "/" in _zn(i.filename) else "") for i in infos if not i.is_dir() and i.filename.lower().endswith(".gpx")}
    c = []
    for i in infos:
        n = _zn(i.filename)
        d = n.rsplit("/", 1)[0] if "/" in n else ""
        if i.is_dir() or _skip(n) or not n.lower().endswith((".txt", ".md")) or d in gpx_dirs:
            continue
        base = n.split("/")[-1]
        if re.match(r"(?i)^(00|übersicht|uebersicht|überblick|ueberblick)", base):
            c.append(i)
    c.sort(key=lambda i: (_zn(i.filename).count("/"), _natur(_zn(i.filename))))
    for i in c[:1]:
        try:
            if i.file_size <= ZIP_TEXT_MAX:
                return text_sauber(text_lesen(z.read(i))) or None
        except Exception:  # noqa
            return None
    return None


# ---------- Schnittstelle ----------
def _tour_or_404(gid):
    r = db.one("SELECT id,book,title,beschr,beschr_orig,beschr_edit,tour_id FROM guide_tours WHERE id=?", (gid,))
    if not r:
        raise HTTPException(404, "Buchtour nicht gefunden")
    return r


def _info(r):
    from . import wf_meine
    text = r["beschr"] or ""
    return {"id": r["id"], "title": r["title"], "book": r["book"] or "", "text": text, "geaendert": bool(r["beschr_edit"]), "importiert": r["beschr_orig"] is not None and r["beschr_orig"] != text,
            "abschnitte": abschnitte(text, r["title"]), "bilder": bilder_von(r["id"]), "max": BILD_MAX, "textMax": TEXT_MAX,
            "tour": r["tour_id"],                                      # 3.102.0: verknüpfte eigene Tour (eigener Wanderführer) – dann gibt es den Foto-Dialog
            "sollIst": wf_meine.soll_ist(r["id"])}                     # 3.103.0: Länge, Aufstieg, Dauer laut Buch neben den echten Werten der gelaufenen Tour (nur Anzeige)


@router.get("/api/guides/tour/{gid}/info")
def api_tour_info(gid: int):
    return _info(_tour_or_404(gid))


@router.post("/api/guides/tour/{gid}/beschreibung")
def api_tour_beschreibung(gid: int, body: dict):
    """Beschreibung speichern (Kennzeichen „von dir geändert“; ein Text, der dem Import entspricht, gilt wieder als unverändert)."""
    r = _tour_or_404(gid)
    t = body.get("text")
    if not isinstance(t, str):
        raise HTTPException(400, "Text fehlt")
    if len(t) > TEXT_MAX * 2:
        raise HTTPException(413, f"Die Beschreibung ist zu lang (höchstens {TEXT_MAX} Zeichen)")
    t = text_sauber(t)
    edit = 0 if (r["beschr_orig"] is not None and t == r["beschr_orig"]) else 1
    db.execute("UPDATE guide_tours SET beschr=?, beschr_edit=? WHERE id=?", (t, edit, gid))
    return _info(_tour_or_404(gid))


@router.post("/api/guides/tour/{gid}/beschreibung/wiederherstellen")
def api_tour_beschreibung_zurueck(gid: int):
    """Auf ausdrücklichen Wunsch: die Beschreibung aus dem Import zurückholen (die eigene Fassung geht verloren)."""
    r = _tour_or_404(gid)
    if r["beschr_orig"] is None:
        raise HTTPException(400, "Es gibt keine Beschreibung aus dem Import")
    db.execute("UPDATE guide_tours SET beschr=?, beschr_edit=0 WHERE id=?", (r["beschr_orig"], gid))
    return _info(_tour_or_404(gid))


@router.post("/api/guides/tour/{gid}/bilder")
async def api_tour_bild_neu(gid: int, file: UploadFile = File(...)):
    _tour_or_404(gid)
    raw = await file.read(BILD_ROH_MAX + 1)
    if len(raw) > BILD_ROH_MAX:
        raise HTTPException(413, f"Das Bild ist zu groß (höchstens {BILD_ROH_MAX // 1048576} MB)")
    try:
        bild_anfuegen(gid, raw)
    except ValueError as e:
        m = str(e)
        raise HTTPException(409 if "Bilder" in m or "Speicher" in m else 400, m if ("Bilder" in m or "Speicher" in m) else "Das ist keine Bilddatei, die ich lesen kann (JPEG, PNG oder WebP)")
    return _info(_tour_or_404(gid))


@router.post("/api/guides/tour/{gid}/bilder/reihenfolge")
def api_tour_bild_reihenfolge(gid: int, body: dict):
    _tour_or_404(gid)
    ids = body.get("ids")
    have = [x["id"] for x in bilder_von(gid)]
    if not isinstance(ids, list) or sorted(ids, key=str) != sorted(have, key=str) or len(set(ids)) != len(ids):
        raise HTTPException(400, "Die Reihenfolge passt nicht zu den Bildern")
    with db.cur() as c:
        for p, i in enumerate(ids):
            c.execute("UPDATE guide_images SET pos=? WHERE id=? AND gid=?", (p, i, gid))
    return _info(_tour_or_404(gid))


@router.get("/api/guides/bild/{bid}")
def api_bild_get(request: Request, bid: int, v: str = ""):
    r = db.one("SELECT img, v FROM guide_images WHERE id=?", (bid,))
    if not r:
        raise HTTPException(404, "Kein Bild")
    etag = f'"{r["v"]}"'
    h = {"Cache-Control": "private, max-age=31536000, immutable" if v and v == r["v"] else "private, no-cache", "ETag": etag, "X-Content-Type-Options": "nosniff"}
    if etag in (request.headers.get("if-none-match") or ""):
        return Response(status_code=304, headers=h)
    return Response(bytes(r["img"]), media_type="image/jpeg", headers=h)


@router.delete("/api/guides/bild/{bid}")
def api_bild_del(bid: int):
    r = db.one("SELECT gid FROM guide_images WHERE id=?", (bid,))
    if not r:
        raise HTTPException(404, "Kein Bild")
    with db.cur() as c:
        c.execute("DELETE FROM guide_images WHERE id=?", (bid,))
        for p, x in enumerate([x["id"] for x in bilder_von(r["gid"])]):
            c.execute("UPDATE guide_images SET pos=? WHERE id=?", (p, x))
    return _info(_tour_or_404(r["gid"]))


@router.get("/api/guides/search")
def api_beschr_suche(q: str = ""):
    """Buchtouren, in deren Beschreibung oder Notiz `q` vorkommt (ohne Rücksicht auf Groß-/Kleinschreibung und Akzente; mindestens 2 Zeichen).
    3.103.0: „ids“ = Treffer in Beschreibung oder Notiz, „notiz“ = die Treffer in der Notiz (eigene Notiz der Buchtour oder Notiz der verknüpften Tour)."""
    from . import wf_meine
    n = normal(q).strip()[:80]
    if len(n) < 2:
        return {"ids": [], "beschr": [], "notiz": []}
    ids = [r["id"] for r in db.query("SELECT id,beschr FROM guide_tours WHERE beschr IS NOT NULL AND beschr<>''") if n in normal(r["beschr"])]
    nz = wf_meine.notiz_treffer(n)
    return {"ids": ids + sorted(nz - set(ids)), "beschr": ids, "notiz": sorted(nz)}


def _buch_info(book):
    r = db.one("SELECT text,orig,edit FROM guide_bookinfo WHERE book=?", (book,)) or {"text": "", "orig": None, "edit": 0}
    t = r["text"] or ""
    return {"book": book, "text": t, "geaendert": bool(r["edit"]), "importiert": r["orig"] is not None and r["orig"] != t, "abschnitte": abschnitte(t)}


def _buch_or_404(book):
    book = str(book or "")[:80]
    if not db.one("SELECT 1 FROM guide_tours WHERE COALESCE(book,'')=? LIMIT 1", (book,)):
        raise HTTPException(404, "Buch nicht gefunden")
    return book


@router.get("/api/guides/bookinfo")
def api_buch_info(book: str = ""):
    return _buch_info(_buch_or_404(book))


@router.post("/api/guides/bookinfo")
def api_buch_info_set(body: dict):
    book = _buch_or_404(body.get("book"))
    t = body.get("text")
    if not isinstance(t, str) or len(t) > TEXT_MAX * 2:
        raise HTTPException(400, "Text fehlt oder ist zu lang")
    t = text_sauber(t)
    r = db.one("SELECT orig FROM guide_bookinfo WHERE book=?", (book,))
    orig = r["orig"] if r else None
    db.execute("INSERT OR REPLACE INTO guide_bookinfo(book,text,orig,edit) VALUES(?,?,?,?)", (book, t, orig, 0 if (orig is not None and t == orig) else 1))
    return _buch_info(book)


@router.post("/api/guides/bookinfo/wiederherstellen")
def api_buch_info_zurueck(body: dict):
    book = _buch_or_404(body.get("book"))
    r = db.one("SELECT orig FROM guide_bookinfo WHERE book=?", (book,))
    if not r or r["orig"] is None:
        raise HTTPException(400, "Es gibt keine Beschreibung aus dem Import")
    db.execute("UPDATE guide_bookinfo SET text=orig, edit=0 WHERE book=?", (book,))
    return _buch_info(book)
