from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import asc, case, desc, func, or_, select, update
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


def _user_search_conditions(search: str | None) -> list[object]:
    if not search:
        return []
    escaped = search.replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    return [
        or_(
            User.full_name.ilike(pattern, escape="\\"),
            User.username.ilike(pattern, escape="\\"),
            User.email.ilike(pattern, escape="\\"),
        )
    ]


async def list_subscription_users(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    sort_by: str,
    sort_order: str,
    now: datetime,
) -> list[tuple[User, int, int, int]]:
    effective = effective_condition(now)
    product_count = func.count(func.distinct(case((effective, UserSubscription.product_id)))).label("product_count")
    active_count = func.count(case((effective, UserSubscription.id))).label("active_subscription_count")
    paid_count = func.count(case((effective & Plan.is_paid.is_(True), UserSubscription.id))).label("paid_subscription_count")
    columns = {"full_name": func.coalesce(User.full_name, User.username, User.email), "email": User.email}
    primary = asc(columns[sort_by]) if sort_order == "asc" else desc(columns[sort_by])
    statement = (
        select(User, product_count, active_count, paid_count)
        .join(UserSubscription, UserSubscription.user_id == User.id)
        .join(Plan, Plan.id == UserSubscription.plan_id)
        .where(*_user_search_conditions(search))
        .group_by(User.id)
        .order_by(primary, asc(User.email))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(row[0], int(row[1]), int(row[2]), int(row[3])) for row in (await session.execute(statement)).all()]


async def count_subscription_users(
    session: AsyncSession,
    *,
    search: str | None,
) -> int:
    statement = (
        select(func.count(func.distinct(UserSubscription.user_id)))
        .join(User, User.id == UserSubscription.user_id)
        .where(*_user_search_conditions(search))
    )
    return int(await session.scalar(statement) or 0)


async def get_subscription_by_id(session: AsyncSession, subscription_id: UUID) -> UserSubscription | None:
    return await session.get(UserSubscription, subscription_id)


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
