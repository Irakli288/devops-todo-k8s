import mongomock
import pytest

from app.main import create_app


@pytest.fixture()
def client():
    app = create_app(client=mongomock.MongoClient())
    app.testing = True
    return app.test_client()


def test_crud_cycle(client):
    assert client.get("/todos").get_json() == []

    created = client.post("/todos", json={"title": "Write report"})
    assert created.status_code == 201
    todo = created.get_json()
    assert todo["title"] == "Write report" and todo["done"] is False

    got = client.get(f"/todos/{todo['id']}")
    assert got.status_code == 200 and got.get_json()["id"] == todo["id"]

    updated = client.put(f"/todos/{todo['id']}", json={"done": True})
    assert updated.status_code == 200 and updated.get_json()["done"] is True

    assert len(client.get("/todos").get_json()) == 1

    assert client.delete(f"/todos/{todo['id']}").status_code == 204
    assert client.get(f"/todos/{todo['id']}").status_code == 404
    assert client.get("/todos").get_json() == []


def test_validation(client):
    assert client.post("/todos", json={}).status_code == 400
    assert client.post("/todos", json={"title": "  "}).status_code == 400
    todo = client.post("/todos", json={"title": "x"}).get_json()
    assert client.put(f"/todos/{todo['id']}", json={}).status_code == 400


def test_unknown_and_bad_ids(client):
    for path in ("/todos/123", "/todos/656565656565656565656565"):
        assert client.get(path).status_code == 404
        assert client.put(path, json={"done": True}).status_code == 404
        assert client.delete(path).status_code == 404


def test_health(client):
    body = client.get("/health").get_json()
    assert body["status"] == "ok"
