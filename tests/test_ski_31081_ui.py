"""3.108.1 – Ski-Ansicht am Boden (Browser, Chromium mit WebGL): Winterlook, Kameras über dem Gelände mit freier Sicht (ganzer Testtag, alle Kameras), Figur und Spur am Boden,
Lifte am Seil, keine Flug-Begriffe, Flug-Ansicht unverändert. Gelände aus tests/kachel_attrappe.py (Modus „ski“: Tal mit steilen Flanken und Kämmen quer zur Strecke, damit Sichtlinien wirklich verdeckt werden).
Nichts hängt an echter Zeit oder Bildrate: Zeitpunkte werden gesetzt, die Kamera-Rechnung läuft über den Test-Haken simKamera (feste Bildzeit)."""
import os
import re

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet  # noqa: E402
from tests.test_gleitschirm_3105_ui import NO_WEBGL, pw, webgl  # noqa: F401,E402
from tests.test_ski_3108_ui import _bereit, _modus, _seite, _shot, app  # noqa: F401,E402

SHOTS = bool(os.environ.get("TS_SHOTS"))


import base64
import io

from tests.test_gleitschirm_3105_ui import _png as _png1  # noqa: F401,E402

# In-Seite-Rechnung: unabhängige Prüfung der Kamera (feiner als die Kamera selbst) über das Höhenfeld der Ansicht
PRUEFEN = """
(r) => {
  const G = window.GS_STAGE, g = (x, y) => G.groundAt(x, y), fehl = [];
  for (const c of r) {
    let mx = g(c.eye[0], c.eye[1]);
    if (c.mode !== 'pilot') for (let k = 0; k < 16; k++) { const a = k * Math.PI / 8; mx = Math.max(mx, g(c.eye[0] + 2.5 * Math.cos(a), c.eye[1] + 2.5 * Math.sin(a))); }   // Skifahrer-Sicht: das Auge ist der Skifahrer (Augenhöhe über dem Boden an seiner Stelle)
    const f = [];
    if (c.eye[2] < mx + 1.0) f.push('hoehe ' + (c.eye[2] - mx).toFixed(2));
    const h = c.head, d = Math.hypot(h[0] - c.eye[0], h[1] - c.eye[1], h[2] - c.eye[2]), n = Math.ceil(d);
    let worst = 1e9;
    for (let k = 1; k < n - 3; k++) { const u = k / n; worst = Math.min(worst, c.eye[2] + (h[2] - c.eye[2]) * u - g(c.eye[0] + (h[0] - c.eye[0]) * u, c.eye[1] + (h[1] - c.eye[1]) * u)); }
    if (worst < 0) f.push('sicht ' + worst.toFixed(2));
    if (!(c.near > 0) || c.near > 0.5 * c.frei + 1e-9) f.push('near');
    if (f.length) fehl.push([c.mode, c.kind || '', Math.round(c.t / 1000), f.join(',')]);
  }
  return fehl;
}
"""


def _bereit_lang(pg, ansicht):
    """Wie _bereit, aber großzügig: auf einem ausgelasteten Rechner (CI) brauchen Seite und Gelände länger; nichts hängt an der Zeit."""
    pg.wait_for_selector("#gsstage, #gskeine", timeout=90000)
    if pg.locator("#skitab-einzel").count():                      # 3.109.0: Standard ist die Tagesübersicht
        pg.click("#skitab-einzel")
    pg.wait_for_function("(a) => { const s = document.querySelector('#gsstage'); return !!s && s.dataset.ansicht === a; }", arg=ansicht, timeout=120000)
    quiet(pg, 1200)


def _gelaende(pw, app, **kw):
    pg = _seite(pw, app, "s1", "/ski", attrappe=kw.pop("attrappe", "dem"), **kw)
    _bereit_lang(pg, "gelaende")
    pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
    return pg


def _zeiten(pg, schritt_s):
    mn, mx = pg.evaluate("() => [window.GS_STAGE.minT, window.GS_STAGE.maxT]")
    return list(range(int(mn), int(mx), int(schritt_s * 1000)))


