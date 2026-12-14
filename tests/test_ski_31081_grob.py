"""3.108.1 – Skitag mit grober Abtastung (etwa alle 14 s, rund 1500 Punkte, lange Lifte) wie von einer Uhr, und Lifte mit Tiefentest: Seil überall mindestens 6 m über dem Gelände, Stützen auf dem Gelände,
verdeckte Seilstücke werden nicht gezeichnet, Figur und Kamera laufen ohne Ruckeln. Gelände: Attrappe aus den Höhen der Spur (kachel_attrappe.spur). Mit MT_SKI_GPX=<Pfad> läuft dasselbe auf dem echten Track des
Nutzers (liegt nur lokal, nie im Repository)."""
import math
import os

import pytest

from tests import kachel_attrappe as K
from tests import ski_fixture as F
from tests.test_gleitschirm_3105_ui import pw, webgl  # noqa: F401
from tests.test_ski_3108_ui import _modus, _seite, app  # noqa: F401
from tests.test_ski_31081_ui import PRUEFEN, _bereit_lang, _zeiten

def _zu(pg):
    """Browser schließen und warten, bis auch der GPU-Prozess (SwiftShader) weg ist – sonst rechnet er weiter und bremst die nächste Testdatei im selben Worker (Cast-Test)."""
    try:
        pg.evaluate("() => { if (window.GS_STAGE && GS_STAGE.destroy) try { GS_STAGE.destroy(); } catch (e) {} }")
        pg.goto("about:blank")
    except Exception:
        pass
    pg.b_.close()
    import time
    time.sleep(1.0)


def _kamera(pg, modus):
    _modus(pg, modus)


def _seite_grob(pw, app, tour, pts):
    K.spur(pts)
    pg = _seite(pw, app, tour, "/ski", attrappe="spur")
    _bereit_lang(pg, "gelaende")
    pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
    return pg


def _gpx_punkte(pfad):
    import re
    t = open(pfad, encoding="utf-8").read()
    return [(float(a), float(b), float(c)) for a, b, c in re.findall(r'<trkpt lat="([\d.-]+)" lon="([\d.-]+)">\s*<ele>([\d.-]+)</ele>', t)]


def _syn():
    d, g = F.grober_tag()
    return [(p["lat"], p["lon"], p["alt"]) for p in g]


QUELLEN = [("s8", _syn, "synthetisch")]
if os.environ.get("MT_SKI_GPX") and os.path.exists(os.environ["MT_SKI_GPX"]):
    QUELLEN.append(("s9", lambda: _gpx_punkte(os.environ["MT_SKI_GPX"]), "echt"))


def test_testtag_hat_grobe_abtastung():
    d, g = F.grober_tag()
    assert 1200 <= len(g) <= 1900, len(g)
    assert max(b["s"] - a["s"] for a, b in zip(g, g[1:])) == 14
    assert any(s["art"] == "lift" and s["strecke"] >= 2900 for s in d.soll)


