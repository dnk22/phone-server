from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from math import ceil
from typing import Literal
from uuid import UUID

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.database.session import commit_or_rollback
from app.modules.catalog import repository
from app.modules.catalog.models import Feature, Plan, Product
from app.modules.catalog.schemas import (
    FeatureCreate,
    FeatureDetail,
    FeatureListItem,
    FeaturePublic,
    FeatureUpdate,
    PlanCreate,
    PlanDetail,
    PlanListItem,
    PlanListPermissionSummary,
    PlanPermissionAssignmentRequest,
    PlanPermissionDetail,
    PlanPermissionSummary,
    PlanPublic,
    PlanUpdate,
    ProductDetail,
    ProductListItem,
    ProductPublic,
    ProductUpdate,
    PublicPlanSummary,
    PublicProductDetail,
    PublicProductListItem,
)
from app.modules.rbac import repository as rbac_repository
from app.modules.rbac.models import Permission
from app.shared.enums import DurationUnit
from app.shared.schemas import PageMeta, PageResponse


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(page=page, page_size=page_size, total=total, total_pages=ceil(total / page_size) if total else 0)


def _normalize_code(code: str) -> str:
    return code.strip().lower()


def _product_not_found() -> NotFoundException:
    return NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)


def _feature_not_found() -> NotFoundException:
    return NotFoundException(message="Feature not found.", code=ErrorCode.FEATURE_NOT_FOUND)


def _plan_not_found() -> NotFoundException:
    return NotFoundException(message="Plan not found.", code=ErrorCode.PLAN_NOT_FOUND)


def _default_plan_conflict() -> ConflictException:
    return ConflictException(
        message="A default plan already exists for this product.",
        code=ErrorCode.DEFAULT_PLAN_ALREADY_EXISTS,
        field="is_default",
    )


def _is_default_plan_unique_violation(error: IntegrityError) -> bool:
    diagnostic = getattr(error.orig, "diag", None)
    return (
        getattr(diagnostic, "constraint_name", None)
        == "uq_plans_one_default_per_product"
        or "uq_plans_one_default_per_product" in str(error.orig)
    )


def _plan_permission_summary(permission: Permission) -> PlanPermissionSummary:
    return PlanPermissionSummary(
        id=permission.id,
        code=permission.code,
        name=permission.name,
        description=permission.description,
        is_active=permission.is_active,
    )


def _plan_list_item(
    plan: Plan,
    product: Product,
    permissions: list[Permission],
) -> PlanListItem:
    return PlanListItem(
        id=plan.id,
        product_id=plan.product_id,
        product_name=product.name,
        code=plan.code,
        name=plan.name,
        description=plan.description,
        is_default=plan.is_default,
        is_paid=plan.is_paid,
        duration_value=plan.duration_value,
        duration_unit=plan.duration_unit,
        price_amount=plan.price_amount,
        currency=plan.currency,
        is_active=plan.is_active,
        sort_order=plan.sort_order,
        permissions=[
            PlanListPermissionSummary(
                name=permission.name,
                is_active=permission.is_active,
            )
            for permission in permissions
        ],
    )


def _validate_duration(duration_value: int | None, duration_unit: DurationUnit | None) -> None:
    if (duration_value is None) != (duration_unit is None):
        raise AppException(code=ErrorCode.INVALID_PLAN_DURATION, message="duration_value and duration_unit must be provided together.", status_code=status.HTTP_400_BAD_REQUEST)


def _public_plan(plan: Plan) -> PublicPlanSummary:
    return PublicPlanSummary.model_validate(plan, from_attributes=True)


async def list_products(session: AsyncSession, *, page: int, page_size: int, search: str | None, is_active: bool | None, is_registration_enabled: bool | None, sort_by: Literal["sort_order", "name", "created_at"], sort_order: Literal["asc", "desc"]) -> PageResponse[ProductListItem]:
    normalized_search = search.strip() if search else None
    total = await repository.count_products(session, search=normalized_search, is_active=is_active, is_registration_enabled=is_registration_enabled)
    products = await repository.list_products(session, page=page, page_size=page_size, search=normalized_search, is_active=is_active, is_registration_enabled=is_registration_enabled, sort_by=sort_by, sort_order=sort_order)
    return PageResponse(items=[ProductListItem.model_validate(item) for item in products], meta=_page_meta(page=page, page_size=page_size, total=total))


async def get_product_detail(session: AsyncSession, *, product_id: UUID) -> ProductDetail:
    product = await repository.get_product_by_id(session, product_id)
    if product is None:
        raise _product_not_found()
    feature_count, plan_count, default_plan_id = await repository.get_product_detail_counts(session, product.id)
    return ProductDetail(**ProductPublic.model_validate(product).model_dump(), feature_count=feature_count, plan_count=plan_count, default_plan_id=default_plan_id)


