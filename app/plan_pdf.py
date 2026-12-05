"""Plan-PDF (3.88.0): eine geplante Tour als druckbares Blatt (A4 hochkant, Seite 2 nur bei Bedarf), erzeugt mit reportlab wie die anderen PDF-Berichte (`pdfgen.py`).

Inhalt ist nur, was die Planung schon kennt: Name, Sportart, Strecke, Aufstieg/Abstieg, höchster Punkt, geschätzte Dauer, Termin (Datum, Start), Karte,
Höhenprofil, Notiz, Herkunft, Links. Nichts wird erfunden und nichts im Netz abgerufen außer Kartenkacheln und Geländehöhen (beides mit ehrlichem Rückfall):

* Karte: Kacheln aus dem Zwischenspeicher bzw. Server; sind keine erreichbar, zeigt das Blatt nur die Strecke und sagt das unter der Karte.
* Höhenprofil: Geländemodell (wie „Tour planen“); ist es nicht erreichbar, fehlt das Profil und ein Satz sagt es. Auf-/Abstieg stammen immer aus der Planung.
* Wetter und Lawinenlage: nur gespeicherte Links der Art „Wetter/Lawinenbericht“ (nie abgerufen) und eine Zeile „geprüft am“ zum Ausfüllen von Hand.
* Notfall: europäische Notrufnummer 112, Hinweis zum Mobilfunk, Zeile „Kontaktperson“ zum Ausfüllen von Hand. Seit 3.89.1 dazu die Nummern des Landes der Tour; seit 3.90.0 aus dem gespeicherten Land der verknüpften Tour (Vorrang) und aus den Koordinaten
  (offline, `laender.py`: Start, Ende, Wegpunkte, Strecke; höchstens 3 Länder, nahe einer Grenze beide) und eine kleine Tabelle „Notruf in den Alpenländern“ (Daten und Quellen: `notruf.py`).
* Seit 3.104.0: stammt die Planung aus einer Buchtour mit Beschreibung (`plans.guide_id`), hängen Seiten „Beschreibung aus dem Wanderführer“ hinten an (`wf_pdf.py`: Abschnitte, Quellen, Titelbild ≤ 400 px in Graustufen, „Nur für den privaten Gebrauch“); ohne Beschreibung unverändert.
Bewusst nicht enthalten: QR-Code (der Server erzeugt keine; es gibt keine öffentliche Adresse der Planung), Namen für Wegpunkte (die Planung speichert keine).
Schwarzweiß: nur Schwarz, Grau und Weiß, nichts hängt an Farbe."""
import io
import json
import math
import re
import time
from datetime import date, datetime
from urllib.parse import quote

from fastapi import HTTPException
from fastapi.responses import Response

from . import db, elev, extras, laender, notruf, planhilfe
from . import pdfgen as pg
from .gpxtools import TZ

W = pg.PAGE_W - 2 * 40                      # nutzbare Breite (Seitenrand 40 pt)
MAX_WP_TABELLE = 60                         # mehr „Wegpunkte“ sind keine einzelnen Punkte (z. B. importierte GPX-Strecke): keine Tabelle
MAX_PROFIL_PUNKTE = 250
WOCHENTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
INK, GREY, LIGHT = "#000000", "#444444", "#cccccc"
NOTRUF = "112"


# ------------------------------------------------------------------------------------------------ Hilfen
def land_der_planung(plan):
    """ISO-Kürzel des Landes der Tour, nur wenn es sich sicher ergibt: Die Planung ist mit einer gelaufenen Tour verknüpft, für die `tour_geo` schon ein Land gespeichert hat
    (vom Regionen-Lauf der Datenpflege). Keine neue Abfrage, keine Schätzung aus Koordinaten; sonst None."""
    tid = plan.get("tour_id")
    if not tid:
        return None
    g = db.one("SELECT country FROM tour_geo WHERE id=?", (tid,))
    return notruf.iso_aus_name(g["country"]) if g and g["country"] else None


