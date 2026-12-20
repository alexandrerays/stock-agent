from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_ping_returns_ok():
    response = client.get("/ping")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert isinstance(body["agent_ready"], bool)
    assert isinstance(body["knowledge_base_ready"], bool)
