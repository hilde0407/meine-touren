"""3.101.0 – Wanderführer: Beschreibung (Text) und Bilder je Buchtour.
Import aus der ZIP (Beschreibung.txt, Titelbild.jpg und weitere Bilder je Tourordner, 00-Übersicht.txt als Buchtext), nur Leeres wird gefüllt, Bearbeiten,
Wiederherstellen aus dem Import, Bilderliste (Reihenfolge, Grenzen), Suche, Austausch (Export/Import, abwärtskompatibel), Robustheit gegen kaputte Dateien."""
import base64
import io
import json
import os
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client, _datei, _fb, _post, _setup  # noqa: F401
from tests.test_wanderfuehrer_zip_373 import _gpx, _zip, _post as _zpost
from app import db, wf_beschreibung as wb

SAMPLES = Path(os.environ.get("MT_WF_BEISPIELE", "/tmp/claude-0/-home-claude/f54b925a-8de6-50e7-aa7b-7917dc966b86/scratchpad/wfx"))

TEXT = """01 – Testtour Alpha
Nr. (Reihenfolge): 01

Länge: 8,0 km | Aufstieg: 137 m
Ein schöner Einstieg mit Aussicht.


WEITERE ANGABEN VON BEISPIEL.DE (abgerufen am 04.12.2026)
Schwierigkeit: mittel

TIPPS UND BESONDERHEITEN
- Rast an der Quelle

START UND ANREISE (laut Broschüre)
Parken: Wanderparkplatz

QUELLEN
- Tourenseite: https://example.org/alpha
"""


def _jpg(size=(900, 600), color=(30, 90, 140), fmt="JPEG"):
    b = io.BytesIO()
    im = Image.effect_noise(size, 60).convert("RGB") if color == "noise" else Image.new("RGB", size, color)
    im.save(b, fmt)
    return b.getvalue()


def _tourzip(n=2, text=TEXT, bilder=1, uebersicht=True, extra=None):
    f = {}
    for i in range(n):
        d = f"{i + 1:02d} - Testtour {'AB'[i] if i < 2 else i}"
        f[f"{d}/{'Testtour ' + 'AB'[i] if i < 2 else 'T' + str(i)}.gpx"] = _gpx("Testtour " + ("AB"[i] if i < 2 else str(i)), lat=47.5 + i * 0.05)
        if text is not None:
            f[f"{d}/Beschreibung.txt"] = text.replace("Alpha", "AB"[i] if i < 2 else str(i))
        for k in range(bilder):
            f[f"{d}/{'Titelbild' if k == 0 else 'Weiteres' + str(k)}.jpg"] = _jpg((900, 600), (30 + 40 * k, 90, 140))
    if uebersicht:
        f["00-Übersicht.txt"] = "Testbuch – Wanderführer\n\nQUELLEN\nDas Buch.\n"
    f.update(extra or {})
    return _zip(f)


def _tid(title):
    return db.one("SELECT id FROM guide_tours WHERE title=?", (title,))["id"]


# ------------------------------------------------------------------ Abschnitte
def test_abschnitte_erkennung_und_quellen():
    a = wb.abschnitte(wb.text_sauber(TEXT), "Testtour Alpha")
    titel = [x["titel"] for x in a]
    assert titel == ["", "Weitere Angaben von beispiel.de (abgerufen am 04.12.2026)", "Tipps und Besonderheiten", "Start und Anreise (laut Broschüre)", "Quellen"]
    assert a[0]["text"].startswith("Nr.") and "01 – Testtour" not in a[0]["text"]          # Kopfzeile mit Nummer entfällt
    assert [x["quellen"] for x in a] == [False, False, False, False, True]
    assert "https://example.org/alpha" in a[-1]["text"]