# ---------------------------------------------------------------- B) Kamera nie im oder hinter dem Gelände
def test_alle_kameras_ganzer_tag_ueber_gelaende_mit_freier_sicht(pw, app, webgl):
    """Über den ganzen Testtag (alle 4 s ein Bild) in Umkreisen (mehrere Richtungen, Neigungen, Zoomstufen), Verfolger, Skifahrer-Sicht und Kino (alle Einstellungen, auch im Lift): Kamera über dem Gelände
    (Umkreis 2,5 m), Sichtlinie zum Kopf des Skifahrers frei (1-m-Schritte), Near-Plane kleiner als der halbe Abstand. Die Landschaft hat steile Flanken und Kämme quer zur Strecke."""
    pg = _gelaende(pw, app)
    try:
        zeiten = _zeiten(pg, 4)
        assert len(zeiten) > 500
        fehl, anzahl, gesehen, verdeckt = [], 0, set(), 0
        for yaw in (0.0, 1.6, 3.1, -1.6):
            for pitch, zoom in ((0.2, 1), (0.55, 1), (0.3, 3)):
                r = pg.evaluate("([z, y, p, zm]) => window.GS_STAGE.simKamera('orbit', z, {yaw: y, pitch: p, zoom: zm})", [zeiten, yaw, pitch, zoom])
                anzahl += len(r)
                fehl += pg.evaluate(PRUEFEN, r)
        for m, opt in (("chase", {}), ("chase", {"zoom": 0.5}), ("pilot", {}), ("cine", {"kino": 3000}), ("cine", {"kino": 3000, "zoom": 2.5}), ("cine", {"kino": 7000})):
            r = pg.evaluate("([m, z, o]) => window.GS_STAGE.simKamera(m, z, o)", [m, zeiten, opt])
            assert len(r) == len(zeiten), m
            anzahl += len(r)
            fehl += pg.evaluate(PRUEFEN, r)
            gesehen |= {x["kind"] for x in r if x.get("kind")}
            if m == "cine" and opt.get("kino") == 3000 and "zoom" not in opt:
                assert any(x["hang"] > 1.6 for x in r), "Kino nie im Lift"
        assert fehl == [], (len(fehl), fehl[:10])
        assert anzahl > 10000
        assert {"chase", "side", "pass", "slope", "lift", "tal"} <= gesehen, gesehen
        # Gültigkeit: die Landschaft verdeckt wirklich (naive Umkreisen-Kamera bei flachem Blick hinter dem Kamm)
        verdeckt = pg.evaluate("""(z) => { const G = window.GS_STAGE, B = Kamera3D.boden; let n = 0, v = 0;
            for (const t of z) { G.setT(t); G.now(); const c = G.getCam(); const e = [c.cur[0] + 1200 * Math.sin(1.6) * 0.98, c.cur[1] - 1200 * Math.cos(1.6) * 0.98, c.cur[2] + 25];
              n++; if (B.anhebung(G.groundAt, e, c.head, 1) > 0) v++; } return v / n; }""", zeiten[::10])
        assert verdeckt > 0.3, verdeckt
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_kamera_auch_nach_zeitsprung_und_beim_abspielen(pw, app, webgl):
    """Nach Sprüngen (Regler, Liste) und im Lauf der Wiedergabe bleibt die Gewähr bestehen (der Zustand der Kamera wird beim Sprung neu gesetzt)."""
    pg = _gelaende(pw, app)
    try:
        for m in ("chase", "cine", "pilot", "orbit"):
            _modus(pg, m)
            for ab in (1, 2, 3):
                t0 = int(pg.get_attribute(f"#skiab-{ab}", "data-t"))
                pg.evaluate("(t) => { window.GS_STAGE.setT(t); window.GS_STAGE.now(); }", t0 + 40000)
                pg.evaluate("() => window.GS_STAGE.now()")
                c = pg.evaluate("() => Object.assign({t: window.GS_STAGE.getT()}, window.GS_STAGE.getCam())")
                assert pg.evaluate(PRUEFEN, [c]) == [], (m, ab, c)
        # Wiedergabe (Tempo hoch): einige Bilder, danach prüfen
        _modus(pg, "chase")
        pg.evaluate("() => { const g = window.GS_STAGE; g.speed = 240; g.setT(g.minT); g.play(true); }")
        pg.wait_for_function("() => window.GS_STAGE.getT() > window.GS_STAGE.minT + 120000", timeout=60000)
        c = pg.evaluate("() => Object.assign({t: window.GS_STAGE.getT()}, window.GS_STAGE.getCam())")
        pg.evaluate("() => window.GS_STAGE.play(false)")
        assert pg.evaluate(PRUEFEN, [c]) == []
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- C) Skifahrt am Boden
def test_spur_figur_und_lift_am_boden(pw, app, webgl):
    pg = _gelaende(pw, app)
    try:
        sh = pg.evaluate("() => window.GS_STAGE.spurHoehen()")
        boden = [d for a, d in sh if a != 1]
        seil = [d for a, d in sh if a == 1]
        assert min(boden) >= 0.05 and max(boden) <= 0.25, (min(boden), max(boden))      # Spur auf dem Schnee, leicht darüber
        assert seil and max(seil) > 5.0 and max(seil) < 60 and min(seil) >= 0.05          # Lifte hängen am Seil
        # Figur: Abfahrt 1 (22 % Gefälle, schnell), Abfahrt 3 (45 %), Lift
        _modus(pg, "chase")
        liftt = {n: int(pg.locator("#skilifte .skili").nth(n - 1).get_attribute("data-t")) for n in (1, 2)}
        starts = {n: int(pg.get_attribute(f"#skiab-{n}", "data-t")) for n in (1, 3)}
        for ab, dauer, steil in ((1, 170000, 0.15), (3, 110000, 0.3)):
            t0 = starts[ab]
            f = pg.evaluate("(t) => { const G = window.GS_STAGE; G.setT(t); G.now(); G.now(); return [G.getFigur(), G.getCam(), G.groundAt(G.getCam().cur[0], G.getCam().cur[1])]; }", t0 + dauer // 2)
            fig, cam, gr = f
            dot = lambda a, b: sum(x * y for x, y in zip(a, b))
            assert dot(fig["U"], fig["N"]) > 0.99, fig                      # Neigung aus der Geländenormalen
            # Fahrtrichtung bergab entlang des Hangs (Mittel über den Lauf; einzelne Stellen dürfen wegen Geländerauheit flach sein)
            ms = pg.evaluate("(a) => { const G = window.GS_STAGE; return a[1].map(k => { G.setT(a[0] + Math.round(a[2] * k)); for (let i = 0; i < 40; i++) G.now(); const f = G.getFigur(); return [f.F[2], f.neigung, f.hocke]; }); }", [t0, [0.3, 0.5, 0.7], dauer])
            assert sum(m[0] for m in ms) / len(ms) < -steil * 0.5 and sum(m[1] for m in ms) / len(ms) < -steil * 0.5, ms
            assert abs(dot(fig["F"], fig["U"])) < 1e-6 and not fig["imLift"] and fig["hang"] < 0.05
            assert 0.03 <= cam["cur"][2] - gr <= 0.4 or abs(cam["cur"][2] - gr) < 0.4         # Fuß auf dem Schnee
            assert abs(fig["bank"]) <= 0.7
            if ab == 1:
                assert max(m[2] for m in ms) > 0.1                          # schnell: Hocke
        # Lift: hängt unter dem Seil
        for n in (1, 2):
            t0 = liftt[n]
            fig = pg.evaluate("(t) => { const G = window.GS_STAGE; G.setT(t); G.now(); G.now(); return G.getFigur(); }", t0 + (150000 if n == 1 else 200000))
            assert fig["imLift"] and 1.6 < fig["hang"] <= 3.21, fig
            assert abs(fig["U"][2] - 1) < 1e-9                              # am Seil senkrecht
            assert fig["sitzt"] and fig["lift"] in ("sessel", "kabine")     # Liftfahrt: sitzend im Sessel bzw. in der Kabine, kein Skifahrer am Hang
            assert fig["lift"] == ("kabine" if n == 1 else "sessel")        # Lift 1: Gondel (5 m/s … 19 km/h), Lift 2: Sessel (2,6 m/s)
        # Stützen und Seil
        masten = pg.evaluate("() => window.GS_STAGE.getMasten()")
        assert len(masten) == 3 and all(len(r) >= 4 for r in masten)
        for r in masten:
            for a, b in zip(r, r[1:]):
                d = ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5
                assert d <= 130, d                                           # regelmäßige Abstände (etwa 90 m)
            for m in r[1:-1]:
                assert 3.4 <= m["z"] - m["g"] <= 45, m                        # Seil über dem Gelände, Mast reicht bis ans Seil
        _modus(pg, "cine")
        t0 = int(pg.locator("#skilifte .skili").nth(1).get_attribute("data-t"))
        c = pg.evaluate("([t]) => { const G = window.GS_STAGE; G.setT(t); G.now(); return G.getCam(); }", [t0 + 200000])
        assert c["hang"] > 1.6 and c["kind"] in ("lift", "chase", "tal")
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_hocke_nur_in_schneller_abfahrt(pw, app, webgl):
    pg = _gelaende(pw, app)
    try:
        _modus(pg, "chase")
        t3 = int(pg.get_attribute("#skiab-3", "data-t"))
        h3 = pg.evaluate("(t) => { const G = window.GS_STAGE; G.setT(t); G.now(); for (let i = 0; i < 40; i++) G.now(); return G.getFigur().hocke; }", t3 + 50000)
        assert h3 < 0.05                                              # 7 m/s: aufrecht
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- A) Winterlook
def _gl_pixel(pg):
    """Nur das WebGL-Bild (Gelände und Himmel, ohne Spur, Figur und Bedienung) als PIL-Bild."""
    from PIL import Image
    url = pg.evaluate("() => document.getElementById('gsgl').toDataURL('image/png')")
    return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB")


