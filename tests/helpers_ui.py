"""Gemeinsame Hilfen für die Browsertests (Playwright, sync). Regeln und Beispiele: tests/README.md.

Grundsatz: nie auf eine feste Zeit warten, sondern auf einen Zustand. Wer nur „die Seite soll fertig aufgebaut sein“ meint, nimmt `quiet`/`settled`;
wer einen bestimmten Zustand erwartet, wartet darauf (`expect(...)`, `wait_for_function`, `wait_route`, `open_details`).
"""
import socket
import time
import urllib.request

T = 15000          # Standard-Wartezeit in ms (expect(..., timeout=T), wait_for_function(..., timeout=T))

# Wird von conftest.py in jeden Browser-Kontext eingehängt: zählt laufende fetch-/XHR-Anfragen und merkt sich den Zeitpunkt der letzten DOM-Änderung bzw. Anfrage.
# Danach kann `quiet` auf „es tut sich nichts mehr“ warten (statt eine feste Zeit zu schlafen). Der Wrapper gibt dasselbe Promise zurück (keine neuen unbehandelten Ablehnungen).
QUIET_INIT_JS = """() => {
  if (window.__mtq) return;
  const s = window.__mtq = {pend: 0, last: performance.now()};
  const touch = () => { s.last = performance.now(); };
  const f = window.fetch;
  if (f) window.fetch = function () {
    s.pend++; touch();
    const p = f.apply(this, arguments);
    const d = () => { s.pend--; touch(); };
    p.then(d, d);
    return p;
  };
  const send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function () {
    s.pend++; touch();
    this.addEventListener('loadend', () => { s.pend--; touch(); }, {once: true});
    return send.apply(this, arguments);
  };
  new MutationObserver(touch).observe(document, {subtree: true, childList: true, attributes: true, characterData: true});
}"""

_QUIET_FN = "(q) => { const s = window.__mtq; return !s || (s.pend === 0 && performance.now() - Math.max(s.last, s.start || 0) >= q); }"


def fetch_json(pg, url, method="GET", body=None, timeout=T):
    """Server-Antwort als JSON, ohne die App-Funktion `api()` und mit Zeitgrenze.
    Grund (Hänger 3.82.x): `api()` beantwortet GET-Anfragen einer verlassenen Seite absichtlich nie (STALE, 01-grundlagen.js). Wer direkt nach einem Seitenwechsel
    (`#/plan/...`) per `pg.evaluate("api(...)")` liest, kann in dieses Fenster geraten – `evaluate` hat keine Zeitgrenze und wartete dann endlos."""
    return pg.evaluate(
        "async ([u, m, b, t]) => { const r = await fetch(u, {method: m, headers: b === null ? {} : {'content-type': 'application/json'}, body: b === null ? undefined : JSON.stringify(b),"
        " signal: AbortSignal.timeout(t)}); if (!r.ok) throw new Error(u + ' -> ' + r.status); return r.json(); }", [url, method, body, timeout])


def quiet(pg, cap=2000, quiet_ms=300):
    """Wartet, bis seit `quiet_ms` keine Anfrage mehr läuft/endete und sich das DOM nicht mehr geändert hat – mindestens `quiet_ms` ab dem Aufruf (zwischen Klick und erster
    Änderung liegt oft eine Verzögerung), höchstens `cap` ms (nie länger als der alte feste Schlaf).
    Ersatz für `pg.wait_for_timeout(cap)` nach Navigation/Klick, wenn nur „fertig aufgebaut“ gemeint ist. Seiten, die ständig etwas ändern (Live-Ansicht), laufen bis `cap`.
    Lädt die Seite dabei neu (Sprachwechsel), wird nach dem Neuladen weitergewartet."""
    from playwright.sync_api import Error as PWError, TimeoutError as PWTimeout
    end = time.time() + cap / 1000
    for _ in range(4):
        left = max(100, int((end - time.time()) * 1000))
        try:
            if not pg.evaluate("() => { if (!window.__mtq) return false; window.__mtq.start = performance.now(); return true; }"):
                pg.wait_for_timeout(min(cap, 1000))                          # Kontext ohne Zähler (nicht über conftest angelegt): alte Wartezeit
                return
            pg.wait_for_function(_QUIET_FN, arg=quiet_ms, timeout=left, polling=50)
            return
        except PWTimeout:
            # Zeit um, aber es läuft noch eine Anfrage (langsamer Rechner/hohe Last, nicht „Seite ändert dauernd etwas“): auf deren Ende warten, höchstens noch einmal so lange.
            # Läuft keine Anfrage (Live-Ansicht, Animation), bleibt es bei `cap` wie bisher – ein ruhiger Rechner wird dadurch nicht langsamer.
            try:
                if pg.evaluate("() => !!window.__mtq && window.__mtq.pend > 0"):
                    pg.wait_for_function("() => { const s = window.__mtq; return !s || s.pend === 0; }", timeout=cap, polling=50)
            except (PWTimeout, PWError):
                pass
            return
        except PWError as e:
            if "context was destroyed" not in str(e) and "navigation" not in str(e):
                raise
            pg.wait_for_load_state("load")                                    # Seite wurde neu geladen: danach noch einmal


