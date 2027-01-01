import pytest
from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def empty_store():
    main.items.clear()
    yield
    main.items.clear()


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_list_items_empty():
    r = client.get("/items")
    assert r.status_code == 200
    assert r.json() == []


def test_create_and_get_item():
    r = client.post("/items", json={"name": "pen", "price": 1.5})
    assert r.status_code == 201
    item = r.json()
    assert item["name"] == "pen" and item["price"] == 1.5 and item["description"] is None
    r = client.get(f"/items/{item['id']}")
    assert r.status_code == 200
    assert r.json() == item


def test_list_items_after_create():
    client.post("/items", json={"name": "a", "price": 1})
    client.post("/items", json={"name": "b", "price": 2, "description": "second"})
    assert [i["name"] for i in client.get("/items").json()] == ["a", "b"]


def test_list_items_default_limit_is_100():
    for i in range(105):
        client.post("/items", json={"name": f"item-{i}", "price": i})
    assert len(client.get("/items").json()) == 100


def test_list_items_limit_and_offset():
    for name in "abcde":
        client.post("/items", json={"name": name, "price": 1})
    r = client.get("/items", params={"limit": 2, "offset": 1})
    assert r.status_code == 200
    assert [i["name"] for i in r.json()] == ["b", "c"]
    assert client.get("/items", params={"offset": 10}).json() == []


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 1001}, {"offset": -1}, {"limit": "abc"}],
)
def test_list_items_invalid_pagination_returns_422(params):
    assert client.get("/items", params=params).status_code == 422


def test_get_unknown_item_returns_404():
    r = client.get("/items/9999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Item not found"}


@pytest.mark.parametrize(
    "payload",
    [
        {},  # champs obligatoires manquants
        {"name": "", "price": 1},  # nom vide
        {"name": "x", "price": -1},  # prix négatif
        {"name": "x", "price": "abc"},  # mauvais type
    ],
)
def test_create_invalid_item_returns_422(payload):
    assert client.post("/items", json=payload).status_code == 422


def test_get_item_with_non_integer_id_returns_422():
    assert client.get("/items/abc").status_code == 422