async def update_product(session: AsyncSession, *, product_id: UUID, payload: ProductUpdate) -> ProductPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        product = await repository.get_product_by_id(session, product_id)
        if product is None:
            raise _product_not_found()
        if changes.get("is_registration_enabled") is True:
            default_plan = await repository.get_default_plan_for_product(session, product_id=product.id, active_only=True)
            if default_plan is None:
                raise ConflictException(message="Registration requires an active default plan.", code=ErrorCode.PRODUCT_DEFAULT_PLAN_REQUIRED)
        product = await repository.update_product(session, product, changes)
    return ProductPublic.model_validate(product)


async def list_features(session: AsyncSession, *, page: int, page_size: int, search: str | None, product_id: UUID | None, is_active: bool | None, sort_by: Literal["name", "created_at"], sort_order: Literal["asc", "desc"]) -> PageResponse[FeatureListItem]:
    normalized_search = search.strip() if search else None
    total = await repository.count_features(session, search=normalized_search, product_id=product_id, is_active=is_active)
    features = await repository.list_features(session, page=page, page_size=page_size, search=normalized_search, product_id=product_id, is_active=is_active, sort_by=sort_by, sort_order=sort_order)
    return PageResponse(items=[FeatureListItem.model_validate(feature) for feature in features], meta=_page_meta(page=page, page_size=page_size, total=total))


async def create_feature(session: AsyncSession, payload: FeatureCreate) -> FeaturePublic:
    code = _normalize_code(payload.code)
    async with commit_or_rollback(session):
        product = await repository.get_product_by_id(session, payload.product_id)
        if product is None:
            raise _product_not_found()
        if await repository.get_feature_by_product_and_code(session, product_id=payload.product_id, code=code):
            raise ConflictException(message="Feature code already exists for product.", code=ErrorCode.FEATURE_CODE_ALREADY_EXISTS, field="code")
        feature = await repository.create_feature(session, Feature(product_id=payload.product_id, code=code, name=payload.name, description=payload.description, is_active=payload.is_active))
    return FeaturePublic.model_validate(feature)


async def get_feature_detail(session: AsyncSession, *, feature_id: UUID) -> FeatureDetail:
    feature = await repository.get_feature_by_id(session, feature_id)
    if feature is None:
        raise _feature_not_found()
    return FeatureDetail.model_validate(feature)


async def update_feature(session: AsyncSession, *, feature_id: UUID, payload: FeatureUpdate) -> FeaturePublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        feature = await repository.get_feature_by_id(session, feature_id)
        if feature is None:
            raise _feature_not_found()
        feature = await repository.update_feature(session, feature, changes)
    return FeaturePublic.model_validate(feature)


