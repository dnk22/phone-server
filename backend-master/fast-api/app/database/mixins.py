from __future__ import annotations

import uuid
from datetime import UTC, datetime

from typing import Any

from sqlalchemy import Column, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(tz=UTC)


def uuid_pk_field() -> Any:
    return Field(
        default_factory=uuid.uuid4,
        sa_column=Column(UUID(as_uuid=True), primary_key=True, nullable=False),
    )


def created_at_field() -> Any:
    return Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, default=utc_now),
    )


def updated_at_field() -> Any:
    return Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now),
    )


class UUIDPrimaryKeyMixin(SQLModel):
    """Mixin kept for simple single-table inheritance cases; prefer uuid_pk_field()."""

    id: uuid.UUID = uuid_pk_field()


class TimestampMixin(SQLModel):
    """Mixin kept for simple single-table inheritance cases; prefer timestamp field factories."""

    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()
