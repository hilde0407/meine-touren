"""3.99.0 – Oberfläche aufgeräumt, Paket D (Browser, Chromium; 390 und 1280 px, hell/dunkel):
(2) Wanderführer gehören zu den Touren: Knopf in der Tourenliste, Seite mit „‹ Alle Touren“, Hauptmenü „Touren“, kein Statistik-Reiter, kein Eintrag unter „Mehr“.
(3) Statistik in drei Reitern (Zahlen, Leistung, Orte): jeder frühere Abschnitt in genau einem Reiter, alte Adressen leiten weiter, am Handy alle drei ohne Wischen.
(4) Verwaltung in sieben Reitern: jede Karte in genau einem Reiter, alte Adressen (?tab=weitergabe, ?tab=auto) springen zum Abschnitt, am Handy alle sieben ohne Wischen.
Wettlauf-Regel: nach jeder Aktion auf den Zustand warten, nie nur schlafen."""
import json
import re
from pathlib import Path

import pytest

from tests.helpers_ui import T, quiet, settled
from tests.test_oberflaeche_397_ui import app, pw  # noqa: F401  (Fixtures: Server mit Testtouren, Playwright)

ROOT = Path(__file__).resolve().parent.parent
BREITEN = [390, 1280]
SCHEMEN = ["light", "dark"]

SIEBEN = ["Allgemein", "Sportarten", "Touren holen", "Fotos", "Handy & App", "Daten & Pflege", "Sicherung & Zugang"]
# jede Karte der Verwaltung -> Reiter (Kennung: #id oder deutscher Titel); die Karten, die es nur mit Konto, App oder Entwicklermodus gibt, sind nicht dabei
KARTEN = {
    "allgemein": ["#hlt", "#upd", "Automatik", "Benachrichtigung (optional)", "#homep", "Protokoll"],
    "sportarten": ["#katp", "#favp", "#sgp"],
    "quellen": ["#devsec", "Komoot (optional)", "Zepp-Import (optional)", "Garmin, Suunto & andere Uhren (Import)", "Wanderführer (z. B. Rother)", "Portale (Upload)", "#brpanel"],      # Tourplanung = #brpanel
    "fotos": ["Fotos", "Foto-Eingang", "#castbox"],
    "handy": ["#livebox", "#handy"],
    "pflege": ["#dpfp"],
    "sicher": ["Sicherung", "#offprep"],
}


def seite(pw, url, breite, schema="light", weg="tours", lang="de"):
    handy = breite < 700
    b = pw.chromium.launch()
    ctx = b.new_context(locale="de-DE", viewport={"width": breite, "height": 844 if handy else 850}, color_scheme=schema, reduced_motion="reduce", has_touch=handy, is_mobile=handy)
    ctx.add_init_script("try { localStorage.setItem('lang', %r); localStorage.removeItem('admtab'); } catch (e) {}" % lang)
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(f"{url}/#/{weg}")
    bereit(pg, weg)
    return b, pg


def bereit(pg, weg):
    k = weg.split("/")[0].split("?")[0]
    pg.wait_for_function("(k) => document.documentElement.dataset.view === k && typeof SL === 'object' && TOURS.length > 0", arg=k, timeout=T)
    quiet(pg)


def gehe(pg, weg):
    pg.evaluate("(h) => { location.hash = h; }", "#/" + weg)
    bereit(pg, weg.split("?")[0].split("/")[0])


