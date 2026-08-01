from __future__ import annotations

from datetime import datetime
from typing import Generic, Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class APIModel(BaseModel):
    """Base API schema with project-wide serialization defaults."""

    model_config = ConfigDict(extra="forbid")


class ORMModel(APIModel):
    """Response schema base for validating ORM/table objects."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")


def trim_string(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip()


def require_timezone(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        raise ValueError("datetime must be timezone-aware")
    return value


def ensure_unique_uuids(values: list[UUID]) -> list[UUID]:
    if len(values) != len(set(values)):
        raise ValueError("duplicate IDs are not allowed")
    return values


class ErrorDetail(APIModel):
    code: str
    message: str
    field: str | None = None
    details: dict[str, object] | None = None


class ErrorResponse(APIModel):
    error: ErrorDetail


class MessageResponse(APIModel):
    message: str


class PageMeta(APIModel):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class PageResponse(APIModel, Generic[T]):
    items: list[T]
    meta: PageMeta


class HealthResponse(APIModel):
    status: Literal["ok"]
    app: str
    environment: str
    database: Literal["ok", "unavailable"]


class ReadyResponse(APIModel):
    status: Literal["ready", "unavailable"]
    database: Literal["ok", "unavailable"]
