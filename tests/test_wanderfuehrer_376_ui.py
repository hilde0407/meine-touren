"""3.76.0 – Buchtour als Planung übernehmen (Browser, Chromium; 390 px und Computer): Knopf „Planen“, Chip „geplant“ mit Link, Filter „Geplant“, Menü,
Mehrfachauswahl „n Buchtouren planen“ mit Bestätigung, schon geplant, Rückgängig machen, Entfernen, gewanderte nur „trotzdem“."""
import pytest
from playwright.sync_api import expect

from tests.helpers_ui import quiet  # noqa: E402
from tests.test_wanderfuehrer_373_ui import app, pw, _page, _card, _dlg, _btn, _open_card, T  # noqa: F401


def _msg(pg, text):
    expect(pg.locator("#gfmsg")).to_contain_text(text, timeout=T)


def _reset(pg):
    """Jeder Test beginnt ohne Planungen (der Server gilt für das ganze Modul)."""
    pg.evaluate("api('/api/plans').then(l => Promise.all(l.map(p => api('/api/plans/' + p.id, {method: 'DELETE'}))))")
    pg.reload()
    pg.wait_for_selector("#gfl details.gfb", timeout=T)
    quiet(pg, 2000)


def _plans(pg):
    return pg.evaluate("api('/api/plans')")


@pytest.mark.parametrize("width", [390, 1280])
def test_einzeln_planen_chip_filter_menue_und_rueckgaengig(pw, app, width):
    pg = _page(pw, app, width=width)
    _reset(pg)
    c = _open_card(pg, "Rother Harz")
    rows = c.locator(".gfrows .r")
    first = rows.first
    assert first.locator(".gfpl").count() == 1
    box = first.locator(".gfpl").bounding_box()
    assert box["height"] >= (44 if width < 500 else 32)
    n0 = len(_plans(pg))
    first.locator(".gfpl").click()
    _msg(pg, "als Planung übernommen")
    expect(pg.locator("#gfmsg .gfmlnk")).to_have_text("Planung öffnen")
    assert len(_plans(pg)) == n0 + 1
    c = _open_card(pg, "Rother Harz")
    chip = c.locator(".gfrows .r").first.locator(".gfplc")
    expect(chip).to_have_text("geplant", timeout=T)
    assert c.locator(".gfrows .r").first.locator(".gfpl").count() == 0
    # Filter „Geplant“
    pg.locator('[data-gff="geplant"]').click()
    expect(_card(pg, "Rother Harz").locator(".gfz")).to_have_text("geplant: 1", timeout=T)
    expect(_card(pg, "Rother Eifel").locator(".gfz")).to_have_text("geplant: 0", timeout=T)
    assert pg.evaluate("() => location.hash").endswith("wf=geplant")
    pg.locator('[data-gff=""]').click()
    # Entfernen über das Menü (Rückfrage), danach wieder „Planen“ sichtbar
    c = _open_card(pg, "Rother Harz")
    c.locator(".gfrows .r").first.locator(".gfrm").click()
    _dlg(pg).locator("[data-m=prm]").click()
    _btn(pg, "Entfernen").click()
    _msg(pg, "Planung entfernt")
    c = _open_card(pg, "Rother Harz")
    expect(c.locator(".gfrows .r").first.locator(".gfpl")).to_have_count(1, timeout=T)
    assert all(p["status"] == "verworfen" for p in _plans(pg) if p["name"].startswith("1 Harz"))
    # Rückgängig machen an der Meldung bringt die Planung zurück (dieselbe Planung, nicht doppelt)
    n1 = len(_plans(pg))
    pg.locator("#gfmsg .gfundo").click()
    _msg(pg, "als Planung übernommen")
    assert len(_plans(pg)) == n1
    expect(_open_card(pg, "Rother Harz").locator(".gfrows .r").first.locator(".gfplc")).to_have_text("geplant", timeout=T)
    pg.b_.close()


def test_schon_geplant_meldung_mit_link_und_menue(pw, app):
    pg = _page(pw, app)
    _reset(pg)
    c = _open_card(pg, "Rother Eifel")
    c.locator(".gfrows .r").first.locator(".gfpl").click()
    _msg(pg, "als Planung übernommen")
    n = len(_plans(pg))
    # zweiter Versuch über die API-Antwort (Menü zeigt dann „Planung öffnen“, kein „Als Planung übernehmen“)
    c = _open_card(pg, "Rother Eifel")
    c.locator(".gfrows .r").first.locator(".gfrm").click()
    expect(_dlg(pg).locator("[data-m=pop]")).to_be_visible(timeout=T)
    assert _dlg(pg).locator("[data-m=plan]").count() == 0
    _dlg(pg).locator("[data-m=pop]").click()
    pg.wait_for_function("() => location.hash.startsWith('#/plan/')", timeout=T)
    gid = pg.evaluate("api('/api/guides/progress').then(l => l.find(b => b.key === 'Rother Eifel').tours[0].id)")
    r = pg.evaluate("g => api('/api/guides/plan', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({ids: [g]})})", gid)
    assert r["schon"] and not r["angelegt"] and len(_plans(pg)) == n                       # nie doppelt
    pg.b_.close()


@pytest.mark.parametrize("width", [390, 1280])
def test_mehrfachauswahl_mit_bestaetigung_und_gewanderte_nur_trotzdem(pw, app, width):
    pg = _page(pw, app, width=width)
    _reset(pg)
    c = _open_card(pg, "Rother Allgäu")
    # gewanderte Buchtour: im Menü nur „Trotzdem planen …“ (mit Rückfrage)
    done = c.locator(".gfrows .r.done").first
    assert done.locator(".gfpl").count() == 0
    done.locator(".gfrm").click()
    assert _dlg(pg).locator("[data-m=plan]").count() == 0
    _dlg(pg).locator("[data-m=ptz]").click()
    expect(_dlg(pg).locator("h2")).to_have_text("Trotzdem planen?")
    _btn(pg, "Abbrechen").click()
    # Mehrfachauswahl
    n0 = len(_plans(pg))
    c.locator(".gfplm").click()
    expect(_dlg(pg).locator("h2")).to_have_text("Buchtouren planen", timeout=T)
    assert _dlg(pg).locator(".gfnr input:checked").count() == 0                              # nichts vorgewählt
    expect(_btn(pg, "Planen")).to_be_disabled()
    _dlg(pg).locator(".gfnr").nth(0).click()
    _dlg(pg).locator(".gfnr").nth(1).click()
    expect(_btn(pg, "2 Buchtouren planen")).to_be_enabled()
    expect(_dlg(pg).locator("#gfpcnt")).to_contain_text("2 von")
    foot = _dlg(pg).locator(".uifoot").bounding_box()
    assert foot["y"] + foot["height"] <= (844 if width < 500 else 900) + 1                     # Knopfzeile bleibt im Bild
    _btn(pg, "2 Buchtouren planen").click()
    expect(_dlg(pg).last.locator("h2")).to_have_text("2 Buchtouren planen?", timeout=T)            # Bestätigung
    assert len(_plans(pg)) == n0
    _btn(pg, "Planen").click()
    _msg(pg, "2 Buchtouren geplant")
    assert len(_plans(pg)) == n0 + 2
    # Rückgängig machen
    pg.locator("#gfmsg .gfundo").click()
    _msg(pg, "Planung entfernt")
    assert sum(1 for p in _plans(pg) if p["status"] == "geplant" and p["quelle"] == "fuehrer" and "Allgäu" in (p["quelle_text"] or "")) == 0
    assert not pg.errors, pg.errors
    pg.b_.close()
