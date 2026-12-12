"""3.106.1: Docker-Image vertraut keinem Absender-Header von sich aus; Webhook-Adresse nur für Administratoren."""
from pathlib import Path

from fastapi.testclient import TestClient
from tests.test_core import fresh      # noqa: F401  (Fixture)

WURZEL = Path(__file__).resolve().parent.parent


def test_dockerfile_ohne_vertrauen_in_x_forwarded_for():
    """Sonst wählt jeder Absender seine Adresse frei und umgeht die Anmeldesperre (je Name und Adresse)."""
    d = (WURZEL / "Dockerfile").read_text()
    cmd = [z for z in d.splitlines() if z.startswith("CMD")][0]
    assert "forwarded-allow-ips" not in cmd and "--proxy-headers" not in cmd, cmd


def test_tailscale_compose_setzt_trust_proxy():
    assert 'TRUST_PROXY: "1"' in (WURZEL / "docker-compose.tailscale.yml").read_text()


def test_webhook_adresse_nur_admin(fresh):      # noqa: F811
    from app import main
    a = TestClient(main.app)
    assert a.post("/api/setup", json={"name": "Chef", "password": "geheim1234", "email": "c@example.com"}).status_code == 200
    assert a.post("/api/users", json={"name": "Anna", "password": "geheim5678", "role": "user", "email": "a@example.com"}).status_code == 200
    assert a.post("/api/settings", json={"notify_url": "https://ntfy.example.org/touren"}).status_code == 200
    assert a.get("/api/settings").json()["notify_url"] == "https://ntfy.example.org/touren"
    b = TestClient(main.app)
    assert b.post("/api/login", json={"name": "Anna", "password": "geheim5678"}).status_code == 200
    assert b.post("/api/settings", json={"notify_url": "http://192.168.0.1/intern"}).status_code == 200
    assert b.get("/api/settings").json()["notify_url"] == ""        # Anna hat ihre eigene Datenbank; die Adresse wurde nicht übernommen
