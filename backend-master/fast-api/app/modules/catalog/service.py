from __future__ import annotations

from collections import defaultdict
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
    FeatureDetail,
    FeatureListItem,
    FeaturePermissionItem,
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
    return ConflictException(message="A default plan already exists for this product.", code=ErrorCode.DEFAULT_PLAN_ALREADY_EXISTS, field="is_default")


def _is_default_plan_unique_violation(error: IntegrityError) -> bool:
    diagnostic = getattr(error.orig, "diag", None)
    return getattr(diagnostic, "constraint_name", None) == "uq_plans_one_default_per_product" or "uq_plans_one_default_per_product" in str(error.orig)


def _feature_response(feature: Feature, product: Product, permissions: list[Permission], schema: type[FeaturePublic]) -> FeaturePublic:
    return schema(
        code=feature.code,
        product_code=feature.product_code,
        product_name=product.name,
        name=feature.name,
        description=feature.description,
        is_active=feature.is_active,
        created_at=feature.created_at,
        updated_at=feature.updated_at,
        permissions=[FeaturePermissionItem(code=item.code, name=item.name, description=item.description, is_active=item.is_active) for item in permissions],
    )


def _plan_permission_summary(permission: Permission) -> PlanPermissionSummary:
    return PlanPermissionSummary(code=permission.code, name=permission.name, description=permission.description, is_active=permission.is_active)


def _plan_list_item(plan: Plan, product: Product, permissions: list[Permission]) -> PlanListItem:
    return PlanListItem(
        id=plan.id,
        product_code=plan.product_code,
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
        permissions=[PlanListPermissionSummary(name=item.name, is_active=item.is_active) for item in permissions],
    )


def _validate_duration(duration_value: int | None, duration_unit: DurationUnit | str | None) -> None:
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
    feature_count, plan_count, default_plan_id = await repository.get_product_detail_counts(session, product.code)
    return ProductDetail(**ProductPublic.model_validate(product).model_dump(), feature_count=feature_count, plan_count=plan_count, default_plan_id=default_plan_id)


async def update_product(session: AsyncSession, *, product_id: UUID, payload: ProductUpdate) -> ProductPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        product = await repository.get_product_by_id(session, product_id)
        if product is None:
            raise _product_not_found()
        if changes.get("is_registration_enabled") is True and await repository.get_default_plan_for_product(session, product_code=product.code, active_only=True) is None:
            raise ConflictException(message="Registration requires an active default plan.", code=ErrorCode.PRODUCT_DEFAULT_PLAN_REQUIRED)
        product = await repository.update_product(session, product, changes)
    return ProductPublic.model_validate(product)


async def list_features(session: AsyncSession, *, page: int, page_size: int, search: str | None, product_code: str | None, is_active: bool | None, sort_by: Literal["name", "created_at"], sort_order: Literal["asc", "desc"]) -> PageResponse[FeatureListItem]:
    normalized_search = search.strip() if search else None
    normalized_product_code = _normalize_code(product_code) if product_code else None
    total = await repository.count_features(session, search=normalized_search, product_code=normalized_product_code, is_active=is_active)
    rows = await repository.list_features(session, page=page, page_size=page_size, search=normalized_search, product_code=normalized_product_code, is_active=is_active, sort_by=sort_by, sort_order=sort_order)
    permissions = await repository.list_permissions_for_feature_codes(session, {feature.code for feature, _ in rows})
    by_feature: dict[str, list[Permission]] = defaultdict(list)
    for permission in permissions:
        by_feature[permission.feature_code].append(permission)
    return PageResponse(items=[_feature_response(feature, product, by_feature[feature.code], FeatureListItem) for feature, product in rows], meta=_page_meta(page=page, page_size=page_size, total=total))


async def get_feature_detail(session: AsyncSession, *, feature_code: str) -> FeatureDetail:
    row = await repository.get_feature_with_product_by_code(session, _normalize_code(feature_code))
    if row is None:
        raise _feature_not_found()
    feature, product = row
    permissions = await repository.list_permissions_for_feature_codes(session, {feature.code})
    return _feature_response(feature, product, permissions, FeatureDetail)


