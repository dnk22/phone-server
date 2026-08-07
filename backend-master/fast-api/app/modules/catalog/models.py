from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, SQLModel

from app.database.mixins import created_at_field, updated_at_field, utc_now, uuid_pk_field


class Product(SQLModel, table=True):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("code", name="uq_products_code"),
        Index("ix_products_is_active", "is_active"),
    )

    id: uuid.UUID = uuid_pk_field()
    code: str = Field(sa_column=Column(String(100), nullable=False))
    name: str = Field(sa_column=Column(String(150), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    is_active: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    is_registration_enabled: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    sort_order: int = Field(default=0, sa_column=Column(Integer, nullable=False, default=0, server_default=text("0")))
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()


class Feature(SQLModel, table=True):
    __tablename__ = "features"
    __table_args__ = (UniqueConstraint("code", name="uq_features_code"),)

    id: uuid.UUID = uuid_pk_field()
    product_code: str = Field(
        sa_column=Column(
            String(100),
            ForeignKey("products.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=False,
            index=True,
        )
    )
    code: str = Field(sa_column=Column(String(100), nullable=False))
    name: str = Field(sa_column=Column(String(150), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    is_active: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()


class Plan(SQLModel, table=True):
    __tablename__ = "plans"
    __table_args__ = (
        UniqueConstraint("product_code", "code", name="uq_plans_product_code_code"),
        CheckConstraint(
            "duration_value IS NULL OR duration_value > 0",
            name="duration_value_positive",
        ),
        CheckConstraint(
            "duration_unit IS NULL OR duration_unit IN ('day', 'week', 'month', 'year')",
            name="duration_unit",
        ),
        CheckConstraint(
            "(duration_value IS NULL AND duration_unit IS NULL) OR "
            "(duration_value IS NOT NULL AND duration_unit IS NOT NULL)",
            name="duration_pair",
        ),
        CheckConstraint("price_amount >= 0", name="price_amount_non_negative"),
        Index(
            "uq_plans_one_default_per_product",
            "product_code",
            unique=True,
            postgresql_where=text("is_default = true"),
        ),
    )

    id: uuid.UUID = uuid_pk_field()
    product_code: str = Field(
        sa_column=Column(
            String(100),
            ForeignKey("products.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=False,
            index=True,
        )
    )
    code: str = Field(sa_column=Column(String(100), nullable=False))
    name: str = Field(sa_column=Column(String(150), nullable=False))
    description: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    is_default: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, default=False, server_default=text("false")),
    )
    is_paid: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, default=False, server_default=text("false")),
    )
    duration_value: int | None = Field(default=None, sa_column=Column(Integer, nullable=True))
    duration_unit: str | None = Field(default=None, sa_column=Column(String(20), nullable=True))
    price_amount: int = Field(
        default=0,
        sa_column=Column(BigInteger, nullable=False, default=0, server_default=text("0")),
    )
    currency: str = Field(
        default="VND",
        sa_column=Column(String(3), nullable=False, default="VND", server_default=text("'VND'")),
    )
    is_active: bool = Field(
        default=True,
        sa_column=Column(Boolean, nullable=False, default=True, server_default=text("true")),
    )
    sort_order: int = Field(
        default=0,
        sa_column=Column(Integer, nullable=False, default=0, server_default=text("0")),
    )
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()


class PlanPermission(SQLModel, table=True):
    __tablename__ = "plan_permissions"

    plan_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="CASCADE"), primary_key=True)
    )
    permission_code: str = Field(
        sa_column=Column(
            String(150),
            ForeignKey("permissions.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            primary_key=True,
            index=True,
        )
    )
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, default=utc_now),
    )
