from __future__ import annotations

from pydantic import Field, field_validator

from app.shared.schemas import APIModel


class PermissionResolveRequest(APIModel):
    permission_codes: list[str]

    @field_validator("permission_codes")
    @classmethod
    def validate_permission_codes(cls, value: list[str]) -> list[str]:
        normalized = [code.strip().lower() for code in value]
        if any(not code for code in normalized):
            raise ValueError("permission codes cannot be empty")
        if len(normalized) != len(set(normalized)):
            raise ValueError("permission codes must be unique")
        return normalized


class ResolvedPermissionItem(APIModel):
    code: str
    name: str
    description: str | None
    is_active: bool
    feature_code: str
    feature_name: str


class PermissionResolveResponse(APIModel):
    items: list[ResolvedPermissionItem] = Field(default_factory=list)


class EffectivePermissionsResponse(APIModel):
    is_system_admin: bool = False
    permissions: list[str] = Field(default_factory=list)
