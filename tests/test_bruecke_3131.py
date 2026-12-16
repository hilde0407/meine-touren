"""3.113.1 – Härtung der JavaScript-Brücke (Sicherheitsbericht 2026-12, MT-06): Brücken nur für eigene Seiten.
Reine Java-Logik (BrueckenWaechter) wird übersetzt und geprüft; die Verdrahtung in MainActivity/CastBridge und die CSP (kein Frame) statisch bzw. über den Server."""
import re
import shutil
import subprocess
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401,E402

ROOT = Path(__file__).resolve().parent.parent
JAVA = ROOT / "android/app/src/main/java/de/meinetouren/app"
ST = ROOT / "app" / "static"


@pytest.mark.skipif(not shutil.which("javac"), reason="kein JDK")
def test_bruecken_waechter_java(tmp_path):
    subprocess.run(["javac", "-d", str(tmp_path), str(JAVA / "UrlScope.java"), str(JAVA / "BrueckenWaechter.java"), str(ROOT / "tests/android/BrueckenWaechterCheck.java")], check=True)
    r = subprocess.run(["java", "-cp", str(tmp_path), "de.meinetouren.app.BrueckenWaechterCheck"], capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0 and "OK" in r.stdout, r.stdout + r.stderr
    assert "BrueckenWaechterCheck" in (ROOT / ".github/workflows/android.yml").read_text(encoding="utf8")


def test_mainactivity_verdrahtung():
    t = (JAVA / "MainActivity.java").read_text(encoding="utf-8")
    assert "new BrueckenWaechter()" in t and "onPageStarted" in t and "onPageFinished" in t
    assert 'removeJavascriptInterface("MTApp")' in t and 'removeJavascriptInterface("MTCast")' in t
    assert "BrueckenWaechter.fremdesDokument(" in t and "BrueckenWaechter.externOk(" in t and "BrueckenWaechter.openUrlOk(" in t
    assert 'startsWith("file:///android_asset/")' not in t, "nur setup.html/error.html (assetSeite)"
    assert "setAllowFileAccess(false)" in t and "setSupportMultipleWindows(false)" in t
    # jede Brückenmethode prüft die Sperre (Bridge und MTCast)
    br = t[t.index("public class Bridge"):]
    n = br.count("@JavascriptInterface")
    assert n >= 40 and br.count("waechter.fremd()") >= n, (n, br.count("waechter.fremd()"))
    c = (JAVA / "CastBridge.java").read_text(encoding="utf-8")
    assert c.count("@JavascriptInterface") == c.count("gesperrt()") - 1 and "cast.sperre = waechter::fremd" in t
    # Ziel des Teilen-Ziels kommt aus der Serverantwort: nur im eigenen Ursprung laden
    assert "UrlScope.inScope(go, server())" in t


def test_keine_frames_in_der_oberflaeche():
    """Voraussetzung für frame-src 'none': keine eigene Funktion nutzt <iframe>/<object>/<embed>."""
    for f in list(ST.glob("*.html")) + list((ST / "js").glob("*.js")):
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"<iframe|createElement\(['\"]iframe|<object\b|<embed\b|<frame\b", t, re.I), f.name


def test_csp_ohne_frames():
    from fastapi.testclient import TestClient
    from app import main
    c = TestClient(main.app)
    for p in ("/", "/index.html", "/share.html", "/show.html", "/rueckblick.html", "/reset.html", "/s/gibtsnicht"):
        h = c.get(p).headers
        csp = h["content-security-policy"]
        assert "frame-src 'none'" in csp and "frame-ancestors 'none'" in csp and "object-src 'none'" in csp and "base-uri 'self'" in csp and "form-action 'self'" in csp, p
        assert h["x-frame-options"] == "DENY", p
    sl = c.get("/slideshow.html").headers["content-security-policy"]
    assert "frame-ancestors 'none'" in sl and "frame-src" not in sl