def tours_bereit(pg, timeout=T):
    """Die Tourenliste der Seite ist fertig geladen: TOURS gefüllt UND BY/Felder gesetzt (loadTours setzt TOURS früher als BY, `TOURS.length` allein ist zu früh) und kein Laden mehr in Arbeit."""
    pg.wait_for_function("() => typeof TOURS !== 'undefined' && TOURS.length > 0 && !toursBusy && TOURS.every(t => BY[t.id] === t && t.h !== undefined)", timeout=timeout)


def settled(pg, timeout=T):
    """Layout fertig: Schriften geladen, zwei Frames ohne Änderung der Seitenhöhe und keine laufenden Anfragen/DOM-Änderungen
    (Screenshots und Messungen nie mitten im Aufbau)."""
    pg.evaluate("() => document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))")
    pg.wait_for_function("() => { const h = document.documentElement.scrollHeight, w = window.__hs = window.__hs || {h: 0, n: 0}; w.n = w.h === h ? w.n + 1 : 0; w.h = h; return w.n >= 3; }",
                         timeout=timeout, polling=100)
    quiet(pg, cap=timeout)


def ruhig(lesen, still_ms=400, timeout=T):
    """Wartet, bis sich der Wert von `lesen()` (z. B. die Zahl der Bildanfragen im Zugriffsprotokoll des Servers) `still_ms` lang nicht mehr ändert, und gibt ihn zurück.
    Grund: Bilder (img, lazy) zählen nicht zu den Anfragen, auf die `quiet` wartet, und der Server schreibt die Protokollzeile erst nach der Antwort – wer das Protokoll unmittelbar nach „Seite fertig“
    liest, zählt Nachzügler (auf einem langsamen Rechner) der vorigen Ansicht zur nächsten."""
    end = time.time() + timeout / 1000
    last, since = lesen(), time.time()
    while time.time() - since < still_ms / 1000:
        time.sleep(0.05)
        v = lesen()
        if v != last:
            last, since = v, time.time()
        if time.time() > end:
            break
    return last


def standbild(pg, timeout=T):
    """Animationen und Übergänge anhalten (Endzustand), bevor Layout gemessen wird – z. B. Seitenüberlauf (`scrollWidth`) auf der Diashow.
    Grund: Der langsame Zoom (Ken Burns, `transform: scale`) der Folie vergrößert ihren Kasten je nach Zeitpunkt der Messung um einen Bruchteil von Pixeln
    (auf einem langsamen CI-Rechner mit 1 px Überlauf); gemessen werden soll das Layout der Leiste/des Protokolls, nicht ein Zeitpunkt der Animation."""
    pg.add_style_tag(content="*, *::before, *::after { animation: none !important; transition: none !important; }")
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')", timeout=timeout)


def stable_box(loc, timeout=T, frames=5):
    """Bounding-Box eines Elements erst zurückgeben, wenn sie über `frames` aufeinanderfolgende Frames gleich blieb (Layout fertig: spätes Nachladen von Bildern, Karten, Listen verschiebt sonst
    Elemente zwischen Messen und Mausklick/Ziehen). Ersatz für ein einmaliges `bounding_box()` vor `mouse.down()`."""
    loc.evaluate("""(el, [frames, timeout]) => new Promise((ok, no) => {
      const t0 = performance.now(); let last = '', n = 0;
      const tick = () => {
        const r = el.getBoundingClientRect(), k = [r.x, r.y, r.width, r.height].map(v => v.toFixed(1)).join(',') + '|' + scrollY;
        n = k === last ? n + 1 : 0; last = k;
        if (n >= frames) return ok(true);
        if (performance.now() - t0 > timeout) return no(new Error('Box wird nicht ruhig: ' + k));
        requestAnimationFrame(tick);
      };
      tick();
    })""", [frames, timeout])
    return loc.bounding_box()


