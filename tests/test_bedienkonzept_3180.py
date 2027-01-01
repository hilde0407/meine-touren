"""3.118.0 Bedienkonzept, offene Punkte: Version nur in der Karte „Updates“, Chip-Reihe statt gelber Auswahlknöpfe, 3D-Leiste der Flug-Ansicht, Diashow-Link kopieren, Darstellung aus einer Quelle."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def _t(n):
    return (JS / n).read_text(encoding="utf-8")


def _css():
    return (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")


def test_version_nur_in_der_karte_updates():
    v, e = _t("05-verwaltung.js"), _t("06-erweiterungen.js")
    assert 'id="ver"' not in v and '$("#ver")' not in e                      # Kopf der Verwaltung zeigt keine Versionsnummer mehr
    assert "✓ aktuell</span> (" not in e                                     # Meldung im Kopf wiederholt sie nicht
    assert "Installiert: <b>${esc(u.current)}</b>" in e                     # die eine Stelle: Karte „Updates“
    assert 'id="updk"' not in v and 'id="updkmsg"' in v and 'id="ucheck"' in e                       # 3.139.0: der Prüfknopf steht nur noch in der Karte „Updates“


def test_auswahl_ist_chip_reihe_nicht_gelbe_knopfreihe():
    g = _t("01-grundlagen.js")
    assert "const choiceChip = (attr, k, label, on)" in g and 'aria-pressed="${on ? "true" : "false"}"' in g
    for n, attr in (("11-benutzer.js", '"vm"'), ("30-aufzeichnen.js", '"as"'), ("42-freigaben.js", '"f"')):
        s = _t(n)
        assert "choiceChip(" + attr in s, n
        assert '"" : "alt"} sm" data-' not in s and '"" : "alt"}" data-' not in s, n     # keine Reihe gelber/umrandeter Knöpfe mehr
    assert ".chip.chpick[aria-pressed=true]::before" in _css()               # gewählt = Haken, nicht nur Farbe


def test_darstellung_aus_einer_quelle_und_beide_orte_bleiben():
    b = _t("11-benutzer.js")
    assert b.count("${viewModeRow()}") == 2 and b.count('["mobile", "Handy"]') == 1
    assert "slPgSheet" in b and "Konto &amp; Verwaltung" in b                # Blatt „Mehr“ (Betrachter und Geräte ohne Konten erreichen die Kontoseite nicht)


def test_flug_leiste_wie_ski_44px_ein_spalte():
    css = _css()
    assert ".gs3d:not(.skibuehne):not(.wabuehne):not(.gsfull) .gstools .sbtn{width:44px;height:44px;min-width:44px;min-height:44px}" in css
    assert ".gs3d:not(.skibuehne):not(.wabuehne):not(.gsfull) .gstools{gap:4px;max-height:calc(100% - 110px)}" in css


def test_diashow_link_heisst_kopieren_und_bleibt():
    m, e = _t("34-tourmenue.js"), _t("06-erweiterungen.js")
    assert '["shr", "Diashow-Link kopieren"' in m and "🔗 Diashow-Link kopieren</button>" in e
    assert "slideshow.html?tour=${id}" in e and 'id="eshow"' in _t("31-teilen.js")      # Diashow senden (öffentlich) bleibt daneben
    assert '["esheet", "Tourblatt"' in m and m.count("Tourblatt") == 1       # Tourblatt nur unter „Ansehen“, nicht unter „Teilen & Export“
