"""3.119.0 – Wanderführer: „Nach Region ordnen“ (gleiche Regeln wie im Tagebuch 2.63.0) und „das erste Titelbild bleibt immer“.
Region aus Auswahl, Buchname (Wörter, Umlaute egal, vier Sprachen) und Lage der Buchtouren; Ordner ab 2 Büchern, „Weitere“; Bücher in Ordnern nie anfassen;
vorhandener Ordner mit passendem Namen wird weiterbenutzt; Vorschau schreibt nichts; Zurücknehmen nur, was die Ordnung gesetzt hat; Titelbild: kein Entfernen,
ZIP/Import/Verschieben der letzten Buchtour überschreiben nie."""
import io
import json

from PIL import Image

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client, _datei, _fb, _post, _book  # noqa: F401
from app import db, wf_region as R


def _png(color=(30, 90, 140)):
    b = io.BytesIO()
    Image.new("RGB", (400, 560), color).save(b, "PNG")
    return b.getvalue()


def _cover(c, book, color=(30, 90, 140)):
    r = c.post("/api/guides/cover", params={"book": book}, files={"file": ("x.png", _png(color), "image/png")})
    assert r.status_code == 200, r.text
    return r.json()["v"]


def _bf():
    return {r["book"]: r["fk"] for r in db.query("SELECT book,fk FROM guide_book_folder")}


def _fo():
    return {r["k"]: r["name"] for r in db.query("SELECT k,name FROM guide_folders")}


def _plan(c, lang="de"):
    return c.get("/api/guides/region/plan", params={"lang": lang}).json()


# ---------------------------------------------------------------- Rechnung
def test_region_aus_namen_umlaute_vierte_sprachen_und_wortanfang():
    n = lambda t: R.aus_name(t)[0][0][0]
    assert n("Rother Allgäuer Alpen") == "Allgäu" and n("Rother ALLGAEU") == "Allgäu"
    assert n("Gran Canaria Nord") == "Kanarische Inseln" and n("Canary Islands walks") == "Kanarische Inseln"
    assert n("Îles Baléares") == "Balearen" or n("Mallorca Wandern") == "Balearen"
    assert n("Dolomites hikes") == "Dolomiten und Südtirol" and n("Pirineos") == "Pyrenäen"
    assert R.aus_name("Wanderungen rund um Köln") is None
    assert R.aus_name("Harz Nord") is not None and R.aus_name("Harzer Kaese") is None      # kurze Wörter nur ganz; längere auch mit Endung („allgaeuer“)
    assert R.aus_name("Pico Bello") is not None and R.aus_name("Picot") is None         # kurze Wörter nur als ganzes Wort


def test_region_aus_lage_kleinstes_rechteck():
    assert R.aus_lage([(28.1, -15.5), (28.2, -15.6)])[0][0] == "Kanarische Inseln"
    assert R.aus_lage([(47.5, 10.3)])[0][0] == "Allgäu"            # Allgäu liegt kleiner als Bayerische Alpen/Tirol/Schweiz-Rechtecke
    assert R.aus_lage([(0.0, 0.0)]) is None and R.aus_lage([]) is None


def test_plan_grossraeume_auch_einzeln_und_geordnete():
    b = lambda k, o=None, a="", s=(): {"key": k, "name": k, "ordner": o, "auswahl": a, "starts": list(s)}
    bl = [b("Allgäu 1"), b("Tirol Süd"), b("Harz Nord"), b("Ohne Hinweis", s=[(0.5, 0.5)]), b("Allgäu 3", o="Mein Ordner"), b("Eigen", a="Teneriffa")]
    p = R.plane(bl, [], "de")
    assert [x["ordner"] for x in p["gruppen"]] == ["Alpen", "Deutsche Mittelgebirge", "Kanarische Inseln"]
    assert p["geordnet"] == 1 and [x["name"] for x in p["unbekannt"]] == ["Ohne Hinweis"] and p["zahl"] == 4 and p["einzeln"] == []


def test_buecher_vom_bildschirmfoto_werden_erkannt():
    n = ["Aar-Schleifen", "Hiwweltouren-Wanderfuehrer", "Premium Rundwanderwege am Rheinsteig", "Rhein - Traumpfade", "Riesling-Schleifen-Rheingau-Wanderfuehrer", "Wispertrails",
         "Rother - Auvergne", "Rother - Cevennen-Ardèche", "Rother - Peloponnes", "Rother - Vogesen", "Wanderportal Pfalz - Rundwanderungen"]
    p = R.plane([{"key": x, "name": x, "ordner": None, "auswahl": "", "starts": []} for x in n], [], "de")
    assert {g["ordner"]: len(g["buecher"]) for g in p["gruppen"]} == {"Deutsche Mittelgebirge": 7, "Frankreich": 3, "Griechenland und Zypern": 1}
    assert p["unbekannt"] == []


