from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_system_admin
from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.rbac import admin_service
from app.modules.rbac.schemas import PermissionDetail, PermissionListItem, PermissionUpdate
from app.shared.schemas import ErrorResponse, PageResponse

permissions_router = APIRouter(prefix="/admin/permissions", tags=["Admin Permissions"])


@permissions_router.get(
    "",
    response_model=PageResponse[PermissionListItem],
    operation_id="listPermissions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_permissions(
    auth_context: Annotated[AuthContext, Depends(require_system_admin())],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    is_active: bool | None = None,
    product_id: UUID | None = None,
) -> PageResponse[PermissionListItem]:
    return await admin_service.list_permissions(
        db_session,
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
        product_id=product_id,
    )


@permissions_router.get(
    "/{permission_id}",
    response_model=PermissionDetail,
    operation_id="getPermission",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_permission(
    permission_id: UUID,
    auth_context: Annotated[AuthContext, Depends(require_system_admin())],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PermissionDetail:
    return await admin_service.get_permission_detail(db_session, permission_id=permission_id)


@permissions_router.patch(
    "/{permission_id}",
    response_model=PermissionDetail,
    operation_id="updatePermission",
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
async def update_permission(
    permission_id: UUID,
    payload: PermissionUpdate,
    auth_context: Annotated[AuthContext, Depends(require_system_admin())],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PermissionDetail:
    return await admin_service.update_permission(
        db_session,
        permission_id=permission_id,
        payload=payload,
    )
