"""3.83.0 (3.87.1: Cast-Protokoll, Zeitgrenzen; 3.85.1: klassische API mit VIDEO_OUT-Filter, 3.85.2: mehrstufige Sicherung gegen Lautsprecher) – Streamen der Diashow im Browser (Google-Cast-Web-Sender) mit nachgebauter cast/chrome.cast-Umgebung (kein echtes Netz; gstatic wird abgefangen):
Knopf nur in Chromium mit Presentation API (kein Knopf, kein Skript in Firefox/Safari), Skript erst nach dem Tippen, Foto-Senden beim Blättern, Fehlertexte wie in der App,
nur Bildschirme, Beenden beim Verlassen und mit dem Knopf. NICHT mit dem echten Cast-SDK und nicht am Fernseher geprüft."""
import re

from tests.test_erinnerungen_ui import T, app, browser, close  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.helpers_ui import ruhig, standbild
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
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent) && !!document.querySelector('.s.on')", timeout=4 * T)
    return pg


def log(pg, art=None):
    l = pg.evaluate("() => (window.__fake && window.__fake.log) || []")
    return [tuple(a) for a in l if art is None or a[0] == art]


def warte(pg, art, n):
    """Wartet bis zu T ms (Wanduhr) auf n Einträge `art` im Protokoll der Cast-Brücke (früher 120 Runden zu 50 ms: unter Last dauert jede Runde länger, das Ende kam aber nicht später)."""
    import time
    end = time.time() + T / 1000
    while True:
        l = log(pg, art)
        if len(l) >= n:
            return l
        if time.time() > end:
            raise AssertionError((art, n, log(pg)))
        pg.wait_for_timeout(50)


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
    pg.wait_for_function("() => document.getElementById('castb').textContent.trim() === 'Fernseher: Wohnzimmer'", timeout=T)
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
    pg.wait_for_function("(js) => { const l = ((window.__fake && window.__fake.log) || []).filter(a => a[0] === 'load'); const m = l.length && /\\/cast\\/(\\d+)\\.jpg/.exec(l[l.length - 1][1]); return !!m && +m[1] === (%s)(); }" % ON_ID, timeout=T)       # das letzte Foto ist am Fernseher angekommen (statt fest 0,9 s zu warten)
    ruhig(lambda: len(log(pg, "load")), 500)                                    # und es kommt nichts mehr nach
    l = log(pg, "load")
    letzt = int(URLRE.match(l[-1][1]).group(1))
    assert [int(URLRE.match(x[1]).group(1)) for x in l].count(letzt) == 1
    assert len(l) <= 3 and letzt != erst
    assert not pg.locator("#fsh").is_visible() or "erreicht" not in pg.inner_text("#fsh")
    # Tippen bei Verbindung beendet die Sitzung (session.stop)
    klick(pg, "#bcast")
    warte(pg, "stop", 1)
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
    # Auswahl abgebrochen (seit 3.89.2: neutrale Meldung, Knopf wieder aus)
    pg = seite(pw, app, fake="{anfrage: 'cancel'}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'false' && getComputedStyle(document.getElementById('castb')).display === 'none'", timeout=T)
    pg.wait_for_timeout(300)
    assert pg.locator("#fsh").is_visible() and pg.inner_text("#fsh") == "Kein Fernseher verbunden. Wähle ein Gerät mit Bildschirm." and len(log(pg, "request")) == 1
    assert pg.locator("#bcast").get_attribute("title") == "Auf Fernseher streamen"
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
    assert pg.locator("#bcast").get_attribute("title") == "Auf Fernseher streamen" and pg.locator("#bcast").get_attribute("aria-label") == "Verbinde mit dem Fernseher …"   # 3.90.2: Tooltip bleibt, Zustand im aria-label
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


# ---------------------------------------------------------------- 3.87.1: Zeitgrenzen unabhängig von castSend/castUrl/lade, Cast-Protokoll