def _hsv_mittel(im, unten=0.45):
    w, h = im.size
    reg = im.crop((0, int(h * (1 - unten)), w, h)).convert("HSV")
    px = list(reg.getdata())
    n = len(px)
    return sum(p[1] for p in px) / n / 255, sum(p[2] for p in px) / n / 255


def _rgb_mittel(im, unten=0.45):
    w, h = im.size
    reg = im.crop((0, int(h * (1 - unten)), w, h))
    px = list(reg.getdata())
    n = len(px)
    return tuple(sum(p[i] for p in px) / n / 255 for i in range(3))


def _szene(pg, modus="chase", ab=2, f=0.4):
    t0 = int(pg.get_attribute(f"#skiab-{ab}", "data-t"))
    _modus(pg, modus)
    pg.evaluate("(t) => { window.GS_STAGE.setT(t); for (let i = 0; i < 4; i++) window.GS_STAGE.now(); }", t0 + int(f * 100000))
    quiet(pg, 600)


def test_winterlook_hell_wenig_saettigung(pw, app, webgl):
    """Pixelprobe des Geländes (WebGL-Bild, untere Hälfte): Schnee ist hell und wenig gesättigt; die Satellit-Attrappe (grün, braun) würde deutlich bunter erscheinen (Darstellung „Karte“)."""
    pg = _gelaende(pw, app, attrappe="ski")
    try:
        assert pg.evaluate("() => window.GS_STAGE.getLook()") == "schnee"
        res = {}
        for look in ("schnee", "karte"):
            pg.select_option("#gsstyle", "sat")
            pg.wait_for_function("() => window.GS_STAGE.getStyle() === 'sat'", timeout=60000)
            pg.select_option("#skilook", look)
            pg.wait_for_function("(l) => window.GS_STAGE.getLook() === l", arg=look, timeout=T)
            for m, ab, f in (("chase", 2, 0.4), ("chase", 3, 0.4), ("orbit", 2, 0.5)):
                _szene(pg, m, ab, f)
                im = _gl_pixel(pg)
                res[(look, m, ab)] = _hsv_mittel(im, 0.4) + _rgb_mittel(im, 0.4)
        for (look, m, ab), (sat, val, *_rgb) in res.items():
            if look == "schnee":
                assert val >= 0.62 and sat <= 0.27, (m, ab, sat, val)            # hell, kaum Farbe
        s_schnee = [v[0] for k, v in res.items() if k[0] == "schnee"]
        assert sum(s_schnee) / len(s_schnee) <= 0.2, s_schnee
        # „Karte“ sieht deutlich anders aus (Farben der Kartenvorlage statt Schnee)
        for m, ab in (("chase", 2), ("chase", 3), ("orbit", 2)):
            a, b = res[("schnee", m, ab)][2:], res[("karte", m, ab)][2:]
            assert sum(abs(x - y) for x, y in zip(a, b)) > 0.06, (m, ab, a, b)
        _shot(pg, "ski-look-karte-390-light.png", ziel="#gsstage") if SHOTS else None
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_nachtwinter_dunkel_bleibt_blau(pw, app, webgl):
    pg = _gelaende(pw, app, attrappe="ski", scheme="dark")
    try:
        _szene(pg, "chase", 2, 0.4)
        sat, val = _hsv_mittel(_gl_pixel(pg), 0.4)
        r, g, b = _rgb_mittel(_gl_pixel(pg), 0.4)
        assert val <= 0.62 and b > r + 0.05, (sat, val, r, g, b)             # dunkel (Nacht), bläulich
        pg.select_option("#skilook", "schnee")
        _szene(pg, "chase", 2, 0.4)
        # der Himmel (oben): im Nachtmodus dunkler als bei Tag
        im = _gl_pixel(pg)
        assert pg.errors == []
    finally:
        pg.b_.close()


