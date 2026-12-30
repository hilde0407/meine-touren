"""3.133.2: Lokal gespeicherte, nach Komoot hochgeladene Touren lassen sich dort mit umbenennen (unter der Komoot-Kennung)."""
import time

from app import db, portals, sync


class Fake:
    def __init__(self):
        self.calls = []

    def rename(self, tid, name):
        self.calls.append((tid, name))


def _tour(tid, source="local"):
    db.init()
    db.execute("DELETE FROM tours WHERE id=?", (tid,))
    db.execute("DELETE FROM tour_uploads WHERE tour_id=?", (tid,))
    db.execute("INSERT INTO tours(id,name,source,start_ts) VALUES(?,?,?,?)", (tid, "Alt", source, int(time.time())))


def test_hochgeladene_lokale_tour_wird_bei_komoot_umbenannt(monkeypatch):
    fake = Fake()
    monkeypatch.setattr(sync, "_komoot", lambda: fake)
    _tour("z31332a")
    portals.record("z31332a", "komoot", "uploaded", remote="4711")
    assert sync.rename_tour("z31332a", "Neu", True) == (True, "")
    assert fake.calls == [("4711", "Neu")]
    assert db.one("SELECT name FROM tours WHERE id=?", ("z31332a",))["name"] == "Neu"


def test_ohne_upload_oder_ohne_haken_bleibt_komoot_unberuehrt(monkeypatch):
    fake = Fake()
    monkeypatch.setattr(sync, "_komoot", lambda: fake)
    _tour("z31332b")
    assert sync.rename_tour("z31332b", "Neu", True) == (False, "")
    portals.record("z31332b", "komoot", "error", msg="x")
    assert sync.rename_tour("z31332b", "Neu 2", True) == (False, "")
    portals.record("z31332b", "komoot", "uploaded", remote="4712")
    assert sync.rename_tour("z31332b", "Neu 3", False) == (False, "")
    assert fake.calls == []
