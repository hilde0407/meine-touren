"""3.91.0 „Diashow als Familien-Abend“ (Server): Untertitel im gestreamten Bild (/cast/<Nr>.jpg?…&t=1), von der Signatur gedeckt, lokale Schrift, Kürzen mit „…“, Cache."""
import io
import time

from PIL import Image, ImageFont

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_fotostreifen_351 import _tour, _client, BASE
from app import cast, config, db, photos


def _gross(pid, farbe=(235, 235, 235), size=(1600, 1000)):
    """Foto-Datei durch ein großes, helles Bild ersetzen (Vorschau wird erst danach erzeugt)."""
    r = db.one("SELECT path FROM photos WHERE id=?", (pid,))
    Image.new("RGB", size, farbe).save(r["path"])


def _hell(b, box):
    im = Image.open(io.BytesIO(b)).convert("L").crop(box)
    return sum(im.tobytes()) / (im.width * im.height)


def _urls(c, ids, **k):
    return c.post("/api/cast/urls", json={"ids": ids, **k}).json()["urls"]


def test_version_391():
    assert config.VERSION.startswith("3.106.1 · Meine Touren")


def test_signatur_deckt_untertitel_ab():
    u, _ = cast.sign("", 5, sub=True)
    assert "&t=1&s=" in u
    q = dict(x.split("=") for x in u.split("?")[1].split("&"))
    assert cast.verify("", 5, q["z"], q["e"], q["s"], sub=1)
    assert not cast.verify("", 5, q["z"], q["e"], q["s"], sub=0)            # t entfernt
    o, _ = cast.sign("", 5)                                                 # ohne Untertitel: unverändertes Format, kein t
    assert "t=" not in o.replace("&e=", "&").split("?")[1].replace("s=", "")
    p = dict(x.split("=") for x in o.split("?")[1].split("&"))
    assert cast.verify("", 5, p["z"], p["e"], p["s"]) and not cast.verify("", 5, p["z"], p["e"], p["s"], sub=1)   # t nachträglich angefügt


def test_http_t_nicht_nachtraeglich_aenderbar():
    ids = _tour(n=1)
    with _client() as c:
        mit = _urls(c, ids, untertitel=True)[str(ids[0])]
        ohne = _urls(c, ids)[str(ids[0])]
        assert "&t=1&" in mit and "t=1" not in ohne
        assert c.get(mit).status_code == 200 and c.get(ohne).status_code == 200
        assert c.get(mit.replace("&t=1", "")).status_code == 403            # entfernt
        assert c.get(ohne.replace("&s=", "&t=1&s=")).status_code == 403     # angefügt
        assert c.get(mit.replace("&t=1", "&t=2")).status_code == 403
        assert c.post("/api/cast/urls", json={"ids": ids, "untertitel": "ja"}).status_code == 400