async def list_plans(session: AsyncSession, *, page: int, page_size: int, search: str | None, product_id: UUID | None, is_active: bool | None, is_default: bool | None, is_paid: bool | None, sort_by: Literal["sort_order", "price_amount", "created_at", "name"], sort_order: Literal["asc", "desc"]) -> PageResponse[PlanListItem]:
    normalized_search = search.strip() if search else None
    total = await repository.count_plans(session, search=normalized_search, product_id=product_id, is_active=is_active, is_default=is_default, is_paid=is_paid)
    plan_rows = await repository.list_plans(session, page=page, page_size=page_size, search=normalized_search, product_id=product_id, is_active=is_active, is_default=is_default, is_paid=is_paid, sort_by=sort_by, sort_order=sort_order)
    permissions_by_plan_id: dict[UUID, list[Permission]] = defaultdict(list)
    permission_rows = await repository.list_plan_permissions_by_plan_ids(
        session,
        plan_ids={plan.id for plan, _ in plan_rows},
    )
    for assignment, permission in permission_rows:
        permissions_by_plan_id[assignment.plan_id].append(permission)
    return PageResponse(
        items=[
            _plan_list_item(
                plan,
                product,
                permissions_by_plan_id[plan.id],
            )
            for plan, product in plan_rows
        ],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def create_plan(session: AsyncSession, payload: PlanCreate) -> PlanPublic:
    code = _normalize_code(payload.code)
    _validate_duration(payload.duration_value, payload.duration_unit)
    try:
        async with commit_or_rollback(session):
            product = await repository.get_product_by_id(session, payload.product_id)
            if product is None:
                raise _product_not_found()
            if await repository.get_plan_by_product_and_code(session, product_id=payload.product_id, code=code):
                raise ConflictException(message="Plan code already exists for product.", code=ErrorCode.PLAN_CODE_ALREADY_EXISTS, field="code")
            if payload.is_default:
                if not payload.is_active:
                    raise ConflictException(message="Default plan must be active.", code=ErrorCode.DEFAULT_PLAN_REQUIRED)
                if await repository.get_other_default_plan(session, product_id=payload.product_id):
                    raise _default_plan_conflict()
            plan = await repository.create_plan(session, Plan(product_id=payload.product_id, code=code, name=payload.name, description=payload.description, is_default=payload.is_default, is_paid=payload.is_paid, duration_value=payload.duration_value, duration_unit=payload.duration_unit.value if payload.duration_unit else None, price_amount=payload.price_amount, currency=payload.currency, is_active=payload.is_active, sort_order=payload.sort_order))
    except IntegrityError as error:
        if _is_default_plan_unique_violation(error):
            raise _default_plan_conflict() from error
        raise
    return PlanPublic.model_validate(plan)


async def get_plan_detail(session: AsyncSession, *, plan_id: UUID) -> PlanDetail:
    plan = await repository.get_plan_by_id(session, plan_id)
    if plan is None:
        raise _plan_not_found()
    permission_rows = await repository.list_plan_permissions(session, plan_id=plan.id)
    permissions = [
        _plan_permission_summary(permission)
        for _, permission in permission_rows
    ]
    return PlanDetail(
        **PlanPublic.model_validate(plan).model_dump(),
        permission_count=len(permissions),
        permissions=permissions,
    )


async def update_plan(session: AsyncSession, *, plan_id: UUID, payload: PlanUpdate) -> PlanPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    try:
        async with commit_or_rollback(session):
            plan = await repository.get_plan_by_id(session, plan_id)
            if plan is None:
                raise _plan_not_found()
            product = await repository.get_product_by_id(session, plan.product_id)
            duration_value = changes.get("duration_value", plan.duration_value)
            duration_unit = changes.get("duration_unit", plan.duration_unit)
            _validate_duration(duration_value, duration_unit)
            if changes.get("is_default") is False and plan.is_default and product and product.is_registration_enabled:
                raise ConflictException(message="A product with registration enabled must keep a default plan.", code=ErrorCode.DEFAULT_PLAN_REQUIRED, field="is_default")
            if changes.get("is_active") is False and plan.is_default and product and product.is_registration_enabled:
                raise ConflictException(message="Default plan cannot be deactivated while product registration is enabled.", code=ErrorCode.DEFAULT_PLAN_CANNOT_BE_DEACTIVATED)
            if changes.get("is_default") is True:
                if changes.get("is_active", plan.is_active) is False:
                    raise ConflictException(message="Default plan must be active.", code=ErrorCode.DEFAULT_PLAN_REQUIRED)
                if await repository.get_other_default_plan(session, product_id=plan.product_id, exclude_plan_id=plan.id):
                    raise _default_plan_conflict()
            if "duration_unit" in changes and changes["duration_unit"] is not None:
                changes["duration_unit"] = changes["duration_unit"].value
            plan = await repository.update_plan(session, plan, changes)
    except IntegrityError as error:
        if _is_default_plan_unique_violation(error):
            raise _default_plan_conflict() from error
        raise
    return PlanPublic.model_validate(plan)


async def list_plan_permissions(session: AsyncSession, *, plan_id: UUID) -> list[PlanPermissionDetail]:
    plan = await repository.get_plan_by_id(session, plan_id)
    if plan is None:
        raise _plan_not_found()
    rows = await repository.list_plan_permissions(session, plan_id=plan.id)
    return [
        PlanPermissionDetail(
            plan_id=row.plan_id,
            permission_id=row.permission_id,
            permission_code=permission.code,
            permission_name=permission.name,
            created_at=row.created_at,
        )
        for row, permission in rows
    ]


async def replace_plan_permissions(session: AsyncSession, *, plan_id: UUID, payload: PlanPermissionAssignmentRequest) -> list[PlanPermissionDetail]:
    permission_ids = set(payload.permission_ids)
    async with commit_or_rollback(session):
        plan = await repository.get_plan_by_id(session, plan_id)
        if plan is None:
            raise _plan_not_found()
        permissions = await rbac_repository.get_permissions_by_ids(session, permission_ids)
        if permission_ids - {permission.id for permission in permissions}:
            raise AppException(code=ErrorCode.INVALID_PLAN_PERMISSION, message="One or more permissions do not exist.", status_code=status.HTTP_400_BAD_REQUEST)
        for permission in permissions:
            if permission.product_id != plan.product_id:
                raise AppException(code=ErrorCode.INVALID_PLAN_PERMISSION, message="Plan permissions must belong to the same product.", status_code=status.HTTP_400_BAD_REQUEST)
        await repository.replace_plan_permissions(session, plan_id=plan.id, permission_ids=permission_ids)
    return await list_plan_permissions(session, plan_id=plan_id)


async def list_public_products(session: AsyncSession) -> list[PublicProductListItem]:
    rows = await repository.list_public_products(session)
    return [PublicProductListItem(id=product.id, code=product.code, name=product.name, description=product.description, default_plan=_public_plan(plan)) for product, plan in rows]


async def get_public_product(session: AsyncSession, *, product_code: str) -> PublicProductDetail:
    product = await repository.get_public_product_by_code(session, _normalize_code(product_code))
    if product is None:
        raise _product_not_found()
    plans = await repository.list_active_plans_for_product(session, product_id=product.id)
    if not any(plan.is_default for plan in plans):
        raise NotFoundException(message="Product has no available default plan.", code=ErrorCode.NO_DEFAULT_PLAN_AVAILABLE)
    return PublicProductDetail(id=product.id, code=product.code, name=product.name, description=product.description, plans=[_public_plan(plan) for plan in plans])
