from __future__ import annotations

import logging
from collections.abc import Collection
from typing import Annotated

from fastapi import Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ForbiddenException
from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.rbac import service

logger = logging.getLogger(__name__)


def _normalize_permission_codes(permission_codes: Collection[str]) -> tuple[str, ...]:
    normalized_codes = tuple(code.strip().lower() for code in permission_codes if code.strip())
    if not normalized_codes:
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_REQUIREMENT,
            message="Permission requirement must include at least one permission code.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    if len(normalized_codes) != len(set(normalized_codes)):
        raise AppException(
            code=ErrorCode.INVALID_PERMISSION_REQUIREMENT,
            message="Permission requirement contains duplicate permission codes.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return normalized_codes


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


def require_permission(permission_code: str):
    required_codes = _normalize_permission_codes((permission_code,))

    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
        db_session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> AuthContext:
        permissions = await service.get_effective_permissions(db_session, user_id=auth_context.user_id)
        if not permissions.has(required_codes[0]):
            _deny(auth_context, permission_codes=required_codes, mode="single")
        return auth_context

    return dependency


def require_any_permission(*permission_codes: str):
    required_codes = _normalize_permission_codes(permission_codes)

    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
        db_session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> AuthContext:
        permissions = await service.get_effective_permissions(db_session, user_id=auth_context.user_id)
        if not permissions.has_any(required_codes):
            _deny(auth_context, permission_codes=required_codes, mode="any")
        return auth_context

    return dependency


def require_all_permissions(*permission_codes: str):
    required_codes = _normalize_permission_codes(permission_codes)

    async def dependency(
        auth_context: Annotated[AuthContext, Depends(get_auth_context)],
        db_session: Annotated[AsyncSession, Depends(get_db_session)],
    ) -> AuthContext:
        permissions = await service.get_effective_permissions(db_session, user_id=auth_context.user_id)
        if not permissions.has_all(required_codes):
            _deny(auth_context, permission_codes=required_codes, mode="all")
        return auth_context

    return dependency


async def get_current_effective_permissions(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> service.EffectivePermissionSet:
    return await service.get_effective_permissions(db_session, user_id=auth_context.user_id)