def test_balken_im_bild_ort_datum_kommentar():
    ids = _tour(n=2)
    pid = ids[0]
    _gross(pid)
    db.execute("INSERT INTO tour_geo(id,country,state,county,place,ts) VALUES('t1','DE','Hessen','X','Kronberg im Taunus',1)")
    db.execute("INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,?,?,?)", (pid, 1, "a", "alte Notiz"))
    db.execute("INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,?,?,?)", (pid, 2, "a", "Pause   am\nGipfel"))
    assert cast.untertitel_text(pid) == ("Kronberg im Taunus · 14.11.2023", "Pause am Gipfel")      # neuester Kommentar, Leerraum bereinigt
    with _client() as c:
        mit = c.get(_urls(c, [pid], untertitel=True)[str(pid)])
        ohne = c.get(_urls(c, [pid])[str(pid)])
    assert mit.status_code == 200 and mit.headers["content-type"] == "image/jpeg" and mit.headers["access-control-allow-origin"] == "*"
    a, b = Image.open(io.BytesIO(mit.content)), Image.open(io.BytesIO(ohne.content))
    assert a.size == b.size == (1600, 1000)
    w, h = a.size
    assert _hell(ohne.content, (0, h - 100, w, h)) > 220                                  # Original: hell
    assert _hell(mit.content, (0, h - 100, w, h)) < _hell(ohne.content, (0, h - 100, w, h)) - 40   # Balken unten ist deutlich dunkler
    assert abs(_hell(mit.content, (0, 0, w, h // 2)) - _hell(ohne.content, (0, 0, w, h // 2))) < 2      # oben unverändert
    assert _hell(mit.content, (0, h - 300, w, h - 190)) > 220 and _hell(mit.content, (0, h - 300, w, h - 190)) <= 235   # Balken ist dezent: nicht höher als ~15 %
    heller = max(Image.open(io.BytesIO(mit.content)).convert("L").crop((0, h - 100, w, h)).tobytes())
    assert heller > 200                                                                     # Text (weiß) auf dem Balken sichtbar


def test_ohne_text_bleibt_bild_unveraendert():
    ids = _tour(n=1)
    pid = ids[0]
    db.execute("UPDATE photos SET tour_id=NULL, taken_ts=NULL WHERE id=?", (pid,))
    assert cast.untertitel_text(pid) == ("", "")
    with _client() as c:
        mit = c.get(_urls(c, [pid], untertitel=True)[str(pid)])
        ohne = c.get(_urls(c, [pid])[str(pid)])
    assert mit.status_code == 200 and mit.content == ohne.content


def test_nur_datum_ort_faellt_auf_tourname():
    ids = _tour(n=1)
    z1, z2 = cast.untertitel_text(ids[0])
    assert z1 == "Tour t1 · 14.11.2023" and z2 == ""


def test_kuerzen_mit_punkten():
    f = cast._schrift(30, True)
    assert cast.kuerzen("Kurz", f, 500) == "Kurz"
    lang = "Ein sehr langer Kommentar " * 20
    k = cast.kuerzen(lang, f, 400)
    assert k.endswith("…") and f.getlength(k) <= 400 and len(k) < len(lang)
    assert cast.kuerzen("   ", f, 400) == "" and cast.kuerzen(None, f, 400) == ""
    assert cast.kuerzen("Wort", f, 1) == "…"                                               # nichts passt: nur Auslassung


def test_schrift_lokal():
    f = cast._schrift(24, True)
    assert isinstance(f, ImageFont.FreeTypeFont) and f.getlength("Bärenwäldchen ß é") > 50
    assert "fonts" in f.path.lower()                                                        # Datei auf diesem Rechner, nie aus dem Netz
    assert isinstance(cast._schrift(24), ImageFont.FreeTypeFont)


def test_lange_texte_im_bild_und_cache():
    ids = _tour(n=1)
    pid = ids[0]
    _gross(pid, size=(640, 400))
    db.execute("INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,?,?,?)", (pid, 1, "a", "Lorem ipsum " * 80))
    with _client() as c:
        u = _urls(c, [pid], untertitel=True)[str(pid)]
        r = c.get(u)
        assert r.status_code == 200 and Image.open(io.BytesIO(r.content)).size == (640, 400)
        n = len(list((config.CACHE_DIR / "cast").rglob("*.jpg")))
        assert n == 1
        assert c.get(u).content == r.content and len(list((config.CACHE_DIR / "cast").rglob("*.jpg"))) == 1     # Cache wiederverwendet
        db.execute("INSERT INTO photo_comments(photo_id,ts,author,text) VALUES(?,?,?,?)", (pid, 9, "a", "Neu"))
        assert c.get(u).status_code == 200 and len(list((config.CACHE_DIR / "cast").rglob("*.jpg"))) == 2        # neuer Text, neues Bild


def test_abgelaufen_und_versteckt_wie_bisher():
    ids = _tour(n=1)
    with _client() as c:
        u, _ = cast.sign("", ids[0], now=time.time() - 7 * 3600, sub=True)
        assert c.get(u).status_code == 403
        db.execute("UPDATE photos SET manual=2 WHERE id=?", (ids[0],))
        assert c.get(cast.sign("", ids[0], sub=True)[0]).status_code == 404
