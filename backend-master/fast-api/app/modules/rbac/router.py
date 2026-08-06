from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.rbac import service
from app.modules.rbac.schemas import EffectivePermissionsResponse
from app.shared.schemas import ErrorResponse

router = APIRouter(prefix="/rbac", tags=["RBAC"])


@router.get(
    "/effective-permissions",
    response_model=EffectivePermissionsResponse,
    operation_id="getCurrentUserEffectivePermissions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def get_current_user_effective_permissions(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> EffectivePermissionsResponse:
    return await service.get_current_user_effective_permissions_response(
        db_session,
        user_id=auth_context.user_id,
        is_system_admin=auth_context.user.is_system_admin,
    )
