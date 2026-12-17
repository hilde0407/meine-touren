"""Erzeugt die Bilder des Handbuchs (docs/handbuch/bilder) aus der echten Oberfläche mit erfundenen Beispieldaten.

Aufruf (aus dem Repository-Ordner):  python3 docs/handbuch/bilder_erzeugen.py [Bildname …]
Ohne Namen entstehen alle Bilder; mit Namen (Dateiname ohne .png, auch Teile davon: „wf-“) nur die passenden. Voraussetzung: Playwright mit Chromium, Pillow, numpy.

Ablauf: ein leerer Datenordner wird mit docs/handbuch/seed_daten.py gefüllt (erfundene Touren, Fotos, Wanderführer, Ausrüstung …), die App startet als eigener Prozess
auf einem freien Port, Chromium nimmt Computer-Bilder mit 1280 px Breite und Handy-Bilder mit 390 px Breite (doppelte Pixeldichte, also 780 px) in Deutsch auf.
Der Browser darf nur diesen Server erreichen; Kartenkacheln, Höhenkacheln und Satellitenbild kommen als künstlich erzeugte Kacheln (Farbflächen), keine Daten Dritter.
Es werden nie echte Daten benutzt: der Datenordner liegt im temporären Ordner. Dunkel wird nur dort aufgenommen, wo das Handbuch es zeigt (51, 52, 61).
"""
import io
import json
import math
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[1]
OUT = HIER / "bilder"
BILDER = {}          # Name -> Funktion


def bild(name):
    def dek(f):
        BILDER[name] = f
        return f
    return dek


# ------------------------------------------------------------------ künstliche Kacheln
def _hash(*a):
    return random.Random(hash(a) & 0xFFFFFFFF).random()


