from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.rbac import admin_service
from app.modules.rbac.constants import CorePermissionCodes
from app.modules.rbac.dependencies import require_permission
from app.modules.rbac.schemas import (
    PermissionCreate,
    PermissionDetail,
    PermissionListItem,
    PermissionPublic,
    PermissionUpdate,
    RoleCreate,
    RoleDetail,
    RoleListItem,
    RolePermissionAssignmentRequest,
    RolePermissionDetail,
    RolePublic,
    RoleUpdate,
)
from app.shared.schemas import ErrorResponse, MessageResponse, PageResponse

roles_router = APIRouter(prefix="/admin/roles", tags=["Admin Roles"])
permissions_router = APIRouter(prefix="/admin/permissions", tags=["Admin Permissions"])


@roles_router.get(
    "",
    response_model=PageResponse[RoleListItem],
    operation_id="listRoles",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_roles(
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    is_active: bool | None = None,
    is_system: bool | None = None,
) -> PageResponse[RoleListItem]:
    return await admin_service.list_roles(
        db_session,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        is_system=is_system,
    )


@roles_router.post(
    "",
    response_model=RolePublic,
    status_code=status.HTTP_201_CREATED,
    operation_id="createRole",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def create_role(
    payload: RoleCreate,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_CREATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RolePublic:
    return await admin_service.create_role(db_session, payload)


@roles_router.get(
    "/{role_id}",
    response_model=RoleDetail,
    operation_id="getRole",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_role(
    role_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleDetail:
    return await admin_service.get_role_detail(db_session, role_id=role_id)


@roles_router.patch(
    "/{role_id}",
    response_model=RoleDetail,
    operation_id="updateRole",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def update_role(
    role_id: UUID,
    payload: RoleUpdate,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_UPDATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> RoleDetail:
    return await admin_service.update_role(db_session, role_id=role_id, payload=payload)


@roles_router.delete(
    "/{role_id}",
    response_model=MessageResponse,
    operation_id="deleteRole",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def delete_role(
    role_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_DELETE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    return MessageResponse(message=await admin_service.delete_role(db_session, role_id=role_id))


@roles_router.get(
    "/{role_id}/permissions",
    response_model=list[RolePermissionDetail],
    operation_id="listRolePermissions",
)
async def list_role_permissions(
    role_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[RolePermissionDetail]:
    return await admin_service.get_role_permissions(db_session, role_id=role_id)


@roles_router.put(
    "/{role_id}/permissions",
    response_model=list[RolePermissionDetail],
    operation_id="replaceRolePermissions",
)
async def replace_role_permissions(
    role_id: UUID,
    payload: RolePermissionAssignmentRequest,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.ROLE_ASSIGN_PERMISSION))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[RolePermissionDetail]:
    return await admin_service.replace_role_permissions(db_session, role_id=role_id, payload=payload)


@permissions_router.get(
    "",
    response_model=PageResponse[PermissionListItem],
    operation_id="listPermissions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_permissions(
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PERMISSION_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    is_active: bool | None = None,
    product_id: UUID | None = None,
    feature_id: UUID | None = None,
    resource: str | None = None,
    action: str | None = None,
) -> PageResponse[PermissionListItem]:
    return await admin_service.list_permissions(
        db_session,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        product_id=product_id,
        feature_id=feature_id,
        resource=resource,
        action=action,
    )


@permissions_router.post(
    "",
    response_model=PermissionPublic,
    status_code=status.HTTP_201_CREATED,
    operation_id="createPermission",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def create_permission(
    payload: PermissionCreate,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PERMISSION_CREATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PermissionPublic:
    return await admin_service.create_permission(db_session, payload)


@permissions_router.get(
    "/{permission_id}",
    response_model=PermissionDetail,
    operation_id="getPermission",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_permission(
    permission_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PERMISSION_READ))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PermissionDetail:
    return await admin_service.get_permission_detail(db_session, permission_id=permission_id)


@permissions_router.patch(
    "/{permission_id}",
    response_model=PermissionPublic,
    operation_id="updatePermission",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def update_permission(
    permission_id: UUID,
    payload: PermissionUpdate,
    auth_context: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PERMISSION_UPDATE))],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PermissionPublic:
    return await admin_service.update_permission(db_session, permission_id=permission_id, payload=payload)
