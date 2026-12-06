"""3.94.0 – Abgleich der Kommentare zu Fotos mit „Mein Tourentagebuch“ (Server-Seite, app/tagebuch_abgleich.py: komm_regel, POST /api/tours/{id}/kommentare,
„kommentar“ je Foto und „kommentare“: 1 in GET /api/tours/{id}/tagebuch, Stand in /api/tagebuch/uebersicht).
Der Vertrag (VERTRAG, BEISPIEL_*) steht wortgleich in tests/test_calc.js des Tagebuchs (2.42.0); ändert sich hier etwas, muss es dort mit."""
import pytest

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_tagebuch_abgleich_357 import _client, _jpeg, _one, _setup, _tour
from app import db, tagebuch_abgleich as tb

# (Tagebuch, Server, Basis) -> (Status, Text im Tagebuch danach, Text am Server danach)
VERTRAG = [
    (("Schön hier", "Schön hier", None), ("gleich", "Schön hier", "Schön hier")),
    (("", "", None), ("gleich", "", "")),
    (("Gipfel 🏔", "Gipfel 🏔", "Alt"), ("gleich", "Gipfel 🏔", "Gipfel 🏔")),
    (("Aussicht", "", None), ("zum_server", "Aussicht", "Aussicht")),
    (("", "Gipfelkreuz", None), ("zum_tagebuch", "Gipfelkreuz", "Gipfelkreuz")),
    (("Neu am Handy", "Alt", "Alt"), ("zum_server", "Neu am Handy", "Neu am Handy")),
    (("Alt", "Neu im Browser", "Alt"), ("zum_tagebuch", "Neu im Browser", "Neu im Browser")),
    (("Handy", "Browser", "Alt"), ("zusammengefuehrt", "Browser\n\nHandy", "Browser\n\nHandy")),
    (("Handy", "Browser", None), ("zusammengefuehrt", "Browser\n\nHandy", "Browser\n\nHandy")),
    (("Aussicht und mehr", "Aussicht", None), ("zum_server", "Aussicht und mehr", "Aussicht und mehr")),
    (("Aussicht", "Aussicht und mehr", None), ("zum_tagebuch", "Aussicht und mehr", "Aussicht und mehr")),
    (("Alt", "", "Alt"), ("server_geloescht", "", "")),
    (("Neu", "", "Alt"), ("zum_server", "Neu", "Neu")),
    (("Alt", "", None), ("zum_server", "Alt", "Alt")),
    (("", "Alt", "Alt"), ("tagebuch_geloescht", "", "")),
    (("", "Neu", "Alt"), ("zum_tagebuch", "Neu", "Neu")),
    (("", "Alt", None), ("zum_tagebuch", "Alt", "Alt")),
    (("a" * 300, "b" * 300, "c"), ("zu_lang", "a" * 300, "b" * 300)),
    (("A  \r\nB\t\n\n\n\nC", "A\nB\n\nC", None), ("gleich", "A\nB\n\nC", "A\nB\n\nC")),
]
# GET /api/tours/{id}/tagebuch: ein Foto (Ausschnitt) und die Merkmale; POST /api/tours/{id}/kommentare: Anfrage und Antwort
BEISPIEL_FOTO = {"id": 812, "taken_ts": 1782892800, "lat": 47.5, "lng": 11.25, "size": 412345, "v": "3f9a", "video": False, "fp": "c3c3", "sha1": "9b1e",
                 "ref": "a1aaaaaaaaaaaaaaaaaa", "name": "IMG_1.jpg", "kommentar": "Blick zum Gipfel"}
BEISPIEL_ANFRAGE = {"fotos": [{"id": 812, "text": "Blick zum Gipfel, nachmittags", "basis": "Blick zum Gipfel"}, {"id": 814, "text": "", "basis": "Rast"}, {"id": 999, "text": "x", "basis": None}]}
BEISPIEL_ANTWORT = {"ergebnis": [{"id": 812, "status": "zum_server", "text": "Blick zum Gipfel, nachmittags"}, {"id": 814, "status": "tagebuch_geloescht", "text": ""},
                                  {"id": 999, "status": "unbekannt", "text": ""}]}


def _exec(c, sql, args=()):
    """Schreiben in der Datenbank des angemeldeten Benutzers."""
    from app import ctx
    with ctx.as_user(c.get("/api/me").json()["user"]["uid"]):
        db.execute(sql, args)


@pytest.mark.parametrize("args,erwartet", VERTRAG)
def test_regel_vertrag(args, erwartet):
    assert tb.komm_regel(*args) == erwartet


def test_regel_nie_stillschweigend_verlieren():
    """Jeder nicht leere Text steht nach dem Abgleich noch irgendwo (oder beide Seiten sind unverändert); gelöscht wird nur bei eindeutiger Löschung."""
    texte = ["", "Alt", "Neu", "Alt und mehr", "Mehr"]
    for a in texte:
        for s in texte:
            for b in [None] + texte:
                st, a2, s2 = tb.komm_regel(a, s, b)
                if st == "zu_lang":
                    assert (a2, s2) == (a, s)
                elif st in ("server_geloescht", "tagebuch_geloescht"):
                    assert b and (a2, s2) == ("", "") and ((st == "server_geloescht" and a == b and s == "") or (st == "tagebuch_geloescht" and s == b and a == ""))
                else:
                    assert a2 == s2
                    for t in (a, s):
                        assert not t or t in a2 or st == "zum_tagebuch" and t == a and b == a or st == "zum_server" and t == s and b == s, (a, s, b, st, a2)