def laender_der_planung(plan, hoechstens=3):
    """(ISO-Kürzel, grenznah): die Länder der Tour für den Notfallkasten, höchstens 3, nur solche mit Eintrag in `notruf.LAENDER`.
    Vorrang hat das gespeicherte Land der verknüpften gelaufenen Tour (`land_der_planung`); danach kommen die Länder aus den Koordinaten, offline (`laender.py`):
    Start, Ende, Wegpunkte und höchstens 40 gleichmäßig gewählte Punkte der Strecke, in dieser Reihenfolge. Nahe einer Grenze (unter 2 km) zählen beide Länder; `grenznah` ist dann True."""
    pfad = _pfad(plan)
    punkte = ([pfad[0], pfad[-1]] if pfad else []) + _wegpunkte(plan)
    if len(pfad) > 2:
        n = min(len(pfad), 40)
        punkte += [pfad[round(i * (len(pfad) - 1) / (n - 1))] for i in range(1, n - 1)]
    out, grenznah = [], False
    erst = land_der_planung(plan)
    if erst:
        out.append(erst)
    for p in punkte:
        r = laender.pruefen(p[0], p[1])
        if not r["laender"]:
            continue
        if not r["sicher"] and len(r["laender"]) > 1:
            grenznah = True
        for c in r["laender"]:
            if c not in out and notruf.land(c):
                out.append(c)
    return out[:hoechstens], grenznah and len(out) > 1


def dateiname(name, datum):
    """„Plan_<Tourname>_<Datum>“ (ohne Endung): Buchstaben (auch Umlaute), Ziffern, „-“ und „_“; alles andere wird zu „_“, höchstens 60 Zeichen Tourname."""
    n = re.sub(r"[^\w\-]+", "_", str(name or "").strip()).strip("_")[:60].strip("_") or "Planung"
    d = re.sub(r"[^0-9\-]", "", str(datum or "")) or "ohne-Datum"
    return f"Plan_{n}_{d}"


def _response(data, stamm):
    ascii_name = re.sub(r"[^A-Za-z0-9_.\-]+", "_", _ascii(stamm)) + ".pdf"
    cd = f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(stamm + '.pdf')}"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": cd})


def _ascii(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", s.replace("ß", "ss")) if ord(c) < 128)


def _datum(iso):
    d = date.fromisoformat(iso)
    return f"{WOCHENTAGE[d.weekday()]}, {d.strftime('%d.%m.%Y')}"


def _uhr(minuten):
    m = int(minuten) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def _stunden(h):
    m = round((h or 0) * 60)
    return f"{m // 60}:{m % 60:02d}"


def _pfad(plan):
    out = []
    try:
        for p in json.loads(plan.get("pts") or "[]"):
            out.append((float(p[0]), float(p[1])))
    except (TypeError, ValueError, IndexError):
        pass
    return out


def _wegpunkte(plan):
    try:
        w = json.loads(plan["wps"]) if plan.get("wps") else None
        return [(float(p[0]), float(p[1])) for p in (w or {}).get("wp") or []]
    except (TypeError, ValueError, IndexError, AttributeError):
        return []


def _kum(pfad):
    k = [0.0]
    for a, b in zip(pfad, pfad[1:]):
        k.append(k[-1] + extras._hav(a, b))
    return k


def _hoehen(pfad):
    """(Stützstellen-Indizes, Höhen) aus dem Geländemodell oder (None, None), wenn es nicht erreichbar ist."""
    if len(pfad) < 2:
        return None, None
    n = len(pfad)
    idx = sorted({round(i * (n - 1) / (min(n, MAX_PROFIL_PUNKTE) - 1)) for i in range(min(n, MAX_PROFIL_PUNKTE))})
    try:
        ele = elev.smooth(elev.terrain([pfad[i] for i in idx]), 5, 3)
    except Exception:  # noqa – kein Netz, Kachel fehlt: das Blatt entsteht trotzdem, das Profil fehlt dann
        return None, None
    return idx, ele


# ------------------------------------------------------------------------------------------------ Bausteine
def _stile():
    from reportlab.lib.styles import ParagraphStyle
    ink, grey = pg._c(INK), pg._c(GREY)
    return {
        "titel": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=ink),
        "kicker": ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=grey),
        "meta": ParagraphStyle("m", fontName="Helvetica", fontSize=10, leading=13.5, textColor=ink),
        "p": ParagraphStyle("p", fontName="Helvetica", fontSize=9.5, leading=13, textColor=ink),
        "klein": ParagraphStyle("kl", fontName="Helvetica", fontSize=8, leading=10.5, textColor=grey),
        "notiz": ParagraphStyle("n", fontName="Helvetica", fontSize=9.5, leading=13, textColor=ink),
        "zelle": ParagraphStyle("z", fontName="Helvetica", fontSize=8.5, leading=11, textColor=ink),
    }


