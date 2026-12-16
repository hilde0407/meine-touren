"""3.117.0 Bedienkonzept Priorität 2 und 3: statische Prüfungen (Schalter speichern sofort, Schiebeschalter, Links-Knopf, Tippflächen)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"


def _t(n):
    return (JS / n).read_text(encoding="utf-8")


def test_schalter_speichern_sofort():
    v = _t("05-verwaltung.js")
    assert "_swSofort" in v and 'input[type="checkbox"][data-k], select[data-k]' in v
    assert "[e.dataset.k]:" in v and "Einstellung gespeichert" in v          # nur der eigene Schlüssel
    assert "Wirkt nach" not in _t("06-erweiterungen.js")
    assert ".swok" in (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")


def test_wegen_folgen_ist_schiebeschalter():
    p = _t("27-planung.js")
    assert 'class="slck cp"' in p and 'id="prt" checked><span>Wegen folgen</span>' in p
    assert 'class="chip on cp"' not in p


def test_links_knopf_im_reiter_sicherung_und_zugang():
    f = _t("42-freigaben.js")
    assert '.atab[data-t="sicher"] #uipw' in f and "🔗 Freigegebene Links</a>" in f and "verwalten</a>" not in f


def test_tippflaeche_puls_punkte_und_sicherungsknopf():
    assert 'class="pthit"' in _t("38-puls.js") and 'r="22" fill="transparent"' in _t("38-puls.js")
    assert 'class="btn alt sm" data-act="backup"' in _t("06-erweiterungen.js")


def test_kennzahlen_drei_spalten_und_kleinschrift():
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert ".sktfigs,html.mob .sktfigs{display:grid;grid-template-columns:repeat(3," in css
    assert ".pmode small{font-size:13px}" in css
    assert "width:40px;height:40px" not in css.split(".wabuehne:not(.gsfull) .gstools .sbtn", 1)[1][:60]