def test_automatik_einmal_je_buch(monkeypatch):
    monkeypatch.delenv("MT_NO_AUTO_ORDNEN", raising=False)
    _book("Mallorca Süd", n=1, lat=39.5, lon=2.8)
    _book("Nirgendwo", n=1, lat=10.0, lon=10.0)
    with _client() as c:
        assert c.post("/api/guides/region/auto", json={}).json()["nBuecher"] == 1
        assert _bf() == {"Mallorca Süd": "balearen"}
        c.post("/api/guides/folders/move", json={"books": ["Mallorca Süd"], "folder": None})
        assert c.post("/api/guides/region/auto", json={}).json()["nBuecher"] == 0 and _bf() == {}      # herausgenommen bleibt draußen
        _book("Harz Neu", n=1, lat=51.7, lon=10.6)
        assert c.post("/api/guides/region/auto", json={}).json()["nBuecher"] == 1 and _bf() == {"Harz Neu": "deutsche mittelgebirge"}


def test_plan_vorhandener_ordner_wird_weiterbenutzt_auch_andere_sprache():
    b = lambda k: {"key": k, "name": k, "ordner": None, "auswahl": "", "starts": []}
    p = R.plane([b("Allgäu A"), b("Tenerife B")], ["Kanarische Insel", "Allgaeu"], "de")
    assert {x["ordner"]: x["neu"] for x in p["gruppen"]} == {"Allgaeu": False, "Kanarische Insel": False} and p["ordnerNeu"] == []
    p = R.plane([b("Tenerife A")], ["Canary Islands"], "de")                             # ein einziges Buch genügt, wenn der Ordner schon da ist
    assert p["gruppen"][0]["ordner"] == "Canary Islands" and p["gruppen"][0]["neu"] is False
    p = R.plane([b("Gomera A"), b("Tenerife B")], [], "en")
    assert p["gruppen"][0]["ordner"] == "Canary Islands"                                 # neuer Ordner in der Sprache der Oberfläche
    assert R.plane([b("Gomera A"), b("Tenerife B")], [], "fr")["gruppen"][0]["ordner"] == "Îles Canaries"
    assert R.plane([b("Gomera A"), b("Tenerife B")], [], "xx")["gruppen"][0]["ordner"] == "Kanarische Inseln"


def test_zurueck_nur_was_noch_gilt():
    satz = {"ids": {"A": "Allgäu", "B": "Allgäu", "C": "Harz"}, "ordnerNeu": ["Allgäu", "Harz"]}
    ent, weg = R.zurueck(satz, [{"key": "A", "ordner": "allgäu"}, {"key": "B", "ordner": "Mein Ordner"}, {"key": "C", "ordner": None}])
    assert ent == ["A"] and weg == ["Allgäu", "Harz"]      # B hat der Nutzer verschoben und bleibt dort; Allgäu ist danach leer und verschwindet
    ent, weg = R.zurueck(satz, [{"key": "A", "ordner": "Allgäu"}, {"key": "X", "ordner": "Allgäu"}])
    assert ent == ["A"] and weg == ["Harz"] and "Allgäu" not in weg                     # X liegt noch im Ordner: er bleibt