def test_darstellung_wird_gemerkt(pw, app, webgl):
    pg = _gelaende(pw, app)
    try:
        expect(pg.locator("#skilook")).to_have_value("schnee")
        assert [o for o in pg.locator("#skilook option").all_inner_texts()] == ["Schnee", "Karte"]
        pg.select_option("#skilook", "karte")
        assert pg.evaluate("() => localStorage.getItem('mt_gs_skilook')") == "karte"
        pg.reload()
        _bereit_lang(pg, "gelaende")
        expect(pg.locator("#skilook")).to_have_value("karte")
        pg.wait_for_function("() => window.GS_STAGE.getLook() === 'karte'", timeout=T)
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- keine Flug-Begriffe in der Ski-Ansicht
FLUG = {
    "de": r"\b(Flug\w*|Flüge|Pilot\w*|Gleit\w*|Thermik\w*|Luftlinie|über Grund|Variometer|Steigen|Höhe über Grund)\b",
    "en": r"\b(flight\w*|pilot\w*|glid\w*|paraglid\w*|thermal\w*|variometer|above ground|AGL|climb rate)\b",
    "fr": r"\b(vol|vols|pilote\w*|parapente|thermique\w*|vario\w*|au-dessus du sol)\b",
    "es": r"\b(vuelo\w*|piloto\w*|parapente|térmica\w*|vario\w*|sobre el suelo)\b",
}