def zeit_init(**k):
    return "window.__castZeit = %s;" % str(k).replace("'", '"')


def meldung(pg, muster):
    pg.wait_for_function("m => new RegExp(m).test(document.getElementById('fsh').textContent)", arg=muster, timeout=T)


def test_3871_probe_laeuft_ab_verbindung_auch_wenn_urls_haengt(pw, app):
    # Gerät ohne capabilities, /api/cast/urls antwortet nie: die Probe-Zeitgrenze (700 ms) greift trotzdem, lange vor der Gesamt-Grenze (20 s); loadMedia wird nie erreicht
    pg = seite(pw, app, fake="{filter: false, gerat: {friendlyName: 'Mini'}}", init=zeit_init(gesamt=20000, probe=700, urls=30000))
    pg.route("**/api/cast/urls", lambda r: None)
    klick(pg, "#bcast")
    meldung(pg, "keine Fotos")
    assert pg.inner_text("#fsh") == "Dieses Gerät kann keine Fotos zeigen. Wähle einen Fernseher. (Mini, Code: zeit)"
    assert log(pg, "load") == [] and log(pg, "stop") == [("stop",)]
    aus(pg)
    close(pg)


def test_3871_probe_urls_fehlt_und_loadmedia_ruft_nie_zurueck(pw, app):
    pg = seite(pw, app, fake="{filter: false, stumm: true, gerat: {friendlyName: 'Mini', capabilities: []}}", init=zeit_init(gesamt=20000, probe=700))
    pg.route("**/api/cast/urls", lambda r: r.fulfill(status=404, body="nein"))
    klick(pg, "#bcast")
    meldung(pg, "keine Fotos")
    assert log(pg, "load") == [] and log(pg, "stop") == [("stop",)]
    aus(pg)
    close(pg)
    # URLs da, loadMedia ruft nie zurück: Probe-Grenze
    pg = seite(pw, app, fake="{filter: false, stumm: true, gerat: {friendlyName: 'Mini'}}", init=zeit_init(gesamt=20000, probe=700))
    klick(pg, "#bcast")
    meldung(pg, "keine Fotos")
    assert len(log(pg, "load")) == 1 and "Code: zeit" in pg.inner_text("#fsh")
    aus(pg)
    close(pg)


def test_3871_gesamtgrenze_im_pruefzustand_immer_sichtbar(pw, app):
    # Probe-Grenze und URLs absichtlich „unendlich“: die Gesamt-Grenze beendet auch den Zustand „pruef“ mit Meldung und „aus“
    pg = seite(pw, app, fake="{filter: false, stumm: true, gerat: {friendlyName: 'Mini'}}", init=zeit_init(gesamt=1200, probe=60000, urls=60000))
    pg.route("**/api/cast/urls", lambda r: None)
    klick(pg, "#bcast")
    assert pg.inner_text("#castb") == "Verbinde mit dem Fernseher …"
    meldung(pg, "nicht möglich")
    assert pg.inner_text("#fsh") == "Verbindung zum Gerät nicht möglich. (Mini)" and log(pg, "stop") == [("stop",)]
    aus(pg)
    assert pg.locator("#bcast").get_attribute("title") == "Auf Fernseher streamen"
    close(pg)


def test_3871_notbremse_der_anzeige(pw, app):
    # selbst wenn die Zeitgrenzen des Web-Senders nie greifen (hier 60 s), beendet die Notbremse der Anzeige „Verbinde …“
    pg = seite(pw, app, fake="{keineSitzung: true}", init=zeit_init(gesamt=60000, probe=60000, wach=900))
    klick(pg, "#bcast")
    assert pg.locator("#castb").is_visible()
    meldung(pg, "nicht möglich")
    assert pg.inner_text("#fsh") == "Verbindung zum Gerät nicht möglich."
    aus(pg)
    pg.evaluate("() => document.getElementById('bcast').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true}))")
    assert "Notbremse" in pg.inner_text("#castlog pre")
    close(pg)


