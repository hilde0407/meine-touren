"""3.111.0 – Ski Alpin, Erweiterungen der Tagesübersicht (Rechnung unter Node, Server mit Attrappe; kein echtes Netz):
(A) Namen und Pistenfarben aus OpenStreetMap: Zuordnung (js/75-ski-rechnung.js: ordneZu, osmAnwenden, pistenStufe, liftArtOsm) mit künstlichen OSM-Daten aus der Spur,
    Server GET /api/tours/<id>/ski-pisten (app/pisten.py) mit ersetztem Overpass-Aufruf: Zwischenspeicher, Ruhe nach Fehler, Rückfall, Prüfung des Ausschnitts, Aufräumen beim Löschen;
(B) Aufteilung, Kamerafahrt und Merkmalserkennung des Bild- und Video-Exports (js/78-ski-export.js, reine Teile);
(C) Rollen der Zeit (Piste, Lift, Warten, Pause, Aufstieg zu Fuß, Übriges) und Zeitleiste an künstlichen Tagen und (mit MT_SKI_GPX) an einem echten Skitag.
Echte OSM-Daten und echte Geräte sind hier nicht geprüft."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests import ski_fixture as F
from tests.test_core import fresh  # noqa: F401
from tests.test_ski_3108 import JS, ROOT, _node, node

EXPORT = ROOT / "app" / "static" / "js" / "78-ski-export.js"
CSS = ROOT / "app" / "static" / "style.css"


def _node_export(code):
    pre = f"const B = require({json.dumps(str(EXPORT))});"
    r = subprocess.run(["node", "-"], input=pre + code, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


# Hilfen im Node-Code: Wege aus der Spur bauen (Abfahrt i: Piste, Lift i: Seilbahn), seitlich versetzt
OSM_HILFE = """
const RAD = Math.PI / 180;
const verschiebe = (la, lo, m, kurs) => [la + (m * Math.cos(kurs * RAD)) / 111320, lo + (m * Math.sin(kurs * RAD)) / (111320 * Math.cos(la * RAD))];
const weg = (a, i0, i1, o) => { const g = []; for (let k = i0; k <= i1; k += (o.schritt || 3)) { const f = a.fixes[k]; g.push(verschiebe(f.lat, f.lon, o.m || 0, o.kurs !== undefined ? o.kurs : 340)); } return g; };
const piste = (a, s, tags, o) => Object.assign({k: 'piste', id: 1 + Math.floor(Math.random() * 1e6)}, tags, {g: weg(a, s.a, s.e, o || {m: 6})});
const lift = (a, s, tags, o) => Object.assign({k: 'lift', id: 1 + Math.floor(Math.random() * 1e6)}, tags, {g: weg(a, s.a, s.e, o || {m: 5})});
"""


def _osm(code, d=None, **kw):
    d = d or F.muster_tag(rausch_lage=1.5, rausch_hoehe=1.0)
    return _node(OSM_HILFE + "const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);" + code, d.gpx(), **kw)


# ---------------------------------------------------------------- (A) Zuordnung
@node
def test_pistenfarbe_aus_osm_begriffen():
    r = _node("process.stdout.write(JSON.stringify(['novice', 'green', 'grün', 'easy', 'blue', 'Blau', 'intermediate', 'red', 'rot', 'advanced', 'expert', 'schwarz', 'black', 'blue;red', 'freeride', '', null, 'bunt'].map(S.pistenStufe)));")
    assert r == [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 1, -1, -1, -1, -1]


@node
def test_liftart_aus_osm():
    r = _node("process.stdout.write(JSON.stringify(['chair_lift', 'gondola', 'cable_car', 'drag_lift', 't-bar', 'platter', 'magic_carpet', 'mixed_lift', 'funicular', 'pylon', 'station', 'zip_line', 'goods', null].map(S.liftArtOsm)));")
    assert r == ["sessel", "gondel", "seilbahn", "schlepp", "schlepp", "schlepp", "band", "kombi", "standseil", None, None, None, None, None]


@node
def test_abfahrt_und_lift_bekommen_ihren_namen_und_die_farbe():
    r = _osm("""
      const ways = a.abfahrten.map((s, i) => piste(a, s, {n: 'Piste ' + String.fromCharCode(65 + i), d: ['easy', 'intermediate', 'advanced'][i]}));
      a.lifte.forEach((s, i) => ways.push(lift(a, s, {n: 'Lift ' + (i + 1), a: ['gondola', 'chair_lift', 'cable_car'][i]})));
      const n = S.osmAnwenden(a, {ways});
      process.stdout.write(JSON.stringify({n, ab: a.abfahrten.map(s => s.osm && [s.osm.name, s.osm.stufe, +s.osm.abdeckung.toFixed(2)]), li: a.lifte.map(s => s.osm && [s.osm.name, s.osm.art]), g: a.liftGruppen.map(g => g.osm && g.osm.name)}));""")
    assert r["n"] == {"abfahrten": 3, "lifte": 3}
    assert [x[0] for x in r["ab"]] == ["Piste A", "Piste B", "Piste C"] and [x[1] for x in r["ab"]] == [1, 2, 3]
    assert all(x[2] >= 0.85 for x in r["ab"])
    assert r["li"] == [["Lift 1", "gondel"], ["Lift 2", "sessel"], ["Lift 3", "seilbahn"]] and r["g"] == ["Lift 1", "Lift 2", "Lift 3"]


@node
def test_kein_falschtreffer_parallele_quer_und_zu_wenig_deckung():
    r = _osm("""
      const s0 = a.abfahrten[0], s1 = a.abfahrten[1], s2 = a.abfahrten[2];
      const ways = [
        piste(a, s0, {n: 'zu weit weg', d: 'easy'}, {m: 80}),                                   // 80 m daneben: kein Treffer
        piste(a, s1, {n: 'quer', d: 'easy'}, {m: 4, kurs: 340}),                                   // wird unten gedreht
        piste(a, s2, {n: 'nur ein Stück', d: 'red'}),                                              // wird unten gekürzt
      ];
      ways[1].g = ways[1].g.map(q => [q[0], q[1]]);
      // quer: ein Weg, der die Abfahrt 2 rechtwinklig kreuzt (Richtung stimmt nicht)
      const f = a.fixes[(s1.a + s1.e) >> 1];
      ways[1].g = [verschiebe(f.lat, f.lon, -200, 70), verschiebe(f.lat, f.lon, 200, 70)];
      ways[2].g = ways[2].g.slice(0, Math.floor(ways[2].g.length * 0.3));                       // nur 30 % der Spur
      const n = S.osmAnwenden(a, {ways});
      process.stdout.write(JSON.stringify({n, ab: a.abfahrten.map(s => s.osm)}));""")
    assert r["n"]["abfahrten"] == 0 and r["ab"] == [None, None, None]


@node
def test_zwei_verschiedene_wege_auf_denselben_punkten_geben_keinen_namen():
    r = _osm("""
      const s = a.abfahrten[0];
      const ways = [piste(a, s, {n: 'Eins', d: 'easy'}, {m: 5}), piste(a, s, {n: 'Zwei', d: 'red'}, {m: 6})];
      S.osmAnwenden(a, {ways});
      // gleicher Name auf zwei Wegen (Stücke einer Piste) zählt zusammen
      const h = Math.floor((s.a + s.e) / 2);
      const stuecke = [Object.assign(piste(a, {a: s.a, e: h}, {n: 'Ganze Piste', d: 'easy'}), {}), Object.assign(piste(a, {a: h, e: s.e}, {n: 'Ganze Piste', d: 'easy'}), {})];
      const a2 = S.analyze(p.fixes); S.osmAnwenden(a2, {ways: stuecke});
      process.stdout.write(JSON.stringify({unklar: a.abfahrten[0].osm, stuecke: a2.abfahrten[0].osm && [a2.abfahrten[0].osm.name, a2.abfahrten[0].osm.namen.length]}));""")
    assert r["unklar"] is None and r["stuecke"] == ["Ganze Piste", 1]


@node
def test_eine_abfahrt_ueber_zwei_pisten_nennt_beide_in_der_reihenfolge():
    r = _osm("""
      const s = a.abfahrten[0], h = Math.floor((s.a + s.e) / 2);
      const ways = [piste(a, {a: s.a, e: h}, {n: 'Obere Piste', d: 'intermediate'}), piste(a, {a: h, e: s.e}, {n: 'Untere Piste', d: 'easy'})];
      S.osmAnwenden(a, {ways});
      const o = a.abfahrten[0].osm;
      process.stdout.write(JSON.stringify(o && {n: o.namen.map(x => x.name), name: o.name, abd: +o.abdeckung.toFixed(2)}));""")
    assert r and r["n"] == ["Obere Piste", "Untere Piste"] and r["abd"] >= 0.9


@node
def test_piste_nur_mit_nummer_oder_farbe_und_unbrauchbare_wege():
    r = _osm("""
      const s = a.abfahrten[0];
      const ways = [piste(a, s, {r: '12', d: 'blau'}), {k: 'piste', id: 5, g: [[47, 11], [47.001, 11.001]]}, {k: 'lift', id: 6, a: 'pylon', n: 'Stütze', g: [[47, 11], [47.001, 11.001]]}, {k: 'piste', id: 7, n: 'kaputt', g: [[47, 11]]}];
      S.osmAnwenden(a, {ways});
      const o = a.abfahrten[0].osm;
      const leer = S.ordneZu(a, null), kaputt = S.ordneZu(a, {ways: 5}), keine = S.ordneZu(a, {ways: []});
      process.stdout.write(JSON.stringify({o: o && [o.name, o.ref, o.stufe], leer: leer.n, kaputt: kaputt.n, keine: keine.n}));""")
    assert r["o"] == ["", "12", 1] and r["leer"] == r["kaputt"] == r["keine"] == {"abfahrten": 0, "lifte": 0}


@node
def test_osm_flaeche_und_zu_kurze_abfahrt():
    r = _osm("""
      const s = a.abfahrten[0];
      const ways = [piste(a, s, {n: 'Zu kurz?', d: 'easy'})];
      const r1 = S.ordneZu(a, {ways});
      process.stdout.write(JSON.stringify({ok: !!r1.abfahrten[0], schwelle: S.C.OSM_MIN_WEG_M}));""")
    assert r["ok"] is True and r["schwelle"] == 120


@node
def test_zuordnung_am_grossen_tag_ist_schnell():
    d, g = F.grober_tag()
    r = _node(OSM_HILFE + """
      const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      const ways = [];
      a.abfahrten.forEach((s, i) => ways.push(piste(a, s, {n: 'P' + (i % 3), d: 'easy'}, {m: 7})));
      for (let k = 0; k < 400; k++) ways.push({k: 'piste', id: 9000 + k, n: 'Rauschen ' + k, d: 'red', g: [[47.2 + k * 1e-4, 11.2], [47.2 + k * 1e-4, 11.21]]});
      const t0 = Date.now(); const n = S.osmAnwenden(a, {ways}); const ms = Date.now() - t0;
      process.stdout.write(JSON.stringify({n, ms, ab: a.abfahrten.length}));""", F.gpx(g))
    assert r["ms"] < 3000 and r["n"]["abfahrten"] >= 1


# ---------------------------------------------------------------- Server
@pytest.fixture(autouse=True)
def _ruhe_zuruecksetzen():
    from app import pisten
    pisten._AUS[0] = 0
    yield
    pisten._AUS[0] = 0


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _ski_tour(tid="sk1", sport="skialpin"):
    from app import db
    db.execute("INSERT INTO tours(id,name,sport,start_ts,end_ts,dist_m,dur_s,up_m,down_m,lat,lng,status,source) VALUES(?,?,?,?,?,9000,2400,900,900,47.0,11.0,'t','local')", (tid, "Skitag", sport, 1800000000, 1800002400))


def _elemente():
    def geom(la0, lo0, n=4, d=1e-4):
        return [{"lat": la0 + i * d, "lon": lo0 + i * d} for i in range(n)]
    return [
        {"type": "way", "id": 1, "tags": {"piste:type": "downhill", "piste:name": "Idalp-Abfahrt", "piste:ref": "9", "piste:difficulty": "easy"}, "geometry": geom(47.0, 11.0)},
        {"type": "way", "id": 2, "tags": {"piste:type": "downhill", "name": "Name nur", "piste:difficulty": "advanced"}, "geometry": geom(47.01, 11.0)},
        {"type": "way", "id": 3, "tags": {"piste:type": "downhill", "piste:name": "Flaeche", "area": "yes"}, "geometry": geom(47.02, 11.0)},
        {"type": "way", "id": 4, "tags": {"piste:type": "downhill", "piste:name": "Ring"}, "geometry": geom(47.03, 11.0) + [{"lat": 47.03, "lon": 11.0}]},
        {"type": "way", "id": 5, "tags": {"aerialway": "gondola", "name": "Silvretta-Bahn"}, "geometry": geom(47.0, 11.01)},
        {"type": "way", "id": 6, "tags": {"aerialway": "chair_lift", "ref": "L3"}, "geometry": geom(47.0, 11.02)},
        {"type": "node", "id": 7, "tags": {"aerialway": "pylon"}, "lat": 47.0, "lon": 11.0},
        {"type": "way", "id": 8, "tags": {"piste:type": "downhill"}, "geometry": [{"lat": 47.0, "lon": 11.0}]},
    ]


def test_server_reduziert_overpass_auf_wege(fresh):
    from app import pisten
    w = pisten.reduziere(_elemente())
    ids = [x["id"] for x in w]
    assert ids == [1, 2, 5, 6]                                  # Fläche, Ring, Stütze (Knoten) und Ein-Punkt-Weg fallen weg
    assert w[0] == {"k": "piste", "id": 1, "g": [[47.0, 11.0], [47.0001, 11.0001], [47.0002, 11.0002], [47.0003, 11.0003]], "n": "Idalp-Abfahrt", "r": "9", "d": "easy"}
    assert w[2]["k"] == "lift" and w[2]["a"] == "gondola" and w[2]["n"] == "Silvretta-Bahn" and "d" not in w[2]
    assert "Overpass" not in pisten.anfrage(47, 11, 47.1, 11.1) and 'piste:type"="downhill"' in pisten.anfrage(47, 11, 47.1, 11.1) and "gondola" in pisten.anfrage(47, 11, 47.1, 11.1)


def test_server_holt_einmal_und_liefert_dann_gespeichertes(fresh, monkeypatch):
    from app import db, pisten
    _ski_tour()
    n = {"c": 0}

    def ov(q, timeout=20):
        n["c"] += 1
        return _elemente()
    monkeypatch.setattr(pisten, "_overpass", ov)
    pisten._AUS[0] = 0
    c = _client()
    q = "/api/tours/sk1/ski-pisten?s=46.99&w=10.98&n=47.05&e=11.05"
    r = c.get(q)
    j = r.json()
    assert r.status_code == 200 and n["c"] == 1 and j["gespeichert"] is False and j["quelle"] == "OpenStreetMap" and j["lizenz"] == "ODbL" and len(j["ways"]) == 4 and j["bbox"] == [46.99, 10.98, 47.05, 11.05]
    assert db.one("SELECT COUNT(*) n FROM tour_pisten")["n"] == 1
    r2 = c.get(q).json()                                        # gleicher Ausschnitt: aus der Datenbank, kein neuer Abruf
    assert n["c"] == 1 and r2["gespeichert"] is True and r2["ways"] == j["ways"]
    r3 = c.get("/api/tours/sk1/ski-pisten?s=46.995&w=10.99&n=47.04&e=11.04").json()   # kleinerer Ausschnitt: auch aus der Datenbank
    assert n["c"] == 1 and r3["gespeichert"] is True
    r4 = c.get(q + "&neu=1").json()                             # ausdrücklich neu laden
    assert n["c"] == 2 and r4["gespeichert"] is False
    r5 = c.get("/api/tours/sk1/ski-pisten?s=46.9&w=10.9&n=47.1&e=11.1").json()      # größerer Ausschnitt: neu
    assert n["c"] == 3 and r5["gespeichert"] is False


def test_server_fehler_rueckfall_ruhe_und_keine_dauerschleife(fresh, monkeypatch):
    from app import pisten
    _ski_tour()
    n = {"c": 0, "fehler": True}

    def ov(q, timeout=20):
        n["c"] += 1
        if n["fehler"]:
            raise RuntimeError("Overpass: HTTP 504")
        return _elemente()
    monkeypatch.setattr(pisten, "_overpass", ov)
    pisten._AUS[0] = 0
    c = _client()
    q = "/api/tours/sk1/ski-pisten?s=46.99&w=10.98&n=47.05&e=11.05"
    r = c.get(q)
    assert r.status_code == 502 and "Overpass: HTTP 504" in r.json()["detail"] and n["c"] == 1     # kein Zwischenspeicher: 502, die Seite fällt still zurück
    assert c.get(q).status_code == 502 and n["c"] == 1                                             # Ruhe: kein zweiter Abruf
    pisten._AUS[0] = 0
    n["fehler"] = False
    assert c.get(q).status_code == 200 and n["c"] == 2
    n["fehler"] = True
    pisten._AUS[0] = 0
    r = c.get(q + "&neu=1")                                                                         # Neu laden scheitert: das Gespeicherte bleibt
    assert r.status_code == 200 and r.json()["gespeichert"] is True and len(r.json()["ways"]) == 4


def test_server_prueft_ausschnitt_sportart_und_tour(fresh, monkeypatch):
    from app import pisten
    _ski_tour()
    _ski_tour("wa", "hike")
    monkeypatch.setattr(pisten, "_overpass", lambda q, timeout=20: [])
    c = _client()
    ok = "s=46.99&w=10.98&n=47.05&e=11.05"
    assert c.get(f"/api/tours/gibtsnicht/ski-pisten?{ok}").status_code == 404
    assert c.get(f"/api/tours/wa/ski-pisten?{ok}").status_code == 400
    assert c.get("/api/tours/sk1/ski-pisten?s=47.05&w=10.98&n=46.99&e=11.05").status_code == 400          # Süd über Nord
    assert c.get("/api/tours/sk1/ski-pisten?s=40&w=10&n=47&e=11").status_code == 400                       # viel zu groß
    assert c.get("/api/tours/sk1/ski-pisten?s=95&w=10&n=96&e=11").status_code == 400
    assert c.get("/api/tours/sk1/ski-pisten?s=a&w=10&n=47&e=11").status_code == 422
    assert c.get(f"/api/tours/sk1/ski-pisten?{ok}").json()["ways"] == []                                    # leeres Ergebnis ist gültig


def test_server_ohne_internet_einstellung_holt_nichts(fresh, monkeypatch):
    from app import config, pisten
    _ski_tour()
    monkeypatch.setattr(config, "TILE_FETCH", False)
    monkeypatch.setattr(pisten, "_overpass", lambda q, timeout=20: pytest.fail("kein Abruf erlaubt"))
    pisten._AUS[0] = 0
    assert _client().get("/api/tours/sk1/ski-pisten?s=46.99&w=10.98&n=47.05&e=11.05").status_code == 502


def test_server_tour_loeschen_raeumt_die_pisten_auf(fresh, monkeypatch):
    from app import db, pisten, tracks
    _ski_tour()
    monkeypatch.setattr(pisten, "_overpass", lambda q, timeout=20: _elemente())
    pisten._AUS[0] = 0
    _client().get("/api/tours/sk1/ski-pisten?s=46.99&w=10.98&n=47.05&e=11.05")
    assert db.one("SELECT COUNT(*) n FROM tour_pisten")["n"] == 1
    tracks.delete_local("sk1")
    assert db.one("SELECT COUNT(*) n FROM tour_pisten")["n"] == 0


def test_overpass_wird_nur_mit_rechteck_gefragt():
    """Datenschutz: in der Anfrage steht nur das Rechteck, nichts über Tour, Name oder Zeit."""
    from app import pisten
    q = pisten.anfrage(46.99, 10.98, 47.05, 11.05)
    assert re.fullmatch(r'\[out:json\]\[timeout:60\];\(way\["piste:type"="downhill"\]\([\d.,]+\);way\["aerialway"~"[^"]+"\]\([\d.,]+\);\);out tags geom \d+;', q)


# ---------------------------------------------------------------- (B) Bild und Video: reine Teile
@node
def test_bildformate_und_aufteilung():
    r = _node_export("""
      const out = {};
      for (const id of ['hoch', 'quadrat']) {
        const L = B.layout(id), f = L.format;
        const rects = {kopf: L.kopf, buehne: L.buehne, legende: L.legende, zeitBalken: L.zeitBalken, zeitLegende: L.zeitLegende, fuss: L.fuss};
        L.kacheln.forEach((k, i) => rects['k' + i] = k);
        const inside = Object.values(rects).every(r => r.x >= 0 && r.y >= 0 && r.x + r.w <= f.w && r.y + r.h <= f.h);
        const names = Object.keys(rects), ueber = [];
        for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) {
          const a = rects[names[i]], b = rects[names[j]];
          if (a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h) ueber.push(names[i] + '/' + names[j]);
        }
        out[id] = {w: f.w, h: f.h, inside, ueber, kacheln: L.kacheln.length, buehne: [L.buehne.w, L.buehne.h]};
      }
      process.stdout.write(JSON.stringify(out));""")
    assert r["hoch"]["w"] == 1080 and r["hoch"]["h"] == 1350 and r["quadrat"]["w"] == 1080 and r["quadrat"]["h"] == 1080
    for k in ("hoch", "quadrat"):
        assert r[k]["inside"] is True and r[k]["ueber"] == [] and r[k]["kacheln"] == 6, r[k]


@node
def test_bild_passt_ohne_verzerrung_und_kuerzt_texte():
    r = _node_export("""
      const a = B.passe(400, 400, {x: 48, y: 176, w: 984, h: 660}), b = B.passe(1600, 1000, {x: 0, y: 0, w: 984, h: 660}), c = B.passe(0, 0, {x: 1, y: 2, w: 3, h: 4});
      const mess = t => t.length * 10;
      process.stdout.write(JSON.stringify({a, b, c, k1: B.kuerze(mess, 'kurz', 100), k2: B.kuerze(mess, 'Ein sehr langer Titel vom Skitag', 100), k3: B.kuerze(mess, 'X', 5), k4: B.kuerze(mess, null, 50)}));""")
    assert r["a"]["w"] == r["a"]["h"] == 660 and r["a"]["x"] == 48 + (984 - 660) / 2 and r["a"]["y"] == 176
    assert abs(r["b"]["w"] / r["b"]["h"] - 1.6) < 1e-9 and r["b"]["w"] <= 984 and r["b"]["h"] <= 660
    assert r["c"] == {"x": 1, "y": 2, "w": 3, "h": 4}
    assert r["k1"] == "kurz" and r["k2"].endswith("…") and len(r["k2"]) <= 10 and r["k3"] == "…" and r["k4"] == ""


@node
def test_kamerafahrt_ist_rein_stetig_und_schliesst_sich():
    r = _node_export("""
      const v0 = {yaw: 0.6, pitch: 0.85, zoom: 3, x: 10, y: 20, z: 30};
      const ps = []; for (let i = 0; i <= 200; i++) ps.push(B.kamera(i / 200, v0));
      const sprung = Math.max(...ps.slice(1).map((c, i) => Math.max(Math.abs(c.yaw - ps[i].yaw), Math.abs(c.pitch - ps[i].pitch) * 4, Math.abs(c.zoom - ps[i].zoom) / 3)));
      process.stdout.write(JSON.stringify({a: ps[0], e: ps[200], m: ps[100], zmax: Math.max(...ps.map(c => c.zoom)), sprung, glei: JSON.stringify(B.kamera(0.37, v0)) === JSON.stringify(B.kamera(0.37, v0)), unten: B.kamera(-1, v0).yaw === v0.yaw, oben: Math.abs(B.kamera(9, v0).yaw - (v0.yaw + 2 * Math.PI)) < 1e-9}));""")
    assert r["a"]["yaw"] == pytest.approx(0.6) and r["a"]["zoom"] == pytest.approx(3) and r["a"]["pitch"] == pytest.approx(0.85)
    assert r["e"]["zoom"] == pytest.approx(3) and r["e"]["yaw"] == pytest.approx(0.6 + 2 * 3.141592653589793) and r["e"]["x"] == 10 and r["e"]["z"] == 30      # Ende = Anfang (volle Runde)
    assert 3 < r["zmax"] <= 3 * 1.45 + 1e-9 and r["sprung"] < 0.08 and r["glei"] and r["unten"] and r["oben"]


@node
def test_video_merkmalserkennung():
    r = _node_export("""
      const mk = (ok) => ({MediaRecorder: {isTypeSupported: t => ok.includes(t)}, HTMLCanvasElement: {prototype: {captureStream() {}}}});
      process.stdout.write(JSON.stringify({
        mp4: B.videoMime(mk(['video/mp4;codecs=avc1.42E01E', 'video/webm'])), webm: B.videoMime(mk(['video/webm'])), vp9: B.videoMime(mk(['video/webm;codecs=vp9', 'video/webm'])),
        nix: B.videoMime(mk([])), ohneMR: B.videoMime({}), ohneStream: B.videoMime({MediaRecorder: {isTypeSupported: () => true}, HTMLCanvasElement: {prototype: {}}}), null_: B.videoMime(null),
        wirft: B.videoMime({MediaRecorder: {isTypeSupported() { throw new Error('x'); }}, HTMLCanvasElement: {prototype: {captureStream() {}}}})}));""")
    assert r == {"mp4": "video/mp4;codecs=avc1.42E01E", "webm": "video/webm", "vp9": "video/webm;codecs=vp9", "nix": None, "ohneMR": None, "ohneStream": None, "null_": None, "wirft": None}


def test_zeitfarben_stimmen_mit_dem_stylesheet():
    css = CSS.read_text(encoding="utf-8")
    js = EXPORT.read_text(encoding="utf-8")
    zf = dict(re.findall(r"(\w+): \"(#[0-9a-f]{6})\"", re.search(r"ZEITFARBEN = \{([^}]*)\}", js).group(1)))
    assert set(zf) == {"piste", "lift", "warten", "pause", "aufstieg", "sonst"}
    for k, c in zf.items():
        assert f".skiz-{k}{{--c:{c}}}" in css.replace(" ", ""), k


# ---------------------------------------------------------------- (C) Rollen der Zeit
def _zeit(d):
    return _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      process.stdout.write(JSON.stringify({z: a.summary.zeit, leiste: a.zeitleiste, lifte: a.lifte.length, auf: a.aufstiege.length, aufM: a.summary.aufstiegM, ab: a.abfahrten.length, wn: a.summary.wartenAnzahl,
        dauer: (a.t[a.endeIdx] - a.t[a.startIdx]) / 1000, kinds: a.abschnitte.map(s => [s.kind, s.rolle, Math.round(s.dauerS)])}));""", d.gpx())


