"""3.106.0 – Gleitschirm (Browser, Chromium; 390 px hell/dunkel, Deutsch, Englisch, Französisch, Spanisch):
(b) (ab 3.115.0) die Einstiegskarte „Flug“ hat keinen Zweitknopf „3D-Strecke“; sie steht im Menü „Ansehen“ (dort auch „Flug“),
(c) für Gleitschirmflüge ist „Höhe korrigieren“ aus dem Geländemodell gesperrt: Knopf und Menüpunkt weg, stattdessen der Hinweis; früher korrigierte Flüge bieten „Original
wiederherstellen“; die Höhe aus der Uhr (Messwert) und andere Sportarten bleiben unverändert.
(a) die Schnellwahl im Flug-Regler (nächstliegende Stufe markiert) prüft test_gleitschirm_31055_ui.py."""
import os
import socket
import subprocess
import sys
import time

import pytest
from playwright.sync_api import expect

from tests.helpers_ui import T, quiet, browser_zu  # noqa: E402
from tests.test_gleitschirm_3105_ui import LAUNCH, ROOT, SEED, _page, _wait, pw  # noqa: F401,E402

EXTRA = r"""
def fix(tid, src=None):
    db.execute("INSERT INTO elev_fix(id,orig_up,orig_down,up_m,down_m,ts,src) VALUES(?,?,?,?,?,?,?)", (tid, 900.0, 880.0, 380.0, 230.0, now, src))
tour("f4", "Flug früher mit Gelände korrigiert", "paraglide"); fix("f4")
tour("f5", "Flug mit Höhe aus der Uhr", "paraglide"); fix("f5", "zepp")
tour("f6", "Flug für die Sprachen", "paraglide"); fix("f6")
tour("h2", "Wanderung früher korrigiert", "hike"); fix("h2")
"""


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("gs3106")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)} + EXTRA], capture_output=True, text=True, cwd=ROOT, env=env)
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


def _tour_bereit(pg):
    pg.wait_for_selector("#tls-photos", timeout=T)
    pg.wait_for_selector("#efix", state="attached", timeout=T)
    quiet(pg, 800)


# ---------------------------------------------------------------- (b) sichtbarer Knopf „3D-Strecke“
@pytest.mark.kern
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_3d_strecke_nur_im_menue_ansehen(pw, app, scheme):
    """3.115.0: Die Karte „Flug“ hat keinen Zweitknopf „3D-Strecke“ mehr; sie steht (wie bei allen Touren) im Menü „Ansehen“, darin „Flug“ als oberste Zeile."""
    pg = _page(pw, app, "f1", "", width=390, scheme=scheme)
    try:
        pg.wait_for_selector("#gsein", timeout=T)
        quiet(pg, 800)                                                                                  # Seite fertig aufgebaut, bevor gemessen wird
        assert pg.locator("#gs3dl").count() == 0 and pg.locator("#gsein a").count() == 1
        expect(pg.locator("#gsego")).to_have_text("Flug ansehen ›")
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
        pg.locator("button.tk[data-g=view]").click()
        pg.wait_for_selector(".tactl [data-e=e3d]", timeout=T)
        assert pg.locator(".tactl [data-e]").evaluate_all("els => els.map(e => e.dataset.e)")[:3] == ["gsego", "storybtn", "e3d"] or pg.locator(".tactl [data-e]").first.get_attribute("data-e") == "gsego"
        pg.locator(".tactl [data-e=e3d]").click()
        pg.wait_for_function("() => location.hash === '#/flight/f1'", timeout=T)
        pg.wait_for_selector("#fb, #fm, canvas, .mapboxgl-map, .maplibregl-map", timeout=T)
        assert "Strecke" in pg.inner_text("#main") or "route" in pg.inner_text("#main").lower()
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_menue_ansehen_fuehrt_zur_flug_seite(pw, app):
    pg = _page(pw, app, "f1", "", width=390)
    try:
        pg.wait_for_selector("#gsein", timeout=T)
        quiet(pg, 800)
        pg.locator("button.tk[data-g=view]").click()
        pg.locator(".tactl [data-e=gsego]").click()
        pg.wait_for_function("() => location.hash === '#/tour/f1/flug'", timeout=T)
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_3d_strecke_knopf_nicht_bei_anderen_sportarten(pw, app):
    pg = _page(pw, app, "h1", "", width=390)
    try:
        _tour_bereit(pg)
        assert pg.locator("#gs3dl").count() == 0 and pg.locator("#gsein").count() == 0
        assert pg.locator("#e3d").count() == 1                                                        # der allgemeine Knopf der Aktionsleiste bleibt (hinter dem Menü „Ansehen“)
        pg.locator("button.tk[data-g=view]").click()
        expect(pg.locator(".tactl [data-e=e3d]")).to_be_visible()                                       # und das Menü führt weiter dorthin
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- (c) keine Höhenkorrektur aus dem Gelände bei Gleitschirm
@pytest.mark.kern
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_flug_ohne_hoehenkorrektur_hinweis_statt_knopf(pw, app, scheme):
    pg = _page(pw, app, "f1", "", width=390, scheme=scheme)
    try:
        _tour_bereit(pg)
        assert pg.locator("#efix").is_hidden()
        h = pg.locator("#egsperre")
        expect(h).to_be_visible()
        expect(h).to_contain_text("Bei Gleitschirmflügen gilt die gemessene Flughöhe, keine Geländehöhe.")
        assert "Original wiederherstellen" not in h.inner_text()                                      # nichts zum Wiederherstellen
        assert pg.locator("#ewarn .panel").count() == 1 and pg.locator("#ewarn").inner_text().count("Auffällige Höhendaten") == 0
        # Menü „Bearbeiten“: kein Punkt „Höhe korrigieren … aus dem Geländemodell“
        pg.locator("button.tk[data-g=edit]").click()
        expect(pg.locator(".tactl")).to_be_visible()
        assert pg.locator(".tactl [data-e=efix]").count() == 0
        txt = pg.inner_text(".tactl")
        assert "aus dem Geländemodell" not in txt and "Streckenfarbe" in txt
        pg.keyboard.press("Escape")
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_frueher_korrigierter_flug_bietet_original_wiederherstellen(pw, app):
    pg = _page(pw, app, "f4", "", width=390)
    try:
        _tour_bereit(pg)
        assert pg.locator("#efix").is_hidden()                                                        # kein „Höhe korrigieren“ / „zurücknehmen“ in der Leiste oder im Menü
        b = pg.locator("#egsperre #egsrest")
        expect(b).to_be_visible()
        expect(b).to_have_text("Original wiederherstellen")
        assert b.bounding_box()["height"] >= 44
        expect(pg.locator("#egsperre")).to_contain_text("Bei Gleitschirmflügen gilt die gemessene Flughöhe, keine Geländehöhe.")
        expect(pg.locator("#egsperre")).to_contain_text("Mit „Original wiederherstellen“ kommt die gemessene Flughöhe zurück.")
        pg.locator("button.tk[data-g=edit]").click()
        assert pg.locator(".tactl [data-e=efix]").count() == 0
        pg.keyboard.press("Escape")
        b.click()                                                                                     # stellt die gemessene Höhe wieder her (Seite lädt neu)
        pg.wait_for_function("() => !document.querySelector('#egsrest')", timeout=T)
        pg.wait_for_selector("#egsperre", timeout=T)
        quiet(pg, 800)
        assert pg.locator("#efix").is_hidden() and "Original wiederherstellen" not in pg.inner_text("#egsperre")      # jetzt: nicht korrigiert, also nur der Hinweis
        assert pg.errors == []
    finally:
        browser_zu(pg)


