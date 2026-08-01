from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import EmailStr, Field, field_validator

from app.shared.enums import SessionStatus
from app.shared.schemas import ORMModel, APIModel, require_timezone, trim_string


class UserBase(APIModel):
    email: EmailStr
    full_name: str | None = Field(default=None, max_length=255)

    @field_validator("full_name")
    @classmethod
    def trim_full_name(cls, value: str | None) -> str | None:
        return trim_string(value)


class UserRegisterRequest(UserBase):
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("password must not be blank")
        return value


class UserAdminCreateRequest(UserBase):
    password: str = Field(min_length=8, max_length=128)
    username: str | None = Field(default=None, min_length=3, max_length=100)
    is_active: bool = True

    @field_validator("username")
    @classmethod
    def trim_username(cls, value: str | None) -> str | None:
        return trim_string(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("password must not be blank")
        return value


class UserUpdateRequest(APIModel):
    username: str | None = Field(default=None, min_length=3, max_length=100)
    full_name: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None

    @field_validator("username", "full_name")
    @classmethod
    def trim_optional_strings(cls, value: str | None) -> str | None:
        return trim_string(value)


class UserPublic(ORMModel):
    id: UUID
    email: EmailStr
    username: str | None
    full_name: str | None
    is_active: bool
    email_verified_at: datetime | None
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @field_validator("email_verified_at", "last_login_at", "created_at", "updated_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class UserListItem(ORMModel):
    id: UUID
    email: EmailStr
    username: str | None
    full_name: str | None
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime

    @field_validator("last_login_at", "created_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class UserDetail(UserPublic):
    pass


class UserRoleDetail(APIModel):
    user_id: UUID
    role_id: UUID
    role_code: str
    role_name: str
    starts_at: datetime | None
    expires_at: datetime | None
    assigned_by: UUID | None
    created_at: datetime

    @field_validator("starts_at", "expires_at", "created_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class UserPermissionOverrideDetail(APIModel):
    user_id: UUID
    permission_id: UUID
    permission_code: str
    permission_name: str
    effect: str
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


class SessionPublic(ORMModel):
    id: UUID
    device_id: str | None
    device_name: str | None
    ip_address: str | None
    user_agent: str | None
    status: SessionStatus
    expires_at: datetime
    last_used_at: datetime | None
    created_at: datetime
    is_current: bool = False

    @field_validator("expires_at", "last_used_at", "created_at")
    @classmethod
    def validate_datetimes(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class SessionAdminPublic(SessionPublic):
    user_id: UUID
    revoked_at: datetime | None
    revoked_reason: str | None

    @field_validator("revoked_at")
    @classmethod
    def validate_revoked_at(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value)


class LoginRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(APIModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(gt=0)
    user: UserPublic


class RefreshResponse(APIModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(gt=0)


class ForgotPasswordRequest(APIModel):
    email: EmailStr


class VerifyResetTokenRequest(APIModel):
    token: str = Field(min_length=1, max_length=512)


class VerifyResetTokenResponse(APIModel):
    valid: bool


class ResetPasswordRequest(APIModel):
    token: str = Field(min_length=1, max_length=512)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("new_password must not be blank")
        return value


class ChangePasswordRequest(APIModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("new_password must not be blank")
        return value
