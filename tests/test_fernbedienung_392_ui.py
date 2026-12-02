"""3.92.0 „Fernbedienung am Handy“ (Chromium, nachgebautes Cast-SDK, das Handy ist ein zweiter Browser-Kontext mit 390 px): Knopf „Mit Handy steuern“ nur beim Streamen, QR-Code und Kurzlink,
Weiter/Zurück/Pause/Untertitel/Beenden vom Handy, Zustand am Handy, ungültiger/abgelaufener Code, hell/dunkel, vier Sprachen. NICHT mit echtem Fernseher, echtem Handy oder QR-Scan geprüft."""
import re
from pathlib import Path

from tests.test_erinnerungen_ui import T, app, browser, close  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.test_cast_3810_ui import klick
from tests.test_cast_web_3830_ui import BASIS, log, seite, verbinden, warte

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"^http://192\.168\.178\.230:8000(/f/[a-z0-9-]+)$")


def handy(pg, pfad, width=390, height=844, scheme="light", lang="de"):
    """Zweiter Browser-Kontext = das Handy; öffnet den Kurzlink wie nach dem QR-Scan (ohne die 192.168-Basis, die der Test nicht erreicht: Pfad am Test-Server)."""
    ctx = pg.browser_.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, locale="de-DE", reduced_motion="reduce", has_touch=True, is_mobile=True)
    ctx.add_init_script("try { localStorage.setItem('lang', %r); } catch (e) {}" % lang)
    h = ctx.new_page(); h.errors = []
    h.on("pageerror", lambda e: h.errors.append(str(e)))
    h.goto(pg.url.split("/slideshow.html")[0] + pfad)
    return h


def oeffnen(pg, verb=True):
    if verb:
        verbinden(pg)
    klick(pg, "#bfb")
    pg.wait_for_selector("#fbp #fbl", timeout=T)
    m = LINK.match(pg.inner_text("#fbl"))
    assert m, pg.inner_text("#fbl")
    return m.group(1)


def warte_text(pg, sel, regex):
    pg.wait_for_function("([s, r]) => new RegExp(r).test((document.querySelector(s) || {}).textContent || '')", arg=[sel, regex], timeout=T)


def test_knopf_nur_beim_streamen_dann_qr_und_kurzlink(pw, app):
    pg = seite(pw, app)
    assert not pg.locator("#bfb").is_visible()
    pg.mouse.move(100, 100)
    b = pg.locator("#bfb")
    verbinden(pg)
    assert b.is_visible() and b.get_attribute("title") == "Mit Handy steuern" and b.get_attribute("aria-label") == "Mit Handy steuern" and b.get_attribute("aria-pressed") == "false"
    assert b.evaluate("e => e.classList.contains('sbtn')")
    pfad = oeffnen(pg, False)
    assert b.get_attribute("aria-pressed") == "true"
    pg.wait_for_selector("#fbp .qr svg", timeout=T)
    assert pg.evaluate("() => [...document.querySelectorAll('#fbp .qr svg path, #fbp .qr svg rect')].map(e => (e.getAttribute('d') || '').length || 50).reduce((a, b) => a + b, 0)") > 500                      # echter QR-Code, lokal erzeugt
    assert [u for u in pg.reqs if "/vendor/qrcode.js" in u] and not [u for u in pg.reqs if not u.startswith(app) and "gstatic" not in u]   # nichts von fremden Servern
    assert pg.inner_text("#fbst") == "Warte auf das Handy …" and pg.inner_text("#fbp h2") == "Mit Handy steuern"
    pg.locator("#fbc").click()                                                                   # Fenster zu, Sitzung bleibt
    assert pg.locator("#fbp").count() == 0 and b.get_attribute("aria-pressed") == "true"
    klick(pg, "#bfb")
    assert pg.locator("#fbp").count() == 1
    # Streamen beenden -> auch die Fernbedienung ist weg, Knopf verschwindet
    klick(pg, "#bcast")
    pg.wait_for_function("() => getComputedStyle(document.getElementById('bfb')).display === 'none'", timeout=T)
    assert pg.locator("#fbp").count() == 0 and b.get_attribute("aria-pressed") == "false"
    ende = pg.evaluate("code => fetch('/api/public/fernbedienung/zustand?code=' + code).then(r => r.status)", pfad.split("/f/")[1])
    assert ende == 200 or ende == 410                                                            # Sitzung beendet (Zustand „getrennt“ bzw. schon aufgeräumt)
    close(pg)


