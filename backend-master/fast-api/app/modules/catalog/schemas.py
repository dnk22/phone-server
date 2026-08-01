from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.shared.enums import DurationUnit
from app.shared.schemas import APIModel, ORMModel, ensure_unique_uuids, require_timezone, trim_string


class ProductBase(APIModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True
    is_registration_enabled: bool = True
    sort_order: int = 0

    @field_validator("code", "name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None
    is_registration_enabled: bool | None = None
    sort_order: int | None = None

    @field_validator("name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class ProductPublic(ORMModel):
    id: UUID
    code: str
    name: str
    description: str | None
    is_active: bool
    is_registration_enabled: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime) -> datetime:
        return require_timezone(value)


class ProductListItem(ORMModel):
    id: UUID
    code: str
    name: str
    is_active: bool
    is_registration_enabled: bool
    sort_order: int


class ProductDetail(ProductPublic):
    feature_count: int = Field(ge=0)
    plan_count: int = Field(ge=0)
    default_plan_id: UUID | None = None


class PublicPlanSummary(APIModel):
    id: UUID
    code: str
    name: str
    description: str | None
    is_default: bool
    is_paid: bool
    duration_value: int | None
    duration_unit: DurationUnit | None
    price_amount: int
    currency: str


class PublicProductListItem(APIModel):
    id: UUID
    code: str
    name: str
    description: str | None
    default_plan: PublicPlanSummary


class PublicProductDetail(APIModel):
    id: UUID
    code: str
    name: str
    description: str | None
    plans: list[PublicPlanSummary]


class FeatureBase(APIModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("code", "name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class FeatureCreate(FeatureBase):
    product_id: UUID


class FeatureUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class FeaturePublic(ORMModel):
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


class FeatureListItem(ORMModel):
    id: UUID
    product_id: UUID
    code: str
    name: str
    is_active: bool


class FeatureDetail(FeaturePublic):
    pass


class PlanBase(APIModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_default: bool = False
    is_paid: bool = False
    duration_value: int | None = Field(default=None, gt=0)
    duration_unit: DurationUnit | None = None
    price_amount: int = Field(default=0, ge=0)
    currency: str = Field(default="VND", min_length=3, max_length=3)
    is_active: bool = True
    sort_order: int = 0

    @field_validator("code", "name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.strip().upper()

    @model_validator(mode="after")
    def validate_duration_pair(self) -> PlanBase:
        has_value = self.duration_value is not None
        has_unit = self.duration_unit is not None
        if has_value != has_unit:
            raise ValueError("duration_value and duration_unit must be provided together")
        return self


class PlanCreate(PlanBase):
    product_id: UUID


class PlanUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_default: bool | None = None
    is_paid: bool | None = None
    duration_value: int | None = Field(default=None, gt=0)
    duration_unit: DurationUnit | None = None
    price_amount: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    is_active: bool | None = None
    sort_order: int | None = None

    @field_validator("name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().upper()


class PlanPublic(ORMModel):
    id: UUID
    product_id: UUID
    code: str
    name: str
    description: str | None
    is_default: bool
    is_paid: bool
    duration_value: int | None
    duration_unit: DurationUnit | None
    price_amount: int
    currency: str
    is_active: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime) -> datetime:
        return require_timezone(value)


class PlanListItem(ORMModel):
    id: UUID
    product_id: UUID
    code: str
    name: str
    is_default: bool
    is_paid: bool
    duration_value: int | None
    duration_unit: DurationUnit | None
    price_amount: int
    currency: str
    is_active: bool


class PlanDetail(PlanPublic):
    permission_count: int = Field(ge=0)


class PlanPermissionAssignmentRequest(APIModel):
    permission_ids: list[UUID]

    @field_validator("permission_ids")
    @classmethod
    def validate_unique_permissions(cls, value: list[UUID]) -> list[UUID]:
        return ensure_unique_uuids(value)


class PlanPermissionPublic(ORMModel):
    plan_id: UUID
    permission_id: UUID
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def validate_created_at(cls, value: datetime) -> datetime:
        return require_timezone(value)


class PlanPermissionDetail(APIModel):
    plan_id: UUID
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
