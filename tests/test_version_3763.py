"""3.76.3 – Versionsstellen, Versionsnotizen und der Wanderführer-Abgleich (_guide_match)."""
import json
import time
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from app import db, routes

ROOT = Path(__file__).resolve().parent.parent


def test_version_3763():
    from app import config
    assert config.VERSION.startswith("3.76.3 · Meine Touren")
    assert 'SL_APPV = "3.76.3"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v175"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.76.3.md").read_text(encoding="utf-8").startswith("# 3.76.3")
    assert "3.76.3" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "Version 3.76.3" in (ROOT / "docs" / "HANDBUCH.md").read_text(encoding="utf-8")


def test_guide_match_zwei_buchtouren_zwei_touren():
    """Eine eigene Tour liegt auf Buchtour 1, die andere weit weg: nur Buchtour 1 gilt als gewandert, mit der richtigen Tour."""
    from app import more
    line1 = [[round(47.5 + j * 0.0005, 5), round(11.0 + j * 0.0004, 5)] for j in range(60)]
    line2 = [[round(46.0 + j * 0.0005, 5), round(12.5 + j * 0.0004, 5)] for j in range(60)]
    for title, line in (("1 Tour A", line1), ("2 Tour B", line2)):
        db.execute("INSERT INTO guide_tours(book,title,pts,km,up) VALUES(?,?,?,?,?)", ("Rother Testgebirge", title, json.dumps(line), 3.0, 200))
    ids = [r["id"] for r in db.query("SELECT id FROM guide_tours ORDER BY id")]
    now = int(time.time())
    for tid, lat, lon, off in (("auf", 47.5, 11.0, 0), ("weit", 48.9, 9.0, 1)):
        db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,status) VALUES(?,?,?,?,?,?,?,?)", (tid, tid, "hike", now - off * 86400, now - off * 86400 + 3600, 3000, 3600, "x"))
        routes.store(tid, [(lat + j * 0.0005, lon + j * 0.0004, 500, j) for j in range(60)])
    m = more._guide_match()
    assert m[ids[0]][0][0] == "auf" and m[ids[0]][1] == line1[0]
    assert m[ids[1]][0] is None and m[ids[1]][1] == line2[0]
