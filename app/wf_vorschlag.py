"""3.104.0 – Wanderführer: Vorschläge („Drei Touren für Samstag“). Reine Berechnung, keine Datenänderung.

Aus allen Buchtouren, die noch NICHT gewandert sind (keine eigene Tour verknüpft, Leitfaden 36), wählt die App bis zu drei aus. Jede passende Buchtour bekommt ein Gewicht;
gezogen wird gewichtet ohne Zurücklegen mit einem Zufallsgenerator, den die Anfrage über `seed` festlegt (gleicher Seed = gleiche Auswahl, „Anders würfeln“ = neuer Seed):

* Entfernung: Luftlinie vom Ausgangsort zum Startpunkt der Buchtour, Gewicht 1 / (1 + (km / 25)²); ohne Ausgangsort zählt sie nicht, ohne Startpunkt der Buchtour gilt ein kleines Gewicht.
* Strecke: Obergrenze `km` (leer oder 0 = beliebig); Buchtouren ohne bekannte Strecke fallen bei einer Obergrenze heraus. Das ist ein Filter.
* Sportart: Filter `sport` (leer = alle). Buchtouren sind Wanderungen; nur Buchtouren eines eigenen Wanderführers ohne vorhandene Tour tragen die Sportart ihrer Auswahl.
* Jahreszeit: aus dem Monat. Steht in der Beschreibung ein Hinweis wie „nur im Sommer“ oder „im Winter gesperrt“, zeigt der Vorschlag ihn nur an (Wortlaut aus dem Buch)
  und wertet die Buchtour ab, wenn er nicht zur Jahreszeit passt; sie wird nie ausgeschlossen.
* Eigene Bewertung (nur die eigenen Felder der Buchtour, denn mit Tour wäre sie gewandert): 4 und 5 Sterne werden bevorzugt, 1 und 2 zurückgestellt, ohne Bewertung neutral."""
import json
import random
import re
from datetime import datetime

from fastapi import APIRouter, HTTPException

from . import db, wf_beschreibung as wb
from .gpxtools import TZ

router = APIRouter()

MAX_ANZAHL = 3
ENTFERNUNG_HALB = 25.0                 # km: bei dieser Entfernung halbiert sich das Gewicht
OHNE_START = 0.05                      # Gewicht einer Buchtour ohne Startpunkt, wenn es einen Ausgangsort gibt
STERNE_GEWICHT = {0: 1.0, 1: 0.4, 2: 0.7, 3: 1.0, 4: 1.7, 5: 2.4}
SAISON_ABWERTUNG = 0.3
KM_MAX = 1000.0

