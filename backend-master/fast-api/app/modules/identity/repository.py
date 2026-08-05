from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import asc, delete, desc, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rbac.models import Permission, Role, UserPermission, UserRole
from app.modules.identity.models import PasswordResetToken, User, UserSession
from app.shared.enums import SessionStatus


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    return await session.scalar(select(User).where(User.email == email))


async def get_user_by_username(session: AsyncSession, username: str) -> User | None:
    return await session.scalar(select(User).where(User.username == username))


async def get_user_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await session.get(User, user_id)


def _active_window(starts_at: object, expires_at: object, now: datetime) -> object:
    return (starts_at.is_(None) | (starts_at <= now)) & (expires_at.is_(None) | (expires_at > now))


def _user_filter_conditions(
    *,
    search: str | None,
    is_active: bool | None,
    role_code: str | None,
    exclude_role_code: str | None = None,
) -> list[object]:
    conditions: list[object] = []
    if search:
        pattern = "%" + search.replace("%", "\\%").replace("_", "\\_") + "%"
        conditions.append(
            or_(
                User.email.ilike(pattern, escape="\\"),
                User.username.ilike(pattern, escape="\\"),
                User.full_name.ilike(pattern, escape="\\"),
            )
        )
    if is_active is not None:
        conditions.append(User.is_active.is_(is_active))
    if role_code:
        role_exists = (
            select(UserRole.user_id)
            .select_from(UserRole)
            .join(Role, Role.id == UserRole.role_id)
            .where(UserRole.user_id == User.id, Role.code == role_code)
            .exists()
        )
        conditions.append(role_exists)
    if exclude_role_code:
        excluded_role_exists = (
            select(UserRole.user_id)
            .select_from(UserRole)
            .join(Role, Role.id == UserRole.role_id)
            .where(UserRole.user_id == User.id, Role.code == exclude_role_code)
            .exists()
        )
        conditions.append(~excluded_role_exists)
    return conditions


