from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import APIKeyCookie
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import AccessTokenError, AccessTokenExpiredError, decode_access_token
from app.database.mixins import utc_now
from app.database.session import get_db_session
from app.modules.identity import repository
from app.modules.identity.models import User, UserSession
from app.shared.enums import SessionStatus

access_cookie_scheme = APIKeyCookie(
    name=get_settings().ACCESS_TOKEN_COOKIE_NAME,
    auto_error=False,
    scheme_name="AccessTokenCookie",
)


@dataclass(frozen=True)
class AuthContext:
    user: User
    session: UserSession
    user_id: UUID
    session_id: UUID


async def get_auth_context(
    access_token: Annotated[str | None, Depends(access_cookie_scheme)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthContext:
    if not access_token:
        raise UnauthorizedException(
            message="Access token cookie is missing.",
            code=ErrorCode.ACCESS_TOKEN_MISSING,
        )

    try:
        payload = decode_access_token(access_token)
    except AccessTokenExpiredError as exc:
        raise UnauthorizedException(
            message="Access token has expired.",
            code=ErrorCode.ACCESS_TOKEN_EXPIRED,
        ) from exc
    except AccessTokenError as exc:
        raise UnauthorizedException(
            message="Access token is invalid.",
            code=ErrorCode.ACCESS_TOKEN_INVALID,
        ) from exc

    user = await repository.get_user_by_id(db_session, payload.user_id)
    if user is None:
        raise UnauthorizedException(
            message="Access token is invalid.",
            code=ErrorCode.ACCESS_TOKEN_INVALID,
        )
    if not user.is_active:
        raise ForbiddenException(
            message="Account is inactive.",
            code=ErrorCode.ACCOUNT_INACTIVE,
        )

    user_session = await repository.get_session_by_id(db_session, payload.session_id)
    if user_session is None or user_session.user_id != user.id:
        raise UnauthorizedException(
            message="Session was not found.",
            code=ErrorCode.SESSION_NOT_FOUND,
        )

    if await repository.mark_expired_if_needed(db_session, user_session, now=utc_now()):
        await db_session.commit()
        raise UnauthorizedException(
            message="Session has expired.",
            code=ErrorCode.SESSION_EXPIRED,
        )

    if user_session.status != SessionStatus.ACTIVE.value or user_session.revoked_at is not None:
        await db_session.commit()
        raise UnauthorizedException(
            message="Session has been revoked.",
            code=ErrorCode.SESSION_REVOKED,
        )

    await db_session.commit()
    return AuthContext(
        user=user,
        session=user_session,
        user_id=user.id,
        session_id=user_session.id,
    )


async def get_current_user(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
) -> User:
    return auth_context.user


async def get_current_session(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
) -> UserSession:
    return auth_context.session