def test_beispiel_nutzlast():
    with _client() as c:
        _setup(c)
        tid = _tour(c)
        p1 = c.post(f"/api/tours/{tid}/photo", files={"file": ("IMG_1.jpg", _jpeg(exif_time="2026:07:01 10:00:10"), "image/jpeg")}, data={"ref": "a1aaaaaaaaaaaaaaaaaa"}).json()["id"]
        p2 = c.post(f"/api/tours/{tid}/photo", files={"file": ("IMG_2.jpg", _jpeg(color=(9, 9, 9), exif_time="2026:07:01 10:05:10"), "image/jpeg")}).json()["id"]
        c.post(f"/api/photos/{p1}/comments", json={"text": "Blick zum Gipfel"})
        c.post(f"/api/photos/{p2}/comments", json={"text": "Rast"})
        d = c.get(f"/api/tours/{tid}/tagebuch").json()
        assert d["kommentare"] == 1 and d["grenzen"]["kommentar_zeichen"] == 500
        f1 = [f for f in d["fotos"] if f["id"] == p1][0]
        assert set(BEISPIEL_FOTO) == set(f1) and f1["kommentar"] == BEISPIEL_FOTO["kommentar"] and f1["ref"] == BEISPIEL_FOTO["ref"]      # gleiche Felder wie im Beispiel
        anfr = {"fotos": [dict(e, id={812: p1, 814: p2}.get(e["id"], e["id"])) for e in BEISPIEL_ANFRAGE["fotos"]]}
        r = c.post(f"/api/tours/{tid}/kommentare", json=anfr)
        assert r.status_code == 200
        erw = {"ergebnis": [dict(e, id={812: p1, 814: p2}.get(e["id"], e["id"])) for e in BEISPIEL_ANTWORT["ergebnis"]]}
        assert r.json() == erw
        assert [x["text"] for x in c.get(f"/api/photos/{p1}/comments").json()] == ["Blick zum Gipfel, nachmittags"]
        assert c.get(f"/api/photos/{p2}/comments").json() == []                      # eindeutig gelöscht (Server hatte genau den gemeinsamen Stand)


def test_schreiben_regeln_und_gaeste():
    with _client() as c:
        _setup(c)
        tid = _tour(c)
        pid = c.post(f"/api/tours/{tid}/photo", files={"file": ("a.jpg", _jpeg(exif_time="2026:07:01 10:00:10"), "image/jpeg")}).json()["id"]
        post = lambda text, basis=None, i=None: c.post(f"/api/tours/{tid}/kommentare", json={"fotos": [{"id": i or pid, "text": text, "basis": basis}]})
        # neu: Verfasser = angemeldeter Name (kein Gast), Zeit gesetzt
        j = post("Vom Handy").json()["ergebnis"][0]
        assert j == {"id": pid, "status": "zum_server", "text": "Vom Handy"}
        k = c.get(f"/api/photos/{pid}/comments").json()
        assert len(k) == 1 and k[0]["text"] == "Vom Handy" and k[0]["author"] == "Max" and k[0]["ts"] > 1_700_000_000
        # Gast-Kommentar (neuer): bleibt in Meine Touren, erscheint nie im Abgleich, ändert den Stand nicht
        _exec(c, "INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,?,?,?)", (pid, k[0]["ts"] + 50, "Oma (Gast)", "Schön!"))
        d = c.get(f"/api/tours/{tid}/tagebuch").json()
        assert d["fotos"][0]["kommentar"] == "Vom Handy"
        st1 = c.get(f"/api/tagebuch/uebersicht?ids={tid}").json()[tid]["stand"]
        # ändern: Text neu, Zeit und Verfasser bleiben; der Gast-Kommentar bleibt unberührt
        assert post("Vom Handy, geändert", "Vom Handy").json()["ergebnis"][0]["status"] == "zum_server"
        k2 = c.get(f"/api/photos/{pid}/comments").json()
        assert [(x["text"], x["author"]) for x in k2] == [("Vom Handy, geändert", "Max"), ("Schön!", "Oma (Gast)")] and k2[0]["ts"] == k[0]["ts"]
        assert c.get(f"/api/tagebuch/uebersicht?ids={tid}").json()[tid]["stand"] != st1                      # Stand ändert sich mit dem eigenen Kommentar
        # Konflikt: Server hat sich geändert (Browser), Tagebuch auch → beides, an beiden Stellen derselbe Text
        c.put(f"/api/comments/{k2[0]['id']}", json={"text": "Im Browser geändert"})
        r = post("Am Handy geändert", "Vom Handy, geändert").json()["ergebnis"][0]
        assert r == {"id": pid, "status": "zusammengefuehrt", "text": "Im Browser geändert\n\nAm Handy geändert"}
        assert c.get(f"/api/tours/{tid}/tagebuch").json()["fotos"][0]["kommentar"] == "Im Browser geändert\n\nAm Handy geändert"
        # nochmal dasselbe: gleich, keine Dopplung
        assert post("Im Browser geändert\n\nAm Handy geändert", "Im Browser geändert\n\nAm Handy geändert").json()["ergebnis"][0]["status"] == "gleich"
        # leer löscht nie, wenn der Server Neueres hat (Basis anders); mit gleicher Basis löscht es genau den eigenen Kommentar, nicht den des Gastes
        assert post("", "ganz anders").json()["ergebnis"][0]["status"] == "zum_tagebuch"
        assert post("", None).json()["ergebnis"][0]["status"] == "zum_tagebuch"
        assert len(c.get(f"/api/photos/{pid}/comments").json()) == 2
        r = post("", "Im Browser geändert\n\nAm Handy geändert").json()["ergebnis"][0]
        assert r["status"] == "tagebuch_geloescht"
        assert [x["author"] for x in c.get(f"/api/photos/{pid}/comments").json()] == ["Oma (Gast)"]
        assert c.get(f"/api/tours/{tid}/tagebuch").json()["fotos"][0]["kommentar"] == ""
        # zu lang: nichts geschrieben
        assert post("x" * 501).json()["ergebnis"][0]["status"] == "zu_lang" and [x["author"] for x in c.get(f"/api/photos/{pid}/comments").json()] == ["Oma (Gast)"]
        # Steuerzeichen werden wie bei der Oberfläche bereinigt
        assert post("Zeile\x00 1  \r\nZeile 2\t").json()["ergebnis"][0]["text"] == "Zeile 1\nZeile 2"