async def list_users(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    role_code: str | None,
    exclude_role_code: str | None = None,
    sort_by: str,
    sort_order: str,
) -> list[User]:
    sort_columns = {
        "created_at": User.created_at,
        "email": User.email,
        "last_login_at": User.last_login_at,
    }
    sort_column = sort_columns[sort_by]
    order_expr = asc(sort_column) if sort_order == "asc" else desc(sort_column)
    statement = (
        select(User)
        .where(
            *_user_filter_conditions(
                search=search,
                is_active=is_active,
                role_code=role_code,
                exclude_role_code=exclude_role_code,
            )
        )
        .order_by(order_expr, desc(User.created_at), User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(await session.scalars(statement))


async def count_users(
    session: AsyncSession,
    *,
    search: str | None,
    is_active: bool | None,
    role_code: str | None,
    exclude_role_code: str | None = None,
) -> int:
    statement = select(func.count(User.id)).where(
        *_user_filter_conditions(
            search=search,
            is_active=is_active,
            role_code=role_code,
            exclude_role_code=exclude_role_code,
        )
    )
    return int(await session.scalar(statement) or 0)


async def create_user(
    session: AsyncSession,
    *,
    email: str,
    password_hash: str,
    full_name: str | None,
) -> User:
    user = User(
        email=email,
        username=None,
        password_hash=password_hash,
        full_name=full_name,
        is_active=True,
    )
    session.add(user)
    await session.flush()
    return user


async def create_admin_user(
    session: AsyncSession,
    *,
    email: str,
    username: str | None,
    password_hash: str,
    full_name: str | None,
    is_active: bool,
) -> User:
    user = User(
        email=email,
        username=username,
        password_hash=password_hash,
        full_name=full_name,
        is_active=is_active,
    )
    session.add(user)
    await session.flush()
    return user


async def update_user(
    session: AsyncSession,
    user: User,
    *,
    username: str | None = None,
    full_name: str | None = None,
    update_username: bool = False,
    update_full_name: bool = False,
) -> User:
    if update_username:
        user.username = username
    if update_full_name:
        user.full_name = full_name
    await session.flush()
    return user


async def activate_user(session: AsyncSession, user: User) -> User:
    user.is_active = True
    await session.flush()
    return user


async def deactivate_user(session: AsyncSession, user: User) -> User:
    user.is_active = False
    await session.flush()
    return user


async def update_last_login(session: AsyncSession, user: User, logged_in_at: datetime) -> None:
    user.last_login_at = logged_in_at
    await session.flush()


async def update_user_password(session: AsyncSession, user: User, password_hash: str) -> None:
    user.password_hash = password_hash
    await session.flush()


async def create_session(
    session: AsyncSession,
    *,
    user_id: UUID,
    refresh_token_hash: str,
    expires_at: datetime,
    device_id: str | None,
    device_name: str | None,
    ip_address: str | None,
    user_agent: str | None,
) -> UserSession:
    user_session = UserSession(
        user_id=user_id,
        refresh_token_hash=refresh_token_hash,
        device_id=device_id,
        device_name=device_name,
        ip_address=ip_address,
        user_agent=user_agent,
        status=SessionStatus.ACTIVE.value,
        expires_at=expires_at,
    )
    session.add(user_session)
    await session.flush()
    return user_session


async def list_user_roles(session: AsyncSession, *, user_id: UUID) -> list[tuple[UserRole, Role]]:
    statement = (
        select(UserRole, Role)
        .join(Role, Role.id == UserRole.role_id)
        .where(UserRole.user_id == user_id)
        .order_by(Role.name, Role.code)
    )
    return list((await session.execute(statement)).all())


async def replace_user_roles(
    session: AsyncSession,
    *,
    user_id: UUID,
    role_assignments: dict[UUID, tuple[datetime | None, datetime | None]],
    assigned_by: UUID,
) -> None:
    await session.execute(delete(UserRole).where(UserRole.user_id == user_id))
    for role_id, (starts_at, expires_at) in role_assignments.items():
        session.add(
            UserRole(
                user_id=user_id,
                role_id=role_id,
                starts_at=starts_at,
                expires_at=expires_at,
                assigned_by=assigned_by,
            )
        )
    await session.flush()


async def list_user_permission_overrides(
    session: AsyncSession,
    *,
    user_id: UUID,
) -> list[tuple[UserPermission, Permission]]:
    statement = (
        select(UserPermission, Permission)
        .join(Permission, Permission.id == UserPermission.permission_id)
        .where(UserPermission.user_id == user_id)
        .order_by(Permission.code)
    )
    return list((await session.execute(statement)).all())


async def replace_user_permission_overrides(
    session: AsyncSession,
    *,
    user_id: UUID,
    permission_overrides: dict[UUID, tuple[str, datetime | None, datetime | None, str | None]],
    assigned_by: UUID,
) -> None:
    await session.execute(delete(UserPermission).where(UserPermission.user_id == user_id))
    for permission_id, (effect, starts_at, expires_at, reason) in permission_overrides.items():
        session.add(
            UserPermission(
                user_id=user_id,
                permission_id=permission_id,
                effect=effect,
                starts_at=starts_at,
                expires_at=expires_at,
                assigned_by=assigned_by,
                reason=reason,
            )
        )
    await session.flush()


async def count_active_grants_all_users(session: AsyncSession, *, now: datetime) -> int:
    statement = (
        select(func.count(func.distinct(User.id)))
        .select_from(User)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .where(
            User.is_active.is_(True),
            Role.is_active.is_(True),
            Role.grants_all_permissions.is_(True),
            _active_window(UserRole.starts_at, UserRole.expires_at, now),
        )
    )
    return int(await session.scalar(statement) or 0)


async def lock_active_grants_all_assignments(session: AsyncSession, *, now: datetime) -> None:
    statement = (
        select(UserRole.user_id, UserRole.role_id)
        .join(User, User.id == UserRole.user_id)
        .join(Role, Role.id == UserRole.role_id)
        .where(
            User.is_active.is_(True),
            Role.is_active.is_(True),
            Role.grants_all_permissions.is_(True),
            _active_window(UserRole.starts_at, UserRole.expires_at, now),
        )
        .with_for_update()
    )
    await session.execute(statement)


async def create_password_reset_token(
    session: AsyncSession,
    *,
    user_id: UUID,
    token_hash: str,
    expires_at: datetime,
    requested_ip: str | None,
    user_agent: str | None,
) -> PasswordResetToken:
    reset_token = PasswordResetToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        requested_ip=requested_ip,
        user_agent=user_agent,
    )
    session.add(reset_token)
    await session.flush()
    return reset_token


async def get_password_reset_token_by_hash(
    session: AsyncSession,
    token_hash: str,
) -> PasswordResetToken | None:
    return await session.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))


