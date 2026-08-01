from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.shared.enums import PermissionEffect
from app.shared.schemas import APIModel, ORMModel, ensure_unique_uuids, require_timezone, trim_string


class RoleBase(APIModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("code", "name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class RoleCreate(RoleBase):
    pass


class RoleUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("name", "description")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class RolePublic(ORMModel):
    id: UUID
    code: str
    name: str
    description: str | None
    is_system: bool
    grants_all_permissions: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime) -> datetime:
        return require_timezone(value)


class RoleListItem(ORMModel):
    id: UUID
    code: str
    name: str
    is_system: bool
    grants_all_permissions: bool
    is_active: bool


class RoleDetail(RolePublic):
    permission_count: int = Field(ge=0)
    assigned_user_count: int = Field(ge=0)


class PermissionBase(APIModel):
    code: str = Field(min_length=2, max_length=150)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    resource: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=1, max_length=50)
    is_active: bool = True

    @field_validator("code", "name", "description", "resource", "action")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class PermissionCreate(PermissionBase):
    product_id: UUID | None = None
    feature_id: UUID | None = None


class PermissionUpdate(APIModel):
    product_id: UUID | None = None
    feature_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    resource: str | None = Field(default=None, min_length=1, max_length=100)
    action: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool | None = None

    @field_validator("name", "description", "resource", "action")
    @classmethod
    def trim_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class PermissionPublic(ORMModel):
    id: UUID
    product_id: UUID | None
    feature_id: UUID | None
    code: str
    name: str
    description: str | None
    resource: str
    action: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime) -> datetime:
        return require_timezone(value)


class PermissionListItem(ORMModel):
    id: UUID
    code: str
    name: str
    resource: str
    action: str
    is_active: bool


class PermissionDetail(PermissionPublic):
    pass


class UserRoleAssignmentItem(APIModel):
    role_id: UUID
    starts_at: datetime | None = None
    expires_at: datetime | None = None

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)

    @model_validator(mode="after")
    def validate_period(self) -> UserRoleAssignmentItem:
        if self.starts_at and self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be greater than starts_at")
        return self


class UserRoleAssignmentRequest(APIModel):
    roles: list[UserRoleAssignmentItem]

    @field_validator("roles")
    @classmethod
    def validate_unique_roles(cls, value: list[UserRoleAssignmentItem]) -> list[UserRoleAssignmentItem]:
        ensure_unique_uuids([item.role_id for item in value])
        return value


class UserRolePublic(ORMModel):
    user_id: UUID
    role_id: UUID
    starts_at: datetime | None
    expires_at: datetime | None
    assigned_by: UUID | None
    created_at: datetime

    @field_validator("starts_at", "expires_at", "created_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class RolePermissionDetail(APIModel):
    role_id: UUID
    permission_id: UUID
    permission_code: str
    permission_name: str
    resource: str
    action: str
    is_active: bool
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def validate_created_at(cls, value: datetime) -> datetime:
        return require_timezone(value)


class RolePermissionAssignmentRequest(APIModel):
    permission_ids: list[UUID]

    @field_validator("permission_ids")
    @classmethod
    def validate_unique_permissions(cls, value: list[UUID]) -> list[UUID]:
        return ensure_unique_uuids(value)


class UserPermissionOverrideItem(APIModel):
    permission_id: UUID
    effect: PermissionEffect
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    reason: str | None = Field(default=None, max_length=255)

    @field_validator("starts_at", "expires_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)

    @field_validator("reason")
    @classmethod
    def trim_reason(cls, value: str | None) -> str | None:
        return trim_string(value)

    @model_validator(mode="after")
    def validate_period(self) -> UserPermissionOverrideItem:
        if self.starts_at and self.expires_at and self.expires_at <= self.starts_at:
            raise ValueError("expires_at must be greater than starts_at")
        return self


class UserPermissionOverrideRequest(APIModel):
    permissions: list[UserPermissionOverrideItem]

    @field_validator("permissions")
    @classmethod
    def validate_unique_permissions(
        cls, value: list[UserPermissionOverrideItem]
    ) -> list[UserPermissionOverrideItem]:
        ensure_unique_uuids([item.permission_id for item in value])
        return value


class UserPermissionPublic(ORMModel):
    user_id: UUID
    permission_id: UUID
    effect: PermissionEffect
    starts_at: datetime | None
    expires_at: datetime | None
    assigned_by: UUID | None
    reason: str | None
    created_at: datetime
    updated_at: datetime

    @field_validator("starts_at", "expires_at", "created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class EffectivePermissionsResponse(APIModel):
    grants_all_permissions: bool
    permissions: list[str]
