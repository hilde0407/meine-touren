"""3.93.0 Kommentar im Foto-Viewer (Chromium): eingeben, ändern, löschen, Länge 500, Maskierung, Blättern ohne Layoutsprung, Betrachter nur lesen,
Diashow-Unterzeile, DE/EN/FR/ES, 390 px hell/dunkel."""
import json
import urllib.request

import pytest

from tests.helpers_ui import T
from tests.test_erinnerungen_ui import app, browser, close, photos  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401


def _req(url, path, method="GET", body=None):
    r = urllib.request.Request(url + path, method=method, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=15) as x:
        return json.loads(x.read() or b"null")


def _komm(app, pid):
    return _req(app, f"/api/photos/{pid}/comments")


@pytest.fixture(autouse=True)
def leer(app):
    """Vor und nach jedem Test: keine Kommentare an den Fotos."""
    def aufraeumen():
        for p in photos(app, limit=100):
            for k in _komm(app, p["id"]):
                _req(app, f"/api/comments/{k['id']}", "DELETE")
    aufraeumen()
    yield
    aufraeumen()


def lb_oeffnen(pg, n=0):
    pg.locator("#hmemsec .erg img").nth(n).click()
    pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on') && !document.querySelector('#lbkt').disabled", timeout=T)
    if not pg.evaluate("() => document.querySelector('#lb').classList.contains('ko')"):          # 3.94.1: Bereich ist standardmäßig zu
        pg.locator("#lbkb").click()


def aktuelle_id(pg):
    return int(pg.evaluate("() => PH_LIST[LB_I].id"))


def warte_text(pg, sel, text):
    pg.wait_for_function("([s, t]) => document.querySelector(s).textContent === t", arg=[sel, text], timeout=T)


def test_eingeben_aendern_loeschen(pw, app):
    pg = browser(pw, app)
    lb_oeffnen(pg)
    pid = aktuelle_id(pg)
    ta = pg.locator("#lbkt")
    assert ta.input_value() == "" and pg.locator("#lbkl").inner_text() == "Kommentar" and ta.get_attribute("placeholder") == "Kommentar schreiben …"
    assert pg.locator("#lbks").is_disabled() and pg.locator("#lbkd").is_disabled()                       # leer: nichts zu speichern, nichts zu löschen
    assert pg.locator("#lbkh").inner_text() == "Der neueste Kommentar erscheint als Untertitel auf dem Fernseher."
    ta.fill("Schöner Blick ins Tal")
    assert pg.locator("#lbkn").inner_text() == "21/500" and pg.locator("#lbks").is_enabled()
    pg.locator("#lbks").click()
    warte_text(pg, "#lbkh", "Kommentar gespeichert")
    assert [k["text"] for k in _komm(app, pid)] == ["Schöner Blick ins Tal"]
    assert pg.locator("#lbks").is_disabled() and pg.locator("#lbkd").is_enabled()                        # unverändert: Speichern aus
    # ändern: derselbe Kommentar (PUT), kein zweiter
    ta.fill("Schöner Blick ins Tal, kurz vor dem Gipfel")
    pg.locator("#lbks").click()
    pg.wait_for_function("() => document.querySelector('#lbks').disabled", timeout=T)
    k = _komm(app, pid)
    assert len(k) == 1 and k[0]["text"] == "Schöner Blick ins Tal, kurz vor dem Gipfel"
    # nach dem Schließen und Öffnen steht er wieder im Feld
    pg.keyboard.press("Escape")
    assert not pg.evaluate("() => document.querySelector('#lb').classList.contains('on')")
    lb_oeffnen(pg)
    assert pg.locator("#lbkt").input_value() == "Schöner Blick ins Tal, kurz vor dem Gipfel"
    # löschen mit Rückfrage; „Abbrechen“ lässt ihn stehen
    pg.locator("#lbkd").click()
    pg.wait_for_selector(".uidlg", timeout=T)
    assert pg.locator(".uidlg").inner_text().count("Kommentar löschen?") == 1
    pg.locator(".uidlg button", has_text="Abbrechen").click()
    pg.wait_for_selector(".uidlg", state="detached", timeout=T)
    assert len(_komm(app, pid)) == 1 and pg.evaluate("() => document.querySelector('#lb').classList.contains('on')")
    pg.locator("#lbkd").click()
    pg.locator(".uidlg button.uidanger").first.click()
    warte_text(pg, "#lbkh", "Kommentar gelöscht")
    assert _komm(app, pid) == [] and pg.locator("#lbkt").input_value() == "" and pg.locator("#lbkd").is_disabled()
    close(pg)