def test_abschnitte_fallback_ganzer_text_und_leer():
    a = wb.abschnitte("Nur ein Fließtext ohne Überschriften.\nZweite Zeile.")
    assert len(a) == 1 and a[0]["titel"] == "" and "Zweite Zeile" in a[0]["text"]
    assert wb.abschnitte("") == []
    assert wb.abschnitte("   \n ") == []
    # Zeilen mit Doppelpunkt, Aufzählung oder Punkt am Ende sind keine Überschriften, auch wenn sie groß geschrieben sind
    b = wb.abschnitte("GPS: N49\n- ABC DEFG\nTEXT ENDET.\nECHTE ÜBERSCHRIFT\nInhalt")
    assert [x["titel"] for x in b] == ["", "Echte Überschrift"]


def test_text_sauber_grenzen_und_zeichen():
    t = wb.text_sauber("a\r\nb \x00\x07\n\n\n\n\nc" + "x" * 30000)
    assert "\r" not in t and "\x00" not in t and "\n\n\n" not in t and len(t) <= wb.TEXT_MAX and t.startswith("a\nb\n\nc")
    assert wb.text_lesen("Größe".encode("cp1252")) == "Größe" and wb.text_lesen("Größe".encode("utf-8")) == "Größe"


# ------------------------------------------------------------------ Bilder
def test_bild_verkleinern_600_px_und_groesse():
    gross = wb.bild_jpeg(_jpg((3000, 2000), "noise"))
    im = Image.open(io.BytesIO(gross))
    assert im.format == "JPEG" and max(im.size) <= 600 and len(gross) <= 62_000
    klein = Image.open(io.BytesIO(wb.bild_jpeg(_jpg((300, 200)))))
    assert klein.size == (300, 200)                                                       # nie hochgerechnet
    png = Image.open(io.BytesIO(wb.bild_jpeg(_jpg((800, 800), fmt="PNG"))))
    assert png.format == "JPEG"
    for kaputt in (b"", b"kein bild", b"\xff\xd8\xff garbage"):
        with pytest.raises(ValueError):
            wb.bild_jpeg(kaputt)


# ------------------------------------------------------------------ ZIP-Import
def test_zip_import_text_bilder_und_buchtext():
    with _client() as c:
        r = _zpost(c, _tourzip(n=2, bilder=2), book="Testbuch").json()
        assert r["added"] == 2 and r["beschreibungen"] == 2 and r["bilder"] == 4 and r["buchtext"] is True and r["bilderDefekt"] == 0
        a = c.get(f"/api/guides/tour/{_tid('Testtour A')}/info").json()
        assert a["text"].startswith("01 – Testtour A") or "Testtour A" in a["text"]
        assert a["geaendert"] is False and a["importiert"] is False and len(a["bilder"]) == 2 and a["abschnitte"][-1]["quellen"] is True
        b0 = c.get(f"/api/guides/bild/{a['bilder'][0]['id']}")
        assert b0.status_code == 200 and b0.headers["content-type"] == "image/jpeg" and Image.open(io.BytesIO(b0.content)).format == "JPEG"
        bi = c.get("/api/guides/bookinfo", params={"book": "Testbuch"}).json()
        assert "Testbuch – Wanderführer" in bi["text"]
        p = c.get("/api/guides/progress").json()[0]
        assert p["info"] is True and all(t["d"] == 1 and t["nb"] == 2 for t in p["tours"])


def test_zip_import_titelbild_zuerst_und_hoechstens_sechs_bilder():
    f = {"T/Tour.gpx": _gpx("Tour"), "T/Beschreibung.txt": "Text"}
    f["T/a-zweites.jpg"] = _jpg((100, 100), (1, 2, 3))
    f["T/Titelbild.jpg"] = _jpg((100, 100), (200, 10, 10))
    for k in range(8):
        f[f"T/z{k}.png"] = _jpg((90, 90), (k * 20, 5, 5), "PNG")
    with _client() as c:
        r = _zpost(c, _zip(f), book="B").json()
        assert r["bilder"] == wb.BILD_MAX
        bl = c.get(f"/api/guides/tour/{_tid('Tour')}/info").json()["bilder"]
        assert len(bl) == 6
        erstes = Image.open(io.BytesIO(c.get(f"/api/guides/bild/{bl[0]['id']}").content)).convert("RGB").getpixel((5, 5))
        assert erstes[0] > 150                                                              # das rote Titelbild steht vorn


