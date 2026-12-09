#!/usr/bin/env python3
"""Baut docs/Handbuch-Meine-Touren.pdf aus docs/HANDBUCH.md (Bilder aus docs/handbuch/bilder).

Benötigt: Python-Paket `markdown`, Playwright mit Chromium und `pdftotext`/`pdfinfo` (poppler) für die Seitenzahlen im Inhaltsverzeichnis.
Aufruf (aus dem Repository-Ordner):  python3 docs/handbuch/bauen.py
Zwei Läufe: der erste bestimmt die Seite jedes Kapitels, der zweite trägt die Seitenzahlen ins Inhaltsverzeichnis ein.
Die Bilder entstehen mit docs/handbuch/bilder_erzeugen.py (Beispieldaten aus docs/handbuch/seed_daten.py)."""
import html
import pathlib
import posixpath
import re
import subprocess
import tempfile

import markdown
from playwright.sync_api import sync_playwright

DOCS = pathlib.Path(__file__).resolve().parent.parent
QUELLE = DOCS / "HANDBUCH.md"
ZIEL = DOCS / "Handbuch-Meine-Touren.pdf"
GITHUB = "https://github.com/hilde0407/meine-touren/blob/main/"

CSS = """
@page{size:A4;margin:18mm 16mm 18mm 16mm}
body{font:10.5pt/1.5 'Noto Sans','DejaVu Sans',Arial,sans-serif;color:#1b2b2b;max-width:none}
h1{font-size:26pt;margin:0 0 6pt;color:#0e3a3c}
h2{font-size:18pt;margin:22pt 0 8pt;color:#0e3a3c;border-bottom:2px solid #0e3a3c;padding-bottom:3pt;break-after:avoid;page-break-before:always}
h2.erste{page-break-before:avoid}
h3{font-size:13.5pt;margin:14pt 0 5pt;color:#0e3a3c;break-after:avoid}h4{font-size:11.5pt;break-after:avoid}
img{max-width:100%;max-height:150mm;height:auto;display:block;margin:8pt auto;border:1px solid #cfd8d3;break-inside:avoid}
p:has(> img){break-after:avoid}
p[align=center]{break-inside:avoid;margin:8pt 0;text-align:center}
p[align=center] img{display:inline-block;vertical-align:top;margin:0 2pt;max-width:29%;max-height:130mm}
table{border-collapse:collapse;width:100%;margin:8pt 0;font-size:9.5pt}th,td{border:1px solid #b9c7c2;padding:3pt 6pt;vertical-align:top;text-align:left;overflow-wrap:anywhere}th{background:#e7efec}
td:first-child,th:first-child{overflow-wrap:normal;min-width:24mm}
tr{break-inside:avoid}
blockquote{margin:8pt 0;padding:6pt 12pt;background:#eef4f2;border-left:4px solid #0e3a3c;break-inside:avoid}
code{font:9pt 'DejaVu Sans Mono',monospace;background:#eef2f0;padding:0 2pt;overflow-wrap:anywhere}pre{background:#eef2f0;padding:6pt;white-space:pre-wrap;break-inside:avoid}pre code{background:none}
a{color:#0e5c60;text-decoration:none}p,li{orphans:3;widows:3}
ol.toc{list-style:none;padding-left:0}ol.toc li{display:flex;gap:4pt;padding:2pt 0}
ol.toc li a{flex:1;border-bottom:1px dotted #9fb2ad}ol.toc li .pg{min-width:18pt;text-align:right}
"""