def _kachel_karte(z, x, y):
    """Seamless künstliche Karte (Farbflächen, Wege, Gewässer) aus Weltkoordinaten."""
    from PIL import Image, ImageDraw, ImageFilter
    S = 256
    im = Image.new("RGB", (S, S), (234, 231, 220))
    d = ImageDraw.Draw(im)
    zell = 96
    wx0, wy0 = x * S, y * S
    farben = [(204, 222, 188), (190, 213, 174), (221, 229, 198), (214, 208, 190), (198, 218, 196), (232, 226, 205)]
    for cy in range(wy0 // zell - 2, (wy0 + S) // zell + 3):
        for cx in range(wx0 // zell - 2, (wx0 + S) // zell + 3):
            r = random.Random(cx * 73856093 ^ cy * 19349663 ^ z * 83492791)
            px = cx * zell + r.randint(0, zell) - wx0
            py = cy * zell + r.randint(0, zell) - wy0
            rr = r.randint(34, 80)
            d.ellipse([px - rr, py - rr * .7, px + rr, py + rr * .7], fill=r.choice(farben))
    for cy in range(wy0 // zell - 2, (wy0 + S) // zell + 3):
        for cx in range(wx0 // zell - 2, (wx0 + S) // zell + 3):
            r = random.Random(cx * 15485863 ^ cy * 32452843 ^ z)
            a = (cx * zell + r.randint(0, zell) - wx0, cy * zell + r.randint(0, zell) - wy0)
            r2 = random.Random((cx + 1) * 15485863 ^ cy * 32452843 ^ z)
            b = ((cx + 1) * zell + r2.randint(0, zell) - wx0, cy * zell + r2.randint(0, zell) - wy0)
            if r.random() < .55:
                d.line([a, b], fill=(250, 246, 232), width=2)
            elif r.random() < .5:
                d.line([a, b], fill=(168, 198, 226), width=4)
    return im.filter(ImageFilter.GaussianBlur(.5))


def kachel_png(stil, z, x, y):
    from PIL import Image
    import numpy as np
    b = io.BytesIO()
    if stil == "dem":
        S = 256
        xs = (x + np.arange(S)[None, :] / S) * 8192.0 / (2 ** max(z, 0)) * .5
        ys = (y + np.arange(S)[:, None] / S) * 8192.0 / (2 ** max(z, 0)) * .5
        e = 1650 + 480 * np.sin(xs * .9) * np.cos(ys * 1.1) + 220 * np.sin(xs * 2.3 + ys * 1.7) + 32768
        r, g, bl = (e // 256), (e % 256), ((e - np.floor(e)) * 256)
        Image.fromarray(np.dstack([r, g, bl]).astype("uint8"), "RGB").save(b, "PNG")
    elif stil == "sat":
        im = _kachel_karte(z, x, y).convert("RGB")
        import PIL.ImageOps
        im = PIL.ImageOps.colorize(PIL.ImageOps.grayscale(im), (36, 62, 48), (118, 148, 104))
        im.save(b, "PNG")
    else:
        _kachel_karte(z, x, y).save(b, "PNG")
    return b.getvalue()


# ------------------------------------------------------------------ Server und Browser
class Umgebung:
    def __init__(self):
        self.tmp = Path(tempfile.gettempdir()) / "meine-touren-handbuch"
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.tmp.mkdir(parents=True)
        self.env = dict(os.environ, DATA_DIR=str(self.tmp / "data"), PHOTOS_DIR=str(self.tmp / "p"), BACKUP_DIR=str(self.tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1", TILE_FETCH="0")      # der Server holt nichts aus dem Netz (Kacheln und Pistennamen werden im Browser nachgestellt)
        for k in ("MT_DEMO", "MT_DATA", "MT_FOTOS"):
            self.env.pop(k, None)
        self.pr = None
        self.url = ""

    def seed(self, name="seed_daten.py"):
        out = subprocess.run([sys.executable, str(HIER / name)], capture_output=True, text=True, cwd=REPO, env=self.env)
        if out.returncode:
            raise RuntimeError(out.stderr)
        print(out.stdout.strip())

    def start(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        code = f"import sys; sys.path.insert(0, {str(REPO)!r}); import uvicorn; from app.main import app; uvicorn.run(app, host='127.0.0.1', port={port}, log_level='warning')"
        self.pr = subprocess.Popen([sys.executable, "-u", "-c", code], cwd=REPO, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        self.url = f"http://127.0.0.1:{port}"
        for _ in range(150):
            try:
                urllib.request.urlopen(self.url + "/api/version", timeout=1)
                self.shares()
                return
            except Exception:
                time.sleep(.2)
        raise RuntimeError("Server startet nicht")

    def post(self, pfad, daten):
        import json
        r = urllib.request.Request(self.url + pfad, data=json.dumps(daten).encode(), headers={"content-type": "application/json"}, method="POST")
        return json.load(urllib.request.urlopen(r, timeout=30))

    def get(self, pfad):
        import json
        return json.load(urllib.request.urlopen(self.url + pfad, timeout=30))

    def shares(self):
        """Ein paar Freigabe-Links für die Bilder „Freigegebene Links“ und „Geteilte Tour“ (nur erfundene Touren)."""
        ts = {t["name"]: t["id"] for t in self.get("/api/tours")} if isinstance(self.get("/api/tours"), list) else {}
        if not ts:
            return
        self.tok = {}
        t = ts.get("Dolomiten Tag 3 Rosengarten – Sella")
        self.tok["tour"] = self.post(f"/api/tours/{t}/share", {"days": 30, "trim": True, "blocks": ["karte", "hoehe", "zahlen", "fotos"]})["token"]
        self.post(f"/api/tours/{ts['Feldberg Gipfeltour']}/share", {"days": 7, "trim": True, "blocks": ["karte", "zahlen"]})
        self.post(f"/api/tours/{ts['Wutachschlucht']}/share", {"days": 0, "trim": True, "blocks": ["karte", "hoehe", "zahlen", "fotos", "notiz"]})
        self.post("/api/rueckblick/share", {"year": 2025, "days": 30, "blocks": ["kennzahlen", "rekorde", "heatmap"]})

    def stop(self):
        if self.pr:
            self.pr.terminate()
            try:
                self.pr.wait(10)
            except subprocess.TimeoutExpired:
                self.pr.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)


class Sitzung:
    """Ein Browser-Kontext (Computer oder Handy, hell oder dunkel) mit gesperrtem Netz und künstlichen Kacheln."""

    def __init__(self, pw, env, handy=False, dunkel=False, hoehe=None, init=None, webgl=True):
        args = ["--lang=de-DE"]          # Beschriftung des Dateifelds („Datei auswählen“) deutsch
        self.b = pw.chromium.launch(args=args + ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] if webgl else args)
        self.ctx = self.b.new_context(locale="de-DE", timezone_id="Europe/Berlin", viewport={"width": 390 if handy else 1280, "height": hoehe or (844 if handy else 860)},
                                      device_scale_factor=2 if handy else 1, color_scheme="dark" if dunkel else "light", reduced_motion="reduce", service_workers="block",
                                      is_mobile=handy, has_touch=handy, accept_downloads=True)
        self.ctx.add_init_script("try{localStorage.setItem('lang','de');%s%s}catch(e){}" % ("localStorage.setItem('viewmode','mobile');" if handy else "",
                                 "localStorage.setItem('theme','dark');" if dunkel else ""))
        if init:
            self.ctx.add_init_script(init)
        self.pg = self.ctx.new_page()
        self.pg.set_default_timeout(20000)
        self.env = env
        self.fremd = []
        self.fehler = []
        self.pg.on("pageerror", lambda e: self.fehler.append(str(e)))

        def alles(r):
            u = r.request.url
            if u.startswith(env.url):
                m = re.search(r"/tiles/(\w+)/(\d+)/(\d+)/(\d+)", u)
                if m:
                    st, z, x, y = m.group(1), *(int(g) for g in m.groups()[1:])
                    return r.fulfill(status=200, body=kachel_png(st, z, x, y), content_type="image/png")
                return r.continue_()
            self.fremd.append(u)
            r.abort()
        self.pg.route("**/*", alles)

    def close(self):
        self.b.close()

    # -- Hilfen
    def gehe(self, h, warte=1200):
        self.pg.goto(self.env.url + "/#/" + h.lstrip("#/"))
        self.pg.reload()
        self.ruhe(warte)
        for name in ("Später", "Schließen"):          # Hinweise (Willkommen, Sicherung) wegklicken
            try:
                self.pg.get_by_role("button", name=name, exact=True).click(timeout=600)
            except Exception:
                pass
        self.ruhe(300)
        if self.pg.locator("#tlw-skitag").count():         # Baustein „Letzter Skitag“ (3.113.0): erst fotografieren, wenn er gerechnet hat (sonst steht „Skitag wird geladen …“)
            try:
                self.pg.wait_for_selector("#tlw-skitag .sktfigs", timeout=60000)
            except Exception:
                pass
            self.ruhe(300)

    def ruhe(self, ms=800):
        try:
            self.pg.evaluate("document.fonts && document.fonts.ready")
        except Exception:
            pass
        self.pg.wait_for_timeout(ms)

    def foto(self, pfad, voll=False, clip=None):
        self.pg.evaluate("window.scrollTo(0,0)") if voll else None
        self.pg.screenshot(path=str(pfad), full_page=voll, clip=clip)


def verkleinern(pfad):
    from PIL import Image
    im = Image.open(pfad)
    im.save(pfad, optimize=True)


def hauptprogramm(argv):
    from playwright.sync_api import sync_playwright
    wahl = argv[1:]
    namen = [n for n in BILDER if not wahl or any(w in n for w in wahl)]
    if not namen:
        print("keine passenden Bilder; vorhanden:", ", ".join(sorted(BILDER)))
        return 1
    env = Umgebung()
    try:
        env.seed()
        env.start()
        with sync_playwright() as pw:
            for n in namen:
                print("Bild", n, flush=True)
                try:
                    BILDER[n](pw, env, OUT)
                except Exception as e:
                    print("  FEHLER:", n, type(e).__name__, str(e)[:300])
    finally:
        env.stop()
    return 0


# ===== BILDER =====

def sitz(pw, env, **kw):
    return Sitzung(pw, env, **kw)


def tid_von(s, anfang):
    return s.pg.evaluate("(a) => TOURS.find(t => t.name.startsWith(a)).id", anfang)


ANONYM_JS = """() => {
  const ip = /\\b(?:192\\.168|10\\.\\d{1,3}|172\\.(?:1[6-9]|2\\d|3[01]))\\.\\d{1,3}\\.\\d{1,3}\\b/g;
  const fix = (t) => t.replace(ip, '192.168.1.20').split('/tmp/meine-touren-handbuch/b').join('/backup').split('/tmp/meine-touren-handbuch/data').join('/data')
                      .replace(/http:\\/\\/127\\.0\\.0\\.1:(?!17777)\\d+\\/s\\//g, 'https://touren.example/s/');
  document.querySelectorAll('input, textarea').forEach(e => { if (e.value) e.value = fix(e.value); });
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; while ((n = w.nextNode())) { const t = fix(n.nodeValue); if (t !== n.nodeValue) n.nodeValue = t; }
}"""


DATEI_DE_JS = """
document.querySelectorAll('input[type=file]').forEach(i => {
  if (i.dataset.de) return; i.dataset.de = '1';
  const w = document.createElement('span');
  w.style.cssText = 'display:inline-flex;align-items:center;gap:6px;font:13.3px Arial,sans-serif;color:#000';
  w.innerHTML = '<span style="border:1px solid #767676;background:#efefef;border-radius:3px;padding:1px 6px">Dateien auswählen</span><span>Keine ausgewählt</span>';
  i.style.display = 'none'; i.after(w);
});
"""


def skitag_fertig(s):
    """Baustein „Letzter Skitag“ (falls auf der Seite) hat fertig gerechnet; nach Umbauten der Seite steht sonst „Skitag wird geladen …“ im Bild."""
    if s.pg.locator("#tlw-skitag").count():
        try:
            s.pg.locator("#tlw-skitag").scroll_into_view_if_needed()        # der Baustein rechnet erst, wenn er im Bild ist
            s.pg.wait_for_selector("#tlw-skitag .sktfigs", timeout=60000)
        except Exception:
            print("  Hinweis: Baustein Letzter Skitag wurde nicht fertig", flush=True)
        s.ruhe(300)


def durchblaettern(s):
    """Ganzseitenbild: einmal bis unten scrollen, damit nachladende Vorschaubilder (Streckenformen, Fotos) fertig sind."""
    h = s.pg.evaluate("document.documentElement.scrollHeight")
    for y in range(0, h, 500):
        s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.pg.wait_for_timeout(120)
    s.pg.wait_for_timeout(600)


def ablegen(s, name, voll=False, clip=None):
    if voll:
        durchblaettern(s)
    skitag_fertig(s)
    s.pg.evaluate(ANONYM_JS)
    s.pg.evaluate(DATEI_DE_JS)        # der Browser auf dem Server zeigt „Choose Files“; so steht es deutsch wie im Browser der Nutzer
    s.pg.evaluate("window.scrollTo(0,0)")
    s.pg.screenshot(path=str(OUT / (name + ".png")), full_page=voll, clip=clip)


def streifen(s, name, loc, pad=14, hoch=None):
    """Bild von der Seitenbreite (1280) und der Höhe des Elements plus Rand."""
    skitag_fertig(s)
    s.pg.evaluate(ANONYM_JS)
    s.pg.evaluate(DATEI_DE_JS)
    loc.scroll_into_view_if_needed()
    s.pg.wait_for_timeout(300)
    bb = loc.bounding_box()
    y = bb["y"] + s.pg.evaluate("window.scrollY") - pad
    s.pg.evaluate("window.scrollTo(0,0)")
    h = (hoch or bb["height"]) + 2 * pad
    s.pg.screenshot(path=str(OUT / (name + ".png")), full_page=True, clip={"x": 0, "y": max(0, y), "width": 1280, "height": h})


def rot(s, js_sel):
    s.pg.evaluate("(q) => document.querySelectorAll(q).forEach(e => { e.style.outline='3px solid #d93025'; e.style.outlineOffset='2px'; e.style.borderRadius='8px'; })", js_sel)


def anpassen_an(s):
    s.pg.click("#slpgbtn"); s.pg.get_by_text("Seite anpassen", exact=True).last.dispatch_event("click"); s.ruhe(800)


def zeitraum_bar(s):
    """Leiste „Zeitraum der Seite“ einblenden (die Wahl wird gespeichert; ist sie schon an, bleibt sie es) und aufklappen."""
    for _ in range(2):
        if s.pg.locator(".zrtog").count():
            break
        anpassen_an(s)
        s.pg.click("#slzr"); s.ruhe(400)
        s.pg.get_by_role("button", name="Fertig", exact=True).click(); s.ruhe(900)
    s.pg.wait_for_selector(".zrtog", state="attached"); s.ruhe(400)
    if not s.pg.locator("#zrbody").is_visible():
        s.pg.click(".zrtog"); s.ruhe(500)


def zeitraum_aus(s):
    """Zurück zum Ausgangszustand: Zeitraum zurücksetzen und die Leiste wieder ausblenden (die Wahl liegt auf dem Server)."""
    if s.pg.locator(".zrreset").count() and s.pg.locator(".zrreset").first.is_visible():
        s.pg.click(".zrreset"); s.ruhe(400)
    anpassen_an(s)
    s.pg.click("#slzr"); s.ruhe(300)
    s.pg.get_by_role("button", name="Fertig", exact=True).click(); s.ruhe(600)


@bild("01-uebersicht")
def _(pw, env, out):
    s = sitz(pw, env)
    s.gehe("")
    zeitraum_bar(s)
    ablegen(s, "01-uebersicht", voll=True)
    zeitraum_aus(s)
    s.close()


@bild("01b-uebersicht-zeitraum")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=740)
    s.gehe("")
    zeitraum_bar(s)
    s.pg.click("[data-zr=prev]"); s.ruhe(900)
    s.pg.evaluate("(()=>{const e=document.querySelector('#zrbar');e.style.outline='3px solid #d93025';e.style.outlineOffset='3px';e.style.borderRadius='10px';})()")
    ablegen(s, "01b-uebersicht-zeitraum")
    zeitraum_aus(s)
    s.close()


@bild("02-touren-liste")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("tours"); ablegen(s, "02-touren-liste"); s.close()


@bild("03-touren-filter")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("tours")
    s.pg.locator("main select, #app select, .page select").first.select_option(label="Wandern"); s.ruhe(900)       # die Unterschrift nennt „Wandern“
    rot(s, "main select, #app select, .page select")
    ablegen(s, "03-touren-filter"); s.close()


@bild("04-touren-suche")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("tours")
    s.pg.fill("input[placeholder='Name suchen']", "Dolomiten"); s.pg.keyboard.press("Enter"); s.ruhe(900)
    ablegen(s, "04-touren-suche"); s.close()


@bild("53-suche-ohne-akzente")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=420); s.gehe("")
    s.pg.click("input[placeholder^='Suchen']"); s.pg.keyboard.type("munstertal", delay=30); s.ruhe(1200)
    ablegen(s, "53-suche-ohne-akzente"); s.close()


def tour_seite(pw, env, hoehe=860, **kw):
    s = sitz(pw, env, hoehe=hoehe, **kw)
    s.gehe("tours")
    t = tid_von(s, "Dolomiten Tag 3")
    s.gehe("tour/" + t, 1800)
    return s, t


@bild("05-tour-oben")
def _(pw, env, out):
    s, t = tour_seite(pw, env, 820); ablegen(s, "05-tour-oben"); s.close()


def karte_der(s, titel):
    return s.pg.locator("details").filter(has=s.pg.get_by_text(titel, exact=True)).first


@bild("06-tour-karte")
def _(pw, env, out):
    s, t = tour_seite(pw, env); s.ruhe(1500)
    streifen(s, "06-tour-karte", karte_der(s, "Karte")); s.close()


@bild("07-tour-hoehenprofil")
def _(pw, env, out):
    s, t = tour_seite(pw, env); streifen(s, "07-tour-hoehenprofil", karte_der(s, "Höhenprofil")); s.close()


@bild("08-tour-puls")
def _(pw, env, out):
    s, t = tour_seite(pw, env); streifen(s, "08-tour-puls", karte_der(s, "Herzfrequenz")); s.close()


@bild("09-tour-fotos")
def _(pw, env, out):
    s, t = tour_seite(pw, env); streifen(s, "09-tour-fotos", karte_der(s, "Fotos")); s.close()


@bild("17-tour-auswertung")
def _(pw, env, out):
    s, t = tour_seite(pw, env)
    s.pg.get_by_text("Detaillierte Auswertung ansehen").click(); s.ruhe(1800)
    ablegen(s, "17-tour-auswertung", voll=True); s.close()


def menue(pw, env, name, knopf, hoehe=900):
    s, t = tour_seite(pw, env, hoehe)
    s.pg.get_by_role("button", name=knopf, exact=True).click(); s.ruhe(600)
    ablegen(s, name); s.close()


@bild("13-teilen-dialog")
def _(pw, env, out):
    s, t = tour_seite(pw, env, 900)
    s.pg.get_by_role("button", name="Teilen & Export", exact=True).click(); s.ruhe(500)
    s.pg.locator("button:visible", has_text="Link senden").first.click(); s.ruhe(900)
    ablegen(s, "13-teilen-dialog"); s.close()


@bild("14-tour-erzaehlung")
def _(pw, env, out):
    s, t = tour_seite(pw, env); s.gehe("story/" + t, 1800); ablegen(s, "14-tour-erzaehlung", voll=True); s.close()


@bild("15-tourblatt")
def _(pw, env, out):
    s, t = tour_seite(pw, env, 900); s.gehe("sheet/" + t, 2200); ablegen(s, "15-tourblatt"); s.close()


@bild("18-karte")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("map", 2500); ablegen(s, "18-karte"); s.close()


@bild("20-fotos")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("photos", 2000); ablegen(s, "20-fotos", voll=True); s.close()


@bild("23-statistik")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("stats", 2500)
    rot(s, "#stz, #sts"); ablegen(s, "23-statistik", voll=True); s.close()


@bild("24-statistik-auswertung")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("places", 2500); ablegen(s, "24-statistik-auswertung", voll=True); s.close()


@bild("25-statistik-rekorde")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("records", 2500)
    y = s.pg.evaluate("(() => { const e = [...document.querySelectorAll('h2')].find(x => /Leistung über die Jahre/.test(x.textContent)); return Math.round(e.getBoundingClientRect().top + scrollY) - 20; })()")
    ablegen(s, "25-statistik-rekorde", voll=True, clip={"x": 0, "y": 0, "width": 1280, "height": y}); s.close()


@bild("26-statistik-puls")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("records?sec=puls", 2500)
    y = s.pg.evaluate("(() => { const e = [...document.querySelectorAll('h2')].find(x => x.textContent.trim() === 'Puls'); return Math.round(e.getBoundingClientRect().top + scrollY) - 20; })()")
    h = s.pg.evaluate("document.documentElement.scrollHeight")
    ablegen(s, "26-statistik-puls", voll=True, clip={"x": 0, "y": y, "width": 1280, "height": h - y}); s.close()


@bild("27-jahresrueckblick")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("recap", 3000); ablegen(s, "27-jahresrueckblick", voll=True); s.close()


@bild("29-reisen")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("trips", 2000); ablegen(s, "29-reisen", voll=True); s.close()


def zurueck_auf_standard(s, fertig="Fertig"):
    try:
        s.pg.get_by_role("button", name=fertig, exact=True).click(timeout=2000); s.ruhe(500)
    except Exception:
        pass


@bild("18b-karte-anpassen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=1400); s.gehe("map", 2000); anpassen_an(s); s.ruhe(1200)
    ablegen(s, "18b-karte-anpassen"); zurueck_auf_standard(s); s.close()


@bild("19-karte-optionen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("map", 2000)
    s.pg.get_by_role("button", name="Heatmap", exact=True).click(); s.ruhe(1500)
    s.pg.evaluate("[...document.querySelectorAll('button,select,label')].filter(e=>/^(Heatmap|Fotos|Mein Standort|Touren im Ausschnitt)/.test(e.textContent.trim())&&e.getBoundingClientRect().top<200).forEach(e=>{e.style.outline='3px solid #d93025';e.style.outlineOffset='2px'})")
    ablegen(s, "19-karte-optionen"); s.close()


@bild("20b-fotos-anpassen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("photos", 1800); anpassen_an(s); s.ruhe(800)
    ablegen(s, "20b-fotos-anpassen"); zurueck_auf_standard(s); s.close()


@bild("21-foto-grossansicht")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("photos", 2000)
    s.pg.locator("main img, #main img").nth(2).click(); s.ruhe(1200)
    ablegen(s, "21-foto-grossansicht"); s.close()


@bild("22-diashow")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("photos", 2000)
    s.pg.goto(env.url + "/slideshow.html?year=2026"); s.ruhe(3000)
    ablegen(s, "22-diashow"); s.close()


@bild("27b-rueckblick-teilen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("recap", 2500)
    s.pg.locator("button:visible, a.btn:visible", has_text="teilen").first.click(); s.ruhe(1000)
    ablegen(s, "28-rueckblick-teilen"); s.close()


def reise_id(s):
    s.gehe("trips", 1500)
    return s.pg.evaluate("(() => { const a = [...document.querySelectorAll('a[href^=\"#/trip/\"]')]; return a.map(x => x.getAttribute('href')); })()")


@bild("30-reise-seite")
def _(pw, env, out):
    s = sitz(pw, env); hs = reise_id(s); print("   ", hs)
    s.gehe(hs[-1].lstrip("#/"), 2500); ablegen(s, "30-reise-seite", voll=True); s.close()


@bild("30b-reise-seite-anpassen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); hs = reise_id(s)
    s.gehe(hs[-1].lstrip("#/"), 2000); anpassen_an(s); s.ruhe(800)
    ablegen(s, "30b-reise-seite-anpassen"); zurueck_auf_standard(s); s.close()


@bild("31-reiseblatt")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); hs = reise_id(s)
    s.gehe("tripsheet/" + hs[-1].split("/")[-1], 2500); ablegen(s, "31-reiseblatt"); s.close()


def kz_dialog_offen(s, auf="Übersicht"):
    s.gehe("", 1800); anpassen_an(s)
    s.pg.get_by_role("button", name="Baustein hinzufügen").click(); s.ruhe(700)
    s.pg.get_by_role("button", name="Eigenes", exact=True).click(); s.ruhe(400)      # Kategorie heißt seit 3.115.0 „Eigenes“ (vorher „Eigene Kennzahlen“)
    s.pg.locator(".uimod button", has_text="Erstellen").first.click(); s.ruhe(800)


def kz_scroll(s, y, sel=".uibox.slkz"):
    s.pg.evaluate("([y, q]) => { const el = document.querySelector(q); el.scrollTop = y < 0 ? el.scrollHeight : y; }", [y, sel])
    s.ruhe(400)


@bild("34-eigene-kennzahl")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); kz_dialog_offen(s); ablegen(s, "34-eigene-kennzahl"); s.close()


@bild("35-eigene-kennzahl-vorlage")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); kz_dialog_offen(s)
    s.pg.locator(".uimod button", has_text="Aufstieg je km").first.click(); s.ruhe(900)
    ablegen(s, "35-eigene-kennzahl-vorlage"); s.close()


@bild("35b-eigene-kennzahl-unten")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); kz_dialog_offen(s)
    s.pg.locator(".uimod button", has_text="Aufstieg je km").first.click(); s.ruhe(900)
    kz_scroll(s, -1)
    ablegen(s, "35b-eigene-kennzahl-unten"); s.close()


def kz_anlegen(s, vorlage, name):
    kz_dialog_offen(s)
    if vorlage:
        s.pg.locator(".uimod button", has_text=vorlage).first.click(); s.ruhe(500)
    s.pg.fill("#kz-title", name)
    s.pg.locator(".uimod button", has_text="Hinzufügen").last.click(); s.ruhe(1200)
    zurueck_auf_standard(s)


def kz_bereit(env):
    """Drei eigene Kennzahlen auf der Übersicht (einmal je Lauf; sie liegen danach in der gespeicherten Anordnung)."""
    if getattr(env, "kz_ok", False):
        return
    s = Sitzung(env.pw, env)
    kz_anlegen(s, "Ziel: 1000 km", "Jahresziel")
    kz_anlegen(s, "", "Wanderkilometer")
    kz_anlegen(s, "Längste Wanderung", "Längste Wanderung")
    s.close()
    env.kz_ok = True


@bild("35c-eigene-kennzahl-bearbeiten")
def _(pw, env, out):
    env.pw = pw; kz_bereit(env)
    s = sitz(pw, env, hoehe=900); s.gehe("", 2000); anpassen_an(s)
    s.pg.locator(".slit", has_text="Jahresziel").locator("[data-a=more]").first.click(); s.ruhe(400)
    s.pg.locator(".slit", has_text="Jahresziel").locator("[data-a=cfg]").first.click(); s.ruhe(900)
    ablegen(s, "35c-eigene-kennzahl-bearbeiten"); s.close()


@bild("35d-eigene-kennzahl-anzeige")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); kz_dialog_offen(s)
    s.pg.locator(".uimod button", has_text="Ziel: 1000 km").first.click(); s.ruhe(700)
    kz_scroll(s, -1); ablegen(s, "35d-eigene-kennzahl-anzeige"); s.close()


@bild("34b-eigene-kennzahl-karten")
def _(pw, env, out):
    env.pw = pw; kz_bereit(env)
    s = sitz(pw, env, hoehe=700); s.gehe("", 2000)
    y = s.pg.evaluate("(() => { const e = [...document.querySelectorAll('h3.tlt')].find(x => /Jahresziel/.test(x.textContent)); return e.getBoundingClientRect().top + scrollY - 80; })()")
    s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.ruhe(500)
    s.pg.screenshot(path=str(OUT / "34b-eigene-kennzahl-karten.png")); s.close()


# ---------------------------------------------------------------- Verwaltung
def admin(pw, env, name, tab, voll=True, hoehe=950):
    s = sitz(pw, env, hoehe=hoehe); s.gehe("admin?tab=" + tab, 2500)
    s.pg.add_style_tag(content=".savebar{position:static!important}")        # die angeheftete Leiste „Einstellungen speichern“ verdeckt sonst im Ganzseitenbild eine Karte
    ablegen(s, name, voll=voll); s.close()


@bild("37-verwaltung-uebersicht")
def _(pw, env, out): admin(pw, env, "37-verwaltung-uebersicht", "allgemein")


@bild("38-verwaltung-touren-holen")
def _(pw, env, out): admin(pw, env, "38-verwaltung-touren-holen", "quellen")


@bild("39-verwaltung-sicherung")
def _(pw, env, out): admin(pw, env, "39-verwaltung-sicherung", "sicher")


@bild("41-verwaltung-fotos")
def _(pw, env, out): admin(pw, env, "41-verwaltung-fotos", "fotos")


@bild("45-verwaltung-handy-app")
def _(pw, env, out): admin(pw, env, "45-verwaltung-handy-app", "handy")


def panel(s, titel):
    return s.pg.locator("#main .panel:visible").filter(has=s.pg.locator("h2", has_text=titel)).first


@bild("40-import-dateien")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("admin?tab=quellen", 2500)
    p = panel(s, "Garmin, Suunto")
    try:
        p.locator("summary", has_text="So kommst du an die Dateien").click(); s.ruhe(500)
    except Exception as e:
        print("   summary:", str(e)[:80])
    streifen(s, "40-import-dateien", p); s.close()


@bild("46-verwaltung-hochladen")
def _(pw, env, out):
    s = sitz(pw, env); s.gehe("admin?tab=quellen", 2500)
    s.pg.add_style_tag(content=".savebar{position:static!important}")        # sonst schwebt „Einstellungen speichern“ mitten im Bild
    a, b = panel(s, "Portale"), panel(s, "Tourplanung")
    a.scroll_into_view_if_needed(); s.ruhe(300)
    ba, bb = a.bounding_box(), b.bounding_box()
    y = ba["y"] + s.pg.evaluate("scrollY") - 14
    s.pg.evaluate(ANONYM_JS)
    s.pg.evaluate("window.scrollTo(0,0)"); s.ruhe(300)           # die angeheftete Kopfzeile gehört nicht ins Bild
    h = bb["y"] + bb["height"] - ba["y"] + 28
    s.pg.screenshot(path=str(OUT / "46-verwaltung-hochladen.png"), full_page=True, clip={"x": 0, "y": y, "width": 1280, "height": h}); s.close()


@bild("42-freigegebene-links")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=760); s.gehe("links", 2000); ablegen(s, "42-freigegebene-links"); s.close()


@bild("54-geteilte-tour")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.pg.goto(env.url + "/s/" + env.tok["tour"]); s.ruhe(3000)
    ablegen(s, "54-geteilte-tour"); s.close()


@bild("43-benutzermenue")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=1040); s.gehe("", 1500)
    s.pg.click("#umenu"); s.ruhe(600); ablegen(s, "43-benutzermenue"); s.close()


@bild("44-benutzer-einrichten")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); s.gehe("", 1500)
    s.pg.click("#umenu"); s.ruhe(400)
    s.pg.get_by_text("Benutzer einrichten", exact=False).first.click(); s.ruhe(900)
    ablegen(s, "44-benutzer-einrichten"); s.close()


def baustein_add(s, suche):
    s.pg.get_by_role("button", name="Baustein hinzufügen").click(); s.ruhe(700)
    s.pg.fill(".uimod input[type=search], .uimod input[placeholder^='Bausteine']", suche); s.ruhe(500)
    knopf = s.pg.locator(".uimod [data-add]:visible:not([disabled])")
    if knopf.count():
        knopf.first.click(); s.ruhe(900)
    try:
        s.pg.locator(".uimod button", has_text="Schließen").first.click(timeout=1500); s.ruhe(400)
    except Exception:
        pass


def bausteine_bereit(env):
    """Jahreszeiten und Wetter, Belastung und Erholung, Ausrüstung auf die Übersicht (einmal je Lauf)."""
    if getattr(env, "bs_ok", False):
        return
    s = Sitzung(env.pw, env); s.gehe("", 1800); anpassen_an(s)
    for t in ("Jahreszeiten", "Belastung", "Ausrüstung"):
        baustein_add(s, t)
    it = s.pg.locator(".slit", has_text="Belastung im Wochenvergleich").first
    if it.locator("[data-a=cfg]").count() == 0:
        it.locator("[data-a=more]").first.click(); s.ruhe(400)
    it.locator("[data-a=cfg]").first.click(); s.ruhe(800)
    s.pg.locator(".uimod input[type=radio]").nth(1).check(force=True); s.ruhe(300)
    s.pg.locator(".uimod button", has_text="Speichern").first.click(); s.ruhe(900)
    zurueck_auf_standard(s); s.close()
    env.bs_ok = True


def baustein_foto(s, name, titel):
    s.gehe("", 2500)
    loc = s.pg.locator("details.tls").filter(has=s.pg.locator("h3.tlt", has_text=titel)).first
    loc.scroll_into_view_if_needed(); s.ruhe(600)
    bb = loc.bounding_box()
    y = bb["y"] + s.pg.evaluate("scrollY")
    s.pg.evaluate("window.scrollTo(0,0)"); s.ruhe(200)
    s.pg.screenshot(path=str(OUT / (name + ".png")), full_page=True, clip={"x": max(0, bb["x"] - 12), "y": y - 12, "width": bb["width"] + 24, "height": bb["height"] + 24})


@bild("58-saison-wetter")
def _(pw, env, out):
    env.pw = pw; kz_bereit(env); bausteine_bereit(env)
    s = sitz(pw, env); baustein_foto(s, "58-saison-wetter", "Jahreszeiten"); s.close()


@bild("59-belastung-wochenansicht")
def _(pw, env, out):
    env.pw = pw; bausteine_bereit(env)
    s = sitz(pw, env); baustein_foto(s, "59-belastung-wochenansicht", "Belastung"); s.close()


@bild("60-ausruestung-warnung")
def _(pw, env, out):
    env.pw = pw; bausteine_bereit(env)
    s = sitz(pw, env); baustein_foto(s, "60-ausruestung-warnung", "Ausrüstung"); s.close()


@bild("51-dunkelmodus-uebersicht")
def _(pw, env, out):
    s = sitz(pw, env, dunkel=True, hoehe=900); s.gehe("", 2500); ablegen(s, "51-dunkelmodus-uebersicht"); s.close()


@bild("52-dunkelmodus-tour")
def _(pw, env, out):
    s, t = tour_seite(pw, env, 900, dunkel=True); s.ruhe(1500); ablegen(s, "52-dunkelmodus-tour"); s.close()


@bild("61-dunkelmodus-bausteine")
def _(pw, env, out):
    env.pw = pw; kz_bereit(env); bausteine_bereit(env)
    s = sitz(pw, env, dunkel=True, hoehe=1140); s.gehe("", 2500)
    y = s.pg.evaluate("(() => { const e = [...document.querySelectorAll('h3.tlt')].find(x => /Jahresziel/.test(x.textContent)); return e.getBoundingClientRect().top + scrollY - 90; })()")
    s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.ruhe(500)
    s.pg.screenshot(path=str(OUT / "61-dunkelmodus-bausteine.png")); s.close()


@bild("32-seite-anpassen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); s.gehe("stats", 2000); anpassen_an(s); s.ruhe(600)
    ablegen(s, "32-seite-anpassen"); zurueck_auf_standard(s); s.close()


@bild("32b-gruppe")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("stats", 2000); anpassen_an(s)
    it = s.pg.locator(".slit").filter(has_text="Strecke im Jahresverlauf")
    it.locator("[data-a=more]").first.click(); s.ruhe(300); it.locator("[data-a=grp]").first.click(); s.ruhe(600)
    s.pg.get_by_role("button", name="In eine neue Bausteingruppe").click(); s.ruhe(800)
    s.pg.locator("button:visible", has_text="Umbenennen").first.click(); s.ruhe(500)
    s.pg.locator(".uimod input").first.fill("Jahresverlauf"); s.pg.keyboard.press("Enter"); s.ruhe(800)
    y = s.pg.evaluate("(() => { const e = [...document.querySelectorAll('*')].find(x => x.children.length == 0 && x.textContent.trim() == 'Jahresverlauf'); return e.getBoundingClientRect().top + scrollY - 160; })()")
    s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.ruhe(500)
    s.pg.screenshot(path=str(OUT / "32b-gruppe.png")); s.close()


@bild("32c-handy-anordnung")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("stats", 2000); anpassen_an(s)
    s.pg.get_by_role("button", name="Handy", exact=True).click(); s.ruhe(1200)
    ablegen(s, "32c-handy-anordnung")
    s.pg.get_by_role("button", name="Computer", exact=True).click(); s.ruhe(400); zurueck_auf_standard(s); s.close()


@bild("33-baustein-hinzufuegen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); s.gehe("stats", 2000); anpassen_an(s)
    s.pg.get_by_role("button", name="Baustein hinzufügen").click(); s.ruhe(900)
    ablegen(s, "33-baustein-hinzufuegen"); s.close()


@bild("33b-galerie-grafiken")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("stats", 2000); anpassen_an(s)
    s.pg.get_by_role("button", name="Baustein hinzufügen").click(); s.ruhe(700)
    s.pg.locator(".uimod button", has_text="Grafiken").first.click(); s.ruhe(900)
    ablegen(s, "33b-galerie-grafiken"); s.close()


def ansichten(s):
    s.pg.click("#slpgbtn"); s.pg.get_by_text("Ansichten", exact=True).last.dispatch_event("click"); s.ruhe(900)


@bild("56-ansichten")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=800); s.gehe("stats", 2000); ansichten(s)
    ablegen(s, "56-ansichten"); s.close()


@bild("36-vorlagen")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=950); s.gehe("stats", 2000); ansichten(s)
    s.pg.get_by_role("button", name="Aus Vorlage …").first.click(); s.ruhe(900)
    ablegen(s, "36-vorlagen"); s.close()


@bild("32d-layoutcode")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("stats", 2000); ansichten(s)
    s.pg.locator(".uimod button:visible", has_text="teilen").first.click(); s.ruhe(900)
    ablegen(s, "32d-layoutcode"); s.close()


# ---------------------------------------------------------------- Handy (390 px)
def mehr_oeffnen(s):
    s.pg.get_by_text("Mehr", exact=True).last.click()

def handy(pw, env, **kw):
    return sitz(pw, env, handy=True, **kw)


def zu_element(s, sel, text, versatz=70):
    y = s.pg.evaluate("([q, t, v]) => { const e = [...document.querySelectorAll(q)].find(x => x.textContent.trim().startsWith(t)); return e.getBoundingClientRect().top + scrollY - v; }", [sel, text, versatz])
    s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.ruhe(500)


@bild("47-handy-uebersicht")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("", 2500); s.pg.screenshot(path=str(OUT / "47-handy-uebersicht.png")); s.close()


@bild("48-handy-touren")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("tours", 2500); s.pg.screenshot(path=str(OUT / "48-handy-touren.png")); s.close()


@bild("49-handy-tour")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("tours", 1500); t = tid_von(s, "Dolomiten Tag 3"); s.gehe("tour/" + t, 2500)
    s.pg.screenshot(path=str(OUT / "49-handy-tour.png")); s.close()


@bild("50-handy-hoehenprofil")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("tours", 1500); t = tid_von(s, "Dolomiten Tag 3"); s.gehe("tour/" + t, 2500)
    zu_element(s, "h3.tlt", "Höhenprofil", 90)
    s.pg.screenshot(path=str(OUT / "50-handy-hoehenprofil.png")); s.close()


@bild("55-handy-mehr")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("", 2000)
    mehr_oeffnen(s); s.ruhe(900)
    s.pg.screenshot(path=str(OUT / "55-handy-mehr.png")); s.close()


@bild("62-handy-kennzahl-ausruestung")
def _(pw, env, out):
    env.pw = pw; kz_bereit(env); bausteine_bereit(env)
    s = handy(pw, env, hoehe=1440); s.gehe("", 2500)
    zu_element(s, "h3.tlt", "Jahresziel", 66)          # unter der Kopfzeile, sonst fehlt der Kartenkopf
    s.pg.screenshot(path=str(OUT / "62-handy-kennzahl-ausruestung.png")); s.close()


@bild("63-handy-bearbeiten")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("", 2000)
    mehr_oeffnen(s); s.ruhe(700)
    s.pg.get_by_role("button", name="Seite anpassen", exact=True).click(); s.ruhe(1000)
    s.pg.screenshot(path=str(OUT / "63-handy-bearbeiten.png")); zurueck_auf_standard(s); s.close()


# ---------------------------------------------------------------- Wanderführer
def buch(s, name="Hochschwarzwald"):
    return s.pg.locator("details.gfb").filter(has=s.pg.locator(".gfname", has_text=name)).first


def wf_seite(pw, env, handy_=False, hoehe=1110, **kw):
    s = sitz(pw, env, handy=handy_, hoehe=hoehe, **kw)
    s.gehe("wanderfuehrer", 4000)
    return s


def buch_auf(s, name="Hochschwarzwald"):
    b = buch(s, name)
    if not b.get_attribute("open"):
        b.locator("summary").click(); s.ruhe(800)
    return b


def reihe(b, n):
    return b.locator(".gfrows .r").nth(n)


def dialog_bild(s, name, pad=24, breit=True):
    s.pg.evaluate(ANONYM_JS)
    d = s.pg.locator(".uimod .uidlg, .uimod .uibox, .uidlg").last
    bb = d.bounding_box()
    s.pg.screenshot(path=str(OUT / (name + ".png")), clip={"x": 0 if breit else max(0, bb["x"] - pad), "y": max(0, bb["y"] - pad), "width": 1280 if breit else bb["width"] + 2 * pad,
                                                        "height": min(bb["height"] + 2 * pad, s.pg.viewport_size["height"] - max(0, bb["y"] - pad))})


@bild("64-wanderfuehrer-seite")
def _(pw, env, out):
    s = wf_seite(pw, env); b = buch_auf(s)
    reihe(b, 4).locator(".gfpl").click(); s.ruhe(1500)
    ablegen(s, "64-wanderfuehrer-seite"); s.close()


@bild("65-buchtouren-planen")
def _(pw, env, out):
    s = wf_seite(pw, env, hoehe=900); b = buch_auf(s)
    b.locator(".gfplm").click(); s.ruhe(900)
    dialog_bild(s, "65-buchtouren-planen", 30); s.close()


@bild("66-tournamen-angleichen")
def _(pw, env, out):
    s = wf_seite(pw, env, hoehe=1050)
    s.pg.click("#gfnames"); s.ruhe(3500)
    ablegen(s, "66-tournamen-angleichen"); s.close()


def wf_region_buecher(env):
    """Erfundene Beispielbücher ohne Ordner (nur Name und Start), damit „Nach Region ordnen“ etwas vorzuschlagen hat."""
    import sqlite3
    c = sqlite3.connect(str(env.tmp / "data" / "komoot_hub.sqlite"))
    if c.execute("SELECT 1 FROM guide_tours WHERE book='Wanderführer Menorca'").fetchone():
        return c.close()
    for i, (buch, lat, lng) in enumerate((("Wanderführer Teneriffa Nord", 28.35, -16.5), ("Wanderführer Gran Canaria", 27.95, -15.6), ("Wanderführer La Gomera", 28.1, -17.2),
                                          ("Wanderführer Mallorca Tramuntana", 39.75, 2.75), ("Wanderführer Menorca", 39.95, 4.1), ("Wanderführer Allgäu", 47.55, 10.3))):
        pts = [[round(lat + j * 0.0006, 5), round(lng + j * 0.0005, 5)] for j in range(40)]
        for k in range(2):
            c.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", (buch, f"0{k + 1} Beispielrunde {i + 1}", json.dumps(pts), 9.0 + k, 300 + 40 * k))
    c.commit(); c.close()


@bild("86-wf-nach-region")
def _(pw, env, out):
    wf_region_buecher(env)
    s = wf_seite(pw, env, hoehe=900)
    s.pg.locator("#gfreg").click(); s.ruhe(1500)
    dialog_bild(s, "86-wf-nach-region", 30); s.close()


@bild("87-wf-ordner-nach-region")
def _(pw, env, out):
    wf_region_buecher(env)
    s = wf_seite(pw, env, hoehe=1000)
    s.pg.locator("#gfreg").click(); s.ruhe(1200)
    s.pg.get_by_role("button", name="Ordnen", exact=True).click(); s.ruhe(2500)
    ablegen(s, "87-wf-ordner-nach-region"); s.close()


@bild("67-handy-wanderfuehrer")
def _(pw, env, out):
    s = wf_seite(pw, env, handy_=True, hoehe=844); b = buch_auf(s)
    s.pg.evaluate("window.scrollTo(0, document.querySelector('details.gfb[open]').getBoundingClientRect().top + scrollY - 70)"); s.ruhe(400)
    s.pg.screenshot(path=str(OUT / "67-handy-wanderfuehrer.png")); s.close()


@bild("68-handy-auswahlblatt")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("plan", 3500)
    s.pg.locator("select").filter(has_text="Hinterzarten").first.click(); s.ruhe(1000)
    s.pg.screenshot(path=str(OUT / "68-handy-auswahlblatt.png")); s.close()


def titisee_zeile(s, auf=True, versatz=140):
    z = s.pg.locator("button.trgb").filter(has=s.pg.locator("xpath=..")).filter(has_text="Titisee Rundweg").first
    if auf:
        z.click(); s.ruhe(700)
    y = s.pg.evaluate("(v) => { const e = [...document.querySelectorAll('button.trgb')].find(b => /Titisee Rundweg/.test(b.closest('div,a').textContent)); return e.getBoundingClientRect().top + scrollY - v; }", versatz)
    s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.ruhe(400)


@bild("69-tourenliste-buendel")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=1250); s.gehe("tours", 3000)
    titisee_zeile(s); s.pg.screenshot(path=str(OUT / "69-tourenliste-buendel.png")); s.close()


@bild("70-tourenliste-weitere")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=860); s.gehe("tours?y=2026", 3000)
    titisee_zeile(s, auf=False); s.pg.screenshot(path=str(OUT / "70-tourenliste-weitere.png")); s.close()


