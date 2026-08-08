from __future__ import annotations

from pydantic import Field, field_validator

from app.shared.schemas import APIModel


class PermissionResolveRequest(APIModel):
    product_code: str = Field(min_length=1, max_length=100)

    @field_validator("product_code")
    @classmethod
    def normalize_product_code(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("product code cannot be empty")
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
