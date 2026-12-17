"""3.119.0 – Wanderführer nach Region ordnen („Nach Region ordnen …“), gleiche Regeln wie im Tagebuch (js/calc-fuehrer-region.js, Tagebuch 2.63.0).

Aus den Büchern wird je Buch eine Region bestimmt und daraus ein Vorschlag „Ordner → Bücher“ gebaut. Region eines Buchs, in dieser Reihenfolge (die erste Quelle, die etwas findet):
  1. Auswahl (Eigener Wanderführer): der Regionsname der Auswahl, soweit nicht „alle Regionen“ (ein bekannter Name wird auf seinen Ordner abgebildet, z. B. Teneriffa → Kanarische Inseln).
  2. Name des Buchs: Wörter aus der Tabelle REGIONEN („Gran Canaria“, „Allgäu“, „Dolomiten“ …), ohne Umlaute und Schreibweise verglichen, am Wortanfang; das längste Wort gewinnt.
  3. Lage der Buchtouren: Median der Startpunkte; liegt er in einem Rechteck der Tabelle, gilt die Region mit dem kleinsten Rechteck.
Regionsgröße: eine Inselgruppe, ein Gebirge oder eine Landschaft (nicht ein Land, nicht ein Ort). Ein neuer Ordner entsteht ab MIN_BUECHER (2) Büchern; kleinere Regionen sammelt der
Ordner „Weitere“ (wieder erst ab 2 Büchern, sonst bleiben die Bücher ohne Ordner). Bücher ohne erkennbare Region bleiben ohne Ordner.

Sicherheit: Bücher, die schon in einem Ordner liegen, werden nie angefasst; nichts wird gelöscht; ein vorhandener Ordner mit passendem Namen („Kanarische Insel“, auch englisch, französisch
oder spanisch benannt) wird weiterbenutzt statt einen zweiten anzulegen. Der Vorschlag ist reine Berechnung (kein Netz); „Ordnen“ rechnet auf dem aktuellen Stand noch einmal (nie ein Plan vom Client).
Sprache: Die Regionsnamen gibt es auf Deutsch, Englisch, Französisch und Spanisch; ein neuer Ordner bekommt den Namen in der Sprache der Oberfläche (`lang`), Ordnernamen sind danach
eigene Daten und werden nie übersetzt. Zurücknehmen entfernt nur Zuordnungen, die die Ordnung selbst gesetzt hat und die noch gelten, und nur die dabei angelegten, nun leeren Ordner.
Die Merkliste dazu steht in der Tabelle `guide_region_auto` (eine Zeile, Teil der Datenbank)."""
import json
import re
import time
import unicodedata

from fastapi import APIRouter

from . import db, wanderfuehrer as wf

router = APIRouter()

MIN_BUECHER = 2
WEITERE = {"de": "Weitere", "en": "More", "fr": "Autres", "es": "Otras"}
SPRACHEN = ("de", "en", "fr", "es")

