"""3.83.0 (3.85.1: klassische API mit VIDEO_OUT-Filter, 3.85.2: mehrstufige Sicherung gegen Lautsprecher) – Streamen der Diashow im Browser (Google-Cast-Web-Sender) mit nachgebauter cast/chrome.cast-Umgebung (kein echtes Netz; gstatic wird abgefangen):
Knopf nur in Chromium mit Presentation API (kein Knopf, kein Skript in Firefox/Safari), Skript erst nach dem Tippen, Foto-Senden beim Blättern, Fehlertexte wie in der App,
nur Bildschirme, Beenden beim Verlassen und mit dem Knopf. NICHT mit dem echten Cast-SDK und nicht am Fernseher geprüft."""
import re

from tests.test_erinnerungen_ui import T, app, browser, close  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.test_cast_3810_ui import ON_ID, klick, setze_basis

BASIS = "http://192.168.178.230:8000"
URLRE = re.compile(r"^http://192\.168\.178\.230:8000/cast/(\d+)\.jpg\?u=&z=1920&e=\d+&s=[0-9a-f]{40}$")
SDK_URL = "https://www.gstatic.com/cv/js/sender/v1/cast_sender.js"
# Nachbau des Cast-Sender-SDK: window.__fake steuert Gerät und Ergebnisse, window.__fake.log protokolliert (bleibt für „Beenden beim Verlassen“ in sessionStorage)
FAKE_SDK = """
(function () {
  const F = window.__fake = window.__fake || {}; F.log = F.log || [];
  F.gerat = F.gerat || {friendlyName: 'Wohnzimmer', capabilities: ['video_out', 'audio_out']};
  const lg = (...a) => { F.log.push(a); };
  const ende = () => { try { sessionStorage.setItem('endCurrent', '1'); } catch (e) {} };
  window.chrome = window.chrome || {};
  const ls = [];
  chrome.cast = {AutoJoinPolicy: {ORIGIN_SCOPED: 'origin_scoped'}, Capability: {VIDEO_OUT: 'video_out', AUDIO_OUT: 'audio_out'},
    SessionRequest: function (id, caps) { this.appId = id; this.capabilities = caps; }, ApiConfig: function (sr, sl, rl, ajp) { this.sessionRequest = sr; this.sessionListener = sl; this.receiverListener = rl; this.autoJoinPolicy = ajp; },
    media: {DEFAULT_MEDIA_RECEIVER_APP_ID: 'CC1AD845', StreamType: {NONE: 'NONE'},
      MediaInfo: function (u, c) { this.contentId = u; this.contentType = c; }, PhotoMediaMetadata: function () { this.metadataType = 4; }, LoadRequest: function (m) { this.media = m; this.autoplay = true; }},
    initialize: (cfg, ok) => { F.cfg = cfg; lg('init', cfg.sessionRequest.appId, JSON.stringify(cfg.sessionRequest.capabilities), cfg.autoJoinPolicy); setTimeout(ok, 0); },
    requestSession: (ok, err, sr) => { lg('request', JSON.stringify(sr && sr.capabilities)); if (F.anfrage) { err({code: F.anfrage}); return; }
      // wie das echte SDK: Geräte ohne geforderte Fähigkeit werden (im Dialog) gar nicht angeboten, F.filter = false simuliert einen Browser, der das nicht tut
      if (F.filter !== false && (sr.capabilities || []).some(c => !(F.gerat.capabilities || []).includes(c))) { lg('keinGeraet'); err({code: 'receiver_unavailable'}); return; }
      const upd = []; let lebt = true;
      const s = {receiver: F.gerat, addUpdateListener: f => upd.push(f),
        stop: (a, b) => { lg('stop'); ende(); lebt = false; upd.forEach(f => f(false)); a && a(); },
        loadMedia: (lr, a, b) => { lg('load', lr.media.contentId, lr.media.contentType, lr.media.streamType, lr.media.metadata && lr.media.metadata.title, lr.autoplay, lr.media.metadata && lr.media.metadata.metadataType);
          if (F.stumm) return; setTimeout(() => { if (F.ladeFehler) b({code: F.ladeFehler}); else a(); }, F.ladeZeit || 0); }};
      if (F.keineSitzung) return; ok(s); }};
  setTimeout(() => window.__onGCastApiAvailable && window.__onGCastApiAvailable(true), 0);
})();
"""