def test_laenge_500_und_maskierung(pw, app):
    pg = browser(pw, app)
    lb_oeffnen(pg)
    pid = aktuelle_id(pg)
    ta = pg.locator("#lbkt")
    assert ta.get_attribute("maxlength") == "500"
    ta.fill("x" * 500)
    assert pg.locator("#lbkn").inner_text() == "500/500"
    ta.press("End"); ta.press_sequentially("y")
    assert len(ta.input_value()) == 500                                                                     # mehr geht nicht
    böse = '<img src=x onerror="window.__xss=1"> & <script>window.__xss=2</script>'
    ta.fill(böse)
    pg.locator("#lbks").click()
    pg.wait_for_function("() => document.querySelector('#lbks').disabled && document.querySelector('#lbkh').textContent === 'Kommentar gespeichert'", timeout=T)
    assert _komm(app, pid)[0]["text"] == böse
    pg.keyboard.press("Escape")
    lb_oeffnen(pg)
    assert ta.input_value() == böse and pg.evaluate("() => window.__xss") is None and pg.locator("#lbk img, #lbk script").count() == 0
    # Betrachter-Ansicht (Anzeige als Text, nie als HTML)
    pg.keyboard.press("Escape")
    pg.evaluate("() => { ME.user = {role: 'viewer', name: 'Oma'}; }")
    lb_oeffnen_ro(pg)
    assert pg.locator("#lbkv").inner_text() == böse and pg.locator("#lbkv img, #lbkv script").count() == 0 and pg.evaluate("() => window.__xss") is None
    close(pg)


def lb_oeffnen_ro(pg, n=0):
    pg.locator("#hmemsec .erg img").nth(n).click()
    pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on') && document.querySelector('#lbk').classList.contains('ro') && !!document.querySelector('#lbkv').textContent", timeout=T)
    if not pg.evaluate("() => document.querySelector('#lb').classList.contains('ko')"):
        pg.locator("#lbkb").click()


def test_betrachter_liest_nur(pw, app):
    pg = browser(pw, app)
    lb_oeffnen(pg)
    pid = aktuelle_id(pg)
    pg.keyboard.press("Escape")
    _req(app, f"/api/photos/{pid}/comments", "POST", {"text": "Von Opa: schön!"})
    pg.evaluate("() => { ME.user = {role: 'viewer', name: 'Oma'}; }")
    lb_oeffnen_ro(pg)
    assert pg.locator("#lbkv").inner_text() == "Von Opa: schön!"
    assert not pg.locator("#lbkt").is_visible() and not pg.locator("#lbks").is_visible() and not pg.locator("#lbkd").is_visible()
    assert pg.locator("#lbkl").inner_text() == "Kommentar"
    pg.keyboard.press("Escape")
    # ohne Kommentar: ruhiger Hinweis statt Leere
    for k in _komm(app, pid):
        _req(app, f"/api/comments/{k['id']}", "DELETE")
    pg.locator("#hmemsec .erg img").first.click()
    pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on')", timeout=T)
    pg.wait_for_timeout(300)
    if not pg.evaluate("() => document.querySelector('#lb').classList.contains('ko')"):
        pg.locator("#lbkb").click()
    assert pg.locator("#lbkv").evaluate("e => getComputedStyle(e, '::before').content") == '"Kein Kommentar"'
    close(pg)


def test_blaettern_speichert_und_springt_nicht(pw, app):
    pg = browser(pw, app)
    lb_oeffnen(pg)
    a = aktuelle_id(pg)
    box = lambda: pg.evaluate("() => { const r = document.querySelector('#lbk').getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round); }")
    vorher = box()
    pg.locator("#lbkt").fill("Entwurf, der beim Blättern gespeichert wird")
    pg.locator('#lb [data-a="next"]').click()
    pg.wait_for_function("(a) => PH_LIST[LB_I].id !== a && !document.querySelector('#lbkt').disabled", arg=a, timeout=T)
    b = aktuelle_id(pg)
    assert a != b and pg.locator("#lbkt").input_value() == "" and box() == vorher                              # anderes Foto, leeres Feld, Feld an derselben Stelle
    pg.wait_for_function("(a) => true", arg=a)
    assert [k["text"] for k in _komm(app, a)] == ["Entwurf, der beim Blättern gespeichert wird"] and _komm(app, b) == []
    pg.keyboard.press("ArrowLeft")                                                                           # Pfeiltasten blättern, außer im Feld
    pg.wait_for_function("(a) => PH_LIST[LB_I].id === a && !document.querySelector('#lbkt').disabled", arg=a, timeout=T)
    assert pg.locator("#lbkt").input_value() == "Entwurf, der beim Blättern gespeichert wird"
    pg.locator("#lbkt").press("ArrowRight")                                                                  # im Feld: nur Cursor
    assert aktuelle_id(pg) == a
    close(pg)


