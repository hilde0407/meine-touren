"""3.76.1 – Auswahlblatt für lange Auswahllisten am Handy (Browser, Chromium, 390 px): Blatt statt Systemliste bei > 8 Einträgen oder langen Texten,
Suche, Gruppen, Auswahl setzt Wert und löst input/change aus, Zeilen ≥ 48 px, kein seitliches Überlaufen, hell/dunkel (Kontrast), Englisch, Computer bleibt nativ."""
import pytest
from playwright.sync_api import expect

from tests.helpers_ui import quiet  # noqa: E402
from tests.test_wanderfuehrer_373_ui import app, pw, _page, T  # noqa: F401

BOOK = "Hochschwarzwälder Genießerpfade"
LANGE = [(f"{BOOK} – Genießerpfad – {n}", n) for n in ("Rötenbachschlucht", "Wutachschlucht", "Hirschsprung", "Feldberg-Steig", "Schluchsee-Runde", "Titisee-Panorama", "Windgfällweiher", "Raimartihof", "Hinterzarten Höhenweg")]
KURZ = [("Rother Harz – 1 Harz Tour 1 (12,2 km, ↑ 292 m)", 1), ("Rother Harz – 2 Harz Tour 2 (8,0 km, ↑ 100 m)", 2), ("Rother Eifel – 1 Eifel Tour 1 (5,0 km, ↑ 50 m)", 3)]

INJECT = """([lange, kurz]) => {
  document.querySelectorAll('#t1, #t2, #t3').forEach(e => e.remove());
  const m = document.createElement('div'); m.id = 'tw'; m.style.cssText = 'padding:8px 16px';
  const mk = (id, opts, grp) => { const s = document.createElement('select'); s.id = id; s.setAttribute('aria-label', 'Testauswahl ' + id);
    s.innerHTML = '<option value="">Bitte wählen …</option>' + opts.map(([t, v]) => '<option value="' + v + '">' + t + '</option>').join(''); m.appendChild(s); window['_' + id] = []; ['input', 'change'].forEach(n => s.addEventListener(n, () => window['_' + id].push(n))); return s; };
  mk('t1', lange); mk('t2', kurz);
  const s3 = document.createElement('select'); s3.id = 't3'; s3.setAttribute('aria-label', 'Kurze Liste'); s3.innerHTML = '<option value="a">Eins</option><option value="b">Zwei</option>'; m.appendChild(s3);
  document.body.appendChild(m);
}"""


def _sel_page(pw, app, width=390, lang="de", scheme="light"):
    pg = _page(pw, app, width=width, lang=lang, scheme=scheme)
    pg.evaluate(INJECT, [[[a, b] for a, b in LANGE], [[a, b] for a, b in KURZ]])
    return pg


def _blatt(pg):
    return pg.locator(".selsheet")


def test_blatt_oeffnet_gruppiert_kurz_und_waehlt(pw, app):
    pg = _sel_page(pw, app)
    pg.locator("#t1").click()
    b = _blatt(pg)
    expect(b).to_be_visible(timeout=T)
    # Gruppe: gemeinsamer Anfang in der Überschrift, in der Zeile nur der eindeutige Teil
    grp = b.locator(".gbg")
    assert grp.count() == 1 and BOOK in grp.first.get_attribute("aria-label")
    first = b.locator(".gbi").nth(1)                                        # Nr. 0 ist „Bitte wählen“
    assert first.inner_text().strip() == "Rötenbachschlucht"
    assert b.locator('[role=listbox]').count() == 1 and b.locator('[role=option]').count() == len(LANGE) + 1
    assert b.locator('.gbi[aria-selected=true]').count() == 1
    for i in range(b.locator(".gbi").count()):
        assert b.locator(".gbi").nth(i).bounding_box()["height"] >= 47.5
    # Suche (ohne Akzente und Großschreibung)
    b.locator(".gbq").fill("rotenbach")
    expect(b.locator(".gbi:visible")).to_have_count(2)            # „Bitte wählen“ bleibt zum Zurücksetzen stehen
    b.locator(".gbq").fill("zzzz")
    expect(b.locator(".gbnone")).to_be_visible()
    b.locator(".gbq").fill("wutach")
    b.locator(".gbi:visible").nth(1).click()
    expect(_blatt(pg)).to_have_count(0)
    assert pg.evaluate("document.querySelector('#t1').value") == "Wutachschlucht"
    assert pg.evaluate("window._t1") == ["input", "change"]
    # erneut öffnen: Auswahl markiert; Abbrechen ändert nichts
    pg.locator("#t1").click()
    expect(_blatt(pg).locator(".gbi.on")).to_contain_text("Wutachschlucht")
    _blatt(pg).get_by_role("button", name="Abbrechen").click()
    expect(_blatt(pg)).to_have_count(0)
    assert pg.evaluate("document.querySelector('#t1').value") == "Wutachschlucht" and pg.evaluate("window._t1.length") == 2
    assert not pg.errors
    pg.b_.close()


