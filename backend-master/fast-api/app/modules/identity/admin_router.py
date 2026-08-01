from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity import admin_service
from app.modules.identity.dependencies import AuthContext
from app.modules.identity.schemas import (
    SessionAdminPublic,
    UserAdminCreateRequest,
    UserDetail,
    UserListItem,
    UserPermissionOverrideDetail,
    UserRoleDetail,
    UserUpdateRequest,
)
from app.modules.rbac.constants import CorePermissionCodes
from app.modules.rbac.dependencies import require_permission
from app.modules.rbac.schemas import EffectivePermissionsResponse, UserPermissionOverrideRequest, UserRoleAssignmentRequest
from app.shared.schemas import ErrorResponse, MessageResponse, PageResponse

router = APIRouter(prefix="/admin/users", tags=["Admin Users"])


@router.get(
    "",
    response_model=PageResponse[UserListItem],
    operation_id="listUsers",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_users(
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    is_active: bool | None = None,
    role_code: str | None = None,
    sort_by: Literal["created_at", "email", "last_login_at"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> PageResponse[UserListItem]:
    return await admin_service.list_users(
        db_session,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        role_code=role_code,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post(
    "",
    response_model=UserDetail,
    status_code=status.HTTP_201_CREATED,
    operation_id="createUser",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def create_user(
    payload: UserAdminCreateRequest,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_CREATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserDetail:
    return await admin_service.create_user_by_admin(db_session, payload)


@router.get(
    "/{user_id}",
    response_model=UserDetail,
    operation_id="getUser",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_user(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserDetail:
    return await admin_service.get_user_detail(db_session, user_id=user_id)


@router.patch(
    "/{user_id}",
    response_model=UserDetail,
    operation_id="updateUser",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def update_user(
    user_id: UUID,
    payload: UserUpdateRequest,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_UPDATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserDetail:
    return await admin_service.update_user_by_admin(db_session, user_id=user_id, payload=payload)


@router.post(
    "/{user_id}/activate",
    response_model=UserDetail,
    operation_id="activateUser",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def activate_user(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_ACTIVATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserDetail:
    return await admin_service.activate_user(db_session, user_id=user_id)


@router.post(
    "/{user_id}/deactivate",
    response_model=UserDetail,
    operation_id="deactivateUser",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def deactivate_user(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_DEACTIVATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserDetail:
    return await admin_service.deactivate_user(db_session, user_id=user_id)


@router.get("/{user_id}/roles", response_model=list[UserRoleDetail], operation_id="listUserRoles")
async def list_user_roles(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[UserRoleDetail]:
    return await admin_service.get_user_roles(db_session, user_id=user_id)


@router.put("/{user_id}/roles", response_model=list[UserRoleDetail], operation_id="replaceUserRoles")
async def replace_user_roles(
    user_id: UUID,
    payload: UserRoleAssignmentRequest,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_ASSIGN_ROLE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[UserRoleDetail]:
    return await admin_service.replace_user_roles(
        db_session,
        user_id=user_id,
        payload=payload,
        assigned_by=auth_context.user_id,
    )


@router.get(
    "/{user_id}/permission-overrides",
    response_model=list[UserPermissionOverrideDetail],
    operation_id="listUserPermissionOverrides",
)
async def list_user_permission_overrides(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[UserPermissionOverrideDetail]:
    return await admin_service.get_user_permission_overrides(db_session, user_id=user_id)


@router.put(
    "/{user_id}/permission-overrides",
    response_model=list[UserPermissionOverrideDetail],
    operation_id="replaceUserPermissionOverrides",
)
async def replace_user_permission_overrides(
    user_id: UUID,
    payload: UserPermissionOverrideRequest,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_ASSIGN_PERMISSION))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[UserPermissionOverrideDetail]:
    return await admin_service.replace_user_permission_overrides(
        db_session,
        user_id=user_id,
        payload=payload,
        assigned_by=auth_context.user_id,
    )


@router.get(
    "/{user_id}/effective-permissions",
    response_model=EffectivePermissionsResponse,
    operation_id="getUserEffectivePermissions",
)
async def get_user_effective_permissions(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EffectivePermissionsResponse:
    return await admin_service.get_user_effective_permissions(db_session, user_id=user_id)


@router.get("/{user_id}/sessions", response_model=list[SessionAdminPublic], operation_id="listUserSessions")
async def list_user_sessions(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_VIEW_SESSION))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[SessionAdminPublic]:
    return await admin_service.list_user_sessions_by_admin(db_session, user_id=user_id)


@router.delete(
    "/{user_id}/sessions/{session_id}",
    response_model=SessionAdminPublic,
    operation_id="revokeUserSession",
)
async def revoke_user_session(
    user_id: UUID,
    session_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_REVOKE_SESSION))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SessionAdminPublic:
    return await admin_service.revoke_user_session_by_admin(db_session, user_id=user_id, session_id=session_id)


@router.post(
    "/{user_id}/sessions/revoke-all",
    response_model=MessageResponse,
    operation_id="revokeAllUserSessions",
)
async def revoke_all_user_sessions(
    user_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.USER_REVOKE_SESSION))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    count = await admin_service.revoke_all_user_sessions_by_admin(db_session, user_id=user_id)
    return MessageResponse(message=f"Revoked {count} session(s).")
