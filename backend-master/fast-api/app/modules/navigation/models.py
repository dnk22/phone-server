from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, SQLModel

from app.database.mixins import created_at_field, updated_at_field, uuid_pk_field


class MenuGroup(SQLModel, table=True):
    __tablename__ = "menu_groups"
    __table_args__ = (UniqueConstraint("group_code", name="uq_menu_groups_group_code"),)

    id: uuid.UUID = uuid_pk_field()
    group_code: str = Field(sa_column=Column(String(100), nullable=False))
    group_name: str = Field(sa_column=Column(String(150), nullable=False))
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()


class Menu(SQLModel, table=True):
    __tablename__ = "menus"
    __table_args__ = (
        UniqueConstraint("code", name="uq_menus_code"),
        CheckConstraint("parent_id IS NULL OR id != parent_id", name="not_own_parent"),
        Index("ix_menus_is_active", "is_active"),
        Index("ix_menus_is_visible", "is_visible"),
    )

    id: uuid.UUID = uuid_pk_field()
    group_code: str | None = Field(
        default=None,
        sa_column=Column(
            String(100),
            ForeignKey("menu_groups.group_code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=True,
            index=True,
        ),
    )
    product_code: str | None = Field(
        default=None,
        sa_column=Column(
            String(100),
            ForeignKey("products.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=True,
            index=True,
        ),
    )
    feature_code: str | None = Field(
        default=None,
        sa_column=Column(
            String(100),
            ForeignKey("features.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=True,
            index=True,
        ),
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
