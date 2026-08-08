from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.catalog import service
from app.modules.catalog.schemas import (
    FeatureDetail, FeatureListItem, FeaturePermissionsResponse, FeatureUpdate,
    PlanCreate, PlanDetail, PlanListItem, PlanPermissionAssignmentRequest, PlanPermissionDetail, PlanPublic, PlanUpdate,
    ProductDetail, ProductListItem, ProductPublic, ProductUpdate,
)
from app.modules.identity.dependencies import AuthContext
from app.core.authorization import require_system_admin
from app.shared.schemas import ErrorResponse, PageResponse

products_router = APIRouter(prefix="/admin/products", tags=["Admin Products"])
features_router = APIRouter(prefix="/admin/features", tags=["Admin Features"])
plans_router = APIRouter(prefix="/admin/plans", tags=["Admin Plans"])


@products_router.get("", response_model=PageResponse[ProductListItem], operation_id="listProducts")
async def list_products(
    auth: Annotated[AuthContext, Depends(require_system_admin())],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: str | None = None,
    is_active: bool | None = None,
    is_registration_enabled: bool | None = None,
    sort_by: Literal["sort_order", "name", "created_at"] = "sort_order",
    sort_order: Literal["asc", "desc"] = "asc",
) -> PageResponse[ProductListItem]:
    return await service.list_products(db, page=page, page_size=page_size, search=search, is_active=is_active, is_registration_enabled=is_registration_enabled, sort_by=sort_by, sort_order=sort_order)


@products_router.get("/{product_id}", response_model=ProductDetail, operation_id="getProduct")
async def get_product(product_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> ProductDetail:
    return await service.get_product_detail(db, product_id=product_id)


@products_router.patch("/{product_id}", response_model=ProductPublic, operation_id="updateProduct")
async def update_product(product_id: UUID, payload: ProductUpdate, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> ProductPublic:
    return await service.update_product(db, product_id=product_id, payload=payload)


@features_router.get("", response_model=PageResponse[FeatureListItem], operation_id="listFeatures")
async def list_features(auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)], page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20, search: str | None = None, product_code: str | None = None, is_active: bool | None = None, sort_by: Literal["name", "created_at"] = "name", sort_order: Literal["asc", "desc"] = "asc") -> PageResponse[FeatureListItem]:
    return await service.list_features(db, page=page, page_size=page_size, search=search, product_code=product_code, is_active=is_active, sort_by=sort_by, sort_order=sort_order)


@features_router.get("/{feature_code}", response_model=FeatureDetail, operation_id="getFeature")
async def get_feature(feature_code: str, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> FeatureDetail:
    return await service.get_feature_detail(db, feature_code=feature_code)


@features_router.get("/{feature_code}/permissions", response_model=FeaturePermissionsResponse, operation_id="listFeaturePermissions")
async def list_feature_permissions(feature_code: str, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> FeaturePermissionsResponse:
    return await service.get_feature_permissions(db, feature_code=feature_code)


@features_router.patch("/{feature_code}", response_model=FeatureDetail, operation_id="updateFeature")
async def update_feature(feature_code: str, payload: FeatureUpdate, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> FeatureDetail:
    return await service.update_feature(db, feature_code=feature_code, payload=payload)


@plans_router.get("", response_model=PageResponse[PlanListItem], operation_id="listPlans")
async def list_plans(auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)], page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20, search: str | None = None, product_code: str | None = None, is_active: bool | None = None, is_default: bool | None = None, is_paid: bool | None = None, sort_by: Literal["sort_order", "price_amount", "created_at", "name"] = "sort_order", sort_order: Literal["asc", "desc"] = "asc") -> PageResponse[PlanListItem]:
    return await service.list_plans(db, page=page, page_size=page_size, search=search, product_code=product_code, is_active=is_active, is_default=is_default, is_paid=is_paid, sort_by=sort_by, sort_order=sort_order)


@plans_router.post("", response_model=PlanPublic, status_code=status.HTTP_201_CREATED, operation_id="createPlan")
async def create_plan(payload: PlanCreate, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> PlanPublic:
    return await service.create_plan(db, payload)


@plans_router.get("/{plan_id}", response_model=PlanDetail, operation_id="getPlan")
async def get_plan(plan_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> PlanDetail:
    return await service.get_plan_detail(db, plan_id=plan_id)


@plans_router.patch("/{plan_id}", response_model=PlanPublic, operation_id="updatePlan")
async def update_plan(plan_id: UUID, payload: PlanUpdate, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> PlanPublic:
    return await service.update_plan(db, plan_id=plan_id, payload=payload)


@plans_router.get("/{plan_id}/permissions", response_model=list[PlanPermissionDetail], operation_id="listPlanPermissions")
async def list_plan_permissions(plan_id: UUID, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> list[PlanPermissionDetail]:
    return await service.list_plan_permissions(db, plan_id=plan_id)


@plans_router.put("/{plan_id}/permissions", response_model=list[PlanPermissionDetail], operation_id="replacePlanPermissions")
async def replace_plan_permissions(plan_id: UUID, payload: PlanPermissionAssignmentRequest, auth: Annotated[AuthContext, Depends(require_system_admin())], db: Annotated[AsyncSession, Depends(get_db_session)]) -> list[PlanPermissionDetail]:
    return await service.replace_plan_permissions(db, plan_id=plan_id, payload=payload)
