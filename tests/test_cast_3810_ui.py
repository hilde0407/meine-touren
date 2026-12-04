"""3.81.0 – „Auf Fernseher streamen“ (Browser, Chromium, Bridge als Mock): Der Knopf erscheint nur, wenn die Android-App window.MTCast bereitstellt (Browser/Desktop: kein Knopf, keine Anfrage);
Klick öffnet die Geräteauswahl (start), nach „verbunden“ geht jedes angezeigte Foto mit einer signierten Adresse an senden (Weiter, Zurück, Wischen, Pause hält an, Tempo ändert nichts am Foto);
die Adresse ist ohne Anmeldung ladbar (CORS); Fehler „Adresse nicht erreichbar“ / „Fernseher kann nicht laden“ zeigen eine verständliche Meldung; Schließen/Verlassen beendet die Sitzung."""
import json
import re
import urllib.request

from tests.test_erinnerungen_ui import T, app, browser, close  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.helpers_ui import standbild

ON_ID = "() => { const e = document.querySelector('.s.on'); const m = e && /\\/pic\\/(\\d+)/.exec(e.style.backgroundImage); return m ? +m[1] : 0; }"
# Mock der Android-Brücke: protokolliert jeden Aufruf (überlebt das Verlassen der Seite über window.mtlog), senden() antwortet mit window.__ret
MOCK = """
window.__ret = 'ok'; window.__st = 'aus';
window.MTCast = {
  verfuegbar: () => true,
  status: () => JSON.stringify({zustand: window.__st, geraet: window.__st === 'verbunden' ? 'Wohnzimmer' : '', fehler: ''}),
  start: () => { window.mtlog && window.mtlog('start'); },
  basis: (b, q) => { window.mtlog && window.mtlog('basis', b, q); return 'ok'; },
  senden: (u, t) => { window.mtlog && window.mtlog('senden', u, t); return window.__ret; },
  stop: () => { window.mtlog && window.mtlog('stop'); try { sessionStorage.setItem('stop', '1'); } catch (e) {} }
};
"""
# 3.83.0: Browser ohne Presentation API (wie Firefox/Safari) – sonst bietet die Diashow in Chromium seit 3.83.0 den Web-Sender an (test_cast_web_3830_ui.py)
KEIN_WEBCAST = "try { Object.defineProperty(window, 'PresentationRequest', {value: undefined, configurable: true}); } catch (e) {}"
URLRE = re.compile(r"^http://127\.0\.0\.1:\d+/cast/(\d+)\.jpg\?u=&z=1920&e=\d+&s=[0-9a-f]{40}$")


def setze_basis(app, wert):
    """Heimnetz-Adresse für den Fernseher (Einstellung cast_basis); ohne Eintrag wäre sie die LAN-IP dieses Rechners."""
    rq = urllib.request.Request(app + "/api/settings", data=json.dumps({"cast_basis": wert}).encode(), headers={"content-type": "application/json"}, method="POST")
    urllib.request.urlopen(rq, timeout=15).read()


