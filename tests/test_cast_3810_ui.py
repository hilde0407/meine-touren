"""3.81.0 – „Auf Fernseher streamen“ (Browser, Chromium, Bridge als Mock): Der Knopf erscheint nur, wenn die Android-App window.MTCast bereitstellt (Browser/Desktop: kein Knopf, keine Anfrage);
Klick öffnet die Geräteauswahl (start), nach „verbunden“ geht jedes angezeigte Foto mit einer signierten Adresse an senden (Weiter, Zurück, Wischen, Pause hält an, Tempo ändert nichts am Foto);
die Adresse ist ohne Anmeldung ladbar (CORS); Fehler „Adresse nicht erreichbar“ / „Fernseher kann nicht laden“ zeigen eine verständliche Meldung; Schließen/Verlassen beendet die Sitzung."""
import re
import urllib.request

from tests.test_erinnerungen_ui import T, app, browser, close  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401

ON_ID = "() => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m ? +m[1] : 0; }"
# Mock der Android-Brücke: protokolliert jeden Aufruf (überlebt das Verlassen der Seite über window.mtlog), senden() antwortet mit window.__ret
MOCK = """
window.__ret = 'ok'; window.__st = 'aus';
window.MTCast = {
  verfuegbar: () => true,
  status: () => JSON.stringify({zustand: window.__st, geraet: window.__st === 'verbunden' ? 'Wohnzimmer' : '', fehler: ''}),
  start: () => { window.mtlog && window.mtlog('start'); },
  senden: (u, t) => { window.mtlog && window.mtlog('senden', u, t); return window.__ret; },
  stop: () => { window.mtlog && window.mtlog('stop'); try { sessionStorage.setItem('stop', '1'); } catch (e) {} }
};
"""
URLRE = re.compile(r"^http://127\.0\.0\.1:\d+/cast/(\d+)\.jpg\?u=&z=1920&e=\d+&s=[0-9a-f]{40}$")


def seite(pw, app, mock=True, width=1280, height=800, lang="de", query="sec=15"):
    pg = browser(pw, app, width=width, height=height, wait=False, lang=lang)
    pg.log = []
    pg.expose_function("mtlog", lambda *a: pg.log.append(a))
    if mock:
        pg.add_init_script(MOCK)
    pg.goto(f"{app}/slideshow.html?{query}")
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent) && !!document.querySelector('.s.on')", timeout=T)
    return pg


def klick(pg, sel):
    pg.mouse.move(60 + (hash(sel) % 40), 60)          # Mausbewegung blendet die Leiste ein
    pg.locator(sel).click()


def verbinden(pg, geraet="Wohnzimmer", **extra):
    pg.evaluate("g => { window.__st = 'verbunden'; window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'verbunden', geraet: g, fehler: ''}})); }", geraet)


def sendungen(pg):
    return [a for a in pg.log if a[0] == "senden"]


def warte_senden(pg, n):
    for _ in range(100):
        if len(sendungen(pg)) >= n:
            return sendungen(pg)
        pg.wait_for_timeout(50)
    raise AssertionError((n, pg.log))


def test_ohne_bruecke_kein_knopf_keine_anfrage(pw, app):
    pg = seite(pw, app, mock=False)
    assert pg.locator("#bcast").count() == 1 and not pg.locator("#bcast").is_visible()
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(600)
    assert not [u for u in pg.reqs if "/api/cast/" in u or "/cast/" in u]
    close(pg)
                                                                                      # Brücke vorhanden, aber nicht verfügbar (kein Google Play): ebenfalls kein Knopf
    pg = browser(pw, app, wait=False)
    pg.add_init_script("window.MTCast = {verfuegbar: () => false, status: () => '{}', start() {}, senden: () => 'nicht-verfuegbar', stop() {}};")
    pg.goto(f"{app}/slideshow.html?sec=15")
    pg.wait_for_function("() => !!document.querySelector('.s.on')", timeout=T)
    assert not pg.locator("#bcast").is_visible()
    close(pg)


