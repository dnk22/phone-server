from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import desc, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.models import User, UserSession
from app.shared.enums import SessionStatus


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    return await session.scalar(select(User).where(User.email == email))


async def get_user_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await session.get(User, user_id)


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


async def update_last_login(session: AsyncSession, user: User, logged_in_at: datetime) -> None:
    user.last_login_at = logged_in_at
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