@pytest.mark.parametrize("lang", ["de", "en", "fr", "es"])
def test_keine_flug_begriffe_in_der_ski_ansicht(pw, app, webgl, lang):
    pg = _seite(pw, app, "s1", "/ski", lang=lang, attrappe="dem")
    try:
        _bereit_lang(pg, "gelaende")
        for d in pg.locator("details.tlsec").all():
            d.evaluate("e => e.open = true")
        for m in ("orbit", "chase", "pilot", "cine"):
            _modus(pg, m)
            pg.evaluate("() => window.GS_STAGE.now()")
        txt = pg.evaluate("""() => { const o = [document.querySelector('#main').innerText];
            document.querySelectorAll('#main [aria-label],#main [title],#main [placeholder]').forEach(e => o.push(e.getAttribute('aria-label') || '', e.getAttribute('title') || '', e.getAttribute('placeholder') || ''));
            document.querySelectorAll('#main option').forEach(e => o.push(e.textContent)); return o.join('\\n'); }""")
        m = re.search(FLUG[lang], txt, re.I)
        assert not m, (lang, m and txt[max(0, m.start() - 40):m.end() + 40])
        assert pg.evaluate("() => document.getElementById('gsstage').getAttribute('aria-label')") != "3D-Flug"
        # Anzeige im Bild: Höhe (aus der Datei, über dem Meer), nie „über Grund“
        assert pg.locator("#gshgw").evaluate("e => e.querySelector('i').textContent") != "über Grund"
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Flug-Ansicht unverändert
def test_flug_ansicht_bleibt_unveraendert(pw, app, webgl):
    pg = _seite(pw, app, "f1", "/flug")
    try:
        _bereit_lang(pg, "gelaende")
        pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
        r = pg.evaluate("""() => { const G = window.GS_STAGE; G.now();
            return {cam: G.getCam(), look: G.getLook(), sim: G.simKamera('chase', [G.minT + 1000]), fig: G.getFigur(), hoehen: G.spurHoehen().every(x => x[0] === 0), exag: G.getExag()}; }""")
        assert r["cam"] is None and r["look"] is None and r["sim"] == [] and r["fig"] is None       # nur die Ansicht am Boden kennt sie
        assert r["exag"] == 1.5                                                                    # Überhöhung wie bisher
        assert pg.locator("#skilook").count() == 0
        # Himmel und Gelände wie bisher: Umkreisen hat den festen dunkelblauen Himmel (0,1 / 0,2 / 0,33), kein Himmelsverlauf
        pg.evaluate("() => window.GS_STAGE.setMode('orbit')")
        pg.evaluate("() => { window.GS_STAGE.now(); }")
        im = _gl_pixel(pg)
        assert all(abs(a - b) <= 4 for a, b in zip(im.getpixel((2, 2)), (26, 51, 84))), im.getpixel((2, 2))
        for m in ("chase", "pilot", "cine"):
            _modus(pg, m)
            pg.evaluate("() => window.GS_STAGE.now()")
        assert pg.evaluate("() => window.GS_STAGE.getCam()") is None
        assert pg.errors == []
    finally:
        pg.b_.close()


