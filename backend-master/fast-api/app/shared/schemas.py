from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

from app.core.error_codes import ErrorCode


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    field: str | None = None
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class MessageResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: Literal["ok"]
    app: str
    environment: str
    database: Literal["ok", "unavailable"]


class ReadyResponse(BaseModel):
    status: Literal["ready", "unavailable"]
    database: Literal["ok", "unavailable"]