@bild("71-handy-buendel")
def _(pw, env, out):
    s = handy(pw, env); s.gehe("tours?y=2026", 3000)
    titisee_zeile(s, versatz=120); s.pg.screenshot(path=str(OUT / "71-handy-buendel.png")); s.close()


def wf_knopf(s, text):
    s.pg.get_by_role("button", name=text).first.click(); s.ruhe(1200)


@bild("72-wf-beschreibung")
def _(pw, env, out):
    s = wf_seite(pw, env, hoehe=1500); b = buch_auf(s)
    reihe(b, 0).locator(".gfbs").click(); s.ruhe(1500)
    y = s.pg.evaluate("() => document.querySelector('details.gfb[open]').getBoundingClientRect().top + scrollY - 70")
    s.pg.evaluate("(y) => window.scrollTo(0, y)", y); s.ruhe(500)
    s.pg.evaluate(ANONYM_JS); ablegen(s, "72-wf-beschreibung"); s.close()


@bild("73-wf-bewertung-notiz")
def _(pw, env, out):
    s = wf_seite(pw, env); b = buch_auf(s)
    reihe(b, 2).locator(".gfrm").click(); s.ruhe(500)
    s.pg.get_by_role("button", name="Bewertung und Notiz bearbeiten").click(); s.ruhe(1000)
    dialog_bild(s, "73-wf-bewertung-notiz", breit=False); s.close()


