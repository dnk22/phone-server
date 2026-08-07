from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.shared.schemas import APIModel, ORMModel, require_timezone, trim_string


class MenuBase(APIModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    path: str | None = Field(default=None, max_length=255)
    icon: str | None = Field(default=None, max_length=100)
    sort_order: int = 0
    is_visible: bool = True
    is_active: bool = True

    @field_validator("code", "name", "path", "icon")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class MenuCreate(MenuBase):
    product_code: str | None = Field(default=None, max_length=100)
    feature_code: str | None = Field(default=None, max_length=100)
    parent_id: UUID | None = None


class MenuUpdate(APIModel):
    product_code: str | None = Field(default=None, max_length=100)
    feature_code: str | None = Field(default=None, max_length=100)
    parent_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=150)
    path: str | None = Field(default=None, max_length=255)
    icon: str | None = Field(default=None, max_length=100)
    sort_order: int | None = None
    is_visible: bool | None = None
    is_active: bool | None = None

    @field_validator("name", "path", "icon")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class MenuPublic(ORMModel):
    id: UUID
    product_code: str | None
    feature_code: str | None
    parent_id: UUID | None
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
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
    product_code: str | None
    feature_code: str | None
    parent_id: UUID | None
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    is_visible: bool
    is_active: bool


class MenuDetail(MenuPublic):
    child_count: int = Field(ge=0)


class MenuTreeItem(ORMModel):
    id: UUID
    product_code: str | None
    feature_code: str | None
    parent_id: UUID | None
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    is_visible: bool
    is_active: bool
    children: list[MenuTreeItem] = Field(default_factory=list)


class NavigationMenuItem(ORMModel):
    id: UUID
    code: str
    name: str
    path: str | None
    icon: str | None
    sort_order: int
    children: list[NavigationMenuItem] = Field(default_factory=list)


MenuTreeItem.model_rebuild()
NavigationMenuItem.model_rebuild()