def _bloecke():
    from reportlab.platypus import Flowable, Paragraph

    class Titel(Flowable):
        """Abschnittsüberschrift: schwarze Linie unter dem Text."""
        def __init__(self, text, breite):
            super().__init__()
            self.text, self.w, self.height = text, breite, 22
            self.keepWithNext = True

        def wrap(self, aw, ah):
            return self.w, self.height

        def draw(self):
            c = self.canv
            c.setFillColor(pg._c(INK)); c.setFont("Helvetica-Bold", 11.5); c.drawString(0, 8, pg._t(self.text))
            c.setStrokeColor(pg._c(INK)); c.setLineWidth(0.8); c.line(0, 3, self.w, 3)

    class Zahlen(Flowable):
        """Kennzahlen: umrandete Felder, großer Wert, Beschriftung (kein Grau als Träger der Information)."""
        def __init__(self, items, breite):
            super().__init__()
            self.items, self.w, self.height = items, breite, 50

        def wrap(self, aw, ah):
            return self.w, self.height

        def draw(self):
            c = self.canv
            n = len(self.items)
            gap = 6
            cw = (self.w - gap * (n - 1)) / n
            for i, (wert, einheit, name) in enumerate(self.items):
                x = i * (cw + gap)
                c.setStrokeColor(pg._c(INK)); c.setLineWidth(0.8); c.roundRect(x, 0, cw, self.height, 4, stroke=1, fill=0)
                v = pg._t(wert)
                fs = 17 if len(v) <= 7 else 13
                c.setFillColor(pg._c(INK)); c.setFont("Helvetica-Bold", fs); c.drawString(x + 8, 22, v)
                if einheit:
                    c.setFont("Helvetica", 9); c.drawString(x + 10 + c.stringWidth(v, "Helvetica-Bold", fs), 22, pg._t(einheit))
                c.setFont("Helvetica", 7.5); c.setFillColor(pg._c(GREY)); c.drawString(x + 8, 8, pg._t(name).upper())

    class Rahmen(Flowable):
        """Umrandeter Kasten um beliebige Flowables (Notfall, Notiz)."""
        def __init__(self, inhalt, breite, dick=1.6, pad=8):
            super().__init__()
            self.inhalt, self.w, self.dick, self.pad = inhalt, breite, dick, pad

        def wrap(self, aw, ah):
            h = self.pad
            for f in self.inhalt:
                _, fh = f.wrap(self.w - 2 * self.pad, ah)
                h += fh
            self.height = h + self.pad
            return self.w, self.height

        def draw(self):
            c = self.canv
            c.setStrokeColor(pg._c(INK)); c.setLineWidth(self.dick); c.rect(0, 0, self.w, self.height, stroke=1, fill=0)
            y = self.height - self.pad
            for f in self.inhalt:
                _, fh = f.wrap(self.w - 2 * self.pad, 10000)
                y -= fh
                f.drawOn(c, self.pad, y)

    return Titel, Zahlen, Rahmen, Paragraph


def _nach_seite1():
    from reportlab.platypus import Flowable

    class NachSeite1(Flowable):
        """Steht noch auf Seite 1: füllt den Rest der Seite, damit Seite-2-Inhalt auf Seite 2 beginnt. Steht schon auf Seite 2 (Tabelle passte nicht): tut nichts."""
        def wrap(self, aw, ah):
            self.height = 0 if self.canv.getPageNumber() > 1 else max(ah - 0.5, 0)
            return aw, self.height

        def draw(self):
            pass
    return NachSeite1()


