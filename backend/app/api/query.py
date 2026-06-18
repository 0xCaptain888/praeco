"""
Praeco API — Query Endpoint
POST /api/query — the main endpoint
"""
import logging
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db, Query, Payment, AgentDecision
from app.agent.query_planner import QueryPlanner
from app.agent.source_evaluator import SourceEvaluator
from app.agent.answer_generator import AnswerGenerator
from app.payment.circle_client import CircleGatewayClient
from app.sources.web_search import WebSearchClient
from app.sources.registry import get_registry
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()

# Shared instances
query_planner = QueryPlanner()
source_evaluator = SourceEvaluator()
answer_generator = AnswerGenerator()
circle_client = CircleGatewayClient()


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500, description="User question")
    budget: Optional[float] = Field(None, ge=0.001, le=0.10, description="USD budget")
    user_id: Optional[str] = Field(None, description="Optional user identifier")


class CitationResponse(BaseModel):
    index: int
    source_url: str
    source_title: str
    amount_paid_usd: float
    tx_hash: Optional[str]
    creator_wallet: str
    arc_explorer_url: Optional[str]


class AgentDecisionLog(BaseModel):
    source_url: str
    decision: str
    reasoning: str
    relevance_score: Optional[float]
    price_usd: Optional[float]


class QueryResponse(BaseModel):
    query_id: str
    query: str
    answer: str
    citations: list[CitationResponse]
    total_paid_usd: float
    sources_evaluated: int
    sources_paid: int
    agent_decisions: list[AgentDecisionLog]
    created_at: str


@router.post("/query", response_model=QueryResponse)
async def create_query(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Main Praeco query endpoint.
    
    Flow:
    1. Plan search strategy + budget allocation
    2. Search for candidate sources
    3. Agent evaluates each source (LLM relevance scoring)
    4. Pay for high-value sources via Circle x402/Gateway
    5. Generate answer from paid content
    6. Return answer with citation + payment receipts
    """
    query_id = str(uuid.uuid4())
    budget = request.budget or settings.DEFAULT_QUERY_BUDGET

    logger.info(f"[{query_id[:8]}] New query: '{request.query[:50]}' budget=${budget:.4f}")

    # Create DB record
    db_query = Query(
        id=query_id,
        query_text=request.query,
        user_id=request.user_id,
        budget_usd=budget,
        status="processing",
    )
    db.add(db_query)
    await db.flush()

    try:
        # ─── Step 1: Plan ────────────────────────────────────────────
        plan = query_planner.plan(request.query, budget)
        logger.info(f"[{query_id[:8]}] Plan: {plan.max_sources} sources, ${plan.budget_per_source:.4f}/each")

        # ─── Step 2: Search ──────────────────────────────────────────
        registry = get_registry()
        search_client = WebSearchClient(registry)
        candidate_sources = await search_client.search(request.query, plan.max_sources * 2)
        logger.info(f"[{query_id[:8]}] Found {len(candidate_sources)} candidate sources")

        # ─── Step 3: Evaluate ─────────────────────────────────────────
        evaluated = await source_evaluator.evaluate(
            candidate_sources[:plan.max_sources * 2],
            request.query,
            plan,
        )

        # Log agent decisions
        decision_logs = []
        for ev in evaluated:
            decision_log = AgentDecision(
                id=str(uuid.uuid4()),
                query_id=query_id,
                source_url=ev.source.url,
                decision=ev.decision,
                reasoning=ev.reasoning,
                relevance_score=ev.relevance_score,
                price_usd=ev.source.price_usd,
                budget_remaining=budget,
            )
            db.add(decision_log)
            decision_logs.append(decision_log)

        # ─── Step 4: Pay & Fetch ──────────────────────────────────────
        paid_contents = []
        payments_made = []

        for ev in evaluated:
            if ev.decision == "pay":
                creator_wallet = await registry.get_creator_wallet(ev.source.url) or settings.AGENT_WALLET_ADDRESS
                
                paid = await circle_client.pay_and_fetch(
                    url=ev.source.url,
                    expected_price_usd=ev.source.price_usd,
                    creator_wallet=creator_wallet,
                )

                if paid:
                    paid_contents.append(paid)

                    # Log payment
                    payment = Payment(
                        id=str(uuid.uuid4()),
                        query_id=query_id,
                        source_url=ev.source.url,
                        creator_wallet=paid.creator_wallet,
                        amount_usd=paid.amount_paid_usd,
                        tx_hash=paid.tx_hash,
                        arc_explorer_url=f"https://explorer.arc.network/tx/{paid.tx_hash}" if paid.tx_hash else None,
                        relevance_score=ev.relevance_score,
                        status="confirmed",
                        confirmed_at=datetime.utcnow(),
                    )
                    db.add(payment)
                    payments_made.append(payment)

                    logger.info(
                        f"[{query_id[:8]}] Paid ${paid.amount_paid_usd:.4f} → {paid.creator_wallet[:10]}... "
                        f"tx={paid.tx_hash[:16] if paid.tx_hash else 'demo'}..."
                    )

            elif ev.decision == "cache" and ev.cached_content:
                # Use cached content without paying again
                from app.agent.answer_generator import PaidContent
                paid_contents.append(PaidContent(
                    url=ev.source.url,
                    title=ev.source.title,
                    content=ev.cached_content,
                    amount_paid_usd=0.0,
                    tx_hash=None,
                    creator_wallet=ev.source.url,  # Placeholder
                ))

        # ─── Step 5: Generate Answer ──────────────────────────────────
        free_snippets = [
            {"title": ev.source.title, "snippet": ev.source.snippet}
            for ev in evaluated
            if ev.decision == "skip"
        ]

        answer = await answer_generator.generate(
            query=request.query,
            paid_contents=paid_contents,
            free_snippets=free_snippets,
        )

        # ─── Step 6: Update DB ────────────────────────────────────────
        total_paid = sum(p.amount_usd for p in payments_made)
        db_query.status = "done"
        db_query.total_paid_usd = total_paid
        db_query.sources_evaluated = len(evaluated)
        db_query.sources_paid = len(payments_made)
        db_query.answer_text = answer.text
        db_query.completed_at = datetime.utcnow()

        await db.commit()

        logger.info(
            f"[{query_id[:8]}] Done: {len(payments_made)} payments, "
            f"${total_paid:.4f} total paid"
        )

        # ─── Build Response ───────────────────────────────────────────
        return QueryResponse(
            query_id=query_id,
            query=request.query,
            answer=answer.text,
            citations=[
                CitationResponse(
                    index=c.index,
                    source_url=c.source_url,
                    source_title=c.source_title,
                    amount_paid_usd=c.amount_paid_usd,
                    tx_hash=c.tx_hash,
                    creator_wallet=c.creator_wallet,
                    arc_explorer_url=c.arc_explorer_url,
                )
                for c in answer.citations
            ],
            total_paid_usd=total_paid,
            sources_evaluated=len(evaluated),
            sources_paid=len(payments_made),
            agent_decisions=[
                AgentDecisionLog(
                    source_url=d.source_url,
                    decision=d.decision,
                    reasoning=d.reasoning,
                    relevance_score=d.relevance_score,
                    price_usd=d.price_usd,
                )
                for d in decision_logs
            ],
            created_at=datetime.utcnow().isoformat(),
        )

    except Exception as e:
        db_query.status = "failed"
        await db.commit()
        logger.error(f"[{query_id[:8]}] Query failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