def test_zip_import_fuellt_nur_leeres_und_ueberschreibt_nie_bearbeitetes():
    with _client() as c:
        _zpost(c, _tourzip(n=2, bilder=1), book="Testbuch")
        ta, tb = _tid("Testtour A"), _tid("Testtour B")
        r = c.post(f"/api/guides/tour/{ta}/beschreibung", json={"text": "Mein eigener Text"}).json()
        assert r["geaendert"] is True and r["text"] == "Mein eigener Text" and r["importiert"] is True
        db.execute("UPDATE guide_tours SET beschr='', beschr_edit=0 WHERE id=?", (tb,))           # leer und nie bearbeitet: wird wieder gefüllt
        neu = _tourzip(n=2, bilder=3, text=TEXT.replace("Aussicht", "NEUE Aussicht"))
        r2 = _zpost(c, neu, book="testbuch").json()
        assert r2["added"] == 0 and r2["schon"] == 2 and r2["beschreibungen"] == 1 and r2["bilder"] == 0 and r2["buchtext"] is False
        assert c.get(f"/api/guides/tour/{ta}/info").json()["text"] == "Mein eigener Text"
        assert "NEUE Aussicht" in c.get(f"/api/guides/tour/{tb}/info").json()["text"]
        assert len(c.get(f"/api/guides/tour/{ta}/info").json()["bilder"]) == 1                    # vorhandene Bilder bleiben
        # bearbeitet und geleert: bleibt leer
        c.post(f"/api/guides/tour/{ta}/beschreibung", json={"text": ""})
        r3 = _zpost(c, neu, book="Testbuch").json()
        assert r3["beschreibungen"] == 0 and c.get(f"/api/guides/tour/{ta}/info").json()["text"] == ""


def test_zip_import_ohne_texte_bilder_flache_zip_und_mehrere_gpx_im_ordner():
    with _client() as c:
        r = _zpost(c, _zip({"a.gpx": _gpx("Eins"), "b.gpx": _gpx("Zwei", lat=47.7), "Titelbild.jpg": _jpg(), "Beschreibung.txt": "Text"}), book="Flach").json()
        assert r["added"] == 2 and r["beschreibungen"] == 0 and r["bilder"] == 0 and r["cover"] is True      # das Buch-Titelbild bleibt wie bisher
        r = _zpost(c, _zip({"X/x.gpx": _gpx("Drei", lat=48.0), "X/y.gpx": _gpx("Vier", lat=48.3), "X/Beschreibung.txt": "Text"}), book="Zwei").json()
        assert r["added"] == 2 and r["beschreibungen"] == 0                                  # zwei GPX im Ordner: Text gehört keiner eindeutig
        r = _zpost(c, _zip({"Y/y.gpx": _gpx("Fuenf", lat=48.6)}), book="Drei").json()
        assert r["added"] == 1 and r["buchtext"] is False and r["bilder"] == 0


def test_zip_import_robust_kaputte_bilder_und_texte():
    f = {"T/Tour.gpx": _gpx("Tour"), "T/Titelbild.jpg": b"das ist kein Bild", "T/Beschreibung.txt": "Größe in cp1252".encode("cp1252"),
         "U/Tour2.gpx": _gpx("Tour2", lat=47.9), "U/Titelbild.jpg": _jpg(), "U/Beschreibung.txt": b"\xff\xfe\x00broken" + b"x" * 10}
    with _client() as c:
        r = _zpost(c, _zip(f), book="K").json()
        assert r["added"] == 2 and r["failed"] == [] and r["bilderDefekt"] == 1 and r["bilder"] == 1
        assert "Größe" in c.get(f"/api/guides/tour/{_tid('Tour')}/info").json()["text"]
        assert c.get(f"/api/guides/tour/{_tid('Tour')}/info").json()["bilder"] == []


