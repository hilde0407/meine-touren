"""3.81.1 Verwaltung: Die Karte „Updates“ samt Knopf „Neue Version prüfen“ erscheint IMMER (Reiter Allgemein), sofort mit „Prüfe …“ – auch wenn der Server einen Fehler liefert,
nicht antwortet (Frist verkürzt) oder GitHub nicht erreichbar ist; der Knopf bleibt bedienbar (erneute Abfrage). Dazu der Knopf im Kopf der Verwaltung (#updk).
Synchronisation nur über wait_for_function/expect (kein festes Warten). Mit TS_SHOTS=<Ordner> werden Screenshots abgelegt."""
import json
from tests.helpers_ui import ms  # noqa: E402,F401
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pw_api = pytest.importorskip("playwright.sync_api")
expect = pw_api.expect
TL = ms(15000)
GUT = {"ok": True, "current": "3.81.1", "latest": "3.81.1", "newer": False, "url": "https://example.invalid", "notes": "", "published": "2026-11-30", "can_install": False,
       "mode": "manual", "command": "meine-touren-update github", "status": {}, "enabled": True}
NEU = dict(GUT, latest="9.9.9", newer=True, notes="Neu: etwas")
SEITE_FERTIG = "() => document.querySelectorAll('.atab').length === 7"


@pytest.fixture(scope="module")
def app():
    d = Path(tempfile.mkdtemp(prefix="uk3811"))
    env = dict(os.environ, DATA_DIR=str(d / "data"), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"), MT_NO_SCHEDULER="1")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/version", timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    yield url
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


@pytest.fixture(scope="module")
def pw():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        yield p


def _admin(pw, url, width, modus, frist_ms=None):
    """modus: 'gut' | 'neu' | 'fehler' (HTTP 500) | 'haengt' (keine Antwort) | 'echt' (der Server selbst)."""
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": width, "height": 900}, reduced_motion="reduce", has_touch=width < 600, is_mobile=width < 600)
    ctx.add_init_script("try { localStorage.setItem('lang', 'de'); localStorage.removeItem('admtab'); } catch (e) {}")
    pg = ctx.new_page()
    pg.errors, pg.calls, pg.zustand = [], [], {"modus": modus}
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.browser_ = b

    def lauf(r):
        u = r.request.url
        if not u.startswith(url):
            return r.abort()
        if "/api/update-check" in u:
            pg.calls.append(u)
            m = pg.zustand["modus"]
            if m == "gut":
                return r.fulfill(status=200, content_type="application/json", body=json.dumps(GUT))
            if m == "neu":
                return r.fulfill(status=200, content_type="application/json", body=json.dumps(NEU))
            if m == "fehler":
                return r.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "Interner Fehler"}))
            if m == "haengt":
                return          # nie beantwortet
        return r.continue_()
    pg.route("**/*", lauf)
    pg.goto(f"{url}/#/admin")
    if frist_ms:
        pg.wait_for_function("() => typeof UPD_WARTE_MS !== 'undefined'", timeout=TL)
        pg.evaluate("ms => { UPD_WARTE_MS = ms; updRun(false); }", frist_ms)
    pg.wait_for_function(SEITE_FERTIG, timeout=TL)
    return pg


def _pruefe_karte(pg):
    """Karte und Knopf liegen im Reiter Allgemein, sichtbar, ohne waagerechten Überlauf."""
    karte = pg.locator('.atab[data-t="allgemein"] #upd #updcard')
    expect(karte).to_be_visible(timeout=TL)
    expect(karte.locator("h2")).to_have_text("Updates")
    k = karte.locator("#ucheck")
    expect(k).to_be_visible(); expect(k).to_be_enabled(); expect(k).to_have_text("Neue Version prüfen")
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    assert pg.evaluate("document.querySelector('#upd').textContent.trim().length > 0"), "#upd darf nie leer stehen"
    assert pg.locator("#ucheck").count() == 1 and pg.locator("#updcard").count() == 1
    return karte


