from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.core.authorization import require_system_admin
from app.modules.subscription import service
from app.modules.subscription.schemas import (
    AdminUserSubscriptionsDetail,
    SubscriptionPublic,
    SubscriptionUserListItem,
)
from app.shared.schemas import PageResponse

router = APIRouter(prefix="/admin/subscriptions", tags=["Admin Subscriptions"])


@router.get("", response_model=PageResponse[SubscriptionUserListItem], operation_id="listSubscriptionUsers")
async def list_subscriptions(
    auth: Annotated[AuthContext, Depends(require_system_admin())],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    sort_by: Literal["full_name", "email"] = "full_name",
    sort_order: Literal["asc", "desc"] = "asc",
) -> PageResponse[SubscriptionUserListItem]:
    return await service.list_subscription_users_admin(db, page=page, page_size=page_size, search=search, sort_by=sort_by, sort_order=sort_order)


@router.get("/users/{user_id}", response_model=AdminUserSubscriptionsDetail, operation_id="getUserSubscriptionsAdmin")
async def get_user_subscriptions(
    user_id: UUID,
    auth: Annotated[AuthContext, Depends(require_system_admin())],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> AdminUserSubscriptionsDetail:
    return await service.get_user_subscriptions_admin(db, user_id=user_id)


@router.post("/{subscription_id}/cancel", response_model=SubscriptionPublic, operation_id="cancelSubscription")
async def cancel_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.cancel_subscription_admin(db, subscription_id=subscription_id)


@router.post("/{subscription_id}/suspend", response_model=SubscriptionPublic, operation_id="suspendSubscription")
async def suspend_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.suspend_subscription_admin(db, subscription_id=subscription_id)


@router.post("/{subscription_id}/resume", response_model=SubscriptionPublic, operation_id="resumeSubscription")
async def resume_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.resume_subscription_admin(db, subscription_id=subscription_id)