def test_knopf_klick_verbinden_senden_steuern(pw, app):
    pg = seite(pw, app)
    b = pg.locator("#bcast")
    assert b.is_visible() and b.get_attribute("title") == "Auf Fernseher streamen" and b.get_attribute("aria-pressed") == "false" and b.locator("svg").count() == 1
    assert pg.evaluate("() => { const r = document.getElementById('bcast').getBoundingClientRect(); return [r.width, r.height]; }") == [48, 48]
    assert sendungen(pg) == []                                                         # vor dem Verbinden wird nichts geschickt
    klick(pg, "#bcast")
    assert ("start",) in pg.log
    pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'verbinde', geraet: '', fehler: ''}}))")
    assert "Verbinde" in pg.inner_text("#castb")
    verbinden(pg)
    s = warte_senden(pg, 1)
    assert len(s) == 1
    m = URLRE.match(s[0][1])
    assert m, s[0][1]
    erst = int(m.group(1))
    assert erst == pg.evaluate(ON_ID) and s[0][2] is not None                           # das Foto, das am Handy steht, steht auch am Fernseher
    assert b.get_attribute("aria-pressed") == "true" and "Wohnzimmer" in b.get_attribute("title") and pg.inner_text("#castb") == "Fernseher: Wohnzimmer" and pg.locator("#castb").is_visible()
    assert "Wohnzimmer" in pg.inner_text("#fsh")
    # die signierte Adresse ist ohne Anmeldung ladbar (hier: ohne Cookies) und trägt CORS
    with urllib.request.urlopen(s[0][1], timeout=20) as r:
        assert r.status == 200 and r.headers["content-type"] == "image/jpeg" and r.headers["access-control-allow-origin"] == "*"
        assert len(r.read()) > 500
    # Weiter / Zurück / Wischen / Tastatur
    klick(pg, "#bnxt")
    s = warte_senden(pg, 2)
    zweit = int(URLRE.match(s[1][1]).group(1))
    assert zweit != erst
    pg.wait_for_function("p => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m && +m[1] !== p; }", arg=erst, timeout=T)
    assert pg.evaluate(ON_ID) == zweit
    klick(pg, "#bprv")
    s = warte_senden(pg, 3)
    assert int(URLRE.match(s[2][1]).group(1)) == erst
    # Pause: es kommt nichts Neues (der Fernseher bleibt stehen), Weiter von Hand geht weiter
    klick(pg, "#bpp")
    pg.wait_for_timeout(500)
    assert len(sendungen(pg)) == 3
    klick(pg, "#bspd")                                                                  # Tempo ändert nichts am Foto
    pg.wait_for_timeout(300)
    assert len(sendungen(pg)) == 3
    pg.keyboard.press("ArrowRight")
    s = warte_senden(pg, 4)
    assert int(URLRE.match(s[3][1]).group(1)) == zweit
    pg.keyboard.press("ArrowLeft")
    s = warte_senden(pg, 5)
    assert int(URLRE.match(s[4][1]).group(1)) == erst
    # automatisches Weiterschalten im Takt der Diashow (Tempo 3 s): Fernseher folgt
    klick(pg, "#bpp")                                                                   # Abspielen
    assert pg.locator("#bpp").get_attribute("title") == "Pause"
    n = len(sendungen(pg))
    assert pg.inner_text("#bspd") == "3 s"                                              # Tempo-Knopf von oben: 15 s -> 3 s
    for _ in range(300):
        if len(sendungen(pg)) > n:
            break
        pg.wait_for_timeout(100)
    assert len(sendungen(pg)) > n, pg.log
    # Foto-Adressen werden nicht für jedes Foto neu angefordert: höchstens ein Aufruf je 10 Fotos
    assert len([u for u in pg.reqs if u.endswith("/api/cast/urls")]) <= 2
    # Trennung vom Fernseher (z. B. Fernseher ausgeschaltet): Knopf aus, Hinweis, nichts mehr senden
    n = len(sendungen(pg))
    pg.evaluate("() => { window.__st = 'aus'; window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'aus', geraet: '', fehler: ''}})); }")
    assert b.get_attribute("aria-pressed") == "false" and not pg.locator("#castb").is_visible() and "getrennt" in pg.inner_text("#fsh")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(400)
    assert len(sendungen(pg)) == n
    close(pg)


