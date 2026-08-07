from __future__ import annotations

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
from app.database.session import commit_or_rollback
from app.modules.catalog import repository as catalog_repository
from app.modules.catalog.models import Plan, Product
from app.modules.catalog.schemas import ProductSummary
from app.modules.identity import repository as identity_repository
from app.modules.subscription import repository
from app.modules.subscription.models import UserSubscription
from app.modules.subscription.schemas import (
    AdminUserSubscriptionItem,
    AdminUserSubscriptionsDetail,
    MySubscriptionDetail,
    PlanSummary,
    SubscriptionPublic,
    SubscriptionUserListItem,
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


def _my_detail(row: tuple[UserSubscription, Product, Plan], now: datetime) -> MySubscriptionDetail:
    subscription, product, plan = row
    return MySubscriptionDetail(
        **SubscriptionPublic.model_validate(subscription).model_dump(exclude={"user_id", "cancelled_at", "created_by"}),
        product=_summary_product(product),
        plan=_summary_plan(plan),
        effective_now=is_subscription_effective(subscription, now) and product.is_active and plan.is_active,
    )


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
    async with commit_or_rollback(session):
        await repository.mark_expired_active_subscriptions_for_user(session, user_id=user_id, now=effective_at)
        rows = await repository.list_user_subscriptions(session, user_id=user_id)
        product_codes = {product.code for _, product, _ in rows}
        for product_code in product_codes:
            subscriptions = await repository.lock_user_product_subscriptions(session, user_id=user_id, product_code=product_code)
            if any(is_subscription_effective(item, effective_at) for item in subscriptions):
                continue
            if not any(item.status == SubscriptionStatus.EXPIRED.value for item in subscriptions):
                continue
            product = await catalog_repository.get_product_by_code(session, product_code)
            default_plan = await catalog_repository.get_default_plan_for_product(session, product_code=product_code, active_only=True)
            if product is None or not product.is_active or default_plan is None:
                continue
            starts_at = effective_at
            expires_at = calculate_plan_expiry(starts_at, default_plan.duration_value, default_plan.duration_unit)
            await repository.create_subscription(
                session,
                UserSubscription(user_id=user_id, product_code=product_code, plan_id=default_plan.id, status=SubscriptionStatus.ACTIVE.value, starts_at=starts_at, expires_at=expires_at, created_by=None),
            )


async def get_effective_plan_ids_for_user(session: AsyncSession, *, user_id: UUID, now: datetime | None = None) -> set[UUID]:
    effective_at = now or utc_now()
    await reconcile_user_subscription_states(session, user_id=user_id, now=effective_at)
    return await repository.get_effective_plan_ids_for_user(session, user_id=user_id, now=effective_at)


async def get_effective_product_codes_for_user(session: AsyncSession, *, user_id: UUID, now: datetime | None = None) -> set[str]:
    effective_at = now or utc_now()
    await reconcile_user_subscription_states(session, user_id=user_id, now=effective_at)
    return await repository.get_effective_product_codes_for_user(session, user_id=user_id, now=effective_at)


async def list_subscription_users_admin(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    sort_by: Literal["full_name", "email"],
    sort_order: Literal["asc", "desc"],
) -> PageResponse[SubscriptionUserListItem]:
    now = utc_now()
    normalized_search = search.strip() if search else None
    total = await repository.count_subscription_users(session, search=normalized_search)
    rows = await repository.list_subscription_users(
        session,
        page=page,
        page_size=page_size,
        search=normalized_search,
        sort_by=sort_by,
        sort_order=sort_order,
        now=now,
    )
    return PageResponse(
        items=[
            SubscriptionUserListItem(
                user_id=user.id,
                email=user.email,
                username=user.username,
                full_name=user.full_name,
                product_count=product_count,
                active_subscription_count=active_count,
                paid_subscription_count=paid_count,
            )
            for user, product_count, active_count, paid_count in rows
        ],
        meta=_page_meta(page=page, page_size=page_size, total=total),
    )


async def get_user_subscriptions_admin(
    session: AsyncSession,
    *,
    user_id: UUID,
) -> AdminUserSubscriptionsDetail:
    user = await identity_repository.get_user_by_id(session, user_id)
    if user is None:
        raise NotFoundException(message="User not found.", code=ErrorCode.USER_NOT_FOUND)
    now = utc_now()
    rows = await repository.list_user_subscriptions(session, user_id=user_id)
    return AdminUserSubscriptionsDetail(
        user=UserSummary(
            id=user.id,
            email=user.email,
            username=user.username,
            full_name=user.full_name,
        ),
        subscriptions=[
            AdminUserSubscriptionItem(
                **SubscriptionPublic.model_validate(subscription).model_dump(),
                product_name=product.name,
                plan_name=plan.name,
                is_paid=plan.is_paid,
                effective_now=is_subscription_effective(subscription, now),
            )
            for subscription, product, plan in rows
        ],
    )


async def cancel_subscription_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionPublic:
    return await _set_status(session, subscription_id=subscription_id, status_value=SubscriptionStatus.CANCELLED, values={"cancelled_at": utc_now()})


async def suspend_subscription_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionPublic:
    return await _set_status(session, subscription_id=subscription_id, status_value=SubscriptionStatus.SUSPENDED, values={})


async def resume_subscription_admin(session: AsyncSession, *, subscription_id: UUID) -> SubscriptionPublic:
    async with commit_or_rollback(session):
        subscription = await repository.get_subscription_by_id(session, subscription_id)
        if subscription is None:
            raise _not_found()
        validate_subscription_transition(subscription.status, SubscriptionStatus.ACTIVE)
        now = utc_now()
        if subscription.expires_at is not None and subscription.expires_at <= now:
            await repository.update_subscription(session, subscription, {"status": SubscriptionStatus.EXPIRED.value})
            raise ConflictException(message="Subscription has expired.", code=ErrorCode.SUBSCRIPTION_EXPIRED)
        locked = await repository.lock_user_product_subscriptions(session, user_id=subscription.user_id, product_code=subscription.product_code)
        _ensure_no_effective_overlap(locked, starts_at=subscription.starts_at, expires_at=subscription.expires_at, exclude_id=subscription.id, now=now)
        subscription = await repository.update_subscription(session, subscription, {"status": SubscriptionStatus.ACTIVE.value})
    return SubscriptionPublic.model_validate(subscription)


async def _set_status(session: AsyncSession, *, subscription_id: UUID, status_value: SubscriptionStatus, values: dict[str, object]) -> SubscriptionPublic:
    async with commit_or_rollback(session):
        subscription = await repository.get_subscription_by_id(session, subscription_id)
        if subscription is None:
            raise _not_found()
        validate_subscription_transition(subscription.status, status_value)
        subscription = await repository.update_subscription(session, subscription, {"status": status_value.value, **values})
    return SubscriptionPublic.model_validate(subscription)


async def register_current_user_for_product(session: AsyncSession, *, user_id: UUID, product_code: str) -> MySubscriptionDetail:
    now = utc_now()
    async with commit_or_rollback(session):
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
        default_plan = await catalog_repository.get_default_plan_for_product(session, product_code=product.code, active_only=True)
        if default_plan is None:
            raise ConflictException(message="No default plan is available.", code=ErrorCode.NO_DEFAULT_PLAN_AVAILABLE)
        locked = await repository.lock_user_product_subscriptions(session, user_id=user_id, product_code=product.code)
        expires_at = calculate_plan_expiry(now, default_plan.duration_value, default_plan.duration_unit)
        if any(is_subscription_effective(item, now) for item in locked):
            raise ConflictException(message="Subscription is already active.", code=ErrorCode.SUBSCRIPTION_ALREADY_ACTIVE)
        _ensure_no_effective_overlap(locked, starts_at=now, expires_at=expires_at, exclude_id=None, now=now)
        subscription = await repository.create_subscription(session, UserSubscription(user_id=user_id, product_code=product.code, plan_id=default_plan.id, status=SubscriptionStatus.ACTIVE.value, starts_at=now, expires_at=expires_at, created_by=user_id))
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
    row = await repository.get_latest_subscription_for_user_product(session, user_id=user_id, product_code=product.code)
    if row is None:
        raise NotFoundException(message="Product is not registered.", code=ErrorCode.PRODUCT_NOT_REGISTERED)
    return _my_detail(row, now)


async def cancel_current_user_subscription(session: AsyncSession, *, user_id: UUID, product_code: str) -> MySubscriptionDetail:
    now = utc_now()
    async with commit_or_rollback(session):
        product = await catalog_repository.get_product_by_code(session, product_code.strip().lower())
        if product is None:
            raise NotFoundException(message="Product not found.", code=ErrorCode.PRODUCT_NOT_FOUND)
        row = await repository.get_latest_subscription_for_user_product(session, user_id=user_id, product_code=product.code)
        if row is None:
            raise NotFoundException(message="Product is not registered.", code=ErrorCode.PRODUCT_NOT_REGISTERED)
        subscription, row_product, plan = row
        if not is_subscription_effective(subscription, now):
            raise ConflictException(message="Subscription is not active.", code=ErrorCode.SUBSCRIPTION_NOT_EFFECTIVE)
        validate_subscription_transition(subscription.status, SubscriptionStatus.CANCELLED)
        subscription = await repository.update_subscription(session, subscription, {"status": SubscriptionStatus.CANCELLED.value, "cancelled_at": now})
    return _my_detail((subscription, row_product, plan), now)