def _tag():
    """Piste, Warten (5 min an der Talstation vor dem Lift), Lift, Pause (7 min oben, danach eine Abfahrt), Aufstieg zu Fuß, Abfahrt, Pause ohne Aufzeichnung (15 min Lücke), Lift nach Lücke von 3 min."""
    d = F.Tag(rausch_lage=1.0, rausch_hoehe=0.8, seed=2)
    d.stand(30)
    d.abfahrt(1500, 22, 10.0)
    d.stand(10)
    d.stand(300)                                  # Warten: Stillstand am Fuß der Abfahrt, gleich daneben beginnt der Lift
    d.lift(1400, 350, 4.5)
    d.stand(420)                                  # Pause oben (7 min, nicht vor einem Lift)
    d.abfahrt(1500, 24, 10.0)
    d.bewege(900, -35, 1.1)                       # Aufstieg zu Fuß: 315 m in rund 14 min
    d.stand(20)
    d.abfahrt(1200, 25, 9.0)
    d.luecke(900, laenge=0, dalt=0)               # 15 min ohne Punkte
    d.stand(30)
    d.lift(1400, 350, 4.5)
    d.luecke(180, laenge=1500, dalt=400)          # Seilbahn im Tunnel ohne Empfang (3 min, Höhengewinn): Lift
    d.stand(30)
    return d


