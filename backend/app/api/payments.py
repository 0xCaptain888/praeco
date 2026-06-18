"""
Praeco API — Payments Endpoint
GET /api/payments/recent — recent citation payments
"""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.models.database import get_db, Payment

router = APIRouter()


class PaymentRecord(BaseModel):
    id: str
    query_id: str
    source_url: str
    creator_wallet: str
    amount_usd: float
    tx_hash: Optional[str]
    arc_explorer_url: Optional[str]
    relevance_score: Optional[float]
    status: str
    created_at: str


class CreatorEarnings(BaseModel):
    creator_wallet: str
    total_earned_usd: float
    citation_count: int


@router.get("/payments/recent", response_model=List[PaymentRecord])
async def get_recent_payments(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """
    Recent citation payments.
    Each record has a tx_hash verifiable on Arc Explorer.
    """
    result = await db.execute(
        select(Payment)
        .order_by(desc(Payment.created_at))
        .limit(limit)
    )
    payments = result.scalars().all()

    return [
        PaymentRecord(
            id=p.id,
            query_id=p.query_id,
            source_url=p.source_url,
            creator_wallet=p.creator_wallet,
            amount_usd=p.amount_usd,
            tx_hash=p.tx_hash,
            arc_explorer_url=p.arc_explorer_url,
            relevance_score=p.relevance_score,
            status=p.status,
            created_at=p.created_at.isoformat() if p.created_at else "",
        )
        for p in payments
    ]


@router.get("/payments/creators", response_model=List[CreatorEarnings])
async def get_creator_earnings(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    Top creators by earnings.
    Shows that real creators are receiving real payments.
    """
    from sqlalchemy import func

    result = await db.execute(
        select(
            Payment.creator_wallet,
            func.sum(Payment.amount_usd).label("total_earned"),
            func.count(Payment.id).label("citation_count"),
        )
        .group_by(Payment.creator_wallet)
        .order_by(desc("total_earned"))
        .limit(limit)
    )

    rows = result.all()

    return [
        CreatorEarnings(
            creator_wallet=row.creator_wallet,
            total_earned_usd=round(row.total_earned or 0.0, 6),
            citation_count=row.citation_count or 0,
        )
        for row in rows
    ]
