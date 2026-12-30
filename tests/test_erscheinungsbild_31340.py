"""3.134.0: Hell/dunkel hängt allein an der Klasse „dunkel“ (00-thema.js), damit die Auswahl „Erscheinungsbild“ überall wirkt."""
from pathlib import Path

ST = Path(__file__).resolve().parent.parent / "app" / "static"


def test_keine_eigene_systemabfrage_mehr():
    assert "@media (prefers-color-scheme" not in (ST / "style.css").read_text(encoding="utf-8").replace("@media(", "@media (")
    for f in (ST / "js").glob("*.js"):
        if f.name != "00-thema.js":
            assert "prefers-color-scheme" not in f.read_text(encoding="utf-8"), f.name


def test_thema_wird_vor_den_stilen_geladen():
    html = (ST / "index.html").read_text(encoding="utf-8")
    assert html.index('src="js/00-thema.js"') < html.index('href="style.css"')


def test_android_meldet_den_modus_des_handys():
    j = (ST.parent.parent / "android/app/src/main/java/de/meinetouren/app/MainActivity.java").read_text(encoding="utf-8")
    assert "boolean systemDunkel() { if (waechter.fremd())" in j and "new Event('mtsystem')" in j
