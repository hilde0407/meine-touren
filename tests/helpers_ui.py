"""Gemeinsame Hilfen für die Browsertests (Playwright, sync). Regeln und Beispiele: tests/README.md.

Grundsatz: nie auf eine feste Zeit warten, sondern auf einen Zustand. Wer nur „die Seite soll fertig aufgebaut sein“ meint, nimmt `quiet`/`settled`;
wer einen bestimmten Zustand erwartet, wartet darauf (`expect(...)`, `wait_for_function`, `wait_route`, `open_details`).
"""
import datetime
import os
import socket
import time
import urllib.request


def _faktor():
    """Zentrale Skalierung aller Wartezeiten. MT_WAIT_FACTOR=2.5 setzt ihn von Hand; in der CI (Umgebungsvariable CI, auf GitHub immer gesetzt) gilt 2, lokal 1.
    Die Runner haben 2 Kerne, auf denen 4 Worker mit Browsern und SwiftShader (WebGL ohne GPU) laufen – dieselben Tests brauchen dort ein Mehrfaches der Zeit eines Entwicklerrechners.
    Wartezeiten sind Obergrenzen (jede Wartefunktion kehrt zurück, sobald der Zustand erreicht ist): ein größerer Faktor macht einen gesunden Lauf nicht langsamer."""
    try:
        v = float(os.environ.get("MT_WAIT_FACTOR") or 0)
    except ValueError:
        v = 0.0
    if v > 0:
        return v
    return 2.0 if os.environ.get("CI") else 1.0


FAKTOR = _faktor()

# --- Zeit: eine Zeitzone und ein „heute“ für den ganzen Lauf -------------------------------------------------------------------------------------------------
# Ursache mehrerer Fehlschläge um Mitternacht: Server und Seed-Skripte rechnen in Europe/Berlin (config.TZ_NAME, Vorgabe der App), der Testprozess und der Browser dagegen in der Zeitzone
# des Rechners (CI: UTC) – zwischen 23 und 24 Uhr UTC sahen sie verschiedene Tage. Zweitens: Konstanten wie `TODAY` entstehen beim Import, Tests laufen bis zu 40 Minuten später;
# lief der Lauf über Mitternacht, sah der Browser einen anderen Tag als die Konstante (Beispiel „2 Ruhetage“ statt „1 Ruhetag“, Seeds vom Vortag).
# Deshalb (conftest.py): TZ=Europe/Berlin für Prozess, Server, Seeds und Browser (Kontext-timezone_id), und `heute()` = der Berlin-Tag beim Start des Laufs (MT_TEST_TODAY, wird an
# Worker und Unterprozesse vererbt). Liegt die echte Zeit später auf einem anderen Tag, stellt conftest die Uhr jedes Browser-Kontexts auf diesen Tag zurück (`browser_uhr`).
TEST_TZ = "Europe/Berlin"


def _zone():
    from zoneinfo import ZoneInfo
    return ZoneInfo(os.environ.get("TZ") or TEST_TZ)


def jetzt():
    """Aktuelle Zeit in der Zeitzone des Laufs (zeitzonenbewusst)."""
    return datetime.datetime.now(_zone())


def heute():
    """Der Kalendertag des Laufs: der Tag beim Start (MT_TEST_TODAY, JJJJ-MM-TT), nicht die Uhr zum Zeitpunkt des Aufrufs. Statt `date.today()` in Tests verwenden."""
    v = os.environ.get("MT_TEST_TODAY")
    if not v:
        v = os.environ["MT_TEST_TODAY"] = jetzt().date().isoformat()
    return datetime.date.fromisoformat(v)


def browser_uhr(ctx):
    """Liegt die echte Zeit auf einem anderen Tag als `heute()` (Lauf über Mitternacht), geht die Uhr des Browser-Kontexts auf denselben Tageszeitpunkt von `heute()` (sie läuft normal weiter).
    Im Normalfall (gleicher Tag) bleibt der Kontext unverändert."""
    n = jetzt()
    if n.date() != heute() or os.environ.get("MT_UHR_VERSATZ"):          # fester Testtag (tools/testuhr.sh): auch die Browser-Uhr dorthin
        ctx.clock.set_system_time(datetime.datetime.combine(heute(), n.timetz()))


def ms(n):
    """Wartezeit in ms, in der CI (bzw. mit MT_WAIT_FACTOR) vergrößert. Für Zahlen im Testcode statt `timeout=30000`: `timeout=ms(30000)`."""
    return int(n * FAKTOR)


T = ms(15000)          # Standard-Wartezeit in ms (expect(..., timeout=T), wait_for_function(..., timeout=T))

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


