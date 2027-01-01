"""3.104.0 – Tourblatt und Plan-PDF mit der Beschreibung der Buchtour (zum Ausdrucken und Mitnehmen ohne Netz).

Wo es eine Buchtour mit Beschreibung gibt, hängt das PDF sie hinten an: eine eigene Seite (oder mehrere) „Beschreibung aus dem Wanderführer“ mit Buch und Buchtour, einem kleinen
Titelbild (höchstens 400 Pixel, ein Bild), allen Abschnitten und immer dem Abschnitt „Quellen“. Darunter der Hinweis „Nur für den privaten Gebrauch“. Ohne Beschreibung
ändert sich am PDF nichts. Wo die Buchtour herkommt:

* Plan-PDF: die Buchtour, aus der die Planung übernommen wurde (`plans.guide_id`).
* Tourblatt einer gelaufenen Tour: die Buchtour(en), die der Streckenabgleich zur Tour findet (dieselben wie der Link „Aus dem Wanderführer“ der Tourseite).

Texte eines eigenen Wanderführers (Buchtour mit `tour_id`, Eckdaten und Notiz der eigenen Tour) sind keine Buchtexte und kommen nicht ins PDF. Nur lesen, nichts ändern."""
import io

from . import db, pdfgen as pg, wf_beschreibung as wb
from . import wf_sperre

BILD_SEITE = 400                        # längste Seite des Titelbilds im PDF (Pixel)
BILD_QUALITAET = 68
BILD_BREITE_PT = 150                    # Breite des Bilds auf dem Blatt (Punkt, etwa 5,3 cm)
BILD_HOEHE_PT = 130
HINWEIS = "Nur für den privaten Gebrauch. Text und Bild stammen aus dem Wanderführer und sind nicht zur Weitergabe bestimmt."


def buchtour(gid):
    """Buchtour mit Beschreibungstext aus einem Buch (nicht aus einem eigenen Wanderführer) als dict, sonst None."""
    r = db.one("SELECT id,COALESCE(book,'') book,title,km,up,beschr,tour_id FROM guide_tours WHERE id=?", (gid,)) if gid else None
    if not r or r["tour_id"] or not (r["beschr"] or "").strip() or wf_sperre.gesperrt(r["book"]):     # 3.140.0: gesperrte Bücher: kein Buchtext im PDF
        return None
    return r


def buchtour_der_tour(tid, pts):
    """Buchtour (siehe `buchtour`) zu einer gelaufenen Tour, nach bester Abdeckung; None, wenn es keine mit Beschreibung gibt."""
    if not tid or not pts or not db.one("SELECT 1 FROM guide_tours WHERE beschr IS NOT NULL AND beschr<>'' AND tour_id IS NULL LIMIT 1"):
        return None
    from . import wanderfuehrer
    try:
        treffer = wanderfuehrer.guide_matches(pts)
    except Exception:  # noqa
        return None
    for b, t in treffer:
        r = db.one("SELECT id FROM guide_tours WHERE COALESCE(book,'')=? AND title=? ORDER BY id LIMIT 1", (b or "", t))
        g = buchtour(r["id"]) if r else None
        if g:
            return g
    return None


def titelbild(gid, grau=False):
    """Erstes Bild der Buchtour als (JPEG-Bytes, Breite, Höhe) in höchstens 400 Pixeln (bei `grau` in Graustufen), sonst None."""
    r = db.one("SELECT img FROM guide_images WHERE gid=? ORDER BY pos,id LIMIT 1", (gid,))
    if not r or not r["img"]:
        return None
    from PIL import Image
    try:
        im = Image.open(io.BytesIO(bytes(r["img"])))
        im.load()
        im = im.convert("L" if grau else "RGB")
        im.thumbnail((BILD_SEITE, BILD_SEITE), Image.LANCZOS)
        out = io.BytesIO()
        im.save(out, "JPEG", quality=BILD_QUALITAET, optimize=True)
        return out.getvalue(), im.width, im.height
    except Exception:  # noqa
        return None