def ueberlauf(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")


# ------------------------------------------------------------------  (2) Wanderführer bei den Touren  ------------------------------------------------------------------

@pytest.mark.parametrize("schema", SCHEMEN)
@pytest.mark.parametrize("breite", BREITEN)
def test_wanderfuehrer_knopf_in_der_tourenliste(pw, app, breite, schema):
    b, pg = seite(pw, app, breite, schema, "tours")
    try:
        knopf = pg.locator("#main #wflink")
        knopf.wait_for(timeout=T)
        assert knopf.inner_text().strip() == "Wanderführer" and knopf.is_visible()
        kl = knopf.get_attribute("class").split()
        assert "btn" in kl and "alt" in kl, kl                                        # neutral (umrandet), nicht gelb
        plan = pg.locator("#plink")
        if plan.count():                                                              # neben „Tour planen“, in derselben Zeile
            a, c = plan.bounding_box(), knopf.bounding_box()
            assert abs(a["y"] - c["y"]) < 6 and c["x"] > a["x"], (a, c)
        r = knopf.bounding_box()
        assert r["x"] >= 0 and r["x"] + r["width"] <= breite and ueberlauf(pg) <= 1, r
        knopf.click()
        pg.wait_for_function("() => location.hash === '#/wanderfuehrer'", timeout=T)
        pg.wait_for_selector("#gfx, #plb", timeout=T)
        quiet(pg)
        assert pg.locator("#main .segtabs").count() == 0                              # kein Statistik-Reiter
        zur = pg.locator("#main .wfback a")
        assert zur.inner_text() == "‹ Alle Touren" and zur.get_attribute("href") == "#/tours"
        on = pg.evaluate("() => [...document.querySelectorAll('#nav a.on')].map(a => a.dataset.k)")
        assert on == ["tours"], on                                                    # Hauptmenü „Touren“ markiert, nicht „Statistik“
        assert ueberlauf(pg) <= 1
        zur.click()
        pg.wait_for_function("() => location.hash === '#/tours'", timeout=T)
        assert not pg.errors, pg.errors
    finally:
        b.close()


def test_wanderfuehrer_nicht_mehr_unter_mehr_und_statistik(pw, app):
    b, pg = seite(pw, app, 390, "light", "dash")
    try:
        pg.locator("#tmore").click()
        pg.wait_for_selector(".uimod .moregrid a", timeout=T)
        links = pg.evaluate("() => [...document.querySelectorAll('.uimod .moregrid a')].map(a => a.getAttribute('href'))")
        assert "#/wanderfuehrer" not in links and "#/trips" in links, links
        pg.keyboard.press("Escape")
        for weg in ("stats", "records", "places"):
            gehe(pg, weg)
            pg.wait_for_selector("#main .segtabs", timeout=T)
            assert "Wanderführer" not in pg.locator("#main .segtabs").inner_text()
            assert pg.locator('#main a[href="#/wanderfuehrer"]').count() == 0, weg   # auch keine Verweiskarte unter „Orte“
        assert not pg.errors, pg.errors
    finally:
        b.close()


def test_verwaltung_verweist_auf_die_wanderfuehrer(pw, app):
    b, pg = seite(pw, app, 1280, "light", "admin?tab=quellen")
    try:
        pg.wait_for_selector('.atab[data-t="quellen"] #gup', timeout=T)
        assert pg.locator("#gup").inner_text() == "Zu den Wanderführern" and pg.locator("#gup").get_attribute("href") == "#/wanderfuehrer"
        assert "unter Touren → Wanderführer" in pg.locator('.atab[data-t="quellen"]').inner_text()
        pg.locator("#gup").click()
        pg.wait_for_function("() => location.hash === '#/wanderfuehrer'", timeout=T)
    finally:
        b.close()


# ------------------------------------------------------------------  (3) Statistik in drei Reitern  ------------------------------------------------------------------

REITER = """() => { const n = document.querySelector('#main .segtabs'), a = [...n.querySelectorAll('a')], r = n.getBoundingClientRect();
  return {texte: a.map(x => x.textContent.trim()), on: a.filter(x => x.classList.contains('on')).map(x => x.textContent.trim()), hrefs: a.map(x => x.getAttribute('href')),
          zeilen: new Set(a.map(x => Math.round(x.getBoundingClientRect().top))).size, innen: a.every(x => { const q = x.getBoundingClientRect(); return q.left >= -0.5 && q.right <= innerWidth + 0.5; }),
          sw: n.scrollWidth, cw: n.clientWidth, minh: Math.min(...a.map(x => x.getBoundingClientRect().height)), links: Math.round(r.left), rechts: Math.round(r.right)}; }"""
ERWARTET = {"records": ["Bestwerte", "Leistung über die Jahre", "Puls", "Zeit in den Pulszonen", "Die anstrengendsten Touren"], "places": ["Häufigste Startorte", "Gipfel & Pässe", "Wetter", "Ausrüstung"]}
UEBERSCHRIFTEN = "() => [...document.querySelectorAll('#main h2')].map(h => (h.dataset.de || h.textContent).trim())"


@pytest.mark.parametrize("schema", SCHEMEN)
@pytest.mark.parametrize("breite", BREITEN)
def test_statistik_drei_reiter(pw, app, breite, schema):
    b, pg = seite(pw, app, breite, schema, "stats")
    try:
        for weg, aktiv in (("stats", "Zahlen"), ("records", "Leistung"), ("places", "Orte")):
            gehe(pg, weg)
            pg.wait_for_selector("#main .segtabs", timeout=T)
            if weg == "places":
                pg.wait_for_selector("#gearsec h2, #gearsec .panel, #gearsec .sec", timeout=T)
            settled(pg)
            r = pg.evaluate(REITER)
            assert r["texte"] == ["Zahlen", "Leistung", "Orte"] and r["on"] == [aktiv], (weg, r)
            assert r["hrefs"] == ["#/stats", "#/records", "#/places"], r
            assert r["zeilen"] == 1 and r["innen"] and r["sw"] <= r["cw"] + 1 and ueberlauf(pg) <= 1, (weg, r)   # am Handy alle drei sichtbar, ohne Wischen
            assert r["minh"] >= (44 if breite < 700 else 30), r
            assert pg.locator('#nav a[data-k="stats"]').get_attribute("class") == "on"
        assert not pg.errors, pg.errors
    finally:
        b.close()


def test_statistik_jeder_alte_abschnitt_in_genau_einem_reiter(pw, app):
    b, pg = seite(pw, app, 1280, "light", "stats")
    try:
        # Puls braucht Pulsdaten: Tour mit Herzfrequenz vortäuschen (nur im Browser)
        tid = pg.evaluate("() => TOURS[0].id")
        pg.evaluate("() => TOURS.forEach(t => { t.has_hr = true; })")
        pg.route("**/api/hr/stats", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(
            {"hrmax": 185, "tours": [{"id": tid, "zones": [600, 1200, 900, 300, 60], "avg": 131, "max": 171}]})))
        wo = {}
        for weg in ("stats", "records", "places"):
            gehe(pg, weg)
            pg.wait_for_selector("#main .segtabs", timeout=T)
            if weg == "places":
                pg.wait_for_selector("#gearsec h2, #gearsec .panel, #gearsec .sec", timeout=T)
            if weg == "records":
                pg.wait_for_selector("#lstp h2", timeout=T)
            settled(pg)
            if weg in ERWARTET:                          # Abschnitte mit eigenen Abrufen (Puls, Wetter, Ausrüstung) erscheinen nach „settled“: auf die erwarteten Überschriften warten, nicht auf einen Zeitpunkt
                pg.wait_for_function("(erw) => { const w = (" + UEBERSCHRIFTEN + ")(); return erw.every(h => w.includes(h)); }", arg=ERWARTET[weg], timeout=T)
            wo[weg] = pg.evaluate(UEBERSCHRIFTEN)
        for h in ("Bestwerte", "Bestwerte gesamt", "Höchste Punkte", "Nach Wochentag", "Je Sportart", "Leistung über die Jahre", "Tempo", "Aufstieg pro Stunde", "Puls", "Zeit in den Pulszonen",
                  "Durchschnittspuls je Tour", "Die anstrengendsten Touren"):
            assert h in wo["records"] and h not in wo["stats"] + wo["places"], (h, wo)
        for h in ("Häufigste Startorte", "Gipfel & Pässe", "Wetter", "Bei welcher Temperatur bist du unterwegs?", "Extreme & Regen", "Ausrüstung"):
            assert h in wo["places"] and h not in wo["stats"] + wo["records"], (h, wo)
        # Reihenfolge in „Orte“: Wichtiges zuerst
        pos = [wo["places"].index(h) for h in ("Häufigste Startorte", "Gipfel & Pässe", "Wetter", "Ausrüstung")]
        assert pos == sorted(pos), wo["places"]
        if "Neuland" in wo["places"]:
            assert wo["places"].index("Gipfel & Pässe") < wo["places"].index("Neuland") < wo["places"].index("Wetter"), wo["places"]
        # Reihenfolge in „Leistung“
        pos = [wo["records"].index(h) for h in ("Bestwerte", "Leistung über die Jahre", "Puls")]
        assert pos == sorted(pos), wo["records"]
        assert "Orte & Ausrüstung" not in wo["places"] and "Wanderführer" not in wo["places"] + wo["records"] + wo["stats"]
        # Jahr im Puls wählen: bleibt auf der Seite „Leistung“ (kein Seitenwechsel), Adresse merkt es
        gehe(pg, "records")
        pg.wait_for_selector("#lstp [data-py]", timeout=T)
        jahr = pg.locator("#lstp [data-py]").nth(1).get_attribute("data-py")
        pg.locator("#lstp [data-py]").nth(1).click()
        pg.wait_for_function("(y) => location.hash.includes('py=' + y)", arg=jahr, timeout=T)
        pg.wait_for_function("(y) => { const e = document.querySelector('#lstp [data-py].on'); return !!e && e.getAttribute('data-py') === y; }", arg=jahr, timeout=T)   # die Auswahl wird nach dem Adresswechsel neu gezeichnet
        assert pg.locator("#lstp [data-py].on").get_attribute("data-py") == jahr and pg.locator(".segtabs a.on").inner_text() == "Leistung"
        assert not pg.errors, pg.errors
    finally:
        b.close()


