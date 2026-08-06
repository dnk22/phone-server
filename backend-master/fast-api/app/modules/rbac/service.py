from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.mixins import utc_now
from app.modules.rbac import repository
from app.modules.rbac.schemas import EffectivePermissionsResponse
from app.modules.subscription.service import get_effective_plan_ids_for_user


@dataclass(frozen=True)
class EffectivePermissionSet:
    permission_codes: frozenset[str]
    plan_permission_codes: frozenset[str] = field(default_factory=frozenset)

    def has(self, permission_code: str) -> bool:
        return permission_code in self.permission_codes

    def has_any(self, permission_codes: Collection[str]) -> bool:
        return any(self.has(permission_code) for permission_code in permission_codes)

    def has_all(self, permission_codes: Collection[str]) -> bool:
        return all(self.has(permission_code) for permission_code in permission_codes)


async def get_effective_permissions(
    session: AsyncSession,
    *,
    user_id: UUID,
    now: datetime | None = None,
) -> EffectivePermissionSet:
    effective_at = now or utc_now()
    effective_plan_ids = await get_effective_plan_ids_for_user(session, user_id=user_id, now=effective_at)
    plan_codes = await repository.get_plan_permission_codes_by_plan_ids(session, plan_ids=effective_plan_ids)
    return EffectivePermissionSet(
        permission_codes=frozenset(plan_codes),
        plan_permission_codes=frozenset(plan_codes),
    )


async def user_has_permission(
    session: AsyncSession,
    *,
    user_id: UUID,
    permission_code: str,
) -> bool:
    permissions = await get_effective_permissions(session, user_id=user_id)
    return permissions.has(permission_code)


async def user_has_any_permission(
    session: AsyncSession,
    *,
    user_id: UUID,
    permission_codes: Collection[str],
) -> bool:
    permissions = await get_effective_permissions(session, user_id=user_id)
    return permissions.has_any(permission_codes)


async def user_has_all_permissions(
    session: AsyncSession,
    *,
    user_id: UUID,
    permission_codes: Collection[str],
) -> bool:
    permissions = await get_effective_permissions(session, user_id=user_id)
    return permissions.has_all(permission_codes)


async def get_current_user_effective_permissions_response(
    session: AsyncSession,
    *,
    user_id: UUID,
    is_system_admin: bool = False,
) -> EffectivePermissionsResponse:
    if is_system_admin:
        return EffectivePermissionsResponse(is_system_admin=True, permissions=[])
    permissions = await get_effective_permissions(session, user_id=user_id)
    return EffectivePermissionsResponse(
        is_system_admin=False,
        permissions=sorted(permissions.permission_codes),
    )