def test_fehler_grenzen_rechte():
    with _client() as c:
        _setup(c)
        tid = _tour(c)
        pid = c.post(f"/api/tours/{tid}/photo", files={"file": ("a.jpg", _jpeg(exif_time="2026:07:01 10:00:10"), "image/jpeg")}).json()["id"]
        u = f"/api/tours/{tid}/kommentare"
        assert c.post(u, json={}).status_code == 400 and c.post(u, json={"fotos": "x"}).status_code == 400
        assert c.post(u, json={"fotos": [{"id": "a", "text": "x", "basis": None}]}).status_code == 400
        assert c.post(u, json={"fotos": [{"id": pid, "text": 5, "basis": None}]}).status_code == 400
        assert c.post(u, json={"fotos": [{"id": pid, "text": "x", "basis": 3}]}).status_code == 400
        assert c.post(u, json={"fotos": [{"id": pid, "text": "x"}] * (tb.KOMM_BATCH + 1)}).status_code == 413
        assert c.post("/api/tours/gibtsnicht/kommentare", json={"fotos": []}).status_code == 404
        assert c.post(u, json={"fotos": []}).json() == {"ergebnis": []}
        assert c.get(f"/api/photos/{pid}/comments").json() == []                  # nichts davon hat etwas geschrieben
        # Foto einer anderen Tour / in Meine Touren ausgeschlossen (manual=2): unbekannt, nichts geschrieben
        _exec(c, "UPDATE photos SET manual=2 WHERE id=?", (pid,))
        assert c.post(u, json={"fotos": [{"id": pid, "text": "x", "basis": None}]}).json()["ergebnis"][0]["status"] == "unbekannt"
        assert c.get(f"/api/photos/{pid}/comments").json() == []
        _exec(c, "UPDATE photos SET manual=1 WHERE id=?", (pid,))
        c.post(f"/api/photos/{pid}/comments", json={"text": "Max"})
        # Betrachter: liest den Kommentar, schreibt nie; anonym 401; anderes Konto 404
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        assert c.post("/api/users", json={"name": "Anna", "email": "anna@example.com", "password": "annas-pass1", "role": "user"}).status_code == 200
        v = _client()
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        assert v.get(f"/api/tours/{tid}/tagebuch").json()["fotos"][0]["kommentar"] == "Max"
        assert v.post(u, json={"fotos": [{"id": pid, "text": "Oma", "basis": None}]}).status_code == 403
        assert [x["text"] for x in c.get(f"/api/photos/{pid}/comments").json()] == ["Max"]
        a = _client()
        assert a.post("/api/login", json={"name": "anna", "password": "annas-pass1"}).status_code == 200
        assert a.post(u, json={"fotos": []}).status_code == 404
        assert _client().post(u, json={"fotos": []}).status_code == 401
        # Betrachter-Liste: der Pfad steht nicht in VIEWER_GET
        from app import main
        assert not main.VIEWER_GET.match(u)


def test_version_394():
    from pathlib import Path
    from app import config
    root = Path(__file__).resolve().parent.parent
    assert config.VERSION.startswith("3.105.2 · Meine Touren")
    assert 'SL_APPV = "3.105.2"' in (root / "app/static/js/54-ansichten.js").read_text(encoding="utf-8")
    assert '"mt-v238"' in (root / "app/static/sw.js").read_text(encoding="utf-8")