# ---------------------------------------------------------------- Schnittstelle
def test_vorschau_schreibt_nichts_ordnen_und_zuruecknehmen():
    _book("Rother Allgäu Ost", n=2, lat=47.5, lon=10.3)
    _book("Rother Allgäu West", n=1, lat=47.4, lon=10.2)
    _book("Rother Harz", n=1, lat=51.7, lon=10.6)
    _book("Fester Platz", n=1, lat=47.5, lon=10.3)
    db.execute("INSERT INTO guide_folders(k,name) VALUES('mein','Mein')")
    db.execute("INSERT INTO guide_book_folder(book,fk) VALUES('Fester Platz','mein')")
    with _client() as c:
        p = _plan(c)
        assert [g["ordner"] for g in p["gruppen"]] == ["Alpen", "Deutsche Mittelgebirge"] and p["geordnet"] == 1 and p["einzeln"] == []
        assert _bf() == {"Fester Platz": "mein"} and list(_fo()) == ["mein"]           # Vorschau schreibt nichts
        assert c.get("/api/guides/folders").json()["regionZurueck"] == 0
        r = c.post("/api/guides/region/apply", json={"lang": "de"}).json()
        assert r == {"ok": True, "nOrdner": 2, "nBuecher": 3}
        assert _bf() == {"Fester Platz": "mein", "Rother Allgäu Ost": "alpen", "Rother Allgäu West": "alpen", "Rother Harz": "deutsche mittelgebirge"} and _fo()["alpen"] == "Alpen"
        assert c.post("/api/guides/region/apply", json={}).json()["nBuecher"] == 0         # zweiter Lauf: nichts Neues
        assert c.get("/api/guides/folders").json()["regionZurueck"] == 3
        assert db.one("SELECT COUNT(*) n FROM guide_tours")["n"] == 5                      # nichts gelöscht
        # ein Buch selbst verschoben: bleibt beim Zurücknehmen
        c.post("/api/guides/folders/move", json={"books": ["Rother Allgäu West"], "folder": "Mein"})
        assert c.post("/api/guides/region/undo").json()["n"] == 2
        assert _bf() == {"Fester Platz": "mein", "Rother Allgäu West": "mein"} and list(_fo()) == ["mein"]    # angelegter, nun leerer Ordner weg
        assert c.get("/api/guides/folders").json()["regionZurueck"] == 0
        assert c.post("/api/guides/region/undo").json()["n"] == 0


def test_ordnen_ohne_neue_ordner_nutzt_vorhandenen_und_belaesst_gross_klein():
    _book("Teneriffa Süd", n=1, lat=28.1, lon=-16.7)
    db.execute("INSERT INTO guide_folders(k,name) VALUES('kanarische insel','Kanarische Insel')")
    with _client() as c:
        r = c.post("/api/guides/region/apply", json={"lang": "de"}).json()
        assert r["nOrdner"] == 0 and r["nBuecher"] == 1
    assert _bf() == {"Teneriffa Süd": "kanarische insel"} and list(_fo().values()) == ["Kanarische Insel"]


def test_ohne_anmeldung_darf_nicht_ordnen():
    from tests.test_wanderfuehrer_353 import _setup
    _book("Allgäu A", n=1, lat=47.5, lon=10.3)
    with _client() as c:
        _setup(c)
        assert c.get("/api/guides/region/plan").status_code == 200
    with _client() as anon:
        assert anon.get("/api/guides/region/plan").status_code == 401
        assert anon.post("/api/guides/region/apply", json={}).status_code == 401
        assert anon.post("/api/guides/region/undo").status_code == 401


def test_unbekannte_sprache_und_defekte_merkliste():
    _book("Allgäu A", n=1, lat=47.5, lon=10.3)
    _book("Allgäu B", n=1, lat=47.5, lon=10.3)
    db.execute("INSERT INTO guide_region_auto(k,v,ts) VALUES('letzte','kaputt{',0)")
    with _client() as c:
        assert _plan(c, "../../x")["gruppen"][0]["ordner"] == "Alpen"
        assert c.get("/api/guides/folders").json()["regionZurueck"] == 0
        assert c.post("/api/guides/region/undo").json()["n"] == 0


def test_folderliste_export_enthaelt_ordner_nach_ordnen():
    _book("Allgäu A", n=1, lat=47.5, lon=10.3)
    _book("Allgäu B", n=1, lat=47.5, lon=10.3)
    with _client() as c:
        c.post("/api/guides/region/apply", json={})
        d = c.get("/api/guides/export").json()
        assert d["ordnerListe"] == ["Alpen"] and {b["ordner"] for b in d["buecher"]} == {"Alpen"}


# ---------------------------------------------------------------- Titelbild bleibt
def test_titelbild_nicht_entfernbar_nur_ersetzbar():
    b = _book("Cover Buch", n=2)
    with _client() as c:
        v1 = _cover(c, b)
        assert c.delete("/api/guides/cover", params={"book": b}).status_code == 409
        assert c.delete("/api/guides/cover", params={"book": "Gibt es nicht"}).status_code == 404
        assert db.one("SELECT v FROM guide_cover WHERE book=?", (b,))["v"] == v1
        for roh in (b"", b"kein bild", b"<svg onload=1>"):                                  # leer/ungültig ändert nichts
            assert c.post("/api/guides/cover", params={"book": b}, files={"file": ("x.png", roh, "image/png")}).status_code == 400
        assert db.one("SELECT v FROM guide_cover WHERE book=?", (b,))["v"] == v1
        v2 = _cover(c, b, (160, 40, 40))
        assert v2 != v1 and db.one("SELECT COUNT(*) n FROM guide_cover")["n"] == 1         # ersetzt, nicht daneben