@pytest.mark.parametrize("breite", [390, 1280])
def test_normalfall(pw, app, breite):
    pg = _admin(pw, app, breite, "gut")
    try:
        karte = _pruefe_karte(pg)
        expect(karte.locator("#updinfo")).to_contain_text("aktuell", timeout=TL)
        expect(karte.locator("#updinfo")).to_contain_text("3.81.1")
        karte.locator("#ucheck").click()
        expect(karte.locator("#updinfo")).to_contain_text("aktuell", timeout=TL)
        assert sum("force=1" in c for c in pg.calls) == 1, pg.calls
        assert not pg.errors, pg.errors
        d = os.environ.get("TS_SHOTS")
        if d:
            Path(d).mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=str(Path(d) / f"updkarte-normal-{breite}.png"), timeout=ms(60000))
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("breite", [390, 1280])
def test_serverfehler_karte_bleibt_und_knopf_wiederholt(pw, app, breite):
    pg = _admin(pw, app, breite, "fehler")
    try:
        karte = _pruefe_karte(pg)
        expect(karte.locator("#updinfo")).to_contain_text("Die Prüfung ist gerade nicht möglich", timeout=TL)
        expect(karte.locator("#updinfo")).to_contain_text("Interner Fehler")
        pg.zustand["modus"] = "gut"
        karte.locator("#ucheck").click()
        expect(karte.locator("#updinfo")).to_contain_text("aktuell", timeout=TL)
        assert sum("force=1" in c for c in pg.calls) == 1, pg.calls
        d = os.environ.get("TS_SHOTS")
        if d:
            Path(d).mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=str(Path(d) / f"updkarte-fehler-{breite}.png"), timeout=ms(60000))
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("breite", [390, 1280])
def test_keine_antwort_karte_sofort_dann_grund(pw, app, breite):
    pg = _admin(pw, app, breite, "haengt", frist_ms=1500)
    try:
        karte = _pruefe_karte(pg)
        expect(karte.locator("#updinfo")).to_contain_text("Prüfe", timeout=TL)      # Platzhalter, während die Antwort aussteht
        assert pg.evaluate("document.querySelector('#upd').children.length > 0 && document.querySelector('#upd').offsetHeight > 100"), "leerer Rahmen statt Karte"
        expect(karte.locator("#updinfo")).to_contain_text("Die Prüfung ist gerade nicht möglich", timeout=TL)
        expect(karte.locator("#updinfo")).to_contain_text("keine Antwort")
        expect(karte.locator("#ucheck")).to_be_enabled()
        pg.zustand["modus"] = "neu"
        karte.locator("#ucheck").click()
        expect(karte.locator("#updinfo")).to_contain_text("neuere Version", timeout=TL)
        assert not pg.errors, pg.errors
    finally:
        pg.browser_.close()


def test_echter_server_ohne_internet(pw, app):
    """Ohne Mock: GitHub ist nicht erreichbar (Testumgebung) oder erreichbar – in beiden Fällen steht die Karte samt Knopf da."""
    pg = _admin(pw, app, 390, "echt")
    try:
        karte = _pruefe_karte(pg)
        expect(karte.locator("#updinfo")).to_contain_text("Installiert", timeout=ms(40000))
    finally:
        pg.browser_.close()


@pytest.mark.parametrize("breite", [390, 1280])
def test_knopf_im_kopf(pw, app, breite):
    pg = _admin(pw, app, breite, "neu")
    try:
        k = pg.locator("#updk")
        expect(k).to_be_visible(timeout=TL); expect(k).to_have_text("Neue Version prüfen")
        # liegt unter der Überschrift „Verwaltung“, oberhalb der Reiter (die Versionsnummer steht nur noch in der Karte „Updates“, 3.118.0)
        y = pg.evaluate("() => [document.querySelector('.sec.admin').getBoundingClientRect().bottom, document.querySelector('#updk').getBoundingClientRect().top, document.querySelector('#atabs').getBoundingClientRect().top]")
        assert y[0] <= y[1] + 2 and y[1] < y[2], y
        expect(pg.locator("#updkmsg")).to_contain_text("9.9.9", timeout=TL)
        # anderer Reiter: Ergebnis steht trotzdem im Kopf; „zur Karte“ führt in den Reiter Allgemein
        pg.locator('#atabs [data-t="sicher"]').click()
        expect(pg.locator('.atab[data-t="allgemein"]')).to_be_hidden()
        pg.zustand["modus"] = "gut"
        k.click()
        expect(pg.locator("#updkmsg")).to_contain_text("aktuell", timeout=TL)
        assert sum("force=1" in c for c in pg.calls) == 1, pg.calls
        pg.zustand["modus"] = "neu"
        k.click()
        pg.locator("#updgo").click()
        expect(pg.locator('.atab[data-t="allgemein"]')).to_be_visible(timeout=TL)
        expect(pg.locator("#updcard")).to_be_in_viewport(timeout=TL)
        assert not pg.errors, pg.errors
        d = os.environ.get("TS_SHOTS")
        if d:
            Path(d).mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=str(Path(d) / f"updkarte-kopf-{breite}.png"), timeout=ms(60000))
    finally:
        pg.browser_.close()


def test_kopfknopf_bei_fehler(pw, app):
    pg = _admin(pw, app, 390, "fehler")
    try:
        expect(pg.locator("#updkmsg")).to_contain_text("nicht möglich", timeout=TL)
        pg.zustand["modus"] = "gut"
        pg.locator("#updk").click()
        expect(pg.locator("#updkmsg")).to_contain_text("aktuell", timeout=TL)
        expect(pg.locator("#updinfo")).to_contain_text("aktuell")
    finally:
        pg.browser_.close()