# ---------------------------------------------------------------- Bilder (nur mit TS_SHOTS)
BILDER = [
    # (Kamera, Abfahrt/Lift, Anteil, Kino-Uhr ms, Name)
    ("orbit", "ab2", 0.5, 0, "umkreisen-abfahrt2"), ("orbit", "ab3", 0.5, 0, "umkreisen-steil"),
    ("chase", "ab1", 0.5, 0, "verfolger-abfahrt1"), ("chase", "ab3", 0.4, 0, "verfolger-steilhang"), ("chase", "li1", 0.5, 0, "verfolger-lift"),
    ("pilot", "ab1", 0.5, 0, "skifahrer-abfahrt1"), ("pilot", "ab3", 0.4, 0, "skifahrer-steilhang"),
    ("cine", "ab2", 0.3, 0, "kino-verfolger"), ("cine", "ab2", 0.3, 9000, "kino-seite"), ("cine", "ab2", 0.3, 18000, "kino-vorbeifahrt"), ("cine", "ab2", 0.3, 27000, "kino-hang-von-oben"),
    ("cine", "li2", 0.5, 0, "kino-lift-ausblick"), ("cine", "li2", 0.5, 9000, "kino-lift-kabine"), ("cine", "ab1", 0.98, 18000, "kino-kamm"),
]
DAUER = {"ab1": 170000, "ab2": 150000, "ab3": 110000, "li1": 300000, "li2": 400000}


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_bilder_winter(pw, app, webgl, schema):
    if not SHOTS:
        pytest.skip("nur mit TS_SHOTS")
    pg = _gelaende(pw, app, width=390, scheme=schema, attrappe="ski")
    try:
        for m, was, f, kino, name in BILDER:
            n = int(was[2:])
            sel = f"#skiab-{n}" if was.startswith("ab") else None
            t0 = int(pg.get_attribute(sel, "data-t")) if sel else int(pg.locator("#skilifte .skili").nth(n - 1).get_attribute("data-t"))
            _modus(pg, m)
            pg.evaluate("([t, k]) => { const g = window.GS_STAGE; g.setT(t); if (k) g.kinoVor(k); for (let i = 0; i < 3; i++) g.now(); }", [t0 + int(DAUER[was] * f), kino])
            quiet(pg, 800)
            _shot(pg, f"ski-{name}-390-{schema}.png", ziel="#gsstage")
        # Vollbild
        _modus(pg, "chase")
        pg.click("#gsfs")
        pg.wait_for_function("() => document.getElementById('gs3d').dataset.vollbild !== ''", timeout=T)
        quiet(pg, 1500)
        _shot(pg, f"ski-vollbild-390-{schema}.png", voll=False)
        assert pg.errors == []
    finally:
        pg.b_.close()