def test_statistik_alte_adressen(pw, app):
    b, pg = seite(pw, app, 1280, "light", "dash")
    try:
        pg.route("**/api/hr/stats", lambda r: r.fulfill(status=200, content_type="application/json", body='{"hrmax": 185, "tours": []}'))
        for alt, neu in (("pulse", "#/records?sec=puls"), ("pulse?y=2025", "#/records?py=2025&sec=puls"), ("stats?tab=orte", "#/places"), ("stats?tab=bestwerte", "#/records"),
                         ("stats?tab=puls", "#/records?sec=puls"), ("stats?tab=wanderfuehrer", "#/wanderfuehrer"), ("stats?tab=zahlen", "#/stats"), ("bestwerte", "#/records"),
                         ("places?wf=offen", "#/wanderfuehrer?wf=offen")):
            pg.evaluate("(h) => { location.hash = h; }", "#/" + alt)
            pg.wait_for_function("(n) => location.hash === n", arg=neu, timeout=T)
            quiet(pg)
        # Sprung zum Abschnitt
        gehe(pg, "places?sec=ausruestung")
        pg.wait_for_selector("#gearsec", timeout=T)
        pg.wait_for_function("() => { const r = document.querySelector('#gearsec').getBoundingClientRect(); return r.top >= 0 && r.top < innerHeight; }", timeout=T)
        assert not pg.errors, pg.errors
    finally:
        b.close()