def _notruf_tabelle(S, Titel, isos):
    """Titel, Tabelle (Land · Nummern · Hinweis; das Land der Tour fett), Satz zu Europa, Stand. Nur Schwarz und Grau."""
    from reportlab.platypus import Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    z = ParagraphStyle("nz", parent=S["zelle"], fontSize=7.5, leading=9.2)
    zb = ParagraphStyle("nzb", parent=z, fontName="Helvetica-Bold")
    rows = [[Paragraph("Land", zb), Paragraph("Nummern", zb), Paragraph("Hinweis", zb)]]
    for e in notruf.LAENDER:
        st = zb if e["iso"] in isos else z
        rows.append([Paragraph(pg._esc(e["name"]["de"] + (" und Südtirol" if e["iso"] == "IT" else "")), st), Paragraph(pg._esc(notruf.nummern_text(e)), st), Paragraph(pg._esc(e["hinweis"]), z)])
    t = Table(rows, colWidths=[W * 0.17, W * 0.43, W * 0.40], repeatRows=1)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, pg._c(INK)), ("LINEBELOW", (0, 1), (-1, -1), 0.3, pg._c(LIGHT)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
    return [Titel(notruf.TABELLE_TITEL, W), t, Spacer(1, 2), Paragraph(pg._esc(notruf.EUROPA_SATZ + "  " + notruf.STAND_SATZ + "."), ParagraphStyle("nk", parent=S["klein"], fontSize=7, leading=9))]


def _feld(label, breite, S):
    """Zeile zum Ausfüllen von Hand: „Beschriftung ______“."""
    from reportlab.platypus import Table, TableStyle, Paragraph
    t = Table([[Paragraph(pg._esc(label), S["p"]), ""]], colWidths=[len(label) * 5.2 + 12, breite - len(label) * 5.2 - 12], rowHeights=[18])
    t.setStyle(TableStyle([("LINEBELOW", (1, 0), (1, 0), 0.7, pg._c(INK)), ("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def _kv(zeilen, S, breite):
    """Zweispaltige Liste „Beschriftung – Wert“ ohne Füllfarben."""
    from reportlab.platypus import Table, TableStyle, Paragraph
    t = Table([[Paragraph(pg._esc(a), S["klein"]), Paragraph("<b>" + pg._esc(b) + "</b>", S["p"])] for a, b in zeilen], colWidths=[breite * 0.28, breite * 0.72])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, pg._c(LIGHT)), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return t


def _bauen(story, titel):
    """Dokument mit Fußzeile „Meine Touren · Planung · Titel · Seite x von y · erstellt …“ (schwarz auf weiß)."""
    from reportlab.platypus import SimpleDocTemplate
    from reportlab.pdfgen import canvas as cv
    buf = io.BytesIO()

    class Nummeriert(cv.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._seiten = []

        def showPage(self):
            self._seiten.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._seiten)
            for st in self._seiten:
                self.__dict__.update(st)
                self.setStrokeColor(pg._c(INK)); self.setLineWidth(0.5); self.line(40, 34, pg.PAGE_W - 40, 34)
                self.setFont("Helvetica-Bold", 7.5); self.setFillColor(pg._c(INK)); self.drawString(40, 22, "Meine Touren · Planung")
                self.setFont("Helvetica", 7.5); self.setFillColor(pg._c(GREY)); self.drawString(40 + 96, 22, pg._t(titel)[:60])
                self.drawRightString(pg.PAGE_W - 40, 22, f"Seite {self._pageNumber} von {total}  ·  erstellt {datetime.now(TZ).strftime('%d.%m.%Y')}")
                super().showPage()
            super().save()

    doc = SimpleDocTemplate(buf, pagesize=(pg.PAGE_W, pg.PAGE_H), leftMargin=40, rightMargin=40, topMargin=34, bottomMargin=48, title=pg._t(titel), author="Meine Touren", subject="Geplante Tour")
    doc.build(story, canvasmaker=Nummeriert)
    return buf.getvalue()


# ------------------------------------------------------------------------------------------------ Blatt
def erzeugen(plan, jetzt=None):
    """PDF-Bytes und Dateiname (ohne Endung) für eine Zeile aus `plans`."""
    pg._rl()
    from reportlab.platypus import Spacer, Paragraph, KeepTogether, Table, TableStyle
    from reportlab.lib.utils import ImageReader
    Titel, Zahlen, Rahmen, _ = _bloecke()
    S = _stile()
    jetzt = jetzt or time.time()
    name = " ".join(str(plan.get("name") or "").split()) or "Planung"
    pfad = _pfad(plan)
    kum = _kum(pfad) if pfad else [0.0]
    km = plan.get("km") if plan.get("km") else (kum[-1] / 1000.0 if len(pfad) > 1 else None)
    up, down, hoch, est = plan.get("up"), plan.get("down"), plan.get("max_alt"), plan.get("est_h")
    ds = plan.get("plan_datum") or None
    start = plan.get("plan_start") or None
    story = []

    # --- Kopf
    teile = [pg._sport(plan.get("sport"))]
    if ds:
        teile.append(_datum(ds))
    if start:
        teile.append(f"Start {start} Uhr")
    story += [Paragraph("GEPLANTE TOUR", S["kicker"]), Spacer(1, 2), Paragraph(pg._esc(name), S["titel"]), Spacer(1, 3), Paragraph(pg._esc("  ·  ".join(teile)), S["meta"]), Spacer(1, 8)]

    # --- Kennzahlen (nur, was vorhanden ist)
    z = []
    if km:
        z.append((pg._nf(km, 1), "km", "Strecke"))
    if up is not None:
        z.append((pg._nf(up), "m", "Aufstieg"))
    if down is not None:
        z.append((pg._nf(down), "m", "Abstieg"))
    if hoch is not None:
        z.append((pg._nf(hoch), "m", "Höchster Punkt"))
    if est:
        z.append((_stunden(est), "Std.", "Dauer (geschätzt)"))
    story += [Zahlen(z, W), Spacer(1, 8)] if z else [Paragraph("Zu dieser Planung sind keine Kennzahlen gespeichert.", S["klein"]), Spacer(1, 6)]

    # --- Termin: Datum und Start nur wenn gespeichert; Rückkehr und Tageslicht nur mit Datum und Dauer
    zeilen = []
    if ds or start:
        zeilen.append(("Termin", (_datum(ds) if ds else "Datum offen") + (f", Start {start} Uhr" if start else "")))
    if ds and est and pfad:
        t = planhilfe.tageslicht(pfad[0][0], pfad[0][1], ds, start, est, plan.get("puffer_pct"), datetime.fromtimestamp(jetzt, tz=TZ).date())
        if t.get("status") == "ok":
            if start:
                zeilen.append(("Rückkehr ca.", f"{_uhr(t['rueckkehr_min'])} Uhr" + (f" (+{t['rueckkehr_tag_plus']} Tag)" if t.get("rueckkehr_tag_plus") else "") + f", mit {t['puffer_pct']} % Puffer auf die geschätzte Dauer"))
            zeilen.append(("Sonne am Start", f"Aufgang {_uhr(t['aufgang_min'])} Uhr  ·  Untergang {_uhr(t['untergang_min'])} Uhr"))
    if plan.get("quelle") or plan.get("quelle_text"):
        art = {"eigen": "Eigene Planung", "komoot": "Komoot", "outdooractive": "Outdooractive", "fuehrer": "Wanderführer", "sonstiges": "Sonstiges"}.get(plan.get("quelle") or "", "")
        zeilen.append(("Herkunft", " – ".join(x for x in (art, plan.get("quelle_text")) if x)))
    if zeilen:
        story += [_kv(zeilen, S, W), Spacer(1, 8)]

    # --- Karte
    notizen = []                                                    # Hinweise zu Karte und Höhenprofil
    if len(pfad) >= 2:
        img = pg.map_image([(pfad, "#000000")], 1500, 520, druck=True)
        kacheln = img.info.get("tiles", 0)
        story.append(pg._flowables()[2](pg._img_reader(img, "PNG"), W, W * 520 / 1500, rahmen="#000000"))
        legende = "Start = weißer Punkt, Ziel = schwarzer Punkt."
        if kacheln:
            story.append(Paragraph(pg._esc(legende + "  Karte: OpenStreetMap-Mitwirkende, OpenTopoMap (CC-BY-SA), hier in Graustufen."), S["klein"]))
        else:
            story.append(Paragraph(pg._esc(legende + "  Hinweis: Der Kartenhintergrund war beim Erzeugen nicht erreichbar (keine Kacheln), das Blatt zeigt nur die Strecke."), S["klein"]))
        story.append(Spacer(1, 6))
    else:
        story += [Paragraph("Zu dieser Planung ist keine Strecke gespeichert, deshalb gibt es keine Karte.", S["klein"]), Spacer(1, 6)]

    # --- Höhenprofil
    idx, ele = _hoehen(pfad)
    if ele:
        pts3 = [(pfad[i][0], pfad[i][1], e) for i, e in zip(idx, ele)]
        dr, hl = pg._profile(pts3, W, 80, grau=True)
        if dr:
            story += [Titel("Höhenprofil", W), dr, Paragraph(pg._esc(f"Höchster Punkt {pg._nf(hl[1])} m  ·  tiefster Punkt {pg._nf(hl[0])} m (Höhen aus dem Geländemodell, Auf- und Abstieg oben aus der Planung)"), S["klein"]), Spacer(1, 6)]
    elif len(pfad) >= 2:
        story += [Paragraph("Höhenprofil: Das Geländemodell war beim Erzeugen nicht erreichbar, deshalb fehlt das Profil.", S["klein"]), Spacer(1, 6)]

    # --- Notiz: kurz auf Seite 1, lang auf Seite 2
    notiz = (plan.get("note") or "").strip()
    seite2 = []
    if notiz:
        gesamt = pg._esc(notiz).replace("\n", "<br/>")
        if len(notiz) <= 400:
            story += [Titel("Notiz", W), Paragraph(gesamt, S["notiz"]), Spacer(1, 6)]
        else:
            story += [Titel("Notiz", W), Paragraph("Die Notiz ist lang und steht vollständig auf Seite 2.", S["klein"]), Spacer(1, 6)]
            seite2 += [Titel("Notiz", W), Paragraph(gesamt, S["notiz"]), Spacer(1, 10)]

    # --- Wetter und Lawinenlage (gespeicherte Links, nie abgerufen) und Notfall nebeneinander; Ausfüllzeilen für die Hand
    from reportlab.lib.styles import ParagraphStyle
    links = planhilfe.lade_links(plan.get("links"))
    wetter = [x for x in links if x["art"] == "wetter"]
    halb = (W - 10) / 2
    fett = ParagraphStyle("f", parent=S["p"], fontName="Helvetica-Bold", fontSize=9.5)
    gross = ParagraphStyle("g", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=pg._c(INK))
    links_box = [Paragraph("WETTER UND LAWINENLAGE", fett), Paragraph("Vor dem Start prüfen; die App ruft nichts selbst ab.", S["klein"])]
    links_box += [Paragraph(pg._esc(f"{x['titel']}: {x['url']}"), S["klein"]) for x in wetter[:2]]
    links_box += [_feld("Wetter geprüft am", halb - 16, S), _feld("Lawinenlage geprüft am", halb - 16, S)]
    mittel = ParagraphStyle("mi", parent=gross, fontSize=12.5, leading=16)
    notfall = [Paragraph("NOTFALL", fett), Paragraph(pg._esc(f"Europäischer Notruf {NOTRUF}"), gross)]
    isos, grenznah = laender_der_planung(plan)
    for iso in isos:
        eintrag = notruf.land(iso)
        notfall.append(Paragraph(pg._esc(f"{eintrag['name']['de']}: {notruf.nummern_text(eintrag)}"), mittel))
        if eintrag["hinweis"] and len(isos) == 1:
            notfall.append(Paragraph(pg._esc(eintrag["hinweis"]), S["klein"]))
    if len(isos) > 1:                       # mehrere Länder: Platz sparen, die Hinweise je Land stehen in der Tabelle (die Länder der Tour fett)
        notfall.append(Paragraph("Grenznah, Land nicht sicher: mehrere Länder; Hinweise siehe Tabelle." if grenznah else "Mehrere Länder; Hinweise siehe Tabelle.", S["klein"]))
    notfall += [Paragraph("Mobilfunk kann fehlen. Start, Rückkehrzeit und diese Planung vorher einer Person mitteilen.", S["klein"]),
                _feld("Kontaktperson", halb - 16, S), _feld("Telefon", halb - 16, S)]
    zwei = Table([[Rahmen(links_box, halb, dick=0.8), Rahmen(notfall, halb, dick=1.8)]], colWidths=[halb + 5, halb + 5])
    zwei.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    story += [KeepTogether([zwei])]

    # --- „Notruf in den Alpenländern“: auf Seite 1, wenn Platz ist, sonst oben auf Seite 2 (Seite 2 entsteht dann nur dafür)
    story += [Spacer(1, 6), KeepTogether(_notruf_tabelle(S, Titel, isos)), _nach_seite1()]

    # --- Seite 2: Notiz (lang), Wegpunkte, weitere Links
    wp = _wegpunkte(plan)
    if 3 <= len(wp) <= MAX_WP_TABELLE and len(pfad) >= 2:
        rows, letzte = [], 0
        for i, p in enumerate(wp):
            if i == 0:
                letzte = 0
            elif i == len(wp) - 1:
                letzte = len(pfad) - 1
            else:
                best = min(range(letzte, len(pfad)), key=lambda k: (pfad[k][0] - p[0]) ** 2 + (pfad[k][1] - p[1]) ** 2)
                letzte = best
            h = "–"
            if ele:
                nah = min(range(len(idx)), key=lambda q: abs(idx[q] - letzte))
                h = pg._nf(ele[nah])
            bez = "Start" if i == 0 else "Ziel" if i == len(wp) - 1 else f"Punkt {i}"
            rows.append([str(i + 1), bez, f"{p[0]:.5f}".replace(".", ","), f"{p[1]:.5f}".replace(".", ","), pg._nf(kum[letzte] / 1000.0, 1), h, ""])
        seite2 += [Titel("Wegpunkte", W), pg._table(["Nr.", "Bezeichnung", "Breite", "Länge", "km ab Start", "Höhe m", "Notizen"], rows, [W * x for x in (0.07, 0.17, 0.14, 0.14, 0.14, 0.11, 0.23)], align_left=(0, 1, 6), grau=True),
                   Spacer(1, 3), Paragraph("Breite und Länge in Grad (Dezimalgrad). Die Planung speichert keine Namen für Wegpunkte; Rastplätze und Einkehr stehen nur, wenn sie in der Notiz genannt sind.", S["klein"]), Spacer(1, 10)]
    rest = wetter[2:] + [x for x in links if x["art"] != "wetter"]
    if rest:
        seite2 += [Titel("Links", W)] + [Paragraph(pg._esc(f"{x['titel']}: {x['url']}"), S["klein"]) for x in rest] + [Spacer(1, 6)]
    story += seite2
    from . import wf_pdf                                        # 3.104.0: Beschreibung der Buchtour, aus der die Planung übernommen wurde (nur wo es eine gibt), eigene Seite hinten
    g = wf_pdf.buchtour(plan.get("guide_id"))
    if g:
        story += wf_pdf.blatt(g, W, lambda t: Titel(t, W), ink=INK, grau=GREY, bild_grau=True)
    return _bauen(story, name), dateiname(name, ds or datetime.fromtimestamp(plan.get("ts") or jetzt, tz=TZ).strftime("%Y-%m-%d"))


def api_plan_pdf(pid: int):
    plan = db.one("SELECT * FROM plans WHERE id=?", (pid,))
    if not plan:
        raise HTTPException(404, "Geplante Tour nicht gefunden")
    daten, stamm = erzeugen(plan)
    return _response(daten, stamm)
