from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import asc, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Plan, Product
from app.modules.identity.models import User
from app.modules.subscription.models import UserSubscription
from app.shared.enums import SubscriptionStatus


def effective_condition(now: datetime) -> object:
    return (
        (UserSubscription.status == SubscriptionStatus.ACTIVE.value)
        & (UserSubscription.starts_at <= now)
        & (UserSubscription.expires_at.is_(None) | (UserSubscription.expires_at > now))
    )


async def list_subscriptions(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    user_id: UUID | None,
    product_id: UUID | None,
    plan_id: UUID | None,
    status: SubscriptionStatus | None,
    active_now: bool | None,
    expires_before: datetime | None,
    expires_after: datetime | None,
    sort_by: str,
    sort_order: str,
    now: datetime,
) -> list[UserSubscription]:
    conditions = _subscription_conditions(user_id, product_id, plan_id, status, active_now, expires_before, expires_after, now)
    columns = {"created_at": UserSubscription.created_at, "starts_at": UserSubscription.starts_at, "expires_at": UserSubscription.expires_at}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = select(UserSubscription).where(*conditions).order_by(primary, desc(UserSubscription.created_at)).offset((page - 1) * page_size).limit(page_size)
    return list(await session.scalars(statement))


async def count_subscriptions(
    session: AsyncSession,
    *,
    user_id: UUID | None,
    product_id: UUID | None,
    plan_id: UUID | None,
    status: SubscriptionStatus | None,
    active_now: bool | None,
    expires_before: datetime | None,
    expires_after: datetime | None,
    now: datetime,
) -> int:
    conditions = _subscription_conditions(user_id, product_id, plan_id, status, active_now, expires_before, expires_after, now)
    return int(await session.scalar(select(func.count(UserSubscription.id)).where(*conditions)) or 0)


def _subscription_conditions(
    user_id: UUID | None,
    product_id: UUID | None,
    plan_id: UUID | None,
    status: SubscriptionStatus | None,
    active_now: bool | None,
    expires_before: datetime | None,
    expires_after: datetime | None,
    now: datetime,
) -> list[object]:
    conditions: list[object] = []
    if user_id is not None:
        conditions.append(UserSubscription.user_id == user_id)
    if product_id is not None:
        conditions.append(UserSubscription.product_id == product_id)
    if plan_id is not None:
        conditions.append(UserSubscription.plan_id == plan_id)
    if status is not None:
        conditions.append(UserSubscription.status == status.value)
    if active_now is True:
        conditions.append(effective_condition(now))
    elif active_now is False:
        conditions.append(~effective_condition(now))
    if expires_before is not None:
        conditions.append(UserSubscription.expires_at <= expires_before)
    if expires_after is not None:
        conditions.append(or_(UserSubscription.expires_at.is_(None), UserSubscription.expires_at >= expires_after))
    return conditions


async def get_subscription_by_id(session: AsyncSession, subscription_id: UUID) -> UserSubscription | None:
    return await session.get(UserSubscription, subscription_id)


async def get_subscription_detail(session: AsyncSession, subscription_id: UUID) -> tuple[UserSubscription, User, Product, Plan] | None:
    statement = (
        select(UserSubscription, User, Product, Plan)
        .join(User, User.id == UserSubscription.user_id)
        .join(Product, Product.id == UserSubscription.product_id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .where(UserSubscription.id == subscription_id)
    )
    return (await session.execute(statement)).first()


async def list_user_subscriptions(session: AsyncSession, *, user_id: UUID) -> list[tuple[UserSubscription, Product, Plan]]:
    statement = (
        select(UserSubscription, Product, Plan)
        .join(Product, Product.id == UserSubscription.product_id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .where(UserSubscription.user_id == user_id)
        .order_by(Product.name, desc(UserSubscription.created_at))
    )
    return list((await session.execute(statement)).all())


async def get_latest_subscription_for_user_product(
    session: AsyncSession,
    *,
    user_id: UUID,
    product_id: UUID,
) -> tuple[UserSubscription, Product, Plan] | None:
    statement = (
        select(UserSubscription, Product, Plan)
        .join(Product, Product.id == UserSubscription.product_id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .where(UserSubscription.user_id == user_id, UserSubscription.product_id == product_id)
        .order_by(desc(UserSubscription.created_at))
        .limit(1)
    )
    return (await session.execute(statement)).first()


async def lock_user_product_subscriptions(session: AsyncSession, *, user_id: UUID, product_id: UUID) -> list[UserSubscription]:
    statement = (
        select(UserSubscription)
        .where(UserSubscription.user_id == user_id, UserSubscription.product_id == product_id)
        .with_for_update()
    )
    return list(await session.scalars(statement))


async def create_subscription(session: AsyncSession, subscription: UserSubscription) -> UserSubscription:
    session.add(subscription)
    await session.flush()
    return subscription


async def update_subscription(session: AsyncSession, subscription: UserSubscription, values: dict[str, object]) -> UserSubscription:
    for key, value in values.items():
        setattr(subscription, key, value)
    await session.flush()
    return subscription


async def mark_expired_active_subscriptions_for_user(session: AsyncSession, *, user_id: UUID, now: datetime) -> int:
    result = await session.execute(
        update(UserSubscription)
        .where(
            UserSubscription.user_id == user_id,
            UserSubscription.status == SubscriptionStatus.ACTIVE.value,
            UserSubscription.expires_at.is_not(None),
            UserSubscription.expires_at <= now,
        )
        .values(status=SubscriptionStatus.EXPIRED.value)
    )
    return int(result.rowcount or 0)


async def get_effective_plan_ids_for_user(session: AsyncSession, *, user_id: UUID, now: datetime) -> set[UUID]:
    statement = (
        select(UserSubscription.plan_id)
        .join(User, User.id == UserSubscription.user_id)
        .join(Product, Product.id == UserSubscription.product_id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .where(
            UserSubscription.user_id == user_id,
            User.is_active.is_(True),
            Product.is_active.is_(True),
            Plan.is_active.is_(True),
            effective_condition(now),
        )
    )
    return set(await session.scalars(statement))


async def get_effective_product_ids_for_user(session: AsyncSession, *, user_id: UUID, now: datetime) -> set[UUID]:
    statement = (
        select(UserSubscription.product_id)
        .join(User, User.id == UserSubscription.user_id)
        .join(Product, Product.id == UserSubscription.product_id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .where(
            UserSubscription.user_id == user_id,
            User.is_active.is_(True),
            Product.is_active.is_(True),
            Plan.is_active.is_(True),
            effective_condition(now),
        )
    )
    return set(await session.scalars(statement))


async def user_has_product_history(session: AsyncSession, *, user_id: UUID, product_id: UUID) -> bool:
    return bool(
        await session.scalar(
            select(func.count(UserSubscription.id)).where(
                UserSubscription.user_id == user_id,
                UserSubscription.product_id == product_id,
            )
        )
    )
