"""Browser-Rauchtest: alle Ansichten mit Beispieldaten laden, keine JavaScript-Fehler; schneller Seitenwechsel ohne Fehler."""
import os, socket, subprocess, sys, time, urllib.request
from pathlib import Path
import pytest

from tests.helpers_ui import open_details, quiet, settled, tours_bereit, waehle, ms, heute
ROOT = Path(__file__).parent.parent
VIEWS = ["dash", "map", "tours", "records", "records?s=hike", "recap/2024", "trips", "places", "photos", "check", "admin", "account",
         "search?q=Runde", "tour/g1717225200", "compare"]


def _seed(data):
    code = f"""
import sys, os; sys.path.insert(0, {str(ROOT)!r}); os.environ['DATA_DIR'] = {str(data)!r}
from app import db, tracks, photos, gpxtools
import math
from datetime import datetime, timedelta, timezone
def gpx(d):
    t0 = datetime.strptime(d, '%Y-%m-%d--%H-%M-%S').replace(tzinfo=gpxtools.TZ).astimezone(timezone.utc); pts = []
    for i in range(400):
        a = 2 * math.pi * i / 399
        t = (t0 + timedelta(seconds=6 * i)).strftime('%Y-%m-%dT%H:%M:%SZ')
        pts.append(f'<trkpt lat="{{48 + 0.004 * math.sin(a):.6f}}" lon="{{8 + 0.006 * (1 - math.cos(a)):.6f}}"><ele>{{400 + 60 * math.sin(2 * a):.1f}}</ele><time>{{t}}</time></trkpt>')
    return '<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><type>hiking</type><trkseg>' + ''.join(pts) + '</trkseg></trk></gpx>'
db.init()
for i, d in enumerate(['2024-06-01--07-00-00', '2024-07-14--09-30-00', '2025-05-03--10-00-00', '2025-08-20--08-15-00']):
    t, _ = tracks.adopt(gpx(d), f'w{{i}}.gpx', name=f'Runde {{i}}')
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES('k1','Komoot-Tour','touringbicycle',1720000000,1720007200,40000,7200,300,300,48,8,'tour_recorded','komoot')")
db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES('k2','Wanderung 01.03.2020 13:18','hike',1583000000,1583000060,51,60,0,0,48,8,'tour_recorded','komoot')")
lt = db.query("SELECT id,start_ts FROM tours WHERE source='local' ORDER BY start_ts LIMIT 1")[0]
for j in range(6):   # 6 Fotos am selben Tag (Dateien fehlen absichtlich – es geht nur um die Auswahl)
    db.execute("INSERT INTO photos(path,taken_ts,dated,tour_id) VALUES(?,?,1,?)", (f"/x/p{{j}}.jpg", lt["start_ts"] + 300 * j, lt["id"]))
import json as _json
_g = db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES('Testbuch','Winterrunde',?,6,200)", (_json.dumps([[48.0, 8.0], [48.01, 8.01], [48.0, 8.02]]),))
db.execute("INSERT INTO wishlist(gid,ts) VALUES(?,1)", (_g,))
print(db.query("SELECT id FROM tours"))
"""
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, DATA_DIR=str(data)))
    assert out.returncode == 0, out.stderr


@pytest.fixture(scope="module")
def app_url(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    d = tmp_path_factory.mktemp("bt")
    _seed(d / "data")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, DATA_DIR=str(d / "data"), PHOTOS_DIR=str(d / "p"), BACKUP_DIR=str(d / "b"))
    pr = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/version", timeout=1); break
        except Exception:
            time.sleep(0.2)
    yield f"http://127.0.0.1:{port}"
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:      # Beenden dauert auf langsamen Runnern manchmal länger
        pr.kill(); pr.wait(5)


@pytest.fixture(scope="module")
def page(app_url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(locale="de-DE", viewport={"width": 1280, "height": 900})
        pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app_url) else r.continue_())   # keine Kartenkacheln/Internet
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e) + " @ " + (e.stack or "")[:1500]))
        pg.on("console", lambda m: pg.errors.append("CSP: " + m.text) if "Content Security Policy" in m.text else None)   # Verstöße gegen die CSP zählen als Fehler
        pg.goto(app_url + "/#/dash"); quiet(pg, 1500)
        yield pg
        b.close()


def _tour_id(page):
    return page.evaluate("TOURS.find(t => t.source === 'local').id")


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md)
@pytest.mark.parametrize("view", VIEWS)
def test_view_loads_without_errors(page, view):
    if view.startswith("tour/"):
        view = "tour/" + _tour_id(page)
    page.errors.clear()
    page.evaluate(f"location.hash = '#/{view}'")
    page.wait_for_timeout(1200)
    txt = page.inner_text("#main")
    assert len(txt) > 20, f"{view}: leer"
    assert "Fehler" not in txt[:200], f"{view}: {txt[:200]}"
    assert not page.errors, f"{view}: {page.errors}"


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md): schneller Seitenwechsel auf gebremster CPU
@pytest.mark.parametrize("pause", [15, 40, 90, 200])
def test_fast_navigation_no_errors(page, pause):
    cdp = page.context.new_cdp_session(page); cdp.send("Emulation.setCPUThrottlingRate", {"rate": int(os.environ.get("MT_CPU_RATE", "4"))})   # langsamer Rechner (wie GitHub Actions)
    page.errors.clear()
    tid = _tour_id(page)
    for v in ["map", "tour/" + tid, "dash", "map", "records", "tour/" + tid, "check", "map", "admin", "photos", "tours"] * 2:
        page.evaluate(f"location.hash = '#/{v}'"); page.wait_for_timeout(pause)
    page.wait_for_timeout(3000)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    assert not page.errors, page.errors


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md)
def test_fresh_load_without_errors(page, app_url):
    pg = page.context.browser.new_page(locale="de-DE"); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app_url) else r.continue_())
    for v in ["dash", "tours", "check", "admin"]:
        pg.goto(app_url + "/#/" + v); quiet(pg, 900)
    pg.close()
    assert not errs, errs


def test_upload_dialog_schliesst(page):
    """3.54.1: „Tour hochladen“ schließt nach erfolgreichem Hochladen von selbst; bei Fehler oder „schon vorhanden“ bleibt er offen."""
    page.errors.clear()
    page.evaluate("location.hash = '#/tour/' + TOURS.find(t => t.source === 'local').id"); quiet(page, 1200)
    antwort = {"v": {"komoot": {"status": "uploaded", "url": ""}}}
    page.route("**/api/tours/*/upload", lambda r: r.fulfill(status=200, content_type="application/json", body=__import__("json").dumps(antwort["v"])))
    def los():
        page.evaluate("document.querySelector(\"#eup\").click()"); page.wait_for_selector(".uimod .pp")
        page.evaluate("document.querySelectorAll('.uimod .pp').forEach((c, i) => { if (!i) { c.disabled = false; c.checked = true; } })")
        page.click("#uok")
    los(); page.wait_for_selector(".uimod", state="detached")
    antwort["v"] = {"komoot": {"status": "error", "msg": "Anmeldung abgelehnt"}}
    los(); page.wait_for_selector("#upr .bad"); assert page.locator(".uimod").count() == 1
    page.click("#ucx"); page.wait_for_selector(".uimod", state="detached")
    antwort["v"] = {"komoot": {"status": "duplicate"}}
    los(); page.wait_for_selector("#upr .ok"); assert page.locator(".uimod").count() == 1
    page.click("#ucx"); page.unroute("**/api/tours/*/upload")


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md)
def test_interactions(page):
    page.errors.clear()
    page.evaluate("location.hash = '#/tour/' + TOURS.find(t => t.source === 'local').id"); quiet(page, 1200)
    page.evaluate("document.querySelector(\"#eup\").click()"); page.wait_for_selector(".uimod .pp"); page.click("#ucx")
    page.evaluate("location.hash = '#/records'"); quiet(page, 800)
    page.select_option("#rsp", label="Radtour"); quiet(page, 800)       # 3.139.0: Auswahlfeld statt Chip
    assert "Radtour" in page.inner_text("#main .sec")
    page.evaluate("location.hash = '#/check'")                         # 3.96.0: leitet auf Verwaltung → Daten & Pflege; die Einzelaktionen stehen in der Zeile „Unplausible Touren“
    page.wait_for_selector('[data-dpf-ans="unplausibel"]'); assert page.evaluate("location.hash") == "#/admin?tab=pflege"
    page.click('[data-dpf-ans="unplausibel"]'); page.wait_for_selector("#dpfl-unplausibel [data-idel]")
    page.click("#dpfl-unplausibel [data-idel]"); page.wait_for_selector("#dok"); page.click("#dx")
    page.evaluate("location.hash = '#/admin'"); quiet(page, 1500)
    assert "Zustand" in page.inner_text("#hlt")
    assert not page.errors, page.errors


def test_photo_selection_from_clicked(page):
    page.errors.clear()
    page.evaluate("location.hash = '#/tour/' + TOURS.filter(t => t.source === 'local').sort((a, b) => a.start_ts - b.start_ts)[0].id")
    page.wait_for_selector("button:has-text('Fotos bearbeiten')", timeout=ms(15000))        # 3.78.1: auf den Zustand warten statt 1,5 s schlafen
    quiet(page, 3000)                                    # die Tourseite zeichnet die Fotos nach dem ersten Aufbau noch einmal: erst klicken, wenn Anfragen und DOM ruhen (sonst geht die Auswahl-Betriebsart verloren)
    page.click("button:has-text('Fotos bearbeiten')")
    imgs = page.locator(".thumbs img[data-i]")
    page.wait_for_function("() => document.querySelectorAll('.thumbs img[data-i]').length === 6", timeout=ms(15000))
    assert imgs.count() == 6
    cap = lambda sel: page.evaluate(f"[...document.querySelectorAll('.thumbs {sel}')].map(i => i.parentElement.querySelector('.cap').textContent.slice(-9)).sort()")
    clicked = page.evaluate("document.querySelectorAll('.thumbs img[data-i]')[2].parentElement.querySelector('.cap').textContent.slice(-9)")
    alle = cap("img[data-i]")
    page.evaluate("document.querySelectorAll('.thumbs img[data-i]')[2].scrollIntoView({block: 'start'})")     # nicht unter der Auswahlleiste klicken
    nsel = lambda n: page.wait_for_function("n => document.querySelectorAll('.thumbs img.sel').length === n", arg=n, timeout=ms(15000))      # 3.78.1: auf die Auswahl warten (sie wird nach dem Klick gesetzt), nicht sofort lesen
    imgs.nth(2).click(force=True)
    nsel(len([x for x in alle if x >= clicked]))
    assert cap("img.sel") == [x for x in alle if x >= clicked]
    page.click("[data-a=off]"); page.wait_for_function("() => !document.querySelector('.thumbs img.sel')", timeout=ms(15000))
    page.click("button:has-text('Fotos bearbeiten')")
    imgs.nth(2).click(force=True, modifiers=["Shift"])
    nsel(len([x for x in alle if x <= clicked]))
    assert cap("img.sel") == [x for x in alle if x <= clicked]
    imgs.nth(0).click(force=True)                      # danach: einzelnes Foto umschalten
    bis = len([x for x in alle if x <= clicked])
    page.wait_for_function("n => [n - 1, n + 1].includes(document.querySelectorAll('.thumbs img.sel').length)", arg=bis, timeout=ms(15000))
    assert len(cap("img.sel")) in (bis - 1, bis + 1)
    assert not page.errors, page.errors


