"""3.120.1 – 3D-Gelände mit Linienfehler im Höhenmodell (Browser, Chromium mit WebGL; Tagesübersicht einer Wanderung): künstliche Terrarium-Kacheln (tests/dem_fehler.py: Hang, Rebterrassen,
eben Rheinfläche) mit einer Stufe von 60 m entlang einer Pixelspalte mitten in der Kachel, einer Stufe entlang einer Zeile und einer Rippe von einem Pixel. Ohne die Linienprüfung (Datei gesperrt)
springt das Gelände dort, mit ihr nicht. Ab 3.121.0 gibt es den Knopf „Diagnose“ nicht mehr; der Bericht wird im Test aus den Messwerten der Prüfung (GS_STAGE.getDiag) gebildet. Mit TS_SHOTS=<Ordner> entstehen Bilder."""
import os
import re

import pytest

from tests import dem_fehler as D
from tests.helpers_ui import quiet
from tests.test_gleitschirm_3105_ui import NO_WEBGL, pw, webgl  # noqa: F401
from tests.test_wander_3112_ui import _bereit, _seite_w, _zu, app  # noqa: F401,E402

SHOTS = os.environ.get("TS_SHOTS")


def bericht(pg):
    """Text der Gelände-Prüfung aus den Messwerten des Gitters (ohne Oberfläche; früher der Knopf „Diagnose“)."""
    return pg.evaluate("""() => { const g = GS_STAGE, netze = [];
      for (const n of ['innen', 'aussen']) { const d = g.getDiag(n); if (!d) continue;
        if (!d.nachher && d.feld) d.nachher = GsDemDiag.linien(d.feld.eh, d.feld.W, d.feld.H, {T: 256, korrigieren: false});
        netze.push(Object.assign({name: n}, d, {feld: null, zeilen: []})); }
      return GsDemDiag.bericht({version: SL_APPV, gpu: 'test', netze}); }""")


def _lauf(pw, app, fehler, ohne_pruefung=False, scan=None, s=60.0, lang="de", shot=None):
    """Seite mit Fehlerkacheln laden; liefert (Höhenprofil entlang scan, Diagnosetext, Fehler der Seite)."""
    def vorher(pg):
        def h(r):
            m = re.search(r"/tiles/dem/(\d+)/(\d+)/(\d+)", r.request.url)
            r.fulfill(status=200, body=D.kachel(*map(int, m.groups()), fehler=fehler, s=s), content_type="image/png")
        pg.route("**/tiles/dem/**", h)
        if ohne_pruefung:
            pg.route("**/js/70-gelaende-diagnose.js*", lambda r: r.fulfill(status=200, body="", content_type="application/javascript"))
    pg = _seite_w(pw, app, "w1", attrappe=True, vorher=vorher, lang=lang)
    try:
        _bereit(pg, "gelaende")
        prof = pg.evaluate("""([a, b, fest, achse]) => { const g = GS_STAGE, o = [];
          for (let t = a; t <= b; t += 2) { o.push(achse === 'x' ? g.groundAt(t, fest) : g.groundAt(fest, t)); } return o; }""", scan)
        txt = None
        if not ohne_pruefung:
            txt = bericht(pg)
        if shot and SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            quiet(pg, 500)
            pg.locator("#gs3d").screenshot(path=os.path.join(SHOTS, shot))
        return prof, txt, list(pg.errors)
    finally:
        _zu(pg)


def _wege():
    """Weltkoordinaten (Meter ab dem ersten Fix) der Fehlerlinien und der Messzeilen; Fixture w1 beginnt bei 47,5 N / 11,8 E."""
    import math
    ky = 111320.0
    kx = 111320.0 * math.cos(math.radians(47.5))
    x_lin = (D.LON0 - 11.800008) * kx + 350.0
    y_rhein = (D.LAT0 - 47.499997) * ky - 1500.0          # 1,5 km südlich der Mitte: ebene Rheinfläche
    y_lin = (D.LAT0 - 47.499997) * ky + 200.0
    x_mitte = (D.LON0 - 11.800008) * kx
    return x_lin, y_rhein, y_lin, x_mitte