@bild("74-wf-eigener-wanderfuehrer")
def _(pw, env, out):
    s = wf_seite(pw, env, hoehe=1400)
    wf_knopf(s, "Eigenen Wanderführer anlegen")
    dialog_bild(s, "74-wf-eigener-wanderfuehrer", breit=False); s.close()


@bild("75-wf-einkehr")
def _(pw, env, out):
    s = wf_seite(pw, env)
    wf_knopf(s, "Einkehr")
    dialog_bild(s, "75-wf-einkehr", breit=False); s.close()


@bild("76-wf-vorschlaege")
def _(pw, env, out):
    s = wf_seite(pw, env)
    wf_knopf(s, "Vorschläge")
    dialog_bild(s, "76-wf-vorschlaege", breit=False); s.close()


@bild("77-wf-beschreibung-bearbeiten")
def _(pw, env, out):
    s = wf_seite(pw, env); b = buch_auf(s)
    reihe(b, 0).locator(".gfrm").click(); s.ruhe(500)
    s.pg.get_by_role("button", name="Beschreibung und Bilder bearbeiten").click(); s.ruhe(1000)
    dialog_bild(s, "77-wf-beschreibung-bearbeiten", breit=False); s.close()


def flug_seite(pw, env, handy_=False, hoehe=1300, ansicht="gelaende"):
    s = sitz(pw, env, handy=handy_, hoehe=hoehe)
    s.gehe("tour/flug1/flug", 3000)
    s.pg.wait_for_function("(a) => { const x = document.querySelector('#gsstage'); return !!x && x.dataset.ansicht === a; }", arg=ansicht, timeout=40000)
    s.ruhe(3000)
    return s