# [Namen (de, en, fr, es), Wörter im Buchnamen (ohne Umlaute, klein; auch englisch, französisch, spanisch), Rechteck [Süd, Nord, West, Ost] (grob), Stämme vorhandener Ordnernamen]
REGIONEN = [
    (("Kanarische Inseln", "Canary Islands", "Îles Canaries", "Islas Canarias"), ["kanaren", "kanarisch", "teneriffa", "tenerife", "gran canaria", "la palma", "la gomera", "gomera", "el hierro", "fuerteventura", "lanzarote", "canary islands", "iles canaries", "islas canarias", "canarias"], (27.55, 29.45, -18.25, -13.3), ["kanar", "canar"]),
    (("Balearen", "Balearic Islands", "Îles Baléares", "Islas Baleares"), ["balearen", "mallorca", "majorca", "menorca", "ibiza", "formentera", "balearic", "baleares", "baleares"], (38.6, 40.15, 1.1, 4.4), ["balear", "mallorca", "majorca"]),
    (("Madeira", "Madeira", "Madère", "Madeira"), ["madeira", "madere", "porto santo"], (32.55, 33.15, -17.35, -16.25), ["madeira", "madere"]),
    (("Azoren", "Azores", "Açores", "Azores"), ["azoren", "azores", "acores", "sao miguel", "terceira", "pico"], (36.85, 39.8, -31.4, -24.9), ["azoren", "azores", "acores"]),
    (("Korsika", "Corsica", "Corse", "Córcega"), ["korsika", "corsica", "corse", "corcega", "gr 20"], (41.3, 43.1, 8.5, 9.6), ["korsika", "corsic", "corse", "corcega"]),
    (("Sardinien", "Sardinia", "Sardaigne", "Cerdeña"), ["sardinien", "sardegna", "sardinia", "sardaigne", "cerdena"], (38.8, 41.3, 8.1, 9.9), ["sardin", "sardaigne", "cerden"]),
    (("Sizilien", "Sicily", "Sicile", "Sicilia"), ["sizilien", "sicilia", "sicily", "sicile", "aeolische", "liparische", "aetna", "etna", "stromboli"], (36.6, 38.95, 12.3, 15.7), ["sizil", "sicil"]),
    (("Malta", "Malta", "Malte", "Malta"), ["malta", "malte", "gozo"], (35.75, 36.1, 14.1, 14.6), ["malta", "malte"]),
    (("Kreta", "Crete", "Crète", "Creta"), ["kreta", "crete", "creta"], (34.75, 35.75, 23.4, 26.4), ["kreta", "crete", "creta"]),
    (("Zypern", "Cyprus", "Chypre", "Chipre"), ["zypern", "cyprus", "chypre", "chipre"], (34.5, 35.75, 32.2, 34.7), ["zypern", "cyprus", "chypre", "chipre"]),
    (("La Réunion", "La Réunion", "La Réunion", "La Reunión"), ["reunion", "mauritius"], (-21.5, -19.9, 55.2, 57.85), ["reunion"]),
    (("Island", "Iceland", "Islande", "Islandia"), ["island", "iceland", "islande", "islandia"], (63.2, 66.7, -24.7, -13.3), ["island", "iceland", "islande"]),
    (("Allgäu", "Allgäu", "Allgäu", "Allgäu"), ["allgaeu", "allgaeuer", "oberstdorf", "kleinwalsertal", "oberallgaeu", "allgau"], (47.25, 47.85, 9.9, 10.8), ["allg"]),
    (("Bayerische Alpen", "Bavarian Alps", "Alpes bavaroises", "Alpes bávaros"), ["bayerische alpen", "bayerischen alpen", "bavarian alps", "alpes bavaroises", "alpes bavaros", "chiemgau", "berchtesgaden", "karwendel", "wetterstein", "zugspitze", "tegernsee", "ammergau", "oberbayern", "mangfall"], (47.4, 47.85, 10.8, 13.1), ["bayer", "bavar", "bavaro", "oberbay"]),
    (("Tirol", "Tyrol", "Tyrol", "Tirol"), ["tirol", "tyrol", "zillertal", "stubai", "oetztal", "kitzbuehel", "innsbruck", "osttirol", "achensee", "wilder kaiser", "tuxer"], (46.95, 47.6, 10.1, 12.4), ["tirol", "tyrol"]),
    (("Vorarlberg", "Vorarlberg", "Vorarlberg", "Vorarlberg"), ["vorarlberg", "bregenzerwald", "montafon", "arlberg", "bodensee", "lake constance"], (46.85, 47.65, 9.5, 10.2), ["vorarlberg", "bodensee"]),
    (("Salzburger Land und Salzkammergut", "Salzburg Region and Salzkammergut", "Pays de Salzbourg et Salzkammergut", "Tierra de Salzburgo y Salzkammergut"), ["salzburg", "salzbourg", "salzkammergut", "pongau", "pinzgau", "lungau", "hohe tauern", "gesaeuse", "dachstein"], (47.0, 48.05, 12.85, 14.3), ["salzburg", "salzbourg", "salzkammergut"]),
    (("Steiermark und Kärnten", "Styria and Carinthia", "Styrie et Carinthie", "Estiria y Carintia"), ["steiermark", "kaernten", "styria", "styrie", "estiria", "carinthia", "carinthie", "carintia", "nockberge", "schladming", "koralpe"], (46.35, 47.8, 13.5, 16.2), ["steiermark", "kaernten", "kärnten", "styri", "estiria", "carinth", "carint"]),
    (("Dolomiten und Südtirol", "Dolomites and South Tyrol", "Dolomites et Tyrol du Sud", "Dolomitas y Tirol del Sur"), ["dolomiten", "dolomites", "dolomitas", "suedtirol", "south tyrol", "tyrol du sud", "tirol del sur", "alto adige", "trentino", "seiser alm", "vinschgau", "meran", "brenta", "cortina", "gardasee", "lake garda"], (45.6, 46.95, 10.4, 12.6), ["dolomit", "suedtirol", "südtirol", "south tyrol", "tyrol du sud", "tirol del sur", "trentino"]),
    (("Schweiz", "Switzerland", "Suisse", "Suiza"), ["schweiz", "switzerland", "suisse", "suiza", "wallis", "berner oberland", "graubuenden", "engadin", "tessin", "zermatt", "jungfrau", "appenzell"], (45.8, 47.7, 5.95, 10.5), ["schweiz", "switzerland", "suisse", "suiza"]),
    (("Französische Alpen", "French Alps", "Alpes françaises", "Alpes franceses"), ["franzoesische alpen", "french alps", "alpes francaises", "alpes franceses", "savoyen", "savoie", "mont blanc", "dauphine", "vanoise", "ecrins", "tour du mont blanc"], (44.0, 46.5, 5.7, 7.3), ["alpen franz", "franz", "french alps", "alpes fran", "savoy", "savoie"]),
    (("Pyrenäen", "Pyrenees", "Pyrénées", "Pirineos"), ["pyrenaeen", "pyrenees", "pirineos"], (42.2, 43.35, -2.0, 3.2), ["pyren", "pirineo"]),
    (("Toskana", "Tuscany", "Toscane", "Toscana"), ["toskana", "toscana", "tuscany", "toscane", "chianti", "elba"], (42.3, 44.1, 10.0, 11.9), ["toskana", "toscana", "tuscan", "toscane"]),
    (("Ligurien und Cinque Terre", "Liguria and Cinque Terre", "Ligurie et Cinque Terre", "Liguria y Cinque Terre"), ["ligurien", "liguria", "ligurie", "cinque terre", "riviera"], (43.75, 44.5, 7.5, 10.2), ["ligur", "cinque"]),
    (("Schwarzwald", "Black Forest", "Forêt-Noire", "Selva Negra"), ["schwarzwald", "black forest", "foret noire", "selva negra"], (47.5, 49.0, 7.5, 8.8), ["schwarzwald", "black forest", "foret noire", "selva negra"]),
    (("Harz", "Harz", "Harz", "Harz"), ["harz"], (51.5, 51.95, 10.1, 11.1), ["harz"]),
    (("Sächsische Schweiz", "Saxon Switzerland", "Suisse saxonne", "Suiza Sajona"), ["saechsische schweiz", "saxon switzerland", "suisse saxonne", "suiza sajona", "elbsandstein", "erzgebirge"], (50.4, 51.2, 12.6, 14.5), ["saechs", "sächs", "saxon", "saxonne", "sajona", "erzgeb"]),
    (("Eifel", "Eifel", "Eifel", "Eifel"), ["eifel", "mosel", "moselle", "hunsrueck"], (49.7, 50.8, 6.0, 7.5), ["eifel", "mosel"]),
    (("Bayerischer Wald", "Bavarian Forest", "Forêt de Bavière", "Selva de Baviera"), ["bayerischer wald", "bayerischen wald", "bavarian forest", "foret de baviere", "selva de baviera", "oberpfaelzer wald"], (48.7, 49.5, 12.4, 13.9), ["bayerischer wald", "bavarian forest", "foret de baviere", "selva de baviera"]),
    (("Fränkische Schweiz und Rhön", "Franconian Switzerland and Rhön", "Suisse franconienne et Rhön", "Suiza de Franconia y Rhön"), ["fraenkische schweiz", "franconian switzerland", "suisse franconienne", "suiza de franconia", "rhoen", "frankenwald", "thueringer wald", "rennsteig", "steigerwald"], (49.6, 50.8, 9.7, 11.6), ["fränk", "fraenk", "franconi", "rhön", "rhoen"]),
    (("Andalusien", "Andalusia", "Andalousie", "Andalucía"), ["andalusien", "andalusia", "andalousie", "andalucia", "sierra nevada", "costa del sol", "alpujarras", "caminito del rey"], (36.0, 38.7, -7.5, -1.6), ["andalus", "andalous", "andaluc"]),
    (("Algarve", "Algarve", "Algarve", "Algarve"), ["algarve"], (36.9, 37.5, -9.0, -7.3), ["algarve"]),
    (("Slowenien", "Slovenia", "Slovénie", "Eslovenia"), ["slowenien", "slovenia", "slovenie", "eslovenia", "julische alpen", "triglav"], (45.4, 46.9, 13.4, 16.6), ["sloven", "eslovenia"]),
    (("Kroatien", "Croatia", "Croatie", "Croacia"), ["kroatien", "croatia", "croatie", "croacia", "dalmatien", "dalmatia", "dalmatie", "dalmacia", "istrien", "istria", "istrie", "velebit"], (42.3, 45.6, 13.4, 19.0), ["kroat", "croat", "croac", "dalmat"]),
    (("Norwegen", "Norway", "Norvège", "Noruega"), ["norwegen", "norway", "norvege", "noruega", "lofoten", "jotunheimen"], (58.0, 71.0, 4.5, 31.0), ["norweg", "norway", "norveg", "norueg"]),
    (("Schottland und Irland", "Scotland and Ireland", "Écosse et Irlande", "Escocia e Irlanda"), ["schottland", "scotland", "ecosse", "escocia", "irland", "ireland", "irlande", "irlanda", "west highland", "kerry"], (51.4, 58.7, -10.6, -2.0), ["schott", "scotland", "ecosse", "escocia", "irland", "ireland", "irlande"]),
]