_JAHRESZEIT = {"winter": {12, 1, 2, 3}, "fruehling": {3, 4, 5}, "sommer": {6, 7, 8, 9}, "herbst": {9, 10, 11}}
_NAME = {"winter": "winter", "sommer": "sommer", "fruhling": "fruehling", "fruhjahr": "fruehling", "herbst": "herbst"}
_MONATE = {"januar": 1, "februar": 2, "marz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12}
_ZEIT = r"(winter|sommer|fr[uü]hling|fr[uü]hjahr|herbst)"
_MON = r"(januar|februar|m[aä]rz|april|mai|juni|juli|august|september|oktober|november|dezember)"
_RX_NUR = re.compile(r"\bnur\s+(?:im|in\s+der|zur|während\s+des|waehrend\s+des)\s+" + _ZEIT + r"(?:halbjahr)?\b", re.I)
_RX_GESPERRT = re.compile(r"\b(?:im|bei|ab)\s+" + _ZEIT + r"\s+(?:ist\s+\w+\s+)?(?:gesperrt|geschlossen|nicht\s+(?:begehbar|passierbar|zu\s+empfehlen|ratsam)|lawinengef[äa]hrdet)", re.I)
_RX_MONATE = re.compile(r"\bnur\s+(?:von\s+|zwischen\s+)?" + _MON + r"\s+(?:bis|und|–|-)\s+" + _MON + r"\b", re.I)


def jahreszeit(monat):
    """Jahreszeit eines Monats (1–12): winter (Dez–Feb), fruehling (Mär–Mai), sommer (Jun–Aug), herbst (Sep–Nov)."""
    return "winter" if monat in (12, 1, 2) else "fruehling" if monat in (3, 4, 5) else "sommer" if monat in (6, 7, 8) else "herbst"


def saison_hinweis(text, monat):
    """Hinweis aus der Beschreibung auf eine Jahreszeit („nur im Sommer“, „im Winter gesperrt“, „nur von Mai bis Oktober“): {"text": Wortlaut, "passt": Bool} oder None.
    „passt“ = der Monat liegt in der genannten Zeit (bei „gesperrt“: nicht in ihr). Nur eine Anzeige und eine Abwertung, nie ein Ausschluss."""
    t = str(text or "")
    m = _RX_NUR.search(t)
    if m:
        z = _NAME.get(wb.normal(m.group(1)))
        if z:
            return {"text": " ".join(m.group(0).split()), "passt": monat in _JAHRESZEIT[z]}
    m = _RX_GESPERRT.search(t)
    if m:
        z = _NAME.get(wb.normal(m.group(1)))
        if z:
            return {"text": " ".join(m.group(0).split()), "passt": monat not in _JAHRESZEIT[z]}
    m = _RX_MONATE.search(t)
    if m:
        a, b = _MONATE.get(wb.normal(m.group(1))), _MONATE.get(wb.normal(m.group(2)))
        if a and b:
            rng = set(range(a, b + 1)) if a <= b else set(range(a, 13)) | set(range(1, b + 1))
            return {"text": " ".join(m.group(0).split()), "passt": monat in rng}
    return None


def hav(la1, lo1, la2, lo2):
    """Luftlinie in km."""
    import math
    r = math.pi / 180
    h = math.sin((la2 - la1) * r / 2) ** 2 + math.cos(la1 * r) * math.cos(la2 * r) * math.sin((lo2 - lo1) * r / 2) ** 2
    return 12742.0 * math.asin(min(1.0, math.sqrt(h)))


def gewicht(c, monat_passt=None):
    """Gewicht einer Kandidatin (dict mit d = Entfernung in km oder None, ort = Bool, ms = Sterne, hinweis)."""
    g = STERNE_GEWICHT.get(int(c.get("ms") or 0), 1.0)
    if c.get("ort"):
        g *= 1.0 / (1.0 + (c["d"] / ENTFERNUNG_HALB) ** 2) if c.get("d") is not None else OHNE_START
    h = c.get("hinweis")
    if h and not h["passt"]:
        g *= SAISON_ABWERTUNG
    return g


def waehle(cands, n=MAX_ANZAHL, seed=0, ausser=()):
    """Bis zu n Kandidaten gewichtet ohne Zurücklegen ziehen (deterministisch bei gleichem seed). Bereits gezeigte (`ausser`) kommen nur dran, wenn sonst weniger als n
    übrig sind. Ergebnis nach Entfernung sortiert (ohne Entfernung nach Titel)."""
    rng = random.Random(seed)
    ausser = set(ausser)
    pool = sorted(cands, key=lambda c: c["id"])
    erste = [c for c in pool if c["id"] not in ausser]
    zweite = [c for c in pool if c["id"] in ausser]
    out = []
    for gruppe in (erste, zweite):
        gruppe = list(gruppe)
        while gruppe and len(out) < n:
            ws = [max(gewicht(c), 1e-9) for c in gruppe]
            x = rng.random() * sum(ws)
            acc = 0.0
            for i, w in enumerate(ws):
                acc += w
                if x <= acc:
                    break
            out.append(gruppe.pop(i))
    return sorted(out, key=lambda c: (c["d"] is None, c["d"] if c["d"] is not None else 0, (c["title"] or "").casefold(), c["id"]))


def kandidaten(lat=None, lng=None, km=None, sport="", monat=1):
    """Alle Buchtouren, die noch nicht gewandert sind und zu den Filtern (Strecke, Sportart) passen, mit Entfernung, Sternen und Jahreszeit-Hinweis.
    Dazu die Sportarten, die es unter den noch offenen Buchtouren gibt (für die Auswahl)."""
    from . import more, wanderfuehrer, wf_meine
    ver = wf_meine.verknuepfungen()
    m = more._guide_match()
    ordner = wanderfuehrer.book_folders()
    ort = lat is not None and lng is not None
    auswahl = {}
    for r in db.query("SELECT book,sports FROM guide_auswahl"):
        try:
            sp = json.loads(r["sports"] or "[]")
        except ValueError:
            sp = []
        auswahl[r["book"] or ""] = str(sp[0]) if sp else "hike"
    sportarten, out = {}, []
    for g in db.query("SELECT id,COALESCE(book,'') book,title,km,up,my_stars,beschr,"
                      "(SELECT COUNT(*) FROM guide_images i WHERE i.gid=guide_tours.id) nb FROM guide_tours ORDER BY id"):
        if g["id"] in ver:
            continue                                           # schon gewandert
        sp = auswahl.get(g["book"], "hike")
        sportarten[sp] = sportarten.get(sp, 0) + 1
        if sport and sp != sport:
            continue
        if km and (g["km"] is None or g["km"] > km + 1e-9):
            continue
        s = (m.get(g["id"]) or (None, None))[1]
        d = None
        if ort and s and len(s) >= 2:
            d = hav(lat, lng, float(s[0]), float(s[1]))
        h = saison_hinweis(g["beschr"], monat) if g["beschr"] else None
        out.append({"id": g["id"], "book": g["book"], "ordner": ordner.get(g["book"]) or "", "title": g["title"] or "", "km": round(g["km"], 1) if g["km"] is not None else None,
                    "up": round(g["up"]) if g["up"] is not None else None, "d": round(d, 1) if d is not None else None, "ms": int(g["my_stars"] or 0), "sport": sp,
                    "hinweis": h, "beschr": 1 if (g["beschr"] or g["nb"]) else 0, "ort": ort})
    return out, sportarten


def _zahl(v, lo, hi, name):
    if v in (None, ""):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{name}: ungültiger Wert")
    if not lo <= x <= hi or x != x:
        raise HTTPException(400, f"{name}: ungültiger Wert")
    return x


@router.get("/api/guides/vorschlaege")
def api_vorschlaege(lat: str = "", lng: str = "", km: str = "", sport: str = "", monat: str = "", seed: str = "", ausser: str = ""):
    """Bis zu drei Buchtouren zum Wandern. `lat`/`lng` = Ausgangsort (beide oder keins), `km` = längste Strecke (leer = beliebig), `sport` = Sportart (leer = alle),
    `monat` = 1–12 (leer = heute), `seed` = ganze Zahl (leer = 0), `ausser` = schon gezeigte Buchtouren (Kennungen, mit Komma). Ändert nichts."""
    la, lo = _zahl(lat, -90, 90, "Breite"), _zahl(lng, -180, 180, "Länge")
    if (la is None) != (lo is None):
        raise HTTPException(400, "Ausgangsort: Breite und Länge nennen")
    k = _zahl(km, 0, KM_MAX, "Strecke") or None
    mo = int(_zahl(monat, 1, 12, "Monat") or datetime.now(TZ).month)
    try:
        sd = int(seed) if str(seed).strip() else 0
    except ValueError:
        raise HTTPException(400, "Seed: ungültiger Wert")
    ids = []
    for x in str(ausser or "").split(",")[:50]:
        x = x.strip()
        if x:
            if not x.isdigit():
                raise HTTPException(400, "Ungültige Buchtour")
            ids.append(int(x))
    sp = re.sub(r"[^A-Za-z0-9_]", "", sport or "")[:40]
    cands, sportarten = kandidaten(la, lo, k, sp, mo)
    gew = waehle(cands, MAX_ANZAHL, sd, ids)
    return {"touren": [{kk: v for kk, v in c.items() if kk != "ort"} for c in gew], "passend": len(cands), "monat": mo, "jahreszeit": jahreszeit(mo),
            "sportarten": [{"k": a, "n": b} for a, b in sorted(sportarten.items())]}
