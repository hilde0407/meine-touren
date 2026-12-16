"""3.114.0 – Android-Zielniveau 36: Gradle/Manifest/Workflow, Rand-zu-Rand-Rahmen und Zurück-Rückruf (statisch) und die Rechenregeln (reines Java)."""
import re
import shutil
import subprocess
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "android/app/src/main/java/de/meinetouren/app"


def test_gradle_ziel_36():
    g = (ROOT / "android/app/build.gradle").read_text(encoding="utf8")
    assert re.search(r"^\s*compileSdk 36\b", g, re.M) and re.search(r"^\s*targetSdk 36\b", g, re.M) and re.search(r"^\s*minSdk 26\b", g, re.M)
    assert "version '8.10.1'" in (ROOT / "android/build.gradle").read_text(encoding="utf8")      # erste AGP-Reihe mit API 36, verlangt Gradle 8.11.1
    wf = (ROOT / ".github/workflows/android.yml").read_text(encoding="utf8")
    assert 'gradle-version: "8.11.1"' in wf and "platforms;android-36" in wf and "RandRegelnCheck" in wf and 'java-version: "17"' in wf
    soll = (ROOT / "tools/wartung_soll.json").read_text(encoding="utf8")
    assert '"ziel_sdk_pflicht": 36' in soll and '"compile_sdk_empfohlen": 36' in soll


def test_manifest_zurueck_und_dienst():
    m = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf8")
    assert 'android:enableOnBackInvokedCallback="true"' in m
    assert 'android:foregroundServiceType="location"' in m and "FOREGROUND_SERVICE_LOCATION" in m and "dataSync" not in m      # kein dataSync: keine Zeitgrenze ab Android 15
    assert "BOOT_COMPLETED" not in m and "SCHEDULE_EXACT_ALARM" not in m and "screenOrientation" not in m


def test_rand_rahmen_und_zurueck():
    ma = (D / "MainActivity.java").read_text(encoding="utf8")
    assert "new Raender(this, web)" in ma and "setContentView(raender.wurzel()" in ma
    assert "registerOnBackInvokedCallback" in ma and "RandRegeln.rueckrufNoetig(customView != null, web.canGoBack())" in ma
    assert "doUpdateVisitedHistory" in ma and ma.count("zurueckRegeln();") >= 5
    assert "public void onBackPressed()" in ma      # bis Android 12 und als Ziel des Rückrufs
    r = (D / "Raender.java").read_text(encoding="utf8")
    assert "SDK_INT >= 35" in r and "android.R.attr.statusBarColor" in r and "WindowInsets.Type.ime()" in r and "WindowInsets.CONSUMED" in r


@pytest.mark.skipif(not shutil.which("javac"), reason="kein JDK")
def test_rand_regeln_java(tmp_path):
    subprocess.run(["javac", "-d", str(tmp_path), str(D / "RandRegeln.java"), str(ROOT / "tests/android/RandRegelnCheck.java")], check=True)
    r = subprocess.run(["java", "-cp", str(tmp_path), "de.meinetouren.app.RandRegelnCheck"], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0 and "OK" in r.stdout, r.stdout + r.stderr
