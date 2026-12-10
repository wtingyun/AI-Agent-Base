from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_root():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "service" in resp.json()