def norm(s):
    """Klein, Umlaute aufgelöst (ä → ae), Akzente weg, alles außer Buchstaben und Ziffern wird ein Leerzeichen."""
    t = str(s if s is not None else "").lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    t = unicodedata.normalize("NFD", t)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _flaeche(r):
    return (r[1] - r[0]) * (r[3] - r[2])


def _median(a):
    s = sorted(a)
    n = len(s)
    return s[(n - 1) // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def sprache(lang):
    l = str(lang or "de").lower()[:2]
    return l if l in SPRACHEN else "de"


def name_in(region, lang="de"):
    """Anzeigename einer Region (Eintrag der Tabelle) in der Sprache."""
    return region[0][SPRACHEN.index(sprache(lang))]


def region_nach_name(name):
    """Eintrag der Tabelle zu einem Regionsnamen (in irgendeiner der vier Sprachen, ohne Groß-/Kleinschreibung), sonst None."""
    k = wf._key(name)
    for r in REGIONEN:
        if any(wf._key(n) == k for n in r[0]):
            return r
    return None


def aus_name(text):
    """Region aus einem Namen (Buchname oder Regionsname der Auswahl): (Eintrag, Wort) mit dem längsten passenden Wort, oder None."""
    t = norm(text)
    if not t:
        return None
    tt = f" {t} "
    best = None
    for r in REGIONEN:
        for w in r[1]:
            k = " " + w
            i = tt.find(k)
            if i < 0:
                continue
            nach = tt[i + len(k): i + len(k) + 1]          # am Wortanfang; kurze Wörter (unter 5 Buchstaben) nur als ganzes Wort, längere auch mit Endung („allgaeuer“)
            if len(w) < 5 and nach != " ":
                continue
            if best is None or len(w) > len(best[1]):
                best = (r, w)
    return best


def aus_lage(starts):
    """Region aus der Lage der Buchtouren (Median der Startpunkte [(Breite, Länge) …]): Eintrag mit dem kleinsten passenden Rechteck, sonst None."""
    pts = [(la, lo) for la, lo in starts if isinstance(la, (int, float)) and isinstance(lo, (int, float)) and abs(la) <= 90 and abs(lo) <= 180]
    if not pts:
        return None
    a, o = _median([p[0] for p in pts]), _median([p[1] for p in pts])
    best = None
    for r in REGIONEN:
        b = r[2]
        if b[0] <= a <= b[1] and b[2] <= o <= b[3] and (best is None or _flaeche(b) < _flaeche(best[2])):
            best = r
    return best


def region_von(buch):
    """Region eines Buchs: (Name der Region in der Tabellensprache de oder Freitext, Quelle 'auswahl' | 'name' | 'lage') oder None. Das Buch ist ein Dict mit
    name, auswahl (Regionsname oder ""), starts [(Breite, Länge)]. Rückgabe: (Eintrag oder None, Freitextname, Quelle)."""
    au = _clean_name(buch.get("auswahl"))
    if au and not re.match(r"^(alle|all|toutes|todas|todos)\b", au, re.I):
        r = aus_name(au)
        return (r[0], None, "auswahl") if r else (None, au[:wf.MAX_FOLDER], "auswahl")
    n = aus_name(buch.get("name"))
    if n:
        return (n[0], None, "name")
    la = aus_lage(buch.get("starts") or [])
    return (la, None, "lage") if la else None


def _clean_name(s):
    return wf._clean(s)


def ordner_passt(ordner, region, lang="de"):
    """Passt der vorhandene Ordner `ordner` zur Region (Eintrag)? Gleicher Name in einer der vier Sprachen, oder der Ordnername enthält einen Stamm der Region."""
    k = wf._key(ordner)
    if any(wf._key(n) == k for n in region[0]):
        return True
    o = norm(ordner)
    return any(norm(s) in o for s in region[3])


def plane(buecher, ordnerliste, lang="de", mn=MIN_BUECHER):
    """Vorschlag. buecher: [{key, name, ordner (Name oder None), auswahl, starts}]; ordnerliste: vorhandene Ordnernamen (auch leere).
    -> {gruppen: [{ordner, neu, weitere, buecher: [{key, name, region}]}], ordnerNeu: [Namen], zahl, geordnet, unbekannt: [{key, name}], einzeln: [{key, name}]}"""
    lang = sprache(lang)
    mn = max(1, mn)
    vorhanden = list(ordnerliste or [])
    out = {"gruppen": [], "ordnerNeu": [], "zahl": 0, "geordnet": 0, "unbekannt": [], "einzeln": []}
    nach = {}                                                              # Regionsschlüssel -> {name, region, buecher}
    for b in buecher:
        if b.get("ordner") and wf._clean(b["ordner"]):
            out["geordnet"] += 1                                           # schon in einem Ordner: nie umsortieren
            continue
        r = region_von(b)
        if not r:
            out["unbekannt"].append({"key": b["key"], "name": b["name"]})
            continue
        eintrag, frei, _q = r
        name = name_in(eintrag, lang) if eintrag else frei
        k = ("r", eintrag[0][0]) if eintrag else ("f", wf._key(frei))
        g = nach.setdefault(k, {"name": name, "region": eintrag, "buecher": []})
        g["buecher"].append({"key": b["key"], "name": b["name"], "region": name})
    klein, reihe = [], []
    for g in nach.values():
        da = next((o for o in vorhanden if (ordner_passt(o, g["region"], lang) if g["region"] else wf._key(o) == wf._key(g["name"]))), None)
        if da:
            reihe.append({"ordner": da, "neu": False, "weitere": False, "buecher": g["buecher"]})
        elif len(g["buecher"]) >= mn:
            reihe.append({"ordner": g["name"], "neu": True, "weitere": False, "buecher": g["buecher"]})
        else:
            klein.extend(g["buecher"])
    if klein:
        da = next((o for o in vorhanden if wf._key(o) in {wf._key(w) for w in WEITERE.values()}), None)
        if da:
            reihe.append({"ordner": da, "neu": False, "weitere": True, "buecher": klein})
        elif len(klein) >= mn:
            reihe.append({"ordner": WEITERE[lang], "neu": True, "weitere": True, "buecher": klein})
        else:
            out["einzeln"].extend({"key": x["key"], "name": x["name"]} for x in klein)
    reihe.sort(key=lambda g: (g["weitere"], wf._natur(g["ordner"])))
    for g in reihe:
        out["gruppen"].append(g)
        out["zahl"] += len(g["buecher"])
        if g["neu"]:
            out["ordnerNeu"].append(g["ordner"])
    return out


def zurueck(satz, buecher):
    """Zurücknehmen: aus dem Satz {ids: {Buch: Ordnername}, ordnerNeu: [Namen]} und dem aktuellen Stand [{key, ordner}]:
    -> (entfernen: [Buch …] (liegen noch im Ordner, den die Ordnung gesetzt hat), ordnerWeg: [Namen] (von der Ordnung angelegt und danach leer))."""
    s = satz if isinstance(satz, dict) else {}
    ids = s.get("ids") if isinstance(s.get("ids"), dict) else {}
    entfernen = [b["key"] for b in buecher if b["key"] in ids and b.get("ordner") and wf._key(b["ordner"]) == wf._key(str(ids[b["key"]]))]
    rest = [b for b in buecher if b["key"] not in entfernen]
    neu = s.get("ordnerNeu") if isinstance(s.get("ordnerNeu"), list) else []
    weg = [n for n in neu if isinstance(n, str) and not any(b.get("ordner") and wf._key(b["ordner"]) == wf._key(n) for b in rest)]
    return entfernen, weg


# ---------- Daten lesen und schreiben ----------
_START = re.compile(r"^\s*\[\s*\[\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)")


def _buecher():
    """Alle Bücher mit Ordner, Auswahl-Region und Startpunkten der Buchtouren (nur der erste Punkt der Strecke wird gelesen)."""
    fo = wf.book_folders()
    ausw = {r["book"]: (r["region_name"] or "") for r in db.query("SELECT book, region, region_name FROM guide_auswahl WHERE COALESCE(region,'')<>''")}
    books, starts = [], {}
    for r in db.query("SELECT COALESCE(book,'') b, pts FROM guide_tours ORDER BY id"):
        m = _START.match(r["pts"] or "")
        s = starts.setdefault(r["b"], [])
        if m:
            s.append((float(m.group(1)), float(m.group(2))))
    for b in sorted(starts, key=wf._natur):
        books.append({"key": b, "name": b or "(ohne Buch)", "ordner": fo.get(b), "auswahl": ausw.get(b, ""), "starts": starts[b]})
    return books


def _satz_lesen():
    r = db.one("SELECT v FROM guide_region_auto WHERE k='letzte'")
    try:
        s = json.loads(r["v"]) if r else None
    except Exception:  # noqa
        s = None
    return s if isinstance(s, dict) and isinstance(s.get("ids"), dict) and s["ids"] else None


def auto_zahl():
    """Zahl der Bücher, die die letzte Ordnung noch zurücknehmen könnte (0 = nichts zum Zurücknehmen)."""
    s = _satz_lesen()
    if not s:
        return 0
    return len(zurueck(s, [{"key": b["key"], "ordner": b["ordner"]} for b in _buecher()])[0])


def _plan(lang):
    return plane(_buecher(), wf.folder_list(), lang)


@router.get("/api/guides/region/plan")
def api_region_plan(lang: str = "de"):
    p = _plan(lang)
    p["zurueck"] = auto_zahl()
    return p


@router.post("/api/guides/region/apply")
def api_region_apply(body: dict):
    """Ordnen: rechnet den Vorschlag auf dem aktuellen Stand neu und legt Ordner an / sortiert Bücher OHNE Ordner ein (nie ein Buch, das schon in einem Ordner liegt, nie löschen)."""
    p = _plan(str((body or {}).get("lang") or "de"))
    ids, neu = {}, []
    with db.cur() as c:
        vorher = {r["k"] for r in c.execute("SELECT k FROM guide_folders").fetchall()} | {r["fk"] for r in c.execute("SELECT DISTINCT fk FROM guide_book_folder").fetchall()}
        for g in p["gruppen"]:
            k = wf._key(g["ordner"])
            for b in g["buecher"]:
                c.execute("INSERT OR IGNORE INTO guide_book_folder(book, fk) VALUES(?,?)", (b["key"], k))     # nur Bücher ohne Ordner (Primärschlüssel Buch)
                if c.rowcount:
                    ids[b["key"]] = g["ordner"]
            if any(v == g["ordner"] for v in ids.values()) and k not in vorher:
                c.execute("INSERT OR IGNORE INTO guide_folders(k, name) VALUES(?,?)", (k, g["ordner"]))
                if g["ordner"] not in neu:
                    neu.append(g["ordner"])
            elif any(v == g["ordner"] for v in ids.values()):
                c.execute("INSERT OR IGNORE INTO guide_folders(k, name) VALUES(?,?)", (k, g["ordner"]))        # vorhandener Ordner, der nur über ein Buch bestand: Name festhalten
        if ids:
            c.execute("INSERT OR REPLACE INTO guide_region_auto(k, v, ts) VALUES('letzte', ?, ?)", (json.dumps({"ids": ids, "ordnerNeu": neu}, ensure_ascii=False), int(time.time())))
    return {"ok": True, "nOrdner": len(neu), "nBuecher": len(ids)}


@router.post("/api/guides/region/undo")
def api_region_undo():
    """Die letzte Ordnung nach Region zurücknehmen: Bücher, die noch im gesetzten Ordner liegen, kommen zurück nach „Ohne Ordner“; die dabei angelegten, nun leeren Ordner verschwinden."""
    s = _satz_lesen()
    if not s:
        return {"ok": True, "n": 0}
    entf, weg = zurueck(s, [{"key": b["key"], "ordner": b["ordner"]} for b in _buecher()])
    with db.cur() as c:
        for b in entf:
            c.execute("DELETE FROM guide_book_folder WHERE book=?", (b,))
        for n in weg:
            k = wf._key(n)
            c.execute("DELETE FROM guide_folders WHERE k=? AND NOT EXISTS (SELECT 1 FROM guide_book_folder WHERE fk=?)", (k, k))
        c.execute("DELETE FROM guide_region_auto WHERE k='letzte'")
    return {"ok": True, "n": len(entf)}