@pytest.mark.parametrize("lang,erwartet", [("en", ["Numbers", "Performance", "Places"]), ("fr", ["Chiffres", "Performance", "Lieux"]), ("es", ["Cifras", "Rendimiento", "Lugares"])])
def test_statistik_reiter_uebersetzt(pw, app, lang, erwartet):
    b, pg = seite(pw, app, 1280, "light", "records", lang)
    try:
        pg.wait_for_selector("#main .segtabs", timeout=T)
        assert pg.evaluate(REITER)["texte"] == erwartet
    finally:
        b.close()


# ------------------------------------------------------------------  (4) Verwaltung in sieben Reitern  ------------------------------------------------------------------

KARTEN_JS = """() => [...document.querySelectorAll('.atab')].map(s => [s.dataset.t, [...s.querySelectorAll(':scope > .gbody > *')].map(e => e.id ? '#' + e.id : (() => { const h = e.querySelector(':scope > h2'); return h ? (h.dataset.de || h.textContent).trim() : ''; })())])"""
LEISTE = """() => { const n = document.querySelector('#atabs'), r = n.getBoundingClientRect(), k = [...n.children].map(e => e.getBoundingClientRect()), cs = getComputedStyle(n);
  return {texte: [...n.children].map(e => e.textContent.trim()), zeilen: new Set(k.map(q => Math.round(q.top))).size, innen: k.every(q => q.left >= r.left - 1 && q.right <= r.right + 1),
          sw: n.scrollWidth, cw: n.clientWidth, sh: n.scrollHeight, ch: n.clientHeight, mask: cs.maskImage || cs.webkitMaskImage || 'none', minh: Math.min(...k.map(q => q.height)), doc: document.documentElement.scrollWidth - innerWidth}; }"""


