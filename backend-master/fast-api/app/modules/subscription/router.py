from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.subscription import service
from app.modules.subscription.schemas import MySubscriptionDetail
from app.shared.schemas import ErrorResponse

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.get("/my", response_model=list[MySubscriptionDetail], operation_id="listCurrentUserSubscriptions")
async def list_current_user_subscriptions(
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[MySubscriptionDetail]:
    return await service.list_current_user_subscriptions(db_session, user_id=auth_context.user_id)


@router.get("/my/{product_code}", response_model=MySubscriptionDetail, operation_id="getCurrentUserSubscription")
async def get_current_user_subscription(
    product_code: str,
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MySubscriptionDetail:
    return await service.get_current_user_subscription(db_session, user_id=auth_context.user_id, product_code=product_code)


@router.post(
    "/my/{product_code}/cancel",
    response_model=MySubscriptionDetail,
    operation_id="cancelCurrentUserSubscription",
    responses={401: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def cancel_current_user_subscription(
    product_code: str,
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MySubscriptionDetail:
    return await service.cancel_current_user_subscription(db_session, user_id=auth_context.user_id, product_code=product_code)
