from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from math import ceil
from typing import Literal
from uuid import UUID

from dateutil.relativedelta import relativedelta
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_codes import ErrorCode
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.database.mixins import utc_now
from app.modules.catalog import repository as catalog_repository
from app.modules.catalog.models import Plan, Product
from app.modules.identity import repository as identity_repository
from app.modules.subscription import repository
from app.modules.subscription.models import UserSubscription
from app.modules.subscription.schemas import (
    AdminSubscriptionCreateRequest,
    ChangeSubscriptionPlanRequest,
    MySubscriptionDetail,
    PlanSummary,
    ProductSummary,
    SubscriptionDetail,
    SubscriptionListItem,
    SubscriptionPublic,
    SubscriptionUpdateRequest,
    UserSummary,
)
from app.shared.enums import DurationUnit, SubscriptionStatus
from app.shared.schemas import PageMeta, PageResponse

VALID_TRANSITIONS = {
    SubscriptionStatus.PENDING: {SubscriptionStatus.ACTIVE, SubscriptionStatus.CANCELLED},
    SubscriptionStatus.ACTIVE: {SubscriptionStatus.SUSPENDED, SubscriptionStatus.CANCELLED, SubscriptionStatus.EXPIRED},
    SubscriptionStatus.SUSPENDED: {SubscriptionStatus.ACTIVE, SubscriptionStatus.CANCELLED, SubscriptionStatus.EXPIRED},
    SubscriptionStatus.EXPIRED: set(),
    SubscriptionStatus.CANCELLED: set(),
}


@asynccontextmanager
async def _transaction(session: AsyncSession):
    if session.in_transaction():
        async with session.begin_nested():
            yield
    else:
        async with session.begin():
            yield


def calculate_plan_expiry(
    starts_at: datetime,
    duration_value: int | None,
    duration_unit: DurationUnit | str | None,
) -> datetime | None:
    if duration_value is None or duration_unit is None:
        return None
    unit = DurationUnit(duration_unit)
    if unit == DurationUnit.DAY:
        return starts_at + timedelta(days=duration_value)
    if unit == DurationUnit.WEEK:
        return starts_at + timedelta(weeks=duration_value)
    if unit == DurationUnit.MONTH:
        return starts_at + relativedelta(months=duration_value)
    return starts_at + relativedelta(years=duration_value)


def validate_subscription_transition(old: SubscriptionStatus | str, new: SubscriptionStatus | str) -> None:
    old_status = SubscriptionStatus(old)
    new_status = SubscriptionStatus(new)
    if old_status == new_status:
        return
    if new_status not in VALID_TRANSITIONS[old_status]:
        raise ConflictException(
            message="Invalid subscription status transition.",
            code=ErrorCode.INVALID_SUBSCRIPTION_TRANSITION,
        )


def is_subscription_effective(subscription: UserSubscription, now: datetime) -> bool:
    return (
        subscription.status == SubscriptionStatus.ACTIVE.value
        and subscription.starts_at <= now
        and (subscription.expires_at is None or subscription.expires_at > now)
    )


def _page_meta(*, page: int, page_size: int, total: int) -> PageMeta:
    return PageMeta(page=page, page_size=page_size, total=total, total_pages=ceil(total / page_size) if total else 0)


def _not_found() -> NotFoundException:
    return NotFoundException(message="Subscription not found.", code=ErrorCode.SUBSCRIPTION_NOT_FOUND)


def _summary_product(product: Product) -> ProductSummary:
    return ProductSummary(id=product.id, code=product.code, name=product.name)


def _summary_plan(plan: Plan) -> PlanSummary:
    return PlanSummary(id=plan.id, code=plan.code, name=plan.name, is_default=plan.is_default, is_paid=plan.is_paid)


def _detail(row: tuple[UserSubscription, object, Product, Plan], now: datetime) -> SubscriptionDetail:
    subscription, user, product, plan = row
    return SubscriptionDetail(
        **SubscriptionPublic.model_validate(subscription).model_dump(),
        user=UserSummary(id=user.id, email=user.email, full_name=user.full_name),
        product=_summary_product(product),
        plan=_summary_plan(plan),
        effective_now=is_subscription_effective(subscription, now) and product.is_active and plan.is_active and user.is_active,
    )