@pytest.mark.parametrize("tour,quelle,name", QUELLEN)
def test_seile_ueberall_ueber_gelaende_stuetzen_auf_gelaende(pw, app, webgl, tour, quelle, name):
    pg = _seite_grob(pw, app, tour, quelle())
    try:
        seile = pg.evaluate("() => window.GS_STAGE.getSeile()")
        masten = pg.evaluate("() => window.GS_STAGE.getMasten()")
        assert len(seile) >= 3 and len(masten) == len(seile)
        for dicht in seile:
            D = dicht[-1]["d"]
            if D < 60:
                continue                                                  # einzelner Punkt mit Lift-Einstufung (Messrauschen): kein Seil
            for a, b in zip(dicht, dicht[1:]):
                assert math.hypot(a["x"] - b["x"], a["y"] - b["y"]) <= 40, "Seil dicht genug abgetastet"
            r = pg.evaluate("(l) => l.map(q => [q.d, q.z - window.GS_STAGE.groundAt(q.x, q.y)])", dicht)
            for d, h in r:
                if 45 <= d <= D - 45:
                    assert h >= 6.0 - 1e-6, (d, h)                          # Seil überall mindestens 6 m über dem Gelände, auch zwischen den Messpunkten
                assert h >= 0.05, (d, h)                                      # nie im Gelände
            assert max(h for d, h in r) < 120
        for run in masten:
            if len(run) < 2:
                continue
            for m in run:
                g = pg.evaluate("([x, y]) => window.GS_STAGE.groundAt(x, y)", [m["x"], m["y"]])
                assert abs(m["g"] - g) < 0.05, (m, g)                         # Stütze steht auf dem Gelände
                assert m["z"] >= m["g"]
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("tour,quelle,name", QUELLEN)
def test_verdeckte_seile_werden_nicht_gezeichnet(pw, app, webgl, tour, quelle, name):
    """Tiefentest: Über viele Zeitpunkte und Umkreisen-Richtungen gibt es Bilder mit sichtbaren und mit verdeckten Seilpunkten; die Einstufung der Ansicht stimmt mit einer unabhängigen Strahlprobe überein."""
    pg = _seite_grob(pw, app, tour, quelle())
    try:
        _kamera(pg, "chase")
        pg.evaluate("() => window.GS_STAGE.getSeilProbe()")
        zeiten = _zeiten(pg, 1)
        lifte = pg.evaluate("() => window.GS_STAGE.getSeile().map(l => l.length)")
        assert lifte
        sicht, verdeckt, falsch = 0, 0, []
        for t in zeiten[:: max(1, len(zeiten) // 14)]:
            r = pg.evaluate("""(t) => { const G = window.GS_STAGE; G.setT(t); G.now(); G.now(); const c = G.getCam(), e = c.eye || c.cur, P = G.getSeilProbe(), g = (x, y) => G.groundAt(x, y), out = [];
              const ey = G.getCam().eye;
              for (const q of P) { const dx = q[0] - ey[0], dy = q[1] - ey[1], dz = q[2] - ey[2], d = Math.hypot(dx, dy, dz); let frei = true;
                for (let k = 1; k < 200 && frei; k++) { const u = k / 200 * (1 - 4 / Math.max(d, 8)); if (g(ey[0] + dx * u, ey[1] + dy * u) > ey[2] + dz * u + 1.5 + 0.006 * d) frei = false; }
                out.push([q[3], frei ? 1 : 0, d]); }
              return out; }""", t)
            for v, frei, d in r:
                if d < 12:
                    continue
                sicht += v
                verdeckt += 1 - v
                if v == 1 and frei == 0:
                    falsch.append(("gezeichnet obwohl verdeckt", round(d)))
        assert sicht > 50 and verdeckt > 5, (sicht, verdeckt)               # es gibt sichtbare und durch Gelände verdeckte Seilstücke
        assert len(falsch) <= max(2, 0.01 * sicht), falsch[:10]            # nichts durch den Berg (wenige Randfälle an der Kante erlaubt)
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("tour,quelle,name", QUELLEN)
def test_alle_kameras_ganzer_tag_bei_grober_abtastung(pw, app, webgl, tour, quelle, name):
    pg = _seite_grob(pw, app, tour, quelle())
    try:
        zeiten = _zeiten(pg, 6)
        assert len(zeiten) > 300
        fehl, anzahl = [], 0
        for m, opt in (("orbit", {"yaw": 0.0, "pitch": 0.3}), ("orbit", {"yaw": 2.4, "pitch": 0.2, "zoom": 2}), ("chase", {}), ("pilot", {}), ("cine", {"kino": 3000}), ("cine", {"kino": 7000})):
            r = pg.evaluate("([m, z, o]) => window.GS_STAGE.simKamera(m, z, o)", [m, zeiten, opt])
            anzahl += len(r)
            fehl += pg.evaluate(PRUEFEN, r)
        assert fehl == [], (len(fehl), fehl[:10])
        assert anzahl > 1500
        assert pg.errors == []
    finally:
        _zu(pg)


@pytest.mark.parametrize("tour,quelle,name", QUELLEN)
def test_figur_und_kamera_laufen_ruhig(pw, app, webgl, tour, quelle, name):
    """Jede Sekunde ein Bild über den ganzen Tag: Figur steht am Boden (oder hängt am Seil), springt nie, die Kamera bewegt sich weich; auch zwischen zwei Messpunkten im Abstand von 14 s."""
    pg = _seite_grob(pw, app, tour, quelle())
    try:
        zeiten = _zeiten(pg, 1)
        res = {}
        for m in ("chase", "pilot"):
            res[m] = pg.evaluate("([m, z]) => window.GS_STAGE.simKamera(m, z, {dt: 1000})", [m, zeiten])
        fig = pg.evaluate("""(z) => { const G = window.GS_STAGE, out = []; for (const t of z) { G.setT(t); G.now(); const f = G.getFigur(); if (!f) continue; out.push([t, f.fuss[0], f.fuss[1], f.fuss[2], G.groundAt(f.fuss[0], f.fuss[1]), f.imLift ? 1 : 0, f.hang]); } return out; }""", zeiten[::120])
        assert len(fig) > 100
        # Tempo der Figur im Sekundentakt (Kopf des Skifahrers aus der Rechnung der Verfolger-Kamera): nie viel schneller als die Messpunkte hergeben (kein Überschwingen nach einem Halt)
        hd = [c["head"] for c in res["chase"]]
        sch = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(hd, hd[1:])]
        zu_schnell = [v for v in sch if v > 22.0]                                    # 80 km/h im Sekundentakt
        assert len(zu_schnell) <= 25 and max(sch) < 110, (len(zu_schnell), sorted(zu_schnell)[-5:])     # (der echte Track hat einen Messfehler: 900 m in 9 s)
        hh = [abs(b[2] - a[2]) for a, b in zip(hd, hd[1:])]
        assert sorted(hh)[int(len(hh) * 0.999)] <= 12.0
        sprung = 0
        for a, b in zip(fig, fig[1:]):
            dt = (b[0] - a[0]) / 1000
            d = math.hypot(b[1] - a[1], b[2] - a[2])
            if d > 25 * dt + 50:                                                # schneller als 50 m/s: kein Ruckeln
                sprung += 1
            if not b[5]:
                assert -0.3 <= b[3] - b[4] <= 4.0, b                           # Fuß auf dem Schnee (an der Station beim Einsteigen bis etwa 1 m darüber)
            else:
                assert 3.0 <= b[3] - b[4] + b[6] <= 80 or b[6] > 0, b
        assert sprung <= 2, sprung
        for m, r in res.items():
            ex = [c["eye"] for c in r]
            ruck = [math.dist(a, b) for a, b in zip(ex, ex[1:])]
            assert max(ruck) < 2.6 * max(sch) + 30, (m, max(ruck), max(sch))       # nie schneller als der Skifahrer selbst (mit Reserve)
            # Beschleunigung der Kamera: keine Rucke (Sprung zweiter Ordnung begrenzt)
            ge = sorted(ruck)[int(len(ruck) * 0.99)]
            assert ge < (40 if m == "chase" else 60), (m, ge)
        assert pg.errors == []
    finally:
        _zu(pg)


# ---------------------------------------------------------------- Bilder (nur mit TS_SHOTS; mit MT_SKI_GPX auf dem echten Track)
BILDER = [("chase", "li", 2, 90000, 0, "lift-verfolger"), ("cine", "li", 2, 60000, 0, "lift-kino"), ("cine", "li", 2, 60000, 9000, "lift-kino-tal"), ("orbit", "li", 5, 120000, 0, "lift-umkreisen"),
          ("chase", "ab", 3, 60000, 0, "abfahrt-verfolger"), ("pilot", "ab", 3, 60000, 0, "abfahrt-skifahrer"), ("cine", "ab", 3, 60000, 9000, "abfahrt-kino-seite"), ("orbit", "ab", 8, 60000, 0, "abfahrt-umkreisen"),
          ("chase", "li", 7, 150000, 0, "lift-masten")]


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_bilder_grob(pw, app, webgl, schema):
    shots = os.environ.get("TS_SHOTS")
    if not shots:
        pytest.skip("nur mit TS_SHOTS")
    tour, quelle = ("s9", QUELLEN[-1][1]) if len(QUELLEN) > 1 else ("s8", _syn)
    K.spur(quelle())
    pg = _seite(pw, app, tour, "/ski", width=390, scheme=schema, attrappe="spur")
    _bereit_lang(pg, "gelaende")
    pg.wait_for_function("() => window.GS_STAGE.hasSurround === true", timeout=60000)
    from tests.test_ski_3108_ui import _shot, quiet
    try:
        for m, was, n, vor, kino, name in BILDER:
            sel = f"#skilifte .skili" if was == "li" else ".skiab"
            t0 = int(pg.locator(sel).nth(n - 1).get_attribute("data-t"))
            _modus(pg, m)
            pg.evaluate("([t, k]) => { const g = window.GS_STAGE; g.setT(t); if (k) g.kinoVor(k); for (let i = 0; i < 3; i++) g.now(); }", [t0 + vor, kino])
            quiet(pg, 800)
            _shot(pg, f"{'ischgl' if tour == 's9' else 'grob'}-{name}-390-{schema}.png", ziel="#gsstage")
        assert pg.errors == []
    finally:
        _zu(pg)
