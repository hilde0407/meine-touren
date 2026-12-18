"""3.120.2 – 3D-Gelände (Browser, Chromium mit WebGL, Tagesübersicht einer Wanderung): (1) teiltransparente Randpixel und schmale Gräben im Höhenmodell (künstliche Kacheln, tests/dem_fehler.py) erzeugen
im Gelände keine Einschnitte mehr; (2) Naht zwischen feinem Netz und Umgebung: Saum ohne Überlappung, Höhenversatz am Innenrand (mit Relief gemessen) wird im Saum abgebaut; (3) Prüfbericht (ab 3.120.3 ohne Knöpfe „Diagnose“ und „Gitter zeigen“). Mit TS_SHOTS=<Ordner> entstehen Bilder."""
import os
import re

import pytest

from tests import dem_fehler as D
from tests.helpers_ui import quiet
from tests.test_gelaende_linien_3120_1_ui import _lauf, bericht, _metrik, _wege
from tests.test_gleitschirm_3105_ui import pw, webgl  # noqa: F401
from tests.test_wander_3112_ui import _bereit, _seite_w, _zu, app  # noqa: F401,E402

SHOTS = os.environ.get("TS_SHOTS")


def test_alpha_und_graben_ohne_einschnitt(pw, app, webgl):
    xl, yr, yl, xm = _wege()
    sx = [xl - 100, xl + 100, yr, "x"]
    sauber, _, _ = _lauf(pw, app, None, scan=sx)
    alpha, txt, err = _lauf(pw, app, "alpha", scan=sx, shot="n2-alpha.png")
    assert _metrik(alpha, sauber) < 1.2, _metrik(alpha, sauber)            # ohne die Behandlung steht dort ein Einschnitt (Alpha 128 liefert eine um bis zu 256 m falsche Höhe, belegt mit Chromium)
    m = re.search(r"Pixel mit Alpha unter 255: (\d+)", txt)
    assert m and int(m.group(1)) > 100, txt
    graben, txt2, err2 = _lauf(pw, app, "graben", scan=sx, s=60.0, shot="n2-graben.png")
    assert _metrik(graben, sauber) < 1.5, _metrik(graben, sauber)
    assert re.search(r"Dünne Gräben/Rippen .*: [1-9]\d* ersetzt", txt2), txt2
    assert "Gebiete mit Sprung über 15 m" in txt2 and "Querschnitt" in txt2, txt2
    assert err == [] and err2 == []


def test_saum_baut_den_versatz_am_rand_des_feinen_netzes_ab(pw, app, webgl):
    D.RELIEF = 30.0
    try:
        pg = _seite_w(pw, app, "w1", attrappe=True, vorher=lambda pg: pg.route("**/tiles/dem/**", lambda r: r.fulfill(status=200, body=D.kachel(*map(int, re.search(r"/tiles/dem/(\d+)/(\d+)/(\d+)", r.request.url).groups())), content_type="image/png")))
        try:
            _bereit(pg, "gelaende")
            n = pg.evaluate("() => GS_STAGE.getNaht()")
            assert n["saumStreifen"] == 4 and n["saum"] > 100, n
            assert n["versatz"]["max"] > 8, n                                # ohne Saum stünde dort eine Stufe (Relief 30 m): das grobe Netz weicht am Rand um Meter bis Dutzende Meter vom feinen ab
            assert n["aussen"] < 1.5, n                                      # der Saum schließt an das Umgebungsnetz an
            t = bericht(pg)
            for z in ("Größter Sprung im Gitter nach dem Abtasten", "Linienartefakte"):
                assert z in t, (z, t)
            assert pg.errors == []
        finally:
            _zu(pg)
    finally:
        D.RELIEF = 0.0
