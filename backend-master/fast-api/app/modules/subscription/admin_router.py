from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext
from app.modules.rbac.constants import CorePermissionCodes
from app.modules.rbac.dependencies import require_permission
from app.modules.subscription import service
from app.modules.subscription.schemas import (
    AdminSubscriptionCreateRequest,
    ChangeSubscriptionPlanRequest,
    SubscriptionDetail,
    SubscriptionListItem,
    SubscriptionPublic,
    SubscriptionUpdateRequest,
)
from app.shared.enums import SubscriptionStatus
from app.shared.schemas import ErrorResponse, PageResponse

router = APIRouter(prefix="/admin/subscriptions", tags=["Admin Subscriptions"])


@router.get("", response_model=PageResponse[SubscriptionListItem], operation_id="listSubscriptions")
async def list_subscriptions(
    auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_READ))],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    user_id: UUID | None = None,
    product_id: UUID | None = None,
    plan_id: UUID | None = None,
    status: SubscriptionStatus | None = None,
    active_now: bool | None = None,
    expires_before: datetime | None = None,
    expires_after: datetime | None = None,
    sort_by: Literal["created_at", "starts_at", "expires_at"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> PageResponse[SubscriptionListItem]:
    return await service.list_subscriptions_admin(db, page=page, page_size=page_size, user_id=user_id, product_id=product_id, plan_id=plan_id, status_filter=status, active_now=active_now, expires_before=expires_before, expires_after=expires_after, sort_by=sort_by, sort_order=sort_order)


@router.post("", response_model=SubscriptionPublic, status_code=status.HTTP_201_CREATED, operation_id="createSubscription", responses={409: {"model": ErrorResponse}})
async def create_subscription(payload: AdminSubscriptionCreateRequest, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_CREATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.create_subscription_admin(db, payload, created_by=auth.user_id)


@router.get("/{subscription_id}", response_model=SubscriptionDetail, operation_id="getSubscription")
async def get_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionDetail:
    return await service.get_subscription_detail_admin(db, subscription_id=subscription_id)


@router.patch("/{subscription_id}", response_model=SubscriptionPublic, operation_id="updateSubscription")
async def update_subscription(subscription_id: UUID, payload: SubscriptionUpdateRequest, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.update_subscription_admin(db, subscription_id=subscription_id, payload=payload)


@router.post("/{subscription_id}/change-plan", response_model=SubscriptionPublic, operation_id="changeSubscriptionPlan")
async def change_subscription_plan(subscription_id: UUID, payload: ChangeSubscriptionPlanRequest, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.change_subscription_plan_admin(db, subscription_id=subscription_id, payload=payload, created_by=auth.user_id)


@router.post("/{subscription_id}/cancel", response_model=SubscriptionPublic, operation_id="cancelSubscription")
async def cancel_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.cancel_subscription_admin(db, subscription_id=subscription_id)


@router.post("/{subscription_id}/suspend", response_model=SubscriptionPublic, operation_id="suspendSubscription")
async def suspend_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.suspend_subscription_admin(db, subscription_id=subscription_id)


@router.post("/{subscription_id}/resume", response_model=SubscriptionPublic, operation_id="resumeSubscription")
async def resume_subscription(subscription_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.SUBSCRIPTION_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> SubscriptionPublic:
    return await service.resume_subscription_admin(db, subscription_id=subscription_id)