def test_3871_protokoll_langer_druck_rechtsklick_und_datenschutz(pw, app):
    pg = seite(pw, app, fake="{ladeZeit: 100, gerat: {friendlyName: 'Wohnzimmer', capabilities: ['video_out', 'audio_out'], receiverType: 'cast', displayStatus: null}}", init=zeit_init(gesamt=5000, probe=2000))
    pg.mouse.move(60, 60)
    assert pg.locator("#castlog").count() == 0
    verbinden(pg)
    warte(pg, "load", 1)
    # langer Druck (>= 800 ms) öffnet das Protokoll und schaltet den Cast NICHT um
    box = pg.locator("#bcast").bounding_box()
    pg.mouse.move(box["x"] + 20, box["y"] + 20)
    pg.mouse.down()
    pg.wait_for_selector("#castlog", state="attached", timeout=T)                  # langer Druck: das Protokoll öffnet sich nach 800 ms (Zeitgeber der Seite; unter Last später als eine feste Wartezeit von außen)
    pg.mouse.up()
    assert pg.locator("#castlog").is_visible()
    assert pg.locator("#bcast").get_attribute("aria-pressed") == "true" and log(pg, "stop") == []
    t = pg.inner_text("#castlog pre")
    for z in ("Knopf getippt", "Skript geladen", "initialize ok", "requestSession gestartet", "Name=Wohnzimmer", "Fähigkeiten=video_out,audio_out", "Typ=cast", "loadMedia ok", "Heimnetz-IP"):
        assert z in t, (z, t)
    assert "192.168" not in t and "http://" not in t and "https://" not in t and "&s=" not in t and "?u=" not in t and "z=1920" not in t and not re.search(r"[0-9a-f]{40}", t) and "gstatic" not in t
    assert len(t.splitlines()) <= 3 + 40
    assert pg.locator("#castlog button", has_text="Schließen").is_visible() and pg.locator("#castlog button", has_text="Kopieren").count() == 1
    # Klick ins Protokoll blättert nicht weiter
    cap = pg.inner_text("#cap")
    pg.locator("#castlog pre").click()
    pg.wait_for_timeout(200)
    assert pg.inner_text("#cap") == cap
    pg.locator("#castlog button", has_text="Schließen").click()
    assert pg.locator("#castlog").count() == 0
    # Rechtsklick
    pg.mouse.move(60, 60)
    pg.locator("#bcast").click(button="right")
    assert pg.locator("#castlog").is_visible()
    pg.locator("#castlog button", has_text="Schließen").click()
    # Beenden kommt ins Protokoll (kurz nach dem Rechtsklick wird ein Tippen absichtlich ignoriert)
    pg.wait_for_timeout(1100)
    klick(pg, "#bcast")
    pg.wait_for_function("() => document.getElementById('bcast').getAttribute('aria-pressed') === 'false'", timeout=T)
    pg.locator("#bcast").click(button="right")
    assert "Beenden (stop)" in pg.inner_text("#castlog pre")
    assert not pg.errors
    close(pg)