def test_import_ueberschreibt_vorhandenes_titelbild_nie():
    b = _book("Imp", n=1)
    with _client() as c:
        v1 = _cover(c, b)
        import base64
        uri = "data:image/png;base64," + base64.b64encode(_png((200, 0, 0))).decode()
        d = _datei([_fb("Imp", [("Neu", 5.0, 45.0)], cover=uri)])
        assert _post(c, "/api/guides/import/preview", d).json()["titelbilder"] == 0
        _post(c, "/api/guides/import", d)
        assert db.one("SELECT v FROM guide_cover WHERE book='Imp'")["v"] == v1
        d2 = _datei([_fb("Frisch", [("A", 5.0, 45.0)], cover=uri)])                          # ein Buch ohne Bild bekommt es
        assert _post(c, "/api/guides/import/preview", d2).json()["titelbilder"] == 1
        _post(c, "/api/guides/import", d2)
        assert db.one("SELECT 1 FROM guide_cover WHERE book='Frisch'")


def test_letzte_buchtour_verschoben_nimmt_titelbild_mit_aber_ersetzt_keins():
    a, z = _book("Quelle", n=1), _book("Ziel", n=1, lat=46.0)
    q = db.one("SELECT id FROM guide_tours WHERE book='Quelle'")["id"]
    with _client() as c:
        va = _cover(c, a)
        r = c.post(f"/api/guides/tour/{q}", json={"book": "Ziel", "title": "Anders"})
        assert r.status_code == 200, r.text
        assert db.one("SELECT v FROM guide_cover WHERE book='Ziel'")["v"] == va and not db.one("SELECT 1 FROM guide_cover WHERE book='Quelle'")
    a2, z2 = _book("Quelle2", n=1, lat=45.0), _book("Ziel2", n=1, lat=44.0)
    q2 = db.one("SELECT id FROM guide_tours WHERE book='Quelle2'")["id"]
    with _client() as c:
        _cover(c, a2, (1, 2, 3))
        vz = _cover(c, z2, (200, 100, 0))
        assert c.post(f"/api/guides/tour/{q2}", json={"book": "Ziel2", "title": "Anders"}).status_code == 200
        assert db.one("SELECT v FROM guide_cover WHERE book='Ziel2'")["v"] == vz            # vorhandenes bleibt


def test_leitfaden_regeln_67_bis_70_und_regel_34():
    from pathlib import Path
    t = (Path(__file__).resolve().parent.parent / "docs" / "LEITFADEN-BEGRIFFE.md").read_text(encoding="utf-8")
    for k in ("67. **Wanderführer nach Region ordnen (ab 3.119.0", "68. **Das Titelbild eines Buchs bleibt", "69. **Wanderführer-Seite: Aufbau", "70. **Titelbild und Ordnung"):
        assert k in t, k
    assert "das **Titelbild des Buchs** nie" in t and "Bild entfernen = „Entfernen“ mit Rückfrage;" not in t


def test_uebersetzungen_vorhanden():
    from pathlib import Path
    z = (Path(__file__).resolve().parent.parent / "app/static/js/00-i18n-neu.js").read_text(encoding="utf-8")
    for k in ("Nach Region ordnen … || ", "Ordnen || ", "{} Ordner gespeichert · {} Bücher einsortiert || ", "Titelbild ändern … || ", "Ordnung zurückgenommen || "):
        assert k in z, k


def test_ostsee_aus_name_und_lage():
    """3.140.0: Bücher von der Ostseeküste hatten keine Region (Meldung Volker)."""
    for n in ("Ostseeküste", "Rother Rügen", "Usedom zu Fuß", "Fischland-Darß-Zingst", "Lübecker Bucht"):
        assert R.region_von({"name": n})[0][0][0] == "Ostsee", n
    assert R.region_von({"name": "Wanderbuch", "starts": [(54.3, 13.1)]})[0][0][0] == "Ostsee"
    assert R.region_von({"name": "Wanderbuch", "starts": [(53.4, 10.0)]}) is None
    p = R.plane([{"key": "a", "name": "Rügen"}], ["Ostsee"])
    assert p["gruppen"] == [{"ordner": "Ostsee", "neu": False, "buecher": [{"key": "a", "name": "Rügen", "region": "Ostsee"}]}]