def test_zip_import_zu_grosser_text_und_bild_werden_uebersprungen(monkeypatch):
    monkeypatch.setattr(wb, "ZIP_TEXT_MAX", 50)
    monkeypatch.setattr(wb, "BILD_ROH_MAX", 200)
    f = {"T/Tour.gpx": _gpx("Tour"), "T/Titelbild.jpg": _jpg(), "T/Beschreibung.txt": "x" * 200}
    with _client() as c:
        r = _zpost(c, _zip(f), book="G").json()
        assert r["added"] == 1 and r["beschreibungen"] == 0 and r["bilder"] == 0


def test_gesamtgrenze_der_bilder(monkeypatch):
    monkeypatch.setattr(wb, "BILD_GESAMT_MAX", 3000)
    with _client() as c:
        r = _zpost(c, _tourzip(n=2, bilder=3, uebersicht=False), book="Voll").json()
        assert r["added"] == 2 and r["bilderDefekt"] >= 1
        assert db.one("SELECT COALESCE(SUM(LENGTH(img)),0) n FROM guide_images")["n"] <= 3000 + 70_000


# ------------------------------------------------------------------ Bearbeiten, Wiederherstellen, Bilder verwalten
def test_bearbeiten_wiederherstellen_und_kennzeichen():
    with _client() as c:
        _zpost(c, _tourzip(n=1, bilder=0), book="Testbuch")
        g = _tid("Testtour A")
        orig = c.get(f"/api/guides/tour/{g}/info").json()["text"]
        assert c.post(f"/api/guides/tour/{g}/beschreibung", json={"text": 5}).status_code == 400
        assert c.post(f"/api/guides/tour/{g}/beschreibung", json={"text": "x" * 50000}).status_code == 413
        e = c.post(f"/api/guides/tour/{g}/beschreibung", json={"text": "  Neu\r\nGeschrieben  "}).json()
        assert e["text"] == "Neu\nGeschrieben" and e["geaendert"] and e["importiert"]
        # derselbe Text wie beim Import: gilt wieder als unverändert
        e = c.post(f"/api/guides/tour/{g}/beschreibung", json={"text": orig}).json()
        assert not e["geaendert"] and not e["importiert"]
        c.post(f"/api/guides/tour/{g}/beschreibung", json={"text": "Wieder anders"})
        w = c.post(f"/api/guides/tour/{g}/beschreibung/wiederherstellen").json()
        assert w["text"] == orig and not w["geaendert"]
        # eine Buchtour ohne Import-Stand kann nichts wiederherstellen
        db.execute("INSERT INTO guide_tours(book,title,pts,km) VALUES(?,?,?,?)", ("Testbuch", "Handtour", json.dumps([[47, 11], [47.01, 11], [47.02, 11]]), 3.0))
        h = _tid("Handtour")
        assert c.post(f"/api/guides/tour/{h}/beschreibung/wiederherstellen").status_code == 400
        assert c.post(f"/api/guides/tour/{h}/beschreibung", json={"text": "Von Hand"}).json()["geaendert"]
        assert c.post("/api/guides/tour/99999/beschreibung", json={"text": "x"}).status_code == 404


