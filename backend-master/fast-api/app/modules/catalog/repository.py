from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalog.models import Feature, Product


async def get_product_by_id(session: AsyncSession, product_id: UUID) -> Product | None:
    return await session.get(Product, product_id)


async def get_feature_by_id(session: AsyncSession, feature_id: UUID) -> Feature | None:
    return await session.get(Feature, feature_id)