@node
def test_rollen_der_zeit_am_kuenstlichen_tag():
    r = _zeit(_tag())
    z = r["z"]
    assert z["gesamt"] == pytest.approx(r["dauer"], abs=1)
    assert sum(z[k] for k in ("piste", "lift", "warten", "pause", "aufstieg", "sonst")) == pytest.approx(z["gesamt"], abs=1)
    assert r["ab"] == 3 and r["auf"] == 1 and r["aufM"] == pytest.approx(315, abs=25)
    assert z["aufstieg"] == pytest.approx(900 / 1.1, rel=0.1)                           # etwa 14 min
    assert 280 <= z["warten"] <= 360 and r["wn"] >= 1                                    # 5 min Stillstand vor dem Lift (+ Zwischenstück)
    assert z["pause"] >= 420 + 900 - 60 and z["pauseOhneAufzeichnung"] == pytest.approx(900, abs=5)     # 7 min oben + Lücke von 15 min
    assert r["lifte"] == 2                                                                # Aufstieg zu Fuß ist kein Lift; die Lücke von 3 min mit Höhengewinn bleibt ein Lift
    assert z["lift"] >= 180 + 250 and z["piste"] > 0
    # Zeitleiste: lückenlos, in der Reihenfolge, deckt den aktiven Zeitraum
    L = r["leiste"]
    assert all(b["t0"] == pytest.approx(a["t1"], abs=1) for a, b in zip(L, L[1:]))
    assert sum((x["t1"] - x["t0"]) / 1000 for x in L) == pytest.approx(z["gesamt"], abs=1)
    rollen = [x["rolle"] for x in L]
    assert rollen.index("warten") < rollen.index("lift") < rollen.index("pause") < rollen.index("aufstieg")