def seite(pw, app, basis=BASIS, lang="de", width=1280, height=800, fake="", query="sec=15", init=""):
    setze_basis(app, basis)
    pg = browser(pw, app, width=width, height=height, wait=False, lang=lang)
    pg.sdk = []
    def sdk(route):
        pg.sdk.append(route.request.url)
        route.fulfill(status=200, content_type="text/javascript", body=FAKE_SDK)
    pg.route("https://www.gstatic.com/**", sdk)
    pg.add_init_script("window.__fake = Object.assign({}, %s);" % (fake or "{}"))
    if init:
        pg.add_init_script(init)
    pg.goto(f"{app}/slideshow.html?{query}")
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent) && !!document.querySelector('.s.on')", timeout=T)
    return pg


def log(pg, art=None):
    l = pg.evaluate("() => (window.__fake && window.__fake.log) || []")
    return [tuple(a) for a in l if art is None or a[0] == art]


def warte(pg, art, n):
    for _ in range(120):
        if len(log(pg, art)) >= n:
            return log(pg, art)
        pg.wait_for_timeout(50)
    raise AssertionError((art, n, log(pg)))


def gstatic(pg):
    return [u for u in pg.reqs if "gstatic" in u]


def verbinden(pg):
    klick(pg, "#bcast")
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'true'", timeout=T)


def test_knopf_nur_in_chromium_skript_erst_nach_tippen(pw, app):
    pg = seite(pw, app)
    b = pg.locator("#bcast")
    assert b.is_visible() and b.get_attribute("title") == "Auf Fernseher streamen" and b.get_attribute("aria-pressed") == "false"
    pg.wait_for_timeout(500)
    assert gstatic(pg) == [] and pg.evaluate("() => !document.querySelector('script[src*=gstatic]')")      # Datenschutz: vor dem Tippen kein Skript, keine Anfrage
    verbinden(pg)
    assert pg.sdk == [SDK_URL]                                                                                # erst nach dem Tippen, genau diese Adresse (CSP der Diashow erlaubt gstatic)
    assert not [e for e in pg.errors]
    assert log(pg, "init") == [("init", "CC1AD845", '["video_out"]', "origin_scoped")] and log(pg, "request") == [("request", '["video_out"]')]   # 3.85.1: nur Geräte mit Bildschirm anbieten
    close(pg)
    # Firefox/Safari (keine Presentation API) und Nicht-Chromium: kein Knopf, kein Skript, keine Anfrage
    for init in ("Object.defineProperty(window, 'PresentationRequest', {value: undefined, configurable: true});",
                 "Object.defineProperty(navigator, 'userAgent', {value: 'Mozilla/5.0 (X11; Linux x86_64; rv:130.0) Gecko/20100101 Firefox/130.0', configurable: true});",
                 "Object.defineProperty(navigator, 'userAgent', {value: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/130.0 Mobile/15E148 Safari/604.1', configurable: true});"):
        pg = seite(pw, app, init=init)
        assert not pg.locator("#bcast").is_visible()
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(500)
        assert gstatic(pg) == [] and not [u for u in pg.reqs if "/api/cast/" in u or "/cast/" in u]
        close(pg)


