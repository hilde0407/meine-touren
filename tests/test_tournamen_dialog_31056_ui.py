"""3.105.6: Der Inhalt der Dialoge „Tournamen angleichen“ / „Protokoll der Tournamen“ (Klasse gfnb)
darf nicht die Regeln des Notiz-Knopfes an Buchtouren (gfnotb) erben (Regression seit 3.103.0)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.helpers_ui import T  # noqa: E402
from tests.test_wanderfuehrer_meine_3103_ui import _page, app, pw  # noqa: E402,F401


@pytest.mark.parametrize("width,scheme", [(390, "light"), (1280, "dark")])
def test_dialoginhalt_ist_ein_normaler_block(pw, app, width, scheme):
    pg = _page(pw, app, width, scheme)
    try:
        r = pg.evaluate("""() => {
          const m = document.createElement('div'); m.className = 'uimod';
          m.innerHTML = '<div class="uibox"><h3>Tournamen angleichen</h3><div id="gfnb" class="gfnb"><p class="mut gfnlead">Text</p><div class="row gfnbar"><button class="btn sm ghost">Alle</button></div><div class="gfnl"><label class="gfnr"><input type="checkbox"><span class="gfnt">x</span></label></div></div></div>';
          document.body.appendChild(m);
          const cs = getComputedStyle(document.getElementById('gfnb'));
          const nb = document.createElement('button'); nb.className = 'ico gfnotb'; document.body.appendChild(nb);
          const out = {display: cs.display, minw: cs.minWidth, w: document.getElementById('gfnb').getBoundingClientRect().width,
                       box: document.querySelector('.uibox').getBoundingClientRect().width, knopf: getComputedStyle(nb).display};
          m.remove(); nb.remove(); return out;
        }""")
        assert r["display"] == "block", r
        assert r["w"] > 0.6 * r["box"], r                      # Inhalt füllt die Breite des Dialogs (nicht eine schmale Knopf-Spalte)
        assert r["knopf"] == "inline-flex", r                  # der Notiz-Knopf behält seine Regeln
        assert not pg.errors
    finally:
        pg.b_.close()
