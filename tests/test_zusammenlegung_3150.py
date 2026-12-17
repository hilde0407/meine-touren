"""3.115.0 „Bausteine zusammengelegt“ – Migration alter gespeicherter Ansichten (Fixtures mit den alten Kennungen tempo, steigung, miniprofil, vergleich, heutevor, wiederentdecken):
beim Speichern, beim Öffnen der Datenbank (auch aus einer Sicherung), in Export-Dateien und Ansichtscodes, mehrfach aufrufbar, Einstellungen bleiben (Titel, Breite, Gruppen), die Oberflächen-Tabelle
(SL_ALIAS) gleicht der des Servers. Dazu Quelltextprüfungen der übrigen Entscheidungen (Ø Tempo, Höchster Punkt, Rückfrage beim Leeren, Menü „Ansehen“, Zustand ohne Strecken-Zahl, Namen). Nur erfundene Testdaten."""
import base64
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402
from app import baustein_umzug as umzug, db  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app" / "static" / "js"

# gespeicherte Ansicht (Behälter, Format 2) einer Tourseite, wie sie vor 3.115.0 auf dem Server lag
ALT_TOUR = [
    {"id": "wa", "type": "tempo", "cfg": {}}, {"id": "wb", "type": "steigung", "cfg": {}}, {"id": "wc", "type": "miniprofil", "cfg": {}},
    {"id": "wd", "type": "vergleich", "cfg": {}}, {"id": "we", "type": "jahresrang", "cfg": {"metric": "up", "scope": "sport"}}, {"id": "wf", "type": "kennzahlen", "cfg": {"values": ["km", "pace"]}},
]
NEU_TOUR = {
    "wa": ("steigtempo", {"ansicht": "tempo"}), "wb": ("steigtempo", {"ansicht": "verteilung"}), "wc": ("steigtempo", {"ansicht": "profil"}), "wd": ("jahresrang", {"bezug": "strecke"}),
    "we": ("jahresrang", {"metric": "up", "scope": "sport"}), "wf": ("kennzahlen", {"values": ["km", "pace"]}),
}
ALT_DASH = [{"id": "h1", "type": "heutevor", "cfg": {}}, {"id": "h2", "type": "wiederentdecken", "cfg": {"title": "Mein Zufall"}}, {"id": "h3", "type": "vorjahr", "cfg": {"n": 3}}]
NEU_DASH = {"h1": ("vorjahr", {"quelle": "heute"}), "h2": ("vorjahr", {"quelle": "zufall", "title": "Mein Zufall"}), "h3": ("vorjahr", {"n": 3})}


def client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _box(widgets, **lay):
    return {"v": 2, "views": [{"id": "standard", "name": "Standard", "layout": {"widgets": widgets, **lay}}, {"id": "vzwei", "name": "Zweite", "layout": {"widgets": widgets[:1]}}], "active": "standard", "rules": {}}


def _check(lay, neu):
    by = {w["id"]: w for w in lay["widgets"]}
    for i, (t, c) in neu.items():
        assert by[i]["type"] == t and by[i]["cfg"] == c, (i, by[i])
    assert not set(umzug.ALT) & {w["type"] for w in lay["widgets"]}


def test_speichern_bildet_alte_kennungen_ab_und_behaelt_breite_und_gruppen():
    with client() as c:
        r = c.put("/api/layout/tour-haupt", json={"order": ["wa", "wd"], "widgets": ALT_TOUR, "w": {"wa": "voll"}, "groups": [{"id": "grpaa", "title": "Steigung", "ids": ["wa", "wb"]}]})
        assert r.status_code == 200, r.text
        lay = c.get("/api/layout/tour-haupt").json()["layout"]
        _check(lay, NEU_TOUR)
        assert lay["order"] == ["wa", "wd"] and lay["w"] == {"wa": "voll"} and lay["groups"][0]["ids"] == ["wa", "wb"]
        assert c.put("/api/layout/uebersicht", json={"widgets": ALT_DASH}).status_code == 200
        _check(c.get("/api/layout/uebersicht").json()["layout"], NEU_DASH)
        assert c.put("/api/layout/statistik", json={"widgets": ALT_DASH[:2]}).status_code == 200          # früher auch dort erlaubt (heutevor, wiederentdecken)
        assert c.put("/api/layout/tour-haupt", json={"widgets": [ALT_DASH[0]]}).status_code == 200


def test_neue_auswahlen_streng_geprueft():
    with client() as c:
        for typ, cfg in (("steigtempo", {"ansicht": "profil"}), ("jahresrang", {"bezug": "strecke"}), ("vorjahr", {"quelle": "zufall"})):
            assert c.put("/api/layout/tour-haupt", json={"widgets": [{"id": "x", "type": typ, "cfg": cfg}]}).status_code == 200, typ
        for typ, cfg in (("steigtempo", {"ansicht": "x"}), ("jahresrang", {"bezug": 3}), ("vorjahr", {"quelle": "morgen"})):
            assert c.put("/api/layout/tour-haupt", json={"widgets": [{"id": "x", "type": typ, "cfg": cfg}]}).status_code == 400, typ
        assert c.put("/api/layout/reise", json={"widgets": [{"id": "x", "type": "vorjahr", "cfg": {}}]}).status_code == 400
        assert c.put("/api/layout/uebersicht", json={"widgets": [{"id": "x", "type": "steigtempo", "cfg": {}}]}).status_code == 400          # braucht eine Tour


