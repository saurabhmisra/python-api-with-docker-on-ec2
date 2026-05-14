"""FastAPI application entry point.

Run locally:
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""
from __future__ import annotations

import time
from typing import List

from fastapi import FastAPI, HTTPException, Response, status

from . import __version__
from .models import HealthResponse, Item, ItemCreate, ItemUpdate
from .store import store

_STARTED_AT = time.monotonic()

app = FastAPI(
    title="Dockerized FastAPI on EC2",
    version=__version__,
    description="Starter API with health check and a sample items CRUD resource.",
)


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health() -> HealthResponse:
    """Liveness probe. Returns process uptime so you can spot restarts."""
    return HealthResponse(
        status="ok",
        version=__version__,
        uptime_seconds=round(time.monotonic() - _STARTED_AT, 3),
    )


@app.get("/items", response_model=List[Item], tags=["items"])
def list_items() -> List[Item]:
    return store.list()


@app.post(
    "/items",
    response_model=Item,
    status_code=status.HTTP_201_CREATED,
    tags=["items"],
)
def create_item(payload: ItemCreate) -> Item:
    return store.create(payload)


@app.get("/items/{item_id}", response_model=Item, tags=["items"])
def get_item(item_id: int) -> Item:
    item = store.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return item


@app.patch("/items/{item_id}", response_model=Item, tags=["items"])
def update_item(item_id: int, payload: ItemUpdate) -> Item:
    item = store.update(item_id, payload)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return item


# Note: for 204 No Content we use response_class=Response and
# response_model=None so FastAPI doesn't try to attach a JSON body.
@app.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    tags=["items"],
)
def delete_item(item_id: int):
    if not store.delete(item_id):
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