def test_nicht_in_firefox_safari_ohne_streamen(pw, app):
    pg = seite(pw, app, init="Object.defineProperty(window, 'PresentationRequest', {value: undefined, configurable: true});")
    assert not pg.locator("#bfb").is_visible()
    close(pg)


def test_handy_steuert_die_diashow(pw, app):
    pg = seite(pw, app, fake="{ladeZeit: 20}")
    pfad = oeffnen(pg)
    h = handy(pg, pfad)
    assert h.url.endswith("/fernbedienung.html#" + pfad.split("/f/")[1])
    warte_text(h, "#nr", r"^Foto 1 von \d+$")
    von = int(re.search(r"von (\d+)", h.inner_text("#nr")).group(1))
    assert h.inner_text("#zu") == "Die Diashow läuft"
    warte_text(pg, "#fbst", r"^Handy verbunden$")
    n0 = len(log(pg, "load"))
    # Nächstes Foto
    h.locator("#fnxt").click()
    pg.wait_for_function("() => /\\(2\\//.test(document.querySelector('#cap').textContent)", timeout=T)
    assert len(warte(pg, "load", n0 + 1)) >= n0 + 1
    warte_text(h, "#nr", r"^Foto 2 von %d$" % von)
    # Vorheriges Foto
    h.locator("#fprv").click()
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent)", timeout=T)
    warte_text(h, "#nr", r"^Foto 1 von %d$" % von)
    # Pause / Abspielen
    assert h.locator("#fpp").inner_text() == "Pause"
    h.locator("#fpp").click()
    assert h.locator("#fpp").inner_text() == "Abspielen"                                          # sofort sichtbar
    pg.wait_for_function("() => document.getElementById('bpp').getAttribute('aria-label') === 'Abspielen'", timeout=T)
    warte_text(h, "#zu", r"^Die Diashow ist angehalten$")
    h.locator("#fpp").click()
    pg.wait_for_function("() => document.getElementById('bpp').getAttribute('aria-label') === 'Pause'", timeout=T)
    warte_text(h, "#zu", r"^Die Diashow läuft$")
    # Untertitel an/aus (Schalter der Diashow, Adresse mit t=1)
    assert h.locator("#fsub").get_attribute("aria-pressed") == "false"
    h.locator("#fsub").click()
    pg.wait_for_function("() => document.getElementById('bsub').getAttribute('aria-pressed') === 'true'", timeout=T)
    assert "&t=1&" in warte(pg, "load", n0 + 3)[-1][1] or "&t=1&" in log(pg, "load")[-1][1]
    h.locator("#fsub").click()
    pg.wait_for_function("() => document.getElementById('bsub').getAttribute('aria-pressed') === 'false'", timeout=T)
    # Änderung an der Diashow (Pfeiltaste) erscheint am Handy
    pg.keyboard.press("ArrowRight")
    warte_text(h, "#nr", r"^Foto 2 von %d$" % von)
    # Streamen beenden: erst ein Tipp fragt, der zweite beendet
    h.locator("#fend").click()
    assert h.inner_text("#msg") == "Zum Beenden noch einmal tippen" and not log(pg, "stop")
    h.locator("#fend").click()
    warte(pg, "stop", 1)
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'false'", timeout=T)
    warte_text(h, "#msg", r"^Streamen beendet\. Du kannst dieses Fenster schließen\.$")
    assert all(b.is_disabled() for b in h.locator("#tasten button").all())
    assert not h.errors
    close(pg)


