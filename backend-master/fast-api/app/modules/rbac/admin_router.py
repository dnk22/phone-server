from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_system_admin
from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.rbac import admin_service
from app.modules.rbac.schemas import PermissionResolveRequest, PermissionResolveResponse

permissions_router = APIRouter(prefix="/admin/permissions", tags=["Admin Permissions"])


@permissions_router.post("/resolve", response_model=PermissionResolveResponse, operation_id="resolvePermissions")
async def resolve_permissions(
    payload: PermissionResolveRequest,
    auth_context: Annotated[AuthContext, Depends(require_system_admin())],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PermissionResolveResponse:
    return await admin_service.resolve_permissions(db_session, payload)