def test_umzug_beim_oeffnen_der_datenbank_auch_nach_wiederherstellung():
    db.execute("INSERT INTO user_layout(page_key,json,ts) VALUES('tour-haupt',?,1)", (json.dumps(_box(ALT_TOUR)),))
    db.execute("INSERT INTO user_layout(page_key,json,ts) VALUES('uebersicht',?,1)", (json.dumps({"widgets": ALT_DASH}),))                # altes Format ohne Behälter
    db.execute("INSERT INTO user_layout(page_key,json,ts) VALUES('karte',?,1)", (json.dumps({"order": ["a"]}),))
    path = db.pfad()
    db.close_all()
    db.init()                                                                                # Öffnen einer (wiederhergestellten) Datenbank
    row = db.one("SELECT json,ts FROM user_layout WHERE page_key='tour-haupt'")
    box = json.loads(row["json"])
    _check(box["views"][0]["layout"], NEU_TOUR)
    assert [w["type"] for w in box["views"][1]["layout"]["widgets"]] == ["steigtempo"] and row["ts"] > 1             # auch die zweite Ansicht
    _check(json.loads(db.one("SELECT json FROM user_layout WHERE page_key='uebersicht'")["json"]), NEU_DASH)
    assert db.one("SELECT ts FROM user_layout WHERE page_key='karte'")["ts"] == 1
    with sqlite3.connect(str(path)) as con:
        con.row_factory = sqlite3.Row
        assert umzug.migrate_rows(con) == 0                                                  # mehrfach aufrufbar: nichts mehr zu tun


def test_export_datei_und_ansichtscode_mit_alten_kennungen():
    doc = {"format": "meine-touren-ansicht", "format_version": 1, "app_version": "3.114.0", "page": "tour", "name": "Alt", "exported": "2026-12-01T10:00:00Z",
           "layouts": {"tour-haupt": {"widgets": ALT_TOUR}, "tour-auswertung": {}}}
    with client() as c:
        r = c.post("/api/layout/check", json=doc).json()
        assert r["ok"] is True, r
        _check(r["layouts"]["tour-haupt"], NEU_TOUR)
        assert r["stats"]["tour-haupt"]["types"] == ["jahresrang", "kennzahlen", "steigtempo"]
        code = "MTA1." + base64.urlsafe_b64encode(json.dumps(doc).encode()).decode().rstrip("=")
        r2 = c.post("/api/layout/code", json={"code": code}).json()
        assert r2["ok"] is True and r2["layouts"]["tour-haupt"]["widgets"][0]["type"] == "steigtempo", r2


def test_alias_tabelle_im_browser_gleicht_dem_server():
    js = (JS / "49-seitenlayout.js").read_text(encoding="utf-8")
    for alt, (neu, fest) in umzug.ZUSAMMEN.items():
        m = re.search(rf'^\s+{alt}: c => \["{neu}", \{{\.\.\.slPick\(c, \["title"\]\), (\w+): "(\w+)"\}}\],', js, re.M)
        assert m and fest == {m.group(1): m.group(2)}, alt
    for alt in umzug.ZUSAMMEN:
        assert alt in umzug.ALT


def test_alte_kennungen_sind_im_katalog_weg_neue_da():
    for k in ("steigtempo", "Steigung und Tempo", "Frühere Touren", '"Rang"'):
        assert k in "".join((JS / f).read_text(encoding="utf-8") for f in ("51-bausteine-tour.js", "60-bausteine-erinnerungen.js")), k


def test_entscheidungen_im_quelltext():
    alle = "".join(f.read_text(encoding="utf-8") for f in JS.glob("*.js") if "i18n" not in f.name)
    for alt in ("Tempo im Schnitt", "Geschwindigkeit Ø", "Max. Höhe", "Durchschnittstempo\"", "Ø-Tempo", "Neueste Touren", "Sportarten-Verteilung", "Reise-Kennzahlen\"", "Platz auf dieser Strecke", "Spaß und Eigenes"):
        assert alt not in alle, alt
    assert alle.count("Ø Tempo") >= 8
    pl = (JS / "27-planung.js").read_text(encoding="utf-8")
    assert 'title: "Alle Punkte entfernen?"' in pl and 'ok: "Entfernen"' in pl and "danger: true" in pl[pl.index("Alle Punkte entfernen?"):][:400]
    menu = (JS / "34-tourmenue.js").read_text(encoding="utf-8")
    pos = [menu.index(f'"{n}"') for n in ("gsego", "skigo", "wago", "e3d", "storybtn", "esheet")]
    assert pos == sorted(pos)
    assert "gs3dl" not in alle and "Ski: Abfahrten ansehen ›" in alle
    assert 'add("Touren ohne gespeicherte Strecke"' not in (ROOT / "app" / "health.py").read_text(encoding="utf-8")


def test_version_3150():
    from app import config
    assert config.VERSION.startswith("3.120.0 · Meine Touren")
    assert 'SL_APPV = "3.120.0"' in (JS / "54-ansichten.js").read_text(encoding="utf-8")