@pytest.mark.parametrize("schema", SCHEMEN)
@pytest.mark.parametrize("breite", BREITEN)
def test_verwaltung_sieben_reiter(pw, app, breite, schema):
    b, pg = seite(pw, app, breite, schema, "admin")
    try:
        pg.wait_for_selector("#atabs button", timeout=T)
        quiet(pg, 3000)
        pg.wait_for_function("() => document.querySelectorAll('.atab').length === 7 && !!document.querySelector('#castbox') && !!document.querySelector('#brpanel')", timeout=T)
        r = pg.evaluate(LEISTE)
        assert r["texte"] == SIEBEN, r
        assert r["innen"] and r["sw"] <= r["cw"] + 1 and r["sh"] <= r["ch"] + 1 and r["mask"] == "none" and r["doc"] <= 1, r      # nichts zum Wischen, nichts halb abgeschnitten
        assert r["zeilen"] == (2 if breite < 700 else 1) and r["minh"] >= 44, r
        ist = dict(pg.evaluate(KARTEN_JS))
        for tab, karten in KARTEN.items():
            for k in karten:
                if k in ("#livebox", "#handy", "#offprep", "#castbox", "#brpanel") and k not in ist.get(tab, []):
                    continue
                assert k in ist[tab], (tab, k, ist)
        alle = [k for v in ist.values() for k in v if k]
        assert len(alle) == len(set(alle)), ist                                       # jede Karte genau einmal
        assert set(ist) == {"allgemein", "sportarten", "quellen", "fotos", "handy", "pflege", "sicher"}
        for k in ("Automatik", "Benachrichtigung (optional)"):
            assert k not in ist["handy"] and k in ist["allgemein"]
        assert ist["allgemein"].index("#upd") < ist["allgemein"].index("Automatik") < ist["allgemein"].index("Benachrichtigung (optional)") < ist["allgemein"].index("#homep")
        assert ist["quellen"].index("Komoot (optional)") < ist["quellen"].index("Portale (Upload)") < ist["quellen"].index("#brpanel")
        assert ist["fotos"] == ["Fotos", "Foto-Eingang", "#castbox"] and "#castbox" not in ist["handy"]
        # jeder Reiter lässt sich öffnen, genau einer ist sichtbar
        for t in ist:
            pg.locator(f'#atabs [data-t="{t}"]').click()
            pg.wait_for_function("(t) => [...document.querySelectorAll('.atab')].filter(s => s.style.display !== 'none').map(s => s.dataset.t).join() === t", arg=t, timeout=T)
        assert not pg.errors, pg.errors
    finally:
        b.close()


@pytest.mark.parametrize("breite", [360, 430])
def test_verwaltung_reiter_handy_grenzbreiten(pw, app, breite):
    b, pg = seite(pw, app, breite, "light", "admin")
    try:
        pg.wait_for_selector("#atabs button", timeout=T)
        r = pg.evaluate(LEISTE)
        assert r["texte"] == SIEBEN and r["zeilen"] == 2 and r["innen"] and r["sw"] <= r["cw"] + 1 and r["doc"] <= 1, r
    finally:
        b.close()