def seite(pw, app, mock=True, width=1280, height=800, lang="de", query="sec=15", basis=None):
    setze_basis(app, app if basis is None else basis)
    pg = browser(pw, app, width=width, height=height, wait=False, lang=lang)
    pg.log = []
    pg.expose_function("mtlog", lambda *a: pg.log.append(a))
    if mock:
        pg.add_init_script(MOCK)
    else:
        pg.add_init_script(KEIN_WEBCAST)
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
    pg.add_init_script(KEIN_WEBCAST)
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
    setze_basis(app, app)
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
    pg.wait_for_function("() => /erreicht den Server/.test(document.getElementById('fsh').textContent)", timeout=T)
    t = pg.inner_text("#fsh")
    assert t == f"Der Fernseher erreicht den Server unter {app} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse." and pg.locator("#fsh").is_visible()
    close(pg)
    pg = seite(pw, app, lang="en")                                                       # Übersetzung (EN)
    pg.evaluate("() => { window.__ret = 'adresse:nicht-privat'; }")
    verbinden(pg)
    pg.wait_for_function("() => /cannot reach the server/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert app in pg.inner_text("#fsh") and "home network address" in pg.inner_text("#fsh")
    close(pg)
    pg = seite(pw, app)                                                                  # der Empfänger meldet „Bild nicht ladbar“
    verbinden(pg)
    warte_senden(pg, 1)
    pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'verbunden', geraet: 'Wohnzimmer', fehler: 'laden'}}))")
    pg.wait_for_function("() => /erreicht den Server/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert app in pg.inner_text("#fsh") and "Heimnetz-Adresse" in pg.inner_text("#fsh") and pg.locator("#bcast").get_attribute("aria-pressed") == "true"      # Verbindung bleibt, Meldung erklärt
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
    standbild(pg)                                                                         # Ken-Burns-Zoom der Folie hält an: sonst 1 px Überlauf je nach Zeitpunkt (langsame CI)
    assert pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") == 0
    verbinden(pg)
    warte_senden(pg, 1)
    assert "TV: Wohnzimmer" in pg.inner_text("#castb") and "Stop casting" in b.get_attribute("title")
    close(pg)


def test_heimnetz_basis_statt_app_adresse(pw, app):
    """3.82.1: Die Fotos gehen mit der Heimnetz-Adresse des Servers an den Fernseher, nicht mit der Adresse, mit der die Seite geöffnet ist (z. B. Tailscale); die App bekommt die Basis vorher genannt."""
    pg = seite(pw, app, basis="http://192.168.178.230:8000")
    verbinden(pg)
    s = warte_senden(pg, 1)
    assert re.match(r"^http://192\.168\.178\.230:8000/cast/\d+\.jpg\?u=&z=1920&e=\d+&s=[0-9a-f]{40}$", s[0][1]), s[0][1]
    b = [a for a in pg.log if a[0] == "basis"]
    assert b and b[0][1:] == ("http://192.168.178.230:8000", "einstellung") and pg.log.index(b[0]) < pg.log.index(s[0])      # basis() vor dem ersten senden()
    close(pg)
    # keine Einstellung: die automatisch ermittelte Basis (hier: LAN-IP des Rechners oder keine) – nie die Seitenadresse als „einstellung“
    pg = seite(pw, app, basis="")
    verbinden(pg)
    s = warte_senden(pg, 1)
    b = [a for a in pg.log if a[0] == "basis"][0]
    assert b[2] in ("auto", "keine")
    assert (s[0][1].startswith(b[1] + "/cast/") if b[1] else s[0][1].startswith(app + "/cast/"))                              # ohne Basis: wie bisher die Seitenadresse
    close(pg)


def test_keine_heimnetz_adresse_meldung(pw, app):
    """Keine Basis ermittelbar und die App lehnt die Seitenadresse ab: klare Meldung mit Hinweis auf die Verwaltung."""
    pg = seite(pw, app, basis="")
    pg.evaluate("() => { window.__ret = 'adresse:vpn'; }")
    pg.evaluate("() => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (String(u).includes('/api/cast/urls')) { const j = await r.json(); j.basis = ''; j.basis_quelle = 'keine'; return new Response(JSON.stringify(j), {status: 200, headers: {'content-type': 'application/json'}}); } return r; }; }")
    verbinden(pg)
    pg.wait_for_function("() => /Heimnetz-Adresse des Servers/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert "Verwaltung" in pg.inner_text("#fsh") and "ermittelt" in pg.inner_text("#fsh")
    close(pg)


def test_verwaltung_heimnetz_adresse_pruefen(pw, app):
    """3.82.1: Verwaltung → Fotos → „Fernseher (Diashow)“ (bis 3.98.0 unter „Handy & App“): Eingabe speichern und „Adresse für den Fernseher prüfen“ (der Server fragt sich selbst unter dieser Adresse an)."""
    for width in (390, 1280):
        setze_basis(app, "")
        pg = browser(pw, app, width=width, height=900, wait=False)
        pg.goto(app + "/#/admin?tab=fotos")
        pg.wait_for_selector("#castbox", timeout=T)
        assert pg.locator("#castbox").is_visible() and pg.locator("#castb-in").input_value() == ""
        assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
        pg.fill("#castb-in", app)
        pg.click("#castb-test")                                                         # speichert vorher selbst
        pg.wait_for_function("() => /antwortet dort/.test(document.getElementById('castb-msg').textContent)", timeout=T)
        t = pg.inner_text("#castb-msg")
        assert t.startswith(f"Adresse für den Fernseher: {app} (eingetragen). Der Server antwortet dort (")
        assert json.loads(urllib.request.urlopen(app + "/api/settings", timeout=15).read())["cast_basis"] == app
        pg.fill("#castb-in", "http://127.0.0.1:9")                                       # hier lauscht nichts
        pg.click("#castb-test")
        pg.wait_for_function("() => /antwortet dort nicht/.test(document.getElementById('castb-msg').textContent)", timeout=T)
        assert not pg.errors
        close(pg)
    setze_basis(app, "")


def test_fehler_laden_mit_code_3822(pw, app):
    """3.82.3: Meldet die App einen Code (detail), steht er in der Meldung (nur harmlose Zeichen); ohne detail bleibt der Text wie bisher; EN/FR/ES übersetzt."""
    for lang, teil in (("de", "(Code: S2100/E905/LOAD_FAILED)"), ("en", "(code: S2100/E905/LOAD_FAILED)"), ("fr", "(code : S2100/E905/LOAD_FAILED)"), ("es", "(código: S2100/E905/LOAD_FAILED)")):
        pg = seite(pw, app, lang=lang)
        verbinden(pg)
        warte_senden(pg, 1)
        pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'verbunden', geraet: 'Wohnzimmer', fehler: 'laden', detail: 'S2100/E905/LOAD_FAILED<> '}}))")
        pg.wait_for_function("() => document.getElementById('fsh').textContent.length > 20 && /S2100/.test(document.getElementById('fsh').textContent)", timeout=T)
        t = pg.inner_text("#fsh")
        assert t.endswith(teil) and app in t and "<" not in t, (lang, t)
        close(pg)


def test_kein_bildschirm_3824(pw, app):
    """3.82.4: Meldet die App „kein-bildschirm“ (Gerät ohne Bildschirm verbunden und sofort beendet), zeigt die Diashow die Meldung in allen vier Sprachen; Streamen bleibt aus."""
    for lang, text in (("de", "Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher."), ("en", "This device has no screen. Choose a TV."),
                       ("fr", "Cet appareil n’a pas d’écran. Choisissez un téléviseur."), ("es", "Este dispositivo no tiene pantalla. Elige un televisor.")):
        pg = seite(pw, app, lang=lang)
        pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'fehler', geraet: '', fehler: 'kein-bildschirm', detail: ''}}))")
        pg.wait_for_function("t => document.getElementById('fsh').textContent === t", arg=text, timeout=T)
        assert not sendungen(pg) and not pg.errors
        close(pg)
