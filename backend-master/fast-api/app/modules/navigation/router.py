from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.navigation import service
from app.modules.navigation.schemas import NavigationMenuItem

router = APIRouter(prefix="/navigation", tags=["Navigation"])


@router.get("/menus", response_model=list[NavigationMenuItem], operation_id="getCurrentUserNavigation")
async def get_current_user_navigation(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[NavigationMenuItem]:
    return await service.get_current_user_navigation(
        db_session,
        user_id=auth_context.user_id,
        is_system_admin=auth_context.user.is_system_admin,
    )
