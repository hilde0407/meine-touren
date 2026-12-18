"""3.120.3 – kleine Mängel (Browser, Chromium): (1) Höhenprofil: die Beschriftung der Höhenachse ab 1000 m wird nicht abgeschnitten; (2) Suchfeld und „Statistik“ in der Kopfzeile bei 1280 px überlappen nicht;
(3) auf der Flug-Seite überdeckt der Pfeil der Karte nicht die Zahl der Fotos; (4) Jahresrückblick: Touren ohne Foto zeigen keinen leeren Bildrahmen. Mit TS_SHOTS=<Ordner> entstehen Bilder."""
import os
import socket
import subprocess
import sys

import pytest

from tests.helpers_ui import T, quiet, browser_zu
from tests.test_gleitschirm_3105_ui import LAUNCH, ROOT, SEED, _page, _wait, pw  # noqa: F401

EXTRA = r"""
import math, os
from PIL import Image, ImageDraw
def lauf(n, h0, h1):
    return [(47.0 + 0.0009 * i, 11.0 + 0.0006 * i, h0 + (h1 - h0) * i / (n - 1) + 40 * math.sin(i / 6.0), (i * 20) * 1000) for i in range(n)]
tour("hoch1", "Gipfeltour über 1000 m", "hike", pts=lauf(120, 1100, 2350))
tour("tief1", "Talweg unter 1000 m", "hike", pts=lauf(120, 300, 820))
tour("foto1", "Flug mit Fotos", "hike", pts=lauf(60, 400, 700))
pd = %(photos)r
os.makedirs(pd, exist_ok=True)
for i in range(5):
    im = Image.new("RGB", (600, 400), ["#2f6f5f", "#3b6f9f", "#7a5f3f", "#4a7a4a", "#8a4f6f"][i])
    ImageDraw.Draw(im).ellipse((420, 40, 520, 140), fill="#fff3b0")
    f = os.path.join(pd, "m%%d.jpg" %% i)
    im.save(f, "JPEG", quality=80)
    db.execute("INSERT INTO photos(path,mtime,size,taken_ts,tour_id,dated) VALUES(?,?,?,?,?,1)", (f, 1.0, 1000, now + 60 * (i + 1), "tief1"))
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("m3203")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    code = SEED % {"root": str(ROOT), "data": str(data)} + EXTRA % {"photos": str(tmp / "pics")}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    pr = subprocess.Popen([sys.executable, "-u", str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield {"url": url}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


SHOTS = os.environ.get("TS_SHOTS")


def shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name), full_page=True)


def test_hoehenprofil_beschriftung_ab_1000_m_nicht_abgeschnitten(pw, app):
    pg = _page(pw, app, "hoch1", "", width=1280)
    try:
        pg.wait_for_selector("#psvg", timeout=T)
        quiet(pg, 600)
        shot(pg, "m1-profil.png")
        r = pg.evaluate("""() => [...document.querySelectorAll('#psvg text')].map(t => { const b = t.getBBox(); return [t.textContent, b.x, b.x + b.width]; })""")
        achse = [t for t in r if t[0].endswith(" m")]
        assert len(achse) == 3 and all(t[0].startswith("1.") or t[0].startswith("2.") for t in achse), achse
        assert all(t[1] >= 0 for t in achse), achse                         # früher: „.412 m“, die Tausenderstelle lag links außerhalb
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_kopfzeile_suchfeld_ueberlappt_statistik_nicht(pw, app):
    for name in ("Volker Mustermann", "Volker Mustermann-Schmidt-Hohenlohe"):
        pg = _page(pw, app, "hoch1", "", width=1280)
        try:
            pg.wait_for_selector("#psvg", timeout=T)
            pg.evaluate("(n) => { document.querySelector('.umenu .un').textContent = n; }", name)
            quiet(pg, 300)
            shot(pg, "m2-kopf.png")
            r = pg.evaluate("""() => ({a: [...document.querySelectorAll('nav a')].pop().getBoundingClientRect().right, g: document.querySelector('#gs').getBoundingClientRect().left,
              sw: document.documentElement.scrollWidth, iw: window.innerWidth})""")
            assert r["a"] <= r["g"] and r["sw"] <= r["iw"] + 1, (name, r)
        finally:
            browser_zu(pg)


def test_buendelzeile_pfeil_ueberdeckt_fotos_nicht(pw, app):
    for w in (390, 1280):
        pg = _page(pw, app, "f1", "", width=w)
        try:
            pg.goto(app["url"] + "/#/tours")
            pg.wait_for_selector("button.trgb .trgc", timeout=T)
            quiet(pg, 800)
            shot(pg, f"m3-buendel-{w}.png")
            r = pg.evaluate("""() => { const b = [...document.querySelectorAll('button.trgb')].find(x => /Fotos/.test(x.textContent)); const c = b.querySelector('.trgc').getBoundingClientRect();
              return {chev: c.left, meta: Math.max(...[...b.querySelectorAll('.s > span')].map(e => e.getBoundingClientRect().right))}; }""")
            assert r["meta"] <= r["chev"], (w, r)
        finally:
            browser_zu(pg)


def test_jahresrueckblick_touren_ohne_foto_ohne_leeren_rahmen(pw, app):
    pg = _page(pw, app, "f1", "", width=1280)
    try:
        pg.goto(app["url"] + "/#/recap/2026")                                 # direkt geöffnet: die Strecken sind noch nicht geladen
        pg.wait_for_selector(".recap .tl .tr", timeout=T)
        pg.wait_for_function("() => [...document.querySelectorAll('.recap .tl .trp.trr')].length > 0 && [...document.querySelectorAll('.recap .tl .trp.trr')].every(e => e.querySelector('svg.mini path'))", timeout=T)
        shot(pg, "m4-recap.png")
        assert pg.errors == []
    finally:
        browser_zu(pg)