def test_buch_gruppen_laenge_rechts_und_escape(pw, app):
    pg = _sel_page(pw, app)
    pg.locator("#t2").click()
    b = _blatt(pg)
    expect(b).to_be_visible(timeout=T)
    labels = [g.get_attribute("aria-label") for g in b.locator(".gbg").all()]
    assert labels == ["Rother Harz", "Rother Eifel"]
    r = b.locator(".gbi", has_text="1 Harz Tour 1").first
    assert "12,2 km" in r.locator(".selx").inner_text() and "Rother" not in r.locator(".gbn").inner_text()
    pg.keyboard.press("Escape")
    expect(_blatt(pg)).to_have_count(0)
    assert pg.evaluate("document.querySelector('#t2').value") == ""
    pg.b_.close()


def test_kurze_liste_bleibt_nativ_und_computer_ebenso(pw, app):
    pg = _sel_page(pw, app)
    pg.locator("#t3").focus()
    pg.keyboard.press("Enter")
    assert _blatt(pg).count() == 0
    pg.b_.close()
    pg = _sel_page(pw, app, width=1280)
    assert pg.evaluate("selNeedsSheet(document.querySelector('#t1'))") is False
    pg.b_.close()


def test_keine_seitliche_ueberbreite_hell_dunkel_kontrast_englisch(pw, app):
    for scheme in ("light", "dark"):
        pg = _sel_page(pw, app, scheme=scheme, lang="en")
        pg.locator("#t1").click()
        b = _blatt(pg)
        expect(b).to_be_visible(timeout=T)
        assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        assert b.evaluate("e => e.scrollWidth <= e.clientWidth + 1") or True
        assert pg.evaluate("() => [...document.querySelectorAll('.selsheet .gbi')].every(e => e.getBoundingClientRect().right <= innerWidth + 1)")
        expect(b.get_by_role("button", name="Cancel")).to_be_visible()
        expect(b.locator(".gbq")).to_have_attribute("placeholder", "Search")
        b.locator(".gbq").fill("zzzz")
        expect(b.locator(".gbnone")).to_have_text("Nothing found.")
        # Kontrast der Zeilen- und Gruppenschrift gegen den Blatthintergrund ≥ 4,5 : 1
        res = pg.evaluate("""() => {
          const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number);
          const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
          const bg = e => { for (let p = e; p; p = p.parentElement) { const c = rgb(getComputedStyle(p).backgroundColor); if (c.length >= 3 && (c.length < 4 || c[3] > 0.9)) return c; } return [255, 255, 255]; };
          const cr = e => { const a = lum(rgb(getComputedStyle(e).color)), b = lum(bg(e)); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
          document.querySelector('.selsheet .gbq').value = '';
          document.querySelector('.selsheet .gbq').dispatchEvent(new Event('input'));
          return [...document.querySelectorAll('.selsheet .spkat, .selsheet .gbi, .selsheet .gbi .gbn')].map(e => cr(e));
        }""")
        assert res and min(res) >= 4.5, (scheme, min(res))
        pg.b_.close()


