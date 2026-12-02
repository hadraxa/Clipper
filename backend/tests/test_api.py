from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "Clipper API"


def test_hello_default() -> None:
    response = client.get("/api/hello")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, world!"}


def test_hello_with_name() -> None:
    response = client.get("/api/hello", params={"name": "Clipper"})
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, Clipper!"}