def test_buchtext_bearbeiten_und_wiederherstellen():
    with _client() as c:
        _zpost(c, _tourzip(n=1), book="Testbuch")
        i = c.post("/api/guides/bookinfo", json={"book": "Testbuch", "text": "Mein Buchtext"}).json()
        assert i["geaendert"] and i["importiert"] and i["text"] == "Mein Buchtext"
        w = c.post("/api/guides/bookinfo/wiederherstellen", json={"book": "Testbuch"}).json()
        assert "Wanderführer" in w["text"] and not w["geaendert"]
        assert c.get("/api/guides/bookinfo", params={"book": "Gibt es nicht"}).status_code == 404
        # Buch umbenennen nimmt den Text mit, Buch löschen entfernt ihn
        c.post("/api/guides/book/rename", json={"book": "Testbuch", "name": "Neuer Name"})
        assert "Wanderführer" in c.get("/api/guides/bookinfo", params={"book": "Neuer Name"}).json()["text"]
        c.delete("/api/guides/" + "book:Neuer Name")
        assert db.one("SELECT COUNT(*) n FROM guide_bookinfo")["n"] == 0


def test_bilder_hinzufuegen_entfernen_reihenfolge_und_grenzen():
    with _client() as c:
        _zpost(c, _tourzip(n=1, bilder=0, uebersicht=False), book="Testbuch")
        g = _tid("Testtour A")
        ids = []
        for k in range(wb.BILD_MAX):
            r = c.post(f"/api/guides/tour/{g}/bilder", files={"file": (f"b{k}.jpg", _jpg((700, 500), (k * 30, 50, 50)), "image/jpeg")})
            assert r.status_code == 200, r.text
        ids = [x["id"] for x in r.json()["bilder"]]
        assert len(ids) == 6
        assert c.post(f"/api/guides/tour/{g}/bilder", files={"file": ("x.jpg", _jpg(), "image/jpeg")}).status_code == 409      # Obergrenze
        assert c.post(f"/api/guides/tour/{g}/bilder", files={"file": ("x.jpg", b"kaputt", "image/jpeg")}).status_code in (400, 409)
        neu = ids[::-1]
        r = c.post(f"/api/guides/tour/{g}/bilder/reihenfolge", json={"ids": neu})
        assert [x["id"] for x in r.json()["bilder"]] == neu
        assert c.post(f"/api/guides/tour/{g}/bilder/reihenfolge", json={"ids": neu[:-1]}).status_code == 400
        assert c.post(f"/api/guides/tour/{g}/bilder/reihenfolge", json={"ids": neu[:-1] + [neu[0]]}).status_code == 400
        r = c.delete(f"/api/guides/bild/{neu[0]}")
        assert [x["id"] for x in r.json()["bilder"]] == neu[1:]
        assert [r["pos"] for r in db.query("SELECT pos FROM guide_images WHERE gid=? ORDER BY pos", (g,))] == [0, 1, 2, 3, 4]
        assert c.get(f"/api/guides/bild/{neu[0]}").status_code == 404 and c.delete(f"/api/guides/bild/{neu[0]}").status_code == 404
        # ETag / 304
        b = c.get(f"/api/guides/bild/{neu[1]}")
        assert c.get(f"/api/guides/bild/{neu[1]}", headers={"If-None-Match": b.headers["etag"]}).status_code == 304
        # Buchtour löschen nimmt die Bilder mit
        c.delete(f"/api/guides/{g}")
        assert db.one("SELECT COUNT(*) n FROM guide_images")["n"] == 0


def test_suche_findet_beschreibungstexte():
    with _client() as c:
        _zpost(c, _tourzip(n=2, bilder=0), book="Testbuch")
        db.execute("UPDATE guide_tours SET beschr=? WHERE title=?", ("Weinberge und Wälder, Größe", "Testtour B"))
        assert c.get("/api/guides/search", params={"q": "quelle"}).json()["ids"] == [_tid("Testtour A")] or len(c.get("/api/guides/search", params={"q": "quelle"}).json()["ids"]) >= 1
        assert c.get("/api/guides/search", params={"q": "WALDER"}).json()["ids"] == [_tid("Testtour B")]        # ohne Akzent, ohne Groß-/Kleinschreibung
        assert c.get("/api/guides/search", params={"q": "grosse"}).json()["ids"] == [_tid("Testtour B")]
        assert c.get("/api/guides/search", params={"q": "a"}).json()["ids"] == []
        assert c.get("/api/guides/search", params={"q": "gibtesnicht"}).json()["ids"] == []


