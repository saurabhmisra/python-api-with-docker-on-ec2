"""End-to-end tests using FastAPI's TestClient.

Run with:
    pytest -q
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import store


@pytest.fixture(autouse=True)
def _reset_store():
    """Reset the module-level store between tests."""
    store._items.clear()  # type: ignore[attr-defined]
    store._next_id = 1  # type: ignore[attr-defined]
    yield


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert body["uptime_seconds"] >= 0


def test_items_crud_lifecycle(client: TestClient) -> None:
    # initially empty
    assert client.get("/items").json() == []

    # create
    payload = {"name": "widget", "description": "A small widget.", "price_cents": 1999}
    r = client.post("/items", json=payload)
    assert r.status_code == 201, r.text
    created = r.json()
    item_id = created["id"]
    assert created["name"] == "widget"
    assert created["price_cents"] == 1999

    # list
    listed = client.get("/items").json()
    assert len(listed) == 1 and listed[0]["id"] == item_id

    # get
    fetched = client.get(f"/items/{item_id}").json()
    assert fetched["id"] == item_id

    # update (partial)
    r = client.patch(f"/items/{item_id}", json={"price_cents": 2500})
    assert r.status_code == 200
    assert r.json()["price_cents"] == 2500
    assert r.json()["name"] == "widget"  # unchanged

    # delete
    assert client.delete(f"/items/{item_id}").status_code == 204
    assert client.get(f"/items/{item_id}").status_code == 404


def test_get_missing_returns_404(client: TestClient) -> None:
    assert client.get("/items/999").status_code == 404


def test_create_validation_error(client: TestClient) -> None:
    # price_cents must be >= 0
    r = client.post("/items", json={"name": "bad", "price_cents": -1})
    assert r.status_code == 422