def open_details(pg, selector, open=True, timeout=T):
    """Auf-/Zuklappbare Elemente (<details>) explizit auf einen Zustand setzen statt anzuklicken (ein Klick kehrt den Zustand um, wenn er schon passt)
    und warten, bis die Seite den Zustand übernommen hat (toggle-Ereignis, danach Layout)."""
    want = bool(open)
    pg.wait_for_selector(selector, state="attached", timeout=timeout)
    pg.evaluate("([sel, want]) => document.querySelectorAll(sel).forEach(d => { d.open = want; })", [selector, want])
    pg.wait_for_function("([sel, want]) => [...document.querySelectorAll(sel)].every(d => d.open === want)", arg=[selector, want], timeout=timeout)
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")


def wait_route(pg, hash_prefix, timeout=T):
    """Warten, bis die Seite die Route erreicht hat (location.hash beginnt mit `hash_prefix`, z. B. '#/tour/')."""
    pg.wait_for_function("(h) => location.hash.startsWith(h)", arg=hash_prefix, timeout=timeout)


def set_lang(pg, lang, timeout=T):
    """Sprache über die Auswahl in der Kopfzeile umstellen und auf das Neuzeichnen warten (html[lang])."""
    pg.select_option("#langsw", lang)
    pg.wait_for_function("(l) => document.documentElement.lang === l || document.documentElement.lang.startsWith(l)", arg=lang, timeout=timeout)
    quiet(pg)


def eager_images(pg, timeout=T):
    """Bilder mit loading=lazy sofort laden lassen und warten, bis alle fertig (oder fehlgeschlagen) sind – für Messungen und Screenshots."""
    pg.evaluate("() => document.querySelectorAll('img[loading=lazy]').forEach(i => { i.loading = 'eager'; })")
    pg.wait_for_function("() => [...document.images].every(i => i.complete)", timeout=timeout)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def wait_http(url, tries=150, delay=0.2):
    """Wartet, bis der Server auf `url` antwortet; bricht mit klarer Meldung ab (statt später mit einem Verbindungsfehler im Test)."""
    last = None
    for _ in range(tries):
        try:
            urllib.request.urlopen(url, timeout=1)
            return
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(delay)
    raise RuntimeError(f"Server unter {url} nicht erreichbar: {last}")


def press_until_gone(pg, key, selector, timeout=T):
    """Taste drücken, bis das Element weg ist. Ein einzelner Tastendruck kann verpuffen, wenn der Dialog noch nicht fokussiert/angeschlossen ist (Fokus, Ereignisanmeldung nach dem Aufbau);
    mehrfaches Drücken ist harmlos, weil nach dem Schließen nichts mehr auf die Taste wartet."""
    end = time.time() + timeout / 1000
    while True:
        pg.keyboard.press(key)
        try:
            pg.wait_for_selector(selector, state="detached", timeout=600)
            return
        except Exception:  # noqa: BLE001 - Zeitüberschreitung: erneut drücken
            if time.time() > end:
                raise AssertionError(f"{selector} nach {key} nicht verschwunden")


def toggle_details(pg, selector, open=True, timeout=T):
    """Zustand eines <details> per KLICK auf die Zusammenfassung herstellen (für Tests, die das Klicken selbst prüfen) – ohne die Doppelklick-Falle:
    erst Ruhe abwarten (kein Neuaufbau mehr, der den Klick verschluckt oder den Zustand zurücksetzt), nur klicken, wenn der Zustand noch nicht passt, danach auf den Zustand warten."""
    from playwright.sync_api import TimeoutError as PWTimeout
    fn = "([s, w]) => { const d = document.querySelector(s); return !!d && d.open === w; }"
    quiet(pg, 3000)
    for _ in range(3):
        if pg.evaluate(fn, [selector, bool(open)]):
            break
        pg.locator(selector).locator("> summary").first.click()
        try:
            pg.wait_for_function(fn, arg=[selector, bool(open)], timeout=3000)
            break
        except PWTimeout:
            quiet(pg, 3000)
    pg.wait_for_function(fn, arg=[selector, bool(open)], timeout=timeout)