def test_photo_shift_dialog_moves_selected(page):
    page.errors.clear()
    tid = page.evaluate("TOURS.filter(t => t.source === 'local').sort((a, b) => a.start_ts - b.start_ts)[0].id")
    page.evaluate("location.hash = '#/dash'"); quiet(page, 600)          # frisch aufbauen (Auswahlmodus des vorigen Tests zurücksetzen)
    page.evaluate(f"location.hash = '#/tour/{tid}'"); quiet(page, 1500)
    before = page.evaluate(f"fetch('/api/photos?tour_id={tid}&limit=50').then(r => r.json()).then(j => j.map(p => p.taken_ts).sort())")
    assert len(before) == 6
    page.click("button:has-text('Fotos bearbeiten')")
    page.evaluate("document.querySelectorAll('.thumbs img[data-i]')[5].scrollIntoView({block: 'start'})")
    page.locator(".thumbs img[data-i]").nth(5).click(force=True)           # letztes Foto (und alle späteren: nur dieses)
    page.click("[data-a=shift]"); page.wait_for_selector("#shok")
    page.click("[data-p='-3600']")
    assert "Neue Zeit" in page.inner_text("#shp")
    page.click("#shok"); quiet(page, 1500)
    after = page.evaluate("fetch('/api/photos?limit=500').then(r => r.json()).then(j => j.map(p => p.taken_ts))")
    assert any(b - 3600 in after for b in before[-1:]), (before, after)
    # zurückschieben, damit die übrigen Tests unverändert laufen
    page.evaluate("fetch('/api/photo-shift-ids', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({ids: [...document.querySelectorAll('.nothing')].map(x => 0), delta_s: 0})})")
    ids = page.evaluate("fetch('/api/photos?limit=500').then(r => r.json()).then(j => j.filter(p => p.offset_s === -3600).map(p => p.id))")
    assert ids
    page.evaluate(f"fetch('/api/photo-shift-ids', {{method: 'POST', headers: {{'content-type': 'application/json'}}, body: JSON.stringify({{ids: {ids}, delta_s: 3600}})}})")
    page.wait_for_timeout(800)
    assert not page.errors, page.errors


def test_photo_chain_drag_moves_all_and_saves(page):
    page.errors.clear()
    tid = page.evaluate("TOURS.filter(t => t.source === 'local').sort((a, b) => a.start_ts - b.start_ts)[0].id")
    page.evaluate(f"location.hash = '#/tour/{tid}'")
    page.wait_for_selector("#chb", timeout=ms(15000))
    page.wait_for_timeout(500)
    ts = lambda: page.evaluate(f"fetch('/api/photos?tour_id={tid}').then(r => r.json()).then(a => a.map(p => p.taken_ts))")
    before = ts()
    assert len(before) == 6
    page.click("#chb")
    pos = page.evaluate("""() => {
      const c = window._chain, m = c.items[0].m, tgt = c.atTime(1200 * 1000);
      const f = map.latLngToContainerPoint(m.getLatLng()), to = map.latLngToContainerPoint(L.latLng(tgt[0], tgt[1])), r = document.getElementById('tm').getBoundingClientRect();
      return {fx: r.left + f.x, fy: r.top + f.y, tx: r.left + to.x, ty: r.top + to.y};
    }""")
    page.mouse.move(pos["fx"], pos["fy"]); page.mouse.down()
    page.mouse.move((pos["fx"] + pos["tx"]) / 2, (pos["fy"] + pos["ty"]) / 2, steps=6)
    page.mouse.move(pos["tx"], pos["ty"], steps=6); page.mouse.up()
    assert "Min." in page.inner_text("#chi") and not page.is_disabled("#chok")
    # die anderen Fotos sind mitgewandert: Foto 5 (25 min nach Start) liegt jetzt am Streckenende (Zeit begrenzt)
    moved = page.evaluate("window._chain.items.map(i => [i.m.getLatLng().lat, i.m.getLatLng().lng])")
    assert len({tuple(round(x, 5) for x in m) for m in moved}) >= 5
    page.click("#chok"); quiet(page, 1500)
    after = ts()
    diffs = {a - b for a, b in zip(after, before)}
    assert len(diffs) == 1 and abs(diffs.pop() - 1200) < 60              # alle Fotos um denselben Betrag verschoben
    page.click("#chb"); page.click("#chre")
    page.wait_for_selector(".uidlg .uibox"); page.locator(".uidlg .uifoot button", has_text="Zurücknehmen").click(); quiet(page, 1500)
    assert ts() == before                                                # Original-Zeiten wiederhergestellt
    assert not page.errors, page.errors


def test_english_ui(page, app_url):
    """Englische Oberfläche: Navigation und Datumsformat übersetzt, keine JavaScript-Fehler, Umschalten zurück funktioniert."""
    if True:
        b = page.context.browser
        ctx = b.new_context(locale="en-US")
        pg = ctx.new_page()
        pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app_url) else r.continue_())
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(app_url + "/#/dash"); quiet(pg, 1500)
        nav = pg.inner_text("#nav")
        assert "Overview" in nav and "Tours" in nav and "Photos" in nav and "Übersicht" not in nav
        for v in ("tours", "photos", "admin", "check", "records"):
            pg.goto(app_url + f"/#/{v}"); quiet(pg, 600)
        assert pg.evaluate("document.documentElement.lang") == "en"
        pg.select_option("#langsw", "de"); quiet(pg, 1200)
        assert "Übersicht" in pg.inner_text("#nav")
        assert not errs, errs
        ctx.close()


def test_trackfix_dialog_opens(page):
    page.goto(page.url.split("#")[0] + "#/dash"); page.wait_for_timeout(300)
    tid = _tour_id(page)
    page.goto(page.url.split("#")[0] + f"#/tour/{tid}"); quiet(page, 1200)
    page.evaluate("document.querySelector(\"#etfix\").click()"); page.wait_for_selector("#tfb #tfno", timeout=ms(15000))
    assert "Track" in page.inner_text(".uimod .uibox")
    page.click("#tfno")
    assert not page.errors, page.errors


def test_french_and_spanish_ui(page, app_url):
    """Französische und spanische Oberfläche: Navigation übersetzt, Datumsformat, keine JavaScript-Fehler."""
    for loc, word, nope in (("fr-FR", "Aperçu", "Übersicht"), ("es-ES", "Resumen", "Übersicht")):
        ctx = page.context.browser.new_context(locale=loc)
        pg = ctx.new_page()
        pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app_url) else r.continue_())
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(app_url + "/#/dash"); quiet(pg, 1500)
        nav = pg.inner_text("#nav")
        assert word in nav and nope not in nav, nav
        for v in ("tours", "photos", "admin", "check"):
            pg.goto(app_url + f"/#/{v}"); pg.wait_for_timeout(500)
        assert pg.evaluate("document.documentElement.lang") == loc[:2]
        assert not errs, errs
        ctx.close()


