"""3.81.3 – Android-Teil von „Auf Fernseher streamen“ (statisch, ohne Gerät): Der Auswahldialog (AppCompatDialog) wird nie mit der nackten Activity gebaut,
sondern mit einem AppCompat-Theme-Kontext; Diagnose (Logzeile, Grund für die Seite); Seite zeigt den Grund."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
J = ROOT / "android/app/src/main/java/de/meinetouren/app"


def test_dialog_mit_appcompat_kontext():
    s = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "new NurBildschirme(ctx)" in s and "super(c)" in s
    assert not re.search(r"new MediaRouteChooserDialog\(\s*(act|this|MainActivity\.this)\s*\)", s)
    assert "new ContextThemeWrapper(act, themeRes)" in s and "import androidx.appcompat.view.ContextThemeWrapper;" in s
    assert "auswahl(R.style.MTCastTheme)" in s and "androidx.appcompat.R.style.Theme_AppCompat_Light_NoActionBar" in s
    assert "if (sel == null)" in s and "d.setRouteSelector(sel)" in s
    assert "AppLog.log(\"Cast: Geräteauswahl \" + CastRegeln.fehlerText(t))" in s
    assert 'melde("fehler", "", "nicht-verfuegbar", CastRegeln.klassenname(t))' in s


def test_theme_und_activity():
    st = (ROOT / "android/app/src/main/res/values/styles.xml").read_text(encoding="utf8")
    assert 'name="MTCastTheme"' in st and 'parent="Theme.AppCompat.Light.NoActionBar"' in st
    ma = (ROOT / "android/app/src/main/java/de/meinetouren/app/MainActivity.java").read_text(encoding="utf8")
    assert "extends Activity" in ma and "AppCompatActivity" not in ma
    assert "androidx.appcompat:appcompat" in (ROOT / "android/app/build.gradle").read_text(encoding="utf8")
    man = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf8")
    assert "OPTIONS_PROVIDER_CLASS_NAME" in man


def test_seite_zeigt_grund():
    js = (ROOT / "app/static/js/seite-slideshow.js").read_text(encoding="utf8")
    assert "d.detail" in js and "(Grund: ${grund})" in js
    i18n = (ROOT / "app/static/js/00-i18n-neu.js").read_text(encoding="utf8")
    assert "ist auf diesem Gerät nicht möglich. (Grund: {}) ||" in i18n


def test_keine_neue_berechtigung_noetig():
    """Code-Durchsicht 3.81.3: Das Cast SDK sucht Geräte per mDNS/Multicast im WLAN; dafür genügen die normalen (ohne Abfrage erteilten) Berechtigungen.
    Eine Laufzeitabfrage (Standort, NEARBY_WIFI_DEVICES) ist für die Geräteauswahl nicht vorgesehen; die App bleibt bei targetSdk 34."""
    man = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf8")
    assert "ACCESS_WIFI_STATE" in man and "CHANGE_WIFI_MULTICAST_STATE" in man
    assert "NEARBY_WIFI_DEVICES" not in man
    cb = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "requestPermissions" not in cb and "private final Activity act;" in cb


def test_dlna_3128():
    """3.129.0: DLNA/UPnP als zweiter Weg zum Fernseher (nur Android-App): Auswahlliste, Verbinden, Laden, Beenden; Regeln ohne Android-Klassen."""
    import re
    s = (J / "CastBridge.java").read_text(encoding="utf8")
    r = (J / "DlnaRegeln.java").read_text(encoding="utf8")
    n = (J / "Dlna.java").read_text(encoding="utf8")
    assert "fernseherWaehlen()" in s and "dlnaVerbinden(" in s and "dlnaLaden(" in s and "dlnaBeenden()" in s and "createMulticastLock" in s
    assert "Relais.quelle(url, server.get())" in s and "relais.bereitstellen(ip, jpg)" in s and "relais.stop();" in s and "dlnaBeenden();" in s
    assert re.search(r"^import android\.", r + n, re.M) is None
    assert "setInstanceFollowRedirects(false)" in n and "CastRegeln.istPrivat" in n and "MAX_ANTWORT" in n and "esc(" in r
    assert "urlOhneAbfrage(a[0])" in s and not re.search(r"AppLog\.log\([^;]*\burl\b(?!\w)[^;]*\);", (s + n).replace("CastRegeln.urlOhneAbfrage(url)", ""))
    wf = (ROOT / ".github/workflows/android.yml").read_text(encoding="utf8")
    assert "DlnaCheck" in wf
    assert "CHANGE_WIFI_MULTICAST_STATE" in (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf8")


def test_weitergabe_und_spiegeln_3130():
    """3.130.0: Google Cast und DLNA laufen über das Gerät; in der Liste gibt es „Bildschirm spiegeln …“."""
    s = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "else castLaden(url, t);" in s and "public boolean weitergabe()" in s and "android.settings.CAST_SETTINGS" in s and "Bildschirm spiegeln" in s
    assert "Access-Control-Allow-Origin: *" in (J / "Relais.java").read_text(encoding="utf8")
