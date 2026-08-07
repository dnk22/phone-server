from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlmodel import Field, SQLModel

from app.database.mixins import created_at_field, updated_at_field, uuid_pk_field


class Permission(SQLModel, table=True):
    __tablename__ = "permissions"
    __table_args__ = (
        UniqueConstraint("code", name="uq_permissions_code"),
        Index("ix_permissions_is_active", "is_active"),
    )

    id: uuid.UUID = uuid_pk_field()
    feature_code: str = Field(
        sa_column=Column(
            String(100),
            ForeignKey("features.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=False,
            index=True,
        ),
    )
    code: str = Field(sa_column=Column(String(150), nullable=False))
    name: str = Field(sa_column=Column(String(150), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    is_active: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()