async def get_password_reset_token_by_hash_for_update(
    session: AsyncSession,
    token_hash: str,
) -> PasswordResetToken | None:
    statement = (
        select(PasswordResetToken)
        .where(PasswordResetToken.token_hash == token_hash)
        .with_for_update()
    )
    return await session.scalar(statement)


async def invalidate_active_password_reset_tokens(
    session: AsyncSession,
    *,
    user_id: UUID,
    used_at: datetime,
    exclude_token_id: UUID | None = None,
) -> int:
    statement = (
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > used_at,
        )
        .values(used_at=used_at)
    )
    if exclude_token_id is not None:
        statement = statement.where(PasswordResetToken.id != exclude_token_id)
    result = await session.execute(statement)
    return int(result.rowcount or 0)


async def mark_password_reset_token_used(
    session: AsyncSession,
    reset_token: PasswordResetToken,
    *,
    used_at: datetime,
) -> None:
    reset_token.used_at = used_at
    await session.flush()


async def get_session_by_id(session: AsyncSession, session_id: UUID) -> UserSession | None:
    return await session.get(UserSession, session_id)


async def get_session_by_refresh_token_hash(
    session: AsyncSession,
    refresh_token_hash: str,
    *,
    for_update: bool = False,
) -> UserSession | None:
    statement = select(UserSession).where(UserSession.refresh_token_hash == refresh_token_hash)
    if for_update:
        statement = statement.with_for_update()
    return await session.scalar(statement)


async def list_user_sessions(
    session: AsyncSession,
    *,
    user_id: UUID,
    limit: int = 100,
) -> list[UserSession]:
    statement = (
        select(UserSession)
        .where(UserSession.user_id == user_id)
        .order_by(desc(UserSession.last_used_at), desc(UserSession.created_at))
        .limit(limit)
    )
    return list(await session.scalars(statement))


async def list_user_sessions_admin(session: AsyncSession, *, user_id: UUID) -> list[UserSession]:
    return await list_user_sessions(session, user_id=user_id)


async def rotate_refresh_token(
    session: AsyncSession,
    user_session: UserSession,
    *,
    refresh_token_hash: str,
    used_at: datetime,
) -> None:
    user_session.refresh_token_hash = refresh_token_hash
    user_session.last_used_at = used_at
    await session.flush()


async def revoke_session(
    session: AsyncSession,
    user_session: UserSession,
    *,
    revoked_at: datetime,
    reason: str,
) -> None:
    user_session.status = SessionStatus.REVOKED.value
    user_session.revoked_at = revoked_at
    user_session.revoked_reason = reason
    await session.flush()


async def revoke_all_user_sessions(
    session: AsyncSession,
    *,
    user_id: UUID,
    revoked_at: datetime,
    reason: str,
) -> int:
    result = await session.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user_id,
            UserSession.status == SessionStatus.ACTIVE.value,
        )
        .values(
            status=SessionStatus.REVOKED.value,
            revoked_at=revoked_at,
            revoked_reason=reason,
        )
    )
    return int(result.rowcount or 0)


async def mark_expired_if_needed(
    session: AsyncSession,
    user_session: UserSession,
    *,
    now: datetime,
) -> bool:
    if user_session.expires_at > now:
        return False
    if user_session.status != SessionStatus.EXPIRED.value:
        user_session.status = SessionStatus.EXPIRED.value
        await session.flush()
    return True
