"""Pydantic models for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ItemCreate(BaseModel):
    """Payload for creating an item."""

    name: str = Field(..., min_length=1, max_length=120, examples=["widget"])
    description: Optional[str] = Field(
        default=None, max_length=2000, examples=["A small widget."]
    )
    price_cents: int = Field(..., ge=0, examples=[1999])


class ItemUpdate(BaseModel):
    """Payload for updating an item. All fields optional."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    price_cents: Optional[int] = Field(default=None, ge=0)


class Item(ItemCreate):
    """An item as returned by the API."""

    id: int
    created_at: datetime
    updated_at: datetime


class HealthResponse(BaseModel):
    """Health check payload."""

    status: str = "ok"
    version: str
    uptime_seconds: float
