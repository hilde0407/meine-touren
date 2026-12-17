import os, re
import pytest
from tests.test_wander_3112_ui import _seite_w, _bereit, _fertig, _zu, SHOTS, app
from tests.test_gleitschirm_3105_ui import pw, webgl  # noqa
from tests import dem_fehler as D
from tests.helpers_ui import quiet

FEHLER = os.environ.get("DEM_F","quelle,zeile").split(",")

@pytest.mark.parametrize("fehler", FEHLER)
def test_erk(pw, app, webgl, fehler):
    def vorher(pg):
        def h(r):
            m = re.search(r"/tiles/dem/(\d+)/(\d+)/(\d+)", r.request.url)
            r.fulfill(status=200, body=D.kachel(*map(int, m.groups()), fehler=fehler, s=float(os.environ.get("DEM_S","40"))), content_type="image/png")
        pg.route("**/tiles/dem/**", h)
        if os.environ.get("DEM_ALT"):
            pg.route("**/js/70-gelaende-diagnose.js*", lambda r: r.fulfill(status=200, body="", content_type="application/javascript"))
    pg = _seite_w(pw, app, "w1", attrappe=True, vorher=vorher, scheme="light")
    try:
        _bereit(pg, "gelaende")
        for nm, (yaw, pit) in {"a": (0.6, 0.55), "b": (2.2, 0.35)}.items():
            pg.evaluate("([y,p]) => { const s=GS_STAGE; s.setView && s.setView({yaw:y,pitch:p}); }", [yaw, pit])
            quiet(pg, 600)
            pg.locator("#gs3d").screenshot(path=f"/tmp/n2shots/erk{os.environ.get('DEM_S','40')}{'alt' if os.environ.get('DEM_ALT') else 'neu'}-{fehler}-{nm}.png")
    finally:
        _zu(pg)
