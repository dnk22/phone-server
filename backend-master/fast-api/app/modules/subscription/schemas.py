from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.modules.catalog.schemas import ProductSummary
from app.shared.enums import SubscriptionStatus
from app.shared.schemas import APIModel, ORMModel, require_timezone


class SubscriptionPublic(ORMModel):
    id: UUID
    user_id: UUID
    product_code: str
    plan_id: UUID
    status: SubscriptionStatus
    starts_at: datetime
    expires_at: datetime | None
    auto_renew: bool
    cancelled_at: datetime | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    @field_validator("starts_at", "expires_at", "cancelled_at", "created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class MySubscriptionPublic(ORMModel):
    id: UUID
    product_code: str
    plan_id: UUID
    status: SubscriptionStatus
    starts_at: datetime
    expires_at: datetime | None
    auto_renew: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("starts_at", "expires_at", "created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class SubscriptionUserListItem(APIModel):
    user_id: UUID
    email: str
    username: str | None
    full_name: str | None
    product_count: int = Field(ge=0)
    active_subscription_count: int = Field(ge=0)
    paid_subscription_count: int = Field(ge=0)


class UserSummary(APIModel):
    id: UUID
    email: str
    username: str | None
    full_name: str | None


class PlanSummary(APIModel):
    id: UUID
    code: str
    name: str
    is_default: bool
    is_paid: bool


class AdminUserSubscriptionItem(SubscriptionPublic):
    product_name: str
    plan_name: str
    is_paid: bool
    effective_now: bool


class AdminUserSubscriptionsDetail(APIModel):
    user: UserSummary
    subscriptions: list[AdminUserSubscriptionItem] = Field(default_factory=list)


class MySubscriptionDetail(MySubscriptionPublic):
    product: ProductSummary
    plan: PlanSummary
    effective_now: bool