def test_tour_im_fuehrer_liefert_kennung_und_hinweis():
    from tests.test_wanderfuehrer_373 import _line
    with _client() as c:
        _zpost(c, _tourzip(n=1, bilder=1, uebersicht=False), book="Testbuch")
        from app import wanderfuehrer as wf
        t = db.one("SELECT id,title FROM guide_tours")
        out = wf._guide_infos([("Testbuch", t["title"]), ("Testbuch", "gibt es nicht")])
        assert out == [("Testbuch", t["title"], t["id"], 1)]


# ------------------------------------------------------------------ Austausch
def test_export_import_runde_mit_text_und_bildern():
    with _client() as c:
        _zpost(c, _tourzip(n=2, bilder=2), book="Testbuch")
        g = _tid("Testtour A")
        d0 = c.get("/api/guides/export").json()
        assert d0["version"] == 1 and d0["format"] == "tourentagebuch-wanderfuehrer"
        t0 = d0["buecher"][0]["touren"]
        assert all("beschreibung" in t and "bilder" not in t for t in t0) and "Wanderführer" in d0["buecher"][0]["beschreibung"]
        d = c.get("/api/guides/export", params={"bilder": 1}).json()
        t = d["buecher"][0]["touren"][0]
        assert len(t["bilder"]) == 2 and all(x.startswith("data:image/jpeg;base64,") and len(x) < 60_000 for x in t["bilder"])
        raw = c.get("/api/guides/export", params={"bilder": 1, "download": 1}).content
        # in eine leere Datenbank (anderes Gerät)
        for tb in ("guide_tours", "guide_images", "guide_bookinfo", "guide_cover"):
            db.execute(f"DELETE FROM {tb}")
        p = c.post("/api/guides/import/preview", content=raw, headers={"content-type": "application/json"}).json()
        assert p["neueBuecher"] == 1 and p["beschreibungen"] == 2 and p["bilder"] == 4
        assert db.one("SELECT COUNT(*) n FROM guide_tours")["n"] == 0                            # Vorschau schreibt nichts
        r = c.post("/api/guides/import", content=raw, headers={"content-type": "application/json"}).json()
        assert r["beschreibungen"] == 2 and r["bilder"] == 4
        a = c.get(f"/api/guides/tour/{_tid('Testtour A')}/info").json()
        assert "Testtour A" in a["text"] and len(a["bilder"]) == 2 and a["geaendert"] is False and a["importiert"] is False
        assert "Wanderführer" in c.get("/api/guides/bookinfo", params={"book": "Testbuch"}).json()["text"]
        # zweiter Import: nichts Neues, nichts überschrieben
        c.post(f"/api/guides/tour/{_tid('Testtour A')}/beschreibung", json={"text": "Mein Text"})
        p = c.post("/api/guides/import/preview", content=raw, headers={"content-type": "application/json"}).json()
        assert p["beschreibungen"] == 0 and p["bilder"] == 0 and p["schon"] == 2
        c.post("/api/guides/import", content=raw, headers={"content-type": "application/json"})
        assert c.get(f"/api/guides/tour/{_tid('Testtour A')}/info").json()["text"] == "Mein Text"


