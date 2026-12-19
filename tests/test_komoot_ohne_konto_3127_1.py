"""3.127.1: Tägliche Aktualisierung ohne Komoot-Konto überspringt nur Touren/Strecken; Komoot-403 hat einen klaren Text."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, sync, komoot, routes


def test_ohne_konto_nur_komoot_uebersprungen(tmp_path, monkeypatch):
    monkeypatch.setenv("MT_DATA", str(tmp_path))
    aufrufe, logs = [], []
    monkeypatch.setattr(db, "get", lambda k, d=None: None)
    monkeypatch.setattr(sync, "_komoot", lambda *a, **k: aufrufe.append("komoot") or (_ for _ in ()).throw(AssertionError("kein Login ohne Konto")))
    monkeypatch.setattr(sync, "log", lambda m: logs.append(m))
    monkeypatch.setattr(sync, "import_inbox", lambda: aufrufe.append("inbox"))
    monkeypatch.setattr(sync, "check_zepp", lambda: aufrufe.append("zepp"))
    try:
        sync.refresh_all()
    except Exception:  # noqa  (spätere Schritte brauchen eine Datenbank; wichtig ist nur, dass Komoot übersprungen wurde)
        pass
    assert "komoot" not in aufrufe and "inbox" in aufrufe
    assert any("Komoot nicht eingerichtet" in m for m in logs)


def test_403_klarer_text(monkeypatch):
    class R:
        status_code = 403
    monkeypatch.setattr(komoot.requests, "get", lambda *a, **k: R())
    try:
        komoot.Komoot("a@b.c", "pw-geheim").login()
        assert False
    except komoot.KomootError as e:
        assert "403" in str(e) and "sperrt" in str(e) and "pw-geheim" not in str(e)