def _metrik(prof, sauber):
    d = [abs((prof[i + 1] - prof[i]) - (sauber[i + 1] - sauber[i])) for i in range(len(prof) - 1) if None not in (prof[i], prof[i + 1], sauber[i], sauber[i + 1])]
    assert len(d) > 30, len(d)
    return max(d)


def test_linienfehler_im_hoehenmodell_ohne_und_mit_pruefung(pw, app, webgl):
    xl, yr, yl, xm = _wege()
    sx = [xl - 100, xl + 100, yr, "x"]                       # quer über die Spalte, auf der ebenen Rheinfläche
    sauber, txt0, err0 = _lauf(pw, app, None, scan=sx, shot="linie-sauber.png")
    alt, _, e1 = _lauf(pw, app, "quelle", ohne_pruefung=True, scan=sx, shot="linie-quelle-alt.png")
    neu, txt, e2 = _lauf(pw, app, "quelle", scan=sx, shot="linie-quelle-neu.png")
    m_alt, m_neu = _metrik(alt, sauber), _metrik(neu, sauber)
    assert m_alt > 2.0, (m_alt, "ohne Prüfung muss die Stufe im Gelände stehen (Reproduktion)")
    assert m_neu < 0.5 * m_alt and m_neu < 1.2, (m_alt, m_neu)
    assert err0 == [] and e1 == [] and e2 == []
    # Diagnose: sauber 0 Linien, Fehlerfall ≥ 1 Linie vorher und 0 nachher
    assert "Gelände-Diagnose · 3.129.0" in txt and re.search(r"Stufe 1[34],", txt) and "Linienartefakte: 1 gefunden, 0 nach der Korrektur" in txt, txt
    assert "stufe Spalte" in txt and "60 m" in txt and "mitten in der Kachel" in txt, txt
    assert "Linienartefakte: 0 gefunden" in txt0, txt0
    assert "lat=" not in txt.lower() and "lon=" not in txt.lower() and "koordinat" not in txt.lower()


@pytest.mark.parametrize("fehler,achse", [("zeile", "y"), ("rippe", "x")])
def test_zeile_und_rippe(pw, app, webgl, fehler, achse):
    xl, yr, yl, xm = _wege()
    sc = [yl - 100, yl + 100, xm - 800, "y"] if achse == "y" else [xl - 100, xl + 100, yl + 1500, "x"]
    sauber, _, _ = _lauf(pw, app, None, scan=sc)
    mit, txt, err = _lauf(pw, app, fehler, scan=sc, s=40.0)
    assert _metrik(mit, sauber) < 1.2, (fehler, _metrik(mit, sauber))
    if fehler == "rippe":                                   # ab 3.120.2 ersetzt die Prüfung dünner Strukturen die Rippe schon vor der Linienerkennung
        assert re.search(r"Dünne Gräben/Rippen .*: [1-9]\d* ersetzt", txt), txt
    else:
        assert ("Linienartefakte: 1 gefunden" in txt) or ("Linienartefakte: 2 gefunden" in txt), txt
    assert err == []


def test_kein_diagnose_und_gitterknopf_mehr(pw, app, webgl):
    pg = _seite_w(pw, app, "w1", attrappe=True)
    try:
        _bereit(pg, "gelaende")
        assert pg.locator("#gsdiag, #gsgitter").count() == 0
        assert pg.evaluate("() => typeof GS_STAGE.diagnose + typeof GS_STAGE.setGitter") == "undefinedundefined"
        assert pg.errors == []
    finally:
        _zu(pg)


def test_ohne_webgl_kein_diagnoseknopf(pw, app):
    pg = _seite_w(pw, app, "w1", init=NO_WEBGL)
    try:
        pg.wait_for_selector("#gsmsg", state="attached", timeout=60000)
        assert pg.locator("#gsdiag, #gsgitter").count() == 0 and pg.errors == []
    finally:
        _zu(pg)
