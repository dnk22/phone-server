from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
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
    generate_password_reset_token,
    generate_refresh_token,
    hash_password,
    hash_password_reset_token,
    hash_refresh_token,
    verify_password,
)
from app.database.session import commit_or_rollback
from app.integrations.email.factory import get_email_sender
from app.modules.identity import repository
from app.modules.identity.models import User, UserSession
from app.modules.identity.schemas import ForgotPasswordRequest, LoginRequest, ResetPasswordRequest, UserRegisterRequest
from app.modules.rbac.constants import DEFAULT_USER_ROLE_CODE
from app.modules.rbac.repository import assign_role_to_user, get_role_by_code
from app.shared.enums import SessionStatus

logger = logging.getLogger(__name__)
PASSWORD_RESET_REQUEST_MESSAGE = "Nếu email tồn tại, hướng dẫn đặt lại mật khẩu sẽ được gửi."
PASSWORD_RESET_SUCCESS_MESSAGE = "Mật khẩu đã được đặt lại thành công."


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


async def _create_authenticated_session(
    session: AsyncSession,
    *,
    user: User,
    client_info: ClientSessionInfo,
) -> LoginResult:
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


def build_password_reset_url(raw_token: str) -> str:
    reset_url = get_settings().PASSWORD_RESET_FRONTEND_URL
    parsed_url = urlsplit(reset_url)
    query_params = parse_qsl(parsed_url.query, keep_blank_values=True)
    query_params.append(("token", raw_token))
    return urlunsplit(
        (
            parsed_url.scheme,
            parsed_url.netloc,
            parsed_url.path,
            urlencode(query_params),
            parsed_url.fragment,
        )
    )


def _password_reset_token_is_valid(reset_token_expires_at: datetime, used_at: datetime | None, now: datetime) -> bool:
    return used_at is None and reset_token_expires_at > now


def _invalid_password_reset_token_error() -> AppException:
    return AppException(
        code=ErrorCode.PASSWORD_RESET_TOKEN_INVALID,
        message="Password reset token is invalid or expired.",
        status_code=status.HTTP_400_BAD_REQUEST,
    )


async def register_user(
    session: AsyncSession,
    payload: UserRegisterRequest,
    client_info: ClientSessionInfo,
) -> LoginResult:
    settings = get_settings()
    if not settings.REGISTRATION_ENABLED:
        raise ForbiddenException(
            message="Registration is disabled.",
            code=ErrorCode.REGISTRATION_DISABLED,
        )

    email = normalize_email(str(payload.email))
    async with commit_or_rollback(session):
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
        return await _create_authenticated_session(session, user=user, client_info=client_info)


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


async def request_password_reset(
    session: AsyncSession,
    payload: ForgotPasswordRequest,
    client_info: ClientSessionInfo,
) -> str:
    settings = get_settings()
    email = normalize_email(str(payload.email))
    raw_reset_token: str | None = None
    reset_token_id: UUID | None = None

    async with commit_or_rollback(session):
        user = await repository.get_user_by_email(session, email)
        if user is None or not user.is_active:
            return PASSWORD_RESET_REQUEST_MESSAGE

        now = _now()
        await repository.invalidate_active_password_reset_tokens(
            session,
            user_id=user.id,
            used_at=now,
        )
        raw_reset_token = generate_password_reset_token()
        reset_token = await repository.create_password_reset_token(
            session,
            user_id=user.id,
            token_hash=hash_password_reset_token(raw_reset_token),
            expires_at=now + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
            requested_ip=client_info.ip_address,
            user_agent=client_info.user_agent,
        )
        reset_token_id = reset_token.id

    if raw_reset_token is None or reset_token_id is None:
        return PASSWORD_RESET_REQUEST_MESSAGE

    try:
        await get_email_sender(settings).send_password_reset_email(
            recipient_email=email,
            reset_url=build_password_reset_url(raw_reset_token),
            expires_in_minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES,
        )
    except Exception:
        logger.exception("Password reset email sending failed; reset token was invalidated.")
        async with commit_or_rollback(session):
            reset_token = await repository.get_password_reset_token_by_hash_for_update(
                session,
                hash_password_reset_token(raw_reset_token),
            )
            if reset_token is not None and reset_token.id == reset_token_id and reset_token.used_at is None:
                await repository.mark_password_reset_token_used(session, reset_token, used_at=_now())

    return PASSWORD_RESET_REQUEST_MESSAGE


async def verify_password_reset_token(session: AsyncSession, raw_token: str) -> bool:
    reset_token = await repository.get_password_reset_token_by_hash(
        session,
        hash_password_reset_token(raw_token),
    )
    if reset_token is None or not _password_reset_token_is_valid(reset_token.expires_at, reset_token.used_at, _now()):
        return False

    user = await repository.get_user_by_id(session, reset_token.user_id)
    return bool(user is not None and user.is_active)


async def reset_password(session: AsyncSession, payload: ResetPasswordRequest) -> str:
    now = _now()
    async with commit_or_rollback(session):
        reset_token = await repository.get_password_reset_token_by_hash_for_update(
            session,
            hash_password_reset_token(payload.token),
        )
        if reset_token is None or not _password_reset_token_is_valid(reset_token.expires_at, reset_token.used_at, now):
            raise _invalid_password_reset_token_error()

        user = await repository.get_user_by_id(session, reset_token.user_id)
        if user is None or not user.is_active:
            raise _invalid_password_reset_token_error()
        if verify_password(payload.new_password, user.password_hash):
            raise AppException(
                code=ErrorCode.NEW_PASSWORD_SAME_AS_OLD,
                message="New password must be different from the current password.",
                status_code=status.HTTP_400_BAD_REQUEST,
                field="new_password",
            )

        await repository.update_user_password(session, user, hash_password(payload.new_password))
        await repository.mark_password_reset_token_used(session, reset_token, used_at=now)
        await repository.invalidate_active_password_reset_tokens(
            session,
            user_id=user.id,
            used_at=now,
            exclude_token_id=reset_token.id,
        )
        await repository.revoke_all_user_sessions(
            session,
            user_id=user.id,
            revoked_at=now,
            reason="password_reset",
        )

    return PASSWORD_RESET_SUCCESS_MESSAGE


async def login_user(
    session: AsyncSession,
    payload: LoginRequest,
    client_info: ClientSessionInfo,
) -> LoginResult:
    async with commit_or_rollback(session):
        user = await authenticate_user(session, payload)
        return await _create_authenticated_session(session, user=user, client_info=client_info)


async def refresh_session(session: AsyncSession, raw_refresh_token: str) -> RefreshResult:
    now = _now()
    async with commit_or_rollback(session):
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
    async with commit_or_rollback(session):
        managed_session = await repository.get_session_by_id(session, user_session.id)
        if managed_session is not None and managed_session.status != SessionStatus.REVOKED.value:
            await repository.revoke_session(
                session,
                managed_session,
                revoked_at=_now(),
                reason="logout",
            )


async def logout_all_sessions(session: AsyncSession, user: User) -> int:
    async with commit_or_rollback(session):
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
    async with commit_or_rollback(session):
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
    async with commit_or_rollback(session):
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