def html_aus(md_text, seitenzahlen=None):
    zeilen, out = md_text.split("\n"), []
    for ln in zeilen:                          # verschachtelte Aufzählung ohne Leerzeile davor (Python-Markdown braucht sie)
        if re.match(r"^\s+[*-] ", ln) and out and out[-1].strip() and not re.match(r"^\s+[*-] ", out[-1]):
            out.append("")
        elif re.match(r"^\d+\. ", ln) and out and re.match(r"^\s+[*-] ", out[-1]):
            out.append("")
        out.append(ln)
    body = markdown.markdown("\n".join(out), extensions=["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html"], output_format="html5")

    def absolut(m):                            # Verweise auf andere Dateien des Repositorys: absolute GitHub-Adressen
        h = m.group(1)
        if re.match(r"^(https?:|#|mailto:)", h):
            return m.group(0)
        return 'href="' + GITHUB + posixpath.normpath(posixpath.join("docs", h)) + '"'
    body = re.sub(r'href="([^"]*)"', absolut, body)
    body = re.sub(r'<p><a id="(\w+)"></a></p>\s*<(h[23])>', r'<\2 id="\1">', body)          # Anker auf die Überschrift legen
    body = re.sub(r'<h2( id="inhalt")?>Inhaltsverzeichnis</h2>', '<h2 id="inhalt" class="erste">Inhaltsverzeichnis</h2>', body, count=1)
    body = re.sub(r'(<h2 id="inhalt" class="erste">Inhaltsverzeichnis</h2>\s*)<ol>', r'\1<ol class="toc">', body, count=1)
    if seitenzahlen:
        def pg(m):
            return m.group(0).replace("</li>", f'<span class="pg">{seitenzahlen.get(m.group(1), "")}</span></li>')
        body = re.sub(r'<li><a href="#(\w+)">[^<]*</a></li>', pg, body)
    titel = html.escape("Meine Touren – Handbuch")
    return (f'<!doctype html><html lang="de"><head><meta charset="utf-8"><title>{titel}</title>'
            f'<base href="file://{DOCS}/"><style>{CSS}</style></head><body>{body}</body></html>')


def pdf_schreiben(html_text, ziel):
    tmp = pathlib.Path(tempfile.mkdtemp()) / "handbuch.html"
    tmp.write_text(html_text, encoding="utf-8")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        pg.goto(tmp.as_uri())
        pg.wait_for_load_state("load")
        pg.evaluate("() => Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })))")
        n, fehlt = pg.evaluate("() => [document.images.length, [...document.images].filter(i => !i.naturalWidth).map(i => i.getAttribute('src'))]")
        print("Bilder:", n, "fehlend:", fehlt)
        if fehlt:
            raise SystemExit("Bilder fehlen: " + ", ".join(fehlt))
        pg.pdf(path=str(ziel), format="A4", print_background=True, display_header_footer=True, header_template="<span></span>",
               footer_template='<div style="font-size:8pt;width:100%;text-align:center;color:#666"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
               margin={"top": "18mm", "bottom": "18mm", "left": "16mm", "right": "16mm"})
        b.close()


def seiten(pdf):
    return int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout).group(1))


def seite_der_kapitel(pdf, md_text):
    """Seitenzahl je Kapitel (Anker -> Seite) aus dem Text des PDFs."""
    kap = re.findall(r'<a id="(\w+)"></a>\s*\n\s*\n## (\d+)\. (.+)', md_text)
    kap = [k for k in kap if re.match(r"k\d+$|glossar$", k[0])]
    anz = seiten(pdf)
    res, ab = {}, 2
    for anker, nr, titel in kap:
        for s in range(ab, anz + 1):
            t = subprocess.run(["pdftotext", "-f", str(s), "-l", str(s), "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
            zeilen = [z for z in t.split("\n") if re.match(r"^\s*" + re.escape(nr + ". " + titel[:22]), z)]
            if any(not re.search(r"\d+\s*$", z) for z in zeilen):          # Zeilen im Inhaltsverzeichnis enden mit der Seitenzahl, Überschriften nicht
                res[anker] = s
                ab = s
                break
    return res


if __name__ == "__main__":
    text = QUELLE.read_text(encoding="utf-8")
    pdf_schreiben(html_aus(text, {a: "00" for a in re.findall(r'\]\(#(\w+)\)', text)}), ZIEL)      # 1. Lauf: Seiten bestimmen (Platzhalter „00“ im Inhaltsverzeichnis)
    zahlen = seite_der_kapitel(ZIEL, text)
    pdf_schreiben(html_aus(text, zahlen), ZIEL)              # 2. Lauf: mit Seitenzahlen im Inhaltsverzeichnis
    zahlen2 = seite_der_kapitel(ZIEL, text)
    print("Kapitel:", zahlen2)
    if zahlen != zahlen2:
        print("Seitenzahlen haben sich verschoben, dritter Lauf")
        pdf_schreiben(html_aus(text, zahlen2), ZIEL)
    print("Seiten:", seiten(ZIEL), "Fertig:", ZIEL)