def test_import_fuellt_vorhandene_leere_buchtouren_nie_vorhandenes():
    with _client() as c:
        _zpost(c, _tourzip(n=2, bilder=0, uebersicht=False), book="Testbuch")
        d = c.get("/api/guides/export").json()
        ta, tb = _tid("Testtour A"), _tid("Testtour B")
        db.execute("UPDATE guide_tours SET beschr=NULL, beschr_orig=NULL WHERE id=?", (ta,))
        c.post(f"/api/guides/tour/{tb}/beschreibung", json={"text": "Eigener Text B"})
        bild = "data:image/jpeg;base64," + base64.b64encode(_jpg((200, 100))).decode()
        for t in d["buecher"][0]["touren"]:
            t["bilder"] = [bild, "data:text/html;base64,AAAA", 5, "x" * 10]
            t["beschreibung"] = "Aus Datei " + t["title"]
        raw = json.dumps(d)
        r = c.post("/api/guides/import", content=raw, headers={"content-type": "application/json"}).json()
        assert r["beschreibungen"] == 1 and r["bilder"] == 2
        assert "Aus Datei Testtour A" in c.get(f"/api/guides/tour/{ta}/info").json()["text"]
        assert c.get(f"/api/guides/tour/{tb}/info").json()["text"] == "Eigener Text B"
        assert len(c.get(f"/api/guides/tour/{ta}/info").json()["bilder"]) == 1


def test_import_alte_datei_ohne_neue_felder_und_kaputte_felder():
    d = _datei([_fb("Altes Buch", [("A", 5.0, 45.0), ("B", 6.0, 46.0)])])
    with _client() as c:
        p = c.post("/api/guides/import/preview", content=json.dumps(d), headers={"content-type": "application/json"}).json()
        assert p["neueBuecher"] == 1 and p["beschreibungen"] == 0 and p["bilder"] == 0
        d["buecher"][0]["touren"][0]["beschreibung"] = 123
        d["buecher"][0]["touren"][0]["bilder"] = "kein array"
        d["buecher"][0]["touren"][1]["beschreibung"] = "x" * 40000
        d["buecher"][0]["touren"][1]["bilder"] = ["data:image/jpeg;base64," + "A" * 400_000] + [f"data:image/png;base64,AAAA"] * 20
        d["buecher"][0]["beschreibung"] = ["falsch"]
        r = c.post("/api/guides/import", content=json.dumps(d), headers={"content-type": "application/json"}).json()
        assert r["neueBuecher"] == 1 and r["beschreibungen"] == 1 and r["bilder"] <= wb.BILD_MAX
        t = db.one("SELECT beschr FROM guide_tours WHERE title='B'")
        assert len(t["beschr"]) <= wb.TEXT_MAX
        assert db.one("SELECT COUNT(*) n FROM guide_images")["n"] == 0                          # unlesbare Bilder bleiben draußen


# ------------------------------------------------------------------ Beispiel-ZIPs
def _zip_aus(ordner):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(Path(ordner).rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(ordner).as_posix())
    return b.getvalue()


@pytest.mark.skipif(not (SAMPLES / "hiw").is_dir(), reason="Beispiel-ZIPs nicht vorhanden")
@pytest.mark.parametrize("name,buch,n,ueber", [("hiw", "Hiwweltouren", 14, True), ("schleifchen", "Traumschleifchen", None, True), ("schleifen", "Traumschleifen", None, True)])
def test_beispiel_zips(name, buch, n, ueber):
    ordner = SAMPLES / name
    gpx = list(ordner.rglob("*.gpx"))
    with _client() as c:
        r = _zpost(c, _zip_aus(ordner), book=buch).json()
        assert r["failed"] == [], r["failed"][:3]
        assert r["added"] == len(gpx) and (n is None or r["added"] == n)
        assert r["beschreibungen"] == r["added"] and r["bilder"] == len([x for x in ordner.rglob("*") if x.suffix.lower() in (".jpg", ".jpeg", ".png")]) and r["bilderDefekt"] == 0
        assert r["buchtext"] is ueber
        gs = db.query("SELECT id,beschr FROM guide_tours")
        assert all(len(g["beschr"]) > 100 for g in gs)
        # jede Beschreibung hat erkennbare Abschnitte und (wo im Text vorhanden) die Quellen
        mit_quellen = 0
        for g in gs[:40]:
            a = wb.abschnitte(g["beschr"])
            assert len(a) >= 2 or "QUELLEN" not in g["beschr"]
            mit_quellen += any(x["quellen"] for x in a)
        assert mit_quellen >= 1
        # Bilder: klein und höchstens 600 px
        for b in db.query("SELECT img FROM guide_images LIMIT 20"):
            im = Image.open(io.BytesIO(bytes(b["img"])))
            assert max(im.size) <= 600 and len(b["img"]) <= 62_000
        # zweiter Import: nichts doppelt, nichts überschrieben
        r2 = _zpost(c, _zip_aus(ordner), book=buch).json()
        assert r2["added"] == 0 and r2["schon"] == r["added"] and r2["beschreibungen"] == 0 and r2["bilder"] == 0


