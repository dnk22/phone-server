from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.shared.schemas import APIModel, ORMModel, require_timezone


class PermissionPublic(ORMModel):
    id: UUID
    product_id: UUID
    code: str
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime) -> datetime:
        return require_timezone(value)


class PermissionListItem(ORMModel):
    id: UUID
    product_id: UUID
    code: str
    name: str
    is_active: bool


class PermissionDetail(PermissionPublic):
    pass


class EffectivePermissionsResponse(APIModel):
    is_system_admin: bool = False
    permissions: list[str] = Field(default_factory=list)