@node
def test_lange_luecke_ist_pause_kurze_mit_hoehengewinn_ist_lift():
    d = F.Tag()
    d.stand(40)
    d.lift(1000, 250, 4.0)
    d.stand(20)
    d.luecke(900, laenge=800, dalt=300)           # 15 min ohne Punkte, 300 m höher: kein Lift
    d.stand(20)
    d.abfahrt(1500, 25, 9.0)
    d.stand(20)
    d.luecke(240, laenge=1500, dalt=350)          # 4 min, 350 m höher: Seilbahn
    d.stand(20)
    r = _zeit(d)
    assert r["lifte"] == 2 and r["z"]["pauseOhneAufzeichnung"] == pytest.approx(900, abs=5)
    assert r["z"]["pause"] >= 880


@node
def test_warten_nur_nahe_der_talstation_und_bis_10_minuten():
    d = F.Tag()
    d.stand(20)
    d.abfahrt(1200, 22, 9.0)
    d.bewege(300, 0, 1.3)                         # zu Fuß zum Lift, 300 m: weiter als WARTEN_M
    d.stand(240)                                  # Stillstand dort: Pause (4 min, weit von der Talstation des nächsten Lifts?)
    d.lift(1000, 250, 4.0)
    d.abfahrt(1200, 22, 9.0)
    d.stand(1500)                                 # 25 min direkt vor dem Lift: länger als WARTEN_MAX_S, also Pause
    d.lift(1000, 250, 4.0)
    d.stand(20)
    r = _zeit(d)
    ks = [(k, ro, s) for k, ro, s in r["kinds"] if k == "S"]
    assert any(ro == "pause" and s >= 1400 for _, ro, s in ks), ks
    assert r["z"]["warten"] <= 700, r["z"]


