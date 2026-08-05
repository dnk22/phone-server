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
from app.modules.identity.models import User, UserSession
from app.modules.identity.schemas import (
    SessionAdminPublic,
    UserAdminCreateRequest,
    UserDetail,
    UserListItem,
    UserPermissionOverrideDetail,
    UserRoleDetail,
    UserUpdateRequest,
)
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.constants import DEFAULT_USER_ROLE_CODE, SUPER_ADMIN_ROLE_CODE
from app.modules.rbac.schemas import EffectivePermissionsResponse, UserPermissionOverrideRequest, UserRoleAssignmentRequest
from app.modules.rbac.service import get_current_user_effective_permissions_response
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


async def _ensure_not_super_admin_account(session: AsyncSession, *, user_id: UUID) -> None:
    if await rbac_repository.user_has_active_role_code(
        session,
        user_id=user_id,
        role_code=SUPER_ADMIN_ROLE_CODE,
        now=utc_now(),
    ):
        raise ForbiddenException(
            message="Super admin account is protected.",
            code=ErrorCode.SUPER_ADMIN_ACCOUNT_PROTECTED,
        )


async def _ensure_active_grants_all_user_remains(session: AsyncSession) -> None:
    now = utc_now()
    await repository.lock_active_grants_all_assignments(session, now=now)
    if await repository.count_active_grants_all_users(session, now=now) <= 0:
        raise ConflictException(
            message="At least one active grants-all user is required.",
            code=ErrorCode.LAST_ACTIVE_SUPER_ADMIN_REQUIRED,
        )