def test_foto_senden_blaettern_ersetzen_beenden(pw, app):
    pg = seite(pw, app, fake="{ladeZeit: 250}")
    assert log(pg, "load") == []
    verbinden(pg)
    assert "Wohnzimmer" in pg.locator("#bcast").get_attribute("title") and pg.inner_text("#castb") == "Fernseher: Wohnzimmer" and pg.locator("#castb").is_visible()
    s = warte(pg, "load", 1)[0]
    m = URLRE.match(s[1])
    assert m, s[1]
    assert s[2] == "image/jpeg" and s[3] == "NONE" and s[5] is True and s[6] == 4 and s[4] is not None
    erst = int(m.group(1))
    assert erst == pg.evaluate(ON_ID)                                            # das Foto, das im Browser steht, steht auch am Fernseher
    for _ in range(4):                                                           # schnelles Weiterschalten: nur das letzte wird noch geschickt, keine Fehlermeldung
        pg.keyboard.press("ArrowRight")
    pg.wait_for_function("() => /\\(5\\//.test(document.getElementById('cap').textContent)", timeout=T)
    pg.wait_for_timeout(900)
    l = log(pg, "load")
    letzt = int(URLRE.match(l[-1][1]).group(1))
    assert [int(URLRE.match(x[1]).group(1)) for x in l].count(letzt) == 1
    assert len(l) <= 3 and letzt != erst
    assert not pg.locator("#fsh").is_visible() or "erreicht" not in pg.inner_text("#fsh")
    # Tippen bei Verbindung beendet die Sitzung (session.stop)
    klick(pg, "#bcast")
    assert log(pg, "stop") == [("stop",)]
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'false'", timeout=T)
    assert not pg.locator("#castb").is_visible()
    n = len(log(pg, "load"))
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(500)
    assert len(log(pg, "load")) == n                                              # nach dem Beenden wird nichts mehr geschickt
    close(pg)


def test_verlassen_beendet_sitzung(pw, app):
    pg = seite(pw, app)
    verbinden(pg)
    warte(pg, "load", 1)
    pg.goto(f"{app}/api/version")                                                 # Diashow verlassen (pagehide)
    assert pg.evaluate("() => sessionStorage.getItem('endCurrent')") == "1"
    pg.browser_.close()
    pg = seite(pw, app)                                                           # nie verbunden: nichts zu beenden
    pg.goto(f"{app}/api/version")
    assert pg.evaluate("() => sessionStorage.getItem('endCurrent')") is None
    pg.browser_.close()