@node
def test_aufstieg_zu_fuss_ist_kein_lift_und_ein_schlepplift_bleibt_lift():
    d = F.Tag()
    d.stand(20)
    d.bewege(1500, -30, 1.2)                      # Fellaufstieg: 450 m in 21 min
    d.stand(120)
    d.abfahrt(1800, 25, 10.0)
    d.stand(30)
    d.lift(700, 120, 2.6)                         # kurzer Schlepplift
    d.stand(20)
    r = _zeit(d)
    assert r["auf"] == 1 and r["lifte"] == 1 and r["ab"] == 1
    assert r["z"]["aufstieg"] == pytest.approx(1500 / 1.2, rel=0.1) and r["aufM"] == pytest.approx(450, abs=40)


@node
def test_rollen_ohne_lift_und_aufstieg_bleiben_sauber():
    d = F.Tag()
    d.stand(30)
    d.abfahrt(1200, 22, 9.0)
    d.stand(30)
    r = _zeit(d)
    assert r["z"]["lift"] == 0 and r["z"]["aufstieg"] == 0 and r["z"]["warten"] == 0 and r["z"]["piste"] > 0 and r["wn"] == 0
    assert sum(r["z"][k] for k in ("piste", "lift", "warten", "pause", "aufstieg", "sonst")) == pytest.approx(r["z"]["gesamt"], abs=1)