def _my_detail(row: tuple[UserSubscription, Product, Plan], now: datetime) -> MySubscriptionDetail:
    subscription, product, plan = row
    return MySubscriptionDetail(
        **SubscriptionPublic.model_validate(subscription).model_dump(exclude={"user_id", "cancelled_at", "created_by"}),
        product=_summary_product(product),
        plan=_summary_plan(plan),
        effective_now=is_subscription_effective(subscription, now) and product.is_active and plan.is_active,
    )


async def _get_subscription_row_or_raise(session: AsyncSession, subscription_id: UUID) -> tuple[UserSubscription, object, Product, Plan]:
    row = await repository.get_subscription_detail(session, subscription_id)
    if row is None:
        raise _not_found()
    return row


async def _validate_user_product_plan(session: AsyncSession, *, user_id: UUID, product_id: UUID, plan_id: UUID) -> tuple[object, Product, Plan]:
    user = await identity_repository.get_user_by_id(session, user_id)
    if user is None or not user.is_active:
        raise AppException(code=ErrorCode.USER_NOT_FOUND, message="User not found or inactive.", status_code=status.HTTP_404_NOT_FOUND)
    product = await catalog_repository.get_product_by_id(session, product_id)
    if product is None:
        raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
    if not product.is_active:
        raise ConflictException(message="Product is inactive.", code=ErrorCode.PRODUCT_INACTIVE)
    plan = await catalog_repository.get_plan_by_id(session, plan_id)
    if plan is None:
        raise NotFoundException(message="Plan not found.", code=ErrorCode.PLAN_NOT_FOUND)
    if plan.product_id != product.id:
        raise AppException(code=ErrorCode.SUBSCRIPTION_PLAN_PRODUCT_MISMATCH, message="Plan does not belong to product.", status_code=status.HTTP_400_BAD_REQUEST)
    if not plan.is_active:
        raise ConflictException(message="Plan is inactive.", code=ErrorCode.PLAN_INACTIVE)
    return user, product, plan


def _intervals_overlap(a_start: datetime, a_end: datetime | None, b_start: datetime, b_end: datetime | None) -> bool:
    return a_start < (b_end or datetime.max.replace(tzinfo=a_start.tzinfo)) and b_start < (a_end or datetime.max.replace(tzinfo=b_start.tzinfo))


def _ensure_no_effective_overlap(subscriptions: list[UserSubscription], *, starts_at: datetime, expires_at: datetime | None, exclude_id: UUID | None, now: datetime) -> None:
    for subscription in subscriptions:
        if exclude_id is not None and subscription.id == exclude_id:
            continue
        if subscription.status != SubscriptionStatus.ACTIVE.value:
            continue
        if subscription.expires_at is not None and subscription.expires_at <= now:
            subscription.status = SubscriptionStatus.EXPIRED.value
            continue
        if _intervals_overlap(subscription.starts_at, subscription.expires_at, starts_at, expires_at):
            raise ConflictException(message="Subscription overlaps an effective subscription for this product.", code=ErrorCode.SUBSCRIPTION_OVERLAP)


async def reconcile_user_subscription_states(session: AsyncSession, *, user_id: UUID, now: datetime | None = None) -> None:
    effective_at = now or utc_now()
    async with _transaction(session):
        await repository.mark_expired_active_subscriptions_for_user(session, user_id=user_id, now=effective_at)
        rows = await repository.list_user_subscriptions(session, user_id=user_id)
        product_ids = {product.id for _, product, _ in rows}
        for product_id in product_ids:
            subscriptions = await repository.lock_user_product_subscriptions(session, user_id=user_id, product_id=product_id)
            if any(is_subscription_effective(item, effective_at) for item in subscriptions):
                continue
            if not any(item.status == SubscriptionStatus.EXPIRED.value for item in subscriptions):
                continue
            product = await catalog_repository.get_product_by_id(session, product_id)
            default_plan = await catalog_repository.get_default_plan_for_product(session, product_id=product_id, active_only=True)
            if product is None or not product.is_active or default_plan is None:
                continue
            starts_at = effective_at
            expires_at = calculate_plan_expiry(starts_at, default_plan.duration_value, default_plan.duration_unit)
            await repository.create_subscription(
                session,
                UserSubscription(user_id=user_id, product_id=product_id, plan_id=default_plan.id, status=SubscriptionStatus.ACTIVE.value, starts_at=starts_at, expires_at=expires_at, created_by=None),
            )


