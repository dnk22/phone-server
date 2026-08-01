from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.catalog import service as catalog_service
from app.modules.catalog.schemas import PublicProductDetail, PublicProductListItem
from app.modules.identity.dependencies import AuthContext, get_auth_context
from app.modules.subscription import service as subscription_service
from app.modules.subscription.schemas import MySubscriptionDetail
from app.shared.schemas import ErrorResponse

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=list[PublicProductListItem], operation_id="listPublicProducts")
async def list_public_products(
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PublicProductListItem]:
    return await catalog_service.list_public_products(db_session)


@router.get("/{product_code}", response_model=PublicProductDetail, operation_id="getPublicProduct")
async def get_public_product(
    product_code: str,
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PublicProductDetail:
    return await catalog_service.get_public_product(db_session, product_code=product_code)


@router.post(
    "/{product_code}/register",
    response_model=MySubscriptionDetail,
    operation_id="registerCurrentUserForProduct",
    responses={401: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def register_current_user_for_product(
    product_code: str,
    auth_context: Annotated[AuthContext, Depends(get_auth_context)],
    db_session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MySubscriptionDetail:
    return await subscription_service.register_current_user_for_product(
        db_session,
        user_id=auth_context.user_id,
        product_code=product_code,
    )