def _stile(ink, grau):
    from reportlab.lib.styles import ParagraphStyle
    return {
        "p": ParagraphStyle("wfp", fontName="Helvetica", fontSize=9.5, leading=13, textColor=pg._c(ink), spaceAfter=3),
        "punkt": ParagraphStyle("wfl", fontName="Helvetica", fontSize=9.5, leading=13, textColor=pg._c(ink), leftIndent=12, firstLineIndent=-9, spaceAfter=1.5),
        "kopf": ParagraphStyle("wfk", fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=pg._c(ink), spaceBefore=7, spaceAfter=3, keepWithNext=1),
        "klein": ParagraphStyle("wfs", fontName="Helvetica", fontSize=8, leading=10.5, textColor=pg._c(grau)),
        "titel": ParagraphStyle("wft", fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=pg._c(ink)),
    }


def _absaetze(text, S):
    """Text eines Abschnitts als Absätze (Leerzeile trennt, Zeilen mit „- “ oder „• “ sind Aufzählungspunkte, einfache Zeilenumbrüche bleiben)."""
    from reportlab.platypus import Paragraph
    out, block = [], []

    def schliesse():
        if block:
            out.append(Paragraph("<br/>".join(pg._esc(z) for z in block), S["p"]))
            block.clear()

    for z in str(text or "").split("\n"):
        s = z.strip()
        if not s:
            schliesse()
        elif s[:2] in ("- ", "• ", "* ") or s[:1] == "•":
            schliesse()
            out.append(Paragraph("•&nbsp;" + pg._esc(s[1:].strip() if s[:1] == "•" else s[2:].strip()), S["punkt"]))
        else:
            block.append(s)
    schliesse()
    return out


def blatt(g, breite, titel_fn, ink=pg.FOREST, grau=pg.MUT, bild_grau=False):
    """Flowables der Seiten „Beschreibung aus dem Wanderführer“ für die Buchtour `g` (Zeile aus `buchtour`). `titel_fn(text)` liefert die Abschnittsüberschrift des PDFs.
    Beginnt mit einem Seitenumbruch."""
    from reportlab.platypus import Image, PageBreak, Paragraph, Spacer, Table, TableStyle
    S = _stile(ink, grau)
    buch = g["book"] or ""
    kopf = [Paragraph(pg._esc(g["title"] or "Buchtour"), S["titel"])]
    if buch:
        kopf.append(Paragraph(pg._esc("Buch: " + buch), S["klein"]))
    werte = [x for x in (f"{pg._nf(g['km'], 1)} km" if g["km"] else "", f"{pg._nf(g['up'])} m Aufstieg" if g["up"] else "") if x]
    if werte:
        kopf.append(Paragraph(pg._esc("Laut GPX des Buchs: " + " · ".join(werte)), S["klein"]))
    kopf.append(Spacer(1, 3))
    kopf.append(Paragraph(pg._esc(HINWEIS), S["klein"]))
    story = [PageBreak(), titel_fn("Beschreibung aus dem Wanderführer"), Spacer(1, 4)]
    bild = titelbild(g["id"], bild_grau)
    if bild:
        data, w, h = bild
        f = min(BILD_BREITE_PT / w, BILD_HOEHE_PT / h)
        tb = Table([[Image(io.BytesIO(data), w * f, h * f), kopf]], colWidths=[w * f + 12, breite - w * f - 12])
        tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        story.append(tb)
    else:
        story += kopf
    story.append(Spacer(1, 6))
    quellen = None
    for a in wb.abschnitte(g["beschr"], g["title"]):
        if a["quellen"]:
            quellen = a
            continue
        if a["titel"]:
            story.append(Paragraph(pg._esc(a["titel"]), S["kopf"]))
        story += _absaetze(a["text"], S)
    story.append(Paragraph("Quellen", S["kopf"]))                 # immer, wie in der App
    if quellen and quellen["text"].strip():
        story += _absaetze(quellen["text"], S)
    else:
        story.append(Paragraph(pg._esc("Wanderführer" + (f" „{buch}“" if buch else "") + (f", Buchtour „{g['title']}“" if g["title"] else "") + ". Im Text sind keine weiteren Quellen genannt."), S["p"]))
    return story