def test_klick_bei_verbundenem_fernseher_beendet(pw, app):
    pg = seite(pw, app)
    verbinden(pg)
    warte_senden(pg, 1)
    klick(pg, "#bcast")
    assert ("stop",) in pg.log and ("start",) not in pg.log
    close(pg)


def test_verlassen_beendet_sitzung_und_ohne_verbindung_nicht(pw, app):
    """Der echte Aufruf in der WebView ist synchron; der Mock merkt ihn in sessionStorage (überlebt die Navigation innerhalb derselben Herkunft)."""
    pg = seite(pw, app)
    verbinden(pg)
    warte_senden(pg, 1)
    pg.goto(f"{app}/api/version")                                                       # Seite verlassen (pagehide)
    assert pg.evaluate("() => sessionStorage.getItem('stop')") == "1"
    pg.browser_.close()
    pg = seite(pw, app)                                                                 # nie verbunden: nichts zu beenden
    pg.goto(f"{app}/api/version")
    assert pg.evaluate("() => sessionStorage.getItem('stop')") is None
    pg.browser_.close()


def test_bereits_verbunden_beim_oeffnen(pw, app):
    pg = browser(pw, app, wait=False)
    pg.log = []
    pg.expose_function("mtlog", lambda *a: pg.log.append(a))
    pg.add_init_script(MOCK + "window.__st = 'verbunden';")
    pg.goto(f"{app}/slideshow.html?sec=15")
    pg.wait_for_function("() => !!document.querySelector('.s.on')", timeout=T)
    s = warte_senden(pg, 1)
    assert URLRE.match(s[0][1]) and pg.locator("#bcast").get_attribute("aria-pressed") == "true"
    close(pg)


def test_fehler_adresse_und_laden_verstaendlich(pw, app):
    pg = seite(pw, app)
    pg.evaluate("() => { window.__ret = 'adresse:vpn'; }")
    verbinden(pg)
    warte_senden(pg, 1)
    pg.wait_for_function("() => /nicht erreichbar/.test(document.getElementById('fsh').textContent)", timeout=T)
    t = pg.inner_text("#fsh")
    assert "127.0.0.1" in t and "Heimnetz" in t and "VPN" in t and pg.locator("#fsh").is_visible()
    close(pg)
    pg = seite(pw, app)                                                                  # der Empfänger meldet „Bild nicht ladbar“
    verbinden(pg)
    warte_senden(pg, 1)
    pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'verbunden', geraet: 'Wohnzimmer', fehler: 'laden'}}))")
    pg.wait_for_function("() => /Fotos nicht laden/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert "Heimnetz" in pg.inner_text("#fsh") and pg.locator("#bcast").get_attribute("aria-pressed") == "true"      # Verbindung bleibt, Meldung erklärt
    close(pg)
    pg = seite(pw, app)                                                                  # Verbinden fehlgeschlagen / Cast nicht möglich
    pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'fehler', geraet: '', fehler: 'verbinden'}}))")
    assert "fehlgeschlagen" in pg.inner_text("#fsh") and pg.locator("#bcast").get_attribute("aria-pressed") == "false"
    pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'fehler', geraet: '', fehler: 'nicht-verfuegbar'}}))")
    assert "nicht möglich" in pg.inner_text("#fsh")
    assert sendungen(pg) == []
    close(pg)


def test_handy_und_englisch(pw, app):
    pg = seite(pw, app, width=390, height=800, lang="en")
    b = pg.locator("#bcast")
    assert b.get_attribute("title") == "Cast to TV"
    pg.mouse.move(100, 60)
    ids = ["bprv", "bpp", "bnxt", "bspd", "bcast", "bfs", "bx"]
    box = {i: pg.locator("#" + i).bounding_box() for i in ids}
    assert all(bx["width"] >= 48 and bx["x"] >= 0 and bx["x"] + bx["width"] <= 390 for bx in box.values()), box
    assert len({round(bx["y"]) for bx in box.values()}) <= 2                            # sieben Knöpfe passten in eine Zeile, mit dem achten (Fernseher) bricht die Leiste in zwei Zeilen um – ohne Überlauf
    assert pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") == 0
    verbinden(pg)
    warte_senden(pg, 1)
    assert "TV: Wohnzimmer" in pg.inner_text("#castb") and "Stop casting" in b.get_attribute("title")
    close(pg)
