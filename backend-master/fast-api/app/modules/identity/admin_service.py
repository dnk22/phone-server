from __future__ import annotations

from math import ceil
from typing import Literal
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ConflictException, ForbiddenException, NotFoundException
from app.core.security import hash_password
from app.database.mixins import utc_now
from app.database.session import commit_or_rollback
from app.modules.identity import repository
from app.modules.identity.models import User
from app.modules.identity.schemas import (
    SessionAdminPublic,
    UserAdminCreateRequest,
    UserDetail,
    UserListItem,
    UserUpdateRequest,
)
from app.shared.enums import SessionStatus
from app.shared.schemas import PageMeta, PageResponse


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(
        page=page,
        page_size=page_size,
        total=total,
        total_pages=ceil(total / page_size) if total else 0,
    )


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _normalize_username(username: str | None) -> str | None:
    value = username.strip().lower() if username else None
    return value or None


def _not_found_user() -> NotFoundException:
    return NotFoundException(message="User not found.", code=ErrorCode.USER_NOT_FOUND)


async def _get_user_or_raise(session: AsyncSession, user_id: UUID) -> User:
    user = await repository.get_user_by_id(session, user_id)
    if user is None:
        raise _not_found_user()
    return user


def _ensure_not_system_admin_account(user: User) -> None:
    if user.is_system_admin:
        raise ForbiddenException(
            message="System admin account is protected.",
            code=ErrorCode.SYSTEM_ADMIN_ACCOUNT_PROTECTED,
        )


async def list_users(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    sort_by: Literal["created_at", "email", "last_login_at"],
    sort_order: Literal["asc", "desc"],
) -> PageResponse[UserListItem]:
    normalized_search = search.strip() if search else None
    total = await repository.count_users(
        session,
        search=normalized_search,
        is_active=is_active,
        exclude_system_admin=True,
    )
    users = await repository.list_users(
        session,
        page=page,
        page_size=page_size,
        search=normalized_search,
        is_active=is_active,
        exclude_system_admin=True,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return PageResponse(
        items=[UserListItem.model_validate(user) for user in users],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def create_user_by_admin(session: AsyncSession, payload: UserAdminCreateRequest) -> UserDetail:
    email = _normalize_email(str(payload.email))
    username = _normalize_username(payload.username)
    async with commit_or_rollback(session):
        if await repository.get_user_by_email(session, email):
            raise ConflictException(
                message="Email already exists.",
                code=ErrorCode.USER_EMAIL_ALREADY_EXISTS,
                field="email",
            )
        if username and await repository.get_user_by_username(session, username):
            raise ConflictException(
                message="Username already exists.",
                code=ErrorCode.USERNAME_ALREADY_EXISTS,
                field="username",
            )
        user = await repository.create_admin_user(
            session,
            email=email,
            username=username,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            is_active=payload.is_active,
        )
    return UserDetail.model_validate(user)


async def get_user_detail(session: AsyncSession, *, user_id: UUID) -> UserDetail:
    user = await _get_user_or_raise(session, user_id)
    _ensure_not_system_admin_account(user)
    return UserDetail.model_validate(user)


async def update_user_by_admin(session: AsyncSession, *, user_id: UUID, payload: UserUpdateRequest) -> UserDetail:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="Update payload cannot be empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if "is_active" in changes:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="Use activate/deactivate endpoints to change user status.",
            status_code=status.HTTP_400_BAD_REQUEST,
            field="is_active",
        )
    username = _normalize_username(changes.get("username"))
    full_name = changes.get("full_name")
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        _ensure_not_system_admin_account(user)
        if username:
            existing = await repository.get_user_by_username(session, username)
            if existing is not None and existing.id != user.id:
                raise ConflictException(
                    message="Username already exists.",
                    code=ErrorCode.USERNAME_ALREADY_EXISTS,
                    field="username",
                )
        updated = await repository.update_user(
            session,
            user,
            username=username,
            full_name=full_name,
            update_username="username" in changes,
            update_full_name="full_name" in changes,
        )
    return UserDetail.model_validate(updated)


async def activate_user(session: AsyncSession, *, user_id: UUID) -> UserDetail:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        _ensure_not_system_admin_account(user)
        await repository.activate_user(session, user)
    return UserDetail.model_validate(user)


async def deactivate_user(session: AsyncSession, *, user_id: UUID) -> UserDetail:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        _ensure_not_system_admin_account(user)
        await repository.deactivate_user(session, user)
        await repository.revoke_all_user_sessions(
            session,
            user_id=user.id,
            revoked_at=utc_now(),
            reason="account_deactivated",
        )
    return UserDetail.model_validate(user)


async def list_user_sessions_by_admin(session: AsyncSession, *, user_id: UUID) -> list[SessionAdminPublic]:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        _ensure_not_system_admin_account(user)
        sessions = await repository.list_user_sessions_admin(session, user_id=user_id)
        now = utc_now()
        for user_session in sessions:
            await repository.mark_expired_if_needed(session, user_session, now=now)
    return [SessionAdminPublic.model_validate(user_session) for user_session in sessions]


async def revoke_user_session_by_admin(
    session: AsyncSession,
    *,
    user_id: UUID,
    session_id: UUID,
) -> SessionAdminPublic:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        _ensure_not_system_admin_account(user)
        user_session = await repository.get_session_by_id(session, session_id)
        if user_session is None or user_session.user_id != user_id:
            raise NotFoundException(message="Session not found.", code=ErrorCode.SESSION_NOT_FOUND)
        if user_session.status != SessionStatus.REVOKED.value:
            await repository.revoke_session(
                session,
                user_session,
                revoked_at=utc_now(),
                reason="admin_revoked",
            )
    return SessionAdminPublic.model_validate(user_session)


async def revoke_all_user_sessions_by_admin(session: AsyncSession, *, user_id: UUID) -> int:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        _ensure_not_system_admin_account(user)
        return await repository.revoke_all_user_sessions(
            session,
            user_id=user_id,
            revoked_at=utc_now(),
            reason="admin_revoke_all",
        )
