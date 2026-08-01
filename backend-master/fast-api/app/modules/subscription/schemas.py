from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.shared.enums import SubscriptionStatus
from app.shared.schemas import APIModel, ORMModel, require_timezone


class SubscriptionBase(APIModel):
    status: SubscriptionStatus
    starts_at: datetime
    expires_at: datetime | None = None
    auto_renew: bool = False

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)

    @model_validator(mode="after")
    def validate_period(self) -> SubscriptionBase:
        if self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be greater than starts_at")
        return self


class AdminSubscriptionCreateRequest(APIModel):
    user_id: UUID
    product_id: UUID
    plan_id: UUID
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    auto_renew: bool = False
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)

    @model_validator(mode="after")
    def validate_period(self) -> AdminSubscriptionCreateRequest:
        if self.starts_at and self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be greater than starts_at")
        return self


class SubscriptionUpdateRequest(APIModel):
    status: SubscriptionStatus | None = None
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    auto_renew: bool | None = None

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class ChangeSubscriptionPlanRequest(APIModel):
    plan_id: UUID
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    auto_renew: bool | None = None

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)

    @model_validator(mode="after")
    def validate_period(self) -> ChangeSubscriptionPlanRequest:
        if self.starts_at and self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be greater than starts_at")
        return self


class SubscriptionPublic(ORMModel):
    id: UUID
    user_id: UUID
    product_id: UUID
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
    product_id: UUID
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


class SubscriptionListItem(ORMModel):
    id: UUID
    user_id: UUID
    product_id: UUID
    plan_id: UUID
    status: SubscriptionStatus
    starts_at: datetime
    expires_at: datetime | None
    auto_renew: bool

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class UserSummary(APIModel):
    id: UUID
    email: str
    full_name: str | None


class ProductSummary(APIModel):
    id: UUID
    code: str
    name: str


class PlanSummary(APIModel):
    id: UUID
    code: str
    name: str
    is_default: bool
    is_paid: bool


class SubscriptionDetail(SubscriptionPublic):
    user: UserSummary
    product: ProductSummary
    plan: PlanSummary
    effective_now: bool


class MySubscriptionDetail(MySubscriptionPublic):
    product: ProductSummary
    plan: PlanSummary
    effective_now: bool