def test_3871_protokoll_ringpuffer_390_hell_dunkel(pw, app):
    for scheme in ("dark", "light"):
        setze_basis(app, BASIS)
        pg = browser(pw, app, width=390, height=800, wait=False, scheme=scheme)
        pg.route("https://www.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="text/javascript", body=FAKE_SDK))
        pg.goto(f"{app}/slideshow.html?sec=15")
        pg.wait_for_function("() => !!document.querySelector('.s.on')", timeout=T)
        pg.mouse.move(60, 60)
        for _ in range(30):                                   # viele Ereignisse: Ringpuffer hält 40 Zeilen
            pg.evaluate("() => window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'verbinde'}}))")
        pg.locator("#bcast").click(button="right")
        pg.evaluate("() => { for (let k = 0; k < 30; k++) window.dispatchEvent(new CustomEvent('mtcast', {detail: {zustand: 'aus'}})); }")
        t = pg.inner_text("#castlog pre")
        assert len(t.splitlines()) == 3 + 40 and "Ereignis: aus" in t
        standbild(pg)                                         # Ken-Burns-Zoom der Folie hält an: sonst 1 px Überlauf je nach Zeitpunkt
        r = pg.evaluate("() => { const r = document.getElementById('castlog').getBoundingClientRect(); const c = getComputedStyle(document.getElementById('castlog')); return [r.left >= 0, r.right <= innerWidth, r.bottom <= innerHeight, document.documentElement.scrollWidth <= innerWidth, c.backgroundColor, c.color]; }")
        assert r[:4] == [True, True, True, True]
        assert (r[4], r[5]) == (("rgb(27, 27, 31)", "rgb(242, 242, 242)") if scheme == "dark" else ("rgb(255, 255, 255)", "rgb(17, 17, 17)"))
        assert pg.evaluate("() => { const e = document.querySelector('#castlog pre'); return getComputedStyle(e).overflowY; }") == "auto"
        close(pg)


def test_3871_doku():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    h = (root / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "Cast-Protokoll (ab 3.87.1)" in h and "Wie schicke ich Volker oder Claude das Protokoll" in h
    n = (root / "docs" / "versionen" / "3.87.1.md").read_text(encoding="utf-8")
    assert n.startswith("# 3.87.1") and "Nicht am Google Home Mini" in n


def test_3892_abbruch_meldung_einmal_und_sprachen(pw, app):
    # Chrome beendet die Geräteauswahl (Lautsprecher) mit „cancel“: genau eine Meldung, Zustand aus, Knopf wieder „Auf Fernseher streamen“
    pg = seite(pw, app, fake="{anfrage: 'cancel'}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /Kein Fernseher verbunden/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "Kein Fernseher verbunden. Wähle ein Gerät mit Bildschirm."
    assert pg.locator("#bcast").get_attribute("aria-pressed") == "false" and "Auf Fernseher streamen" in (pg.locator("#bcast").get_attribute("title") or "")
    assert pg.evaluate("() => document.getElementById('fsh').textContent.split('Kein Fernseher verbunden').length - 1") == 1
    assert len(log(pg, "request")) == 1 and log(pg, "stop") == [] and log(pg, "load") == []
    close(pg)
    pg = seite(pw, app, lang="en", fake="{anfrage: 'cancel'}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /No TV connected/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert pg.inner_text("#fsh") == "No TV connected. Choose a device with a screen."
    close(pg)
    # andere Fehler zeigen die Meldung nicht
    pg = seite(pw, app, fake="{anfrage: 'receiver_unavailable'}")
    klick(pg, "#bcast")
    pg.wait_for_function("() => /Verbindung zum Fernseher fehlgeschlagen/.test(document.getElementById('fsh').textContent)", timeout=T)
    assert "Kein Fernseher verbunden" not in pg.inner_text("#fsh")
    close(pg)


def test_3892_protokoll_version_aus_config(pw, app):
    from app import config
    pg = seite(pw, app)
    pg.wait_for_timeout(500)
    src = (__import__("pathlib").Path(__file__).resolve().parent.parent / "app" / "static" / "js" / "seite-slideshow.js").read_text(encoding="utf-8")
    assert "Meine Touren 3.87.1" not in src and "castVer" in src and config.VERSION.startswith("3.113.0")
    close(pg)


def test_3892_doku():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    n = (root / "docs" / "versionen" / "3.89.2.md").read_text(encoding="utf-8")
    assert n.startswith("# 3.89.2") and "Kein Fernseher verbunden" in n and "nicht auf einem echten gerät" in n.lower()
    assert "(3.89.2.md)" in (root / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    assert "## Version 3.89.2" in (root / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Kein Fernseher verbunden" in (root / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    i = (root / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    z = [l for l in i.splitlines() if l.startswith("Kein Fernseher verbunden.")]
    assert len(z) == 1 and len(z[0].split(" || ")) == 4
