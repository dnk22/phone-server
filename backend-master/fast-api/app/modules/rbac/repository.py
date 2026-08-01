from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rbac.models import Role, UserRole


async def get_role_by_code(session: AsyncSession, code: str) -> Role | None:
    return await session.scalar(select(Role).where(Role.code == code))


async def assign_role_to_user(
    session: AsyncSession,
    *,
    user_id: UUID,
    role_id: UUID,
    assigned_by: UUID | None = None,
) -> UserRole:
    existing = await session.get(UserRole, (user_id, role_id))
    if existing is not None:
        return existing

    user_role = UserRole(
        user_id=user_id,
        role_id=role_id,
        assigned_by=assigned_by,
        starts_at=None,
        expires_at=None,
    )
    session.add(user_role)
    await session.flush()
    return user_role
