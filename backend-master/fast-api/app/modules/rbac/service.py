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
    grants_all_permissions: bool
    permission_codes: frozenset[str]
    role_permission_codes: frozenset[str] = field(default_factory=frozenset)
    plan_permission_codes: frozenset[str] = field(default_factory=frozenset)
    user_allow_codes: frozenset[str] = field(default_factory=frozenset)
    user_deny_codes: frozenset[str] = field(default_factory=frozenset)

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

    if await repository.user_has_grants_all_role(session, user_id=user_id, now=effective_at):
        all_active_codes = await repository.get_all_active_permission_codes(session)
        return EffectivePermissionSet(
            grants_all_permissions=True,
            permission_codes=frozenset(all_active_codes),
        )

    role_codes = await repository.get_role_permission_codes(session, user_id=user_id, now=effective_at)
    effective_plan_ids = await get_effective_plan_ids_for_user(session, user_id=user_id, now=effective_at)
    plan_codes = await repository.get_plan_permission_codes_by_plan_ids(session, plan_ids=effective_plan_ids)
    allow_codes, deny_codes = await repository.get_user_permission_overrides(
        session,
        user_id=user_id,
        now=effective_at,
    )
    effective_codes = (role_codes | plan_codes | allow_codes) - deny_codes
    return EffectivePermissionSet(
        grants_all_permissions=False,
        permission_codes=frozenset(effective_codes),
        role_permission_codes=frozenset(role_codes),
        plan_permission_codes=frozenset(plan_codes),
        user_allow_codes=frozenset(allow_codes),
        user_deny_codes=frozenset(deny_codes),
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
) -> EffectivePermissionsResponse:
    permissions = await get_effective_permissions(session, user_id=user_id)
    return EffectivePermissionsResponse(
        grants_all_permissions=permissions.grants_all_permissions,
        permissions=sorted(permissions.permission_codes),
    )