def entferne(pg, sid, timeout=T):
    """3.66.0: Baustein im Bearbeitungsmodus entfernen (ein Weg für alle Bausteine): Knopf „Entfernen“ im Kopf, Rückfrage „Baustein entfernen?“ bestätigen,
    dann warten, bis der Rahmen (.slit) des Bausteins weg ist (mitgelieferte Bausteine bleiben im Dokument, werden aber nirgends mehr gezeigt)."""
    pg.locator(f'.slit[data-sl="{sid}"] [data-a="del"]').click()
    pg.wait_for_selector(".uidlg .uibox", timeout=timeout)
    pg.locator(".uidlg .uifoot button[data-danger]").click()
    pg.wait_for_function("(s) => !document.querySelector('.slit[data-sl=\"' + s + '\"]')", arg=sid, timeout=timeout)


def wieder_hinzufuegen(pg, sid, timeout=T):
    """3.66.0: entfernten mitgelieferten Baustein über den Katalog („Baustein hinzufügen“ → „Wieder hinzufügen“) zurückholen."""
    pg.locator('#slbar [data-a="add"]').click()
    pg.wait_for_selector(f'.slcard [data-readd="{sid}"]', timeout=timeout)
    pg.locator(f'.slcard [data-readd="{sid}"]').click()
    pg.wait_for_selector(f'.slit[data-sl="{sid}"]', timeout=timeout)


def glyph_text(pg_or_loc, selector=None):
    """3.72.0: Text eines Elements, in dem die Liniensymbole (svg[data-g]) wieder durch ihr Zeichen (✓ ✗ ↑ ↓ …) ersetzt sind – für Tests, die das Zeichen als Bedeutung prüfen."""
    js = "(e) => { const c = e.cloneNode(true); c.querySelectorAll('svg[data-g]').forEach(v => v.replaceWith(v.dataset.g)); return c.textContent; }"
    if selector is None:
        return pg_or_loc.evaluate(js)
    return pg_or_loc.locator(selector).first.evaluate(js)


def seite_menue(pg, was="edit", timeout=T):
    """3.97.0: „Seite anpassen“ (was="edit") bzw. „Ansichten“ (was="views") auslösen. Die zwei Knöpfe stehen nicht mehr über dem Inhalt:
    am Computer öffnet das Symbol in der Kopfzeile (#slpgbtn) ein Menü mit #slopen und #slviews, am Handy (html.mob) stehen dieselben Einträge im Blatt „Mehr“ unter „Diese Seite“."""
    pg.wait_for_selector("#slpg", state="attached", timeout=timeout)
    if pg.evaluate("() => document.documentElement.classList.contains('mob')"):
        pg.locator("#tmore").click(timeout=timeout)
        pg.locator(f'#morepg [data-slpg="{was}"]').click(timeout=timeout)
    else:
        if pg.locator("#slpgmenu").is_hidden():
            pg.locator("#slpgbtn").click(timeout=timeout)
        pg.locator("#slopen" if was == "edit" else "#slviews").click(timeout=timeout)


def filter_oeffnen(pg, timeout=T):
    """3.98.0: Die Zusatzfilter der Tourenliste (Zeitraum, Jahreszeit, Bewertung, Region, Gebiet, Schlagwort) stehen hinter dem Knopf „Filter“ (Computer: Popover, Handy: unter der Zeile)."""
    if pg.get_attribute("#fmore", "aria-expanded") != "true":
        pg.locator("#fmore").click()
    pg.wait_for_selector("#fxtra", state="visible", timeout=timeout)


def waehle(pg, selector, wert, timeout=T):
    """3.98.0: Wert in einem Zusatzfilter der Tourenliste setzen (öffnet „Filter“, falls das Feld verborgen ist; am Computer schließt ein Klick außerhalb das Popover wieder)."""
    if not pg.locator(selector).is_visible():
        filter_oeffnen(pg, timeout)
    pg.select_option(selector, wert, timeout=timeout)