@node
def test_echter_skitag_zeitverteilung_plausibel():
    pfad = os.environ.get("MT_SKI_GPX") or "/home/claude/testdaten/ischgl-ski-2026-01-16.gpx"
    if not Path(pfad).exists():
        pytest.skip("kein echter Skitag (MT_SKI_GPX)")
    r = _node("""const p = S.parseGpx(GPX); const a = S.analyze(p.fixes);
      process.stdout.write(JSON.stringify({z: a.summary.zeit, lifte: a.lifte.length, gruppen: a.liftGruppen.length, ab: a.abfahrten.length, auf: a.aufstiege.length, wn: a.summary.wartenAnzahl, dauer: (a.t[a.endeIdx] - a.t[a.startIdx]) / 1000}));""", Path(pfad).read_text(encoding="utf-8"))
    z = r["z"]
    print("Ischgl-Zeit (min):", {k: round(v / 60, 1) for k, v in z.items()}, "Lifte", r["lifte"], "Abfahrten", r["ab"], "gewartet an", r["wn"])
    assert z["gesamt"] == pytest.approx(r["dauer"], abs=1)
    assert sum(z[k] for k in ("piste", "lift", "warten", "pause", "aufstieg", "sonst")) == pytest.approx(z["gesamt"], abs=1)
    assert 60 * 60 <= z["piste"] <= 3 * 3600 and 40 * 60 <= z["lift"] <= 2 * 3600          # ein langer Skitag: gut 1,5 h auf der Piste, gut 1 h im Lift
    assert z["pauseOhneAufzeichnung"] == pytest.approx(6727, abs=120)                       # die Mittagslücke ohne Aufzeichnung (11:00 bis 12:52)
    assert 5 * 60 <= z["warten"] <= 40 * 60 and z["aufstieg"] == 0