def test_multiday_series_view(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    r = page.evaluate("""() => {
      const loc = TOURS.filter(t => t.source === 'local').slice(0, 3), old = loc.map(t => t.name);
      loc.forEach((t, i) => (t.name = 'Alpenüberquerung E5 - Tag ' + (i + 4)));
      const L = seriesList();
      window.__old = old; window.__loc = loc;
      return {n: L.length, e: L[0] && L[0].n, id: L[0] && L[0].id};
    }""")
    assert r["n"] == 1 and r["e"] == 3
    page.goto(base + "#/trips"); quiet(page, 1200)
    assert "Mehrtagestouren" in page.inner_text("main") and "Alpenüberquerung E5" in page.inner_text("main")
    has = page.evaluate("async () => { const ids = new Set(window.__loc.map(t => t.id)); const cv = await api('/api/tour-covers'); return [...ids].some(i => cv[i]); }")
    bg = page.evaluate("document.querySelector('.otdg .otd').style.backgroundImage")
    assert (not has) or "/pic/" in bg, bg
    page.goto(base + "#/series/" + r["id"]); quiet(page, 1500)
    assert "3 Etappen" in page.inner_text("main")
    page.evaluate("() => window.__loc.forEach((t, i) => (t.name = window.__old[i]))")
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    assert not page.errors, page.errors


def test_profile_photo_markers(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    tid = page.evaluate("""async () => { const ph = await api('/api/photos?limit=500'); const p = ph.find(x => x.tour_id); return p && p.tour_id; }""")
    if not tid:
        return
    page.goto(base + "#/tour/" + tid); quiet(page, 2500)
    n = page.evaluate("document.querySelectorAll('#psvg .pph').length")
    assert n >= 1, "keine Foto-Marker im Höhenprofil"      # Testfotos haben keine GPS-Position: Zuordnung über die Zeit
    page.evaluate("document.querySelector('#psvg .pph').dispatchEvent(new MouseEvent('click', {bubbles: true}))")
    page.wait_for_timeout(300)
    assert page.evaluate("document.querySelector('#lb').classList.contains('on')")
    page.evaluate("document.querySelector('#lb').classList.remove('on')")        # Foto-Ansicht schließen, damit Folgetests nicht verdeckt werden
    assert not page.errors, page.errors


def test_tourblatt(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    tid = page.evaluate("TOURS[0].id")
    page.goto(base + "#/tour/" + tid); quiet(page, 1500)
    assert page.locator("#esheet").count() == 1
    page.goto(base + "#/sheet/" + tid); quiet(page, 2000)
    assert page.locator(".sheet h1").count() == 1 and page.locator("#shp").count() == 1
    assert page.locator(".sheet .leaflet-container").count() == 1
    assert not page.errors, page.errors


def test_goal_forecast_text(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    page.evaluate("""async () => { const y = new Date().getFullYear(); window.__g = []; for (const t of [1, 99999]) { await api('/api/goals', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({year: y, metric: 'km', sport: '', target: t})}); } }""")
    page.goto(base + "#/dash?y=" + str(heute().year)); quiet(page, 1500)
    txt = page.inner_text("#goals")
    assert "Ziel erreicht" in txt or "Prognose" in txt, txt
    assert "verfehlt" in txt or "voraussichtlich" in txt or "Ziel erreicht" in txt, txt
    page.evaluate("""async () => { for (const g of await api('/api/goals')) await api('/api/goals/' + g.id, {method: 'DELETE'}); }""")
    assert not page.errors, page.errors


def test_best_photos_button(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    tid = page.evaluate("""async () => { const ph = await api('/api/photos?limit=500'); const p = ph.find(x => x.tour_id); return p && p.tour_id; }""")
    assert tid
    page.goto(base + "#/tour/" + tid); quiet(page, 2000)
    assert page.locator("#pbest").count() == 1
    page.click("#pbest"); quiet(page, 1200)
    assert "beste von" in page.inner_text("#pc"), page.inner_text("#pc")
    assert page.locator("#ss").get_attribute("href").endswith("best=10")
    assert not page.errors, page.errors


ADMIN_REITER = ["Allgemein", "Sportarten", "Touren holen", "Fotos", "Handy & App", "Daten & Pflege", "Sicherung & Zugang"]


def admin_bereit(page, timeout=ms(15000)):
    """Verwaltung ist aufgebaut: sieben Reiterknöpfe und sieben Bereiche, genau ein Bereich sichtbar (13-start.js baut Knöpfe und Bereiche auf und blendet dann alle außer dem gewählten aus) –
    statt nach einer festen Ruhezeit zu lesen (unter Last war die Liste der Reiter bzw. der sichtbaren Bereiche dann noch leer)."""
    page.wait_for_function("(n) => { const b = document.querySelectorAll('#atabs button'), t = [...document.querySelectorAll('.atab')]; return b.length === n && t.length >= n && t.some(s => s.style.display !== 'none'); }",
                           arg=len(ADMIN_REITER), timeout=timeout)


def admin_sichtbar(page, erwartet, timeout=ms(15000)):
    """Wartet, bis genau die Bereiche `erwartet` (data-t) sichtbar sind, und gibt die Liste zurück (bei Abweichung zeigt der assert die echte Liste)."""
    js = "() => [...document.querySelectorAll('.atab')].filter(s => s.style.display !== 'none').map(s => s.dataset.t)"
    try:
        page.wait_for_function("(w) => { const v = (" + js + ")(); return v.length === w.length && v.every((x, i) => x === w[i]); }", arg=erwartet, timeout=timeout)
    except Exception:  # noqa: BLE001 - der assert des Aufrufers nennt die tatsächliche Liste
        pass
    return page.evaluate(js)


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md)
def test_admin_tabs(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    page.evaluate("localStorage.removeItem('admtab')")
    page.goto(base + "#/admin"); admin_bereit(page)
    tabs = page.evaluate("[...document.querySelectorAll('#atabs button')].map(b => b.textContent)")
    assert tabs == ADMIN_REITER, tabs
    vis = lambda erwartet: admin_sichtbar(page, erwartet)
    assert vis(["allgemein"]) == ["allgemein"]
    for t, word in (("sportarten", "Sportarten-Katalog"), ("quellen", "Komoot"), ("quellen", "Portale"), ("allgemein", "Automatik"), ("fotos", "Fotos importieren"), ("fotos", "Fernseher"), ("handy", "Auf dem Handy"), ("pflege", "Datenpflege"), ("sicher", "Sicherung")):
        page.click(f"#atabs [data-t={t}]")
        assert vis([t]) == [t] and word in page.inner_text(f".atab[data-t={t}]"), (t, word)
    assert "tab=sicher" in page.url
    assert page.locator("#save").is_visible()                      # Speichern-Leiste bleibt auf jedem Reiter erreichbar
    page.goto(base + "#/admin?strava=ok"); admin_bereit(page)
    assert vis(["quellen"]) == ["quellen"]                                     # 3.99.0: „Hochladen & Planen“ ist in „Touren holen“ aufgegangen
    page.goto(base + "#/admin?tab=auto"); admin_bereit(page)          # alte Adresse: Allgemein (Abschnitt Automatik)
    assert vis(["allgemein"]) == ["allgemein"] and "Automatik" in page.inner_text('.atab[data-t="allgemein"]')
    assert not page.errors, page.errors


def test_repeat_badge(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); quiet(page, 800)
    page.evaluate("REP = Object.fromEntries(TOURS.slice(0, 2).map((t, i) => [t.id, {n: 3, start_ts: t.start_ts, with: [{id: TOURS[2].id, start_ts: TOURS[2].start_ts}, {id: TOURS[3].id, start_ts: TOURS[3].start_ts}]}]))")
    page.goto(base + "#/tours"); quiet(page, 1200)
    assert page.locator(".tr .rep").count() >= 1
    tid = page.evaluate("TOURS[0].id")
    page.goto(base + "#/tour/" + tid); quiet(page, 1500)
    assert "3-mal" in page.inner_text("#repnote")
    assert not page.errors, page.errors


def test_clean_unused_dialog(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.wait_for_timeout(300)
    ids = page.evaluate("""async () => { const ph = await api('/api/photos?limit=500'); const id = ph[0].id; await api('/api/photo-unassign', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({ids: [id], exclude: true})}); return id; }""")
    page.goto(base + "#/photos"); quiet(page, 1800)
    assert page.locator("#pclean").count() == 1
    page.click("#pclean"); quiet(page, 800)
    assert page.locator("#cudo").is_disabled()                    # erst nach Auswahl eines Jahres möglich
    page.click("#cuy input"); assert "endgültig löschen" in page.inner_text("#cudo")
    page.click("#cuno")
    assert not page.errors, page.errors


def test_update_panel_inside_tab_and_check_button(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/admin?tab=uebersicht"); quiet(page, 2500)
    assert page.evaluate("document.querySelectorAll('#ucheck').length") == 1
    assert page.evaluate("!!document.querySelector('#upd #ucheck')"), "Update-Bereich liegt nicht mehr in seinem Container"
    page.click("#ucheck"); quiet(page, 2500)
    assert "Installiert" in page.inner_text("#upd")
    assert not page.errors, page.errors


def test_sport_figs_and_steep_button(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); quiet(page, 600)
    tid = page.evaluate("TOURS.find(t => t.sport === 'hike' && t.source === 'local').id")
    page.goto(base + "#/tour/" + tid); quiet(page, 2500)
    txt = page.inner_text("#sfigs")
    assert "Gehzeit" in txt and "steilster Abschnitt" in txt
    assert page.locator("#tm .smap").count() == 1
    page.click("#tm .smap"); page.wait_for_timeout(300)
    assert page.locator("#tm .sleg").count() == 1
    assert not page.errors, page.errors


def test_sport_metrics_ski_and_bike(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); quiet(page, 600)
    r = page.evaluate("""() => {
      // 2 km bergauf (10 %), dann 2 km bergab (-12 %) mit Pause dazwischen; alle 20 m ein Punkt, 4 km/h hoch, 30 km/h runter
      const pts = []; let t = 0, z = 1000, lat = 47;
      for (let i = 0; i < 100; i++) { pts.push([lat, 10, z, t]); lat += 20 / 111320; z += 2; t += 18000; }
      pts.push([lat, 10, z, t + 600000]); t += 600000;
      for (let i = 0; i < 100; i++) { lat += 20 / 111320; z -= 2.4; t += 2400; pts.push([lat, 10, z, t]); }
      const m = sportMetrics(pts);
      return {m: {tUp: m.tUp, tDown: m.tDown, tPause: m.tPause, down: m.down, maxV: m.maxV, maxG: m.maxG},
              ski: sportFigs({sport: 'skitour'}, m).map(x => x[2]), bike: sportFigs({sport: 'mtb'}, m).map(x => x[2]), run: sportFigs({sport: 'jogging'}, m).map(x => x[1])};
    }""")
    m = r["m"]
    assert 1700 < m["tUp"] < 1900 and 150 < m["tDown"] < 260
    assert 500 < m["tPause"] < 700 and 220 < m["down"] < 260
    assert 25 < m["maxV"] < 33 and -14 < m["maxG"] < -10
    assert "Aufstieg" in r["ski"] and "Abfahrt" in r["ski"] and "Höchstes Tempo" in r["bike"] and "min/km" in r["run"]
    assert not page.errors, page.errors


def test_gear_row_and_season_filter(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); quiet(page, 600)
    tid = page.evaluate("""async () => { await api('/api/gear', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({name: 'Testschuhe', kind: 'Schuhe', sports: ['hike'], limit_km: 5})}); return TOURS.find(t => t.sport === 'hike' && t.source === 'local').id; }""")
    page.goto(base + "#/tour/" + tid); quiet(page, 2000)
    assert "Testschuhe" in page.inner_text("#gearrow")
    page.goto(base + "#/gear"); quiet(page, 2500)                       # 3.139.0: Ausrüstung ist eine eigene Seite
    assert "Testschuhe" in page.inner_text("#gearsec") and "Wechsel fällig" in page.inner_text("#gearsec")
    page.goto(base + "#/tours"); quiet(page, 1200)
    n_all = page.evaluate("TOURS.length")
    waehle(page, "#fz", "winter"); page.wait_for_timeout(300)
    cnt = page.evaluate("TOURS.filter(t => seasonOf(t.date) === 'winter').length")
    assert page.locator(".tr").count() == cnt < n_all
    assert not page.errors, page.errors


def test_wishlist_season_select(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/wanderfuehrer"); quiet(page, 2500)
    sel = page.locator("#wlist .wseason")
    assert sel.count() == 1
    now = page.evaluate("seasonOfMonth(new Date().getMonth() + 1)")
    sel.select_option(now); page.wait_for_timeout(500)
    assert "passt jetzt" in page.inner_text("#wlist")
    assert page.locator("#wlist .plan-g").count() == 1 and page.locator("#wlist .plan-l").count() == 1
    assert page.evaluate("api('/api/wishlist').then(l => l.find(x => x.title === 'Winterrunde').season)") == now
    assert not page.errors, page.errors


def test_stars_safety_compare_and_note_size(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); quiet(page, 700)
    tid = page.evaluate("TOURS.find(t => t.sport === 'hike' && t.source === 'local').id")
    other = page.evaluate("TOURS.filter(t => t.source === 'local')[1].id")
    page.evaluate("""async id => { await api('/api/tours/' + id + '/sport', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({sport: 'skitour'})}); await loadTours(); }""", tid)
    page.evaluate("window.REPP")      # echte Wiederholungs-Auswertung abwarten (4 gleiche Runden)
    page.goto(base + "#/tour/" + tid); page.wait_for_selector("#starrow", timeout=ms(20000))
    # Sterne
    page.click("#starrow .st[data-n='4']"); page.wait_for_timeout(400)
    assert page.evaluate("BY[%r].stars" % tid) == 4 and page.locator("#starrow .st.on").count() == 4
    # Sicherheit (Skitour)
    assert page.locator("#safety").count() == 1
    page.click("#safety summary"); page.click("#slvl [data-l='3']")
    page.click("#sgear label:has-text('LVS')"); page.fill("#snote", "Triebschnee am Grat"); page.click("#ssave"); page.wait_for_timeout(500)
    assert "gespeichert" in page.inner_text("#smsg")
    assert page.evaluate("api('/api/tours/%s/safety').then(s => [s.level, s.gear, s.note])" % tid) == [3, ["lvs"], "Triebschnee am Grat"]
    # Vergleich derselben Strecke: steht seit 3.16.0 auf der Unterseite Auswertung
    page.goto(base + "#/tour/" + tid + "/auswertung"); page.wait_for_selector("#cmpseg", timeout=ms(15000))
    assert page.locator("#cmpseg").count() == 1 and "schnellste von" in page.inner_text("#cmpseg")
    page.goto(base + "#/tour/" + tid); page.wait_for_selector("#starrow", timeout=ms(20000))
    # Größe der Notizbox wird gemerkt (3.97.0: die Notiz ist eingeklappt, „Notiz hinzufügen“ klappt das Feld auf)
    page.click("#tnb"); page.wait_for_selector("#note", state="visible")
    page.evaluate("document.querySelector('#note').style.height = '210px'"); page.wait_for_timeout(900)
    assert "210" in page.evaluate("localStorage.getItem('size2:note')")
    page.goto(base + "#/tour/" + other); page.wait_for_selector("#starrow", timeout=ms(20000))
    assert not page.locator("#note").is_visible()                          # auf der nächsten Tour wieder eingeklappt
    page.click("#tnb"); page.wait_for_selector("#note", state="visible")
    assert 200 <= page.evaluate("document.querySelector('#note').offsetHeight") <= 220
    # lange Notiz: Box wächst mit, damit der ganze Text lesbar ist
    page.fill("#note", "\n".join(f"Zeile {i}" for i in range(30)))
    assert page.evaluate("document.querySelector('#note').offsetHeight >= document.querySelector('#note').scrollHeight")
    # 3.47.1: die automatisch vergrößerte Höhe einer langen Notiz wird NICHT als gewählte Größe gemerkt
    page.wait_for_timeout(900)
    assert page.evaluate("JSON.parse(localStorage.getItem('size2:note')).h") == 210
    # Regression: Tippen darf die Box nicht Zeichen für Zeichen aufblähen
    page.fill("#note", "")
    page.evaluate("document.querySelector('#note').style.height = '120px'"); page.wait_for_timeout(500)
    page.click("#note"); page.keyboard.type("x" * 40)
    h = page.evaluate("document.querySelector('#note').offsetHeight")
    assert h <= 140, h
    # Liste: Bewertungsfilter
    page.evaluate("sessionStorage.clear()")
    page.goto(base + "#/tours"); quiet(page, 1200)
    waehle(page, "#fb", "4"); page.wait_for_timeout(300)
    assert page.locator(".tr").count() == 1 and "★" in page.inner_text(".tr")
    assert not page.errors, page.errors


def test_goal_sport_groups(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); quiet(page, 700)
    r = page.evaluate("""() => { const y = TOURS[0].y; return ['grp:foot', 'grp:bike', 'grp:ski', 'hike', ''].map(s => goalVal({year: y, sport: s, metric: 'count'}, TOURS)); }""")
    assert r[0] + r[1] + r[2] >= 1 and r[4] >= r[3]
    page.goto(base + "#/stats"); quiet(page, 1500)
    opts = page.evaluate("[...document.querySelectorAll('.zlsp [data-sp]')].map(o => o.textContent).join('|')")     # 3.61.0: Favoriten-Sportarten und „Mehr …“
    assert opts.count("Alle Rad-Sportarten") == 0 and "Kajak / Kanu" in opts and "Schneeschuh" in opts     # 3.59.0: keine festen Gruppen mehr (ältere Ziele „grp:…“ zählen weiter), alle Aktivitäten
    assert not page.errors, page.errors


def test_ui_password_panel(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/admin?tab=sicher"); quiet(page, 1500)
    assert page.locator("#uipws").count() == 1 and "nicht passwortgeschützt" in page.inner_text("#uipw")
    page.fill("#uipw1", "abcdef"); page.fill("#uipw2", "abcdeX"); page.click("#uipws")
    assert "stimmen nicht überein" in page.inner_text("#uipwm")
    page.fill("#uipw1", "abc"); page.fill("#uipw2", "abc"); page.click("#uipws")
    assert "mindestens 6" in page.inner_text("#uipwm")
    assert not page.errors, page.errors


def test_plan_page(page):
    import json as _j
    base = page.url.split("#")[0]
    page.route("**/api/plan/elevation", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ele":[500,520,560,540,600,640],"up":140,"down":20,"max":640,"min":500}'))

    def route(r):
        b = _j.loads(r.request.post_data)
        (la1, lo1), (la2, lo2), alt = b["a"], b["b"], b.get("alt", 0)
        mid = [(la1 + la2) / 2 + 0.02 * (alt + 1), (lo1 + lo2) / 2]                     # Umweg: je Alternative weiter weg
        pts = [[la1, lo1, 500], mid + [520], [la2, lo2, 540]]
        r.fulfill(status=200, content_type="application/json", body=_j.dumps({"pts": pts, "km": 2.0 + alt, "up": 40 + 10 * alt, "time_s": 1800, "alt": alt}))
    page.route("**/api/plan/route", route)
    page.goto(base + "#/tours"); quiet(page, 1200)
    assert page.locator("#plink").count() == 1
    page.click("#plink"); quiet(page, 1200)
    page.evaluate("""() => { const m = map; [[48.0, 8.0], [48.01, 8.01], [48.02, 8.0]].forEach(p => m.fire('click', {latlng: L.latLng(p[0], p[1])})); }""")
    page.wait_for_timeout(1800)
    txt = page.inner_text("#pf")
    assert "Strecke" in txt and "140" in txt and "Geschätzte Zeit" in txt
    km = lambda: float(page.inner_text("#pf").split("km")[0].replace(",", "."))
    k0 = km()
    assert k0 > 6                                                                      # geroutete Umwege statt Luftlinie (≈ 2,7 km)
    assert page.locator("#pprof svg").count() == 1
    # Alternativen für den ausgewählten (letzten) Abschnitt
    assert "Abschnitt 2 von 2" in page.inner_text("#pseg")
    page.click("#palts"); quiet(page, 1200)
    assert page.locator("#paltl .alt-c").count() == 4
    page.click("#paltl .alt-c[data-a='2']"); quiet(page, 1800)
    k1 = km()
    assert k1 > k0 + 1                                                                 # gewählte Alternative ist länger
    r = page.evaluate("""() => { const d = densify([[48, 8], [48.01, 8]], 50); return [d.length, paceModel('hike').n >= 0, parseGpxPts('<gpx><trk><trkseg><trkpt lat="1" lon="2"/><trkpt lat="3" lon="4"/></trkseg></trk></gpx>').length]; }""")
    assert 20 <= r[0] <= 25 and r[2] == 2
    page.fill("#pn", "Meine Testplanung"); page.click("#psave"); quiet(page, 800)
    assert "gespeichert" in page.inner_text("#pmsg") and "Meine Testplanung" in page.inner_text("#plist")
    page.click("#pclr"); page.click(".uidlg .uidanger"); page.wait_for_timeout(300)               # 3.115.0: Rückfrage „Alle Punkte entfernen?“
    assert page.evaluate("document.querySelector('#pf').innerText").startswith("Setze")
    page.click("#plist [data-p]"); quiet(page, 1800)
    assert page.input_value("#pn") == "Meine Testplanung" and abs(km() - k1) < 0.05      # gewählte Alternative bleibt erhalten
    # „Wegen folgen“ aus: gerade Linien (Luftlinie ≈ 2,5 km statt 5 km)
    page.click("#prt + *") if False else page.evaluate("document.querySelector('#prt').click()")
    page.wait_for_timeout(1500)
    assert 2.5 < km() < 2.9
    assert not page.errors, page.errors


def test_plan_switch_ui_and_album_stats(page):
    base = page.url.split("#")[0]
    page.evaluate("api('/api/settings', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({plan_enabled: '1', plan_mode: '', brouter_url: ''})})")
    page.goto(base + "#/tours"); quiet(page, 1200)
    assert page.locator("#plink").count() == 1
    page.goto(base + "#/admin?tab=weitergabe"); quiet(page, 1500)          # alte Adresse: Touren holen (Abschnitt Tourplanung)
    assert page.locator("#brpanel").count() == 1 and page.is_visible("#brpanel")
    page.check('input[name="pm"][value="local"]')
    assert page.is_visible("#pinst") and "install-brouter.sh" in page.inner_text("#pinst")
    assert ":17777/brouter" in page.input_value("#purl")
    page.route("**/api/plan/test", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok": true, "msg": "BRouter antwortet, Routen werden berechnet ✓"}'))
    page.click("#ptest"); page.wait_for_timeout(500)
    assert "antwortet" in page.inner_text("#ptm")
    page.uncheck("#pon"); assert not page.is_visible("#pbox")
    page.click("#save"); quiet(page, 600)
    page.goto(base + "#/tours"); quiet(page, 1200)
    assert page.locator("#plink").count() == 0
    page.goto(base + "#/plan"); quiet(page, 800)
    assert "ausgeschaltet" in page.inner_text("main")
    page.evaluate("api('/api/settings', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({plan_enabled: '1', plan_mode: '', brouter_url: ''})})")
    # Statistik je Aktivität in Alben/Reisen
    tid = page.evaluate("TOURS.filter(t => t.sport === 'hike')[0].id")
    page.evaluate("api('/api/tours/%s/tags', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({tags: ['statstest']})})" % tid)
    page.goto(base + "#/tours"); page.reload(); quiet(page, 800)
    page.goto(base + "#/album/statstest"); quiet(page, 1500)
    txt = page.inner_text("main")
    assert "Statistik nach Sportart" in txt and "Abstieg" in txt and "Wandern" in txt, txt[:400]


def test_trip_edit_and_pdf_sheet(page):
    import json as _j
    base = page.url.split("#")[0]
    page.goto(base + "#/tours"); quiet(page, 1000)
    ids = page.evaluate("TOURS.slice(0, 3).map(t => t.id)")
    day = lambda i: page.evaluate("TOURS.find(t => t.id === '%s').date.slice(0, 10)" % ids[i])
    fake = [{"id": ids[0], "region": "Kanaren", "country": "Spanien", "start": day(0), "end": day(0), "days": 1, "tours": ids, "km": 10, "up_m": 100, "h": 2, "photo": None}]
    page.route("**/api/trips", lambda r: r.fulfill(status=200, content_type="application/json", body=_j.dumps(fake)))
    page.goto(base + "#/trip/" + ids[0]); quiet(page, 1500)
    assert page.locator("#tredit").count() == 1 and page.locator("#trpdf").count() == 1
    assert "Statistik nach Sportart" in page.inner_text("main")
    page.click("#tredit")
    assert page.input_value("#tn") == "Kanaren" and page.locator("#tf").count() == 1
    page.click("#tno")
    page.click("#trpdf"); quiet(page, 1800)
    txt = page.inner_text("main")
    assert "Kanaren" in txt and "Tag für Tag" in txt and "Statistik nach Sportart" in txt and "Drucken" in txt
    assert page.locator("#tm").count() == 1 and page.locator("#pdfdl").count() == 1


def test_pdf_photo_choice(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/tours"); quiet(page, 1000)
    tid = page.evaluate("(TOURS.find(t => t.photos) || TOURS[0]).id")
    page.goto(base + "#/sheet/" + tid); quiet(page, 1500)
    assert page.locator("#pdfon").is_checked() and page.input_value("#pdfn") == "6"
    n_on = page.locator("#th .th").count()
    page.select_option("#pdfn", "3"); quiet(page, 800)
    assert page.locator("#th .th").count() <= 3
    s = page.evaluate("api('/api/settings').then(s => [s.pdf_photos, s.pdf_photo_n])")
    assert s == ["1", "3"]
    page.uncheck("#pdfon"); page.wait_for_timeout(800)
    assert page.locator("#th .th").count() == 0 and page.is_disabled("#pdfn")
    assert page.evaluate("api('/api/settings').then(s => s.pdf_photos)") == "0"
    # gilt appweit: auch im Jahresrückblick
    page.goto(base + "#/recap/2024"); quiet(page, 1500)
    assert page.locator("#pdfon").count() == 1 and not page.locator("#pdfon").is_checked()
    page.evaluate("api('/api/settings', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({pdf_photos: '1', pdf_photo_n: '6'})})")


def text_da(page, sel, *teile, timeout=ms(15000)):
    """Wartet, bis der Text von `sel` alle `teile` enthält (nach quiet kann die Seite unter Last noch den Platzhalter zeigen); bei Zeitüberschreitung prüft der assert des Aufrufers und nennt den echten Text."""
    try:
        page.wait_for_function("([s, t]) => { const e = document.querySelector(s); return !!e && t.every(x => e.innerText.includes(x)); }", arg=[sel, list(teile)], timeout=timeout)
    except Exception:  # noqa: BLE001
        pass


def test_share_result_and_handy_panel(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/shared?t=1&d=0&a=1&p=2&x=1"); quiet(page, 1200); text_da(page, "main", "1 Tour importiert", "2 Fotos empfangen", "nicht unterstützt")
    txt = page.inner_text("main")
    assert "1 Tour importiert" in txt and "2 Fotos empfangen" in txt and "nicht unterstützt" in txt
    page.goto(base + "#/shared?t=0&d=1&a=1"); quiet(page, 800); text_da(page, "main", "schon vorhanden")
    assert "schon vorhanden" in page.inner_text("main")
    page.goto(base + "#/admin?tab=handy"); admin_bereit(page); quiet(page, 1500); text_da(page, "#handy", "Teilen-Menü")
    assert page.locator("#handy").count() == 1 and page.is_visible("#handy")
    assert "Teilen-Menü" in page.inner_text("#handy")


def test_offline_banner(page):
    base = page.url.split("#")[0]
    page.goto(base + "#/tours"); quiet(page, 800)
    assert page.locator("#offbar").count() == 0
    page.context.set_offline(True)
    page.evaluate("window.dispatchEvent(new Event('offline'))"); page.wait_for_selector("#offbar", state="attached", timeout=ms(15000))
    assert page.locator("#offbar").count() == 1 and "Offline" in page.inner_text("#offbar")
    page.context.set_offline(False)
    page.evaluate("window.dispatchEvent(new Event('online'))"); page.wait_for_selector("#offbar", state="detached", timeout=ms(15000))
    assert page.locator("#offbar").count() == 0


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md)
def test_record_view_app(page):
    """Aufzeichnungsseite mit nachgebildeter Android-Brücke (window.MTApp)."""
    base = page.url.split("#")[0]
    page.add_init_script("""
      window._st = {state:'idle', sport:'hike', name:'', count:0, dist_m:0, up_m:0, down_m:0, active_s:0, gps:true};
      window._g = '<?xml version="1.0"?><gpx version="1.1"><trk><type>hike</type><trkseg>' + Array.from({length:30},(_, i)=>`<trkpt lat="${47+i*0.0006}" lon="11"><ele>${900+i*4}</ele><time>2026-08-01T07:${String(i).padStart(2,'0')}:00Z</time></trkpt>`).join('') + '</trkseg></trk></gpx>';
      window.MTApp = {version:()=>'2.0.0', serverUrl:()=>location.origin, hasPermission:()=>true, requestPermission(){}, openBatterySettings(){}, changeServer(){},
        status:()=>JSON.stringify(window._st), points:()=>'[[47,11],[47.001,11.001]]',
        startRecording(s,n){window._st={...window._st,state:'recording',sport:s,name:n,dist_m:1234,up_m:56,active_s:75}},
        pauseRecording(){window._st.state='paused'}, resumeRecording(){window._st.state='recording'},
        stopRecording(){window._st.state='finished'}, takeFinished:()=>window._g, markUploaded(){window._st.state='idle'}, discardRecording(){window._st.state='idle'},
        diagnose:()=>JSON.stringify({version:'2.0.0',android:'14',device:'Test',server:location.origin,loc_perm:true,gps_on:true,notif_perm:true,battery_free:false,status:window._st}), logText:()=>'Start', clearLog(){}, appLog(){}, shareText(){}};
    """)
    page.goto(base + "#/dash"); page.reload(); quiet(page, 800)
    assert page.locator('nav a[data-k="record"]').count() == 1
    page.set_viewport_size({"width": 390, "height": 800})
    page.wait_for_selector("#tabbar a.trec", timeout=ms(15000))              # 3.49.0: in der App der mittlere Reiter der Tab-Leiste (nicht mehr unter „Mehr“)
    page.click("#tmore"); page.wait_for_selector(".uimod .moregrid a", timeout=ms(15000))
    assert page.locator('.moregrid a[href="#/record"]').count() == 0 and page.locator('.moregrid a[href="#/photos"]').count() == 1
    page.keyboard.press("Escape")
    page.evaluate("() => document.querySelectorAll('.uimod').forEach(m => m.remove())")
    page.locator("#tabbar a.trec").click(); page.wait_for_function("() => location.hash === '#/record'", timeout=ms(15000))
    page.set_viewport_size({"width": 1280, "height": 800})
    page.wait_for_selector("#rstart", timeout=ms(15000))
    open_details(page, "#rset")
    page.fill("#rname", "Testrunde"); page.click("#rstart"); page.wait_for_selector("#rstop", timeout=ms(15000))
    assert "1,23" in page.inner_text("#rd") and page.locator("#rmap").count() == 1
    # 3.49.0: versehentliches Antippen beendet NICHT – erst die Rückfrage (früher: gedrückt halten)
    page.click("#rstop"); page.wait_for_selector(".uidlg .uibox", timeout=ms(15000))
    assert page.evaluate("() => window._st.state") == "recording" and page.locator("#rstop").count() == 1
    page.locator(".uidlg .uifoot button", has_text="Weiter aufzeichnen").click()
    page.wait_for_function("() => !document.querySelector('.uidlg')", timeout=ms(15000))
    assert page.evaluate("() => window._st.state") == "recording", "Abbrechen darf nicht beenden"
    page.click("#rstop"); page.wait_for_selector(".uidlg .uibox", timeout=ms(15000))
    page.locator(".uidlg .uifoot button", has_text="Beenden").click()
    page.wait_for_selector('#rup[data-p="saved"]', timeout=ms(15000))          # das Hochladen beginnt von selbst
    page.click("#rview"); page.wait_for_function("() => location.hash.startsWith('#/tour/')", timeout=ms(15000))

    page.goto(base + "#/apptest"); quiet(page, 800)
    assert "Nur im Entwicklermodus" in page.locator("#main").inner_text()          # App-Test ist eine Entwickleransicht
    page.evaluate("() => localStorage.setItem('mt_debug', '1')"); page.reload(); quiet(page, 800)
    page.wait_for_function("() => document.querySelector('#main') && document.querySelector('#main').innerText.includes('Server erreichbar')", timeout=ms(15000))
    t = page.inner_text("#main")
    assert "Server erreichbar" in t and "Akku-Optimierung ist aktiv" in t and "GPS ist eingeschaltet" in t


def test_record_route_guidance(page):
    """Route mit Sprachansagen: Auswahl einer Planung/früheren Tour reicht die Punkte an die App weiter."""
    base = page.url.split("#")[0]
    pts = [[47 + i * 0.0005, 11.0 + (0.0004 * max(0, i - 20))] for i in range(41)]
    r = page.evaluate("(p) => fetch('/api/plans', {method:'POST', headers:{'content-type':'application/json'}, body: JSON.stringify({name:'Gipfelrunde', sport:'hike', pts:p, km:2.2})}).then(r => r.status)", pts)
    assert r == 200, r
    page.add_init_script("""
      window._route = null; window._ri = {on:true, has:false};
      window.MTApp = {version:()=>'2.6.0', serverUrl:()=>location.origin, hasPermission:()=>true, requestPermission(){}, openBatterySettings(){}, changeServer(){},
        status:()=>JSON.stringify({state:'idle'}), points:()=>'[]', photoMode:()=>'now', setPhotoMode(){}, backups:()=>'[]',
        setRoute(p,n){window._route=[p,n]; window._ri={on:true,has:true,name:n,km:2.2,turns:1}}, clearRoute(){window._route=null; window._ri={on:true,has:false}},
        routeInfo:()=>JSON.stringify(window._ri), setGuide(b){window._ri.on=b}, guideTest(){window._tested=true}, routePoints:()=>'[]'};
    """)
    page.goto(base + "#/dash"); page.reload(); quiet(page, 800)
    page.goto(base + "#/record"); quiet(page, 800)
    assert page.locator("#rroute").count() == 1
    page.wait_for_function("() => document.querySelectorAll('#rroute option').length > 1", timeout=ms(15000))
    opts = page.eval_on_selector_all("#rroute option", "o => o.map(x => x.textContent)")
    assert any("Gipfelrunde" in o for o in opts), opts
    page.select_option("#rroute", label=[o for o in opts if "Gipfelrunde" in o][0]); quiet(page, 700)
    route = page.evaluate("window._route")
    assert route and route[1] == "Gipfelrunde" and route[0].count(";") == 40 and "," in route[0], route
    assert "Abbiegungen" in page.inner_text("#rrinfo") and page.locator("#rgtest").count() == 1
    page.click("#rgtest"); assert page.evaluate("window._tested") is True
    page.select_option("#rroute", ""); page.wait_for_timeout(300)
    assert page.evaluate("window._route") is None


def test_mobile_more_sheet_not_covered(page):
    """„Mehr“-Fenster liegt über der Tab-Leiste und ist bis ganz unten erreichbar."""
    base = page.url.split("#")[0]
    page.set_viewport_size({"width": 360, "height": 640})
    page.goto(base + "#/dash"); page.reload(); quiet(page, 800)
    page.click("#tmore"); page.wait_for_timeout(400)
    z = page.evaluate("(()=>{const m=document.querySelector('.uimod'),t=document.querySelector('#tabbar');return [+getComputedStyle(m).zIndex,+getComputedStyle(t).zIndex,getComputedStyle(m.querySelector('.uibox')).overflowY]})()")
    assert z[0] > z[1] and z[2] in ("auto", "scroll")
    box = page.evaluate("(()=>{const b=document.querySelector('.uimod .uibox');b.scrollTop=1e5;const r=document.querySelector('.uimod .uibox').getBoundingClientRect();return [r.bottom,innerHeight]})()")
    assert box[0] <= box[1] + 1


def test_share_send_button(page):
    """„Senden“ erzeugt einen Link und reicht ihn an das Android-Auswahlmenü (MTApp.shareText) weiter."""
    base = page.url.split("#")[0]
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    page.evaluate("window._sent = null; window.MTApp = {shareText: t => { window._sent = t; }, hasPermission: () => true, status: () => '{}', version: () => '2.3.0', serverUrl: () => ''}")
    page.goto(base + "#/tour/" + page.evaluate("TOURS[0].id")); quiet(page, 1200)
    page.wait_for_selector("#esnd", state="attached", timeout=ms(15000))      # „Senden“ wird von der Teilen-Erweiterung nachgereicht (unter Last erst spät): sonst ist querySelector(...) null
    page.evaluate("document.querySelector('#esnd').click()"); page.wait_for_selector(".uidlg .shrdlg", timeout=ms(15000))
    page.locator(".uifoot .btn", has_text="Link erstellen").click(); page.wait_for_function("() => window._sent", timeout=ms(15000))
    sent = page.evaluate("window._sent")
    assert "/s/" in sent and "km" in sent
    page.set_viewport_size({"width": 1280, "height": 900})


def test_3d_flug_fuer_lokale_tour(page):
    """Auch Touren ohne Komoot (Zepp, GPX-Datei, Aufzeichnung) bieten die 3D-Strecke an."""
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    tid = _tour_id(page)
    page.goto(base + "#/tour/" + tid); page.wait_for_selector("#e3d", state="attached", timeout=ms(15000))
    assert page.get_attribute("#e3d", "href") == "#/flight/" + tid


def test_links_overview(page):
    """Übersicht „Freigegebene Links“: Links erscheinen mit Tourname, Laufzeit lässt sich ändern, Widerruf entfernt sie."""
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    page.evaluate("async () => { const id = TOURS[0].id; for (const b of [{days: 7}, {show: true}]) await api('/api/tours/' + id + '/share', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(b)}); }")
    page.goto(base + "#/links"); page.wait_for_selector("[data-rv]", timeout=ms(15000))
    assert page.locator("[data-rv]").count() >= 2 and "Diashow" in page.inner_text("#lkb")
    page.locator("[data-d]").first.select_option("0"); page.wait_for_selector("text=unbegrenzt gültig")
    n = page.locator("[data-rv]").count()
    page.locator("[data-rv]").first.click()
    page.wait_for_selector(".uidlg .uibox"); page.locator(".uidlg .uifoot button", has_text="Widerrufen").click()
    page.wait_for_function("n => document.querySelectorAll('[data-rv]').length === n - 1", arg=n, timeout=ms(15000))
    page.goto(base + "#/admin"); page.wait_for_selector("#lklink", state="attached", timeout=ms(15000))


def test_share_slideshow_button(page):
    """„Diashow senden“ erzeugt einen Diashow-Link; die öffentliche Seite zeigt Titel, Bedienelemente und lädt ohne Konto."""
    base = page.url.split("#")[0]
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    page.evaluate("window._sent = null; window.MTApp = {shareText: t => { window._sent = t; }, hasPermission: () => true, status: () => '{}', version: () => '2.5.0', serverUrl: () => ''}")
    page.goto(base + "#/tour/" + page.evaluate("TOURS[0].id")); quiet(page, 1200)
    page.wait_for_selector("#eshow", state="attached", timeout=ms(15000))
    page.evaluate("document.querySelector('#eshow').click()")
    page.wait_for_selector("#sh_go, .uidlg:not(.uimod) .uibox")
    if page.locator(".uidlg:not(.uimod) .uibox").count():                # falls die Tour keine Fotos hat: Rückfrage im gemeinsamen Dialog bestätigen
        page.locator(".uidlg:not(.uimod) .uifoot button").last.click()
    page.wait_for_selector("#sh_go"); page.select_option("#sh_d", "7"); page.click("#sh_go")
    try:                                                     # ohne Fotos fragt der Dialog erst nach „Senden“ (Link trotzdem erstellen?)
        page.wait_for_function("() => window._sent || document.querySelector('.uidlg:not(.uimod) .uibox')", timeout=ms(15000))
    except Exception:  # noqa: BLE001 - der wait_for_function unten meldet den Fehler
        pass
    if page.locator(".uidlg:not(.uimod) .uibox").count():
        page.locator(".uidlg:not(.uimod) .uifoot button").last.click()
    page.wait_for_function("() => window._sent", timeout=ms(15000))
    sent = page.evaluate("window._sent")
    assert "Diashow" in sent and "/s/" in sent
    link = sent.split()[-1]
    ctx2 = page.context.browser.new_context()             # frischer Browser = kein Konto, keine Cookies
    p2 = ctx2.new_page(); errs = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(link); p2.wait_for_selector("#h:not(:empty)", timeout=ms(15000))
    assert p2.is_visible("#pl") and p2.is_visible("#nx") and not errs
    ctx2.close()
    page.set_viewport_size({"width": 1280, "height": 900})


def test_mobile_tour_menus(page):
    """Mobile Tour-Ansicht: zwei Menüknöpfe statt elf Einzelknöpfe; Menüpunkte lösen die ursprünglichen Funktionen aus."""
    base = page.url.split("#")[0]
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    page.goto(base + "#/tour/" + page.evaluate("TOURS.find(t => t.source === 'local').id")); page.wait_for_selector(".tact .tk", timeout=ms(15000))
    vis = page.evaluate("[...document.querySelectorAll('#main .tact > *')].filter(e => e.offsetParent && e.textContent.trim()).map(e => e.className)")
    assert len(vis) <= 2 and page.is_visible("#main .tact-bar")                  # nur Menüleiste (und ggf. „lokal gespeichert“)
    assert page.locator(".tk").count() == 3          # Ansehen, Teilen & Export, Bearbeiten
    page.wait_for_selector("#esnd", state="attached", timeout=ms(15000))      # „Senden“ wird von der Teilen-Erweiterung nachgereicht
    page.click(".tk[data-g=share]"); page.wait_for_selector(".tactl")
    assert {"esnd", "eshow", "eshr", "egpx"} <= set(page.evaluate("[...document.querySelectorAll('.tactl [data-e]')].map(b => b.dataset.e)"))
    page.click(".tactl [data-e=eshr]"); page.wait_for_selector("#shn")            # „Links verwalten“ öffnet den Link-Dialog
    page.click("#shx"); page.wait_for_timeout(200)
    page.click(".tk[data-g=edit]"); page.wait_for_selector(".tactl")
    assert {"ren", "etag", "etc", "edel"} <= set(page.evaluate("[...document.querySelectorAll('.tactl [data-e]')].map(b => b.dataset.e)"))
    page.click(".tactl [data-e=ren]")
    page.wait_for_selector("#rnn"); page.click("#rcx")
    page.set_viewport_size({"width": 1280, "height": 900})


def test_info_box(page):
    """„Info“ im Mehr-Menü: zeigt App- und Server-Version sowie die Ersteller."""
    base = page.url.split("#")[0]
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base + "#/dash"); page.reload(); quiet(page, 800)
    page.evaluate("window.MTApp = {version: () => '2.5.0', hasPermission: () => true, status: () => '{}', serverUrl: () => ''}")
    page.click("#tmore"); page.click("#mab"); page.wait_for_selector("#abx")
    txt = page.inner_text(".uimod")
    assert "2.5.0" in txt and "Claude" in txt and "Volker Hildebrand" in txt and "Meine Touren" in txt
    page.click("#abx")
    page.set_viewport_size({"width": 1280, "height": 900})


def test_mobile_map_and_more_menu(page):
    """Mobile Karte füllt den Bereich zwischen Kopfzeile und Tab-Leiste (kein Scrollen); „Mehr“ trennt Hauptpunkte von Einstellungen; Ortungsknopf vorhanden."""
    base = page.url.split("#")[0]
    page.set_viewport_size({"width": 360, "height": 640})
    page.goto(base + "#/map"); page.reload(); quiet(page, 1500)
    r = page.evaluate("(()=>{const m=document.querySelector('.mapbox').getBoundingClientRect(),t=document.querySelector('#tabbar').getBoundingClientRect();return [m.bottom,t.top,t.bottom,innerHeight,document.documentElement.scrollHeight]})()")
    assert abs(r[0] - r[1]) <= 1 and r[2] <= r[3] + 1 and r[4] <= r[3] + 1
    assert page.query_selector("#mloc")
    page.click("#tmore"); page.wait_for_timeout(300)
    heads = page.evaluate("[...document.querySelectorAll('.uimod h4')].map(h=>h.textContent)")
    i = heads.index("Diese Seite")                                           # 3.139.0: davor die Gruppen Unterwegs, Rückblick, Daten
    assert heads[:i] == ["Unterwegs", "Rückblick", "Daten"] and heads[i + 1].startswith("Konto")
    assert page.evaluate("[...document.querySelectorAll('#morepg [data-slpg]')].map(b => b.textContent.trim())") == ["Seite anpassen", "Ansichten"]
    main = page.evaluate("[...document.querySelectorAll('.uimod .moregrid:not(.sm) a')].map(a=>a.getAttribute('href'))")
    assert "#/trips" in main and "#/admin" not in main and "#/wanderfuehrer" in main          # 3.139.0: Wanderführer steht auch unter „Mehr“
    sett = page.evaluate("[...document.querySelectorAll('.uimod .moregrid.sm a')].map(a=>a.getAttribute('href'))")
    assert "#/admin" in sett and "#/check" not in sett and "#/check" not in main
    page.set_viewport_size({"width": 1280, "height": 900})


@pytest.mark.kern                     # Stichprobe im schnellen Kern (tests/README.md)
def test_viewer_ui(page):
    """Betrachter: kein Verwaltungs-Menü, keine Bearbeiten-Knöpfe; Karte lädt ohne Fehler."""
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    page.evaluate("ME.user = {name:'Oma', role:'viewer'}; applyView()")
    assert page.evaluate("document.documentElement.classList.contains('viewer')")
    assert not page.is_visible("nav a[data-k=admin]")
    page.goto(base + "#/admin"); page.wait_for_timeout(500)
    assert page.evaluate("location.hash") == "#/dash"
    page.goto(base + "#/map"); quiet(page, 1200)
    page.wait_for_selector("#mloc", state="attached", timeout=ms(15000))          # 3.71.1: warten statt nur 1,2 s ruhen (gelegentlich zu knapp)


def test_viewer_tour_page_readonly(page):
    """Betrachter: Tourseite ohne Umbenennen, Höhenkorrektur, Foto-Bearbeitung, PDF und Teilen; GPX bleibt."""
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    page.evaluate("ME.user = {name:'Oma', role:'viewer'}; applyView()")
    page.goto(base + "#/tour/" + page.evaluate("TOURS[0].id")); quiet(page, 2000)
    for sel in ("#ren", "#efix", "#etag", "#eshr", "#esheet", "#eup", "#padd", "#pgps", "#esnd"):
        assert not page.is_visible(sel), sel
    assert page.is_visible("#egpx")
    assert not page.evaluate("[...document.querySelectorAll('#main button, #main a.btn')].some(b=>!b.hidden && b.offsetParent && /Fotos (zuordnen|bearbeiten)|PDF|Tourblatt/.test(b.textContent))")
    err = page.evaluate("api('/api/tours/x/rename', {method:'POST'}).then(()=>'ok', e=>e.message)")
    assert "nur ansehen" in err


def test_record_backups_listed(page):
    """Unter Aufzeichnen erscheinen die gesicherten Aufzeichnungen mit Speichern-Knopf."""
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); quiet(page, 800)
    page.evaluate("window.MTApp = {hasPermission: () => true, status: () => '{\"state\":\"idle\"}', version: () => '2.3.1', serverUrl: () => '', backups: () => JSON.stringify([{file:'rec_1.gpx', size: 51200, ts: Date.now()}]), backupGpx: f => ''}")
    page.evaluate("() => localStorage.setItem('mt_rec_bk_done', JSON.stringify(['rec_1.gpx']))")      # 3.49.0: schon gesendete Sicherungen stehen unter den Einstellungen
    page.goto(base + "#/record"); page.wait_for_selector("#rset", timeout=ms(15000))
    open_details(page, "#rset")
    assert "Gesicherte Aufzeichnungen" in page.inner_text("#rset")
    assert page.query_selector("[data-bk='rec_1.gpx']")
    page.evaluate("() => localStorage.removeItem('mt_rec_bk_done')")


def test_record_live_values_and_photos(page):
    """Während der Aufzeichnung: Kennzahlen, Foto-Knopf, Foto-Modus; Foto-Upload vor dem Speichern der Tour."""
    base = page.url.split("#")[0]
    page.add_init_script("""
      window._calls = [];
      window._st = {state:'idle', sport:'hike', name:'', count:0, dist_m:0, up_m:0, down_m:0, active_s:0, gps:true};
      window._pi = {taken:0, pending:0, busy:false, error:''};
      window._mode = 'now';
      window._g = '<?xml version="1.0"?><gpx version="1.1"><trk><type>hike</type><trkseg>' + Array.from({length:30},(_, i)=>`<trkpt lat="${47+i*0.0006}" lon="11"><ele>${900+i*4}</ele><time>2026-08-02T07:${String(i).padStart(2,'0')}:00Z</time></trkpt>`).join('') + '</trkseg></trk></gpx>';
      window.MTApp = {version:()=>'2.4.0', serverUrl:()=>location.origin, hasPermission:()=>true, requestPermission(){}, openBatterySettings(){}, changeServer(){},
        status:()=>JSON.stringify(window._st), points:()=>'[[47,11],[47.001,11.001]]',
        startRecording(s,n){window._st={...window._st,state:'recording',dist_m:5200,up_m:410,down_m:120,active_s:3600,alt_m:1530,max_alt_m:1602,speed_ms:1.4,fix_acc_m:4}},
        pauseRecording(){}, resumeRecording(){}, stopRecording(){window._st.state='finished'}, takeFinished:()=>window._g,
        markUploaded(){window._st.state='idle'}, discardRecording(){window._st.state='idle'},
        takePhoto(){window._calls.push('photo'); window._pi={...window._pi,taken:window._pi.taken+1,pending:window._pi.pending+1}; return true},
        photoMode:()=>window._mode, setPhotoMode(m){window._mode=m; window._calls.push('mode:'+m)}, photoInfo:()=>JSON.stringify(window._pi),
        uploadPhotos(){window._calls.push('upload'); window._pi={...window._pi,pending:0}},
        diagnose:()=>'{}', logText:()=>'', clearLog(){}, appLog(){}, shareText(){}};
    """)
    page.goto(base + "#/record"); page.reload(); page.wait_for_selector("#rset", timeout=ms(15000))
    open_details(page, "#rset")                                          # 3.49.0: Fotomodus und Name liegen unter „Einstellungen der Aufzeichnung“
    page.select_option("#rphm", "end")
    assert "mode:end" in page.evaluate("window._calls")
    page.fill("#rname", "Fototour"); page.click("#rstart"); page.wait_for_selector("#rstop", timeout=ms(15000))
    open_details(page, "#rmore")                                         # Abstieg, höchster Punkt, Ø: unter „Weitere Werte“
    for k, v in (("#rd", "5,20"), ("#ru", "410"), ("#rdn", "120"), ("#ralt", "1.530"), ("#rmax", "1.602"), ("#rspd", "5,0"), ("#ravg", "5,2")):
        page.wait_for_function("([k, v]) => { const e = document.querySelector(k); return !!e && e.innerText.includes(v); }", arg=[k, v], timeout=ms(15000))
        assert v in page.inner_text(k), (k, page.inner_text(k))
    page.click("#rphoto"); page.click("#rphoto")
    page.wait_for_function("() => { const e = document.querySelector('#rphinfo'); return !!e && e.innerText.includes('2 Foto') && e.innerText.includes('warten'); }", timeout=ms(15000))      # Zustand statt fester Zeit
    assert "2 Foto" in page.inner_text("#rphinfo") and "warten" in page.inner_text("#rphinfo")
    page.click("#rstop"); page.wait_for_selector(".uidlg .uibox", timeout=ms(15000))          # 3.49.0: Rückfrage statt gedrückt halten
    page.locator(".uidlg .uifoot button", has_text="Beenden").click()
    page.wait_for_selector('#rup[data-p="saved"]', timeout=ms(15000))                          # Fotos und Tour werden von selbst hochgeladen
    assert "upload" in page.evaluate("window._calls")
    page.click("#rview"); page.wait_for_function("() => location.hash.startsWith('#/tour/')", timeout=ms(15000))


def test_admin_tabs_uniform(page):
    """Verwaltung: sieben Reiter (3.60.0/3.60.1: „Sportarten“, 3.90.1: „Daten & Pflege“, 3.99.0: „Hochladen & Planen“ und „Automatik & Meldungen“ aufgegangen), jeder Bereich liegt in genau einem Reiter und ist eine gleich gestaltete Karte."""
    base = page.url.split("#")[0]
    page.goto(base + "#/admin?tab=uebersicht"); page.reload(); admin_bereit(page); quiet(page, 1800)
    tabs = page.evaluate("[...document.querySelectorAll('#atabs button')].map(b=>b.textContent)")
    assert tabs == ADMIN_REITER, tabs
    where = page.evaluate("Object.fromEntries([...document.querySelectorAll('.atab')].map(s=>[s.dataset.t,[...s.querySelectorAll(':scope > .gbody > *')].map(c=>(c.querySelector('h2')||{}).textContent||'').map(t=>t.trim().split(' ')[0])]))")
    assert "Zustand" in where["allgemein"] and "Updates" in where["allgemein"] and "Komoot" in where["quellen"]
    assert "Portale" in where["quellen"] and "Tourplanung" in where["quellen"] and "Standort" in where["handy"]
    assert "Automatik" in where["allgemein"] and "Benachrichtigung" in where["allgemein"] and "Fernseher" in where["fotos"] and "Fernseher" not in where["handy"]
    assert "Zugriffsschutz" in where["sicher"] and "Sicherung" in where["sicher"]
    assert where["sportarten"] == ["Sportarten-Katalog", "Favoriten-Sportarten", "Statistik-Gruppen"] and "Heimatort" in where["allgemein"]
    # gleiche Gestaltung: gleiche Schriftgröße der Kartentitel und gleicher Kartenrand
    sizes = page.evaluate("[...document.querySelectorAll('.atab .gbody > * > h2, .atab .gbody > * > .panel > h2')].map(h=>getComputedStyle(h).fontSize)")
    assert len(set(sizes)) == 1, sizes
    assert page.evaluate("[...document.querySelectorAll('.atab .gbody > *')].every(c=>getComputedStyle(c).borderTopWidth==='1px')")



def test_record_live_view(page, app_url):
    """Live-Ansicht mit Route: nächste Abbiegung, Rest, Ankunft und Höhenprofil mit Standort."""
    ctx = page.context.browser.new_context(locale="de-DE", viewport={"width": 420, "height": 900})
    pg = ctx.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app_url) else r.continue_())
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("""
      localStorage.setItem('mt_route_prof', JSON.stringify({name:'Testroute', d:[0,1000,2000,3000,4000], e:[800,850,900,860,950], up:190}));
      window._st = {state:'recording', sport:'hike', name:'', count:5, dist_m:1500, up_m:30, down_m:5, active_s:1200, gps:true};
      window._ri = {on:true, has:true, name:'Testroute', km:4, turns:2, prog_m:1000, total_m:4000, next_m:230, next_angle:-90, off:false};
      window.MTApp = {version:()=>'3.0.0', serverUrl:()=>location.origin, hasPermission:()=>true, requestPermission(){}, openBatterySettings(){}, changeServer(){},
        status:()=>JSON.stringify(window._st), points:()=>'[[47,11],[47.001,11.001]]', routeInfo:()=>JSON.stringify(window._ri), routePoints:()=>'[]',
        setRoute(){}, clearRoute(){}, setGuide(){}, guideTest(){}, backups:()=>'[]', photoInfo:()=>'{}'};
    """)
    pg.goto(app_url + "/#/record"); quiet(pg, 1500)
    t = pg.inner_text("#rlive")
    assert "230 m" in t and "Nächste Abbiegung" in t and "Ziel in 3,0 km" in t and "Ankunft ca." in t, t
    assert pg.locator("#rlive svg polyline").count() == 1 and "noch ↑" in t and "höchster Punkt 950 m" in t, t
    pg.evaluate("window._ri.off = true"); pg.wait_for_timeout(2500)
    assert "Abseits der Route" in pg.inner_text("#rlive")
    pg.evaluate("window._ri = {has:false}"); pg.wait_for_timeout(2500)
    assert not pg.locator("#rlive").is_visible()
    assert not errs, errs
    ctx.close()


def test_waypoints_and_story(page, app_url):
    """Tour mit Wegpunkten: Liste und Erzählungs-Link auf der Tourseite, Zeitleiste auf der Erzählungsseite."""
    import json as _j
    pts = "".join(f'<trkpt lat="{47.5+i*0.0006}" lon="11.5"><ele>{1000+i*4}</ele><time>2026-09-03T08:{i//60:02d}:{i%60:02d}Z</time></trkpt>' for i in range(50))
    wpt = '<wpt lat="47.510" lon="11.5"><time>2026-09-03T08:00:20Z</time><name>Rast am Bach</name></wpt>'
    gpx = f'<?xml version="1.0"?><gpx version="1.1">{wpt}<trk><name>w</name><type>hike</type><trkseg>{pts}</trkseg></trk></gpx>'
    req = urllib.request.Request(app_url + "/api/record/upload", data=_j.dumps({"gpx": gpx, "name": "Wegpunkt-Tour"}).encode(), headers={"Content-Type": "application/json"})
    tid = _j.load(urllib.request.urlopen(req))["id"]
    n0 = len(page.errors)
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); quiet(page, 1000)
    page.goto(base + f"#/tour/{tid}")
    page.wait_for_selector("#wpcard", timeout=ms(20000))
    assert page.locator("#storybtn").count() == 1
    assert "Rast am Bach" in page.inner_text("#wpcard")
    page.wait_for_selector(".tk[data-g=view]")                 # Desktop: drei thematische Menüs statt vieler Einzelknöpfe
    assert page.locator(".tk").count() == 3 and not page.is_visible("#storybtn")
    page.click(".tk[data-g=view]"); page.wait_for_selector(".tactl [data-e=storybtn]")
    page.click(".tactl [data-e=storybtn]")
    page.wait_for_selector("#stl .stev", timeout=ms(20000))
    page.goto(base + f"#/story/{tid}")
    page.wait_for_selector("#stl .stev", timeout=ms(20000))
    page.wait_for_function("() => document.querySelectorAll('#sm .leaflet-marker-icon').length >= 3", timeout=ms(15000))
    t = page.inner_text("#stl")
    assert "Rast am Bach" in t and "Start" in t and "Ziel" in t, t
    assert page.locator("#sm .leaflet-marker-icon").count() >= 3
    assert len(page.errors) == n0, page.errors[n0:]


def test_story_photo_markers(page, app_url):
    """Erzählung: Fotos ohne GPS erscheinen an der aus der Aufnahmezeit berechneten Stelle der Strecke als 📷 auf der Karte."""
    import json as _j
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    t = page.evaluate("(()=>{const t=TOURS.find(t => t.source === 'local' && t.h > 0.5);return {id:t.id,ts:t.start_ts}})()")
    fake = [{"id": 900 + j, "taken_ts": t["ts"] + 300 * j, "lat": None, "lng": None, "manual": 0} for j in range(6)]
    page.route("**/api/photos?tour_id=*", lambda r: r.fulfill(status=200, content_type="application/json", body=_j.dumps(fake)))
    page.goto(base + f"#/story/{t['id']}")
    page.wait_for_selector("#stl .stev", timeout=ms(20000))
    page.wait_for_function("() => [...document.querySelectorAll('#sm .leaflet-marker-icon')].filter(e => e.querySelector('svg.ic')).length >= 6", timeout=ms(15000))       # 3.72.0: 📷 ist ein Liniensymbol
    page.unroute("**/api/photos?tour_id=*")


def test_record_weather_and_live_link(page, app_url):
    """Aufzeichnen: Wetterwarnung im Aufnahme-Panel, Live-Standort-Link wird erstellt und geteilt."""
    import json as _j
    urllib.request.urlopen(urllib.request.Request(app_url + "/api/settings", data=_j.dumps({"live_mode": "on"}).encode(), headers={"Content-Type": "application/json"}))
    ctx = page.context.browser.new_context(locale="de-DE", viewport={"width": 420, "height": 900})
    pg = ctx.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(app_url) else r.continue_())
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("""
      window._st = {state:'idle', sport:'hike', name:'', count:0, dist_m:0, up_m:0, down_m:0, active_s:0, gps:true};
      window._wx = '{}'; window._wxon = true; window._shared = null;
      window.MTApp = {version:()=>'3.0.0', serverUrl:()=>location.origin, hasPermission:()=>true, requestPermission(){}, openBatterySettings(){}, changeServer(){},
        status:()=>JSON.stringify(window._st), points:()=>'[]', routeInfo:()=>'{"has":false}', routePoints:()=>'[]', setRoute(){}, clearRoute(){}, setGuide(){}, guideTest(){},
        backups:()=>'[]', photoInfo:()=>'{}', weatherOn:()=>window._wxon, setWeather(b){window._wxon=b}, weatherInfo:()=>window._wx, shareText(t){window._shared=t},
        startRecording(){window._st.state='recording'}};
    """)
    pg.goto(app_url + "/#/record"); pg.wait_for_selector("#rset", timeout=ms(15000))
    open_details(pg, "#rset")                                            # 3.49.0: Wetterwarnung und Live-Link liegen unter „Einstellungen der Aufzeichnung“
    assert pg.locator("#rwxon").is_checked()
    pg.uncheck("#rwxon"); assert pg.evaluate("window._wxon") is False
    pg.click("#rlink"); quiet(pg, 1200)
    assert "erstellt" in pg.inner_text("#rlmsg"), pg.inner_text("#rlmsg")
    assert "/pub/live/" in pg.evaluate("window._shared")
    pg.evaluate("window._wx = JSON.stringify({level:'danger', events:[{kind:'thunder', in_h:2, val:null},{kind:'wind', in_h:1, val:70}]})")
    pg.click("#rstart"); quiet(pg, 2600)
    t = pg.inner_text("#rwx")
    assert "Gewittergefahr in etwa 2 Stunden" in t and "Sturmböen bis 70 km/h in der nächsten Stunde" in t, t
    assert not errs, errs
    ctx.close()


def test_nav_statistik_und_entwicklermodus(page, app_url):
    """Menü: sechs Hauptpunkte (ab 3.135.0 sind die Gebiete eine Ansicht der Karte); Rekorde/Auswertung unter „Statistik“; die Prüfungen im Reiter „Daten & Pflege“ der Verwaltung
    (ab 3.96.0, kein zehnter Link „Prüfen & Aufräumen“ mehr); Entwickleransichten hinter einem Schalter."""
    page.evaluate("() => localStorage.setItem('mt_debug', '0')"); page.reload(); quiet(page, 1500)
    keys = page.evaluate("() => [...document.querySelectorAll('#nav a')].map(a => a.dataset.k).filter(k => k !== 'record')")      # (die gemeinsame Seite trägt aus früheren Tests die App-Attrappe: „Aufzeichnen“ steht dann vorn)
    assert keys[:6] == ["dash", "map", "tours", "trips", "photos", "stats"] and "areas" not in keys and "check" not in keys and "admin" not in keys
    page.evaluate("() => location.hash = '#/records'"); quiet(page, 1200)
    assert page.locator(".segtabs a.on").inner_text() == "Leistung" and page.locator(".segtabs a").all_inner_texts() == ["Zahlen", "Leistung", "Orte"]
    assert page.locator('#nav a[data-k="stats"]').get_attribute("class") == "on"
    page.locator(".segtabs a", has_text="Orte").click(); quiet(page, 1200)
    assert page.locator(".segtabs a.on").inner_text() == "Orte"
    page.locator("#hadm").click(); admin_bereit(page); quiet(page, 1800)
    assert page.locator("#atabs .atlink").count() == 0 and page.locator("#atabs > *").count() == 7          # 3.99.0: sieben Reiter (3.96.0: kein grauer zehnter)
    assert page.locator("#atabs > *").last.get_attribute("data-t") == "sicher" and page.locator('#atabs [data-t="pflege"]').inner_text() == "Daten & Pflege"
    assert not page.locator("#stest").is_visible()                     # Selbsttest: nur im Entwicklermodus
    page.locator('#atabs [data-t="allgemein"]').click()
    with page.expect_event("domcontentloaded", timeout=ms(15000)):          # lädt neu (statt 2,5 s feste Pause: auf das Neuladen warten)
        page.locator("#dbgsw").check()
    page.evaluate("() => location.hash = '#/admin'"); admin_bereit(page); quiet(page, 1800)
    page.locator('#atabs [data-t="allgemein"]').click()
    page.wait_for_selector("#stest", state="visible", timeout=ms(15000))
    assert page.locator("#stest").is_visible()
    page.locator('#atabs [data-t="pflege"]').click(); admin_sichtbar(page, ["pflege"]); quiet(page, 1200)
    assert page.locator(".backl").count() == 0 and page.locator('.atab[data-t="pflege"]').is_visible()
    assert page.locator('.atab[data-t="pflege"] .gbody > .panel > h2').all_inner_texts() == ["Datenpflege", "Werkzeuge", "Letzte Läufe"]
    page.evaluate("() => location.hash = '#/check'"); page.wait_for_function("() => location.hash === '#/admin?tab=pflege'", timeout=ms(15000)); quiet(page, 1500)         # alte Adresse: derselbe Reiter
    assert page.evaluate("location.hash") == "#/admin?tab=pflege" and page.locator('#atabs button.on').get_attribute("data-t") == "pflege"
    page.evaluate("() => localStorage.setItem('mt_debug', '0')")
    assert not page.errors, page.errors


def test_startseite_und_statistik_uebersicht(page, app_url):
    """Neue Startseite (zuletzt unterwegs, Jahr, letzte Touren); die bisherige Übersicht liegt unter Statistik."""
    page.evaluate("() => location.hash = '#/dash'"); quiet(page, 1800)
    assert page.locator("main.home .hlast h1").count() == 1 and page.locator(".hcards .hcard").count() >= 2
    assert page.locator('#nav a[data-k="dash"]').get_attribute("class") == "on"
    first = page.locator(".hlast h1").inner_text()
    page.locator("#hnext").click(); quiet(page, 900)
    assert page.locator(".hlast h1").inner_text() != first                      # Blättern zur vorherigen Tour
    page.evaluate("() => location.hash = '#/stats'"); quiet(page, 1800)
    assert page.locator(".segtabs a.on").inner_text() == "Zahlen" and page.locator(".figs .fig").count() >= 4
    assert page.locator('#nav a[data-k="stats"]').get_attribute("class") == "on"
    page.select_option("#stz", index=1); quiet(page, 1500)   # Jahr wählen bleibt in der Statistik (3.98.0: Auswahlfeld statt Jahres-Reiter; Eintrag 0 = Gesamte Zeit)
    assert "y=" in page.url and page.locator(".segtabs a.on").inner_text() == "Zahlen"
    assert page.locator('#nav a[data-k="stats"]').get_attribute("class") == "on"
    assert not page.errors, page.errors


def test_bedienelemente_lesbar(page, app_url):
    """Kein Knopf, Chip oder Auswahlfeld darf Schrift in (fast) derselben Farbe wie seine eigene Fläche haben (z. B. weiß auf weiß)."""
    js = """() => { const P = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const a = m[1].split(/[, /]+/).map(Number); return {r: a[0], g: a[1], b: a[2], a: a.length > 3 ? a[3] : 1}; };
      const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
      const bad = [];
      document.querySelectorAll('#main button, #main a.btn, #main select, #main .chip, #main input[type=text], #main input[type=search]').forEach(e => {
        const r = e.getBoundingClientRect(), cs = getComputedStyle(e); if (r.width < 8 || cs.visibility === 'hidden' || cs.display === 'none') return;
        const fg = P(cs.color), bg = P(cs.backgroundColor); if (!fg || !bg || bg.a < .9 || fg.a < .5) return;
        const a = lum(fg), b = lum(bg), cr = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
        if (cr < 2) bad.push(e.tagName + '.' + e.className + '#' + e.id + ' ' + cr.toFixed(1)); });
      return bad; }"""
    tid = page.evaluate("() => TOURS.find(t => t.source === 'local').id")
    for v in ("map", f"flight/{tid}", "dash", "photos", f"tour/{tid}", "stats"):
        page.evaluate(f"() => location.hash = '#/{v}'"); quiet(page, 1500)
        bad = [b for b in page.evaluate(js) if "BUTTON.st" not in b]            # leere Bewertungssterne sind absichtlich blass
        assert not bad, (v, bad)


def test_messwerte_and_meine_geraete(page):
    """Tourseite: Messwerte-Chips nur für vorhandene Kanäle (hier nur aus GPS abgeleitet), Hover-Wert, Quelle; Verwaltung: „Meine Geräte“ anlegen, Tour zeigt den Namen, Löschen."""
    base = page.url.split("#")[0]
    page.goto(base + "#/dash"); page.reload(); tours_bereit(page)
    tid = page.evaluate("async () => { for (const t of TOURS.filter(t => t.source === 'local')) { const m = await api('/api/tours/' + t.id + '/metrics').catch(() => null); if (m && m.channels && m.channels.speed && m.src) return [t.id, m.src]; } return null; }")
    assert tid, "keine lokale Tour mit Messwerten gefunden"
    tid, kind = tid
    page.goto(base + "#/tour/" + tid + "/auswertung"); page.wait_for_selector("#metcard .chip", timeout=ms(15000))
    chips = page.locator("#metchips [data-k]").all_inner_texts()
    assert any("Tempo" in c for c in chips) and any("Pace" in c for c in chips), (tid, chips)
    assert not any("Leistung" in c or "Atem" in c or "Temperatur" in c for c in chips)          # nichts anzeigen, was nicht vorhanden ist
    assert page.locator("#metcard svg.metsvg").count() >= 1 and "Quelle:" in page.inner_text("#metcard") and "berechnet" in page.inner_text("#metcard")
    page.locator("#metcard svg.metsvg").first.scroll_into_view_if_needed()
    box = page.locator("#metcard svg.metsvg").first.bounding_box()
    page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
    page.wait_for_function("() => { const t = document.querySelector('#mettip'); return t && !t.hidden && /km\\/h/.test(t.textContent); }", timeout=ms(15000))
    n = page.locator("#metcard svg.metsvg").count()
    page.locator("#metchips [data-k='pace']").click()                                             # Auswahl umschalten und merken
    page.wait_for_function("n => document.querySelectorAll('#metcard svg.metsvg').length !== n", arg=n, timeout=ms(15000))
    assert page.evaluate("() => localStorage.getItem('mt_met_sel')") is not None
    # Meine Geräte: leerer Zustand -> Dialog -> Kartenliste -> Tourseite zeigt den Namen -> Menü -> Löschen verweigert (Touren hängen daran)
    page.goto(base + "#/admin?tab=quellen"); page.wait_for_selector("#devsec .dvempty", timeout=ms(15000))
    assert page.locator("#dvzepp").count() == 1 and page.locator("#dvnew2").count() == 1          # einladender leerer Zustand mit beiden Wegen
    page.click("#dvnew2"); page.wait_for_selector("#dvn")
    assert "Modell (optional)" in page.inner_text(".dvbox") and "An der Auswertung ändert es nichts" in page.inner_text(".dvbox")   # Hilfetext zum Modell
    page.fill("#dvn", "Test-Uhr alt"); page.select_option("#dvk", kind); page.fill("#dvm", "Modell X"); page.fill("#dvs", "2020-01-01")
    page.click("#dvsave")
    page.wait_for_selector("#devsec .dvcard", timeout=ms(15000))
    card = page.inner_text("#devsec .dvcard")
    assert "Test-Uhr alt" in card and "Modell X" in card and "seit 01/2020" in card and "aktuell" in card and "Aktiv" in card, card
    assert page.locator("#devsec .dvcard .dvav svg").count() == 1                                 # Symbol statt Foto
    page.goto(base + "#/tour/" + tid + "/auswertung"); page.wait_for_selector("#devrow", timeout=ms(15000))
    page.wait_for_function("() => /Test-Uhr alt/.test(document.querySelector('#devrow').textContent)", timeout=ms(15000))
    assert "Aufgezeichnet mit" in page.inner_text("#devrow")
    page.goto(base + "#/admin?tab=quellen"); page.wait_for_selector("#devsec .dvcard", timeout=ms(15000))
    page.locator("#devsec .dvcard").first.click(); page.wait_for_selector("#dvn")                 # Karte öffnet den Dialog
    page.fill("#dvn", "Test-Uhr neu"); page.click("#dvsave")
    page.wait_for_function("() => /Test-Uhr neu/.test(document.querySelector('#devsec').textContent)", timeout=ms(15000))
    page.locator("#devsec .dvmore").first.scroll_into_view_if_needed(); page.wait_for_timeout(200)    # 3.71.1: erst in den Blick, dann klicken – das Menü schließt beim Scrollen (ein spätes Scroll-Ereignis nach dem Klick schloss es sofort)
    page.locator("#devsec .dvmore").first.click(); page.wait_for_selector(".dvmenu")
    assert {"Bearbeiten", "Touren zuordnen …", "Deaktivieren", "Löschen …"} <= set(page.locator(".dvmenu button").all_inner_texts()) | {"Löschen …"}
    page.locator(".dvmenu button", has_text="Löschen").click()
    page.wait_for_selector(".uidlg .uibox")
    assert "entfernen?" in page.inner_text(".uidlg .uibox") and page.locator(".uidlg [role=alertdialog]").count() == 1
    page.locator(".uidlg .uifoot button", has_text="Entfernen").click()
    page.wait_for_timeout(800)
    if page.locator(".uidlg .uibox").count():                                                      # Hinweis „Touren hängen daran“: schließen
        page.locator(".uidlg .uifoot button").last.click()
    assert page.locator("#devsec .dvcard").count() == 1                                           # Touren hängen daran: nicht gelöscht
    page.locator("#devsec .dvmore").first.click()                                                  # Deaktivieren über das Menü
    page.locator(".dvmenu button", has_text="Deaktivieren").click()
    page.wait_for_function("() => /Deaktiviert/.test(document.querySelector('#devsec .dvcard').textContent)", timeout=ms(15000))
    assert page.locator("#devsec .dvcard.off").count() == 1
    assert not page.errors, page.errors


def test_meine_geraete_foto_zepp_dialog_und_handy(page, tmp_path):
    """Foto im Dialog wählen (Vorschau, Speichern, Anzeige in Karte), „Geräte aus Zepp ermitteln“ mit nachgebauter Antwort, Handybreite ohne Überlauf."""
    import json
    from PIL import Image
    base = page.url.split("#")[0]
    png = tmp_path / "uhr.png"
    Image.new("RGB", (800, 600), (30, 120, 90)).save(png)
    probe = {"sources": [
        {"zsrc": "run.46.huami.com", "n": 12, "first": "2021-05-02", "last": "2024-02-20", "sports": [{"sport": "hike", "label": "Wandern", "n": 12}], "device": None, "overlaps": []},
        {"zsrc": "watch.52.huami.com", "n": 30, "first": "2024-03-01", "last": "2026-11-10", "sports": [{"sport": "hike", "label": "Wandern", "n": 30}], "device": None, "overlaps": []}],
        "total": 42, "without_source": 0, "sample_keys": ["dis", "source", "trackid"]}
    page.goto(base + "#/dash"); page.goto(base + "#/admin?tab=quellen"); page.wait_for_selector("#devsec .dvcard, #devsec .dvempty", timeout=ms(15000))
    quiet(page, 3000, 600)                                                                         # erst die Geräteliste vom Server abwarten: davor zeigt die Seite kurz den leeren Zustand, obwohl Karten kommen
    if not page.locator("#devsec .dvcard").count() and page.locator("#dvnew2").count():                                                # allein ausgeführt (-k, Neustart eines Tests): die Karte, die test_messwerte_and_meine_geraete davor anlegt, selbst anlegen
        page.click("#dvnew2"); page.wait_for_selector("#dvn"); page.fill("#dvn", "Test-Uhr foto"); page.select_option("#dvk", "garmin"); page.click("#dvsave")
        page.wait_for_selector("#devsec .dvcard", timeout=ms(15000)); page.wait_for_selector("#dvn", state="detached", timeout=ms(15000))
    quiet(page, 1500)                                                                              # Kartenliste fertig gezeichnet, dann erst die Karte anklicken (ein Neuaufbau nähme den Klick mit)
    page.locator("#devsec .dvcard .dvn").first.click()
    page.wait_for_selector("#dvfile", state="attached")
    page.set_input_files("#dvfile", str(png))
    page.wait_for_selector("#dvpv img", timeout=ms(15000))                                              # Vorschau
    page.click("#dvsave")
    page.wait_for_selector("#devsec .dvcard .dvav img", timeout=ms(15000))
    assert page.evaluate("async () => (await fetch(document.querySelector('#devsec .dvav img').src)).headers.get('content-type')") == "image/jpeg"
    page.locator("#devsec .dvcard .dvn").first.click(); page.wait_for_selector("#dvpclr:not([hidden])")
    page.click("#dvpclr"); page.click("#dvsave")                                                   # Foto wieder entfernen
    page.wait_for_function("() => !document.querySelector('#devsec .dvcard .dvav img')", timeout=ms(15000))
    # Zepp ermitteln (gemockt): zwei Kennungen, Name/Seit/Bis vorgeschlagen, Anlegen erst nach Bestätigung
    page.route("**/api/devices/zepp-probe", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(probe)))
    page.click("#dvzepp"); page.wait_for_selector(".dvpr .znm", timeout=ms(15000))
    assert page.locator(".dvpr").count() == 2 and "run.46.huami.com" in page.inner_text(".dvprobe")
    assert page.locator(".dvpr .znm").first.input_value() == "Zepp-Uhr 1" and page.locator(".dvpr .zs").first.input_value() == "2021-05-02"
    assert page.locator(".dvpr .zu").first.input_value() == "2024-02-20" and page.locator(".dvpr .zu").nth(1).input_value() == ""   # neueste Uhr: „aktuell“
    n0 = page.locator("#devsec .dvcard").count()
    page.locator(".dvpr .zon").nth(1).uncheck()
    page.click("#zok"); page.wait_for_function("n => document.querySelectorAll('#devsec .dvcard').length === n + 1", arg=n0, timeout=ms(15000))
    assert "Zepp meldet: run.46.huami.com" in page.inner_text("#devsec")                         # kein Modell geraten, Kennung als Hinweis
    page.unroute("**/api/devices/zepp-probe")
    page.route("**/api/devices/zepp-probe", lambda r: r.fulfill(status=422, content_type="application/json", body=json.dumps({"detail": "Zepp ist nicht erreichbar: Token abgelaufen"})))
    page.click("#dvzepp"); page.wait_for_selector(".dvbox .bad", timeout=ms(15000))
    assert "Token abgelaufen" in page.inner_text(".dvbox")
    page.click("#zclose")
    page.unroute("**/api/devices/zepp-probe")
    # Handybreite: nichts läuft über den Rand
    page.set_viewport_size({"width": 390, "height": 800}); page.reload(); page.wait_for_selector("#devsec .dvcard", timeout=ms(15000))
    settled(page)                                                                                  # Schriften/Layout fertig, dann messen
    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
    page.locator("#devsec .dvcard .dvn").first.click(); page.wait_for_selector("#dvn")
    assert page.evaluate("() => { const b = document.querySelector('.dvbox').getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth + 1; }")
    page.click("#dvcancel")
    page.set_viewport_size({"width": 1280, "height": 900})
    assert not page.errors, page.errors
