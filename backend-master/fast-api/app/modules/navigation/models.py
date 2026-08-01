from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, SQLModel

from app.database.mixins import created_at_field, updated_at_field, utc_now, uuid_pk_field
from app.shared.enums import MenuPermissionMode


class Menu(SQLModel, table=True):
    __tablename__ = "menus"
    __table_args__ = (
        UniqueConstraint("code", name="uq_menus_code"),
        CheckConstraint("permission_mode IN ('any', 'all')", name="ck_menus_permission_mode"),
        CheckConstraint("parent_id IS NULL OR id != parent_id", name="ck_menus_not_own_parent"),
        Index("ix_menus_is_active", "is_active"),
        Index("ix_menus_is_visible", "is_visible"),
    )

    id: uuid.UUID = uuid_pk_field()
    product_id: uuid.UUID | None = Field(
        default=None,
        sa_column=Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True),
    )
    parent_id: uuid.UUID | None = Field(
        default=None,
        sa_column=Column(UUID(as_uuid=True), ForeignKey("menus.id", ondelete="SET NULL"), nullable=True, index=True),
    )
    code: str = Field(sa_column=Column(String(100), nullable=False))
    name: str = Field(sa_column=Column(String(150), nullable=False))
    path: str | None = Field(default=None, sa_column=Column(String(255), nullable=True))
    icon: str | None = Field(default=None, sa_column=Column(String(100), nullable=True))
    sort_order: int = Field(
        default=0,
        sa_column=Column(Integer, nullable=False, default=0, server_default=text("0")),
    )
    permission_mode: str = Field(
        default=MenuPermissionMode.ANY.value,
        sa_column=Column(
            String(10),
            nullable=False,
            default=MenuPermissionMode.ANY.value,
            server_default=text("'any'"),
        ),
    )
    is_visible: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    is_active: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()


class MenuPermission(SQLModel, table=True):
    __tablename__ = "menu_permissions"

    menu_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey("menus.id", ondelete="CASCADE"), primary_key=True)
    )
    permission_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True)
    )
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, default=utc_now),
    )