async def update_feature(session: AsyncSession, *, feature_code: str, payload: FeatureUpdate) -> FeatureDetail:
    root_changes = payload.model_dump(exclude_unset=True, exclude={"permissions"})
    permission_updates = payload.permissions
    if not root_changes and not permission_updates:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    code = _normalize_code(feature_code)
    if root_changes.get("name", "valid") is None or root_changes.get("is_active", True) is None:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Feature name and active state cannot be null.", status_code=status.HTTP_400_BAD_REQUEST)
    for item in permission_updates or []:
        values = item.model_dump(exclude_unset=True)
        if values.get("name", "valid") is None or values.get("is_active", True) is None:
            raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Permission name and active state cannot be null.", status_code=status.HTTP_400_BAD_REQUEST)
    async with commit_or_rollback(session):
        row = await repository.get_feature_with_product_by_code(session, code)
        if row is None:
            raise _feature_not_found()
        feature, product = row
        requested_codes = {item.code for item in permission_updates or []}
        permissions = await rbac_repository.get_permissions_by_codes(session, requested_codes)
        permissions_by_code = {item.code: item for item in permissions}
        missing = requested_codes - permissions_by_code.keys()
        if missing:
            raise AppException(code=ErrorCode.PERMISSION_NOT_FOUND, message=f"Permission not found: {sorted(missing)[0]}.", status_code=status.HTTP_400_BAD_REQUEST)
        if any(item.feature_code != feature.code for item in permissions):
            raise AppException(code=ErrorCode.INVALID_PERMISSION_PRODUCT_FEATURE, message="Permission does not belong to this feature.", status_code=status.HTTP_400_BAD_REQUEST)
        child_changes = [(permissions_by_code[item.code], item.model_dump(exclude_unset=True, exclude={"code"})) for item in permission_updates or []]
        if not root_changes and not any(values for _, values in child_changes):
            raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
        if root_changes:
            feature = await repository.update_feature(session, feature, root_changes)
        for permission, values in child_changes:
            if values:
                await rbac_repository.update_permission(session, permission, values)
    all_permissions = await repository.list_permissions_for_feature_codes(session, {feature.code})
    return _feature_response(feature, product, all_permissions, FeatureDetail)


async def list_plans(session: AsyncSession, *, page: int, page_size: int, search: str | None, product_code: str | None, is_active: bool | None, is_default: bool | None, is_paid: bool | None, sort_by: Literal["sort_order", "price_amount", "created_at", "name"], sort_order: Literal["asc", "desc"]) -> PageResponse[PlanListItem]:
    normalized_search = search.strip() if search else None
    normalized_product_code = _normalize_code(product_code) if product_code else None
    filters = dict(search=normalized_search, product_code=normalized_product_code, is_active=is_active, is_default=is_default, is_paid=is_paid)
    total = await repository.count_plans(session, **filters)
    rows = await repository.list_plans(session, page=page, page_size=page_size, sort_by=sort_by, sort_order=sort_order, **filters)
    by_plan: dict[UUID, list[Permission]] = defaultdict(list)
    for assignment, permission in await repository.list_plan_permissions_by_plan_ids(session, plan_ids={plan.id for plan, _ in rows}):
        by_plan[assignment.plan_id].append(permission)
    return PageResponse(items=[_plan_list_item(plan, product, by_plan[plan.id]) for plan, product in rows], meta=_page_meta(page=page, page_size=page_size, total=total))


async def create_plan(session: AsyncSession, payload: PlanCreate) -> PlanPublic:
    code = _normalize_code(payload.code)
    _validate_duration(payload.duration_value, payload.duration_unit)
    try:
        async with commit_or_rollback(session):
            product = await repository.get_product_by_code(session, payload.product_code)
            if product is None:
                raise _product_not_found()
            if await repository.get_plan_by_product_and_code(session, product_code=product.code, code=code):
                raise ConflictException(message="Plan code already exists for product.", code=ErrorCode.PLAN_CODE_ALREADY_EXISTS, field="code")
            if payload.is_default:
                if not payload.is_active:
                    raise ConflictException(message="Default plan must be active.", code=ErrorCode.DEFAULT_PLAN_REQUIRED)
                if await repository.get_other_default_plan(session, product_code=product.code):
                    raise _default_plan_conflict()
            plan = await repository.create_plan(session, Plan(product_code=product.code, code=code, name=payload.name, description=payload.description, is_default=payload.is_default, is_paid=payload.is_paid, duration_value=payload.duration_value, duration_unit=payload.duration_unit.value if payload.duration_unit else None, price_amount=payload.price_amount, currency=payload.currency, is_active=payload.is_active, sort_order=payload.sort_order))
    except IntegrityError as error:
        if _is_default_plan_unique_violation(error):
            raise _default_plan_conflict() from error
        raise
    return PlanPublic.model_validate(plan)


