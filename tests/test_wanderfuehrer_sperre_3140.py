"""3.140.0: Wanderführer, die nicht weitergegeben werden dürfen (Rother von selbst, andere einmalig von Hand)."""
from tests.test_core import fresh  # noqa: F401  (autouse: frische Datenbank je Test)
from tests.test_wanderfuehrer_373 import _client
from app import db, wf_pdf, wf_sperre


def _buch(name, titel="Runde"):
    return db.execute("INSERT INTO guide_tours(book,title,pts,km,up,beschr) VALUES(?,?,?,?,?,?)", (name, titel, "[[50.0,8.0],[50.01,8.0],[50.02,8.0]]", 2.2, 10, "Buchtext"))


def test_rother_ist_von_selbst_gesperrt():
    for n in ("Rother - Allgäu", "ROTHER Rügen", "Wanderführer (Rother)"):
        assert wf_sperre.verlag(n), n
    for n in ("Brother Trail", "Rotherbach", "Rheinsteig"):
        assert not wf_sperre.verlag(n), n


def test_export_pdf_umbenennen_verschieben():
    client = _client()
    r = _buch("Rother - Sperrtest")
    f = _buch("Freies Buch", "Andere Runde")
    h = _buch("Handgesperrt", "Dritte Runde")
    assert client.post("/api/guides/book/lock", json={"book": "Handgesperrt"}).status_code == 200
    d = client.get("/api/guides/export").json()
    namen = [b["name"] for b in d["buecher"]]
    assert "Freies Buch" in namen and "Rother - Sperrtest" not in namen and "Handgesperrt" not in namen
    assert {"Rother - Sperrtest", "Handgesperrt"} <= set(d["gesperrt"])
    assert "Sperrtest" not in client.get("/api/guides/export?download=1").text
    locked = {b["key"]: b["locked"] for b in client.get("/api/guides/progress").json()}
    assert locked["Rother - Sperrtest"] and locked["Handgesperrt"] and not locked["Freies Buch"]
    assert wf_pdf.buchtour(r) is None and wf_pdf.buchtour(h) is None and wf_pdf.buchtour(f)
    assert client.post("/api/guides/book/rename", json={"book": "Rother - Sperrtest", "name": "Sperrtest neu"}).status_code == 200
    assert wf_sperre.gesperrt("Sperrtest neu")
    assert client.post(f"/api/guides/tour/{h}", json={"book": "Freies Buch"}).status_code == 409
    assert client.post(f"/api/guides/tour/{h}", json={"book": "Sperrtest neu"}).status_code == 200
    # die Sperre überlebt das Löschen des Buchs
    client.delete("/api/guides/book:Sperrtest neu")
    assert wf_sperre.gesperrt("sperrtest  NEU")
