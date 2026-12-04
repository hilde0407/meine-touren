"""3.82.2 – Fernseher: Fehlerursache sichtbar (Versionsstellen, Android-Brücke statisch, Seite) und Foto-Adresse für Chromecast-Empfänger (HEAD, Preflight, Range)."""
from pathlib import Path

from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_fotostreifen_351 import _tour, _client

ROOT = Path(__file__).resolve().parent.parent
J = ROOT / "android/app/src/main/java/de/meinetouren/app"


def test_version_3822():
    from app import config
    assert config.VERSION.startswith("3.101.0 · Meine Touren")
    assert 'SL_APPV = "3.101.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v232"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.85.1.md").read_text(encoding="utf-8").startswith("# 3.85.1")
    assert "Version 3.85.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.85.1" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")


def test_foto_adresse_head_preflight_range():
    ids = _tour(n=1)
    with _client() as c:
        u = c.post("/api/cast/urls", json={"ids": [ids[0]]}).json()["urls"][str(ids[0])]
        g = c.get(u)
        assert g.status_code == 200 and g.headers["content-type"] == "image/jpeg" and g.headers["accept-ranges"] == "bytes"
        h = c.head(u)
        assert h.status_code == 200 and h.headers["content-type"] == "image/jpeg" and h.headers["access-control-allow-origin"] == "*"
        assert int(h.headers["content-length"]) == len(g.content) and h.content == b""
        o = c.options(u, headers={"Origin": "https://www.gstatic.com", "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "range"})
        assert o.status_code in (200, 204) and o.headers["access-control-allow-origin"] == "*"
        assert "HEAD" in o.headers["access-control-allow-methods"] and "range" in o.headers["access-control-allow-headers"].lower()
        r = c.get(u, headers={"Range": "bytes=0-99"})
        assert r.status_code == 206 and len(r.content) == 100 and r.headers["content-range"].startswith("bytes 0-99/")
        assert r.headers["access-control-allow-origin"] == "*" and "content-range" in r.headers["access-control-expose-headers"].lower()
        assert "content-length" in g.headers["access-control-expose-headers"].lower()
        # Fehlerantworten tragen CORS ebenfalls (sonst sieht der Empfänger nur „Netzwerkfehler“ statt 403)
        bad = c.get(u.split("?")[0] + "?u=x&z=1920&e=1&s=" + "0" * 40)
        assert bad.status_code == 403 and bad.headers["access-control-allow-origin"] == "*"


def test_android_fehlerursache_statisch():
    b = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "r.getStatus().getStatusCode()" in b and "CastRegeln.urlOhneAbfrage(url)" in b
    assert 'AppLog.log("Cast: Laden ' in b and "getIdleReason()" in b and "getCustomData()" in b
    assert 'melde("verbunden", geraet, "laden", ' in b
    r = (J / "CastRegeln.java").read_text(encoding="utf8")
    assert "static String urlOhneAbfrage(String url)" in r and "static String ladeDetail(" in r and "static String idleGrund(int" in r


def test_seite_zeigt_code():
    s = (ROOT / "app" / "static" / "js" / "seite-slideshow.js").read_text(encoding="utf-8")
    assert "(Code: ${code})" in s and "castFehler(d.detail)" in s
    n = (ROOT / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    assert "(Code: {}) || The TV cannot reach the server at {}. Check the home network address in Admin. (code: {}) || " in n


def test_nur_bildschirme_3824():
    """3.82.4: Geräte ohne Bildschirm (Lautsprecher, Audio-Gruppen): Filter im Auswahldialog, Prüfung nach dem Verbinden, Meldung in der Seite (4 Sprachen)."""
    b = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "extends MediaRouteChooserDialog" in b and "public void onFilterRoutes(List<MediaRouter.RouteInfo> routes)" in b
    assert "CastDevice.getFromBundle(ri.getExtras())" in b and "new NurBildschirme(ctx)" in b
    assert "hasCapability(CastDevice.CAPABILITY_VIDEO_OUT)" in b and 'melde("fehler", "", "kein-bildschirm")' in b
    assert b.index("if (keinBildschirm(s)) return;") > b.index("private void verbunden(CastSession s)")
    r = (J / "CastRegeln.java").read_text(encoding="utf8")
    assert "static boolean hatBildschirm(int faehigkeiten)" in r and "static boolean zeigeGeraet(boolean geraetBekannt, boolean bildschirm)" in r
    s = (ROOT / "app" / "static" / "js" / "seite-slideshow.js").read_text(encoding="utf-8")
    assert 'd.fehler === "kein-bildschirm") castNote(zus("Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher.")' in s
    n = (ROOT / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    assert ("Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher. || This device has no screen. Choose a TV. || "
            "Cet appareil n’a pas d’écran. Choisissez un téléviseur. || Este dispositivo no tiene pantalla. Elige un televisor.") in n


def test_ohne_telefon_3825():
    """3.82.5: Geräteauswahl ohne „Telefon“ (isDefault), unbekannte ausgeblendet, Rückfall bei leerer Liste (reine Regel in CastRegeln)."""
    b = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "ri.isDefault()" in b and "CastRegeln.zeigeListe(standard, bekannt, schirm)" in b and "routes.remove(i)" in b
    assert "isDeviceSpeaker" not in b and "isBluetooth" not in b
    r = (J / "CastRegeln.java").read_text(encoding="utf8")
    assert "static boolean zeigeRoute(boolean standard, boolean geraetBekannt, boolean bildschirm)" in r and "static boolean[] zeigeListe(" in r
    assert "static boolean zeigeRouteRueckfall(" in r
    t = (ROOT / "tests" / "android" / "CastRegelnCheck.java").read_text(encoding="utf8")
    assert "zeigeRoute" in t and "zeigeListe" in t
    d = (ROOT / "docs" / "versionen" / "3.82.5.md").read_text(encoding="utf-8")
    assert "Nicht auf Ger" in d and "Küche" in d
