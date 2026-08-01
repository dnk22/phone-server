from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.modules.catalog import service
from app.modules.catalog.schemas import (
    FeatureCreate, FeatureDetail, FeatureListItem, FeaturePublic, FeatureUpdate,
    PlanCreate, PlanDetail, PlanListItem, PlanPermissionAssignmentRequest, PlanPermissionDetail, PlanPublic, PlanUpdate,
    ProductCreate, ProductDetail, ProductListItem, ProductPublic, ProductUpdate,
)
from app.modules.identity.dependencies import AuthContext
from app.modules.rbac.constants import CorePermissionCodes
from app.modules.rbac.dependencies import require_permission
from app.shared.schemas import ErrorResponse, PageResponse

products_router = APIRouter(prefix="/admin/products", tags=["Admin Products"])
features_router = APIRouter(prefix="/admin/features", tags=["Admin Features"])
plans_router = APIRouter(prefix="/admin/plans", tags=["Admin Plans"])


@products_router.get("", response_model=PageResponse[ProductListItem], operation_id="listProducts")
async def list_products(
    auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PRODUCT_READ))],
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


@products_router.post("", response_model=ProductPublic, status_code=status.HTTP_201_CREATED, operation_id="createProduct", responses={409: {"model": ErrorResponse}})
async def create_product(payload: ProductCreate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PRODUCT_CREATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> ProductPublic:
    return await service.create_product(db, payload)


@products_router.get("/{product_id}", response_model=ProductDetail, operation_id="getProduct")
async def get_product(product_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PRODUCT_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> ProductDetail:
    return await service.get_product_detail(db, product_id=product_id)


@products_router.patch("/{product_id}", response_model=ProductPublic, operation_id="updateProduct")
async def update_product(product_id: UUID, payload: ProductUpdate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PRODUCT_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> ProductPublic:
    return await service.update_product(db, product_id=product_id, payload=payload)


@features_router.get("", response_model=PageResponse[FeatureListItem], operation_id="listFeatures")
async def list_features(auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.FEATURE_READ))], db: Annotated[AsyncSession, Depends(get_db_session)], page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20, search: str | None = None, product_id: UUID | None = None, is_active: bool | None = None, sort_by: Literal["name", "created_at"] = "name", sort_order: Literal["asc", "desc"] = "asc") -> PageResponse[FeatureListItem]:
    return await service.list_features(db, page=page, page_size=page_size, search=search, product_id=product_id, is_active=is_active, sort_by=sort_by, sort_order=sort_order)


@features_router.post("", response_model=FeaturePublic, status_code=status.HTTP_201_CREATED, operation_id="createFeature")
async def create_feature(payload: FeatureCreate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.FEATURE_CREATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> FeaturePublic:
    return await service.create_feature(db, payload)


@features_router.get("/{feature_id}", response_model=FeatureDetail, operation_id="getFeature")
async def get_feature(feature_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.FEATURE_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> FeatureDetail:
    return await service.get_feature_detail(db, feature_id=feature_id)


@features_router.patch("/{feature_id}", response_model=FeaturePublic, operation_id="updateFeature")
async def update_feature(feature_id: UUID, payload: FeatureUpdate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.FEATURE_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> FeaturePublic:
    return await service.update_feature(db, feature_id=feature_id, payload=payload)


@plans_router.get("", response_model=PageResponse[PlanListItem], operation_id="listPlans")
async def list_plans(auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PLAN_READ))], db: Annotated[AsyncSession, Depends(get_db_session)], page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20, search: str | None = None, product_id: UUID | None = None, is_active: bool | None = None, is_default: bool | None = None, is_paid: bool | None = None, sort_by: Literal["sort_order", "price_amount", "created_at", "name"] = "sort_order", sort_order: Literal["asc", "desc"] = "asc") -> PageResponse[PlanListItem]:
    return await service.list_plans(db, page=page, page_size=page_size, search=search, product_id=product_id, is_active=is_active, is_default=is_default, is_paid=is_paid, sort_by=sort_by, sort_order=sort_order)


@plans_router.post("", response_model=PlanPublic, status_code=status.HTTP_201_CREATED, operation_id="createPlan")
async def create_plan(payload: PlanCreate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PLAN_CREATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> PlanPublic:
    return await service.create_plan(db, payload)


@plans_router.get("/{plan_id}", response_model=PlanDetail, operation_id="getPlan")
async def get_plan(plan_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PLAN_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> PlanDetail:
    return await service.get_plan_detail(db, plan_id=plan_id)


@plans_router.patch("/{plan_id}", response_model=PlanPublic, operation_id="updatePlan")
async def update_plan(plan_id: UUID, payload: PlanUpdate, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PLAN_UPDATE))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> PlanPublic:
    return await service.update_plan(db, plan_id=plan_id, payload=payload)


@plans_router.get("/{plan_id}/permissions", response_model=list[PlanPermissionDetail], operation_id="listPlanPermissions")
async def list_plan_permissions(plan_id: UUID, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PLAN_READ))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> list[PlanPermissionDetail]:
    return await service.list_plan_permissions(db, plan_id=plan_id)


@plans_router.put("/{plan_id}/permissions", response_model=list[PlanPermissionDetail], operation_id="replacePlanPermissions")
async def replace_plan_permissions(plan_id: UUID, payload: PlanPermissionAssignmentRequest, auth: Annotated[AuthContext, Depends(require_permission(CorePermissionCodes.PLAN_ASSIGN_PERMISSION))], db: Annotated[AsyncSession, Depends(get_db_session)]) -> list[PlanPermissionDetail]:
    return await service.replace_plan_permissions(db, plan_id=plan_id, payload=payload)