async def list_users(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    is_active: bool | None,
    role_code: str | None,
    sort_by: Literal["created_at", "email", "last_login_at"],
    sort_order: Literal["asc", "desc"],
) -> PageResponse[UserListItem]:
    normalized_search = search.strip() if search else None
    normalized_role_code = role_code.strip().lower() if role_code else None
    total = await repository.count_users(
        session,
        search=normalized_search,
        is_active=is_active,
        role_code=normalized_role_code,
        exclude_role_code=SUPER_ADMIN_ROLE_CODE,
    )
    users = await repository.list_users(
        session,
        page=page,
        page_size=page_size,
        search=normalized_search,
        is_active=is_active,
        role_code=normalized_role_code,
        exclude_role_code=SUPER_ADMIN_ROLE_CODE,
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
        default_role = await rbac_repository.get_role_by_code(session, DEFAULT_USER_ROLE_CODE)
        if default_role is None or not default_role.is_active:
            raise AppException(
                code=ErrorCode.DEFAULT_ROLE_NOT_FOUND,
                message="Default user role is missing or inactive. Run core seed first.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        user = await repository.create_admin_user(
            session,
            email=email,
            username=username,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            is_active=payload.is_active,
        )
        await rbac_repository.assign_role_to_user(session, user_id=user.id, role_id=default_role.id)
    return UserDetail.model_validate(user)


async def get_user_detail(session: AsyncSession, *, user_id: UUID) -> UserDetail:
    user = await _get_user_or_raise(session, user_id)
    await _ensure_not_super_admin_account(session, user_id=user.id)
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
        await _ensure_not_super_admin_account(session, user_id=user.id)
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
        await _ensure_not_super_admin_account(session, user_id=user.id)
        await repository.activate_user(session, user)
    return UserDetail.model_validate(user)


async def deactivate_user(session: AsyncSession, *, user_id: UUID) -> UserDetail:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        await _ensure_not_super_admin_account(session, user_id=user.id)
        await repository.deactivate_user(session, user)
        await repository.revoke_all_user_sessions(
            session,
            user_id=user.id,
            revoked_at=utc_now(),
            reason="account_deactivated",
        )
        await _ensure_active_grants_all_user_remains(session)
    return UserDetail.model_validate(user)


async def get_user_roles(session: AsyncSession, *, user_id: UUID) -> list[UserRoleDetail]:
    user = await _get_user_or_raise(session, user_id)
    await _ensure_not_super_admin_account(session, user_id=user.id)
    rows = await repository.list_user_roles(session, user_id=user_id)
    return [
        UserRoleDetail(
            user_id=user_role.user_id,
            role_id=user_role.role_id,
            role_code=role.code,
            role_name=role.name,
            starts_at=user_role.starts_at,
            expires_at=user_role.expires_at,
            assigned_by=user_role.assigned_by,
            created_at=user_role.created_at,
        )
        for user_role, role in rows
    ]


async def replace_user_roles(
    session: AsyncSession,
    *,
    user_id: UUID,
    payload: UserRoleAssignmentRequest,
    assigned_by: UUID,
) -> list[UserRoleDetail]:
    role_ids = {item.role_id for item in payload.roles}
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        await _ensure_not_super_admin_account(session, user_id=user.id)
        roles = await rbac_repository.get_roles_by_ids(session, role_ids)
        roles_by_id = {role.id: role for role in roles}
        if role_ids - set(roles_by_id):
            raise AppException(
                code=ErrorCode.INVALID_ROLE_ASSIGNMENT,
                message="One or more roles do not exist.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        inactive_roles = [role.code for role in roles if not role.is_active]
        if inactive_roles:
            raise AppException(
                code=ErrorCode.INVALID_ROLE_ASSIGNMENT,
                message="Cannot assign inactive roles.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        assignments = {item.role_id: (item.starts_at, item.expires_at) for item in payload.roles}
        await repository.replace_user_roles(
            session,
            user_id=user_id,
            role_assignments=assignments,
            assigned_by=assigned_by,
        )
        await _ensure_active_grants_all_user_remains(session)
    return await get_user_roles(session, user_id=user_id)


async def get_user_permission_overrides(
    session: AsyncSession,
    *,
    user_id: UUID,
) -> list[UserPermissionOverrideDetail]:
    user = await _get_user_or_raise(session, user_id)
    await _ensure_not_super_admin_account(session, user_id=user.id)
    rows = await repository.list_user_permission_overrides(session, user_id=user_id)
    return [
        UserPermissionOverrideDetail(
            user_id=user_permission.user_id,
            permission_id=user_permission.permission_id,
            permission_code=permission.code,
            permission_name=permission.name,
            effect=user_permission.effect,
            starts_at=user_permission.starts_at,
            expires_at=user_permission.expires_at,
            assigned_by=user_permission.assigned_by,
            reason=user_permission.reason,
            created_at=user_permission.created_at,
            updated_at=user_permission.updated_at,
        )
        for user_permission, permission in rows
    ]


async def replace_user_permission_overrides(
    session: AsyncSession,
    *,
    user_id: UUID,
    payload: UserPermissionOverrideRequest,
    assigned_by: UUID,
) -> list[UserPermissionOverrideDetail]:
    permission_ids = {item.permission_id for item in payload.permissions}
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        await _ensure_not_super_admin_account(session, user_id=user.id)
        permissions = await rbac_repository.get_permissions_by_ids(session, permission_ids)
        permissions_by_id = {permission.id: permission for permission in permissions}
        if permission_ids - set(permissions_by_id):
            raise AppException(
                code=ErrorCode.INVALID_PERMISSION_ASSIGNMENT,
                message="One or more permissions do not exist.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        if any(not permission.is_active for permission in permissions):
            raise AppException(
                code=ErrorCode.INVALID_PERMISSION_ASSIGNMENT,
                message="Cannot assign inactive permissions.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        overrides = {
            item.permission_id: (item.effect.value, item.starts_at, item.expires_at, item.reason)
            for item in payload.permissions
        }
        await repository.replace_user_permission_overrides(
            session,
            user_id=user_id,
            permission_overrides=overrides,
            assigned_by=assigned_by,
        )
    return await get_user_permission_overrides(session, user_id=user_id)


async def get_user_effective_permissions(
    session: AsyncSession,
    *,
    user_id: UUID,
) -> EffectivePermissionsResponse:
    user = await _get_user_or_raise(session, user_id)
    await _ensure_not_super_admin_account(session, user_id=user.id)
    return await get_current_user_effective_permissions_response(session, user_id=user_id)


async def list_user_sessions_by_admin(session: AsyncSession, *, user_id: UUID) -> list[SessionAdminPublic]:
    async with commit_or_rollback(session):
        user = await _get_user_or_raise(session, user_id)
        await _ensure_not_super_admin_account(session, user_id=user.id)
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
        await _ensure_not_super_admin_account(session, user_id=user.id)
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
        await _ensure_not_super_admin_account(session, user_id=user.id)
        return await repository.revoke_all_user_sessions(
            session,
            user_id=user_id,
            revoked_at=utc_now(),
            reason="admin_revoke_all",
        )
