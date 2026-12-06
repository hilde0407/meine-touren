"""3.93.0 Kommentar zu Fotos (Server): ändern (PUT), Länge, Steuerzeichen, Rechte der Betrachter, Aufräumen, Untertitel mit geändertem Kommentar, Sicherung/Wiederherstellung."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_teilen import _gpx
from tests.test_wiederherstellung_340 import bak  # noqa: F401  (Fixture: Sicherungsordner je Test)

ROOT = Path(__file__).resolve().parent.parent


def _foto(pfad="/x/k393.jpg", tour="kt393"):
    from app import db
    db.execute("INSERT INTO photos(path,taken_ts,tour_id) VALUES(?,1,?)", (pfad, tour))
    return db.one("SELECT id FROM photos WHERE path=?", (pfad,))["id"]


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def test_version_393():
    from app import config
    assert config.VERSION.startswith("3.105.4 · Meine Touren")
    assert 'SL_APPV = "3.105.4"' in (ROOT / "app/static/js/54-ansichten.js").read_text(encoding="utf-8")
    assert '"mt-v240"' in (ROOT / "app/static/sw.js").read_text(encoding="utf-8")


def test_aendern_behaelt_zeit_und_verfasser():
    c = _client()
    pid = _foto()
    r = c.post(f"/api/photos/{pid}/comments", json={"text": "Erster"}).json()
    c.post(f"/api/photos/{pid}/comments", json={"text": "Zweiter"})
    g = c.put(f"/api/comments/{r['id']}", json={"text": "  Erster, geändert  "})
    assert g.status_code == 200 and g.json() == {**r, "text": "Erster, geändert"}
    assert [x["text"] for x in c.get(f"/api/photos/{pid}/comments").json()] == ["Erster, geändert", "Zweiter"]       # Reihenfolge unverändert
    assert c.put(f"/api/comments/{r['id']}", json={"text": "   "}).status_code == 400
    assert c.put("/api/comments/99999", json={"text": "x"}).status_code == 404
    assert c.put(f"/api/comments/{r['id']}", content="kein json").status_code == 400
    assert c.get(f"/api/photos/{pid}/comments").json()[0]["text"] == "Erster, geändert"                              # ungültige Eingaben ändern nichts


def test_laenge_500_und_steuerzeichen():
    c = _client()
    pid = _foto()
    r = c.post(f"/api/photos/{pid}/comments", json={"text": "ä" * 800}).json()
    assert len(r["text"]) == 500
    g = c.put(f"/api/comments/{r['id']}", json={"text": "x" * 501}).json()
    assert len(g["text"]) == 500
    t = c.put(f"/api/comments/{r['id']}", json={"text": "Zeile 1\r\n\r\n\r\n\r\nZeile\x00 2\x07\t Ende  "}).json()["text"]
    assert t == "Zeile 1\n\nZeile 2  Ende"
    assert c.post(f"/api/photos/{pid}/comments", json={"text": "\x00\x07 \n"}).status_code == 400                    # nur Steuerzeichen = leer


def test_html_bleibt_text():
    """Der Server speichert den Text unverändert (kein Umbau); maskiert wird bei der Anzeige (textContent) – siehe UI-Test."""
    c = _client()
    pid = _foto()
    r = c.post(f"/api/photos/{pid}/comments", json={"text": "<img src=x onerror=alert(1)> & <b>"}).json()
    assert c.get(f"/api/photos/{pid}/comments").json()[0]["text"] == r["text"] == "<img src=x onerror=alert(1)> & <b>"


def test_betrachter_sieht_darf_nicht_aendern():
    from app import db
    pid = _foto("/x/k393v.jpg", "kt393v")
    with _client() as c:
        c.post("/api/setup", json={"name": "Max", "email": "max@example.com", "password": "geheim1234"})
        k = c.post(f"/api/photos/{pid}/comments", json={"text": "Schön hier"}).json()
        assert c.post("/api/users", json={"name": "Oma", "email": "oma@example.com", "password": "omas-pass12", "role": "viewer"}).status_code == 200
        v = _client()
        assert v.post("/api/login", json={"name": "oma", "password": "omas-pass12"}).status_code == 200
        g = v.get(f"/api/photos/{pid}/comments")
        assert g.status_code == 200 and g.json()[0]["text"] == "Schön hier"                                          # ansehen: ja
        assert v.post(f"/api/photos/{pid}/comments", json={"text": "x"}).status_code == 403
        assert v.put(f"/api/comments/{k['id']}", json={"text": "x"}).status_code == 403
        assert v.delete(f"/api/comments/{k['id']}").status_code == 403
        assert [x["text"] for x in c.get(f"/api/photos/{pid}/comments").json()] == ["Schön hier"]
        assert c.delete(f"/api/comments/{k['id']}").status_code == 200 and c.get(f"/api/photos/{pid}/comments").json() == []
        assert db.one("SELECT COUNT(*) n FROM photo_comments")["n"] == 0


def test_kommentare_verschwinden_mit_dem_foto():
    from app import db, photos
    c = _client()
    a, b, d = _foto("/x/a393.jpg"), _foto("/x/b393.jpg"), _foto("/x/c393.jpg")
    for p in (a, b, d):
        c.post(f"/api/photos/{p}/comments", json={"text": f"zu {p}"})
    photos.delete_photos([a])
    db.execute("DELETE FROM photos WHERE id=?", (b,))                      # z. B. doppeltes Foto (dedupe) oder verschwundene Datei
    photos.comments_aufraeumen()
    rest = db.query("SELECT photo_id FROM photo_comments")
    assert [r["photo_id"] for r in rest] == [d]


def test_tour_loeschen_behaelt_fotos_und_kommentare():
    """Eine gelöschte Tour löscht keine Fotos – ihre Kommentare bleiben am Foto (Foto ohne Tour)."""
    from app import db, tracks, more
    tracks.adopt(_gpx(), "g.gpx", name="Gipfeltour", ident="g393")
    c = _client()
    pid = _foto("/x/t393.jpg", "g393")
    c.post(f"/api/photos/{pid}/comments", json={"text": "Gipfelglück"})
    more.delete_tour("g393")
    assert db.one("SELECT 1 x FROM photos WHERE id=?", (pid,))
    assert [x["text"] for x in c.get(f"/api/photos/{pid}/comments").json()] == ["Gipfelglück"]


def test_untertitel_zeigt_geaenderten_kommentar():
    from app import cast
    c = _client()
    pid = _foto()
    r = c.post(f"/api/photos/{pid}/comments", json={"text": "Alt"}).json()
    assert cast.untertitel_text(pid)[1] == "Alt"
    c.put(f"/api/comments/{r['id']}", json={"text": "Neu geschrieben"})
    assert cast.untertitel_text(pid)[1] == "Neu geschrieben"
    c.delete(f"/api/comments/{r['id']}")
    assert cast.untertitel_text(pid)[1] == ""


def test_sicherung_und_wiederherstellung_nehmen_kommentare_mit(bak):
    """Echter Rundlauf: Sicherung anlegen, Kommentar ändern und einen neuen anlegen, aus der Sicherung wiederherstellen – es gilt der Stand der Sicherung."""
    from app import db, extras
    from tests.test_wiederherstellung_340 import _check, _run, _sid
    c = _client()
    pid = _foto()
    k = c.post(f"/api/photos/{pid}/comments", json={"text": "Vor der Sicherung"}).json()
    c.put(f"/api/comments/{k['id']}", json={"text": "Geändert vor der Sicherung"})
    p = extras.make_backup(str(bak))
    c.put(f"/api/comments/{k['id']}", json={"text": "Danach noch einmal geändert"})
    c.post(f"/api/photos/{pid}/comments", json={"text": "Erst nach der Sicherung"})
    _run(c, _check(c, _sid(p)))
    assert [(r["id"], r["text"], r["ts"]) for r in db.query("SELECT id,text,ts FROM photo_comments")] == [(k["id"], "Geändert vor der Sicherung", k["ts"])]
