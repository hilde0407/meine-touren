"""3.78.0 – Tournamen angleichen (Browser): Teiltouren (< 85 %) tragen im Vorschlag „(gekürzt)“, sind nicht vorgewählt; Umbenennen und Rückgängig mit dem Zusatz; Handy 390 px."""
import os
import socket
import subprocess
import sys

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from tests.helpers_ui import T  # noqa: E402
from tests.test_tourseite_ui import _wait  # noqa: E402
from tests.test_wanderfuehrer_373_ui import LAUNCH, ROOT, pw, _page, _dlg, _btn, _msg  # noqa: E402,F401

SEED = r"""
import sys, os, time, json; sys.path.insert(0, %(root)r); os.environ['DATA_DIR'] = %(data)r
from app import db, routes
db.init()
now = int(time.time())
def line(lat, lon, n=60):
    return [[round(lat + j * 0.0005, 5), round(lon + j * 0.0004, 5)] for j in range(n)]
db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", ("Rother Allgäu", "Rhein-Wisper-Glück über den Hügeln", json.dumps(line(47.5, 11.0)), 3.0, 200))
for tid, name, n, k in (("voll", "Mittwochsrunde", 60, 1), ("teil", "Kurzer Lauf mit einem ziemlich langen Namen für das Handy", 45, 2)):
    ts = now - 86400 * k
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status) VALUES(?,?,?,?,?,?,?,?)", (tid, name, "hike", ts, ts + 3600, 3000, 3600, "x"))
    routes.store(tid, [(47.5 + j * 0.0005, 11.0 + j * 0.0004 + 0.0002, 500, j) for j in range(n)])
"""
GEK = "Rhein-Wisper-Glück über den Hügeln (gekürzt)"
NAMEN = "() => fetch('/api/tours').then(r => r.json()).then(l => Object.fromEntries(l.map(t => [t.id, t.name])))"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("wf3780")
    data = tmp / "data"
    env = dict(os.environ, DATA_DIR=str(data), PHOTOS_DIR=str(tmp / "p"), BACKUP_DIR=str(tmp / "b"), MT_NO_SCHEDULER="1", MT_NO_WARM="1")
    out = subprocess.run([sys.executable, "-c", SEED % {"root": str(ROOT), "data": str(data)}], capture_output=True, text=True, cwd=ROOT, env=env)
    assert out.returncode == 0, out.stderr
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    script = tmp / "launch.py"
    script.write_text(LAUNCH % {"root": str(ROOT), "port": port})
    pr = subprocess.Popen([sys.executable, "-u", str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    url = f"http://127.0.0.1:{port}"
    _wait(url)
    yield {"url": url, "tmp": tmp}
    pr.terminate()
    try:
        pr.wait(10)
    except subprocess.TimeoutExpired:
        pr.kill(); pr.wait(5)


def test_teiltour_gekuerzt_nicht_vorgewaehlt_umbenennen_und_rueckgaengig(pw, app):
    pg = _page(pw, app)
    pg.click("#gfnames")
    rows = _dlg(pg).locator(".gfnr")
    expect(rows).to_have_count(2, timeout=T)
    voll, teil = rows.nth(0), rows.nth(1)                                            # neueste zuerst
    assert voll.locator("b").inner_text() == "Rhein-Wisper-Glück über den Hügeln" and voll.locator("input").is_checked()
    assert teil.locator("b").inner_text() == GEK and not teil.locator("input").is_checked()
    expect(teil.locator("small")).to_contain_text("nur teilweise – Name mit „(gekürzt)“")
    assert "nur teilweise" not in voll.locator("small").inner_text()
    expect(_dlg(pg).locator("#gfncnt")).to_have_text("1 von 2 gewählt")
    teil.locator("input").check()
    _btn(pg, "Umbenennen").click()
    expect(_dlg(pg).locator("#gfnres")).to_have_text("2 Touren umbenannt", timeout=T)
    _btn(pg, "Schließen").click()
    _msg(pg, "Namen gespeichert")
    n = pg.evaluate(NAMEN)
    assert n["teil"] == GEK and n["voll"] == "Rhein-Wisper-Glück über den Hügeln"      # Name so gespeichert, wie im Dialog angezeigt
    pg.click("#gfnames")
    expect(_dlg(pg).locator("#gfnone")).to_be_visible(timeout=T)                      # „… (gekürzt)“ an der Teiltour: kein Eintrag mehr
    _dlg(pg).locator("[data-log]").click()
    expect(pg.locator("#gflb .gflb")).to_have_count(1, timeout=T)
    assert GEK in pg.locator("#gflb b.gfnneu").all_inner_texts()
    pg.locator("#gflb [data-undo]").click()
    pg.locator(".uibox .uifoot button", has_text="Rückgängig machen").last.click()
    _msg(pg, "Alte Namen wiederhergestellt")
    n = pg.evaluate(NAMEN)
    assert n["teil"] == "Kurzer Lauf mit einem ziemlich langen Namen für das Handy" and n["voll"] == "Mittwochsrunde"
    assert not pg.errors, pg.errors
    pg.b_.close()


def test_handy_390_teiltour_zeile_ohne_seitwaerts_scrollen(pw, app):
    pg = _page(pw, app, width=390)
    pg.click("#gfnames")
    rows = _dlg(pg).locator(".gfnr")
    expect(rows).to_have_count(2, timeout=T)
    expect(rows.nth(1).locator("b")).to_have_text(GEK)
    box = _dlg(pg).bounding_box()
    assert box["x"] >= -1 and box["x"] + box["width"] <= 391
    assert pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
    assert pg.evaluate("() => [...document.querySelectorAll('.gfnr')].every(r => r.scrollWidth <= r.clientWidth + 1)")
    assert not pg.errors, pg.errors
    pg.b_.close()
