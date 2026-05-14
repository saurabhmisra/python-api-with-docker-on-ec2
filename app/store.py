"""Thread-safe in-memory store for items.

Swap this module for a real database (SQLAlchemy, asyncpg, etc.) when ready.
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .models import Item, ItemCreate, ItemUpdate


class ItemStore:
    """Simple in-memory store. Process-local; resets on restart."""

    def __init__(self) -> None:
        self._items: Dict[int, Item] = {}
        self._next_id: int = 1
        self._lock = threading.Lock()

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def list(self) -> List[Item]:
        with self._lock:
            return list(self._items.values())

    def get(self, item_id: int) -> Optional[Item]:
        with self._lock:
            return self._items.get(item_id)

    def create(self, payload: ItemCreate) -> Item:
        with self._lock:
            now = self._now()
            item = Item(
                id=self._next_id,
                created_at=now,
                updated_at=now,
                **payload.model_dump(),
            )
            self._items[item.id] = item
            self._next_id += 1
            return item

    def update(self, item_id: int, payload: ItemUpdate) -> Optional[Item]:
        with self._lock:
            existing = self._items.get(item_id)
            if existing is None:
                return None
            data = existing.model_dump()
            data.update({k: v for k, v in payload.model_dump().items() if v is not None})
            data["updated_at"] = self._now()
            updated = Item(**data)
            self._items[item_id] = updated
            return updated

    def delete(self, item_id: int) -> bool:
        with self._lock:
            return self._items.pop(item_id, None) is not None


# Module-level singleton used by the FastAPI app.
store = ItemStore()