async def get_effective_plan_ids_for_user(session: AsyncSession, *, user_id: UUID, now: datetime | None = None) -> set[UUID]:
    effective_at = now or utc_now()
    await reconcile_user_subscription_states(session, user_id=user_id, now=effective_at)
    return await repository.get_effective_plan_ids_for_user(session, user_id=user_id, now=effective_at)


async def get_effective_product_ids_for_user(session: AsyncSession, *, user_id: UUID, now: datetime | None = None) -> set[UUID]:
    effective_at = now or utc_now()
    await reconcile_user_subscription_states(session, user_id=user_id, now=effective_at)
    return await repository.get_effective_product_ids_for_user(session, user_id=user_id, now=effective_at)


async def list_subscriptions_admin(session: AsyncSession, *, page: int, page_size: int, user_id: UUID | None, product_id: UUID | None, plan_id: UUID | None, status_filter: SubscriptionStatus | None, active_now: bool | None, expires_before: datetime | None, expires_after: datetime | None, sort_by: Literal["created_at", "starts_at", "expires_at"], sort_order: Literal["asc", "desc"]) -> PageResponse[SubscriptionListItem]:
    now = utc_now()
    total = await repository.count_subscriptions(session, user_id=user_id, product_id=product_id, plan_id=plan_id, status=status_filter, active_now=active_now, expires_before=expires_before, expires_after=expires_after, now=now)
    items = await repository.list_subscriptions(session, page=page, page_size=page_size, user_id=user_id, product_id=product_id, plan_id=plan_id, status=status_filter, active_now=active_now, expires_before=expires_before, expires_after=expires_after, sort_by=sort_by, sort_order=sort_order, now=now)
    return PageResponse(items=[SubscriptionListItem.model_validate(item) for item in items], meta=_page_meta(page=page, page_size=page_size, total=total))


async def create_subscription_admin(session: AsyncSession, payload: AdminSubscriptionCreateRequest, *, created_by: UUID) -> SubscriptionPublic:
    starts_at = payload.starts_at or utc_now()
    async with session.begin():
        _, product, plan = await _validate_user_product_plan(session, user_id=payload.user_id, product_id=payload.product_id, plan_id=payload.plan_id)
        await repository.lock_user_product_subscriptions(session, user_id=payload.user_id, product_id=product.id)
        expires_at = payload.expires_at if payload.expires_at is not None else calculate_plan_expiry(starts_at, plan.duration_value, plan.duration_unit)
        _ensure_no_effective_overlap(await repository.lock_user_product_subscriptions(session, user_id=payload.user_id, product_id=product.id), starts_at=starts_at, expires_at=expires_at, exclude_id=None, now=utc_now())
        subscription = await repository.create_subscription(session, UserSubscription(user_id=payload.user_id, product_id=product.id, plan_id=plan.id, status=payload.status.value, starts_at=starts_at, expires_at=expires_at, auto_renew=payload.auto_renew, created_by=created_by))
    return SubscriptionPublic.model_validate(subscription)


async def get_subscription_detail_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionDetail:
    now = utc_now()
    row = await _get_subscription_row_or_raise(session, subscription_id)
    return _detail(row, now)


async def update_subscription_admin(session: AsyncSession, *, subscription_id: UUID, payload: SubscriptionUpdateRequest) -> SubscriptionPublic:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code=ErrorCode.VALIDATION_ERROR, message="Update payload cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
    async with session.begin():
        subscription = await repository.get_subscription_by_id(session, subscription_id)
        if subscription is None:
            raise _not_found()
        if "status" in changes:
            validate_subscription_transition(subscription.status, changes["status"])
            changes["status"] = changes["status"].value
            if changes["status"] == SubscriptionStatus.CANCELLED.value:
                changes["cancelled_at"] = utc_now()
        starts_at = changes.get("starts_at", subscription.starts_at)
        expires_at = changes.get("expires_at", subscription.expires_at)
        if expires_at is not None and expires_at <= starts_at:
            raise AppException(code=ErrorCode.VALIDATION_ERROR, message="expires_at must be greater than starts_at.", status_code=status.HTTP_400_BAD_REQUEST)
        if changes.get("status", subscription.status) == SubscriptionStatus.ACTIVE.value:
            locked = await repository.lock_user_product_subscriptions(session, user_id=subscription.user_id, product_id=subscription.product_id)
            _ensure_no_effective_overlap(locked, starts_at=starts_at, expires_at=expires_at, exclude_id=subscription.id, now=utc_now())
        subscription = await repository.update_subscription(session, subscription, changes)
    return SubscriptionPublic.model_validate(subscription)


