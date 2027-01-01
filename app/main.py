"""Items REST API: in-memory storage, health check and Prometheus metrics."""

from itertools import count, islice
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field

from app.observability import instrument

app = FastAPI(title="devops-api", version="1.0.0")
instrument(app)


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)
    description: str | None = Field(default=None, max_length=500)


class Item(ItemIn):
    id: int


items: dict[int, Item] = {}
ids = count(1)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/items")
def list_items(
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Item]:
    return list(islice(items.values(), offset, offset + limit))


@app.post("/items", status_code=201)
def create_item(payload: ItemIn) -> Item:
    item = Item(id=next(ids), **payload.model_dump())
    items[item.id] = item
    return item


@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return items[item_id]


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
