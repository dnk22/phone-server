from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, SQLModel

from app.database.mixins import created_at_field, updated_at_field, uuid_pk_field
from app.shared.enums import SubscriptionStatus


class UserSubscription(SQLModel, table=True):
    __tablename__ = "user_subscriptions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'active', 'expired', 'cancelled', 'suspended')",
            name="status",
        ),
        CheckConstraint(
            "expires_at IS NULL OR expires_at > starts_at",
            name="valid_period",
        ),
        CheckConstraint(
            "cancelled_at IS NULL OR cancelled_at >= starts_at",
            name="cancelled_after_start",
        ),
        Index(
            "ix_user_subscriptions_user_product_status",
            "user_id",
            "product_code",
            "status",
        ),
    )

    id: uuid.UUID = uuid_pk_field()
    user_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    )
    product_code: str = Field(
        sa_column=Column(
            String(100),
            ForeignKey("products.code", ondelete="RESTRICT", onupdate="RESTRICT"),
            nullable=False,
            index=True,
        )
    )
    plan_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="RESTRICT"), nullable=False, index=True)
    )
    status: str = Field(
        default=SubscriptionStatus.PENDING.value,
        sa_column=Column(
            String(20),
            nullable=False,
            default=SubscriptionStatus.PENDING.value,
            server_default=text("'pending'"),
        ),
    )
    starts_at: datetime = Field(sa_column=Column(DateTime(timezone=True), nullable=False))
    expires_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True, index=True),
    )
    auto_renew: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, default=False, server_default=text("false")),
    )
    cancelled_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True), nullable=True))
    created_by: uuid.UUID | None = Field(
        default=None,
        sa_column=Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    created_at: datetime = created_at_field()
    updated_at: datetime = updated_at_field()