async def get_plan_detail(session: AsyncSession, *, plan_id: UUID) -> PlanDetail:
    plan = await repository.get_plan_by_id(session, plan_id)
    if plan is None:
        raise _plan_not_found()
    permissions = [_plan_permission_summary(permission) for _, permission in await repository.list_plan_permissions(session, plan_id=plan.id)]
    return PlanDetail(**PlanPublic.model_validate(plan).model_dump(), permission_count=len(permissions), permissions=permissions)


async def update_plan(session: AsyncSession, *, plan_id: UUID, payload: PlanUpdate) -> PlanPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    try:
        async with commit_or_rollback(session):
            plan = await repository.get_plan_by_id(session, plan_id)
            if plan is None:
                raise _plan_not_found()
            product = await repository.get_product_by_code(session, plan.product_code)
            _validate_duration(changes.get("duration_value", plan.duration_value), changes.get("duration_unit", plan.duration_unit))
            if changes.get("is_default") is False and plan.is_default and product and product.is_registration_enabled:
                raise ConflictException(message="A product with registration enabled must keep a default plan.", code=ErrorCode.DEFAULT_PLAN_REQUIRED, field="is_default")
            if changes.get("is_active") is False and plan.is_default and product and product.is_registration_enabled:
                raise ConflictException(message="Default plan cannot be deactivated while product registration is enabled.", code=ErrorCode.DEFAULT_PLAN_CANNOT_BE_DEACTIVATED)
            if changes.get("is_default") is True:
                if changes.get("is_active", plan.is_active) is False:
                    raise ConflictException(message="Default plan must be active.", code=ErrorCode.DEFAULT_PLAN_REQUIRED)
                if await repository.get_other_default_plan(session, product_code=plan.product_code, exclude_plan_id=plan.id):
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
    if await repository.get_plan_by_id(session, plan_id) is None:
        raise _plan_not_found()
    return [PlanPermissionDetail(plan_id=row.plan_id, permission_code=row.permission_code, permission_name=permission.name, created_at=row.created_at) for row, permission in await repository.list_plan_permissions(session, plan_id=plan_id)]


async def replace_plan_permissions(session: AsyncSession, *, plan_id: UUID, payload: PlanPermissionAssignmentRequest) -> list[PlanPermissionDetail]:
    requested = set(payload.permission_codes)
    async with commit_or_rollback(session):
        plan = await repository.get_plan_by_id(session, plan_id)
        if plan is None:
            raise _plan_not_found()
        rows = await rbac_repository.get_permissions_with_features_by_codes(session, requested)
        found = {permission.code for permission, _ in rows}
        if requested - found:
            raise AppException(code=ErrorCode.INVALID_PLAN_PERMISSION, message="One or more permissions do not exist.", status_code=status.HTTP_400_BAD_REQUEST)
        if any(feature.product_code != plan.product_code for _, feature in rows):
            raise AppException(code=ErrorCode.INVALID_PLAN_PERMISSION, message="Plan permissions must belong to the same product.", status_code=status.HTTP_400_BAD_REQUEST)
        await repository.replace_plan_permissions(session, plan_id=plan.id, permission_codes=requested)
    return await list_plan_permissions(session, plan_id=plan_id)


async def list_public_products(session: AsyncSession) -> list[PublicProductListItem]:
    rows = await repository.list_public_products(session)
    return [PublicProductListItem(id=product.id, code=product.code, name=product.name, description=product.description, default_plan=_public_plan(plan)) for product, plan in rows]


async def get_public_product(session: AsyncSession, *, product_code: str) -> PublicProductDetail:
    product = await repository.get_public_product_by_code(session, _normalize_code(product_code))
    if product is None:
        raise _product_not_found()
    plans = await repository.list_active_plans_for_product(session, product_code=product.code)
    if not any(plan.is_default for plan in plans):
        raise NotFoundException(message="Product has no available default plan.", code=ErrorCode.NO_DEFAULT_PLAN_AVAILABLE)
    return PublicProductDetail(id=product.id, code=product.code, name=product.name, description=product.description, plans=[_public_plan(plan) for plan in plans])