async def change_subscription_plan_admin(session: AsyncSession, *, subscription_id: UUID, payload: ChangeSubscriptionPlanRequest, created_by: UUID) -> SubscriptionPublic:
    starts_at = payload.starts_at or utc_now()
    async with session.begin():
        current = await repository.get_subscription_by_id(session, subscription_id)
        if current is None:
            raise _not_found()
        plan = await catalog_repository.get_plan_by_id(session, payload.plan_id)
        if plan is None:
            raise NotFoundException(message="Plan not found.", code=ErrorCode.PLAN_NOT_FOUND)
        if plan.product_id != current.product_id:
            raise AppException(code=ErrorCode.SUBSCRIPTION_PLAN_PRODUCT_MISMATCH, message="Plan does not belong to subscription product.", status_code=status.HTTP_400_BAD_REQUEST)
        if not plan.is_active:
            raise ConflictException(message="Plan is inactive.", code=ErrorCode.PLAN_INACTIVE)
        locked = await repository.lock_user_product_subscriptions(session, user_id=current.user_id, product_id=current.product_id)
        expires_at = payload.expires_at if payload.expires_at is not None else calculate_plan_expiry(starts_at, plan.duration_value, plan.duration_unit)
        _ensure_no_effective_overlap(locked, starts_at=starts_at, expires_at=expires_at, exclude_id=current.id, now=utc_now())
        if current.status == SubscriptionStatus.ACTIVE.value:
            await repository.update_subscription(session, current, {"status": SubscriptionStatus.CANCELLED.value, "cancelled_at": utc_now()})
        new_subscription = await repository.create_subscription(session, UserSubscription(user_id=current.user_id, product_id=current.product_id, plan_id=plan.id, status=SubscriptionStatus.ACTIVE.value, starts_at=starts_at, expires_at=expires_at, auto_renew=payload.auto_renew if payload.auto_renew is not None else current.auto_renew, created_by=created_by))
    return SubscriptionPublic.model_validate(new_subscription)


async def cancel_subscription_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionPublic:
    return await _set_status(session, subscription_id=subscription_id, status_value=SubscriptionStatus.CANCELLED, values={"cancelled_at": utc_now()})


async def suspend_subscription_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionPublic:
    return await _set_status(session, subscription_id=subscription_id, status_value=SubscriptionStatus.SUSPENDED, values={})


async def resume_subscription_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionPublic:
    async with session.begin():
        subscription = await repository.get_subscription_by_id(session, subscription_id)
        if subscription is None:
            raise _not_found()
        validate_subscription_transition(subscription.status, SubscriptionStatus.ACTIVE)
        now = utc_now()
        if subscription.expires_at is not None and subscription.expires_at <= now:
            await repository.update_subscription(session, subscription, {"status": SubscriptionStatus.EXPIRED.value})
            raise ConflictException(message="Subscription has expired.", code=ErrorCode.SUBSCRIPTION_EXPIRED)
        locked = await repository.lock_user_product_subscriptions(session, user_id=subscription.user_id, product_id=subscription.product_id)
        _ensure_no_effective_overlap(locked, starts_at=subscription.starts_at, expires_at=subscription.expires_at, exclude_id=subscription.id, now=now)
        subscription = await repository.update_subscription(session, subscription, {"status": SubscriptionStatus.ACTIVE.value})
    return SubscriptionPublic.model_validate(subscription)


