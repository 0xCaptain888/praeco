"""
Praeco API — Stats Endpoint
GET /api/stats — global metrics (traction proof)
"""
from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.database import get_db, Query, Payment, Source
from app.sources.registry import get_registry

router = APIRouter()


class StatsResponse(BaseModel):
    total_queries: int
    total_payments: int
    total_paid_usd: float
    unique_creators: int
    unique_sources_cited: int
    registered_sources: int
    average_payment_usd: float
    last_updated: str


@router.get("/stats", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    """
    Global Praeco statistics.
    These are the traction metrics judges will look at.
    """
    # Total queries
    q_count = await db.scalar(select(func.count(Query.id)))

    # Payment stats
    p_count = await db.scalar(select(func.count(Payment.id)))
    p_total = await db.scalar(select(func.sum(Payment.amount_usd))) or 0.0
    unique_creators = await db.scalar(
        select(func.count(func.distinct(Payment.creator_wallet)))
    )
    unique_sources = await db.scalar(
        select(func.count(func.distinct(Payment.source_url)))
    )

    # Average payment
    avg_payment = (p_total / p_count) if p_count and p_count > 0 else 0.0

    # Registered sources count
    registry = get_registry()
    registered_sources = registry.count()

    return StatsResponse(
        total_queries=q_count or 0,
        total_payments=p_count or 0,
        total_paid_usd=round(p_total, 6),
        unique_creators=unique_creators or 0,
        unique_sources_cited=unique_sources or 0,
        registered_sources=registered_sources,
        average_payment_usd=round(avg_payment, 6),
        last_updated=datetime.utcnow().isoformat(),
    )
