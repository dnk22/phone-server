from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.error_codes import ErrorCode
from app.core.exceptions import (
    AppException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.modules.identity import repository
from app.modules.identity.models import User, UserSession
from app.modules.identity.schemas import LoginRequest, UserRegisterRequest
from app.modules.rbac.constants import DEFAULT_USER_ROLE_CODE
from app.modules.rbac.repository import assign_role_to_user, get_role_by_code
from app.shared.enums import SessionStatus


@dataclass(frozen=True)
class ClientSessionInfo:
    device_id: str | None = None
    device_name: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class LoginResult:
    user: User
    session: UserSession
    access_token: str
    refresh_token: str
    expires_in: int


@dataclass(frozen=True)
class RefreshResult:
    access_token: str
    refresh_token: str
    expires_in: int


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _now() -> datetime:
    return datetime.now(tz=UTC)


def _access_token_expires_in() -> int:
    return get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60


def _refresh_session_expires_at() -> datetime:
    return _now() + timedelta(days=get_settings().REFRESH_TOKEN_EXPIRE_DAYS)


def _auth_error(code: ErrorCode, message: str) -> UnauthorizedException:
    return UnauthorizedException(message=message, code=code)


async def register_user(session: AsyncSession, payload: UserRegisterRequest) -> User:
    settings = get_settings()
    if not settings.REGISTRATION_ENABLED:
        raise ForbiddenException(
            message="Registration is disabled.",
            code=ErrorCode.REGISTRATION_DISABLED,
        )

    email = normalize_email(str(payload.email))
    async with session.begin():
        existing_user = await repository.get_user_by_email(session, email)
        if existing_user is not None:
            raise ConflictException(
                message="Email already exists.",
                code=ErrorCode.EMAIL_ALREADY_EXISTS,
                field="email",
            )

        default_role = await get_role_by_code(session, DEFAULT_USER_ROLE_CODE)
        if default_role is None:
            raise AppException(
                code=ErrorCode.DEFAULT_ROLE_NOT_FOUND,
                message="Default user role is missing. Run core seed first.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        user = await repository.create_user(
            session,
            email=email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
        )
        await assign_role_to_user(session, user_id=user.id, role_id=default_role.id)
        return user


async def authenticate_user(session: AsyncSession, payload: LoginRequest) -> User:
    email = normalize_email(str(payload.email))
    user = await repository.get_user_by_email(session, email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise _auth_error(ErrorCode.INVALID_CREDENTIALS, "Invalid credentials.")
    if not user.is_active:
        raise ForbiddenException(
            message="Account is inactive.",
            code=ErrorCode.ACCOUNT_INACTIVE,
        )
    return user


async def login_user(
    session: AsyncSession,
    payload: LoginRequest,
    client_info: ClientSessionInfo,
) -> LoginResult:
    async with session.begin():
        user = await authenticate_user(session, payload)
        raw_refresh_token = generate_refresh_token()
        user_session = await repository.create_session(
            session,
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(raw_refresh_token),
            expires_at=_refresh_session_expires_at(),
            device_id=client_info.device_id,
            device_name=client_info.device_name,
            ip_address=client_info.ip_address,
            user_agent=client_info.user_agent,
        )
        await repository.update_last_login(session, user, _now())
        access_token = create_access_token(user_id=user.id, session_id=user_session.id)

    return LoginResult(
        user=user,
        session=user_session,
        access_token=access_token,
        refresh_token=raw_refresh_token,
        expires_in=_access_token_expires_in(),
    )


async def refresh_session(session: AsyncSession, raw_refresh_token: str) -> RefreshResult:
    now = _now()
    async with session.begin():
        refresh_token_hash = hash_refresh_token(raw_refresh_token)
        user_session = await repository.get_session_by_refresh_token_hash(
            session,
            refresh_token_hash,
            for_update=True,
        )
        if user_session is None:
            raise _auth_error(ErrorCode.REFRESH_TOKEN_INVALID, "Refresh token is invalid.")

        if await repository.mark_expired_if_needed(session, user_session, now=now):
            raise _auth_error(ErrorCode.REFRESH_TOKEN_EXPIRED, "Refresh token has expired.")
        if user_session.status != SessionStatus.ACTIVE.value or user_session.revoked_at is not None:
            raise _auth_error(ErrorCode.REFRESH_TOKEN_INVALID, "Refresh token is invalid.")

        user = await repository.get_user_by_id(session, user_session.user_id)
        if user is None:
            raise _auth_error(ErrorCode.SESSION_NOT_FOUND, "Session user was not found.")
        if not user.is_active:
            raise ForbiddenException(
                message="Account is inactive.",
                code=ErrorCode.ACCOUNT_INACTIVE,
            )

        new_refresh_token = generate_refresh_token()
        await repository.rotate_refresh_token(
            session,
            user_session,
            refresh_token_hash=hash_refresh_token(new_refresh_token),
            used_at=now,
        )
        access_token = create_access_token(user_id=user.id, session_id=user_session.id)

    return RefreshResult(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=_access_token_expires_in(),
    )


async def logout_current_session(session: AsyncSession, user_session: UserSession) -> None:
    async with session.begin():
        managed_session = await repository.get_session_by_id(session, user_session.id)
        if managed_session is not None and managed_session.status != SessionStatus.REVOKED.value:
            await repository.revoke_session(
                session,
                managed_session,
                revoked_at=_now(),
                reason="logout",
            )


async def logout_all_sessions(session: AsyncSession, user: User) -> int:
    async with session.begin():
        return await repository.revoke_all_user_sessions(
            session,
            user_id=user.id,
            revoked_at=_now(),
            reason="logout_all",
        )


async def list_current_user_sessions(
    session: AsyncSession,
    *,
    user: User,
) -> list[UserSession]:
    async with session.begin():
        sessions = await repository.list_user_sessions(session, user_id=user.id)
        now = _now()
        for user_session in sessions:
            await repository.mark_expired_if_needed(session, user_session, now=now)
        return sessions


async def revoke_current_user_session(
    session: AsyncSession,
    *,
    user: User,
    target_session_id: UUID,
) -> UserSession:
    async with session.begin():
        user_session = await repository.get_session_by_id(session, target_session_id)
        if user_session is None or user_session.user_id != user.id:
            raise NotFoundException(
                message="Session not found.",
                code=ErrorCode.SESSION_NOT_FOUND,
            )
        if user_session.status != SessionStatus.REVOKED.value:
            await repository.revoke_session(
                session,
                user_session,
                revoked_at=_now(),
                reason="user_revoked",
            )
        return user_session