async def _set_status(session: AsyncSession, *, subscription_id: UUID, status_value: SubscriptionStatus, values: dict[str, object]) -> SubscriptionPublic:
    async with session.begin():
        subscription = await repository.get_subscription_by_id(session, subscription_id)
        if subscription is None:
            raise _not_found()
        validate_subscription_transition(subscription.status, status_value)
        subscription = await repository.update_subscription(session, subscription, {"status": status_value.value, **values})
    return SubscriptionPublic.model_validate(subscription)


async def register_current_user_for_product(session: AsyncSession, *, user_id: UUID, product_code: str) -> MySubscriptionDetail:
    now = utc_now()
    async with session.begin():
        user = await identity_repository.get_user_by_id(session, user_id)
        product = await catalog_repository.get_product_by_code(session, product_code.strip().lower())
        if user is None or not user.is_active:
            raise AppException(code=ErrorCode.USER_NOT_FOUND, message="User not found or inactive.", status_code=status.HTTP_404_NOT_FOUND)
        if product is None:
            raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
        if not product.is_active:
            raise ConflictException(message="Product is inactive.", code=ErrorCode.PRODUCT_INACTIVE)
        if not product.is_registration_enabled:
            raise ConflictException(message="Product registration is disabled.", code=ErrorCode.PRODUCT_REGISTRATION_DISABLED)
        default_plan = await catalog_repository.get_default_plan_for_product(session, product_id=product.id, active_only=True)
        if default_plan is None:
            raise ConflictException(message="No default plan is available.", code=ErrorCode.NO_DEFAULT_PLAN_AVAILABLE)
        locked = await repository.lock_user_product_subscriptions(session, user_id=user_id, product_id=product.id)
        expires_at = calculate_plan_expiry(now, default_plan.duration_value, default_plan.duration_unit)
        if any(is_subscription_effective(item, now) for item in locked):
            raise ConflictException(message="Subscription is already active.", code=ErrorCode.SUBSCRIPTION_ALREADY_ACTIVE)
        _ensure_no_effective_overlap(locked, starts_at=now, expires_at=expires_at, exclude_id=None, now=now)
        subscription = await repository.create_subscription(session, UserSubscription(user_id=user_id, product_id=product.id, plan_id=default_plan.id, status=SubscriptionStatus.ACTIVE.value, starts_at=now, expires_at=expires_at, created_by=user_id))
    return _my_detail((subscription, product, default_plan), now)


async def list_current_user_subscriptions(session: AsyncSession, *, user_id: UUID) -> list[MySubscriptionDetail]:
    now = utc_now()
    await reconcile_user_subscription_states(session, user_id=user_id, now=now)
    rows = await repository.list_user_subscriptions(session, user_id=user_id)
    return [_my_detail(row, now) for row in rows]


async def get_current_user_subscription(session: AsyncSession, *, user_id: UUID, product_code: str) -> MySubscriptionDetail:
    now = utc_now()
    await reconcile_user_subscription_states(session, user_id=user_id, now=now)
    product = await catalog_repository.get_product_by_code(session, product_code.strip().lower())
    if product is None:
        raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
    row = await repository.get_latest_subscription_for_user_product(session, user_id=user_id, product_id=product.id)
    if row is None:
        raise NotFoundException(message="Product is not registered.", code=ErrorCode.PRODUCT_NOT_REGISTERED)
    return _my_detail(row, now)


async def cancel_current_user_subscription(session: AsyncSession, *, user_id: UUID, product_code: str) -> MySubscriptionDetail:
    now = utc_now()
    async with session.begin():
        product = await catalog_repository.get_product_by_code(session, product_code.strip().lower())
        if product is None:
            raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
        row = await repository.get_latest_subscription_for_user_product(session, user_id=user_id, product_id=product.id)
        if row is None:
            raise NotFoundException(message="Product is not registered.", code=ErrorCode.PRODUCT_NOT_REGISTERED)
        subscription, row_product, plan = row
        if not is_subscription_effective(subscription, now):
            raise ConflictException(message="Subscription is not active.", code=ErrorCode.SUBSCRIPTION_NOT_EFFECTIVE)
        validate_subscription_transition(subscription.status, SubscriptionStatus.CANCELLED)
        subscription = await repository.update_subscription(session, subscription, {"status": SubscriptionStatus.CANCELLED.value, "cancelled_at": now})
    return _my_detail((subscription, row_product, plan), now)