def test_code_ungueltig_leer_und_fernbedienung_beenden(pw, app):
    pg = seite(pw, app)
    pfad = oeffnen(pg)
    k = handy(pg, "/fernbedienung.html#abcdefghjk-1-abcdef123456")
    warte_text(k, "#msg", r"^Der Code ist ungültig\.")
    assert all(b.is_disabled() for b in k.locator("#tasten button").all())
    l = handy(pg, "/fernbedienung.html")
    warte_text(l, "#msg", r"^Kein Code\.")
    h = handy(pg, pfad)
    warte_text(h, "#nr", r"^Foto 1 von")
    pg.locator("#fbx").click()                                                                    # „Fernbedienung beenden“ an der Diashow: Streamen läuft weiter
    assert pg.locator("#fbp").count() == 0 and pg.locator("#bfb").get_attribute("aria-pressed") == "false"
    assert pg.locator("#bcast").get_attribute("aria-pressed") == "true"
    warte_text(h, "#msg", r"^Fernbedienung beendet\.")
    assert not k.errors and not l.errors and not h.errors
    close(pg)


def test_handy_390_hell_dunkel_und_sprachen(pw, app):
    pg = seite(pw, app)
    pfad = oeffnen(pg)
    for scheme in ("light", "dark"):
        h = handy(pg, pfad, scheme=scheme)
        warte_text(h, "#nr", r"^Foto 1 von")
        r = h.evaluate("() => [...document.querySelectorAll('#tasten button')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.height), b.disabled]; })")
        assert all(l >= 0 and rr <= 390 and hh >= 76 for l, rr, hh, _ in r), r                    # große Tasten, nichts außerhalb
        assert h.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
        fg = h.evaluate("() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.body).color]")
        assert fg[0] != fg[1] and (("18, 18, 18" in fg[0]) == (scheme == "dark"))
        h.locator("#fsub").click()
        assert h.locator("#fsub").get_attribute("aria-pressed") == "true"
        a = h.evaluate("() => { const s = getComputedStyle(document.getElementById('fsub')); return [s.backgroundColor, s.color]; }")
        assert a[0] != a[1]
        h.locator("#fsub").click()
    for lang, titel, ein in (("en", "Remote control", "Subtitles"), ("fr", "Télécommande", "Sous-titres"), ("es", "Mando a distancia", "Subtítulos")):
        h = handy(pg, pfad, lang=lang)
        h.wait_for_function("t => document.querySelector('h1').textContent === t", arg=titel, timeout=T)
        assert h.locator("#fsub").inner_text() == ein and h.title() == titel
        h.wait_for_function("() => /^(Photo|Foto) 1 (of|sur|de) \\d+$/.test(document.getElementById('nr').textContent)", timeout=T)
    i = (ROOT / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    for k in ("Fernbedienung", "Mit Handy steuern", "Foto {} von {}", "Die Diashow läuft", "Die Diashow ist angehalten", "Fernbedienung beenden", "Zum Beenden noch einmal tippen"):
        z = [l for l in i.splitlines() if l.startswith(k + " || ")]
        assert len(z) == 1 and len(z[0].split(" || ")) == 4, k
    close(pg)


def test_knopf_390_und_zustand_aus_dem_ui(pw, app):
    pg = seite(pw, app, width=390, height=800)
    pg.mouse.move(100, 100)
    verbinden(pg)
    r = pg.evaluate("() => { const r = document.getElementById('bfb').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, r.top >= 0, r.bottom <= innerHeight, r.width, r.height]; }")
    assert r == [True, True, True, True, 48, 48]
    pg.wait_for_function("() => getComputedStyle(document.getElementById('fsh')).display === 'none'", timeout=T)      # Hinweis „Läuft auf dem Fernseher“ deckt am Handy die zweite Knopfzeile kurz ab (wie bisher)
    klick(pg, "#bfb")
    pg.wait_for_selector("#fbp .qr svg", timeout=T)
    f = pg.evaluate("() => { const r = document.getElementById('fbp').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, r.top >= 0, r.bottom <= innerHeight]; }")
    assert f == [True, True, True, True]
    close(pg)