def test_handy_390_hell_dunkel(pw, app):
    for schema in ("light", "dark"):
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 760}, color_scheme=schema, has_touch=True, is_mobile=True, locale="de-DE")
        pg = ctx.new_page()
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.goto(f"{app}/#/dash")
        pg.wait_for_function("() => document.querySelectorAll('#hmemsec .erb img, #hmemsec .erg img').length > 0", timeout=T)
        pg.locator("#hmemsec .erg img").first.click()
        pg.wait_for_function("() => document.querySelector('#lb').classList.contains('on') && !document.querySelector('#lbkt').disabled", timeout=T)
        pg.locator("#lbkb").click()
        pg.locator("#lbkt").fill("Ein Kommentar für das Handy")
        m = pg.evaluate("""() => { const r = e => { const x = document.querySelector(e).getBoundingClientRect(); return {l: x.left, r: x.right, t: x.top, b: x.bottom, w: x.width, h: x.height}; };
            return {vw: innerWidth, vh: innerHeight, over: document.documentElement.scrollWidth - innerWidth, k: r('#lbk'), ta: r('#lbkt'), s: r('#lbks'), d: r('#lbkd'), img: r('#lbi'), cap: r('#lbc'),
                    bg: getComputedStyle(document.querySelector('#lbk')).backgroundColor, fg: getComputedStyle(document.querySelector('#lbk')).color}; }""")
        assert m["over"] == 0 and m["k"]["l"] >= 0 and m["k"]["r"] <= m["vw"] and m["k"]["b"] <= m["vh"]
        assert m["s"]["h"] >= 44 and m["d"]["h"] >= 44 and m["s"]["r"] <= m["k"]["r"] and m["d"]["r"] <= m["k"]["r"] and m["s"]["r"] <= m["d"]["l"] + 1         # nebeneinander, im Rahmen
        assert m["img"]["b"] <= m["k"]["t"] and m["cap"]["b"] <= m["k"]["t"] and m["ta"]["h"] >= 40                                                       # Foto und Zeile nicht verdeckt
        hell = lambda c: sum(int(x) for x in c[c.index("(") + 1:c.index(")")].split(",")[:3]) / 3
        assert (hell(m["bg"]) > 128) == (schema == "light") and (hell(m["fg"]) > 128) == (schema == "dark")                                                 # App-Farben, nicht fest
        assert not pg.errors, pg.errors
        b.close()


@pytest.mark.parametrize("lang,l,ph,sp,lo,hint", [
    ("en", "Comment", "Write a comment …", "Save", "Delete", "The newest comment appears as the subtitle on the TV."),
    ("fr", "Commentaire", "Écrire un commentaire …", "Enregistrer", "Supprimer", "Le commentaire le plus récent apparaît comme sous-titre sur le téléviseur."),
    ("es", "Comentario", "Escribe un comentario …", "Guardar", "Eliminar", "El comentario más reciente aparece como subtítulo en el televisor."),
])
def test_sprachen(pw, app, lang, l, ph, sp, lo, hint):
    pg = browser(pw, app, lang=lang)
    lb_oeffnen(pg)
    assert pg.locator("#lbkl").inner_text() == l and pg.locator("#lbkt").get_attribute("placeholder") == ph
    assert pg.locator("#lbks").inner_text().strip() == sp and pg.locator("#lbkd").inner_text().strip() == lo and pg.locator("#lbkh").inner_text() == hint
    pg.locator("#lbkt").fill("ok")
    pg.locator("#lbks").click()
    pg.wait_for_function("() => document.querySelector('#lbks').disabled", timeout=T)
    close(pg)


def test_diashow_unterzeile(pw, app):
    pg = browser(pw, app)
    ids = [p["id"] for p in photos(app, limit=3)]
    _req(app, f"/api/photos/{ids[0]}/comments", "POST", {"text": "Alt"})
    _req(app, f"/api/photos/{ids[0]}/comments", "POST", {"text": "Neuester <b>Kommentar</b> in der Diashow"})
    pg.goto(f"{app}/slideshow.html?sec=60")
    pg.wait_for_function("() => /\\(1\\//.test(document.querySelector('#cap').textContent) && !!document.querySelector('.s.on')", timeout=T)
    ziel = pg.evaluate("() => document.querySelector('#cap').textContent")
    # die Unterzeile gehört zum Foto, dessen Kommentar eben angelegt wurde – erst hinblättern
    for _ in range(60):
        if pg.locator("#capc").inner_text():
            break
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(120)
    assert pg.locator("#capc").inner_text() == "Neuester <b>Kommentar</b> in der Diashow" and pg.locator("#capc b").count() == 0
    # fest eine Zeile hoch, auch ohne Kommentar: kein Springen der Bildunterschrift
    hoehe = pg.evaluate("() => document.querySelector('#capc').getBoundingClientRect().height")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_function("() => !document.querySelector('#capc').textContent", timeout=T)
    assert pg.evaluate("() => document.querySelector('#capc').getBoundingClientRect().height") == hoehe > 15
    assert ziel and not pg.errors
    close(pg)