def test_hoehe_aus_der_uhr_und_andere_sportarten_unveraendert(pw, app):
    pg = _page(pw, app, "f5", "", width=390)
    try:
        _tour_bereit(pg)
        assert pg.locator("#egsperre").count() == 0                                                   # Korrektur aus der Uhr ist ein Messwert: normale Anzeige
        expect(pg.locator("#ewarn")).to_contain_text("Höhen aus der Zepp-Uhr übernommen")
        expect(pg.locator("#efix")).to_contain_text("Höhenkorrektur zurücknehmen")
        assert pg.errors == []
    finally:
        browser_zu(pg)
    pg = _page(pw, app, "h1", "", width=390)
    try:
        _tour_bereit(pg)
        expect(pg.locator("#efix")).to_contain_text("Höhe korrigieren")
        assert pg.locator("#egsperre").count() == 0
        pg.locator("button.tk[data-g=edit]").click()
        expect(pg.locator(".tactl [data-e=efix]")).to_be_visible()
        assert pg.errors == []
    finally:
        browser_zu(pg)
    pg = _page(pw, app, "h2", "", width=390)
    try:
        _tour_bereit(pg)
        expect(pg.locator("#efix")).to_contain_text("Höhenkorrektur zurücknehmen")
        assert pg.locator("#egsperre").count() == 0
        assert pg.errors == []
    finally:
        browser_zu(pg)


# ---------------------------------------------------------------- vier Sprachen
@pytest.mark.parametrize("lang,knopf,hinweis,wieder", [
    ("de", "3D-Strecke", "Bei Gleitschirmflügen gilt die gemessene Flughöhe, keine Geländehöhe.", "Original wiederherstellen"),
    ("en", "3D route", "For paragliding flights the measured flight altitude applies, not the terrain elevation.", "Restore original"),
    ("fr", "Parcours 3D", "Pour les vols en parapente, c’est l’altitude de vol mesurée qui compte, pas l’altitude du terrain.", "Restaurer l’original"),
    ("es", "Ruta 3D", "En los vuelos en parapente vale la altitud de vuelo medida, no la altitud del terreno.", "Restaurar el original"),
])
def test_sprachen(pw, app, lang, knopf, hinweis, wieder):
    pg = _page(pw, app, "f6", "", width=390, lang=lang)
    try:
        _tour_bereit(pg)
        pg.locator("button.tk[data-g=view]").click()
        expect(pg.locator(".tactl [data-e=e3d] b")).to_have_text(knopf)
        assert pg.locator("#gs3dl").count() == 0
        expect(pg.locator("#egsperre")).to_contain_text(hinweis)
        expect(pg.locator("#egsperre")).to_contain_text(wieder)
        expect(pg.locator("#egsrest")).to_have_text(wieder)
        txt = pg.inner_text("#egsperre") + pg.inner_text(".tactl [data-e=e3d] b")
        if lang != "de":
            for w in ("Gleitschirm", "Flughöhe", "Geländehöhe", "wiederherstellen", "Strecke"):
                assert w not in txt, (lang, w, txt)
        assert pg.errors == []
    finally:
        browser_zu(pg)