@bild("78-flug-tourseite")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900); s.gehe("tour/flug1", 3500)
    ablegen(s, "78-flug-tourseite", clip={"x": 0, "y": 0, "width": 1280, "height": 780}); s.close()


@bild("79-flug-kennzahlen-3d")
def _(pw, env, out):
    s = flug_seite(pw, env, hoehe=1500)
    ablegen(s, "79-flug-kennzahlen-3d", clip={"x": 0, "y": 0, "width": 1280, "height": 1300}); s.close()


@bild("80-flug-pilotensicht")
def _(pw, env, out):
    s = flug_seite(pw, env, hoehe=1500)
    s.pg.evaluate("window.scrollTo(0,0)")
    s.pg.select_option("#gscam", "pilot")
    s.pg.wait_for_function("() => window.GS_STAGE && window.GS_STAGE.getPilot && !!window.GS_STAGE.getPilot()", timeout=30000)
    s.ruhe(1500)
    s.pg.evaluate(ANONYM_JS); s.pg.screenshot(path=str(OUT / "80-flug-pilotensicht.png"), clip={"x": 0, "y": 0, "width": 1280, "height": 1300}); s.close()


@bild("81-handy-flug-tempo")
def _(pw, env, out):
    s = flug_seite(pw, env, handy_=True, hoehe=844)
    s.pg.evaluate("() => { document.querySelector('#gsstage').scrollIntoView({block: 'start'}); window.scrollBy(0, -60); }"); s.ruhe(1200)
    s.pg.screenshot(path=str(OUT / "81-handy-flug-tempo.png")); s.close()


