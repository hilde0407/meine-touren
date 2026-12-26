"""3.82.1 – Diashow auf den Fernseher über die Heimnetz-Adresse: Versionsstellen, Einstellung, Android-Brücke (statisch), Seite."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
J = ROOT / "android/app/src/main/java/de/meinetouren/app"


def test_version_3821():
    from app import config
    assert config.VERSION.startswith("3.130.0 · Meine Touren")
    assert 'SL_APPV = "3.130.0"' in (ROOT / "app" / "static" / "js" / "54-ansichten.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v291"' in (ROOT / "app" / "static" / "sw.js").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "versionen" / "3.82.1.md").read_text(encoding="utf-8").startswith("# 3.82.1")
    assert "Version 3.82.1" in (ROOT / "docs" / "VERSIONSVERLAUF.md").read_text(encoding="utf-8")
    assert "3.82.1" in (ROOT / "docs" / "versionen" / "README.md").read_text(encoding="utf-8")


def test_einstellung_cast_basis():
    from app import config
    assert config.DEFAULTS["cast_basis"] == "" and "cast_basis" not in config.SECRET_KEYS


def test_android_bruecke_basis_statisch():
    b = (J / "CastBridge.java").read_text(encoding="utf8")
    assert "@JavascriptInterface\n    public String basis(String b, String quelle)" in b
    assert "Relais.quelle(url, server.get())" in b                                               # 3.130.0: das Gerät holt selbst, nur /cast/-Fotos des eigenen Servers
    assert "CastRegeln.fotoAdresse(q, b)" in (J / "Relais.java").read_text(encoding="utf8")
    assert 'CastRegeln.eigeneFotoAdresse(url, server.get())' not in b                          # nicht mehr nur die Server-Adresse der App
    r = (J / "CastRegeln.java").read_text(encoding="utf8")
    assert "static String basisGrund(String basis, boolean ausdruecklich)" in r and '"nicht-privat"' in r
    assert "[0-9]{1,12}" in r and "/cast/" in r                                                  # nur /cast/<Nr>.jpg-Pfade


def test_seite_nutzt_basis():
    s = (ROOT / "app" / "static" / "js" / "seite-slideshow.js").read_text(encoding="utf-8")
    assert 'cast.basis(castBasis, String(j.basis_quelle || ""))' in s and "castBasis || location.origin" in s
    assert "Der Fernseher erreicht den Server unter" in s and "Prüfe in der Verwaltung die Heimnetz-Adresse." in s
    n = (ROOT / "app" / "static" / "js" / "00-i18n-neu.js").read_text(encoding="utf-8")
    assert "Der Fernseher erreicht den Server unter {} nicht. Prüfe in der Verwaltung die Heimnetz-Adresse. || The TV cannot reach the server at {}." in n