def test_nur_bildschirme_abbruch_und_fehler(pw, app):
    # 3.85.1: Lautsprecher wird gar nicht angeboten (Filter VIDEO_OUT): keine Sitzung, nichts gesendet
    pg = seite(pw, app, fake="{gerat: {friendlyName: 'Küche', capabilities: ['audio_out']}}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /fehlgeschlagen/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert log(pg, "keinGeraet") and log(pg, "load") == [] and log(pg, "stop") == []
    close(pg)
    # zweite Sicherung (Browser wendet den Filter nicht an): Sitzung wird sofort beendet, Meldung wie in der App (DE und EN)
    pg = seite(pw, app, fake="{filter: false, gerat: {friendlyName: 'Küche', capabilities: ['audio_out']}}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /keinen Bildschirm/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher. (Küche (audio_out))" and log(pg, "stop") == [("stop",)]
    assert pg.locator("#bcast").get_attribute("aria-pressed") == "false" and log(pg, "load") == []
    close(pg)
    pg = seite(pw, app, lang="en", fake="{filter: false, gerat: {friendlyName: 'Kitchen', capabilities: ['audio_out']}}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /no screen/.test(document.getElementById('fsh').textContent)", timeout=T)
    close(pg)
    # Auswahl abgebrochen: keine Meldung, Knopf wieder aus
    pg = seite(pw, app, fake="{anfrage: 'cancel'}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'false' && getComputedStyle(document.getElementById('castb')).display === 'none'", timeout=T)
    pg.wait_for_timeout(300)
    assert not pg.locator("#fsh").is_visible() and len(log(pg, "request")) == 1
    close(pg)
    # anderer Fehler der Geräteauswahl und Fehler beim Laden (Code sichtbar)
    pg = seite(pw, app, fake="{anfrage: 'receiver_unavailable'}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /fehlgeschlagen/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "Verbindung zum Fernseher fehlgeschlagen"
    close(pg)
    pg = seite(pw, app, fake="{ladeFehler: 'load_media_failed'}")
    verbinden(pg)
    pg.wait_for_function("() => /erreicht den Server/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == f"Der Fernseher erreicht den Server unter {BASIS} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse. (Code: load_media_failed)"
    close(pg)
    pg = seite(pw, app, lang="en", fake="{ladeFehler: 'load_media_failed'}")
    verbinden(pg)
    pg.wait_for_function("() => /cannot reach the server/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert BASIS in pg.inner_text("#fsh") and "load_media_failed" in pg.inner_text("#fsh")
    close(pg)


def test_sdk_nicht_ladbar_und_heimnetz_adresse(pw, app):
    # Skript nicht erreichbar: verständliche Meldung mit Grund, Knopf bleibt bedienbar
    setze_basis(app, BASIS)
    pg = browser(pw, app, wait=False)
    pg.goto(f"{app}/slideshow.html?sec=15")                                      # ohne Abfangen: gstatic wird vom Test-Proxy abgewiesen
    pg.wait_for_function("() => !!document.querySelector('.s.on')", timeout=T)
    klick(pg, "#bcast")
    pg.wait_for_function("() => /nicht möglich/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert "Grund: laden" in pg.inner_text("#fsh") and pg.locator("#bcast").get_attribute("aria-pressed") == "false"
    close(pg)
    # keine Heimnetz-Adresse (oder nur Seitenadresse 127.0.0.1): nichts geht an den Fernseher, dieselbe Meldung wie in der App
    pg = seite(pw, app, basis="")
    pg.evaluate("() => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (String(u).includes('/api/cast/urls')) { const j = await r.json(); j.basis = ''; j.basis_quelle = 'keine'; return new Response(JSON.stringify(j), {status: 200, headers: {'content-type': 'application/json'}}); } return r; }; }")
    verbinden(pg)
    pg.wait_for_function("() => /Heimnetz-Adresse des Servers/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert "Verwaltung" in pg.inner_text("#fsh") and log(pg, "load") == []
    close(pg)


def test_handy_breite_und_dunkel(pw, app):
    pg = seite(pw, app, width=390, height=800)
    pg.mouse.move(100, 100)
    assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
    r = pg.evaluate("() => { const r = document.getElementById('bcast').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, r.width, r.height]; }")
    assert r == [True, True, 48, 48]
    close(pg)


def test_texte_und_doku_3830():
    """Verwaltungskarte, Handbuch und Versionsnotiz nennen die Browser-Variante und ihre Grenzen; vier Sprachen."""
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    v = (root / "app" / "static" / "js" / "33-verwaltung.js").read_text(encoding="utf-8")
    assert "Die Adresse gilt auch für das Streamen im Browser. Im Browser nur Chrome oder Edge (mit HTTPS-Adresse), im selben WLAN wie der Fernseher." in v
    i = (root / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    z = [l for l in i.splitlines() if l.startswith("Die Adresse gilt auch für das Streamen im Browser.")]
    assert len(z) == 1 and len(z[0].split(" || ")) == 4
    h = (root / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Streamen im Browser (ab 3.83.0)" in h and "nicht über Tailscale" in h and "erst beim Tippen" in h and "Nur Chrome und Edge" in h
    n = (root / "docs" / "versionen" / "3.83.0.md").read_text(encoding="utf-8")
    assert n.startswith("# 3.83.0") and "Nicht auf Gerät" in n and "Testanleitung in 3 Schritten" in n


ZEIT = "window.__castZeit = {gesamt: 1500, probe: 700};"      # Zeitgrenzen im Test verkürzt (echt: 25 s und 8 s)


def aus(pg):
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'false' && getComputedStyle(document.getElementById('castb')).display === 'none'", timeout=T)


def test_3852_lautsprecher_mit_audio_out_und_mini_bezeichnung(pw, app):
    # (a) capabilities ['audio_out'], Browser filtert nicht: beendet, Meldung mit Gerätebezeichnung und Fähigkeit in Klammern
    pg = seite(pw, app, fake="{filter: false, gerat: {friendlyName: 'Google Home Mini', capabilities: ['audio_out']}}", init=ZEIT)
    klick(pg, "#bcast")
    pg.wait_for_function("() => /keinen Bildschirm/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher. (Google Home Mini (audio_out))"
    assert log(pg, "stop") == [("stop",)] and log(pg, "load") == []
    aus(pg)
    close(pg)


def test_3852_ohne_capabilities_ladefehler(pw, app):
    # (b) keine Angabe: erstes Foto als Probe; Fehler -> beendet, „kann keine Fotos zeigen“ mit Code, nie „Läuft auf dem Fernseher“
    pg = seite(pw, app, fake="{filter: false, ladeFehler: 'load_media_failed', gerat: {friendlyName: 'Mini'}}", init=ZEIT)
    klick(pg, "#bcast")
    pg.wait_for_function("() => /keine Fotos/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "Dieses Gerät kann keine Fotos zeigen. Wähle einen Fernseher. (Mini, Code: load_media_failed)"
    assert len(log(pg, "load")) == 1 and log(pg, "stop") == [("stop",)]
    aus(pg)
    close(pg)
    pg = seite(pw, app, lang="en", fake="{filter: false, ladeFehler: 'load_media_failed', gerat: {friendlyName: 'Mini', capabilities: []}}", init=ZEIT)
    klick(pg, "#bcast")
    pg.wait_for_function("() => /cannot show photos/.test(document.getElementById('fsh').textContent)", timeout=T)
    close(pg)


def test_3852_ohne_capabilities_ohne_rueckmeldung(pw, app):
    # (b) Probe-Foto: Gerät antwortet nie -> nach der Probezeit Abbruch
    pg = seite(pw, app, fake="{filter: false, stumm: true, gerat: {friendlyName: 'Mini'}}", init=ZEIT)
    klick(pg, "#bcast")
    pg.wait_for_function("() => /keine Fotos/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert "Code: zeit" in pg.inner_text("#fsh") and log(pg, "stop") == [("stop",)]
    aus(pg)
    close(pg)
    # (c) Gesamt-Zeitgrenze: requestSession meldet sich nie (wie am Google Home Mini) -> Meldung, Knopf aus, spätere Sitzung wird beendet
    pg = seite(pw, app, fake="{keineSitzung: true}", init=ZEIT)
    klick(pg, "#bcast")
    assert pg.locator("#castb").is_visible() and pg.inner_text("#castb") == "Verbinde mit dem Fernseher …"
    pg.wait_for_function("() => /nicht möglich/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "Verbindung zum Gerät nicht möglich."
    aus(pg)
    assert log(pg, "load") == []
    close(pg)


def test_3852_fernseher_mit_video_out_bleibt_verbunden(pw, app):
    pg = seite(pw, app, fake="{ladeZeit: 100, gerat: {friendlyName: 'Wohnzimmer', capabilities: ['video_out', 'audio_out']}}", init=ZEIT)
    verbinden(pg)
    warte(pg, "load", 1)
    pg.wait_for_timeout(2000)                                                      # länger als beide verkürzten Zeitgrenzen
    assert pg.locator("#bcast").get_attribute("aria-pressed") == "true" and pg.inner_text("#castb") == "Fernseher: Wohnzimmer"
    assert log(pg, "stop") == [] and "Bildschirm" not in pg.inner_text("#fsh") and "nicht möglich" not in pg.inner_text("#fsh")
    close(pg)
    # Fernseher ohne Fähigkeitsangabe, Probe-Foto klappt: bleibt verbunden, Meldung „Läuft auf dem Fernseher“, Foto nur einmal geschickt
    pg = seite(pw, app, fake="{filter: false, ladeZeit: 100, gerat: {friendlyName: 'Küche'}}", init=ZEIT)
    verbinden(pg)
    pg.wait_for_function("() => /Läuft auf dem Fernseher: Küche/.test(document.getElementById('fsh').textContent)", timeout=T)
    pg.wait_for_timeout(2000)
    assert pg.inner_text("#castb") == "Fernseher: Küche" and log(pg, "stop") == [] and len(log(pg, "load")) == 1
    close(pg)