# ------------------------------------------------------------------ Nachträge
def test_quellen_als_schlusszeile_ohne_ueberschrift():
    t = "Saar-Hunsrück Traumschleife - Almglück\nOrt: Wadern\n\nKENNZAHLEN\nLänge: 6,5 km\n\nTIPPS\n- Einkehr\n\nQuelle: https://example.org/x\nFoto/Zusatzangaben: Broschüre"
    a = wb.abschnitte(wb.text_sauber(t), "Saar-Hunsrück Traumschleife - Almglück")
    assert [x["titel"] for x in a] == ["", "Kennzahlen", "Tipps", "Quellen"] and a[-1]["quellen"] is True
    assert a[-1]["text"].startswith("Quelle: https://example.org/x") and "Foto/Zusatzangaben" in a[-1]["text"] and "Quelle:" not in a[-2]["text"]
    assert a[0]["text"] == "Ort: Wadern"                                                     # Titelzeile entfällt
    # mit eigener Überschrift bleibt es bei einem Quellenabschnitt
    b = wb.abschnitte("Text\n\nQUELLEN\n- a\nQuelle: b")
    assert [x["quellen"] for x in b] == [False, True] and "Quelle: b" in b[-1]["text"]


def test_betrachter_darf_lesen_aber_nicht_schreiben():
    from app import main
    for ok in ("/api/guides/tour/12/info", "/api/guides/bild/7", "/api/guides/search", "/api/guides/bookinfo"):
        assert main.VIEWER_GET.match(ok), ok
    for nein in ("/api/guides/tour/12/beschreibung", "/api/guides/tour/12/bilder", "/api/guides/tour/12/beschreibung/wiederherstellen", "/api/guides/bookinfo/wiederherstellen"):
        assert not main.VIEWER_GET.match(nein), nein


def test_migration_vorhandene_datenbank_bekommt_neue_spalten():
    cols = {r["name"] for r in db.query("PRAGMA table_info(guide_tours)")}
    assert {"beschr", "beschr_orig", "beschr_edit"} <= cols
    assert db.query("SELECT COUNT(*) n FROM guide_images")[0]["n"] == 0 and db.query("SELECT COUNT(*) n FROM guide_bookinfo")[0]["n"] == 0
    db.init()                                                                               # zweiter Start: nichts doppelt, nichts kaputt
    assert {"beschr", "beschr_orig", "beschr_edit"} <= {r["name"] for r in db.query("PRAGMA table_info(guide_tours)")}


def test_sicherung_enthaelt_text_und_bilder(tmp_path):
    """Die Datenbank ist die Sicherung: Text und Bilder stehen nach einer Kopie der Datei noch da."""
    import shutil
    import sqlite3
    with _client() as c:
        _zpost(c, _tourzip(n=1, bilder=2), book="Testbuch")
    with db.cur() as cur:
        cur.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    kopie = tmp_path / "kopie.sqlite"
    shutil.copy(db.pfad(), kopie)
    con = sqlite3.connect(kopie)
    assert con.execute("SELECT COUNT(*) FROM guide_images").fetchone()[0] == 2
    assert "Einstieg" in con.execute("SELECT beschr FROM guide_tours").fetchone()[0]
    assert "Wanderführer" in con.execute("SELECT text FROM guide_bookinfo").fetchone()[0]
    con.close()
