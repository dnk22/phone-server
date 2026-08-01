from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.shared.enums import MenuPermissionMode
from app.shared.schemas import APIModel, ORMModel, ensure_unique_uuids, require_timezone, trim_string


class MenuBase(APIModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    path: str | None = Field(default=None, max_length=255)
    icon: str | None = Field(default=None, max_length=100)
    sort_order: int = 0
    permission_mode: MenuPermissionMode = MenuPermissionMode.ANY
    is_visible: bool = True
    is_active: bool = True

    @field_validator("code", "name", "path", "icon")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class MenuCreate(MenuBase):
    product_id: UUID | None = None
    parent_id: UUID | None = None


class MenuUpdate(APIModel):
    product_id: UUID | None = None
    parent_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=150)
    path: str | None = Field(default=None, max_length=255)
    icon: str | None = Field(default=None, max_length=100)
    sort_order: int | None = None
    permission_mode: MenuPermissionMode | None = None
    is_visible: bool | None = None
    is_active: bool | None = None

    @field_validator("name", "path", "icon")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class MenuPublic(ORMModel):
    id: UUID
    product_id: UUID | None
    parent_id: UUID | None
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    permission_mode: MenuPermissionMode
    is_visible: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime) -> datetime:
        return require_timezone(value)


class MenuListItem(ORMModel):
    id: UUID
    product_id: UUID | None
    parent_id: UUID | None
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    permission_mode: MenuPermissionMode
    is_visible: bool
    is_active: bool


class PermissionSummary(APIModel):
    id: UUID
    code: str
    name: str
    resource: str
    action: str


class MenuDetail(MenuPublic):
    child_count: int = Field(ge=0)
    permission_count: int = Field(ge=0)
    permissions: list[PermissionSummary] = Field(default_factory=list)


class MenuTreeItem(ORMModel):
    id: UUID
    product_id: UUID | None
    parent_id: UUID | None
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    permission_mode: MenuPermissionMode
    children: list[MenuTreeItem] = Field(default_factory=list)


class NavigationMenuItem(ORMModel):
    id: UUID
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    children: list[NavigationMenuItem] = Field(default_factory=list)


class MenuPermissionAssignmentRequest(APIModel):
    permission_ids: list[UUID]

    @field_validator("permission_ids")
    @classmethod
    def validate_unique_permissions(cls, value: list[UUID]) -> list[UUID]:
        return ensure_unique_uuids(value)


class MenuPermissionPublic(ORMModel):
    menu_id: UUID
    permission_id: UUID
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def validate_created_at(cls, value: datetime) -> datetime:
        return require_timezone(value)


class MenuPermissionDetail(APIModel):
    menu_id: UUID
    permission_id: UUID
    permission_code: str
    permission_name: str
    resource: str
    action: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def validate_created_at(cls, value: datetime) -> datetime:
        return require_timezone(value)


MenuTreeItem.model_rebuild()
NavigationMenuItem.model_rebuild()