@bild("82-flug-hoehenprofil-thermiken")
def _(pw, env, out):
    s = flug_seite(pw, env, hoehe=3000)
    y = s.pg.evaluate("() => { const h = [...document.querySelectorAll('h2, h3, summary, .hd')].find(e => /Höhenprofil/.test(e.textContent)); return h.getBoundingClientRect().top + scrollY - 30; }")
    ablegen(s, "82-flug-hoehenprofil-thermiken", voll=True, clip={"x": 0, "y": y, "width": 1280, "height": 1330}); s.close()


# ---- Ski, Tagesübersicht (Wandern/Rad), Gerätecheck, Flug-Kameras (3.107.0 bis 3.112.6): nur erfundene Spuren (seed_daten.py), Gelände aus tests/kachel_attrappe.py, Overpass nachgestellt ----
def _spur_von(env, tid):
    """Punkte (lat, lon, Höhe) der erfundenen Tour aus der gespeicherten GPX (Server der Handbuch-Umgebung)."""
    for pfad in ("ski-gpx", "flug-gpx"):
        try:
            t = urllib.request.urlopen(f"{env.url}/api/tours/{tid}/{pfad}", timeout=30).read().decode("utf-8")
        except Exception:
            continue
        pts = [(float(a), float(b), float(c)) for a, b, c in re.findall(r'<trkpt lat="([\d.-]+)" lon="([\d.-]+)">\s*<ele>([\d.-]+)</ele>', t)]
        if pts:
            return pts
    raise RuntimeError("Spur nicht lesbar: " + tid)