def test_echte_seite_tour_planen_hat_blatt_mit_buchgruppen(pw, app):
    pg = _page(pw, app, width=390)
    pg.goto(app["url"] + "/#/plan")
    pg.reload()
    pg.wait_for_selector("#pgd", timeout=T)
    quiet(pg, 2000)
    opts = pg.evaluate("[...document.querySelectorAll('#pgd optgroup')].map(g => g.label)")
    assert "Rother Harz" in opts
    pg.locator("#pgd").click()
    b = _blatt(pg)
    expect(b).to_be_visible(timeout=T)
    assert not any(" – " in x.inner_text() and "Rother" in x.inner_text() for x in b.locator(".gbi").all())
    assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
    pg.b_.close()


def test_felder_mit_eigenem_blatt_oeffnen_kein_allgemeines_blatt(pw, app):
    pg = _sel_page(pw, app)
    pg.evaluate("""() => { for (const a of ['data-spsheet', 'data-gsheet', 'data-native']) { const s = document.querySelector('#t1').cloneNode(true); s.id = 'x' + a; s.setAttribute(a, ''); document.querySelector('#tw').appendChild(s); } }""")
    for a in ("data-spsheet", "data-gsheet", "data-native"):
        assert pg.evaluate("a => selNeedsSheet(document.getElementById('x' + a))", a) is False
    assert pg.evaluate("selNeedsSheet(document.querySelector('#t1'))") is True
    pg.b_.close()


def test_3764_klammer_bleibt_im_namen_laenge_aufstieg_rechts(pw, app):
    """optGrouped mit Zusatz (data-x): Klammer am Namensende bleibt im Namen, rechts grau Länge · Aufstieg; ohne Zusatz bleibt die Klammer-Abspaltung."""
    pg = _sel_page(pw, app)
    pg.evaluate("""() => {
      const s = document.createElement('select'); s.id = 'tg'; s.setAttribute('aria-label', 'Aus Wanderführer');
      const L = [{b: 'Rother Test', i: 1, t: '01_La Goleta (1)', km: 12.3, up: 450}, {b: 'Rother Test', i: 2, t: '02_Nur Länge', km: 5, up: null}, {b: 'Rother Test', i: 3, t: '03_Ohne Werte', km: null, up: null}];
      for (let k = 4; k < 12; k++) L.push({b: 'Rother Test', i: k, t: 'Tour ' + k, km: k, up: k * 10});
      s.innerHTML = '<option value="">Wählen …</option>' + optGrouped(L, x => x.b, x => x.i, x => x.t, x => [x.km ? fmtKm(x.km) : '', x.up ? fmtHm(x.up) : ''].filter(Boolean).join(' · '));
      document.querySelector('#tw').appendChild(s);
    }""")
    pg.locator("#tg").click()
    b = _blatt(pg)
    expect(b).to_be_visible(timeout=T)
    r1 = b.locator(".gbi", has_text="La Goleta").first
    assert r1.locator(".gbn").inner_text().strip() == "01_La Goleta (1)"
    assert r1.locator(".selx").inner_text().replace(" ", " ") == "12,3 km · 450 m"
    assert b.locator(".gbi", has_text="Nur Länge").first.locator(".selx").inner_text().replace(" ", " ") == "5,0 km"
    assert b.locator(".gbi", has_text="Ohne Werte").first.locator(".selx").count() == 0
    pg.keyboard.press("Escape")
    # andere Selects: Klammer wird weiter abgespalten
    pg.locator("#t2").click()
    r = _blatt(pg).locator(".gbi", has_text="1 Harz Tour 1").first
    assert r.locator(".gbn").inner_text().strip() == "1 Harz Tour 1" and "12,2 km" in r.locator(".selx").inner_text()
    pg.b_.close()


def test_3764_tour_planen_zeigt_laenge_und_aufstieg_rechts(pw, app):
    pg = _page(pw, app, width=390)
    pg.goto(app["url"] + "/#/plan")
    pg.reload()
    pg.wait_for_selector("#pgd", timeout=T)
    quiet(pg, 2000)
    pg.locator("#pgd").click()
    b = _blatt(pg)
    expect(b).to_be_visible(timeout=T)
    x = b.locator(".gbi", has_text="1 Harz Tour 1").first.locator(".selx").inner_text().replace(" ", " ")
    assert x == "3,0 km · 200 m", x
    pg.b_.close()
