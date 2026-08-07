from __future__ import annotations

import logging
from collections.abc import Collection
from typing import Annotated

from fastapi import Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization.types import PERMISSION_DEFINITION_ATTR
from app.core.catalog_registry.definitions import PermissionDefinition
from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ForbiddenException
from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.rbac import service

logger = logging.getLogger(__name__)


def _normalize_permission_definitions(
    permissions: Collection[PermissionDefinition],
) -> tuple[PermissionDefinition, ...]:
    if not permissions:
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_REQUIREMENT,
            message="Permission requirement must include at least one permission definition.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    for permission in permissions:
        if not isinstance(permission, PermissionDefinition):
            raise TypeError("require_permission() expects a PermissionDefinition.")
    codes = tuple(permission.code.strip().lower() for permission in permissions)
    if any(not code for code in codes):
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_REQUIREMENT,
            message="Permission requirement must include non-empty permission codes.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    if len(codes) != len(set(codes)):
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_REQUIREMENT,
            message="Permission requirement contains duplicate permission codes.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return tuple(permissions)


def _deny(auth_context: AuthContext, *, permission_codes: tuple[str, ...], mode: str) -> None:
    logger.info(
        "Authorization denied.",
        extra={
            "user_id": str(auth_context.user_id),
            "session_id": str(auth_context.session_id),
            "permission_codes": permission_codes,
            "mode": mode,
        },
    )
    raise ForbiddenException(
        message="Bạn không có quyền thực hiện thao tác này.",
        code=ErrorCode.PERMISSION_DENIED,
    )


def require_system_admin():
    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    ) -> AuthContext:
        if not auth_context.user.is_system_admin:
            raise ForbiddenException(
                message="Bạn cần quyền quản trị hệ thống để thực hiện thao tác này.",
                code=ErrorCode.ADMIN_ACCESS_REQUIRED,
            )
        return auth_context

    return dependency


def _attach_permission_metadata(dependency: object, permissions: tuple[PermissionDefinition, ...]) -> None:
    metadata: PermissionDefinition | tuple[PermissionDefinition, ...]
    metadata = permissions[0] if len(permissions) == 1 else permissions
    setattr(dependency, PERMISSION_DEFINITION_ATTR, metadata)


def require_permission(permission: PermissionDefinition):
    required_permissions = _normalize_permission_definitions((permission,))
    required_codes = tuple(permission.code for permission in required_permissions)

    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
        db_session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> AuthContext:
        if auth_context.user.is_system_admin:
            return auth_context
        permissions = await service.get_effective_permissions(db_session, user_id=auth_context.user_id)
        if not permissions.has(required_codes[0]):
            _deny(auth_context, permission_codes=required_codes, mode="single")
        return auth_context

    _attach_permission_metadata(dependency, required_permissions)
    return dependency


def require_any_permission(*permissions: PermissionDefinition):
    required_permissions = _normalize_permission_definitions(permissions)
    required_codes = tuple(permission.code for permission in required_permissions)

    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
        db_session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> AuthContext:
        if auth_context.user.is_system_admin:
            return auth_context
        effective_permissions = await service.get_effective_permissions(
            db_session,
            user_id=auth_context.user_id,
        )
        if not effective_permissions.has_any(required_codes):
            _deny(auth_context, permission_codes=required_codes, mode="any")
        return auth_context

    _attach_permission_metadata(dependency, required_permissions)
    return dependency


def require_all_permissions(*permissions: PermissionDefinition):
    required_permissions = _normalize_permission_definitions(permissions)
    required_codes = tuple(permission.code for permission in required_permissions)

    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
        db_session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> AuthContext:
        if auth_context.user.is_system_admin:
            return auth_context
        effective_permissions = await service.get_effective_permissions(
            db_session,
            user_id=auth_context.user_id,
        )
        if not effective_permissions.has_all(required_codes):
            _deny(auth_context, permission_codes=required_codes, mode="all")
        return auth_context

    _attach_permission_metadata(dependency, required_permissions)
    return dependency


async def get_current_effective_permissions(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> service.EffectivePermissionSet:
    return await service.get_effective_permissions(db_session, user_id=auth_context.user_id)