def _tour_id(env, name):
    return {t["name"]: t["id"] for t in env.get("/api/tours")}[name]


def gelaende_attrappe(s, pts):
    """Gelände passend zur Spur: Höhenkacheln und Bilder aus tests/kachel_attrappe.py (Modus „spur“); ersetzt die einfachen Kacheln der Sitzung."""
    sys.path.insert(0, str(REPO))
    from tests import kachel_attrappe as K
    os.environ["TMPDIR"] = tempfile.mkdtemp(prefix="mt-hb-gelaende-")          # eigener Zwischenspeicher je Szene
    K.spur(pts)

    def kachel(r):
        m = re.search(r"/tiles/(\w+)/(\d+)/(\d+)/(\d+)", r.request.url)
        if not m:
            return r.continue_()
        r.fulfill(status=200, body=K.png(m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))), content_type="image/png")
    s.pg.route(re.compile(r".*/tiles/\w+/\d+/\d+/\d+.*"), kachel)


def bis_buehne(s, tid, pfad, ok_selektor):
    p = s.pg
    p.evaluate("h => { location.hash = h; }", f"#/tour/{tid}/{pfad}")
    p.wait_for_selector(ok_selektor, timeout=60000)
    p.wait_for_function("() => { const g = document.querySelector('#gsstage'); return !!g && ['gelaende', 'einfach'].includes(g.dataset.ansicht); }", timeout=240000)
    p.wait_for_function("() => { const g = window.GS_STAGE; return !!g && (g.hasSurround === true || !!g.surroundError); }", timeout=240000)
    p.wait_for_function("() => { const g = window.GS_STAGE; return !!g && g.trackPoints > 20; }", timeout=60000)
    s.ruhe(1500)


def aufklappen(s):
    s.pg.evaluate("() => document.querySelectorAll('details.tls').forEach(d => d.open = true)"); s.ruhe(400)


def block(s, name, sel_von, sel_bis=None, pad=12):
    """Bild von der Seitenbreite vom Anfang des ersten bis zum Ende des zweiten Elements (oder nur des ersten)."""
    p = s.pg
    p.evaluate(ANONYM_JS)
    r = p.evaluate("""([a, b]) => { const A = document.querySelector(a), B = document.querySelector(b || a); A.scrollIntoView({block: 'start'}); window.scrollTo(0, 0);
        const ra = A.getBoundingClientRect(), rb = B.getBoundingClientRect(); return [ra.top + scrollY, rb.bottom + scrollY]; }""", [sel_von, sel_bis])
    p.evaluate("() => window.GS_STAGE && GS_STAGE.flugEnde && GS_STAGE.flugEnde()"); s.ruhe(500)
    p.screenshot(path=str(OUT / (name + ".png")), full_page=True, clip={"x": 0, "y": max(0, r[0] - pad), "width": 1280, "height": r[1] - r[0] + 2 * pad}); print("Bild", name, flush=True)


@bild("ski-bilder")
def _(pw, env, out):
    tid = _tour_id(env, "Skitag am Beispielhorn")
    s = sitz(pw, env, hoehe=1000)
    gelaende_attrappe(s, _spur_von(env, tid))
    zustand = {"ways": None}

    def osm(r):                                  # Overpass nachgestellt: erst nicht erreichbar (Server ohne Netz), dann erfundene Namen
        if zustand["ways"] is None:
            return r.continue_()
        r.fulfill(status=200, content_type="application/json", body=json.dumps({"v": 1, "quelle": "OpenStreetMap", "lizenz": "ODbL", "bbox": [0, 0, 1, 1], "ts": 1, "gespeichert": False, "ways": zustand["ways"]}))
    s.pg.route("**/api/tours/*/ski-pisten**", osm)
    try:
        s.gehe("tour/" + tid, 3000)
        s.pg.wait_for_selector("#skiein", timeout=30000)
        block(s, "ski-karte", "#skiein", pad=20)
        bis_buehne(s, tid, "ski", "#skifigs")
        aufklappen(s)
        zustand["ways"] = s.pg.evaluate("""() => { const A = SKI.A, g = x => A.fixes.slice(x.a, x.e + 1).filter((f, i) => i % 3 === 0).map(f => [f.lat + 6 / 111320, f.lon]);
          const namen = ['Sonnenhang', 'Talabfahrt Beispieltal', 'Musterrinne'], stufe = ['easy', 'intermediate', 'advanced'];
          const gruppe = A.abfahrten.map((a, i) => 'ABACBCABCA'.charCodeAt(i) - 65), seen = {}, res = [];
          A.abfahrten.forEach((a, i) => { const k = gruppe[i]; if (seen[k] === undefined) { seen[k] = 1; res.push({k: 'piste', id: 100 + k, n: namen[k], r: String(k + 1), d: stufe[k], g: g(a)}); } });
          const l = A.lifte.filter(x => !x.luecke)[0]; if (l) res.push({k: 'lift', id: 200, n: 'Beispielhorn-Bahn', a: 'gondola', g: g(l).map(q => [q[0] - 6 / 111320 + 5 / 111320, q[1]])});
          return res; }""")
        print("Abfahrten:", s.pg.evaluate("() => SKI.A.abfahrten.length"), "Lifte:", s.pg.evaluate("() => SKI.A.lifte.length"))
        s.pg.wait_for_selector("#skiosmneu", state="visible", timeout=60000); s.pg.click("#skiosmneu")
        s.pg.wait_for_function("() => /Zugeordnet/.test(document.getElementById('skiosmz').textContent)", timeout=60000)
        print("OSM:", s.pg.inner_text("#skiosmz").replace("\n", " "))
        s.ruhe(800)
        block(s, "ski-uebersicht", "#skifigs", "#gsstage", pad=16)
        block(s, "ski-schalter", "#skimodus", "#skiexp", pad=16)
        block(s, "ski-pisten", "#tls-skiab")
        s.pg.click("#skiab-2"); s.ruhe(2500)
        block(s, "ski-wertekarte", "#skikarte", pad=16)
        block(s, "ski-zeit", "#tls-skizeit")
        s.pg.locator("#skiexbtn").scroll_into_view_if_needed(); s.pg.click("#skiexbtn")
        s.pg.wait_for_selector("#skiexc[data-fertig]", state="attached", timeout=60000); s.ruhe(800)
        s.pg.screenshot(path=str(OUT / "ski-export.png")); print("Bild ski-export", flush=True)
        assert not s.fehler, s.fehler
        assert not s.fremd, s.fremd
    finally:
        s.close()


@bild("skitag-baustein")
def _(pw, env, out):
    """3.113.0: Baustein „Letzter Skitag“ auf der Übersicht (erfundener Skitag aus seed_daten.py, Datum Februar 2026; kein 3D, kein Netz)."""
    s = sitz(pw, env, webgl=False, hoehe=900)
    try:
        s.gehe("", 2000)
        s.pg.wait_for_selector("#tlw-skitag", state="attached", timeout=30000)
        s.pg.locator("#tlw-skitag").scroll_into_view_if_needed()
        s.pg.wait_for_selector("#tlw-skitag .sktfigs", timeout=60000); s.ruhe(800)
        s.pg.evaluate(ANONYM_JS)
        bb = s.pg.locator("#tlw-skitag").bounding_box(); y0 = s.pg.evaluate("window.scrollY")
        s.pg.evaluate("window.scrollTo(0,0)")
        s.pg.screenshot(path=str(OUT / "skitag-baustein.png"), full_page=True, clip={"x": max(0, bb["x"] - 12), "y": max(0, bb["y"] + y0 - 12), "width": bb["width"] + 24, "height": bb["height"] + 24})
        print("Bild skitag-baustein", flush=True)
        assert not s.fehler, s.fehler
        assert not s.fremd, s.fremd
    finally:
        s.close()


