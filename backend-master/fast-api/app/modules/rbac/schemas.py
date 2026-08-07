from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.modules.catalog.schemas import ProductSummary
from app.shared.schemas import APIModel, ORMModel, require_timezone, trim_string


class PermissionUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    product_id: UUID | None = None
    is_active: bool | None = None

    @field_validator("name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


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


class PermissionListItem(PermissionPublic):
    product: ProductSummary


class PermissionDetail(PermissionListItem):
    pass


class EffectivePermissionsResponse(APIModel):
    is_system_admin: bool = False
    permissions: list[str] = Field(default_factory=list)
