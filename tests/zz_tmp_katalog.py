import json
import pytest
from tests.test_seitenlayout_ui import T, _browser, pw  # noqa
from tests.test_statistik_ui import TL, app  # noqa

def test_dump(pw, app):
    pg = _browser(pw, app, devs=None)
    pg.goto(f"{app}/#/dash", timeout=TL)
    pg.wait_for_selector("#slopen", state="attached", timeout=TL)
    r = pg.evaluate("() => Object.entries(window.SL_WT).map(([k, t]) => [k, t.fam, t.cat, t.name, (t.seiten || (t.fam === 'tour' ? ['tour'] : ['uebersicht','tour'])).join('/'), !!t.multi, (t.fields||[]).map(f=>f.k||f.kind).join(',')])")
    open('/tmp/katalog_alt.json', 'w').write(json.dumps(r, ensure_ascii=False, indent=0))
    print(len(r))