@bild("wandern-bilder")
def _(pw, env, out):
    tid = _tour_id(env, "Wanderung zum Musterjoch")
    s = sitz(pw, env, hoehe=1000)
    gelaende_attrappe(s, _spur_von(env, tid))
    try:
        s.pg.add_init_script("try{localStorage.setItem('waLook','sommer');}catch(e){}")
        s.gehe("tour/" + tid, 3000)
        s.pg.wait_for_selector("#waein", timeout=30000)
        block(s, "wandern-karte", "#waein", pad=20)
        bis_buehne(s, tid, "uebersicht", "#wafigs")
        aufklappen(s)
        print(s.pg.evaluate("() => [...document.querySelectorAll('#gsbody details.tls, #gsbody #waetl, #gsbody #wamodus')].map(e => e.tagName + '#' + e.id).join(' ')"))
        block(s, "wandern-uebersicht", "#wafigs", "#gsstage", pad=16)
        block(s, "wandern-etappen", "#tls-waet")
        s.pg.locator("#waetl button").nth(1).click(); s.ruhe(2500)
        block(s, "wandern-wertekarte", "#wakarte", pad=16)
        block(s, "wandern-profil", "#tls-waprof")
        assert not s.fehler, s.fehler
        assert not s.fremd, s.fremd
    finally:
        s.close()


@bild("flug-kameras")
def _(pw, env, out):
    """Flug-Seite mit den Kameras Kino und Vollbild (3.107.0)."""
    s = sitz(pw, env, hoehe=1500)
    gelaende_attrappe(s, _spur_von(env, "flug1"))
    try:
        s.gehe("tour/flug1/flug", 3000)
        s.pg.wait_for_function("() => { const x = document.querySelector('#gsstage'); return !!x && x.dataset.ansicht === 'gelaende'; }", timeout=60000)
        s.ruhe(3000)
        s.pg.select_option("#gscam", "cine"); s.ruhe(6000)
        s.pg.evaluate(ANONYM_JS); s.pg.screenshot(path=str(OUT / "flug-kino.png"), clip={"x": 0, "y": 0, "width": 1280, "height": 1450}); print("Bild flug-kino", flush=True)
        s.pg.select_option("#gscam", "orbit"); s.ruhe(800)
        s.pg.click("#gsfs"); s.ruhe(3500)
        s.pg.screenshot(path=str(OUT / "flug-vollbild.png")); print("Bild flug-vollbild", flush=True)
    finally:
        s.close()


@bild("geraetecheck-bilder")
def _(pw, env, out):
    s = sitz(pw, env, hoehe=900)
    try:
        s.pg.add_init_script("try{localStorage.setItem('mt_debug','1');}catch(e){}")
        s.gehe("admin?tab=allgemein", 2500)
        loc = s.pg.locator("#dbgsw"); loc.scroll_into_view_if_needed(); s.ruhe(300)
        s.pg.evaluate("() => document.querySelector('#dbgsw').closest('.panel').id = 'devpanel'")
        block(s, "geraetecheck-einstellung", "#devpanel", "#gcpanel", pad=16)
        s.gehe("geraetecheck", 1500)
        s.pg.evaluate("""() => { Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 }); Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });      // erfundenes, übliches Handy statt der Messwerte dieses Rechners
          for (const K of [WebGLRenderingContext, WebGL2RenderingContext]) { const g = K.prototype.getParameter; K.prototype.getParameter = function (n) { return n === 37446 ? 'Mali-G715 (Beispiel)' : n === 37445 ? 'ARM' : g.call(this, n); }; }
          window.GC_MESS = { dauerMs: 100, szene: async () => ({ abstaende: Array.from({ length: 120 }, (_, i) => 8.3 + (i % 17 === 0 ? 1.2 : 0)) }) };
}""")
        s.pg.click("#gcgo"); s.pg.wait_for_selector("#gcres .gczeile", timeout=60000); s.ruhe(800)
        s.pg.evaluate(ANONYM_JS)
        print(s.pg.inner_text("#gctext")[:600])
        ablegen(s, "geraetecheck-ergebnis", voll=True)
        assert not s.fehler, s.fehler
    finally:
        s.close()



def pflege(pw, env, name, zeile=None, hoehe=1500):
    s = sitz(pw, env, hoehe=hoehe); s.gehe("admin?tab=pflege", 3000)
    if zeile:
        s.pg.locator("button", has_text="Ansehen").nth(zeile_nr(zeile)).click(); s.ruhe(1500)
    s.pg.evaluate(ANONYM_JS)
    h = s.pg.evaluate("() => [...document.querySelectorAll('h2, h3')].find(e => e.textContent.trim() === 'Werkzeuge').getBoundingClientRect().top + scrollY - 24")
    ablegen(s, name, voll=True, clip={"x": 0, "y": 0, "width": 1280, "height": h})
    s.close()


def zeile_nr(zeile):
    return {"hoehe": 0, "namen": 2}[zeile]


@bild("83-verwaltung-datenpflege")
def _(pw, env, out): pflege(pw, env, "83-verwaltung-datenpflege")


@bild("84-datenpflege-hoehe")
def _(pw, env, out): pflege(pw, env, "84-datenpflege-hoehe", "hoehe")


@bild("85-datenpflege-namen")
def _(pw, env, out): pflege(pw, env, "85-datenpflege-namen", "namen")


@bild("10-menue-ansehen")
def _(pw, env, out): menue(pw, env, "10-menue-ansehen", "Ansehen")


@bild("11-menue-teilen")
def _(pw, env, out): menue(pw, env, "11-menue-teilen", "Teilen & Export")


@bild("12-menue-bearbeiten")
def _(pw, env, out): menue(pw, env, "12-menue-bearbeiten", "Bearbeiten", 1100)


@bild("86-planung-leeren")
def _(pw, env, out):
    """3.115.0: „Leeren“ fragt nach. Vier erfundene Punkte auf der künstlichen Karte (gerade Linien: Wegen folgen aus, damit kein Routing-Dienst gefragt wird), dann Leeren."""
    s = sitz(pw, env, hoehe=900)
    s.gehe("plan", 2500)
    s.pg.uncheck("#prt"); s.ruhe(300)
    bb = s.pg.locator("#pm").bounding_box()
    for fx, fy in ((.30, .62), (.42, .40), (.58, .46), (.70, .24)):
        s.pg.mouse.click(bb["x"] + bb["width"] * fx, bb["y"] + bb["height"] * fy); s.ruhe(500)
    s.pg.fill("#pn", "Beispielrunde"); s.ruhe(300)
    s.pg.click("#pclr"); s.ruhe(700)
    ablegen(s, "86-planung-leeren"); s.close()


def _pk_zurueck(env):
    """Alles aus „Zuletzt gelöscht“ wieder herstellen, damit spätere Bilder dieselben Touren sehen."""
    ids = [t["id"] for t in env.get("/api/papierkorb")["touren"]]
    if ids:
        env.post("/api/papierkorb/wiederherstellen", {"ids": ids})


@bild("88-tour-geloescht")
def _(pw, env, out):
    """3.120.0: Meldung „Tour gelöscht · Rückgängig“ nach dem Löschen (Tour bearbeiten → Löschen … → Löschen)."""
    s, t = tour_seite(pw, env, 560)
    try:
        s.pg.get_by_role("button", name="Bearbeiten", exact=True).click(); s.ruhe(500)
        s.pg.locator('[data-e="edel"]').click(); s.ruhe(600)
        if s.pg.locator("#dok").count():                # Komoot-Tour: eigener Dialog; lokale Tour: einfache Rückfrage
            s.pg.locator("#dok").click()
        else:
            s.pg.get_by_role("button", name="Löschen", exact=True).last.click()
        s.ruhe(1800)
        assert s.pg.locator("#mttoast").is_visible()
        ablegen(s, "88-tour-geloescht")
        assert not s.fehler, s.fehler
    finally:
        s.close()
        _pk_zurueck(env)


@bild("89-zuletzt-geloescht")
def _(pw, env, out):
    """3.120.0: Karte „Zuletzt gelöscht“ (Verwaltung → Sicherung & Zugang) mit vier erfundenen Touren, verschieden alt."""
    namen = ["Feldberg Gipfeltour", "Wutachschlucht", "Dolomiten Tag 3 Rosengarten – Sella", "Schauinsland Aufstieg"]
    alle = {t["name"]: t["id"] for t in env.get("/api/tours")}
    ids = [alle[n] for n in namen if n in alle][:4]
    assert len(ids) >= 3, ids
    env.post("/api/papierkorb/ablegen", {"ids": ids})
    import sqlite3
    db = next((env.tmp / "data").glob("*.sqlite"))
    c = sqlite3.connect(str(db))
    for i, tid in enumerate(ids):
        c.execute("UPDATE papierkorb SET ts = ts - ? WHERE id = ?", (86400 * (0, 3, 11, 24)[i], tid))
    c.commit(); c.close()
    s = sitz(pw, env, hoehe=950)
    try:
        s.gehe("admin?tab=sicher", 2500)
        s.pg.wait_for_selector("#pkl", timeout=10000)
        streifen(s, "89-zuletzt-geloescht", s.pg.locator("#pkp"))
        assert not s.fehler, s.fehler
    finally:
        s.close()
        _pk_zurueck(env)


if __name__ == "__main__":
    sys.exit(hauptprogramm(sys.argv))