# ---------- Browser sauber beenden (3D-/WebGL-Tests) ----------
# Ursache der „bremsenden Folgetests“: In der CI läuft WebGL über SwiftShader (Software-Rendering) im GPU-Prozess des Chromium. Nach einem schweren 3D-Test arbeitet er noch Befehlswarteschlangen
# der geschlossenen Seite ab (oder rendert die letzte Animation weiter), obwohl der Test schon beendet ist – der nächste Test (Cast, Navigation, UI-Wartezeiten) teilt sich die 2 Kerne mit ihm.
# Und im gemeinsamen Browser (tests/conftest.py) beendet `b.close()` nur die Kontexte, der Chromium und sein GPU-Prozess bleiben für die ganze Datei/den ganzen Worker am Leben.
# `browser_zu` räumt deshalb in dieser Reihenfolge auf: Szene zerstören (GS_STAGE.destroy), Seite auf about:blank (Render-Schleife und WebGL-Kontext weg), Browser/Kontext schließen,
# dann warten, bis der GPU-Prozess im Leerlauf ist (/proc, nur Linux; Obergrenze ms(15000)).
_CLK = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100


def _nachkommen(wurzel=None):
    """PIDs aller Nachkommen dieses Prozesses (Linux: /proc); leer, wenn /proc fehlt."""
    wurzel = wurzel or os.getpid()
    kinder, cmd = {}, {}
    try:
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            try:
                with open(f"/proc/{d}/stat", "rb") as f:
                    st = f.read().decode("utf-8", "replace")
                ppid = int(st[st.rindex(")") + 2:].split()[1])
                kinder.setdefault(ppid, []).append(int(d))
            except (OSError, ValueError, IndexError):
                continue
    except OSError:
        return []
    out, todo = [], [wurzel]
    while todo:
        for k in kinder.get(todo.pop(), []):
            out.append(k)
            todo.append(k)
    return out


def _cpu(pid):
    """Verbrauchte CPU-Zeit (utime+stime) in Sekunden oder None."""
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            st = f.read().decode("utf-8", "replace")
        t = st[st.rindex(")") + 2:].split()
        return (int(t[11]) + int(t[12])) / _CLK
    except (OSError, ValueError, IndexError):
        return None


def gpu_prozesse():
    """PIDs der GPU-Prozesse der Chromium-Instanzen dieses Prozesses (bei xdist: dieses Workers)."""
    out = []
    for pid in _nachkommen():
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                if b"--type=gpu-process" in f.read():
                    out.append(pid)
        except OSError:
            continue
    return out


def gpu_ruhe(timeout=None, schwelle=0.15, still=0.4):
    """Wartet, bis die GPU-Prozesse dieses Workers im Leerlauf sind (zusammen weniger als `schwelle` Kern CPU über `still` Sekunden, zweimal hintereinander). Gibt True zurück, wenn Ruhe erreicht wurde.
    Ohne /proc (Windows/macOS) oder ohne GPU-Prozess kehrt sie sofort zurück."""
    timeout = ms(15000) if timeout is None else timeout
    pids = gpu_prozesse()
    if not pids:
        return True
    end, ruhig_n = time.time() + timeout / 1000, 0
    last = {p: _cpu(p) for p in pids}
    while time.time() < end:
        time.sleep(still)
        jetzt = {p: _cpu(p) for p in gpu_prozesse()}
        last_sum = sum(c - last[p] for p, c in jetzt.items() if c is not None and last.get(p) is not None)
        last = {p: c for p, c in jetzt.items() if c is not None}
        ruhig_n = ruhig_n + 1 if last_sum / still < schwelle else 0
        if ruhig_n >= 2 or not jetzt:
            return True
    return False


def browser_zu(ziel=None, ruhe=True):
    """Gemeinsame Aufräumfunktion für 3D-/WebGL-Tests statt `pg.b_.close()`: `ziel` ist die Seite (mit Attribut b_ oder browser_ für den Browser-Handle), der Handle selbst oder None.
    Alle Seiten werden zuerst leer gemacht (Szene zerstören, about:blank), erst dann Browser/Kontexte geschlossen und – wenn `ruhe` – auf den Leerlauf des GPU-Prozesses gewartet. Wirft nie."""
    handle = ziel
    pages = []
    if ziel is not None and hasattr(ziel, "evaluate") and hasattr(ziel, "goto"):
        pages = [ziel]
        handle = getattr(ziel, "b_", None) or getattr(ziel, "browser_", None)
    try:
        for c in list(getattr(handle, "contexts", []) or []):
            pages += [p for p in c.pages if p not in pages]
    except Exception:  # noqa: BLE001
        pass
    for p in pages:
        try:
            p.evaluate("() => { try { if (window.GS_STAGE && GS_STAGE.destroy) GS_STAGE.destroy(); } catch (e) {} }")
        except Exception:  # noqa: BLE001
            pass
        try:
            p.goto("about:blank", timeout=ms(10000))
        except Exception:  # noqa: BLE001
            pass
    try:
        if handle is not None:
            handle.close()
    except Exception:  # noqa: BLE001
        pass
    if ruhe:
        gpu_ruhe()


def karte_menue(pg, knopf="klan"):
    """3.135.0 Karte: „Sportarten“ (klsp) oder „Anzeige“ (klan) aufklappen, wenn nötig (am Handy gibt es die Knöpfe nicht: Blatt „Filter & Ebenen“)."""
    b = pg.locator(f"#{knopf}")
    if b.count() and b.is_visible() and b.get_attribute("aria-expanded") != "true":
        b.click()