@pytest.mark.parametrize("alt,reiter,karte", [("weitergabe", "quellen", "Portale (Upload)"), ("auto", "allgemein", "Automatik"), ("aktivitaeten", "sportarten", None), ("handy", "handy", None)])
def test_verwaltung_alte_reiteradressen(pw, app, alt, reiter, karte):
    b, pg = seite(pw, app, 390, "light", f"admin?tab={alt}")
    try:
        pg.wait_for_function("() => !!document.querySelector('#atabs button.on')", timeout=T)
        quiet(pg, 3000)
        assert pg.locator("#atabs button.on").get_attribute("data-t") == reiter
        assert pg.evaluate("() => location.hash") == f"#/admin?tab={reiter}"
        if karte:                                                                      # Sprung zum Abschnitt: die Karte steht im Bild
            pg.wait_for_function("(t) => { const h = [...document.querySelectorAll('.atab h2')].find(x => (x.dataset.de || x.textContent).trim() === t); if (!h) return false; const r = h.getBoundingClientRect(); return r.top >= 0 && r.top < innerHeight; }",
                                 arg=karte, timeout=T)
        assert not pg.errors, pg.errors
    finally:
        b.close()


def test_verwaltung_gemerkter_alter_reiter(pw, app):
    b, pg = seite(pw, app, 1280, "light", "dash")
    try:
        pg.evaluate("() => localStorage.setItem('admtab', 'auto')")
        pg.evaluate("() => { location.hash = '#/admin'; }")
        pg.wait_for_function("() => !!document.querySelector('#atabs button.on')", timeout=T)
        assert pg.locator("#atabs button.on").get_attribute("data-t") == "allgemein"
        pg.evaluate("() => localStorage.setItem('admtab', 'weitergabe')")
        pg.evaluate("() => { location.hash = '#/dash'; }")
        gehe(pg, "admin")
        pg.wait_for_function("() => !!document.querySelector('#atabs button.on')", timeout=T)
        assert pg.locator("#atabs button.on").get_attribute("data-t") == "quellen"
    finally:
        b.close()


def test_wegangaben_nennen_die_neuen_reiter():
    """Keine Wegangabe zeigt mehr auf die aufgegangenen Reiter; Quelltexte, Übersetzungen und Handbuch sind nachgezogen."""
    alt = re.compile(r"Verwaltung\s*(?:→|->)\s*(?:Hochladen\s*(?:&|&amp;)\s*Planen|Automatik\s*(?:&|&amp;)\s*Meldungen)|Handy\s*(?:&|&amp;)\s*App\s*→\s*Fernseher")
    treffer = []
    for p in list((ROOT / "app").rglob("*.py")) + list((ROOT / "app" / "static").rglob("*.js")) + [ROOT / "docs" / "HANDBUCH.md", ROOT / "README.md"]:
        if "vendor" in p.parts:
            continue
        for i, z in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if alt.search(z) and "bis 3.98.0" not in z:
                treffer.append(f"{p.relative_to(ROOT)}:{i}")
    assert not treffer, treffer
    js = ROOT / "app" / "static" / "js"
    start = (js / "13-start.js").read_text(encoding="utf-8")
    ids = re.findall(r'^  \["(\w+)", "', start.split("const ADM_TABS = [", 1)[1].split("];", 1)[0], re.M)
    assert ids == ["allgemein", "sportarten", "quellen", "fotos", "handy", "pflege", "sicher"]
    assert "weitergabe" in start and "ADM_TAB_ALIAS" in start and 'auto: "allgemein"' in start


def test_version_und_dokumente_399():
    from app import config
    assert config.VERSION.startswith("3.128.1 · Meine Touren")
    assert 'SL_APPV = "3.128.1"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v288"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.99.0.md").read_text(encoding="utf-8").startswith("# 3.99.0")
    assert "Version 3.99.0" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "[3.99.0](3.99.0.md)" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")
    lf = (ROOT / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    assert all(f"\n{n}. **" in lf for n in (28, 29, 30))
    hb = (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")
    assert "drei Reiter" in hb and "sieben Reiter" in hb and "Touren** → Knopf **Wanderführer**" in hb
